"""Every unit page's own script parses (COURSE_SOP B8).

A text-only edit skips the browser, so nothing else notices a dropped brace: the page loads with no lessons at all.
Node does the parsing; where there is no Node the test skips.
"""
import pathlib
import re
import shutil
import subprocess

import pytest

LEARN = pathlib.Path(__file__).resolve().parent.parent / "web" / "learn"
INLINE = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", re.S)
NODE = shutil.which("node")


@pytest.mark.skipif(NODE is None, reason="needs Node to parse the page's script")
@pytest.mark.parametrize("page", sorted(LEARN.glob("*.html")), ids=lambda p: p.stem)
def test_unit_script_parses(page, tmp_path):
    scripts = [m.group(1) for m in INLINE.finditer(page.read_text(encoding="utf-8")) if m.group(1).strip()]
    assert scripts, f"{page.name} has no script of its own"
    for i, js in enumerate(scripts):
        f = tmp_path / f"{page.stem}_{i}.mjs"
        f.write_text(js, encoding="utf-8")
        r = subprocess.run([NODE, "--check", str(f)], capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 0, f"{page.name}, script {i + 1}: {r.stderr.strip()[:400]}"
