"""What keeps a Claude Code session's tokens down (CLAUDE.md, *Keep tokens down*), measured 2026-12-15.

- A UAT run prints its FAIL lines and a count per row, and logs every line: a row of 116 checks printed 18,052
  characters, and a session reads all of it back on every later call. It prints 351 now.
- The blind reads go to the `reader` subagent (.claude/agents/reader.md): Read only, on Sonnet. A general-purpose
  subagent starts at a median 67,047 tokens (365 runs), most of it the skill list and the deferred MCP tools; custom
  agents with a short tool list started at 11,795 and 13,069. Read only also keeps the code and the playbooks out
  of a reader that must see only its brief.
"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.private  # scripts/uat/ stays in this repo
def test_a_uat_run_prints_fails_and_counts_and_logs_every_line(tmp_path):
    script = tmp_path / "demo_rows.py"
    script.write_text(
        f"import sys; sys.path.insert(0, {str(ROOT / 'scripts' / 'uat')!r})\n"
        "from kit import ok\n"
        "ok(5, 'the box is folded', True)\n"
        "ok(5, 'Save says Saved', False, 'got Not saved yet')\n"
        "ok(6, 'no sideways scroll', True)\n",
        encoding="utf-8",
    )
    out = subprocess.run([sys.executable, str(script), "--out", str(tmp_path)], capture_output=True, text=True,
                         encoding="utf-8", timeout=60).stdout
    assert "[5] FAIL Save says Saved got Not saved yet" in out
    assert "PASS" not in out, out
    assert "[5] 1 of 2 pass, 1 FAIL" in out and "[6] 1 of 1 pass" in out
    log = (tmp_path / "demo_rows.log").read_text(encoding="utf-8")
    assert log.count("PASS") == 2 and log.count("FAIL") == 1
    loud = subprocess.run([sys.executable, str(script), "--out", str(tmp_path), "-v"], capture_output=True,
                          text=True, encoding="utf-8", timeout=60).stdout
    assert "[5] PASS the box is folded" in loud


@pytest.mark.private  # so does .claude/
def test_the_reader_agent_reads_only():
    text = (ROOT / ".claude" / "agents" / "reader.md").read_text(encoding="utf-8")
    head = text.split("---")[1]
    fields = dict(re.findall(r"^(\w+): *(.+)$", head, re.M))
    assert fields["name"] == "reader"
    assert fields["tools"].strip() == "Read", "a blind reader that can grep sees the code and the playbooks"
    assert fields["model"].strip() == "sonnet"
