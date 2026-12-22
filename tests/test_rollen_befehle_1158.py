"""Rollen Klären, Bauen, Prüfen: Befehle, Befehlstexte, Anleitung (#1158).

Spec: docs/specs/feat-1158-rollen-uebergabe.md (AC-1, AC-12, AC-13, AC-14, AC-16).

AC-1 prueft das Generat (Skill, Kurzbefehl) gegen die Quelle `core/commands`.
AC-12 bis AC-14 sind Befehlstext-Vertraege: das Verhalten eines Modells laesst sich
nicht automatisch pruefen (Spec, Known Limitations), deshalb wird der Text gelesen.
Gesucht wird zeilenweise nach den tragenden Begriffen samt Verneinung, nicht nach
woertlichen Saetzen, damit die Formulierung frei bleibt.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

import alias_sync  # noqa: E402
import sync_skills  # noqa: E402

ROLES = ("klaeren", "bauen", "pruefen")
NEGATION = re.compile(r"\b(nie|niemals|kein|keine|keinen|keiner|keines|nicht|ohne|"
                      r"verboten|untersagt)\b", re.I)
APPROVAL_WORD = re.compile(r"\bapproved\b", re.I)


def _core(name: str) -> str:
    path = REPO_ROOT / "core" / "commands" / f"{name}.md"
    assert path.is_file(), f"Befehl fehlt: {path}"
    return path.read_text(encoding="utf-8")


def _negated_line(text: str, *needles: str) -> "str | None":
    """Erste Zeile, die alle `needles` (Regex, ohne Gross/Klein) und eine Verneinung enthaelt."""
    for line in text.splitlines():
        if NEGATION.search(line) and all(re.search(n, line, re.I) for n in needles):
            return line
    return None


def _line(text: str, *needles: str) -> "str | None":
    for line in text.splitlines():
        if all(re.search(n, line, re.I) for n in needles):
            return line
    return None


# --- AC-1 -----------------------------------------------------------------


def test_three_role_commands_exist_in_sync():
    """AC-1: Befehl, Skill und Kurzbefehl je Rolle, ohne Abweichung, mit Einstieg und resume."""
    res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                          "--check"], capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stdout + res.stderr
    names = sync_skills.synced_names()
    for role in ROLES:
        assert role in names, (role, names)
        core = _core(role)
        skill_path = REPO_ROOT / "skills" / role / "SKILL.md"
        alias_path = REPO_ROOT / ".claude" / "commands" / f"{role}.md"
        assert skill_path.is_file(), skill_path
        assert alias_path.is_file(), alias_path
        skill = skill_path.read_text(encoding="utf-8")
        alias = alias_path.read_text(encoding="utf-8")
        assert alias == alias_sync.alias_content(role, skill), f"Kurzbefehl {role} veraltet"
        for label, text in (("Befehl", core), ("Skill", skill), ("Kurzbefehl", alias)):
            assert f"/{role} #42" in text, f"{label} {role}: `/{role} #42` fehlt"
            assert "workflow.py resume 42" in text, \
                f"{label} {role}: `workflow.py resume 42` fehlt"


# --- AC-12 ----------------------------------------------------------------


def test_klaeren_text_contract():
    """AC-12: ablauf nur beim vollen Prozess, kurzer Weg, Commit vor Freigabe-Frage,
    Testbefehl und Testumgebung."""
    text = _core("klaeren")
    assert "set-field ablauf rollen" in text, "Kennzeichen wird nicht gesetzt"
    assert "start --type feature" in text, "voller Prozess startet nicht als feature"
    assert _line(text, r"set-field ablauf rollen", r"voll") or _line(
        text, r"voll\w* Prozess"), "ablauf nicht an den vollen Prozess gebunden"
    assert re.search(r"\bDirekt\b", text), "Direkt-Weg fehlt"
    assert re.search(r"Fast[ -]Track", text), "Fast Track fehlt"
    assert re.search(r"kurze[nr]? Weg", text), "kurzer Weg fehlt"
    assert _negated_line(text, r"\bablauf\b", r"(Direkt|Fast[ -]Track|kurze)") or (
        _line(text, r"kurze[nr]? Weg") and _negated_line(text, r"\bablauf\b")), \
        "beim kurzen Weg wird ablauf nicht ausdrücklich ausgelassen"
    commit = _line(text, r"commit", r"\bvor\b", r"Freigabe")
    assert commit, "Commit vor der Freigabe-Frage fehlt"
    assert "set-field test_command" in text, "Testbefehl wird nicht eingetragen"
    assert "set-field test_env" in text, "Testumgebung wird nicht eingetragen"


# --- AC-13 ----------------------------------------------------------------


def test_bauen_pruefen_text_contract():
    """AC-13: bauen ohne Versions-Erhöhung, ohne go-Frage, ohne Commit nach BROKEN;
    pruefen ohne Code-Änderung, mit nicht committeten Dateien und BROKEN-Rückweg."""
    bauen = _core("bauen")
    assert _negated_line(bauen, r"Version"), "bauen verbietet die Versions-Erhöhung nicht"
    assert _negated_line(bauen, r"(`go`|\bgo\b)"), "bauen verbietet die go-Frage nicht"
    assert _negated_line(bauen, r"BROKEN", r"commit"), \
        "bauen verbietet den Commit nach BROKEN nicht"
    assert "phase phase6b_adversary" in bauen, "bauen übergibt nicht an die Prüfung"

    pruefen = _core("pruefen")
    assert _negated_line(pruefen, r"Code"), "pruefen verbietet Code-Änderungen nicht"
    assert re.search(r"(nicht committet|uncommittet|nicht eingecheckt)", pruefen, re.I), \
        "pruefen prüft nicht committete Dateien nicht"
    assert "set-verdict BROKEN" in pruefen, "BROKEN-Rückweg ohne set-verdict"
    assert "--source adversary" in pruefen, "BROKEN ohne Quelle adversary"
    assert "phase phase6_implement" in pruefen, "BROKEN-Rückweg ohne Phase 6"
    assert "/bauen #" in pruefen, "BROKEN-Rückweg nennt /bauen nicht"
    assert "note --offen" in pruefen and "note --datei" in pruefen, "Befunde nicht notiert"

    for name, text in (("bauen", bauen), ("pruefen", pruefen)):
        assert not APPROVAL_WORD.search(text), f"{name} nennt das Freigabe-Wort"


# --- AC-14 ----------------------------------------------------------------


@pytest.mark.parametrize("role", ROLES)
def test_roles_never_start_the_next_one(role):
    """AC-14: kein Start der nächsten Sitzung; mit Auftraggeber melden ohne Freigabe-Wörter
    und schließen, ohne Auftraggeber offen bleiben mit nächstem Befehl."""
    text = _core(role)
    assert _negated_line(text, r"(nächste|Folge)", r"(Sitzung|start)"), \
        f"{role}: Start der nächsten Sitzung nicht verboten"
    assert _negated_line(text, r"handoff") or _negated_line(text, r"model-switch --start"), \
        f"{role}: handoff/model-switch --start nicht ausgeschlossen"
    assert "Auftraggeber" in text, f"{role}: Auftraggeber fehlt"
    assert "hc send" in text, f"{role}: Meldung per hc send fehlt"
    assert "hc kill" in text, f"{role}: Selbstschließen (neue App) fehlt"
    # #1387: altes herdr abgeschaltet, kein `herdr pane close` mehr.
    assert "herdr pane close" not in text, f"{role}: nennt noch altes herdr"
    assert _negated_line(text, r"(Freigabe|Override)") and _line(
        text, r"(Nachricht|Meldung|hc send)", r"(Freigabe|Override|Anhalte)"), \
        f"{role}: Meldung ohne Freigabe-/Override-Wörter nicht verlangt"
    assert _line(text, r"Ohne Auftraggeber", r"offen"), \
        f"{role}: ohne Auftraggeber offen bleiben fehlt"


# --- AC-16 ----------------------------------------------------------------


def test_docs_and_version():
    """AC-16: Anleitung beschreibt Befehle, kurzen Weg, Rückweg; Version ab 4.81.0, überall gleich."""
    rollen = REPO_ROOT / "docs" / "befehle" / "rollen.md"
    assert rollen.is_file(), rollen
    for path in (REPO_ROOT / "docs" / "bedienung.md", rollen):
        text = path.read_text(encoding="utf-8")
        for role in ROLES:
            assert f"/{role}" in text, f"{path.name}: /{role} fehlt"
        assert re.search(r"kurze[nr]? Weg", text), f"{path.name}: kurzer Weg fehlt"
        assert "Rückweg" in text, f"{path.name}: Rückweg fehlt"

    version = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]
    assert tuple(map(int, version.split("."))) >= (4, 81, 0), version
    claude_md = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert f"**Version**: {version}" in claude_md
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "4.81.0" in changelog
    assert "1158" in changelog
