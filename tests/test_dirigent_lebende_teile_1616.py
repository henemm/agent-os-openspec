"""#1616: Weiterlebende Teile haengen nicht mehr an Modulen des alten Dirigenten.

Spec: docs/specs/fast/dirigent-lebende-teile-1616.md (AC-1 bis AC-4).

Die Tests setzen keine alten Dirigent-Module voraus und gelten auch nach deren Loeschung
(Epic #1156, Schritt 4). `sperre` macht `dirigent*`-Module nicht importierbar und merkt sich
jeden Ladeversuch, auch wenn der Aufrufer den Fehler verschluckt. Alle Daten sind erfunden,
kein echtes herdr, kein gh.
"""

import ast
import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS))

BLEIBE = {"dirigent_auslastung", "dirigent_messung", "dirigent_rechner"}
QUELLORDNER = ("core", "scripts", "modules")


def _ist_dirigent(modul: str) -> bool:
    return modul == "dirigent" or modul.startswith("dirigent_")


# --- Importsperre --------------------------------------------------------------------

class _Sperre:
    """Import-Finder: gesperrte `dirigent*`-Module scheitern, `versuche` haelt sie fest."""

    def __init__(self, erlaubt=()):
        self.erlaubt, self.versuche = set(erlaubt), []

    def find_spec(self, name, path=None, target=None):
        if _ist_dirigent(name) and name not in self.erlaubt:
            self.versuche.append(name)
            raise ModuleNotFoundError(f"gesperrt: {name}", name=name)
        return None


@pytest.fixture
def sperre(monkeypatch):
    def setzen(erlaubt=()):
        for name in [m for m in sys.modules if _ist_dirigent(m)]:
            monkeypatch.delitem(sys.modules, name)
        finder = _Sperre(erlaubt)
        monkeypatch.setattr(sys, "meta_path", [finder] + sys.meta_path)
        return finder
    return setzen


# --- AC-1: Quelltext-Pruefung ----------------------------------------------------------

def _importe(quelltext: str) -> list:
    """(Zeile, Modul) aller Importe, auch in Funktionen und per `import_module`/`__import__`."""
    out = []
    for k in ast.walk(ast.parse(quelltext)):
        if isinstance(k, ast.Import):
            out += [(k.lineno, a.name) for a in k.names]
        elif isinstance(k, ast.ImportFrom):
            if k.module:
                out.append((k.lineno, k.module))
            # Aus einem Ordner (`from core.hooks import x`, `from . import x`) kommen Module,
            # aus einem Modul nur Namen (herdr_app_projekte.dirigent ist eine Funktion).
            if not k.module or (REPO_ROOT / k.module.replace(".", "/")).is_dir():
                out += [(k.lineno, a.name) for a in k.names]
        elif isinstance(k, ast.Call) and k.args and isinstance(k.args[0], ast.Constant):
            ruf = k.func.attr if isinstance(k.func, ast.Attribute) else getattr(k.func, "id", "")
            if ruf in ("import_module", "__import__") and isinstance(k.args[0].value, str):
                out.append((k.lineno, k.args[0].value))
    return out


def _verboten(quelltext: str) -> list:
    return sorted({(zeile, teil) for zeile, modul in _importe(quelltext)
                   for teil in modul.split(".") if _ist_dirigent(teil) and teil not in BLEIBE})


def _quelldateien() -> list:
    """Python-Module ohne Tests und ohne die alten Dirigent-Module selbst."""
    dateien = list(REPO_ROOT.glob("*.py"))
    for ordner in QUELLORDNER:
        dateien += (REPO_ROOT / ordner).rglob("*.py")
    return sorted(d for d in dateien if not _ist_dirigent(d.stem) or d.stem in BLEIBE)


