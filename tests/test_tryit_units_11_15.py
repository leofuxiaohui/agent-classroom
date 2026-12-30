"""Try it fixes in Units 13 and 14: what a Try it charts and says must still be true of the data and rules under it.

- Unit 13 · Releases, Try it 2 of lesson 1 and lesson 4 (Roll back): both chart the kind of flag v2 brought in, a return
  started on the customer's first message. The page reads it from the recorded week's marks; here the same counts are
  worked out from evals.online, so the chart and its "The difference:" line can't drift from the traces.
- Unit 14 · Launch, Try it 2 of lesson 2 (Limits that hold): the scenario the task asks for needs both limits. This
  works the sim's rules (read from the page's own constants) and checks each limit alone fails and both pass.
Run: uv run pytest -q tests/test_tryit_units_11_15.py
"""
import re
from pathlib import Path

from evals import code_checks
from workshop import learn

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"


def page(name: str) -> str:
    return (LEARN / f"{name}.html").read_text(encoding="utf-8")


# ---- Unit 13 · Releases -----------------------------------------------------------------------------------

def first_week_flags():
    """(id, day, version, on the first message?) for each turn flagged return_without_yes, as change.html reads them."""
    out = []
    for c in learn.week(ids=",".join(r["id"] for r in learn.week() if "return_without_yes" in r["flags"])):
        for i, t in enumerate(c["traces"]):
            if "return_without_yes" in c["marks"].get(t["trace_id"], {}).get("flags", {}):
                out.append((c["id"], t["started_at"][:10], t["version"], i == 0))
    return out


def test_the_flagged_ids_fit_in_one_ids_call_or_the_page_chunks_them():
    flagged = [r["id"] for r in learn.week() if "return_without_yes" in r["flags"]]
    assert flagged, "the recorded week has return_without_yes flags"
    assert "for (let i = 0; i < ids.length; i += 20)" in page("change") or len(flagged) <= 20


def test_first_message_flags_by_day_are_only_v2s_days():
    F = first_week_flags()
    days = sorted({t["started_at"][:10] for r in code_checks.load_set("first_week") for t in r["traces"]})
    by_day = [sum(1 for f in F if f[1] == d and f[3]) for d in days]
    assert by_day == [0, 0, 0, 0, 2, 1, 0], by_day  # Mon to Sun: Fri 2, Sat 1
    assert sorted(f[0] for f in F if f[3]) == ["w094", "w095", "w134"]
    assert {f[2] for f in F if f[3]} == {"v2"}
    assert sorted(f[0] for f in F if not f[3]) == ["w034", "w056", "w082"]  # v1's own kind: asked, then misread
    assert {f[2] for f in F if not f[3]} == {"v1"}


def test_first_message_rate_by_version():
    F = first_week_flags()
    turns = {}
    for r in code_checks.load_set("first_week"):
        for t in r["traces"]:
            turns[t["version"]] = turns.get(t["version"], 0) + 1
    got = {v: (sum(1 for f in F if f[2] == v and f[3]), turns[v]) for v in ("v1", "v2", "v3")}
    assert got == {"v1": (0, 113), "v2": (3, 63), "v3": (0, 26)}, got


def test_the_note_names_only_the_flag_kind_it_counts():
    """A solution patch can add a code check (return_against_policy) that flags more of the week, so every failed
    check can hold other kinds. What changed's chart counts one kind, named in words, and draws only that one."""
    s = page("change")
    assert "Every flag here is" not in s
    w = s[s.index("async function worse"):s.index("// ---- 3.")]
    assert "returns on the customer's first message, before Penny asked" in w
    assert "thin:" not in w and "${KEY}" not in w and "every check" not in w


