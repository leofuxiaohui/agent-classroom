"""Agent Classroom as an MCP server at /mcp: the course, for any agent that speaks the Model Context Protocol.

A student adds the address (https://agentclassroom.dev/mcp, or http://localhost:8800/mcp) to their own agent as a
connector: Claude Code, Codex, or a personal agent such as Claude Duet. That agent does the teaching. This server
only hands over the course, so no call here reaches a model, none costs anything, and nothing is anyone's: read-only,
with no sign-in.

It is plain JSON-RPC 2.0 over HTTP, the protocol's Streamable HTTP transport in its simplest form: each POST carries
one message and gets one JSON reply, with no event stream and no session to keep.

    initialize      the server's name, what it offers and how to coach with it (`instructions`)
    tools/list      the tools in TOOLS, each with the JSON Schema of its arguments
    tools/call      run one: the answer is text, plus the same as data (`structuredContent`)
    prompts/list    the prompt in PROMPTS
    prompts/get     it, filled in

A quick check's answer never leaves here: check_answer says right or wrong, and for a wrong pick why it misses, the
same words the lesson page shows (web/learn/lesson.js). The words come from the unit files themselves (web/learn/),
read the way the .md copies read them (seo.unit_markdown), so the server never says a lesson differently.
"""
import functools
import json
import re
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from starlette.concurrency import run_in_threadpool

from workshop import coach, learn

ROOT = Path(__file__).resolve().parent.parent
router = APIRouter()

NAME = "agent-classroom"
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")  # the protocol versions this server speaks, newest first
MOST = 64 * 1024  # bytes in one message: a tool call is a few hundred
CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Methods": "POST, GET, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, Accept, Mcp-Protocol-Version, Mcp-Session-Id",
        "Access-Control-Expose-Headers": "Mcp-Protocol-Version"}  # an MCP inspector in a browser; nothing here needs a cookie

INSTRUCTIONS = """Agent Classroom is a free, hands-on course: the student builds and tests Penny, a small AI service agent in plain Python, for Copper Pot, a made-up kitchen store. You are their coach, and they learn by doing.
- One lesson at a time: set the scene from its Read and ask its question, send them to the lesson's page for the Try it (it runs in the browser), then give the Takeaway, tied to what they saw.
- The Try it is the student's to do. Never sort, answer or fill it in for them, not even with your own examples: what goes where is what they find on the lesson's page. Asked for a picture, draw the Read's scene with the Try it left blank, and send them to the page for the rest.
- A quick check is theirs to answer: ask it with get_check, wait for their pick, then check_answer. It never gives the right answer away, and neither should you.
- Someone new starts at Unit 0 and goes in order. Short on time? The core path (the core lessons in list_units) takes about 2 hours.
- Units 16 to 24 are for builders, in the code: https://github.com/leofuxiaohui/agent-classroom (its AGENTS.md says how to coach there).
- Progress made here isn't saved on the site: say which lesson is next when you stop."""


# ---- the course, read from the unit files ---------------------------------------------------------------------------

def units() -> list[tuple[str, int, str]]:
    """Every unit as (key, number, name), numbered as the sidebar numbers them. Unit 7 is the Agent page."""
    order = learn.PLAN + learn.LESSONS + [("agent", "Agent")] + learn.AFTER_LAUNCH + learn.LAUNCH + learn.GROW
    return [(k, n, name) for n, (k, name) in enumerate(order)]


class Miss(ValueError):
    """A unit, lesson or choice the course doesn't have: the tool says so, and what there is."""


def find_unit(which) -> tuple[str, int, str]:
    """A unit by its key ("loop"), its number (5, "5", "Unit 5") or its name ("Loop", "Error analysis")."""
    s = re.sub(r"^unit\s*", "", str(which if which is not None else "").strip().lower())
    for key, n, name in units():
        if s in (key, str(n), name.lower()):
            return key, n, name
    raise Miss(f"No unit {which!r}. Units: " + ", ".join(f"{n} {key}" for key, n, _ in units()) + ".")


def _source(unit: str) -> Path:
    return ROOT / "web" / "learn" / f"{unit}.html"


