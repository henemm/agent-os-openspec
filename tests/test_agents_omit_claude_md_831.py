"""Tests fuer Issue #831 und #833: Teilagenten starten ohne CLAUDE.md (omitClaudeMd).

Specs: docs/specs/fast/token-spec-freigabe-831.md,
       docs/specs/fast/omitclaudemd-agenten-833.md (AC-1..AC-3).

AC-1: Jeder Agent in core/agents (Quelle und Generat .claude/agents) ist in der
      Entscheidungstabelle unten genau einmal entschieden. Umgestellte tragen
      `omitClaudeMd: true` (bool), Ausgenommene tragen das Feld nicht. Ein neuer
      Agent ohne Entscheidung laesst den Test fehlschlagen.
AC-2: Umgestellte Agenten mit Lese-Schritt (inkl. ios implementation-validator
      und test-runner) haben einen Abschnitt "Projektregeln": CLAUDE.md und
      CLAUDE.local.md lesen, Geraete-Regel (nur Simulator), kein Commit/Push.
AC-3: Frontmatter bleibt gueltiges YAML mit name, tools (Core zusaetzlich model).
"""

import re
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
CORE_DIR = REPO_ROOT / "core" / "agents"
GEN_DIR = REPO_ROOT / ".claude" / "agents"
IOS_DIR = REPO_ROOT / "modules" / "ios-swiftui" / "agents"
LOCATIONS = {"quelle": CORE_DIR, "generat": GEN_DIR}
GEN_MARKER = "generated from core/agents"

# --- Entscheidungstabelle (#833) -------------------------------------------
OMIT_WITH_RULES = {
    "developer-agent": "schreibt Code nach freigegebener Spec; Projektregeln reichen (#831)",
    "implementation-validator": "prueft Umsetzung gegen Spec (#831)",
    "docs-updater": "pflegt Doku nach Projektregeln (#831)",
    "analysis-challenger": "prueft eine Analyse, schreibt nichts",
    "bug-intake": "Aufnahme und Duplikatsuche, kein Code",
    "test-runner": "fuehrt Tests aus; Testbefehle aus Projekt-CLAUDE.md, Geraete-Regel",
    "user-story-planner": "Nutzerbedarf, keine Technik",
    "bug-investigator": "entwirft Fixes; Server-Konventionen im Agenten (#848)",
    "feature-planner": "plant Umsetzung; Server-Konventionen im Agenten (#848)",
    "spec-writer": "legt fest, was gebaut wird; Server-Konventionen im Agenten (#848)",
}
OMIT_NO_RULES = {
    "po-briefer": "Briefing aus Issue, kein Projektkontext noetig (#831)",
    "external-validator": "absichtlich blind (nur Spec und laufende App)",
    "fresh-eyes-inspector": "absichtlich ohne Kontext (nur Screenshot)",
    "spec-validator": "Formpruefung einer Spec-Datei",
}
EXCLUDED: dict = {  # neue Ausnahmen mit Grund eintragen
    "leitstand": "eigene Hauptsitzung (#1208), braucht CLAUDE.md, kein omitClaudeMd",
}

IOS_WITH_RULES = [
    "implementation-validator", "test-runner",
    # #848: Planer mit Server-Konventionen, App-Code-Agenten ohne
    "bug-investigator", "feature-planner",
    "localizer", "mock-data-generator", "ui-test-debugger",
]
IOS_EXCLUDED: dict = {}  # seit #848 leer


def _split(path: Path):
    text = path.read_text(encoding="utf-8")
    parts = text.split("---", 2)
    assert len(parts) == 3 and parts[0].strip() == "", f"{path}: kein Frontmatter"
    return parts[1], parts[2]


def _frontmatter(path: Path) -> dict:
    fm_text, _ = _split(path)
    fm = yaml.safe_load(fm_text)
    assert isinstance(fm, dict), f"{path}: Frontmatter ist kein Mapping"
    return fm


def _core_agent_files():
    """Alle Core-Agenten in Quelle und Generat (nur aus core erzeugte Dateien)."""
    files = [pytest.param(p, id=f"quelle-{p.stem}") for p in sorted(CORE_DIR.glob("*.md"))]
    for p in sorted(GEN_DIR.glob("*.md")):
        if GEN_MARKER in p.read_text(encoding="utf-8"):
            files.append(pytest.param(p, id=f"generat-{p.stem}"))
    return files


def _cases(agents):
    return [
        pytest.param(LOCATIONS[loc] / f"{name}.md", id=f"{loc}-{name}")
        for loc in LOCATIONS
        for name in agents
    ]


# --- Tabelle selbst ----------------------------------------------------------
def test_decision_table_consistent():
    """Listen sind disjunkt, Gruende nicht leer."""
    groups = [set(OMIT_WITH_RULES), set(OMIT_NO_RULES), set(EXCLUDED)]
    for i, a in enumerate(groups):
        for b in groups[i + 1:]:
            assert not (a & b), f"Agent mehrfach entschieden: {sorted(a & b)}"
    for table in (OMIT_WITH_RULES, OMIT_NO_RULES, EXCLUDED, IOS_EXCLUDED):
        for name, reason in table.items():
            assert reason.strip(), f"{name}: Grund fehlt"


