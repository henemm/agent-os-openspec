"""Issue #1513: Datei-Modus-Stempel traegt absoluten output_path."""

import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

import qa_gate  # noqa: E402


def test_ac1_file_mode_schreibt_absoluten_pfad(tmp_path, monkeypatch):
    out = tmp_path / "rel" / "out.txt"
    out.parent.mkdir()
    out.write_text("===== 3 passed in 1.00s =====\n")
    seen = {}
    monkeypatch.setattr(qa_gate, "_write_stamp", lambda d: seen.update(d))
    monkeypatch.setattr(qa_gate, "_code_sha256", lambda: None)
    monkeypatch.setattr(qa_gate, "validate_test_output", lambda f, infra=False: (True, "ok"))
    monkeypatch.setattr("workflow.qa_require_run", lambda: False)
    monkeypatch.chdir(tmp_path)
    qa_gate._file_mode([os.path.join("rel", "out.txt")], "wf")
    assert os.path.isabs(seen["output_path"]), seen["output_path"]
    assert Path(seen["output_path"]) == out