@functools.lru_cache(maxsize=64)
def _lessons(unit: str, mtime: float) -> list[dict]:
    """A unit's lessons in words, with each quick check: read once per version of the file."""
    import seo  # the site's own reader of the unit files (the .md copies)
    source = _source(unit).read_text(encoding="utf-8")
    blocks = dict(coach._lesson_blocks(source))
    out = []
    for lid, title, fields, bullets, q in seo._unit_lessons(unit)[1]:
        out.append({"id": lid, "title": title, "fields": dict(fields), "note": bullets, "check": _check(blocks.get(lid, ""))})
    return out


def lessons(unit: str) -> list[dict]:
    if unit == "agent":
        return []
    return _lessons(unit, _source(unit).stat().st_mtime)


_ANY = r'"(?:[^"\\]|\\.)*"|`(?:[^`\\]|\\.)*`'  # a "string" or a `template` (one that links a lesson)
_LIST = rf'\[\s*((?:(?:{_ANY})\s*,?\s*)*)\]'
_CHECK = re.compile(rf'options:\s*{_LIST},\s*answer:\s*(\d),\s*miss:\s*{_LIST}', re.S)  # as tests/test_lesson_content.py reads them


def _check(block: str) -> dict | None:
    """A lesson's quick check: its question, three options, the right one and a miss for each wrong one."""
    import seo
    from agent.config import Switches
    block = block.replace("${maxSteps}", str(Switches().max_steps))  # Unit 5's page fills it in from the switches; the default here
    at = block.find("check:")
    m = _CHECK.search(block, at) if at >= 0 else None
    if not m:
        return None
    words = lambda s: seo._unit_words(s[1:-1].replace('\\"', '"'))  # noqa: E731
    chk = block[at:m.end() + 2000]
    return {"q": seo._unit_field(chk, "q"), "options": [words(s) for s in re.findall(_ANY, m.group(1))],
            "answer": int(m.group(2)), "miss": [words(s) for s in re.findall(_ANY, m.group(3))],
            "why": seo._unit_field(block[m.end():], "why")}


def find_lesson(unit: str, which) -> tuple[int, dict]:
    """A lesson by its number in the unit (1, "1", "Lesson 1"), its id ("cycle") or its title."""
    found = lessons(unit)
    if not found:
        raise Miss(f"Unit {find_unit(unit)[1]} is the Agent page: it has no lessons to read here. Open it in the browser.")
    s = re.sub(r"^lesson\s*", "", str(which if which is not None else "").strip().lower())
    for k, les in enumerate(found, 1):
        if s in (str(k), les["id"].lower(), les["title"].lower()):
            return k, les
    raise Miss(f"No lesson {which!r} in this unit. Lessons: " + ", ".join(f"{k} {les['id']}" for k, les in enumerate(found, 1)) + ".")


def _base(request: Request | None) -> str:
    import seo
    return seo.base_url(request)


# ---- the tools ------------------------------------------------------------------------------------------------------

def list_units(args: dict, base: str) -> tuple[str, dict]:
    rows = []
    for key, n, name in units():
        les = lessons(key)
        core = learn.CORE.get(key)  # "all", or the lesson numbers on the ★ core path
        rows.append({"unit": n, "key": key, "name": name, "lessons": len(les),
                     "minutes": sum(coach.lesson_minutes(key)) if les else None,
                     "on_core_path": bool(core), "core_lessons": list(range(1, len(les) + 1)) if core == "all" else list(core or []),
                     "advanced": n >= 16,
                     "url": f"{base}/agent" if key == "agent" else f"{base}/learn/{key}"})
    def star(r: dict) -> str:
        if not r["on_core_path"]:
            return ""
        if not r["lessons"] or r["core_lessons"] == list(range(1, r["lessons"] + 1)):
            return ", ★ all of it"
        return ", ★ lesson" + "s" * (len(r["core_lessons"]) > 1) + " " + ", ".join(map(str, r["core_lessons"]))
    text = ["Agent Classroom's units, in order. ★ marks the lessons on the core path, about 2 hours in all. "
            "Read a unit with get_unit, or one lesson with get_lesson.", ""]
    text += [f"- Unit {r['unit']} · {r['name']} (`{r['key']}`): "
             + (f"{r['lessons']} lessons, about {r['minutes']} min" if r["lessons"] else "the Agent page, in the browser")
             + star(r) + (", advanced" if r["advanced"] else "") + f". {r['url']}" for r in rows]
    return "\n".join(text), {"units": rows}


