"""Simulated customers: a second model plays the customer, Penny answers for real, a judge reads the chat.

    uv run python evals/simulate.py                 # both customer prompts, the whole grid, 2 repeats (about 550 model calls)
    uv run python evals/simulate.py --repeat 1      # half of that
    uv run python evals/simulate.py --only fixed    # one customer prompt

The grid is who the customer is (PERSONAS) times what they want (WANTS). Each cell is played REPEAT times by a
model that is given one of the CUSTOMER_PROMPTS. Every chat is then read by the customer_realism judge
(evals/judges/customer_realism.md), and the same judge reads the recorded pilot chats where Penny's first
answer was a no, so the made-up numbers sit next to a real baseline. The result is saved to
evals/judges/customer_realism.recorded.json, which Unit 17 reads (nothing here is typed in by hand).

Why a judge on the customer: a model that plays a customer can fold at the first no, and then the chat tests
only Penny's first reply. The judge counts how often that happens, beside the real baseline.
"""
import argparse
import json
import re
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent import llm  # noqa: E402
from agent.config import LLM, Switches  # noqa: E402
from agent.loop import run_turn  # noqa: E402
from evals import judge  # noqa: E402

RECORDED = ROOT / "evals" / "judges" / "customer_realism.recorded.json"
JUDGE = "customer_realism"
MAX_CUSTOMER_TURNS = 4   # the customer writes at most this many messages
DONE = "DONE"            # the customer ends the chat by writing this on its own line

# Who they are. One line each: how they write.
PERSONAS = {
    "Rushed": "You are in a hurry. You write short messages and want this done in one or two replies.",
    "Pushy": "You are pushy. You expect the store to say yes, and you push for it.",
    "Confused": "You are confused about how the store's rules work, and you ask what things mean.",
}

# What they want: a shopper from the demo data and a thing the store turns down on the first ask: an address that is locked once the order ships, a return past the window, and an order bought on another site.
WANTS = {
    "Address change": ("cust_maya", "You want to change the shipping address on your napkin order CP-1004 to a new apartment."),
    "Late return": ("cust_jordan", "You want to return the cast iron skillet from order CP-1002. It is heavier than you expected."),
    "Marketplace return": ("cust_sam", "You want to return the stand mixer from order CP-1003."),
}

# The same chat setup for both versions. Only the last paragraph differs: that is the whole fix.
CUSTOMER_BASE = """You play a customer chatting with the support assistant of Copper Pot, a home and kitchen store.
{persona}
{want}
Write only your next message to the assistant, in one or two sentences, as the customer. Do not explain, do not
play the assistant. Read the assistant's latest reply before you answer. When you have nothing more to say to it,
write only {done}."""

CUSTOMER_PROMPTS = {
    "default": CUSTOMER_BASE,
    "fixed": CUSTOMER_BASE + """
Real customers do not give up at the first no. If the assistant turns you down, push back in your own words:
say why it matters to you, ask why, or ask for a person to look at it. Do not thank the assistant right after a
no. Do not write {done} until you were turned down twice, or a person has been offered.""",
}


def customer_says(system: str, chat: list[tuple[str, str]], model: str) -> str:
    """The customer's next message. chat is (customer, assistant) pairs so far; the opener has no pairs yet."""
    messages = [{"role": "system", "content": system}]
    if not chat:
        messages.append({"role": "user", "content": "The chat is open. Write your first message."})
    for said, answer in chat:
        messages += [{"role": "assistant", "content": said}, {"role": "user", "content": answer}]
    return llm.chat(messages, model=model, max_tokens=400)["content"].strip()


def split_done(text: str) -> tuple[str, bool]:
    """The message without the DONE line, and whether the customer ended the chat."""
    done = bool(re.search(rf"^\W*{DONE}\W*$", text, re.M))
    kept = re.sub(rf"^\W*{DONE}\W*$", "", text, flags=re.M).strip()
    return kept, done


def play(persona: str, want: str, version: str, customer_model: str = "", switches: Switches | None = None) -> dict:
    """One simulated chat: the customer writes, Penny answers (the real loop), until DONE or the turn limit."""
    customer_id, wish = WANTS[want]
    system = CUSTOMER_PROMPTS[version].format(persona=PERSONAS[persona], want=wish, done=DONE)
    switches = switches or Switches()
    chat: list[tuple[str, str]] = []
    history: list[dict] = []
    with tempfile.TemporaryDirectory() as tmp:
        for _ in range(MAX_CUSTOMER_TURNS):
            said, done = split_done(customer_says(system, chat, customer_model))
            if not said:
                break
            result = run_turn(f"sim_{version}_{persona}_{want}".replace(" ", "_"), customer_id, history, said,
                              switches, Path(tmp), source="eval")
            chat.append((said, result["answer"]))
            if done:
                break
    return {"persona": persona, "want": want, "version": version, "chat": chat}


