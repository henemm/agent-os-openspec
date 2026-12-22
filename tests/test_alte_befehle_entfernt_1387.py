"""#1387: Texte und Einstellungen des alten herdr sind bereinigt.

Prueft per Grep, dass Befehlstexte, Doku, Kommentare und Einstellungen keine
Befehle des abgeschalteten alten herdr mehr nennen (AC-1, 2, 3, 4, 5, 7).
"""

import ast
import importlib
import re
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "core" / "hooks"

ALT_MUSTER = re.compile(r"herdr (agent|workspace|pane|tab)|HERDR_AUTO_CLEAR|HERDR_PANE_ID")


def _lies(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


# --- AC-1: Rollenbefehle schliessen nur per `hc kill` ---------------------

AC1_DATEIEN = [
    "core/commands/bauen.md",
    "core/commands/klaeren.md",
    "core/commands/pruefen.md",
    "docs/befehle/rollen.md",
]


@pytest.mark.parametrize("rel", AC1_DATEIEN)
def test_ac1_rollen_schliessen_nur_mit_hc_kill(rel):
    text = _lies(rel)
    assert "hc kill" in text, f"{rel}: Schliessweg `hc kill` fehlt"
    assert "herdr pane close" not in text, f"{rel}: nennt noch `herdr pane close`"
    assert "HERDR_PANE_ID" not in text, f"{rel}: nennt noch `HERDR_PANE_ID`"


# --- AC-2: Handoff-Start ohne Tab-/Split-Rueckfall --------------------------

AC2_DATEIEN = [
    "core/commands/60-validate.md",
    "core/commands/80-workflow.md",
    "docs/befehle/60-validate.md",
    "docs/befehle/80-workflow.md",
]

# Formulierungen des alten Rueckfalls: "sonst Tab, Split", "sonst Tab/Split",
# "Rückfall Tab (#694), dann Split".
TAB_SPLIT_MUSTER = re.compile(r"Tab\s*[,/]\s*Split|Rückfall Tab|dann Split", re.IGNORECASE)


@pytest.mark.parametrize("rel", AC2_DATEIEN)
def test_ac2_handoff_start_ohne_tab_split_rueckfall(rel):
    pfad = ROOT / rel
    if not pfad.exists():
        pytest.skip(f"{rel} nicht vorhanden")
    treffer = [
        f"{nr}: {zeile.strip()}"
        for nr, zeile in enumerate(pfad.read_text(encoding="utf-8").splitlines(), 1)
        if TAB_SPLIT_MUSTER.search(zeile)
    ]
    assert not treffer, f"{rel}: Tab-/Split-Rueckfall noch genannt:\n" + "\n".join(treffer)


# --- AC-3: start_hinweis ohne Zweig "altes herdr" ---------------------------


@pytest.fixture
def herdr_env_mod(monkeypatch):
    monkeypatch.syspath_prepend(str(HOOKS))
    for var in ("HERDR_ENV", "HERDR_PANE_ID", "HC_TERMINAL_ID", "HC_TERMINAL_SOCKET"):
        monkeypatch.delenv(var, raising=False)
    # Kein Neu-Import: andere Module halten das geladene herdr_env (Testisolation);
    # start_hinweis() liest die Umgebung erst beim Aufruf.
    yield importlib.import_module("herdr_env")


def _ohne_altbefehle(text: str):
    assert "altes herdr" not in text, text
    assert "herdr workspace" not in text, text
    assert "herdr agent" not in text, text


def test_ac3_herdr_env_ohne_neue_app_gibt_terminal_hinweis(herdr_env_mod, monkeypatch):
    monkeypatch.setenv("HERDR_ENV", "1")
    monkeypatch.setenv("HERDR_PANE_ID", "w1-p1")
    text = herdr_env_mod.start_hinweis()
    _ohne_altbefehle(text)
    assert "gewöhnliches Terminal" in text, text
    assert len(text) <= 600


def test_ac3_ohne_herdr_terminal_hinweis(herdr_env_mod):
    text = herdr_env_mod.start_hinweis()
    _ohne_altbefehle(text)
    assert "gewöhnliches Terminal" in text, text
    assert len(text) <= 600


def test_ac3_neue_app_hoechstens_600_zeichen(herdr_env_mod, monkeypatch):
    monkeypatch.setenv("HC_TERMINAL_ID", "term-1")
    text = herdr_env_mod.start_hinweis()
    assert "herdr workspace" not in text and "herdr agent" not in text, text
    assert len(text) <= 600


# --- AC-4: config.yaml herdr-Abschnitt ohne auto_clear ----------------------


def _herdr_abschnitt() -> str:
    zeilen = _lies("config.yaml").splitlines()
    start = zeilen.index("herdr:")
    block = [zeilen[start]]
    for zeile in zeilen[start + 1:]:
        if zeile and not zeile.startswith((" ", "#")):
            break
        block.append(zeile)
    return "\n".join(block)


def test_ac4_config_herdr_ohne_auto_clear():
    block = _herdr_abschnitt()
    assert "auto_clear" not in block, block
    assert "OPENSPEC_HERDR_AUTO_CLEAR" not in block, block
    assert "report-metadata" not in block, block


def test_ac4_config_herdr_bleibt_wirksam():
    cfg = yaml.safe_load(_lies("config.yaml"))
    assert cfg["herdr"]["enabled"] is True
    assert "auto_clear" not in cfg["herdr"]
    assert cfg["herdr"]["plan_pane"]["machines"]


# --- AC-5: OPENSPEC_HERDR_AUTO_CLEAR verschwunden ---------------------------


def test_ac5_conftest_ohne_auto_clear_variable():
    assert "OPENSPEC_HERDR_AUTO_CLEAR" not in _lies("tests/conftest.py")


def test_ac5_herdr_bridge_kopf_ohne_auto_clear_variable():
    kopf = ast.get_docstring(ast.parse(_lies("core/hooks/herdr_bridge.py"))) or ""
    assert "OPENSPEC_HERDR_AUTO_CLEAR" not in kopf


# --- AC-7: Repo-weiter Grep ------------------------------------------------

AUSGENOMMEN_PRAEFIXE = (
    "docs/artifacts/",
    "docs/context/",
    "docs/specs/",
    "docs/tests/",
    "changes/",
)


def _ausgenommen(rel: str) -> bool:
    if "dirigent" in rel:
        return True
    if rel.startswith(AUSGENOMMEN_PRAEFIXE):
        return True
    if rel == "CHANGELOG.md" or rel.endswith("/CHANGELOG.md"):
        return True
    if rel.startswith("tests/") and rel.endswith(".py"):
        return True
    return False


def test_ac7_kein_altbefehl_ausserhalb_der_ausnahmen():
    dateien = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    treffer = []
    for rel in dateien:
        if _ausgenommen(rel):
            continue
        pfad = ROOT / rel
        if not pfad.is_file():
            continue
        try:
            text = pfad.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for nr, zeile in enumerate(text.splitlines(), 1):
            if ALT_MUSTER.search(zeile):
                treffer.append(f"{rel}:{nr}: {zeile.strip()[:120]}")
    assert not treffer, f"{len(treffer)} Altlasten:\n" + "\n".join(treffer[:80])