def get_unit(args: dict, base: str) -> tuple[str, dict]:
    import seo
    key, n, name = find_unit(args.get("unit"))
    if key == "agent":
        text = (f"# Unit {n} · {name}\n\nThe Agent page: every part of Penny as a switch. Turn one off, ask her something, "
                f"and see what breaks in the trace. It runs in the browser: {base}/agent")
    else:
        text = seo.unit_markdown(key, n, name, base)
    return text, {"unit": n, "key": key, "name": name, "lessons": [les["id"] for les in lessons(key)]}


def get_lesson(args: dict, base: str) -> tuple[str, dict]:
    key, n, name = find_unit(args.get("unit"))
    k, les = find_lesson(key, args.get("lesson", 1))
    total, url, f = len(lessons(key)), f"{base}/learn/{key}#{les['id']}", les["fields"]
    out = [f"# Unit {n} · {name}, Lesson {k} of {total}: {les['title']}", "", url, ""]
    if f.get("Read"):
        out += [f"**Read.** {f['Read']}", ""]
    if f.get("Try it"):
        out += [f"**Try it** (it runs on the lesson's page, {url}; the student does it there, so don't sort, answer or fill it in for them, even in a picture). {f['Try it']}", ""]
    if f.get("Takeaway"):
        out += [f"**Takeaway** (say it after the Try it). {f['Takeaway']}", ""]
    out += [f"- {b}" for b in les["note"]] + ([""] if les["note"] else [])
    if les["check"]:
        out += ["**Quick check:** ask it with get_check, and let the student pick."]
    nxt = lessons(key)[k] if k < total else None
    out += ["", f"Next: Lesson {k + 1}, {nxt['title']}." if nxt else "Next: the unit's final check on its page, then the next unit."]
    return "\n".join(out), {"unit": n, "key": key, "lesson": k, "id": les["id"], "title": les["title"], "url": url,
                            "read": f.get("Read", ""), "try_it": f.get("Try it", ""), "takeaway": f.get("Takeaway", ""),
                            "note": les["note"], "has_check": bool(les["check"]), "lessons": total}


def _quick_check(args: dict) -> tuple[str, int, str, int, dict, dict]:
    key, n, name = find_unit(args.get("unit"))
    k, les = find_lesson(key, args.get("lesson", 1))
    if not les["check"]:
        raise Miss(f"Unit {n}, Lesson {k} has no quick check.")
    return key, n, name, k, les, les["check"]


LETTERS = "ABC"


def get_check(args: dict, base: str) -> tuple[str, dict]:
    key, n, name, k, les, c = _quick_check(args)
    text = [f"Quick check, Unit {n} · {name}, Lesson {k}: {les['title']}", "", c["q"], ""]
    text += [f"{LETTERS[j]}. {o}" for j, o in enumerate(c["options"])]
    text += ["", "Ask the student to pick one, then send their pick to check_answer."]
    return "\n".join(text), {"unit": n, "key": key, "lesson": k, "question": c["q"],
                             "options": [{"letter": LETTERS[j], "text": o} for j, o in enumerate(c["options"])]}


def _choice(raw, options: list[str]) -> int:
    s = str(raw if raw is not None else "").strip()
    if len(s) == 1 and s.upper() in LETTERS[:len(options)]:
        return LETTERS.index(s.upper())
    if s.isdigit() and 1 <= int(s) <= len(options):
        return int(s) - 1
    for j, o in enumerate(options):
        if s.lower() == o.lower():
            return j
    raise Miss(f"Choice {raw!r} isn't one of the options: send A, B or C.")


def check_answer(args: dict, base: str) -> tuple[str, dict]:
    key, n, name, k, les, c = _quick_check(args)
    j = _choice(args.get("choice"), c["options"])
    if j == c["answer"]:
        text = f"Right: {LETTERS[j]}. {c['why']}".strip()
        return text, {"unit": n, "lesson": k, "choice": LETTERS[j], "right": True, "why": c["why"]}
    text = (f"Not this one: {LETTERS[j]}. {c['miss'][j]} Ask the student to think again; the right option stays hidden, "
            "so check their next pick here too.")
    return text, {"unit": n, "lesson": k, "choice": LETTERS[j], "right": False, "miss": c["miss"][j]}


def search_course(args: dict, base: str) -> tuple[str, dict]:
    query = str(args.get("query") or "").strip()
    if not query:
        raise Miss("Send a query: a few words, such as \"what is a guardrail\".")
    k = max(1, min(int(args.get("limit") or 4), 8))
    found = coach.search(query[:300], k)  # Kai's own index of the units and docs: keyword search, no model
    for f in found:
        if f["link"] and f["link"].startswith("/"):
            f["link"] = base + f["link"]
    text = [f"The course on {query!r}:", ""] + [
        f"- **{f['title']}** ({f['link'] or f['document']}): {f['text']}" for f in found] if found else [f"Nothing in the course matches {query!r}."]
    return "\n".join(text), {"results": found}


