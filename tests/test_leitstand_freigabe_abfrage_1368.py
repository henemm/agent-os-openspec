"""#1368: Dokumentierte jq-Abfrage der Leitstand-Freigaben (AC-1, AC-2)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOC = (ROOT / "docs" / "bedienung.md").read_text(encoding="utf-8")


def _abschnitt() -> str:
    start = DOC.index("**Der Leitstand gibt die Spec frei (#1368):**")
    return DOC[start:start + 6000]


def _abfrage() -> str:
    m = re.search(r"```bash\n(cat [^\n]+\| jq -r [^\n]+)\n```", _abschnitt())
    assert m, "jq-Abfrage fehlt im Abschnitt zur Leitstand-Freigabe"
    return m.group(1)


@pytest.mark.skipif(shutil.which("jq") is None, reason="jq fehlt")
def test_abfrage_listet_leitstand_freigaben(tmp_path):
    wf = tmp_path / ".claude" / "workflows"
    wf.mkdir(parents=True)
    (wf / "demo.json").write_text(json.dumps({"name": "demo", "approvals": [
        {"gate": "spec", "by": "leitstand", "at": "2026-12-22T16:12:23",
         "reason": "approved", "evidence": "mbp/t7"},
        {"gate": "spec", "by": "po", "at": "2026-12-21T10:00:00",
         "reason": "approved", "evidence": None}]}))
    (wf / "alt.json").write_text(json.dumps({"name": "alt"}))
    cmd = _abfrage()
    r = subprocess.run(cmd, shell=True, cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "demo" in r.stdout and "mbp/t7" in r.stdout and "approved" in r.stdout
    assert "2026-12-21" not in r.stdout and "alt" not in r.stdout


def test_abschnitt_erklaert_protokoll():
    text = _abschnitt()
    for wort in (".claude/workflows/", "_archive", "`by`", "`evidence`", "`reason`", "`at`"):
        assert wort in text, wort
