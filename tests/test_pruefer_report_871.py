"""#871: Aufschluesselung der Gegenpruefung (implementation-validator)."""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("pruefer_report", ROOT / "scripts" / "pruefer_report.py")


def _mod():
    mod = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(mod)
    return mod


def _assistant(mid, ts, out, create, tool=None, cmd=""):
    content = []
    if tool:
        content.append({"type": "tool_use", "id": "t" + mid, "name": tool,
                        "input": {"command": cmd} if tool == "Bash" else {"file_path": cmd}})
    return {"type": "assistant", "timestamp": ts, "message": {
        "id": mid, "content": content,
        "usage": {"input_tokens": 1, "output_tokens": out,
                  "cache_creation_input_tokens": create, "cache_read_input_tokens": 1000}}}


def _result(mid, ts, size):
    return {"type": "user", "timestamp": ts, "message": {"content": [
        {"type": "tool_result", "tool_use_id": "t" + mid, "content": "x" * size}]}}


def _write(tmp, name, agent_type, rows):
    sub = tmp / "sess" / "subagents"
    sub.mkdir(parents=True, exist_ok=True)
    (sub / f"{name}.meta.json").write_text(json.dumps({"agentType": agent_type}))
    (sub / f"{name}.jsonl").write_text("\n".join(json.dumps(r) for r in rows))


def _fixture(tmp):
    _write(tmp, "agent-a", "agent-os-openspec:implementation-validator", [
        _assistant("m1", "2026-12-09T10:00:00Z", 100, 10000, "Bash", "git diff HEAD"),
        _result("m1", "2026-12-09T10:00:05Z", 4000),
        _assistant("m2", "2026-12-09T10:00:10Z", 200, 500, "Bash", "sed -n 1,50p f.py"),
        _result("m2", "2026-12-09T10:00:12Z", 2000),
        # Pause 10 min zwischen Assistent-Nachrichten (Tool lief lang): Neuaufbau
        _assistant("m3", "2026-12-09T10:10:12Z", 50, 60000, "Bash", "python3 qa_gate.py --run"),
        _result("m3", "2026-12-09T10:10:13Z", 100),
    ])
    _write(tmp, "agent-b", "developer-agent", [
        _assistant("x1", "2026-12-09T10:00:00Z", 999, 999999),
    ])


def test_aufschluesselung_je_lauf_und_gesamt(tmp_path):
    _fixture(tmp_path)
    res = _mod().analyse([tmp_path])
    assert res["runs"] == 1
    assert res["messages"] == 3
    assert res["output"] == 350
    assert res["create"] == 70500
    assert res["new"] == 350 + 70500 + 3  # input + output + cache_creation
    assert res["gap_create"] == 60000
    assert res["gap_messages"] == 1
    assert res["result_chars"]["git"] == 4000
    assert res["result_chars"]["lesen"] == 2000
    assert res["result_chars"]["tests"] == 100


def test_pause_nur_zwischen_assistent_nachrichten(tmp_path):
    # Langes Tool innerhalb einer Nachricht-Folge zaehlt nicht, wenn die naechste
    # Assistent-Nachricht innerhalb von 300 s nach der vorigen kommt.
    _write(tmp_path, "agent-c", "implementation-validator", [
        _assistant("a1", "2026-12-09T10:00:00Z", 10, 5000, "Bash", "ls"),
        _result("a1", "2026-12-09T10:04:00Z", 10),
        _assistant("a2", "2026-12-09T10:04:59Z", 10, 7000),
    ])
    res = _mod().analyse([tmp_path])
    assert res["gap_messages"] == 0 and res["gap_create"] == 0


def test_bericht_enthaelt_anteile(tmp_path):
    _fixture(tmp_path)
    text = _mod().render(_mod().analyse([tmp_path]))
    assert re.search(r"Neuaufbau nach Pause.*85", text)  # 60000/70853 = 85 %
    assert "git" in text and "lesen" in text


def test_anweisung_kuerzt_ohne_pflichten_zu_verlieren():
    quelle = (ROOT / "core/agents/implementation-validator.md").read_text()
    assert "## Token-Disziplin" in quelle
    for pflicht in ("required-files", "adversary_dialog.py\n", "qa_gate.py --run",
                    "Early-Agreement", "stamp"):
        assert pflicht in quelle or pflicht.strip() in quelle, pflicht
    generat = ROOT / ".claude/agents/implementation-validator.md"
    assert "## Token-Disziplin" in generat.read_text()
    check = subprocess.run([sys.executable, str(ROOT / "scripts/sync_cloud_agents.py"), "--check"],
                           cwd=ROOT, capture_output=True, text=True)
    assert check.returncode == 0, check.stdout[-300:]
    assert quelle.count("**Use structured findings**") == 1