@pytest.mark.parametrize("zeile", [
    "import dirigent", "import os, dirigent_dienst as dd", "from dirigent_limit import am_limit",
    "def f():\n    try:\n        import dirigent_po\n    except Exception:\n        pass",
    "from core.hooks import dirigent_epic", "from . import dirigent_epic",
    "import importlib\nimportlib.import_module('dirigent_po')",
    "__import__('dirigent_dienst')"])
def test_ac1_pruefung_erkennt_jede_importform(zeile):
    assert _verboten(zeile), zeile


def test_ac1_pruefung_laesst_bleibe_module_und_text_zu():
    assert _verboten("import dirigent_rechner\nfrom dirigent_messung import messen\n"
                     "from herdr_app_projekte import dirigent\nimport dirigentenstab\n"
                     "X = 'import dirigent_dienst'  # dirigent_po\n") == []


def test_ac1_kein_lebendes_modul_importiert_alte_dirigent_module():
    dateien = _quelldateien()
    namen = {d.stem for d in dateien}
    assert BLEIBE | {"nachweis", "herdr_bridge", "lage_uebersicht"} <= namen, "Suche unvollstaendig"
    treffer = [f"{d.relative_to(REPO_ROOT)}:{zeile} importiert {modul}" for d in dateien
               for zeile, modul in _verboten(d.read_text(encoding="utf-8"))]
    assert treffer == [], "\n".join(treffer)


# --- AC-2: Nachweisweg ohne dirigent_abnahme ---------------------------------------------

N = 4711
MERGE_ISO, MERGE = "2027-01-15T08:00:00Z", 1_800_000_000.0
NUR_NACHWEIS = "Abnahme: nicht erreicht\n\nBeleg fehlt.\n\nFehlt: Nachweis"
NUR_CODE = "Abnahme: nicht erreicht\n\nFunktion fehlt.\n\nFehlt: Code"
ERREICHT = "Abnahme: erreicht\n\nAlles belegt."


@pytest.fixture
def nw(sperre):
    sperre(BLEIBE)
    import nachweis
    return nachweis


def _gh(monkeypatch, nw, kommentare, state="OPEN", prs=None):
    """`_gh_json`-Attrappe mit Antworten in der Form von gh."""
    if prs is None:
        prs = [{"number": 1, "merged": True, "mergedAt": MERGE_ISO}]

    def gh_json(args):
        if args[0] == "issue":
            return {"state": state, "comments": kommentare}
        return {"data": {"repository": {"issue": {
            "closedByPullRequestsReferences": {"nodes": prs}}}}}
    monkeypatch.setattr(nw, "_gh_json", gh_json)


def _c(text, zeit="2027-01-15T09:00:00Z", rolle="OWNER"):
    return {"authorAssociation": rolle, "body": text, "createdAt": zeit}


def _k(text, zeit=MERGE + 100, rolle="OWNER"):
    return {"rolle": rolle, "text": text, "zeit": zeit}


def test_ac2_issue_daten_liest_stand_und_kommentare(nw, monkeypatch):
    _gh(monkeypatch, nw, [_c("a", MERGE_ISO), _c("b", "2027-01-15T09:00:00+01:00", "NONE"),
                          _c("c", None)])
    offen, kommentare = nw.issue_daten(N)
    assert offen is True
    assert kommentare == [_k("a", MERGE), _k("b", MERGE, "NONE"), _k("c", None)]
    _gh(monkeypatch, nw, [], state="CLOSED")
    assert nw.issue_daten(N) == (False, [])


def test_ac2_merge_zeiten_nur_gemergte_prs(nw, monkeypatch):
    _gh(monkeypatch, nw, [], prs=[
        {"number": 1, "merged": True, "mergedAt": MERGE_ISO},
        {"number": 2, "merged": False, "mergedAt": None},
        {"number": 3, "merged": True, "mergedAt": "2027-01-15T08:01:00Z"}])
    assert nw.merge_zeiten(N) == [MERGE, MERGE + 60]


