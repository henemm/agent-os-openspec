"""#1617: alter Dirigenten-Dienst (17 Module, Takt-Skript, Hook dirigent_sitzung) ist entfernt.

Spec: docs/specs/fast/dirigent-abbau-4.md (AC-1, AC-2, AC-3, AC-5).

Die Bleibe-Module `dirigent_auslastung`, `dirigent_messung`, `dirigent_rechner` bleiben und
muessen ohne die alten Module importierbar sein. Kein echtes herdr, kein gh, kein Netz.
"""

import ast
import importlib
import warnings
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS))
SELF = Path(__file__).resolve()

GELOESCHT = ["dirigent"] + [f"dirigent_{t}" for t in (
    "abnahme", "abschluss", "ausfall", "dienst", "epic", "fehlstart", "fenster", "lagebild",
    "leiste", "limit", "po", "probe", "registrierung", "sitzung", "stoerung", "wiederholung")]
BLEIBE = ["dirigent_auslastung", "dirigent_messung", "dirigent_rechner"]

# Modulnamen als Wort, Datei- oder Importverweis (nicht das Wort "Dirigent" an sich).
MUSTER = re.compile(
    r"\bdirigent_(?:abnahme|abschluss|ausfall|dienst|epic|fehlstart|fenster|lagebild|leiste"
    r"|limit|po|probe|registrierung|sitzung|stoerung|wiederholung)\b"
    r"|\bdirigent\.py\b|\bimport dirigent\b|\bfrom dirigent import\b|dirigent-takt"
    r"|dirigent_uebernehmen|_normalize_dirigent")
# Der Befehl /dirigent faellt in AC-4 (eigener Teil der Spec), nicht unter diesen Test.
BEFEHL = {ROOT / "core" / "commands" / "dirigent.md"}


# --- AC-1: Module, Tests und Verweise im lebenden Code ---------------------------------

def test_ac1_module_geloescht():
    # GIVEN Framework nach dem Abbau WHEN core/hooks geprueft THEN keines der 17 Module uebrig
    uebrig = [m for m in GELOESCHT if (HOOKS / f"{m}.py").exists()]
    assert len(GELOESCHT) == 17
    assert not uebrig, f"noch vorhanden: {uebrig}"


def _lebende_dateien() -> list:
    dateien = [ROOT / "setup.py"] if (ROOT / "setup.py").exists() else []
    for ordner in ("core", "scripts", "hooks"):
        dateien += [p for p in (ROOT / ordner).rglob("*") if p.is_file()
                    and "__pycache__" not in p.parts and "node_modules" not in p.parts]
    return [p for p in dateien if p not in BEFEHL]


def test_ac1_keine_verweise_im_lebenden_code():
    # GIVEN core, scripts, hooks, setup.py WHEN nach den Modulnamen gesucht THEN kein Treffer
    treffer = []
    for p in _lebende_dateien():
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for nr, zeile in enumerate(text.splitlines(), 1):
            if MUSTER.search(zeile):
                treffer.append(f"{p.relative_to(ROOT)}:{nr}")
    assert not treffer, f"Verweise auf alte Module: {treffer[:20]}"


def _baum(quelltext: str):
    with warnings.catch_warnings():  # fremde Testdateien mit ungueltigen Escapes
        warnings.simplefilter("ignore", SyntaxWarning)
        return ast.parse(quelltext)


def _importierte_module(quelltext: str) -> set:
    namen = set()
    for k in ast.walk(_baum(quelltext)):
        if isinstance(k, ast.Import):
            namen |= {a.name.split(".")[-1] for a in k.names}
        elif isinstance(k, ast.ImportFrom) and k.module:
            namen.add(k.module.split(".")[-1])
        elif isinstance(k, ast.Call) and k.args and isinstance(k.args[0], ast.Constant):
            ruf = k.func.attr if isinstance(k.func, ast.Attribute) else getattr(k.func, "id", "")
            if ruf in ("import_module", "__import__") and isinstance(k.args[0].value, str):
                namen.add(k.args[0].value.split(".")[-1])
    return namen


def _skriptpfade(quelltext: str) -> set:
    """String-Konstanten, die ein geloeschtes Modul oder das Takt-Skript als Datei nennen."""
    out = set()
    for k in ast.walk(_baum(quelltext)):
        if isinstance(k, ast.Constant) and isinstance(k.value, str):
            if "dirigent-takt.sh" in k.value or any(
                    re.search(rf"(?:^|/){m}\.py\b", k.value) for m in GELOESCHT):
                out.add(k.value)
    return out


def test_ac1_keine_tests_der_alten_module():
    # GIVEN tests/ WHEN Importe und Skriptpfade geprueft THEN kein Test laedt ein altes Modul
    befund = {}
    for p in sorted((ROOT / "tests").rglob("*.py")):
        if p.resolve() == SELF or "__pycache__" in p.parts:
            continue
        quelltext = p.read_text(encoding="utf-8")
        alt = sorted(_importierte_module(quelltext) & set(GELOESCHT)) + sorted(_skriptpfade(quelltext))
        if alt:
            befund[p.name] = alt
    assert not befund, f"Tests haengen an alten Modulen: {befund}"


