"""Kai, the workshop's coach: a small tool loop over the course's own text. Not part of the agent: Kai is your coach, who opens each unit.

Kai answers from the course: `search_course` looks through the lesson pages (web/learn/*.html, web/agent.html) and the
committed docs, with the same BM25 search the store's help center uses (agent/knowledge.py). The app's site map is built
from server.py's NAV, so it can't go stale. Nothing here writes a trace.

    answer(messages, page, progress) -> {"reply", "links", "calls"}
    answer(..., emit=fn) streams: fn gets {"text": words} as he writes them (the panel shows them at once).
"""
import html
import json
import os
import re
import time
from functools import lru_cache
from pathlib import Path

from agent import hosted, llm
from agent.config import LLM, ROOT
from agent.knowledge import Chunk, Index
from . import learn

PROMPT_FILE = Path(__file__).with_name("kai.md")
MAX_CALLS = 4        # model calls in one answer: a search or two, then the reply
KEEP_TURNS = 12      # the last messages of the chat that Kai sees
MAX_TOKENS = 900     # short paragraphs; thinking models also spend part of this on thinking
DOCS = ["README.md", "WORKSHOP.md", "GLOSSARY.md", "VOICE.md", "GO_LIVE.md", "MAKE_IT_YOURS.md", "UAT.md"]
NAV: list = []       # server.py sets this to its NAV (the sidebar), so the site map is the sidebar
PAGES = {  # what the pages outside the units are for
    "/": ("The home page: what the course teaches, how it works, the five stages and every unit, three learning paths, and a chat to try Penny. "
          "You are on it as the course's guide: answer any question about the course, which path fits, how long it takes and how to learn it, and link the unit to start."),
    "/shop": "The Copper Pot website with Penny's chat bubble: what a customer sees.",
    "/crm": "Each customer with their orders, returns and tickets (what Penny looks up), and the team's own notes and tags, which Penny never sees.",
    "/desk": "The Help desk: where a person takes over when Penny hands off.",
    "/units": "Your roadmap (Roadmap in the sidebar, the Learn tab on a phone): every unit in order, grouped by the five stages, with its minutes and its ★ if it's on the core path, your learning path, and where you are in it.",
    "/you": "Your progress: your level and XP, your mistakes to review, your badges (each one links to the lesson that earns it), Penny's eval score, the launch-night hard cases, and the story and the team (Kai and Penny, and the customers on the store).",
    "/agent": "The Agent page: follows your own messages from the test bench through every part of the agent, step by step, with the exact request the model gets. The test bench is test mode, a copy of the store: chat with Penny as any customer (Test as); returns, carts and tickets made there stay there, and each answer is a run you can walk and open as a trace.",
    "/monitor": "Monitor: how the agent is doing over days (health, cost, quality) with alerts.",
    "/traces": "Traces: every step Penny took on every message, with switches to turn parts of the agent off and see what breaks.",
    "/review": "Review: read real conversations and label them, to find what goes wrong.",
    "/certificate": "The Certificate: printable, once every unit is done.",
}


def kai_model() -> str:
    """KAI_MODEL in .env (a small, cheap model is fine), else the model Penny uses."""
    return os.environ.get("KAI_MODEL", "").strip() or LLM.model


# ---- the course, as searchable chunks -----------------------------------------------------------

def _plain(s: str) -> str:
    """Page text from a bit of lesson source: template expressions and tags removed, entities decoded."""
    s = re.sub(r"\$\{(?:esc\()?(?:bot|P\.values\.assistant_name)\)?\}", "Penny", s)
    s = re.sub(r"\$\{(?:esc\()?(?:store|P\.values\.store_name)\)?\}", "Copper Pot", s)
    s = re.sub(r"\$\{link\((\d+)\)\}", r"Unit \1", s)  # ${link(6)} reads "Unit 6" on the page
    s = re.sub(r"\$\{link\(\d+,\s*([\"'`])(.*?)\1(?:,\s*[\"'`][\w-]*[\"'`])?\)\}", r"\2", s)  # ${link(6, "Unit 6", "approve")}
    out, depth, i = [], 0, 0
    while i < len(s):  # drop ${...}, however deeply it nests
        if s.startswith("${", i):
            depth, i = depth + 1, i + 2
            continue
        if depth and s[i] == "{":
            depth += 1
        elif depth and s[i] == "}":
            depth -= 1
        elif not depth:
            out.append(s[i])
        i += 1
    s = re.sub(r"<[^>]+>", " ", "".join(out))
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def _field(block: str, name: str) -> str:
    """The text of `name: "..."`, `name: `...`` or `name: () => `...`` in a lesson file."""
    m = re.search(rf"\b{name}:\s*(?:\(\)\s*=>\s*)?(\"(?:[^\"\\]|\\.)*\"|`(?:[^`\\]|\\.)*`)", block, re.S)
    return _plain(m.group(1)[1:-1].replace('\\"', '"')) if m else ""


