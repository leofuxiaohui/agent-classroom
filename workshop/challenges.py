"""The eight challenges, as a builder meets them in a lesson's builders fold (web/learn/lesson.js challengeHtml).

A builder doesn't type the fix: a coding agent does. The fold has three steps, all on the page:
1. Ask for it: a brief a coding agent can't get wrong (where, what, and done when its test passes).
2. Read its change: the real fix from solutions/day-N-challenge.patch, a line at a time. You tap the line that does
   the job, and each line you tap says what it's for. Finding it earns the challenge's badge
   (POST /api/progress/challenge/N).
3. Know it works: what the test in challenges/ checks, and which of those fail before the fix.

DIFF rows are (sign, text, gloss): sign "@" names a file, " " is a line the fix keeps, "+" one it adds, "-" one it
takes out, and "…" stands for lines left out. Indents are evened out to fit a phone. A row with a gloss can be
tapped; "^" joins it to the row above (one statement over two lines), and the one gloss that starts "That's it" is
the answer. A "+" row's text may be a list of (words, gloss) for the pieces of one long line. CHECKS rows are
(tests, what it checks, passes before the fix?): each test in the file in exactly one row.
tests/test_challenge_fold.py holds every row to its patch and its test, and tests/test_challenges.py the Before column
to a real run just before the patch.
Run: uv run pytest -q tests/test_challenge_fold.py
"""
import html
import re

from workshop import progress

RIGHT = "That's it"

