"""TDD RED — Issue #809: knappe Werkzeug-Ausgaben im developer-agent.

Spec: docs/specs/fast/fix-809-knappe-werkzeugausgaben.md

Doku-Tests: core/agents/developer-agent.md liest betroffene Dateien gezielt (grep -n,
Read mit offset/limit), hat einen Abschnitt "Ausgaben knapp halten" und verbietet `cat`
ganzer Dateien sowie `workflow.py`-Aufrufe ohne Auftrag.

Funktionstests: scripts/tool_output_report.py wertet Subagent-Transcripts unter --root aus
(`*/*/subagents/agent-X.meta.json` + `agent-X.jsonl`), gruppiert Werkzeug-Ausgaben und
filtert nach Agent-Typ (Standard developer) und --since.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEV_AGENT = REPO_ROOT / "core" / "agents" / "developer-agent.md"
SCRIPT = REPO_ROOT / "scripts" / "tool_output_report.py"

BAN_WORDS = re.compile(r"\b(nie|niemals|nicht|kein|keine|keinen|verboten|never|not)\b",
                       re.IGNORECASE)


def _section(text: str, start_pattern: str, end_pattern: str) -> str:
    m = re.search(start_pattern, text, re.MULTILINE)
    assert m, f"Abschnitt {start_pattern!r} fehlt"
    rest = text[m.end():]
    e = re.search(end_pattern, rest, re.MULTILINE)
    return rest[: e.start()] if e else rest


# ---------------------------------------------------------------- Doku: developer-agent.md

def test_verstehen_does_not_demand_full_reading():
    text = DEV_AGENT.read_text()
    sec = _section(text, r"^### 1\. Verstehen", r"^###? ")
    assert "vollstaendig" not in sec.lower() and "vollständig" not in sec.lower(), (
        "Schritt 1 darf nicht mehr verlangen, betroffene Dateien vollstaendig zu lesen")


def test_names_line_range_read():
    text = DEV_AGENT.read_text()
    assert "offset" in text and "limit" in text, "Read mit offset/limit fehlt"


def test_names_grep_n():
    text = DEV_AGENT.read_text()
    assert "grep -n" in text


def test_has_section_ausgaben_knapp_halten():
    text = DEV_AGENT.read_text()
    assert re.search(r"^#{2,4} .*Ausgaben knapp halten", text, re.MULTILINE), (
        "Abschnitt 'Ausgaben knapp halten' fehlt")


def test_cat_lines_carry_ban_word():
    text = DEV_AGENT.read_text()
    lines = [ln for ln in text.splitlines() if re.search(r"`cat\b|\bcat `|\bcat\b.*Datei", ln)]
    assert lines, "developer-agent.md muss `cat` ganzer Dateien ausdruecklich verbieten"
    for ln in lines:
        assert BAN_WORDS.search(ln), f"Zeile erwaehnt cat ohne Verbot: {ln!r}"


def test_workflow_py_lines_carry_ban_word():
    text = DEV_AGENT.read_text()
    lines = [ln for ln in text.splitlines() if "workflow.py" in ln]
    assert lines, "developer-agent.md muss workflow.py-Aufrufe ohne Auftrag verbieten"
    for ln in lines:
        assert BAN_WORDS.search(ln), f"Zeile erwaehnt workflow.py ohne Verbot: {ln!r}"


# ---------------------------------------------------------------- Funktion: tool_output_report.py

READ_FULL = "A" * 300          # Read ohne limit
READ_RANGE = "B" * 120         # Read mit offset/limit
SED_OUT = "C" * 50             # Bash sed -n
WF_OUT_PARTS = ["D" * 40, "E" * 30]   # workflow.py status (Liste von text-Bloecken)
PYTEST_OUT = "F" * 77          # Bash pytest


def _write_agent(root: Path, agent_id: str, agent_type: str, ts: str) -> None:
    sub = root / "proj" / "session-1" / "subagents"
    sub.mkdir(parents=True, exist_ok=True)
    (sub / f"agent-{agent_id}.meta.json").write_text(json.dumps({"agentType": agent_type}))
    uses = [
        ("t1", "Read", {"file_path": "/x/a.py"}),
        ("t2", "Read", {"file_path": "/x/b.py", "offset": 10, "limit": 20}),
        ("t3", "Bash", {"command": "sed -n 1,5p x"}),
        ("t4", "Bash", {"command": "python3 core/hooks/workflow.py status"}),
        ("t5", "Bash", {"command": "python3 -m pytest tests/x.py"}),
    ]
    assistant = {
        "type": "assistant",
        "timestamp": ts,
        "message": {"role": "assistant", "content": [
            {"type": "tool_use", "id": i, "name": n, "input": inp} for i, n, inp in uses]},
    }
    results = [
        {"type": "tool_result", "tool_use_id": "t1", "content": READ_FULL},
        {"type": "tool_result", "tool_use_id": "t2", "content": READ_RANGE},
        {"type": "tool_result", "tool_use_id": "t3", "content": SED_OUT},
        {"type": "tool_result", "tool_use_id": "t4",
         "content": [{"type": "text", "text": t} for t in WF_OUT_PARTS]},
        {"type": "tool_result", "tool_use_id": "t5", "content": PYTEST_OUT},
    ]
    user = {
        "type": "user",
        "timestamp": ts,
        "message": {"role": "user", "content": results},
    }
    (sub / f"agent-{agent_id}.jsonl").write_text(
        json.dumps(assistant) + "\n" + json.dumps(user) + "\n")


def _run(tmp_path: Path, *args: str) -> str:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(tmp_path / "root"), *args],
        cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, f"Exit {proc.returncode}: {proc.stderr}"
    return proc.stdout


def _line(out: str, label: str) -> str:
    hits = [ln for ln in out.splitlines() if label in ln]
    assert hits, f"Gruppe {label!r} fehlt in Ausgabe:\n{out}"
    return hits[0]


def _has_num(line: str, n: int) -> bool:
    return re.search(rf"(?<![\d.,]){n}(?![\d.,]*\d)", line) is not None


def _setup(tmp_path: Path) -> None:
    root = tmp_path / "root"
    _write_agent(root, "dev1", "developer", "2026-12-05T10:00:00.000Z")
    _write_agent(root, "exp1", "Explore", "2026-12-05T10:00:00.000Z")


def test_report_groups_and_counts(tmp_path):
    _setup(tmp_path)
    out = _run(tmp_path)
    expected = {
        "Read ganz": len(READ_FULL),
        "Read Bereich": len(READ_RANGE),
        "Bash sed": len(SED_OUT),
        "Bash workflow/qa_gate": sum(len(p) for p in WF_OUT_PARTS),
        "Bash pytest": len(PYTEST_OUT),
    }
    for label, chars in expected.items():
        ln = _line(out, label)
        assert _has_num(ln, chars), f"{label}: Zeichensumme {chars} fehlt in {ln!r}"
        assert _has_num(ln, 1), f"{label}: Aufrufzahl 1 fehlt in {ln!r}"


def test_report_counts_one_run_and_ignores_other_agent_type(tmp_path):
    _setup(tmp_path)
    out = _run(tmp_path, "--agent", "developer")
    assert "Läufe: 1" in out, out
    # Explore-Agent wuerde Summen verdoppeln
    ln = _line(out, "Read ganz")
    assert not _has_num(ln, 2 * len(READ_FULL)), ln


def test_report_since_filters_runs(tmp_path):
    _setup(tmp_path)
    out = _run(tmp_path, "--since", "2026-12-06")
    assert "Läufe: 0" in out, out