def _split(source: str) -> tuple[str, str]:
    """A unit file as (its opening: title, lead, guide; its lessons: the `steps: [...]` list, up to the final check).
    The list starts at the line `    steps: [`, not at the first "steps: [" (the Loop unit has `max_steps: [` above it)."""
    head, _, rest = source.partition("\n    steps: [")
    return head, rest.split("\n    quiz:")[0]


def _unit_chunks(unit: str, name: str, source: str) -> list[Chunk]:
    """One chunk for the unit's opening (title, POV, lead), then one per lesson (step): title, text, what to do, note, the idea,
    and the quick check's question and explanation. The final check's questions are left out on purpose."""
    head, rest = _split(source)
    chunks = [Chunk(unit, name, "Overview", f"/learn/{unit}", " ".join(
        x for x in (_field(head, "title"), _field(head, "pov"), _field(head, "lead")) if x))]
    starts = [m.start() for m in re.finditer(r"^\s*\{ id: \"", rest, re.M)]
    for k, at in enumerate(starts):
        block = rest[at:(starts[k + 1] if k + 1 < len(starts) else len(rest))]
        sid = re.match(r"\s*\{ id: \"(\w+)\"", block).group(1)
        parts = [_field(block, f) for f in ("body", "do", "note", "idea", "q", "why")]
        title = _field(block, "title")
        chunks.append(Chunk(unit, name, title or sid, f"/learn/{unit}#{sid}", " ".join(p for p in [title, *parts] if p)[:1800]))
    return [c for c in chunks if c.text]


def _lesson_blocks(source: str) -> list[tuple[str, str]]:
    """A unit's lessons as (id, source block), in order."""
    _, rest = _split(source)
    starts = [m.start() for m in re.finditer(r"^\s*\{ id: \"", rest, re.M)]
    blocks = [rest[at:(starts[k + 1] if k + 1 < len(starts) else len(rest))] for k, at in enumerate(starts)]
    return [(re.match(r"\s*\{ id: \"(\w+)\"", b).group(1), b) for b in blocks]


def lesson_title(unit: str, lesson: str) -> str:
    """The title of one lesson of a unit ("" if there's no such lesson), for Kai's "the student is on this page"."""
    path = ROOT / "web" / "learn" / f"{unit}.html"
    if not path.exists():
        return ""
    return next((_field(b, "title") for sid, b in _lesson_blocks(path.read_text(encoding="utf-8")) if sid == lesson), "")


def _unit_file(unit: str) -> tuple[str, int, int]:
    """A unit's file and its stamp: what the numbers below are kept by. Learn and You list all 24 units' minutes on
    every load, and parsing them each time took 110 to 160 ms here and most of the page's 420 ms on the hosted site
    (2026-12-20); a changed unit file has a new stamp, so it is read again."""
    path = ROOT / "web" / "learn" / f"{unit}.html"
    st = path.stat()
    return str(path), st.st_mtime_ns, st.st_size


def unit_minutes(unit: str) -> int:
    """About how long a unit takes, by the rule web/learn/lesson.js uses once you open it: a lesson's words at 200 a
    minute, +2 for a Try it that runs on the page, +2 for a task, +0.5 for its quick check; then a minute for every two
    final-check questions. The path shows this before you've opened the unit; after that, the browser's own count."""
    return _unit_minutes(*_unit_file(unit))