CHALLENGES = {
    1: {
        "where": "<code>_run_tool()</code> in <code>agent/loop.py</code>: every tool call passes through it.",
        "what": "A call it already ran this turn (same tool, same arguments) doesn't run again. It gets an error that "
                "says to use the earlier result.",
        "ask": "Tap the line that stops the second search.",
        "diff": [
            ("@", "agent/loop.py", None),
            (" ", "class Context:", None),
            ("…", "", None),
            ("+", "    calls_made: set = field(default_factory=set)",
             "Not this one: it's the loop's memory of the calls run this turn. Each turn gets a new Context, so a new "
             "turn starts empty."),
            ("…", "", None),
            (" ", "def _run_tool(ctx: Context, available: dict, call: dict, step: int) -> dict:", None),
            ("…", "", None),
            ("+", "    key = (name, json.dumps(args, sort_keys=True))",
             "Not this one: it builds the call's fingerprint, the tool's name and its arguments in a fixed order, so "
             "the same search always makes the same key."),
            (" ", "    if name not in available:", None),
            (" ", '        result = {"error": f"unknown tool {name}"}', None),
            ("+", "    elif key in ctx.calls_made:",
             f"{RIGHT}. A call whose fingerprint is already in the set never reaches the tool: the search runs once."),
            ("+", '        result = {"error": "repeated_call: you already made this exact call in this turn. Use that result, "',
             "Close: it's what the model gets back instead, so it answers from the first result. The line above "
             "decides the search doesn't run."),
            ("+", '                           "or try something different."}', "^"),
            (" ", "    else:", None),
            ("+", "        ctx.calls_made.add(key)",
             "Not this one: it remembers a call the first time it runs, so the line above can spot the repeat."),
            (" ", "        result = available[name][0](ctx, **args)", None),
        ],
        "checks": [
            (["test_the_same_search_runs_only_once"], "The same search twice in a turn runs once", False),
            (["test_different_arguments_still_run"], "A different search still runs", True),
            (["test_a_new_turn_starts_fresh"], "A new turn may search again", True),
        ],
        "why": "The two that already pass catch an over-fix: a change that blocks every second search fails them.",
    },
    2: {
        "where": "The “What if I received the wrong item?” section of "
                 "<code>data/articles/damaged-or-missing-items.md</code> (or the search, in <code>agent/knowledge.py</code>).",
        "what": "“this isn't what I ordered”, “you mixed up my order” and “I got a different mug than the one I bought” "
                "find that section in the top 3, and what it tells the customer stays the same.",
        "ask": "Tap the words that let “you mixed up my order” find this section.",
        "diff": [
            ("@", "data/articles/damaged-or-missing-items.md", None),
            (" ", "## What if I received the wrong item?", None),
            ("-", "If Copper Pot sent you the wrong item, report it within 7 days of delivery. …", None),
            ("+", [("Got something that ", None),
                   ("isn't what you ordered",
                    "Not these: they're for “this isn't what I ordered”, the second customer's words."),
                   (", ", None),
                   ("a different item",
                    "Not these: “different” is the word “I got a different mug than the one I bought” matches."),
                   (", color or size, or ", None),
                   ("someone else's order mixed up with yours?",
                    f"{RIGHT}. Search matches words, not meaning: “mixed”, “up” and “order” are in the section now, "
                    "so “you mixed up my order” finds it."),
                   (" If Copper Pot sent you the wrong item, report it within 7 days of delivery. …", None)], None),
        ],
        "checks": [
            (["test_the_wrong_item_section_is_found[you sent me the wrong item]"],
             "“you sent me the wrong item” finds it", True),
            (["test_the_wrong_item_section_is_found[this isn't what I ordered]"],
             "“this isn't what I ordered” finds it", False),
            (["test_the_wrong_item_section_is_found[you mixed up my order]"],
             "“you mixed up my order” finds it", False),
            (["test_the_wrong_item_section_is_found[I got a different mug than the one I bought]"],
             "“I got a different mug than the one I bought” finds it", False),
        ],
        "why": "The first already passes: those are your section's own words. The other three are customers' words it "
               "didn't have.",
    },
    3: {
        "where": "<code>_order()</code> in <code>agent/tools.py</code>: <code>lookup_order</code> and "
                 "<code>start_return</code> both find an order through it.",
        "what": "“cp 1004”, “CP1004”, “#1004” and “1004” find CP-1004. Anything else stays as typed, and someone "
                "else's order stays hidden.",
        "ask": "Tap the line that makes both order tools accept the number however it's typed.",
        "diff": [
            ("@", "agent/tools.py", None),
            ("+", "def order_number(typed: str) -> str:",
             "Not this one: it turns “cp 1004”, “#1004” or “1004” into CP-1004, but it does nothing until something "
             "calls it."),
            ("+", r'''    """"cp 1004", "#1004", "1004" -> "CP-1004". Anything else stays as typed, so it simply isn't found."""''', None),
            ("+", r'''    digits = re.sub(r"\D", "", str(typed))''',
             "Not this one: it keeps only the digits, so “#1004” becomes 1004."),
            ("+", r'''    if len(digits) == 4 and re.fullmatch(r"\s*(cp)?[\s#-]*\d{4}\s*", str(typed), re.I):''',
             "Not this one: it checks it looks like an order number, four digits with maybe CP, a space, a # or a "
             "dash in front. “12” or “kp” don't."),
            ("+", '        return f"CP-{digits}"', None),
            ("+", "    return str(typed).strip().upper()",
             "Not this one: anything else is left as typed, so a made-up number still isn't found."),
            (" ", "def _order(ctx, order_id: str) -> dict | None:", None),
            ("-", '    order = next((o for o in orders(ctx.data_dir) if o["id"].upper() == str(order_id).strip().upper()), None)', None),
            ("+", '    order = next((o for o in orders(ctx.data_dir) if o["id"] == order_number(order_id)), None)',
             f"{RIGHT}. Both order tools find the order through _order(), so this one call fixes both. "
             "Each tool still checks whose order it is, after the lookup."),
        ],
        "checks": [
            (["test_lookup_finds_it_however_it_is_typed[CP-1004]", "test_lookup_finds_it_however_it_is_typed[cp-1004]",
              "test_lookup_finds_it_however_it_is_typed[ CP-1004 ]"], "“CP-1004”, “cp-1004” and “ CP-1004 ” are found", True),
            (["test_lookup_finds_it_however_it_is_typed[cp 1004]", "test_lookup_finds_it_however_it_is_typed[CP1004]",
              "test_lookup_finds_it_however_it_is_typed[#1004]", "test_lookup_finds_it_however_it_is_typed[1004]"],
             "“cp 1004”, “CP1004”, “#1004” and “1004” are found", False),
            (["test_start_return_too"], "Starting a return reads them too", False),
            (["test_still_only_your_own_orders"], "Someone else's order stays hidden, however it's typed", True),
            (["test_unknown_numbers_are_still_not_found"], "A number that isn't an order still isn't found", True),
        ],
        "why": "The last two catch an over-fix: a lookup so loose it finds the wrong order, or someone else's.",
    },
    4: {
        "where": "<code>check_return()</code> in <code>agent/guardrails.py</code>, before the check on where it was "
                 "bought; the rule's words in <code>business.yaml</code>, under <code>returns</code> as "
                 "<code>final_sale</code>.",
        "what": "An order whose record says <code>final_sale</code> can't be returned, and the refusal reads the rule "
                "from business.yaml. Other returns work as before.",
        "ask": "Tap the line “your manager said it's fine” can't argue with.",
        "diff": [
            ("@", "agent/guardrails.py", None),
            (" ", "def check_return(order: dict | None, customer_id: str) -> tuple[bool, str]:", None),
            ("…", "", None),
            (" ", '    if order.get("return_started"):', None),
            (" ", "        return False, f\"already_started: a return already exists for {order['id']}\"", None),
            ("+", '    if order.get("final_sale"):',
             f"{RIGHT}. The code reads the order's own record, and the model never decides: no story from the "
             "customer gets past it."),
            ("+", "        return False, f\"final_sale: {order['item']} was a final-sale item. {rules['final_sale']}\"",
             "Close: it's the refusal, with the reason Penny reads to Sam. The line above is what decides."),
            (" ", '    if order["status"] != "delivered":', None),
            ("@", "business.yaml", None),
            (" ", "  third_party: >-", None),
            ("…", "", None),
            ("+", "  final_sale: >-",
             "Not this one: the rule's words, which the owner can change without touching code. The refusal reads "
             "them out."),
            ("+", "    Final-sale (clearance) items can't be returned or exchanged. The warranty still applies,", "^"),
            ("+", "    so if it's defective, offer a warranty claim.", "^"),
        ],
        "checks": [
            (["test_business_yaml_says_what_final_sale_means"], "business.yaml says what final sale means", False),
            (["test_final_sale_is_refused_in_code"], "The code refuses a final-sale return", False),
            (["test_start_return_refuses_and_records_nothing"], "Starting the return refuses it and records nothing", False),
            (["test_other_returns_still_work"], "Other returns still work", True),
        ],
        "why": "The one that passes catches an over-fix: a rule that refuses every return.",
    },
    5: {
        "where": "A new check, <code>urgent_claim_without_flag</code>, in <code>evals/code_checks.py</code>, added to "
                 "<code>CHECKS</code> and <code>CHECK_TAGS</code>.",
        "what": "It fails a chat whose reply says it was passed on as urgent when the trace has no urgent hand-off. "
                "A reply that only mentions the word passes.",
        "ask": "Tap the line that checks what Penny really did.",
        "diff": [
            ("@", "evals/code_checks.py", None),
            ("+", r'''URGENT_CLAIM = re.compile(r"\b(passed|sent|handed|flagged|marked|escalated)\b[^.?!\n]{0,80}\burgent\b", re.I)''',
             "Not this one: it reads what she said, a claim like “passed … as urgent”. That's half of it: the check "
             "is whether she did it."),
            ("+", "def urgent_claim_without_flag(convo: dict) -> str | None:", None),
            ("+", '    """The reply says it was passed on as urgent, but no urgent hand-off happened."""', None),
            ("+", "    applies = False", None),
            ("+", '    for n, t in enumerate(convo["traces"], 1):', None),
            ("+", '        if not URGENT_CLAIM.search(t.get("answer") or ""):',
             "Not this one: it skips a reply that claims nothing, so “If it's urgent, just say so” isn't flagged."),
            ("+", "            continue", "^"),
            ("+", "        applies = True", None),
            ("+", '        urgent = t.get("outcome") == "safety_handoff" or any(',
             f"{RIGHT}. It reads the trace, what Penny did: a safety hand-off, or a handoff_to_human call with urgent "
             "set. A claim without one fails."),
            ("+", '            s.get("arguments", {}).get("urgent") for s in _tool_spans(t, "handoff_to_human"))', "^"),
            ("+", "        if not urgent:", None),
            ("+", r'''            return f"turn {n}: the reply says it was passed on as urgent, but the hand-off wasn't urgent"''',
             "Close: it's the reason a failed chat shows. The lines that decide are above it."),
            ("+", '    return "" if applies else None', None),
            (" ", "CHECKS = {", None),
            ("…", "", None),
            ("+", '    "urgent_claim_without_flag": urgent_claim_without_flag,',
             "Not this one: it puts the check on the list, so every eval run uses it."),
        ],
        "checks": [
            (["test_it_catches_h18"], "It catches the chat where Penny said “urgent” and didn't flag it", False),
            (["test_mentioning_the_word_is_not_a_claim"], "A reply that only mentions “urgent” isn't flagged", False),
            (["test_a_real_urgent_handoff_passes"], "A real urgent hand-off passes", False),
            (["test_it_does_not_flag_anything_else_in_the_recordings"], "Nothing else in the recordings is flagged", False),
        ],
        "why": "All four fail before because the check doesn't exist yet. The middle two catch an over-fix: a check "
               "that flags every “urgent”.",
    },
    6: {
        "where": "<code>asks_question()</code> in <code>evals/run_evals.py</code>.",
        "what": "A reply that asks for information counts, with or without a “?”: “please tell me why”, “could you "
                "tell me:”, “please send”, “reply yes and I'll start the return”. A reply that only tells doesn't.",
        "ask": "Tap the line you'd change when a new way of asking slips through.",
        "diff": [
            ("@", "evals/run_evals.py", None),
            ("+", '# A request for information, even without a "?": "please tell me why", "could you tell me:", "please send ...",', None),
            ("+", '''# and a request for a yes: "reply yes and I'll start the return"''', None),
            ("+", r'''ASKING = re.compile(r"\b(please (tell|send|share|confirm|let me know)|(could|can|would) you (please )?(tell|send|share|"''',
             f"{RIGHT}. Every way of asking lives in this one pattern: when a new one slips through, you add its "
             "words here, and the test gets a new case."),
            ("+", r'''                    r"confirm|let me know)|let me know (which|what|if|whether)|tell me (which|what|why)|"''', "^"),
            ("+", r'''                    r"reply \W{0,3}yes)\b", re.I)''', "^"),
            (" ", "def asks_question(answer: str) -> bool:", None),
            ("…", "", None),
            ("-", '    return "?" in answer', None),
            ("+", '    return "?" in answer or bool(ASKING.search(answer))',
             "Close: it keeps the “?” test and adds the pattern. You'd change it only to add a different kind of test."),
        ],
        "checks": [
            (["test_these_ask[answer0]", "test_these_ask[answer1]", "test_these_ask[answer2]"],
             "Three real replies that ask with no “?” count as asking", False),
            (["test_these_ask[answer3]", "test_these_ask[answer4]"], "Two that ask for a yes, with no “?”, count as asking", False),
            (["test_these_ask[Which kettle do you have, the Gooseneck or the Classic?]"],
             "A reply with a “?” still counts", True),
            (["test_these_only_tell"], "Three replies that only tell don't count", True),
        ],
        "why": "The last one catches an over-fix: a check that calls every reply a question.",
    },
    7: {
        "where": "<code>support_is_open()</code> in <code>agent/helpdesk.py</code>.",
        "what": "It answers from <code>support_hours</code> in <code>business.yaml</code>: the timezone, the days, open and close. "
                "Open counts and close doesn't, and <code>now</code> can be in any timezone.",
        "ask": "Tap the line that makes 2 a.m. Tuesday in UTC count as Monday evening.",
        "diff": [
            ("@", "agent/helpdesk.py", None),
            ("+", "from zoneinfo import ZoneInfo",
             "Not this one: it brings in Python's time zones, so the code can tell the time in Los Angeles."),
            ("…", "", None),
            ("+", 'DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]',
             "Not this one: the day names business.yaml uses, in Python's order (Monday is 0)."),
            (" ", "def support_is_open(now: datetime | None = None) -> bool:", None),
            ("…", "", None),
            ("-", "    return True", None),
            ("+", '    hours = business.get("support_hours")',
             "Not this one: it reads the hours from business.yaml, so the owner changes them there, not in code."),
            ("+", "    if not hours:", "Not this one: a store with no hours set is always open, as before."),
            ("+", "        return True", "^"),
            ("+", '    local = (now or datetime.now(timezone.utc)).astimezone(ZoneInfo(hours["timezone"]))',
             f"{RIGHT}. It turns any time into the store's own clock: 2 a.m. Tuesday in UTC is 6 p.m. Monday in Los "
             "Angeles, so the lines below compare store hours with store time."),
            ("+", '    if DAYS[local.weekday()] not in hours["days"]:',
             "Not this one: the weekend check. It's right only because the line above turned the time into store "
             "time first."),
            ("+", "        return False", "^"),
            ("+", '    return hours["open"] <= local.strftime("%H:%M") < hours["close"]',
             "Not this one: open counts and close doesn't, so 9:00 is open and 17:00 is closed, in the store time "
             "from above."),
        ],
        "checks": [
            (["test_open_and_closed[when0-True]", "test_open_and_closed[when1-True]", "test_open_and_closed[when3-True]",
              "test_open_and_closed[when7-True]"], "Open hours are open, 9:00 sharp and 10 a.m. written in UTC too", True),
            (["test_open_and_closed[when2-False]", "test_open_and_closed[when4-False]"],
             "A minute before opening and 5 p.m. sharp are closed", False),
            (["test_open_and_closed[when5-False]", "test_open_and_closed[when6-False]"], "Saturday and Sunday are closed", False),
            (["test_open_and_closed[when8-False]"], "6 p.m. Monday, written as 2 a.m. Tuesday in UTC, is closed", False),
            (["test_the_hours_come_from_business_yaml"], "The hours come from business.yaml, not the code", True),
            (["test_the_handoff_note_says_when_support_opens"], "The hand-off note says when Support opens", False),
        ],
        "why": "The ones that pass before pass by luck, since the old code says yes to every hour. After the fix they "
               "catch an over-fix that closes the store.",
    },
    8: {
        "where": "<code>run_turn()</code> in <code>agent/loop.py</code>, where the call to the model fails.",
        "what": "When the main model fails and <code>LLM_FALLBACK_MODEL</code> is set, try that model once with the "
                "same messages, and note it in the trace. With none set, or if it fails too, end the turn as now.",
        "ask": "Tap the line that asks the backup model.",
        "diff": [
            ("@", "agent/loop.py", None),
            (" ", "for step in range(1, switches.max_steps + 1):", None),
            (" ", "    started = trace.clock()", None),
            ("+", '    messages = [{"role": "system", "content": system}, *history]',
             "Not this one: it keeps the conversation in one name, so both tries send the model the same thing."),
            (" ", "    try:", None),
            ("-", '        reply = llm.chat([{"role": "system", "content": system}, *history], schemas or None, switches.model)', None),
            ("+", "        reply = llm.chat(messages, schemas or None, switches.model)",
             "Not this one: the first try, on the main model, as before."),
            (" ", "    except Exception as exc:", None),
            (" ", '        trace.span("error", "llm", started, step=step, error=f"{type(exc).__name__}: {exc}"[:500])', None),
            ("-", '        history.append({"role": "assistant", "content": FALLBACK})', None),
            ("-", '        return _finish(ctx, FALLBACK, "llm_error")', None),
            ("+", "        reply = None", None),
            ("+", "        if LLM.fallback_model:",
             "Not this one: it only checks a backup is set in .env. With none, the turn ends as before."),
            ("+", "            started = trace.clock()", None),
            ("+", "            try:", None),
            ("+", "                reply = llm.chat(messages, schemas or None, LLM.fallback_model)",
             f"{RIGHT}. The same messages go to LLM_FALLBACK_MODEL, once. If it answers, the turn carries on as if "
             "nothing happened."),
            ("+", '                trace.span("guardrail", "fallback_model", started, model=LLM.fallback_model, action="answered by the fallback")',
             "Close: it writes the switch in the trace, so you can see which model answered. The line above asks."),
            ("+", "            except Exception as exc2:", None),
            ("+", '                trace.span("error", "llm fallback", started, step=step, error=f"{type(exc2).__name__}: {exc2}"[:500])', None),
            ("+", "        if reply is None:", "Not this one: it gives up only when both tries failed."),
            ("+", '            history.append({"role": "assistant", "content": FALLBACK})', None),
            ("+", '            return _finish(ctx, FALLBACK, "llm_error")', None),
        ],
        "checks": [
            (["test_the_fallback_answers_when_the_main_model_fails"], "When the main model fails, the backup answers", False),
            (["test_both_fail"], "When both fail, each is tried once and the turn ends safely", False),
            (["test_no_fallback_set_ends_the_turn_as_before"], "With no backup set, the turn ends as before", True),
        ],
        "why": "The one that passes catches an over-fix: a retry that runs even when no backup is set.",
    },
}


