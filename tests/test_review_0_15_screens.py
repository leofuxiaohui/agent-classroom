"""The six screen ideas of the 2026-12-07 review of Units 0 to 15 (UAT.md row 490; the mock is
scripts/uat/review_0_15_screens_before_after.py). Unit 10's strip was already built; Unit 12's day charts are in
tests/test_watch_three.py. These pin the other four."""
import re
from pathlib import Path

L = Path(__file__).resolve().parents[1] / "web" / "learn"
read = lambda name: (L / f"{name}.html").read_text(encoding="utf-8")


def test_unit_2_across_chats_counts_each_pile():
    # The line under the sort said only "3 of 6 sorted." Now it counts each pile first: Remember 2 · Look it up 2 · Forget 2.
    m = read("memory")
    s = m[m.index("function sorter("): m.index("// A sketch of a long-term memory")]
    assert '<p class="ls-note pl-piles">${buckets.map((b, j) => `<span><b>${esc(b)}</b> ${picked.filter((p) => p === j).length}</span>`).join(" · ")}.' in s
    assert "of ${cards.length} sorted." in s and "✓ All ${cards.length} right." in s  # course_gaps.py row 209 reads these


def test_unit_0_her_role_spec_is_a_strip_above_the_cards():
    # The Her jobs / She never box sat under all six cards: under the bottom bar on a laptop, 1.1 screens down on a phone.
    p = read("plan")
    inbox = p[p.index("function inbox("): p.index("el.addEventListener", p.index("function inbox("))]
    assert inbox.index('<div class="pi-spec"') < inbox.index('<ol class="pi">'), "the strip comes first"
    assert inbox.count('class="pi-spec"') == 1 and "<h4>" not in inbox
    assert '${right(k).length} of ${of(k)}' in inbox and 'm.adds.split(":")[0]' in inbox
    # Each side starts two lines tall on a phone, so the first picks add no line; later ones add one at most (row 490).
    assert re.search(r"@media \(max-width: 640px\) \{ \.pi-spec p \{ min-height: 2\.9em; \} \}", p)


def test_unit_11_both_tiles_draw_a_bar_on_one_scale():
    # 21 calls had a bar and 202 only a number; now 202 draws a full bar on the same scale.
    j = read("judge")
    c = j[j.index("function cost("): j.index("draw();", j.index("function cost("))]
    assert '${bar(calls, all, "warn")}' in c and '${bar(all, all, "all")}' in c
    assert ".jj-bar.all i { background: #64748b; }" in j


def test_unit_14_limits_table_has_no_where_column():
    # The Where column named a file per limit; the files are in the lesson's builders fold now.
    la = read("launch")
    t = la[la.index("async function limitsTable("): la.index("// One day, 6 am to midnight.")]
    assert "Where" not in t and "<code>" not in t
    lim = la[la.index('{ id: "limits"'): la.index('{ id: "real"')]
    fold = lim[lim.index("builders:"):]
    for f in ("agent/config.py", "agent/guardrails.py", "LLM_TIMEOUT", "docs/HOSTED.md"):
        assert f"<code>{f}</code>" in fold, f
