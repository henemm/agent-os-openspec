"""Tests fuer Issue #831: Teilagenten starten ohne CLAUDE.md (omitClaudeMd).

Spec: docs/specs/fast/token-spec-freigabe-831.md (AC-1, AC-2).

AC-1: Die vier Fast-Track-Agenten tragen in Quelle (core/agents) und Generat
      (.claude/agents) `omitClaudeMd: true`; das Frontmatter bleibt gueltiges
      YAML mit name, model, tools.
AC-2: developer-agent, implementation-validator, docs-updater haben einen
      Abschnitt "Projektregeln": Projekt-CLAUDE.md lesen, Geraete-Regel (nur
      Simulator), kein Commit/Push.
"""

import re
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
LOCATIONS = {
    "quelle": REPO_ROOT / "core" / "agents",
    "generat": REPO_ROOT / ".claude" / "agents",
}
AGENTS = ["developer-agent", "implementation-validator", "po-briefer", "docs-updater"]
AGENTS_WITH_RULES = ["developer-agent", "implementation-validator", "docs-updater"]


def _split(path: Path):
    text = path.read_text(encoding="utf-8")
    parts = text.split("---", 2)
    assert len(parts) == 3 and parts[0].strip() == "", f"{path}: kein Frontmatter"
    return parts[1], parts[2]


def _cases(agents):
    return [
        pytest.param(LOCATIONS[loc] / f"{name}.md", id=f"{loc}-{name}")
        for loc in LOCATIONS
        for name in agents
    ]


@pytest.mark.parametrize("path", _cases(AGENTS))
def test_ac1_frontmatter_omit_claude_md(path):
    """AC-1: gueltiges YAML, Pflichtfelder, omitClaudeMd: true (bool)."""
    fm_text, _ = _split(path)
    fm = yaml.safe_load(fm_text)
    assert isinstance(fm, dict), f"{path}: Frontmatter ist kein Mapping"
    for key in ("name", "model", "tools"):
        assert fm.get(key), f"{path}: Pflichtfeld {key} fehlt"
    assert fm.get("omitClaudeMd") is True, f"{path}: omitClaudeMd: true fehlt"


def _projektregeln_section(body: str) -> str:
    m = re.search(r"^(#{1,6})\s+[^\n]*Projektregeln[^\n]*$", body, re.MULTILINE)
    assert m, "Abschnitt 'Projektregeln' (Ueberschrift) fehlt"
    level = len(m.group(1))
    rest = body[m.end():]
    nxt = re.search(rf"^#{{1,{level}}}\s", rest, re.MULTILINE)
    return rest[: nxt.start()] if nxt else rest


@pytest.mark.parametrize("path", _cases(AGENTS_WITH_RULES))
def test_ac2_projektregeln_section(path):
    """AC-2: Lese-Schritt CLAUDE.md, Geraete-Regel, Commit/Push-Verbot."""
    _, body = _split(path)
    section = _projektregeln_section(body)
    low = section.lower()
    assert "CLAUDE.md" in section, f"{path}: Lese-Schritt CLAUDE.md fehlt"
    assert "lies" in low or "lesen" in low, f"{path}: Lese-Anweisung fehlt"
    assert re.search(r"ger(ä|ae)t", low), f"{path}: Geraete-Regel fehlt"
    assert "simulator" in low, f"{path}: Simulator-Hinweis fehlt"
    assert "commit" in low, f"{path}: Commit-Verbot fehlt"
    assert "push" in low, f"{path}: Push-Verbot fehlt"