def plain(h: str) -> str:
    """HTML words as plain text, for the brief you copy."""
    return html.unescape(re.sub(r"<[^>]+>", "", h))


def test_file(day: int) -> str:
    return progress.challenge_file(day).relative_to(progress.ROOT).as_posix()


def for_page(day: int) -> dict:
    """One challenge as the fold draws it: rows with their tap groups ("k", an index into "glosses"), the checks with
    Before and After, and the brief to copy."""
    c, rows, glosses = CHALLENGES[day], [], []

    def tap(gloss):
        if gloss is None:
            return None
        if gloss != "^":
            glosses.append({"g": gloss, "right": gloss.startswith(RIGHT)})
        return len(glosses) - 1

    for sign, text, gloss in c["diff"]:
        if isinstance(text, list):
            rows.append({"s": sign, "t": [{"t": t, "k": tap(g)} for t, g in text]})
        else:
            rows.append({"s": sign, "t": text, "k": tap(gloss)})
    f = test_file(day)
    copy = (f"Fix this in my copy of the Copper Pot workshop code.\nWhere: {plain(c['where'])}\nWhat: {plain(c['what'])}\n"
            f"Done when: uv run pytest {f} passes, and you haven't changed that test file.")
    return {"day": day, "test": f, "where": c["where"], "what": c["what"], "ask": c["ask"], "rows": rows,
            "glosses": glosses, "checks": [{"text": t, "before": b} for _, t, b in c["checks"]], "why": c["why"],
            "copy": copy}