def test_generat_covers_core():
    """Jeder Core-Agent hat ein Generat."""
    core = {p.stem for p in CORE_DIR.glob("*.md")}
    gen = {
        p.stem for p in GEN_DIR.glob("*.md")
        if GEN_MARKER in p.read_text(encoding="utf-8")
    }
    assert core == gen, f"Quelle/Generat weichen ab: {sorted(core ^ gen)}"


# --- AC-1 --------------------------------------------------------------------
@pytest.mark.parametrize("path", _core_agent_files())
def test_ac1_decision_and_omit_flag(path):
    """AC-1: jeder Core-Agent entschieden; OMIT_* mit omitClaudeMd: true, EXCLUDED ohne."""
    name = path.stem
    hits = [n for n, t in (("OMIT_WITH_RULES", OMIT_WITH_RULES),
                           ("OMIT_NO_RULES", OMIT_NO_RULES),
                           ("EXCLUDED", EXCLUDED)) if name in t]
    assert hits, f"{path}: Entscheidung fehlt fuer Agent '{name}' (in Test-Tabelle eintragen)"
    assert len(hits) == 1, f"{path}: mehrfach entschieden: {hits}"
    fm = _frontmatter(path)
    if hits[0] == "EXCLUDED":
        assert "omitClaudeMd" not in fm, f"{path}: ausgenommen, darf omitClaudeMd nicht tragen"
    else:
        assert fm.get("omitClaudeMd") is True, f"{path}: omitClaudeMd: true fehlt"


@pytest.mark.parametrize("name", IOS_WITH_RULES)
def test_ac1_ios_omit_flag(name):
    """AC-1/AC-2: ios-Agenten mit Lese-Schritt tragen omitClaudeMd: true."""
    path = IOS_DIR / f"{name}.md"
    assert _frontmatter(path).get("omitClaudeMd") is True, f"{path}: omitClaudeMd: true fehlt"


def test_ac1_ios_every_agent_decided():
    """#848 AC-1: jeder ios-Agent ist entschieden (neuer ios-Agent faellt auf)."""
    ios = {p.stem for p in IOS_DIR.glob("*.md")}
    decided = set(IOS_WITH_RULES) | set(IOS_EXCLUDED)
    assert ios == decided, f"ios-Agenten ohne/mit veralteter Entscheidung: {sorted(ios ^ decided)}"


@pytest.mark.parametrize("name", sorted(IOS_EXCLUDED))
def test_ac1_ios_excluded_no_flag(name):
    """Ausgenommene ios-Agenten tragen omitClaudeMd nicht."""
    path = IOS_DIR / f"{name}.md"
    assert "omitClaudeMd" not in _frontmatter(path), f"{path}: darf omitClaudeMd nicht tragen"


# --- AC-2 --------------------------------------------------------------------
def _projektregeln_section(body: str) -> str:
    m = re.search(r"^(#{1,6})\s+[^\n]*Projektregeln[^\n]*$", body, re.MULTILINE)
    assert m, "Abschnitt 'Projektregeln' (Ueberschrift) fehlt"
    level = len(m.group(1))
    rest = body[m.end():]
    nxt = re.search(rf"^#{{1,{level}}}\s", rest, re.MULTILINE)
    return rest[: nxt.start()] if nxt else rest


def _rules_cases():
    cases = _cases(OMIT_WITH_RULES)
    cases += [pytest.param(IOS_DIR / f"{n}.md", id=f"ios-{n}") for n in IOS_WITH_RULES]
    return cases


@pytest.mark.parametrize("path", _rules_cases())
def test_ac2_projektregeln_section(path):
    """AC-2: Lese-Schritt CLAUDE.md + CLAUDE.local.md, Geraete-Regel, Commit/Push-Verbot."""
    _, body = _split(path)
    try:
        section = _projektregeln_section(body)
    except AssertionError as exc:
        pytest.fail(f"{path}: {exc}")
    low = section.lower()
    assert "CLAUDE.md" in section, f"{path}: Lese-Schritt CLAUDE.md fehlt"
    assert "CLAUDE.local.md" in section, f"{path}: Hinweis CLAUDE.local.md fehlt"
    assert "lies" in low or "lesen" in low, f"{path}: Lese-Anweisung fehlt"
    assert re.search(r"ger(ä|ae)t", low), f"{path}: Geraete-Regel fehlt"
    assert "simulator" in low, f"{path}: Simulator-Hinweis fehlt"
    assert "commit" in low, f"{path}: Commit-Verbot fehlt"
    assert "push" in low, f"{path}: Push-Verbot fehlt"


# --- AC-3 --------------------------------------------------------------------
@pytest.mark.parametrize("path", _core_agent_files())
def test_ac3_core_frontmatter_fields(path):
    """AC-3: Core-Frontmatter gueltiges YAML mit name, model, tools."""
    fm = _frontmatter(path)
    for key in ("name", "model", "tools"):
        assert fm.get(key), f"{path}: Pflichtfeld {key} fehlt"


@pytest.mark.parametrize("path", sorted(IOS_DIR.glob("*.md")), ids=lambda p: f"ios-{p.stem}")
def test_ac3_ios_frontmatter_fields(path):
    """AC-3: ios-Frontmatter gueltiges YAML mit name, tools."""
    fm = _frontmatter(path)
    for key in ("name", "tools"):
        assert fm.get(key), f"{path}: Pflichtfeld {key} fehlt"
