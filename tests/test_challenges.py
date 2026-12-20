"""The challenges are fair: each one fails as shipped, and the patches in solutions/ make every one pass. A
challenge's box on the page (workshop/challenges.py) says which of its tests fail before the fix: checked here too.

This works on a copy of the repo in a temp folder, so your own files are never touched. If you've already
solved a challenge yourself, its patch won't apply to your files, and this test skips instead of failing.
On CI (a fresh clone) nothing is solved, so a patch that doesn't apply fails: it needs updating.
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

from agent.config import ROOT
from evals import review
from workshop import challenges, progress

# Your own runtime files (traces, results, labels, tickets, progress) stay behind; the shipped recordings come along.
RUNTIME = {"traces", "evals/results", "evals/my_cases.yaml", "data/returns.jsonl", "data/tickets.jsonl",
           "data/helpdesk.json", "data/labels.json", "data/progress.json", "data/challenge-results.json",
           "data/mine"}  # the article editor's copies: one would hide a patched article from the search


def SKIP(folder: str, names: list[str]) -> set[str]:
    rel = Path(folder).resolve().relative_to(ROOT.resolve()).as_posix()
    rel = "" if rel == "." else rel + "/"
    return {n for n in names if n in (".git", ".venv", "__pycache__", ".pytest_cache", "node_modules")
            or (n.startswith(".env") and n != ".env.example") or rel + n in RUNTIME}


def patches() -> list[Path]:
    """In the order a learner meets them: by day, a mission patch before that day's challenge."""
    def key(p: Path):
        day, kind = re.match(r"day-(\d+)-(mission|challenge)", p.stem).groups()
        return int(day), kind == "challenge"
    return sorted((ROOT / "solutions").glob("day-*.patch"), key=key)


def run_cases(where: Path) -> dict[int, dict[str, bool]]:
    """{day: {test name: passed}}, from one pytest run over challenges/."""
    xml = where / "results.xml"
    subprocess.run([sys.executable, "-m", "pytest", "challenges", "-q", "-p", "no:cacheprovider", f"--junitxml={xml}"],
                   cwd=where, capture_output=True, text=True, timeout=300)
    out: dict[int, dict[str, bool]] = {}
    for case in ET.parse(xml).getroot().iter("testcase"):
        day = int(re.search(r"test_day(\d+)_", case.get("classname", "")).group(1))
        out.setdefault(day, {})[case.get("name")] = case.find("failure") is None and case.find("error") is None
    return out


def run_challenges(where: Path) -> dict[int, dict]:
    return {day: {"passed": sum(cases.values()), "failed": sum(not ok for ok in cases.values())}
            for day, cases in run_cases(where).items()}


def page_rows(day: int, cases: dict[str, bool]) -> list[tuple[str, list[bool]]]:
    """Each row of a challenge's Know it works table (workshop/challenges.py), with the results of the tests it names.
    A name is a test's whole name, or a bare one for all its cases (name[...]); each test is in exactly one row."""
    rows, used = [], []
    for keys, text, _ in challenges.CHALLENGES[day]["checks"]:
        names = [n for n in cases if any(n == k or n.startswith(k + "[") for k in keys)]
        assert names, f"Day {day}: the row {text!r} names no test"
        rows.append((text, [cases[n] for n in names]))
        used += names
    assert sorted(used) == sorted(cases), f"Day {day}: each test in one row, {sorted(used)} vs {sorted(cases)}"
    return rows


def doesnt_apply(why: str) -> None:
    if os.environ.get("CI"):
        pytest.fail(f"{why} Update the patch to match the code (regenerate it with git diff).")
    pytest.skip(why)


def git_apply(where: Path, patch: Path, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "apply", *(["--check"] if check else []), str(patch)], cwd=where,
                          capture_output=True, text=True)


@pytest.fixture
def copy(tmp_path) -> Path:
    if shutil.which("git") is None:
        pytest.skip("git isn't installed")
    dest = tmp_path / "repo"
    shutil.copytree(ROOT, dest, ignore=SKIP)
    return dest


def test_every_challenge_fails_as_shipped_and_the_solutions_make_them_pass(copy):
    for p in patches():
        if git_apply(copy, p, check=True).returncode != 0:
            doesnt_apply(f"{p.name} doesn't apply to your files. Did you solve it yourself? Then this check isn't for you.")
        before = run_challenges(copy)
        git_apply(copy, p)
    days = [d for d in range(10) if progress.challenge_file(d)]
    assert sorted(before) == days
    after = run_challenges(copy)
    assert {d: r["failed"] for d, r in after.items()} == {d: 0 for d in days}, after


def test_each_challenge_fails_before_its_own_patch(copy):
    """Applied one at a time in order: a day's tests fail just before its patch and pass just after."""
    for p in patches():
        if git_apply(copy, p, check=True).returncode != 0:
            doesnt_apply(f"{p.name} doesn't apply to your files.")
        day, kind = re.match(r"day-(\d+)-(mission|challenge)", p.stem).groups()
        if kind == "challenge":  # and each row of its box's Before column is what a run says just before it
            cases = run_cases(copy)[int(day)]
            assert not all(cases.values()), f"Day {day}'s challenge already passes before its patch"
            for (text, results), (_, _, before) in zip(page_rows(int(day), cases), challenges.CHALLENGES[int(day)]["checks"]):
                assert set(results) == {before}, f"Day {day}: {text!r} says Before {before}, a run says {results}"
        git_apply(copy, p)
        if kind == "challenge":
            assert run_challenges(copy)[int(day)]["failed"] == 0, f"Day {day}'s patch doesn't make its tests pass"


# The rerun below is the slowest test there is: the whole suite again, in a copy with every solution applied. It starts
# first (SLOW_FIRST in tests/conftest.py) and the rest of the suite is done long before it, so it sets how long the
# suite takes. On every core, with idle processes taking queued tests, it took 90 s on the 20-core PC against 132 s on
# 4, and the full suite 179 s against 208 (2026-12-19). Without pytest-xdist (the dev group), it runs as before.
PARALLEL = ["-n", "auto", "--dist", "worksteal"] if importlib.util.find_spec("xdist") else []


def test_the_agent_tests_still_pass_with_every_solution(copy):
    for p in patches():
        if git_apply(copy, p, check=True).returncode != 0:
            doesnt_apply(f"{p.name} doesn't apply to your files.")
        git_apply(copy, p)
    r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider", "-x",
                        "--ignore=tests/test_challenges.py", *PARALLEL], cwd=copy, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout[-3000:]


def test_the_boss_cases_are_valid(monkeypatch):
    monkeypatch.setattr(review, "_existing_ids", lambda: set())
    cases = yaml.safe_load(progress.BOSSES_FILE.read_text(encoding="utf-8"))
    assert [c["id"] for c in cases] == progress.boss_ids() and len(cases) == 3
    for case in cases:
        valid, warnings = review.validate_case(yaml.safe_dump([case]))
        assert valid["expect"].get("judge") and not warnings
