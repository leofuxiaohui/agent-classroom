"""A failed call reads in plain words, in every unit (COURSE_SOP D21).

Unit 10's review (2026-12-04) found a run whose model call failed showing the server's raw words ("The run failed:
APIStatusError: 503 ...") where the result goes, and most units did the same. lesson.js oops() is the one way a Try it
shows a failed call now:
- a 4xx brings words the server wrote for people ("No such trace", "That's a lot of messages at once..."), so they show
  as they are; lesson.js api() marks those with words: true;
- a 5xx, a dropped connection or a crash says it didn't finish and to try again, with the raw words in a fold.
UAT.md row 408 (scripts/uat/failed_calls.py) stubs the calls to fail and looks at each unit.
Run: uv run pytest -q tests/test_failed_call.py
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

LEARN = Path(__file__).resolve().parents[1] / "web" / "learn"
JS = (LEARN / "lesson.js").read_text(encoding="utf-8")
RUNS = (LEARN / "runs.js").read_text(encoding="utf-8")
# Raw error words straight onto the page: esc(err.message), esc(e.message), or an error put into the words read aloud.
RAW = re.compile(r"esc\((?:err|e)\.message|`\(\$\{err\.message\}\)`")
NOT_YET: set[str] = set()  # every unit shows a failed call with Lesson.oops now (Unit 13 moved in its first review)


def test_no_unit_shows_a_failed_call_raw():
    bad = [f"{p.name}: {line.strip()[:100]}" for p in sorted(LEARN.glob("*.html")) if p.stem not in NOT_YET
           for line in p.read_text(encoding="utf-8").splitlines() if RAW.search(line)]
    bad += [f"lesson.js: {line.strip()[:100]}" for line in JS.splitlines() if RAW.search(line)]
    bad += [f"runs.js: {line.strip()[:100]}" for line in RUNS.splitlines()
            if RAW.search(line) and "window.Lesson ?" not in line]  # its fallback, for a page without lesson.js
    assert not bad, "show a failed call with Lesson.oops(err), not its raw message:\n" + "\n".join(bad)


def test_api_marks_the_4xx_words_written_for_people():
    for src in (JS, RUNS):
        assert re.search(r"words: said && r\.status < 500", src), "a 4xx with a detail string is words for people"
        assert "status: r.status" in src
    assert "oops," in JS[JS.index("window.Lesson = {"):], "Lesson.oops is shared"


def oops_in_node(cases):
    start = JS.index("  function oops(")
    body = JS[start:JS.index("\n  }\n", start) + 4]
    esc = re.search(r"  const esc = .*?;\n", JS).group(0)
    src = f"{esc}{body}\nconsole.log(JSON.stringify({json.dumps(cases)}.map(([e, lead, inline]) => oops(e, lead ?? undefined, inline))));"
    return json.loads(subprocess.run(["node", "-e", src], capture_output=True, text=True, check=True).stdout)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node to run lesson.js oops()")
def test_oops_says_it_in_words_and_folds_the_raw_ones():
    server, words, net, inline = oops_in_node([
        [{"message": "The model call failed: APIStatusError: 503 <Service Unavailable>", "status": 502}, None, False],
        [{"message": "No such trace", "status": 404, "words": True}, None, False],
        [{"message": "Failed to fetch"}, "Couldn't run it, so there's no result", False],
        [{"message": "boom", "status": 500}, None, True],
    ])
    assert server.startswith('<div class="ls-oops"><p class="ls-err">That didn\'t finish, so there\'s no result. Try again in a moment.</p>')
    assert '<details class="ls-peek"><summary>What the server said</summary>' in server and "&lt;Service Unavailable&gt;" in server
    assert words == '<p class="ls-err">No such trace</p>', "a 4xx's own words, as they are, with no fold"
    assert "Couldn't run it, so there's no result. Try again in a moment." in net and "Failed to fetch" in net
    assert inline.startswith('<span class="ls-oops"><span class="ls-err">') and inline.endswith("</span>")


def test_voice_never_reads_an_error_aloud():
    v = (LEARN / "voice.html").read_text(encoding="utf-8")
    assert "failed = Lesson.oops(err" in v and "speech = `(" not in v
    assert "${failed || `" in v, "a failed clean shows the plain line in place of the words to read, with no Play"