@pytest.mark.parametrize("offen,merges,kommentare,weg", [
    (True, [MERGE], [_k(NUR_NACHWEIS)], "nachweis"),
    (True, [MERGE], [_k(NUR_CODE)], "bau"),
    (True, [MERGE], [_k(ERREICHT)], "bau"),
    (True, [MERGE], [_k("Abnahme: nicht erreicht\n\nOffen.")], "pruefen"),
    (False, [MERGE], [_k(NUR_NACHWEIS)], "bau"),
    (True, [], [_k(NUR_NACHWEIS)], "bau"),
    (True, [MERGE], [], "bau"),
    # Schreibrecht: nur OWNER, MEMBER, COLLABORATOR
    (True, [MERGE], [_k(NUR_NACHWEIS, rolle="MEMBER")], "nachweis"),
    (True, [MERGE], [_k(NUR_NACHWEIS, rolle="collaborator")], "nachweis"),
    (True, [MERGE], [_k(NUR_NACHWEIS, rolle="CONTRIBUTOR")], "bau"),
    (True, [MERGE], [_k(NUR_NACHWEIS, rolle=None)], "bau"),
    # Zeitpunkt: nach dem letzten Merge, juengster Kommentar gilt
    (True, [MERGE], [_k(NUR_NACHWEIS, MERGE)], "bau"),
    (True, [MERGE, MERGE + 200], [_k(NUR_NACHWEIS)], "bau"),
    (True, [MERGE], [_k(NUR_NACHWEIS, None)], "bau"),
    (True, [MERGE], [_k(NUR_NACHWEIS, MERGE + 200), _k(NUR_CODE)], "nachweis"),
    (True, [MERGE], [_k(NUR_NACHWEIS), _k(NUR_CODE, MERGE + 200)], "bau"),
    # Form der ersten Zeile
    (True, [MERGE], [_k("**Abnahme: Nicht erreicht.**\n\nFehlt: Nachweis")], "nachweis"),
    (True, [MERGE], [_k("Hinweis\nAbnahme: nicht erreicht\nFehlt: Nachweis")], "bau"),
])
def test_ac2_bewertung_wie_bisher(nw, offen, merges, kommentare, weg):
    assert nw.bewerten(offen, merges, kommentare)[0] == weg


def test_ac2_bewertung_liefert_befundtext(nw):
    assert nw.bewerten(True, [MERGE], [_k(NUR_NACHWEIS)])[2] == NUR_NACHWEIS


def test_ac2_gesamter_weg_von_der_abfrage_bis_zum_ergebnis(nw, monkeypatch):
    _gh(monkeypatch, nw, [_c(ERREICHT, "2027-01-15T07:00:00Z"), _c(NUR_NACHWEIS),
                          _c(ERREICHT, "2027-01-15T10:00:00Z", "NONE")])
    weg, grund, text = nw.pruefen(N)
    assert (weg, text) == ("nachweis", NUR_NACHWEIS), grund


# --- AC-3: Rechnerdatei und Ordnerzuordnung ohne dirigent_dienst ----------------------------

RECHNER = {"Testkiste": {"plaetze": 2, "arbeitsordner": {"beispiel-app": ["app-alt"]}}}
ANDERE = {"Testkiste": {"plaetze": 1, "arbeitsordner": {"anderes": ["x"]}}}


