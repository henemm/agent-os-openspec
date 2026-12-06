"""Ablaufschritte aus Befehlstexten extrahieren (Issue #740, Gegenprüfung alt/neu).

Je Befehl (`core/commands/<name>.md`) vier sortierte Mengen:

- ``workflow``: Unterkommandos von `workflow.py` (`workflow.py <wort>`, `$WF <wort>`;
  in `workflow.py batch …`-Zeilen zusätzlich das Wort nach jedem ` -- `).
- ``agent``: Typen aus `Agent(subagent_type="…")` (Platzhalter wie `<name>` zählen nicht).
- ``skill``: Skill-Selbstaufrufe („Skill `NN-name`“, „Rufe den Skill `NN-name`“) und
  `workflow.py chain NN-name` (der Aufruf übergibt an genau diesen Skill).
- ``script``: weitere Skript-Aufrufe (`…/hooks/<name>.py`, `…/scripts/<name>.py`,
  `${_H}/<name>.py`, `$_H/<name>.py`), ohne `workflow.py`.

Die Baseline `tests/fixtures/ablauf_740.json` (Stand 4.37.0) wird mit derselben
Funktion erzeugt: `python3 tests/_ablauf_740.py --write`.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
COMMANDS = REPO_ROOT / "core" / "commands"
FIXTURE = REPO_ROOT / "tests" / "fixtures" / "ablauf_740.json"

KINDS = ("workflow", "agent", "skill", "script")

_WF_RE = re.compile(r"(?:workflow\.py|\$WF|\$\{WF\})\s+([a-z][a-z0-9-]+)")
_BATCH_RE = re.compile(r"workflow\.py\s+batch\b([^\n]*)")
_BATCH_SUB_RE = re.compile(r"\s--\s+([a-z][a-z0-9-]+)")
_AGENT_RE = re.compile(r"subagent_type\s*=\s*\\?[\"']([A-Za-z][\w:.-]*)\\?[\"']")
_SKILL_RE = re.compile(r"[Ss]kill\s+`/?(\d{2}-[a-z0-9-]+)`")
_CHAIN_RE = re.compile(r"workflow\.py\s+chain\s+`?/?(\d{2}-[a-z0-9-]+)")
_SCRIPT_RE = re.compile(r"(?:(?:hooks|scripts)/|\$\{_H\}/|\$_H/)([a-z_][a-z0-9_]*)\.py\b")


def extract(text: str) -> "dict[str, list[str]]":
    """Ablaufschritte eines Befehlstexts, je Art sortiert und ohne Dubletten."""
    found: "dict[str, set[str]]" = {k: set() for k in KINDS}
    found["workflow"].update(_WF_RE.findall(text))
    for rest in _BATCH_RE.findall(text):
        found["workflow"].update(_BATCH_SUB_RE.findall(" " + rest))
    found["agent"].update(_AGENT_RE.findall(text))
    found["skill"].update(_SKILL_RE.findall(text))
    found["skill"].update(_CHAIN_RE.findall(text))
    found["script"].update(n for n in _SCRIPT_RE.findall(text) if n != "workflow")
    return {k: sorted(v) for k, v in found.items()}


def extract_all(commands_dir: Path = COMMANDS) -> "dict[str, dict[str, list[str]]]":
    """Je Befehl (Dateiname ohne `.md`) die Ablaufschritte."""
    return {p.stem: extract(p.read_text(encoding="utf-8"))
            for p in sorted(commands_dir.glob("*.md"))}


def load_baseline() -> "dict[str, dict[str, list[str]]]":
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def main(argv: "list[str]") -> int:
    data = extract_all()
    text = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if "--write" in argv:
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