def glossary(args: dict, base: str) -> tuple[str, dict]:
    from server import _glossary  # the Glossary page's words (GLOSSARY.md), as seo.py takes them
    words = _glossary()
    term = str(args.get("term") or "").strip().lower()
    if not term:
        return ("The course's words: " + ", ".join(w["word"] for w in words) + ". Ask for one by name.",
                {"terms": [w["word"] for w in words]})
    exact = [w for w in words if term in (w["word"].lower(), w["id"], *(a.lower() for a in w["aka"]))]
    hits = exact or [w for w in words if term in w["word"].lower() or any(term in a.lower() for a in w["aka"])][:5]
    if not hits:
        raise Miss(f"No word {term!r} in the glossary. Try search_course, or list the words with an empty term.")
    rows = [{"term": w["word"], "meaning": w["text"], "url": f"{base}/glossary#{w['id']}",
             "unit": w["unit"] and {"unit": w["unit"]["n"], "name": w["unit"]["name"], "url": base + w["unit"]["href"]}} for w in hits]
    text = "\n".join(f"**{r['term']}**: {r['meaning']}" + (f" Taught in Unit {r['unit']['unit']} · {r['unit']['name']}, {r['unit']['url']}." if r["unit"] else "")
                     for r in rows)
    return text, {"terms": rows}


UNIT = {"type": "string", "description": "A unit's number (\"5\"), key (\"loop\") or name (\"Loop\"), from list_units."}
LESSON = {"type": "string", "description": "The lesson's number in its unit (\"1\") or its id (\"cycle\"). Default: the first."}
READ = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
TOOLS = {
    "list_units": (list_units, "Every unit of Agent Classroom in order: its number, name, lessons, minutes, whether it's on the "
                   "core path, and its page. Start here.", {}, []),
    "get_unit": (get_unit, "A whole unit in words: its scene, what the student will be able to do, and each lesson's Read, "
                 "Try it, Takeaway and quick check question. Longer than get_lesson.", {"unit": UNIT}, ["unit"]),
    "get_lesson": (get_lesson, "One lesson in words: its Read (the scene and question), its Try it (which runs on the lesson's "
                   "page), and its Takeaway, to give after the Try it.", {"unit": UNIT, "lesson": LESSON}, ["unit"]),
    "get_check": (get_check, "A lesson's quick check: the question and options A, B and C, without the answer. Ask the "
                  "student, then send their pick to check_answer.", {"unit": UNIT, "lesson": LESSON}, ["unit"]),
    "check_answer": (check_answer, "Check the student's pick for a quick check. Right: why it holds. Wrong: why that option "
                     "misses, and the right one stays hidden so they can try again.",
                     {"unit": UNIT, "lesson": LESSON, "choice": {"type": "string", "description": "The student's pick: A, B or C."}},
                     ["unit", "choice"]),
    "search_course": (search_course, "Search the units and the course's docs for a question, such as \"why put rules in code\". "
                      "Keyword search: each result has its lesson's link.",
                      {"query": {"type": "string", "description": "A few words, or the student's question."},
                       "limit": {"type": "integer", "minimum": 1, "maximum": 8, "description": "How many results. Default 4."}},
                      ["query"]),
    "glossary": (glossary, "What a word the course uses means (agent loop, guardrail, pass^k, ...), and the unit that "
                 "teaches it. An empty term lists every word.",
                 {"term": {"type": "string", "description": "The word, such as \"harness\"."}}, []),
}


def tool_list() -> list[dict]:
    return [{"name": name, "title": name.replace("_", " ").capitalize(), "description": desc,
             "inputSchema": {"type": "object", "properties": props, "required": req, "additionalProperties": False},
             "annotations": READ} for name, (_, desc, props, req) in TOOLS.items()]


# ---- the prompt -----------------------------------------------------------------------------------------------------

PROMPTS = {"teach_unit": {"title": "Teach me a unit", "description": "Coach the student through one unit of Agent Classroom, "
                          "a lesson at a time, with its quick checks.",
                          "arguments": [{"name": "unit", "description": "A unit's number or name. Blank: start at Unit 0.", "required": False}]}}


