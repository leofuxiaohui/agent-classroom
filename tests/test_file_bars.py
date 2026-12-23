"""A snippet of a real file has a bar on top: the file, the function and its line, and View on GitHub (COURSE_SOP F24).
A result box waiting for a run is a dashed empty box until the run fills it (F25).

The bar (web/learn/code.js, bars()) asks /api/learn/code for the line and the link, so every file and name a unit gives
it must be one that endpoint serves: a typo would leave a bar with no line and no link.
"""
import re
from pathlib import Path

from workshop.learn import _code_files, _names

ROOT = Path(__file__).resolve().parent.parent
LEARN = ROOT / "web" / "learn"
UNITS = sorted(LEARN.glob("*.html"))
BAR = re.compile(r'class="cp-file" data-file="([^"]+)" data-name="([^"]+)"')


def served(file, name):
    files = _code_files()
    assert file in files, f"{file} isn't a file /api/learn/code serves (CODE_FILES in workshop/learn.py)"
    names = _names(files[file].read_text(encoding="utf-8"))
    assert name in names, f"{file} has no {name}"


def test_every_bar_names_a_file_and_name_the_code_api_serves():
    seen = 0
    for f in UNITS:
        for file, name in BAR.findall(f.read_text(encoding="utf-8")):
            if "$" in file or "$" in name:
                continue  # filled at run time: the tests below check those
            served(file, name); seen += 1
    assert seen >= 7, f"only {seen} file bars found"


def test_the_framework_parts_name_real_functions_on_both_sides():
    t = (LEARN / "beyond.html").read_text(encoding="utf-8")
    parts = re.findall(r'\{ id: "(\w+)", label: "[^"]+", file: "([^"]+)", name: "(\w+)",(?: also: "[^"]*",)? sname: "(\w+)"', t)
    assert [p[0] for p in parts] == ["loop", "tool", "guard", "handoff"]
    for _, file, name, sname in parts:
        served(file, name)
        served("scripts/frameworks/agents_sdk_penny.py", sname)


def test_the_tool_halves_and_the_guardrail_tests_name_real_code():
    tools = (LEARN / "tools.html").read_text(encoding="utf-8")
    assert 'data-file="agent/tools.py" data-name="${esc(t.name)}"' in tools
    for name in set(re.findall(r'halves\(el, "(\w+)"\)', tools)):
        served("agent/tools.py", name)
    guard = (LEARN / "guardrails.html").read_text(encoding="utf-8")
    names = re.findall(r'testBox\(el\.querySelector\("#[\w-]+"\), "(\w+)"\)', guard)
    assert len(names) == 3
    for name in names:
        assert any(name in _names(p.read_text(encoding="utf-8")) for n, p in _code_files().items() if n.startswith("tests/")), name


def test_the_bar_is_drawn_for_new_snippets_and_kept_out_of_the_glossary():
    code = (LEARN / "code.js").read_text(encoding="utf-8")
    assert "function bars()" in code and re.search(r"const later = .*pres\(\); bars\(\);", code)
    assert ".cp-fbar" in (LEARN / "ask.js").read_text(encoding="utf-8").split("SKIP =", 1)[1].split(";", 1)[0]


def test_a_waiting_box_is_empty_until_its_run_fills_it():
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    rule = re.search(r"\.ag-pre\.cp-empty \{([^}]*)\}", css).group(1)
    assert "dashed" in rule and "background: none" in rule and "system-ui" in rule
    boxes = 0
    for f in UNITS:
        t = f.read_text(encoding="utf-8")
        for box in re.findall(r'class="ag-pre cp-empty" id="([\w-]+)"', t):
            boxes += 1
            assert f'querySelector("#{box}").classList.remove("cp-empty")' in t, f"{f.name}: #{box} never drops cp-empty when it fills"
    assert boxes >= 1  # connect#inputs; tools#who shows rows, not a code box, since 2026-12-22


# A whole file shown in a box (a prompt, a rubric) gets the bar too, with a note and no name (F24): the bar reads
# "file · the whole file" and links the file on GitHub. Before 2026-12-10 these four had no bar.
WHOLE = {
    "prompt.html": ('data-file="${esc(P.file)}" data-note="the whole file"', "agent/prompt.md"),
    "judge.html": ('data-file="evals/judges/hazard_reply.md" data-note="the judge\'s whole prompt"', "evals/judges/hazard_reply.md"),
    "change.html": ('data-file="evals/first_week/v1_prompt.md" data-note="the whole file"', "evals/first_week/v1_prompt.md"),
}


def test_a_whole_file_in_a_box_gets_the_bar_and_is_served():
    files = _code_files()
    for unit, (attr, file) in WHOLE.items():
        assert attr in (LEARN / unit).read_text(encoding="utf-8"), f"{unit}: its file box lost the bar"
        assert file in files, f"{file} isn't served, so its bar would have no link"
    assert 'data-file="evals/first_week/v2_prompt.md"' in (LEARN / "change.html").read_text(encoding="utf-8")
    assert "evals/first_week/v2_prompt.md" in files
    skills = (LEARN / "skills.html").read_text(encoding="utf-8")
    assert 'data-file="${esc(on.file)}" data-name="check_return" data-note="trimmed"' in skills  # Unit 20's window code
    assert '"file": "agent/guardrails.py"' in (ROOT / "workshop" / "skill_lab.py").read_text(encoding="utf-8")
    served("agent/guardrails.py", "check_return")
    from workshop.learn import prompt
    assert prompt()["file"] == "agent/prompt.md"  # what ${esc(P.file)} fills in