@lru_cache(maxsize=128)
def _unit_minutes(path: str, _mtime: int, _size: int) -> int:
    source = Path(path).read_text(encoding="utf-8")
    return sum(_lesson_minutes(path, _mtime, _size)) + -(-len(re.findall(r"\{ q: ", source.split("\n    quiz:", 1)[-1])) // 2)


def lesson_ids(unit: str) -> list[str]:
    """A unit's lesson ids in order: lesson 1 is the first."""
    return list(_lesson_ids(*_unit_file(unit)))


@lru_cache(maxsize=128)
def _lesson_ids(path: str, _mtime: int, _size: int) -> tuple[str, ...]:
    return tuple(sid for sid, _ in _lesson_blocks(Path(path).read_text(encoding="utf-8")))


def lesson_minutes(unit: str) -> list[int]:
    """About how long each lesson of a unit takes, in order, by the same rule (the final check not counted)."""
    return list(_lesson_minutes(*_unit_file(unit)))


@lru_cache(maxsize=128)
def _lesson_minutes(path: str, _mtime: int, _size: int) -> tuple[int, ...]:
    source = Path(path).read_text(encoding="utf-8")
    out = []
    for _, b in _lesson_blocks(source):
        m = re.search(r"\bmins:\s*(\d+)", b)
        if m:
            out.append(int(m.group(1)))
            continue
        words = len(" ".join(_field(b, f) for f in ("body", "do", "note", "idea")).split())
        out.append(max(1, round(words / 200 + (2 if re.search(r"\bmount[:(]", b) else 0) + (2 if re.search(r"\btask:", b) else 0)
                                + (.5 if re.search(r"\bcheck:", b) else 0))))
    return tuple(out)


def _doc_chunks(path: Path) -> list[Chunk]:
    name = path.relative_to(ROOT).as_posix()
    chunks = []
    for part in re.split(r"^#{1,4} ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
        heading, _, text = part.partition("\n")
        text = text.strip()
        if text:
            chunks.append(Chunk(name, name, heading.strip(), "", f"{heading.strip()}. {text}"[:1800]))
    return chunks


def _agent_page_chunks() -> list[Chunk]:
    chunks = []
    for part in re.split(r"<h3[^>]*>", (ROOT / "web" / "agent.html").read_text(encoding="utf-8"))[1:]:
        text = _plain(part.split("</section>")[0])
        if len(text) > 40:
            chunks.append(Chunk("agent", "Agent", text[:60], "/agent", text[:1800]))
    return chunks


def _version() -> tuple:
    files = [*(ROOT / "web" / "learn").glob("*.html"), ROOT / "web" / "agent.html", *(ROOT / d for d in DOCS), *(ROOT / "docs").glob("*.md")]
    return tuple(sorted((p.name, p.stat().st_mtime) for p in files if p.exists()))


@lru_cache(maxsize=1)
def _index(version: tuple) -> Index:
    chunks = []
    for unit, name in learn.UNITS:
        chunks += _unit_chunks(unit, name, (ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8"))
    chunks += _agent_page_chunks()
    for rel in DOCS:
        if (ROOT / rel).exists():
            chunks += _doc_chunks(ROOT / rel)
    for path in sorted((ROOT / "docs").glob("*.md")):  # docs/research is a folder, so it is not in this glob
        chunks += _doc_chunks(path)
    return Index(chunks)


def search(query: str, k: int = 4) -> list[dict]:
    """The best course chunks for a question, each with a link (a lesson page) or the document it is from."""
    return [{"title": f"{c.title}: {c.section}" if c.url else f"{c.title}, section: {c.section}", "link": c.url or None,
             "document": None if c.url else c.title, "text": c.text[:900], "score": round(s, 1)}
            for s, c in _index(_version()).search(query, k)]


# ---- the app, as Kai knows it ----------------------------------------------------------------------

def _units() -> list[tuple[str, str]]:
    return ([(f"/learn/{k}", n) for k, n in learn.PLAN + learn.LESSONS] + [("/agent", "Agent")]
            + [(f"/learn/{k}", n) for k, n in learn.AFTER_LAUNCH + learn.LAUNCH + learn.GROW])


def _blurb(href: str, name: str) -> str:
    """One line on what a unit is about: the start of its own opening text."""
    unit = href.rsplit("/", 1)[-1]
    head = _split((ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8"))[0]
    return _field(head, "title").split(": ", 1)[-1]


def site_map(nav: list | None = None) -> str:
    """Every page in the sidebar, grouped as it is there. A unit's one-liner is the title it has on its own page."""
    nav = nav or NAV or [("Units", _units())]
    units = [h for g, items in nav if g in learn.UNIT_GROUPS for h, _ in items]  # Unit 0 first
    lines = []
    for group, items in nav:
        lines.append(f"{group}:")
        for href, name in items:
            what = PAGES.get(href) or (_blurb(href, name) if href.startswith("/learn/") else "")
            lines.append(f"- {f'Unit {units.index(href)}: ' if href in units else ''}{name} ({href})" + (f": {what}" if what else ""))
    return "\n".join(lines)


@lru_cache(maxsize=1)
def _answers(version: tuple) -> dict:
    """For each unit, each quick check's right option and where it is taught: { unit: { step id: (answer, title) } }."""
    out = {}
    for unit, _ in learn.UNITS:
        src = _split((ROOT / "web" / "learn" / f"{unit}.html").read_text(encoding="utf-8"))[1]
        starts = [m.start() for m in re.finditer(r"^\s*\{ id: \"", src, re.M)]
        steps = {}
        for k, at in enumerate(starts):
            block = src[at:(starts[k + 1] if k + 1 < len(starts) else len(src))]
            m = re.search(r"\bcheck:\s*\{.*?\banswer:\s*(\d+)", block, re.S)
            if m:
                steps[re.match(r"\s*\{ id: \"(\w+)\"", block).group(1)] = (int(m.group(1)), _field(block, "title"))
        out[unit] = steps
    return out


def progress_summary(progress: dict | None) -> str:
    """The browser's compact progress ({xp, level, units: {id: {done, got, of, ans}}, last}) as lines Kai can read.
    The browser can't tell which quick checks were wrong (the right answers are in the lesson pages), so this does."""
    if not progress:
        return "No progress was sent (a new student, or this browser has nothing saved yet)."
    key = _version()
    lines = [f"XP {progress.get('xp', 0)}, level {progress.get('level', '?')}."]
    units = progress.get("units") or {}
    for href, name in _units():
        uid = href.rsplit("/", 1)[-1]
        u = units.get(uid) or {}
        ans = u.get("ans") or {}
        quick = {k[2:]: v for k, v in ans.items() if k.startswith("s:")}
        wrong = [f"{t} ({href}#{sid})" for sid, (right, t) in _answers(key).get(uid, {}).items() if sid in quick and quick[sid] != right]
        if u.get("done"):
            state = f"done, quiz {u.get('got', '?')} of {u.get('of', '?')}"
        elif quick:
            state = f"started, {len(quick)} of {u.get('checks') or '?'} quick checks answered"
        else:
            state = "not started"
        lines.append(f"- {name}: {state}" + (f"; quick checks answered wrong: {'; '.join(wrong)}" if wrong else ""))
    last = progress.get("last")
    if isinstance(last, dict) and last.get("name"):
        lines.append(f"Last unit open: {last['name']} ({last.get('where', '')}).")
    return "\n".join(lines)


def system_prompt(page: str, progress: dict | None, nav: list | None = None) -> str:
    pages = [hn for _, items in (nav or NAV or [("", _units())]) for hn in items]
    base, _, lesson = (page or "").partition("#")
    here = next((f"{n} ({h})" for h, n in pages if h == base), base or "unknown")
    if base in PAGES and not any(h == base for h, _ in pages):  # a page outside the sidebar, such as the home page
        here = f"{base}: {PAGES[base]}"
    title = lesson_title(base.removeprefix("/learn/"), lesson) if lesson and base.startswith("/learn/") else ""
    if title:
        here += f', lesson "{title}" ({page})'
    return (PROMPT_FILE.read_text(encoding="utf-8").replace("__SITE_MAP__", site_map(nav))
            .replace("__PAGE__", here).replace("__PROGRESS__", progress_summary(progress)))


# ---- the loop -----------------------------------------------------------------------------------

TOOLS = [{"type": "function", "function": {
    "name": "search_course", "description": "Search the workshop's own lessons and documents. Returns the best passages, each with a link or a document name.",
    "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "Keywords for what to look up"}}, "required": ["query"]}}}]


def streamed(convo: list[dict], tools: list[dict] | None, emit) -> dict:
    """One model call, as llm.chat makes it (the same budget check, retries and spend), but asked for as a stream:
    each piece of text goes to emit as it comes, so the panel shows Kai's words while he writes. If the call ends in
    a search instead, the words were only a lead-in: emit gets {"reset": True} and the panel drops them."""
    kwargs = {"model": kai_model(), "messages": convo, "max_tokens": MAX_TOKENS, "stream": True,
              "stream_options": {"include_usage": True}}  # the last chunk says the tokens, for the budget
    if tools:
        kwargs["tools"] = tools
    if LLM.no_cache:
        kwargs["extra_body"] = {"cache": {"no-cache": True, "no-store": True}}
    hosted.allow()
    for attempt in range(llm.RETRIES + 1):
        try:
            chunks = llm.client().chat.completions.create(**kwargs)
            break
        except llm.RETRYABLE as exc:
            if attempt == llm.RETRIES:
                raise
            time.sleep(llm.retry_wait(exc, attempt))
    words, calls, usage, model = [], {}, None, kwargs["model"]
    for chunk in chunks:
        model, usage = chunk.model or model, chunk.usage or usage
        delta = chunk.choices[0].delta if chunk.choices else None
        if delta is None:
            continue
        if delta.content:
            words.append(delta.content)
            emit({"text": delta.content})
        for part in delta.tool_calls or []:  # a tool call comes in pieces: its id and name, then its arguments
            call = calls.setdefault(part.index, {"id": "", "name": "", "arguments": ""})
            call["id"] = call["id"] or part.id or ""
            if part.function:
                call["name"] = call["name"] or part.function.name or ""
                call["arguments"] += part.function.arguments or ""
    if calls and words:
        emit({"reset": True})
    tokens = (getattr(usage, "prompt_tokens", 0) or 0) + (getattr(usage, "completion_tokens", 0) or 0)
    hosted.spend(tokens, model, getattr(usage, "cost", None))
    return {"content": "".join(words), "tool_calls": list(calls.values())}


def answer(messages: list[dict], page: str = "", progress: dict | None = None, image: str | None = None, nav: list | None = None,
           emit=None) -> dict:
    """Kai's reply to a chat. messages: [{role: user|assistant, content}], the last one from the student.
    image: an optional data: URL, attached to that last message. At most MAX_CALLS model calls; the last one has no tools.
    emit: stream his words to it as he writes them (streamed() above); without it, each call waits for the whole reply."""
    chat = [{"role": m["role"], "content": m["content"]} for m in messages[-KEEP_TURNS:]]
    if image and chat and chat[-1]["role"] == "user":
        chat[-1]["content"] = [{"type": "text", "text": chat[-1]["content"] or "What do you see here?"},
                               {"type": "image_url", "image_url": {"url": image}}]
    convo = [{"role": "system", "content": system_prompt(page, progress, nav)}, *chat]
    links, calls = [], 0
    for step in range(MAX_CALLS):
        last = step == MAX_CALLS - 1
        tools = None if last else TOOLS
        if emit:  # the panel: his words as he writes them (streamed() above)
            reply = streamed(convo, tools, emit)
        else:
            reply = llm.chat(convo, tools, kai_model(), max_tokens=MAX_TOKENS)
        calls += 1
        if not reply["tool_calls"]:
            return {"reply": reply["content"].strip() or "Sorry, I lost my words. Could you ask that again?", "links": links, "calls": calls}
        convo.append({"role": "assistant", "content": reply["content"] or None, "tool_calls": [
            {"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": c["arguments"]}} for c in reply["tool_calls"]]})
        for c in reply["tool_calls"]:
            try:
                query = str(json.loads(c["arguments"] or "{}").get("query", ""))
            except ValueError:
                query = ""
            hits = search(query) if c["name"] == "search_course" and query.strip() else []
            links += [h["link"] for h in hits if h["link"] and h["link"] not in links]
            convo.append({"role": "tool", "tool_call_id": c["id"], "content": json.dumps(hits or {"error": "nothing found"})})
    return {"reply": "Sorry, that took me too long. Could you try asking it a little differently?", "links": links, "calls": calls}