def test_ac1_takt_skript_entfernt():
    assert not (ROOT / "scripts" / "dirigent-takt.sh").exists()


# --- AC-2: Hook-Konfiguration -----------------------------------------------------------

def _befehle(daten) -> list:
    return [h.get("command", "") for gruppen in daten.get("hooks", {}).values()
            for g in gruppen for h in g.get("hooks", [])]


@pytest.mark.parametrize("datei", ["hooks/hooks.json", ".claude/settings.json"])
def test_ac2_hook_konfiguration_ohne_dirigent_sitzung(datei):
    # GIVEN Hook-Konfiguration WHEN als JSON gelesen THEN gueltig und ohne dirigent_sitzung
    daten = json.loads((ROOT / datei).read_text(encoding="utf-8"))
    befehle = _befehle(daten)
    assert befehle, f"{datei}: keine Hook-Eintraege mehr gefunden"
    assert not [b for b in befehle if "dirigent_sitzung" in b]
    assert "dirigent_sitzung" not in (ROOT / datei).read_text(encoding="utf-8")


@pytest.mark.parametrize("datei", ["hooks/hooks.json", ".claude/settings.json"])
def test_ac2_uebrige_hooks_bleiben(datei):
    # GIVEN Hook-Konfiguration WHEN Nachbarn des alten Eintrags geprueft THEN noch registriert
    befehle = " ".join(_befehle(json.loads((ROOT / datei).read_text(encoding="utf-8"))))
    for hook in ("phase_listener.py", "plugin_refresh.py", "herdr_needs_you.py"):
        assert hook in befehle, f"{datei}: {hook} fehlt"


# --- AC-3: hook_utils -----------------------------------------------------------------

def test_ac3_hook_utils_ohne_dirigent_funktionen(monkeypatch):
    # GIVEN hook_utils WHEN frisch importiert THEN ohne Fehler und ohne die zwei Funktionen
    # monkeypatch stellt das Originalmodul danach wieder her (sonst Reihenfolge-Fehler in
    # Tests, die hook_utils patchen, etwa test_state_write_lock_859)
    monkeypatch.delitem(sys.modules, "hook_utils", raising=False)
    hu = importlib.import_module("hook_utils")
    assert not hasattr(hu, "dirigent_uebernehmen")
    assert not hasattr(hu, "_normalize_dirigent")


def test_ac3_auftrag_uebrige_felder_unveraendert(tmp_path):
    # GIVEN Auftrag mit allen Feldern WHEN geschrieben und gelesen THEN uebrige Felder gleich
    import hook_utils as hu
    daten = {"issues": [{"n": 7, "status": "open"}, {"n": 8, "status": "done"}],
             "autark": True, "note": "Notiz", "spur": "",
             "handoff": {"issue": 7, "mode": "herdr", "at": "2026-12-25T10:00:00"},
             "dirigent": {"epic": 881, "repo": "henemm/x", "plaetze": {"iMac": 5}}}
    hu.write_auftrag(tmp_path, daten)
    gelesen = hu.read_auftrag(tmp_path)
    assert gelesen is not None
    assert gelesen["issues"] == daten["issues"]
    assert gelesen["autark"] is True and gelesen["note"] == "Notiz"
    assert gelesen["handoff"]["issue"] == 7 and gelesen["handoff"]["mode"] == "herdr"


# --- AC-5: Bleibe-Module und conftest ----------------------------------------------------

@pytest.mark.parametrize("modul", BLEIBE)
def test_ac5_bleibe_module_importierbar(modul, monkeypatch):
    # GIVEN geloeschte alte Module WHEN Bleibe-Modul frisch importiert THEN ohne Fehler
    assert (HOOKS / f"{modul}.py").exists()
    monkeypatch.delitem(sys.modules, modul, raising=False)
    importlib.import_module(modul)


def test_ac5_bleibe_module_ohne_alte_importe():
    for modul in BLEIBE:
        alt = _importierte_module((HOOKS / f"{modul}.py").read_text(encoding="utf-8")) & set(GELOESCHT)
        assert not alt, f"{modul} importiert {sorted(alt)}"


def test_ac5_conftest_haengt_nicht_an_alten_modulen():
    quelltext = (ROOT / "tests" / "conftest.py").read_text(encoding="utf-8")
    assert not (_importierte_module(quelltext) & set(GELOESCHT))
    assert not MUSTER.search(quelltext)


# --- AC-4: Befehl /dirigent entfernt, Alias-Kopien raeumt --refresh-aliases ab -----------

def test_ac4_befehl_und_skill_entfernt():
    assert not (ROOT / "core" / "commands" / "dirigent.md").exists()
    assert not (ROOT / "skills" / "dirigent").exists()


def test_ac4_refresh_aliases_kennt_dirigent_als_entfernt():
    import alias_sync
    assert "dirigent" in alias_sync.REMOVED_SKILLS