def test_roll_back_tells_the_story_in_version_bands_with_one_series():
    """Roll back drew seven equal rows, each version in small type, with a second series (every failed check) the task
    line doesn't ask about. Now the days sit in a band per version, in the course's version colors (I4), a dashed line
    marks Sunday's rollback, the bars are the one kind of flag, and v1's other kind is in a fold (I1, UAT row 250)."""
    s = page("change")
    b = s[s.index("async function rollback"):s.index("Lesson.start(")]
    assert "thin:" not in b and "${KEY}" not in b and "every check" not in b and "sub:" not in b
    assert "const max = Math.max(1, ...days.map((d) => d.first.length));" in b
    assert 'class="cs-band" style="--c:${c}"' in b and 'class="cs-grp"' in b and 'class="cs-back"' in b
    assert "label: dayName(d.day)," in b, "the version is the band's header, not each row's small type"
    assert '<summary>And the flags ${list(otherV)} had all week?</summary>' in b
    top = s[:s.index("<script>")]
    assert "cs-key" not in top and "cs-thin" not in top and ".wl-val small" not in top
    # One color per version, the same as everywhere else in the course: v1 teal, v2 violet, v3 gray.
    assert 'v1: ["#0f766e"' in s and 'v2: ["#6d28d9"' in s and 'v3: ["#64748b"' in s


def test_change_page_derives_the_chart_and_doesnt_type_it_in():
    s = page("change")
    assert "const flagged = () =>" in s and "/api/learn/week?ids=" in s
    assert "first: k === 0" in s, "a first-message flag is the conversation's first turn"
    for js in (s[s.index("async function worse"):s.index("// ---- 3.")], s[s.index("async function rollback"):s.index("Lesson.start(")]):
        # Lesson 1's chart keeps a difference line; the rollback chart states its finding in its label (I5, row 250).
        assert "flagged()" in js and ("fs-diff" in js if "worse" in js[:40] else "const found = onlyV2" in js)
        for typed in ("w094", "113 turns", "63 turns", "26 turns", "Fri 20", "Sat 21"):
            assert typed not in js, f"{typed!r} is typed into a computed line"
    assert "the dashboard's median says she got faster" in s  # the p95 went up, so "faster" needs its qualifier


# ---- Unit 14 · Launch --------------------------------------------------------------------------------------

def sim_rules():
    s = page("launch")
    num = lambda name: float(eval(re.search(rf"\b{name} = ([\d\s*.e]+)[,;]", s).group(1)))  # noqa: S307 (our own constants)
    runs = [int(x) for x in re.search(r"const RUNS = \[([\d,\s]*)\];", s).group(1).split(",")]
    return s, num, runs


def day(rate, cap):
    _, num, runs = sim_rules()
    each, per_hour, U = num("COST"), num("SLOW") if rate else num("FAST"), num("U")
    am, pm = (h * per_hour for h in runs)
    left, spent, out = (cap * U if cap else float("inf")), 0, []
    for msgs in (am, 600, pm):
        k = int(min(msgs, left // each)); left -= k * each; spent += k * each; out.append(k)
    return spent / U, out[1]


def test_the_sim_reads_as_this_test_expects():
    _, num, runs = sim_rules()
    assert runs == [2, 6]
    assert (num("COST"), num("FAST"), num("SLOW"), num("U"), num("TARGET"), num("HOURS")) == (10000, 36000, 1200, 1e6, 40, 18)


def test_the_6_pm_script_needs_both_limits():
    TARGET = 40
    bill, served = day(True, 0)
    assert bill > TARGET and served == 600, ("the rate limit alone goes over the goal", bill)
    for cap in range(5, 65, 5):
        assert day(False, cap)[1] == 0, ("the cap alone answers no one", cap)
    passing = [cap for cap in range(5, 65, 5) if (lambda b, s: b <= TARGET and s == 600)(*day(True, cap))]
    assert passing == [30, 35, 40], passing
    assert day(False, 0) == (2886.0, 600)
    assert day(True, 0) == (102.0, 600)


def test_the_task_and_the_next_read_match_the_sim():
    s = page("launch")
    assert "With the script back at 6 pm" in s and "A runaway script hits at 6 am and again at 6 pm." in s
    assert "set the cap to $30, $35 or $40" in s  # the Show me names exactly the caps that pass
    assert "With only the rate limit, it runs all evening" in s  # the task hint
    assert "a cap counts money, not senders" in s  # the Note says why one limit is not enough
    assert "With limits set, ${esc(bot)} goes live" in s  # the next Read starts from a live Penny


def test_new_copy_has_no_em_dashes():
    for name in ("change", "launch"):
        assert "—" not in page(name), name
