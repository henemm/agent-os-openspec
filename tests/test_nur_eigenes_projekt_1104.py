"""Start-Hinweis der neuen Herdr-App: Anweisung „nur das eigene Projekt“ (#1104)."""

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

import herdr_env  # noqa: E402

REPO = "/Users/x/Developer/mein-repo"


@pytest.fixture
def hc(monkeypatch):
    monkeypatch.setenv("HC_TERMINAL_ID", "t5")
    monkeypatch.delenv("HERDR_ENV", raising=False)
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)


def test_ac1_regel_und_gefilterter_befehl(hc, monkeypatch):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", REPO)
    text = herdr_env.start_hinweis()
    assert "nur das eigene Projekt" in text.lower() or "Nur das eigene Projekt" in text
    assert "hc ls --json" in text and "jq" in text and "select" in text


def test_ac2_worktree_pfad_wird_zum_haupt_ordner(hc, monkeypatch):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", REPO + "/.claude/worktrees/fuchs")
    text = herdr_env.start_hinweis()
    assert f'"{REPO}"' in text and "/.claude/worktrees/" not in text


def test_ac2_ohne_env_dient_arbeitsordner(hc, monkeypatch):
    # kurzer Ordner: der Hinweis ist auf 800 Zeichen begrenzt (#1104, #1673)
    import tempfile
    kurz = Path(tempfile.mkdtemp(dir="/tmp"))
    try:
        monkeypatch.chdir(kurz)
        text = herdr_env.start_hinweis()
        assert str(kurz.resolve()) in text or str(kurz) in text
    finally:
        monkeypatch.chdir("/")
        kurz.rmdir()


def test_ac3_ausnahme_po_nennt_sitzung(hc, monkeypatch):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", REPO)
    assert "PO nennt" in herdr_env.start_hinweis()


def test_ac4_worst_case_hoechstens_800(monkeypatch):
    monkeypatch.setenv("HC_TERMINAL_ID", "t" * 128)
    monkeypatch.delenv("HERDR_ENV", raising=False)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", "/" + "p" * 150 + "/.claude/worktrees/x")
    assert 0 < len(herdr_env.start_hinweis()) <= 800


@pytest.mark.parametrize("datei", [
    "test_umgebung_banner_1115.py", "test_space_close_nur_mit_id_1254.py",
    "test_alte_befehle_entfernt_1387.py"])
def test_ac4_pins_stehen_auf_800(datei):
    quelle = (REPO_ROOT / "tests" / datei).read_text()
    assert "<= 800" in quelle and "<= 600" not in quelle
