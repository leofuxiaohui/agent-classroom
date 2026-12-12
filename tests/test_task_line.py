"""A lesson's task is one quiet line at the foot of its Try it (UAT row 191), not a box: "Stuck? Show me how", then
"✓ It worked · +15 XP". No goal, checklist, chip or Hint on the page, so the Try it's own line is the one instruction."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LESSON = (ROOT / "web" / "learn" / "lesson.js").read_text(encoding="utf-8")
CSS = (ROOT / "web" / "style.css").read_text(encoding="utf-8")


def draw_task():
    return LESSON[LESSON.index("function drawTask("):LESSON.index("// ---- XP:")]


def test_the_line_says_stuck_then_it_worked():
    d = draw_task()
    assert "Stuck? <button" in d and 'foldText(false, "Show me how", "")}</button>' in d
    assert '✓ ${esc(t.done || "It worked")} · +${state.shown ? POINTS.shown : POINTS.task} XP' in d


def test_a_red_result_says_so_and_the_bar_points_at_the_fix():
    """Unit 17's From chat to test is done by a run that fails, so its line says so, not "It worked" under a FAIL; and
    until the fix below it has been run, the bottom bar says "Go to the fix", not "Go to the check" (UAT row 604)."""
    prove = (ROOT / "web" / "learn" / "prove.html").read_text(encoding="utf-8")
    red = prove[prove.index('{ id: "red"'):prove.index('{ id: "break"')]
    assert 'done: "It failed, as d25 did"' in red
    assert "then: {" in red and 'bar: "Now fix it: add the line, then press Run again"' in red and "waits: true" in red
    assert "The fix is below" in LESSON and "data-tofix" in LESSON and '.du-try[data-waits]' in LESSON
    assert 'document.dispatchEvent(new Event("du:task"))' in LESSON and 'addEventListener("du:task"' in LESSON
    runs = (ROOT / "web" / "learn" / "runs.js").read_text(encoding="utf-8")
    assert "job: job.id" in runs  # one run counts once, so the run that did the task isn't also the fix


def test_the_old_box_is_gone():
    d = draw_task()
    for old in ("Your task", "du-task-goal", "du-ticks", "data-hint", "du-chip", "keep going", "t.goal", "t.hint"):
        assert old not in d, old
    for old in (".du-task-goal", ".du-ticks", ".du-task-hint", ".du-task-row", ".du-mini"):
        assert old not in CSS, old
    assert "Do the task" not in LESSON


def test_every_task_has_a_how_to_show():
    tasks = shows = 0
    for f in sorted((ROOT / "web" / "learn").glob("*.html")):
        text = f.read_text(encoding="utf-8")
        tasks += len(re.findall(r"\btask: \{", text))
        shows += len(re.findall(r"^\s*show: [\"`]", text, re.M))
    assert tasks == shows and tasks >= 50, (tasks, shows)
