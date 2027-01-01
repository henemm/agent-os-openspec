"""bash_gate: Ein Suchausdruck wie '^X_API_KEY=' ist kein eingetragener Schluessel (#1761).

Das schliessende Anfuehrungszeichen des Suchausdrucks galt als oeffnendes, der
Befehlstext bis zum naechsten Anfuehrungszeichen als Wert. `bash_gate.py` laeuft
als Unterprozess mit echtem Payload. Alle Werte sind erfunden.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

BASH_GATE = Path(__file__).resolve().parent.parent / "core" / "hooks" / "bash_gate.py"

NAMES = {"api_key": "RESEND_API_KEY", "password": "DB_PASSWORD"}

# {n} = Variablenname; kein Befehl enthaelt einen Wert.
SEARCHES = {
    "ticket_beispiel": "grep -c '^{n}=' datei.txt; grep -c '^ANDERE=' b.txt",
    "doppelte_zeichen": 'grep -c "^{n}=" datei.txt; grep -c "^ANDERE=" b.txt',
    "gemischte_zeichen": "grep -c '^{n}=' datei.txt | tee \"zahl.txt\"",
    "strichpunkt_direkt": "grep -q '^{n}='; grep -c '^ANDERE=' b.txt",
    "pipe_direkt": "grep '^{n}='|cut -d= -f1 | grep 'X'",
    "und_direkt": "grep -q '^{n}='&& echo 'gefunden'",
    "klammer_direkt": "x=$(ssh h cat liste.txt | grep '^{n}=') && echo 'gefunden'",
    "umleitung_direkt": "grep '^{n}='>treffer.txt datei.txt; echo 'fertig'",
    "naechste_zeile": "grep -c '^{n}=' \\\n  datei.txt\necho 'fertig'",
    "case_muster": 'case "$z" in "{n}="*) echo "gefunden";; esac',
    "python_liste": "python3 - <<'EOF'\nnamen = [\"{n}=\",\n          \"ANDERE=\"]\nEOF",
    "python_startswith": "python3 - <<'EOF'\nif z.startswith('{n}='): print('ja')\nEOF",
    "ticket_text": "cat > text.md <<'EOF'\nGeht's? `grep -c '^{n}=' datei.txt; grep -c '^ANDERE=' b.txt`\nEOF",
}

# Wirklich eingetragene Werte, auch neben einem Suchausdruck.
VALUES = {
    "einfach": "{n}='erfundenerwert1234'",
    "doppelt": '{n}="erfundenerwert1234"',
    "export": "export {n}='erfundenerwert1234' && ./start.sh",
    "leerraum_vor_wert": "{n} = 'erfundenerwert1234'",
    "wert_mit_leerzeichen": "{n}='mein erfundener langer satz'",
    "wert_mit_strichpunkt": "{n}='erfunden; 1234 wert'",
    "sonderzeichen_am_anfang": "{n}=')erfunden1234'",
    "strichpunkt_am_anfang": "{n}=';erfunden1234'",
    "in_bash_c": "bash -c \"export {n}='erfundenerwert1234'; ./start.sh\"",
    "in_ssh": "ssh h '{n}=\"erfundenerwert1234\" ./start.sh'",
    "nach_suchausdruck": "grep -c '^{n}=' datei.txt; {n}='erfundenerwert1234' ./start.sh",
    "vor_suchausdruck": "{n}='erfundenerwert1234' ./start.sh; grep -c '^{n}=' datei.txt",
    "in_heredoc": "cat > einstellungen.sh <<'EOF'\n# geht's\n{n}='erfundenerwert1234'\nEOF",
    "python_heredoc": "python3 - <<'EOF'\nverbinde({n}='erfundenerwert1234')\nEOF",
}


def _gate(command: str, project: Path) -> subprocess.CompletedProcess:
    (project / ".claude").mkdir()
    (project / ".git").mkdir()
    env = {k: v for k, v in os.environ.items()
           if k not in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK", "CLAUDE_TOOL_INPUT")}
    env["CLAUDE_PROJECT_DIR"] = str(project)
    return subprocess.run(
        [sys.executable, str(BASH_GATE)],
        input=json.dumps({"tool_name": "Bash", "tool_input": {"command": command}}),
        cwd=str(project), env=env, capture_output=True, text=True, timeout=60,
    )


@pytest.mark.parametrize("kind", NAMES)
@pytest.mark.parametrize("case", SEARCHES)
def test_search_expression_is_allowed(tmp_path, case, kind):
    r = _gate(SEARCHES[case].replace("{n}", NAMES[kind]), tmp_path)
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize("kind", NAMES)
@pytest.mark.parametrize("case", VALUES)
def test_written_value_stays_blocked(tmp_path, case, kind):
    r = _gate(VALUES[case].replace("{n}", NAMES[kind]), tmp_path)
    assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
    assert "Hardcoded hardcoded" in r.stderr, r.stderr