def get_prompt(name: str, args: dict) -> dict:
    if name not in PROMPTS:
        raise Miss(f"No prompt {name!r}. Prompts: {', '.join(PROMPTS)}.")
    key, n, unit_name = find_unit(args.get("unit") or "0")
    text = (f"Teach me Unit {n} of Agent Classroom, {unit_name}, the way a good coach would: a lesson at a time, short turns, "
            "one question at a time. For each lesson, get it with get_lesson, set the scene from its Read and ask its question, "
            "and send me to the lesson's page for the Try it. Don't do it for me: if I ask for a picture, leave the Try it blank and send me to the page. When I say what I saw, give the Takeaway in a line, then ask the "
            "quick check with get_check and wait for my pick before you use check_answer. Never tell me the right option. "
            "When the unit is done, say what I can now do and which unit is next.")
    return {"description": f"Coach Unit {n} · {unit_name}", "messages": [{"role": "user", "content": {"type": "text", "text": text}}]}


# ---- JSON-RPC ------------------------------------------------------------------------------------------------------

class RpcError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def call_tool(params: dict, base: str) -> dict:
    name, args = params.get("name"), params.get("arguments") or {}
    if name not in TOOLS:
        raise RpcError(-32602, f"Unknown tool: {name!r}")
    if not isinstance(args, dict):
        raise RpcError(-32602, "arguments must be an object")
    try:
        text, data = TOOLS[name][0](args, base)
    except Miss as exc:
        return {"content": [{"type": "text", "text": str(exc)}], "isError": True}
    return {"content": [{"type": "text", "text": text}], "structuredContent": data, "isError": False}


def handle(msg, base: str) -> dict | None:
    """One JSON-RPC message in, its reply out (None for a notification, which gets no reply)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None,
                "error": {"code": -32600, "message": "Send one JSON-RPC 2.0 message per POST."}}
    method, params, mid = msg["method"], msg.get("params") or {}, msg.get("id")
    if "id" not in msg:
        return None  # notifications/initialized, notifications/cancelled, ...: nothing to say back
    try:
        if not isinstance(params, dict):
            raise RpcError(-32602, "params must be an object")
        if method == "initialize":
            asked = params.get("protocolVersion")
            result = {"protocolVersion": asked if asked in VERSIONS else VERSIONS[0],
                      "capabilities": {"tools": {"listChanged": False}, "prompts": {"listChanged": False}},
                      "serverInfo": {"name": NAME, "title": "Agent Classroom", "version": _version(),
                                     "websiteUrl": base},
                      "instructions": INSTRUCTIONS}
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": tool_list()}
        elif method == "tools/call":
            result = call_tool(params, base)
        elif method == "prompts/list":
            result = {"prompts": [{"name": k, **v} for k, v in PROMPTS.items()]}
        elif method == "prompts/get":
            try:
                result = get_prompt(params.get("name"), params.get("arguments") or {})
            except Miss as exc:
                raise RpcError(-32602, str(exc))
        elif method in ("resources/list", "resources/templates/list"):
            result = {"resources": []} if method == "resources/list" else {"resourceTemplates": []}
        else:
            raise RpcError(-32601, f"Method not found: {method}")
    except RpcError as exc:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": exc.code, "message": str(exc)}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def _version() -> str:
    m = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else "0"


@router.post("/mcp")
async def mcp(request: Request):
    body = await request.body()
    if len(body) > MOST:
        return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Message too long."}},
                            status_code=413, headers=CORS)
    try:
        msg = json.loads(body)
    except ValueError:
        return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error: send JSON."}},
                            status_code=400, headers=CORS)
    reply = await run_in_threadpool(handle, msg, _base(request))
    if reply is None:
        return Response(status_code=202, headers=CORS)
    return JSONResponse(reply, headers=CORS)


@router.get("/mcp")
def mcp_get(request: Request):
    """No event stream to open (the spec lets a server say 405): a person who opens the address gets what it's for."""
    return PlainTextResponse(f"Agent Classroom's MCP server. Add {_base(request)}/mcp to your agent as a remote MCP "
                             "connector (Streamable HTTP, no sign-in). It serves the course; your agent does the teaching.",
                             status_code=405, headers={**CORS, "Allow": "POST, OPTIONS"})


@router.options("/mcp")
def mcp_preflight():
    return Response(status_code=204, headers=CORS)