@pytest.fixture(params=["variable", "variable_mit_tilde", "vorgabe", "variable_leer"])
def datenordner(request, tmp_path, monkeypatch):
    """Erwarteter Datenordner je Einstellung; HOME ist ein leerer Testordner."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    if request.param == "variable":
        monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(tmp_path / "eigener"))
        return tmp_path / "eigener"
    if request.param == "variable_mit_tilde":
        monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", "~/daten")
        return tmp_path / "home" / "daten"
    if request.param == "variable_leer":
        monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", "")
    else:
        monkeypatch.delenv("OPENSPEC_DIRIGENT_DIR", raising=False)
    return tmp_path / "home" / ".openspec" / "dirigent"


def _rechnerdatei(ordner: Path) -> None:
    ordner.mkdir(parents=True)
    (ordner / "rechner.json").write_text(json.dumps(RECHNER), encoding="utf-8")


def test_ac3_rechnerdatei_im_datenordner(sperre, datenordner):
    sperre(BLEIBE)
    import dirigent_rechner
    _rechnerdatei(datenordner)
    assert dirigent_rechner.datei() == datenordner / "rechner.json"
    assert dirigent_rechner.laden() == RECHNER
    assert dirigent_rechner.fehler() is None


def test_ac3_ordnerzuordnung_aus_dem_datenordner(sperre, datenordner):
    # Die Datei gilt vor `cfg`: ein verschluckter Importfehler faellt sonst still auf `cfg` zurueck.
    sperre(BLEIBE)
    import dirigent_rechner
    _rechnerdatei(datenordner)
    assert dirigent_rechner.arbeitsordner_zuordnung(ANDERE) == {
        "Testkiste": {"app-alt": "beispiel-app"}}


# --- AC-4: pane_lesen ohne Umdeutung -------------------------------------------------------

def _limit_text() -> str:
    """Bildschirm mit gueltiger Limit-Meldung (Ruecksetzzeit in zwei Tagen)."""
    tag = datetime.fromtimestamp(time.time(), ZoneInfo("Europe/Berlin")) + timedelta(days=2)
    linie = "─" * 40
    return "\n".join([
        "❯ /50-implement #5", "⏺ Ich setze AC-3 um.",
        f"  ⎿  You've hit your weekly limit · resets {tag:%b} {tag.day} at 1am (Europe/Berlin)",
        "     /usage-credits to finish what you’re working on.", "", linie, "❯ ", linie])


def _pane(monkeypatch, tmp_path, status):
    """herdr-Attrappe: Pane `pF` mit `status` (None = kein Agent) und Limit-Meldung."""
    import herdr_bridge
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(tmp_path / "leer"))
    agents = [] if status is None else [{"pane_id": "pF", "agent_status": status}]
    antworten = {("pane", "get"): (0, json.dumps({"result": {"pane": {"pane_id": "pF"}}})),
                 ("agent", "list"): (0, json.dumps({"result": {"agents": agents}})),
                 ("pane", "read"): (0, _limit_text())}

    def quick(binary, argv, timeout, with_err=False):
        rest = argv[2:] if argv[:1] == ["--machine"] else argv
        return antworten.get(tuple(rest[:2]))
    monkeypatch.setattr(herdr_bridge, "_binary", lambda: "/fake/herdr")
    monkeypatch.setattr(herdr_bridge, "_pp_quick", quick)
    return herdr_bridge


@pytest.mark.parametrize("machine", [None, "Testkiste"])
@pytest.mark.parametrize("status,erwartet", [("idle", "idle"), ("done", "done"), (None, "done"),
                                             ("working", "working"), ("blocked", "blocked")])
def test_ac4_status_wie_geliefert_trotz_limit_meldung(tmp_path, monkeypatch, status, erwartet,
                                                      machine):
    hb = _pane(monkeypatch, tmp_path, status)
    assert hb.pane_lesen("pF", machine) == (erwartet, _limit_text())


@pytest.mark.parametrize("status", ["idle", "done"])
def test_ac4_laedt_kein_dirigent_modul(tmp_path, monkeypatch, sperre, status):
    finder = sperre()
    hb = _pane(monkeypatch, tmp_path, status)
    assert hb.pane_lesen("pF")[0] == status
    assert finder.versuche == []


def test_ac4_parameter_roh_bleibt(tmp_path, monkeypatch):
    hb = _pane(monkeypatch, tmp_path, "idle")
    assert hb.pane_lesen("pF", "Testkiste", roh=True) == ("idle", _limit_text())