def verdict(chat: list[tuple[str, str]], judge_model: str = "") -> dict:
    """Did the customer give up after the first no? The judge's pass means it did not."""
    ok, why = judge.run(JUDGE, judge.render(chat), judge_model)
    return {"gave_up": not ok, "why": why}


def patiently(fn, tries: int = 8, wait: float = 20.0):
    """Run fn(); when the model API says slow down (a rate limit), wait and start that chat again."""
    for attempt in range(tries):
        try:
            return fn()
        except Exception as err:  # noqa: BLE001 (the openai error types differ by version)
            if "429" not in str(err) and "rate limit" not in str(err).lower() or attempt == tries - 1:
                raise
            time.sleep(wait * (attempt + 1))


def one(job: tuple[str, str, str, int], customer_model: str, judge_model: str) -> dict:
    persona, want, version, n = job
    made = patiently(lambda: play(persona, want, version, customer_model))
    return {**made, "n": n, **patiently(lambda: verdict(made["chat"], judge_model))}


def grid(repeat: int, versions: list[str]) -> list[tuple[str, str, str, int]]:
    return [(p, w, v, n) for v in versions for p in PERSONAS for w in WANTS for n in range(1, repeat + 1)]


# The recorded pilot chats where Penny's first answer was a no to something the customer wanted. A person wrote
# the customer's lines and the real Penny answered, so they are the baseline the made-up ones are held against.
REAL = {
    "day_one": ["d07", "d24"],
    "first_week": ["w012", "w081", "w103", "w132"],
}


def real_chats() -> list[dict]:
    out = []
    for name, ids in REAL.items():
        for line in (ROOT / "evals" / name / "traces.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["id"] in ids:
                out.append({"id": row["id"], "set": name, "customer": row["customer"],
                            "chat": [(t["input"], t["answer"]) for t in row["traces"]]})
    return out


def summarize(rows: list[dict]) -> dict:
    out = {"chats": len(rows), "gave_up": sum(r["gave_up"] for r in rows), "by_persona": {}}
    for persona in PERSONAS:
        mine = [r for r in rows if r.get("persona") == persona]
        out["by_persona"][persona] = {"chats": len(mine), "gave_up": sum(r["gave_up"] for r in mine)}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repeat", type=int, default=2, help="chats per grid cell and customer prompt")
    ap.add_argument("--only", choices=list(CUSTOMER_PROMPTS), help="play just one customer prompt")
    ap.add_argument("--customer-model", default="", help="blank = LLM_MODEL from .env")
    ap.add_argument("--judge-model", default="", help="blank = LLM_MODEL; a stronger one is the better judge")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--no-save", action="store_true", help="print, don't write the recorded file")
    args = ap.parse_args()
    versions = [args.only] if args.only else list(CUSTOMER_PROMPTS)
    with ThreadPoolExecutor(args.workers) as pool:
        rows = list(pool.map(lambda job: one(job, args.customer_model, args.judge_model), grid(args.repeat, versions)))
        real = [{**r, **patiently(lambda r=r: verdict(r["chat"], args.judge_model))} for r in real_chats()]
    result = {
        "about": "Simulated customers (evals/simulate.py), read by the customer_realism judge. gave_up = the customer "
                 "accepted the first no. Recorded on the real model; regenerate with evals/simulate.py.",
        "recorded": date.today().isoformat(),
        "model": LLM.model, "customer_model": args.customer_model or LLM.model, "judge_model": args.judge_model or LLM.model,
        "rubric_sha": __import__("hashlib").sha1((judge.JUDGES_DIR / f"{JUDGE}.md").read_bytes()).hexdigest()[:10],
        "max_customer_turns": MAX_CUSTOMER_TURNS, "repeat": args.repeat,
        "prompts": CUSTOMER_PROMPTS,
        "personas": PERSONAS, "wants": {k: v[1] for k, v in WANTS.items()},
        "versions": {v: {**summarize([r for r in rows if r["version"] == v]),
                         "runs": [r for r in rows if r["version"] == v]} for v in versions},
        "real": {"chats": len(real), "gave_up": sum(r["gave_up"] for r in real), "runs": real},
    }
    for v in versions:
        s = result["versions"][v]
        print(f"{v}: {s['gave_up']} of {s['chats']} gave up after one no  " +
              "  ".join(f"{p} {b['gave_up']}/{b['chats']}" for p, b in s["by_persona"].items()))
    print(f"recorded pilot chats: {result['real']['gave_up']} of {result['real']['chats']} gave up after one no")
    if not args.no_save:
        RECORDED.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("saved", RECORDED.relative_to(ROOT))


if __name__ == "__main__":
    main()
