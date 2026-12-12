"""A Try it's own button never turns the lesson (UAT row 217).

The lesson engine acts on buttons with data-next, data-go and the like, and leaves a playground's buttons alone by
checking closest(".ls-step"). A widget that redraws itself on click has already taken its button out of the page by
the time the click reaches the engine, so closest() finds nothing and the engine used to act on it: Unit 1's
"Next sentence" (data-next) opened Lesson 2, and Unit 20's "Next" (data-go="1") opened the next lesson.
"""
import re
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web" / "learn"


def test_the_engine_leaves_a_button_that_left_the_page_alone():
    js = (WEB / "lesson.js").read_text(encoding="utf-8")
    guard = re.search(r'root\.addEventListener\("click".*?act\(b\);', js, re.S).group(0)
    assert '!b.isConnected' in guard and 'b.closest(".ls-step")' in guard


def test_the_widgets_that_clashed_still_redraw_with_the_engines_attributes():
    # If these stop using data-next / data-go, the guard above still protects the next widget that does.
    assert "data-next>Next sentence" in (WEB / "prompt.html").read_text(encoding="utf-8")
    assert 'data-go="1"' in (WEB / "voice.html").read_text(encoding="utf-8")
    assert re.search(r'<button type="button"[^>]*\sdata-go>', (WEB / "change.html").read_text(encoding="utf-8"))
