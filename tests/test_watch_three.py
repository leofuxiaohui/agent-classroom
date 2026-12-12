"""COURSE_SOP I5 and I6, 2026-12-06 (UAT.md row 420): Unit 12's Three daily questions error chart labels its alert
line on the chart, says "dashed" for a dashed line and links lesson 4 for the alert it speaks of, opens with no day
picked (finding the worst day is the task), and the day's detail doesn't repeat the time chart's median and slow end.

Then (fixes 4 and 5): the time chart draws one row a day with p50 and p95 on one track and a key right above it, its
label states the finding (the worst slow end, by day), and the Read's question about the average is answered on the
page: the Health card shows the week's mean, and a line under the cards says how far the two slowest turns pull it."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evals import monitor  # noqa: E402

W = (Path(__file__).resolve().parents[1] / "web" / "learn" / "watch.html").read_text(encoding="utf-8")


def health():
    a = W.index("function health(")
    return W[a: W.index("\n  // ---- 3.", a)]


def test_the_alert_line_is_labeled_on_the_chart():
    h = health()
    assert "markLabel: `alert line, ${pc(LINES.errors.line)}`" in h
    assert 'class="wl-row wl-axis"' in W and "markLabel" in W[W.index("function bars("):W.index("const worst")]


def test_the_caption_says_dashed():
    # 2026-12-07, review of Units 0 to 15 (UAT.md row 490): the day charts moved to Set alerts, so the caption no
    # longer links the lesson it sits in.
    h = health()
    assert "thin line" not in W
    assert 'Over the dashed line (${pc(LINES.errors.line)}), an alert would fire, and the bar turns red.</small>' in h
    assert "The lines are set in" not in W


def test_the_day_charts_open_set_alerts():
    # Three daily questions keeps the week cards; the day charts are Set alerts' first Try it, before the line you drag.
    three = W[W.index('{ id: "three"'): W.index('{ id: "cost"')]
    alerts = W[W.index('{ id: "alerts"'): W.index("\n    quiz:")]
    assert "wl-health" not in three and "task:" not in three
    assert alerts.index('<div id="wl-health">') < alerts.index('<div id="wl-alerts">')
    assert 'health(el.querySelector("#wl-health")); alerts(el.querySelector("#wl-alerts"));' in alerts


def test_no_day_is_picked_on_open():
    h = health()
    assert "let sel = null;" in h and "peak" not in h
    assert "Click a day, the red one first, to see how many of its turns failed." in h
    assert "Click the red bar to see how many of that day's turns failed." in W, "the Do line names the press (cold read, 2026-12-07)"


def test_the_day_detail_drops_the_times():
    h = health()
    detail = h[h.index('el.querySelector("#wl-h2")'): h.index("const slow = ")]
    assert "p50_ms" not in detail and "p95_ms" not in detail and "Median" not in detail
    assert "Open those traces" in detail and "FALLBACK" in detail


def test_the_time_chart_is_one_row_a_day_with_a_key():
    h = health()
    t = h[h.index('el.querySelector("#wl-h3")'):]
    assert 'back: { value: x.p95_ms, cls: "warn" }' in t, "p95 sits under p50 on the same row"
    assert t.count("bars(") == 1, "one chart, not a p50 chart and a p95 chart"
    assert '<div class="wl-key" aria-hidden="true">' in t and "p50, the middle turn" in t and "p95, the slow end" in t
    assert "it.back" in W[W.index("function bars("):W.index("const worst")]


def test_the_time_label_states_the_finding():
    h = health()
    assert "${slowDay}'s slow end was the worst: ${secs(slowest.p95_ms)}." in h
    assert "health counts the wait as well as the errors" in h and "slowest.outcomes.llm_error" in h


def test_the_average_the_read_asks_about_is_on_the_page():
    a = W.index("function three(")
    t = W[a: W.index("function health(")]
    assert '["Average time (mean)", secs(T.mean_ms)]' in t
    assert 'class="ls-note wl-mean"' in t and "T.under_mean" in t and "T.slowest_ms" in t
    assert "A few very slow turns pull the average up, past what most customers waited." in W
    assert "hardly any customer" not in W


def test_three_daily_questions_has_one_press():
    # 2026-12-07 cold read: with the day chart moved to Set alerts, the lesson had nothing to press and its last line
    # gave the answer. Now the answer is the press (row 420).
    a = W.index("function three(")
    t = W[a: W.index("function health(")]
    assert '<button type="button" class="ls-btn main" data-drop>Leave out the two slowest</button>' in t
    assert "What pulls it up?" in t and "<s>${secs(T.mean_ms)}</s> ${without}" in t
    s = W[W.index('{ id: "three"'): W.index('{ id: "cost"')]
    assert 'kind: "click to explore"' in s and "press <b>Leave out the two slowest</b>" in s


def test_summarize_measures_the_mean_and_what_pulls_it():
    ts = [{"trace_id": f"t{i}", "duration_ms": x} for i, x in enumerate((1000, 2000, 3000, 30000))]
    s = monitor.summarize(ts, {})
    assert s["mean_ms"] == 9000 and s["under_mean"] == 3 and s["slowest_ms"] == [30000, 3000]
    assert monitor.summarize([], {})["slowest_ms"] == []
