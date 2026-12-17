"""#1071: Fenster geschlossener Aufgaben auch ohne Workflow-Token schliessen.

Spec: docs/specs/modules/dirigent_fenster_ohne_workflow.md (AC-1 bis AC-17).

Vertraege, die diese Tests festlegen:
- Modul `dirigent_fenster`: `merken(repo, n, rechner, pane)`, `lauf(jetzt, auftraege) -> bool`,
  `zuordnung() -> {"rechner|pane": {"repo", "n", ...}}`.
- Protokollzeile: Aktion `{"art": "fenster", "issue": <n>, "pane": ...}`, Ergebnis `ok` bzw.
  beginnend mit `fehler`.

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh. Die Bildschirme folgen der
Live-Pruefung E1/E2 (docs/artifacts/fix-1071-fenster-ohne-workflow/live-pruefung-e1-e3.md).
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_registrierung_966 import JETZT, REPO, Welt  # noqa: E402

NR, PANE, KEY, T0 = 41, "p41", "Server|p41", JETZT
STRICH = "─" * 40

# Ersetzt fuer `pane read/get`, `workspace list/close` und `agent list` das Test-herdr.
HERDR_FENSTER = r'''
_welt_f = json.loads(pathlib.Path(os.environ["FAKE_AGENTS"]).read_text())
_hier = _welt_f.get(_maschine, [])
if rest[:2] == ["pane", "read"]:
    _bild = json.loads(pathlib.Path(os.environ["FAKE_SCREENS"]).read_text()).get(rest[-1])
    if _bild is None:
        sys.exit(1)
    sys.stdout.write(_bild)
    sys.exit(0)
if rest[:2] == ["pane", "get"]:
    _a = [a for a in _hier if a.get("pane_id") == rest[2]]
    if not _a and not rest[2].startswith("pnew-"):  # frisch angelegte Pane: wie FAKE_HERDR
        sys.exit(1)
    _ws = _a[0].get("workspace_id") if _a else "ws-" + rest[2]
    print(json.dumps({"result": {"pane": {"pane_id": rest[2], "workspace_id": _ws}}}))
    sys.exit(0)
if rest[:2] == ["workspace", "list"]:
    _l = json.loads(os.environ.get("FAKE_LABELS", "{}"))
    print(json.dumps({"result": {"workspaces": [{"workspace_id": k, "label": v}
                                                for k, v in _l.items()]}}))
    sys.exit(0)
if rest[:2] == ["workspace", "close"]:
    if os.environ.get("FAKE_FAIL_CLOSE"):
        sys.exit(4)
    _welt_f[_maschine] = [a for a in _hier if a.get("workspace_id") != rest[2]]
    pathlib.Path(os.environ["FAKE_AGENTS"]).write_text(json.dumps(_welt_f))
    print(json.dumps({"result": {}}))
    sys.exit(0)
'''


def bild(antwort="Fertig, alles abgelegt.", eingabe="", fuss="  ⏵⏵ auto mode on"):
    """Ruhende Sitzung: Antwort, Zeitzeile, Eingabebox, Fussleiste."""
    return "\n".join([f"⏺ {antwort}", "✻ Brewed for 5s · done 8:47", STRICH,
                      f"❯ {eingabe}".rstrip(), STRICH, fuss])


DIALOG = "\n".join(["⏺ Bash(echo erfunden)", "  ⎿  Waiting…", STRICH, " Bash command",
                    "╌" * 40, " echo erfunden", "╌" * 40, " Do you want to proceed?",
                    " ❯ 1. Yes", "   2. No", " tab to amend · esc to cancel"])


class Fenster:
    """Welt mit einer tokenlosen, ruhenden Sitzung `p41` im Bereich `#41`."""

    def __init__(self, tmp_path, monkeypatch, rechner="Server", status="closed", **felder):
        self.w = Welt(tmp_path, monkeypatch)
        herdr = tmp_path / "bin" / "herdr"
        marke = 'if rest[:2] == ["machine", "list"]:'
        herdr.write_text(herdr.read_text().replace(marke, HERDR_FENSTER + marke, 1))
        self.screens = tmp_path / "screens.json"
        self.screens.write_text("{}")
        monkeypatch.setenv("FAKE_SCREENS", str(self.screens))
        self.mp, self.rechner = monkeypatch, rechner
        self.status, self.abfragen = {NR: status}, []
        monkeypatch.setattr(self.w.dd, "issue_status", self._issue_status)
        self.labels({f"ws-{PANE}": f"#{NR} Beispiel"})
        self.w.agents(rechner, [self.sitzung(**felder)])
        self.screen(bild())

    def _issue_status(self, repo, n):
        self.abfragen.append((repo, int(n)))
        wert = self.status.get(int(n), "open")
        if wert == "fehler":
            raise RuntimeError("gh nicht erreichbar")
        return {"status": wert, "pr_offen": False, "labels": [], "grund": None, "text": ""}

    @staticmethod
    def sitzung(pane=PANE, **felder):
        s = {"pane_id": pane, "workspace_id": f"ws-{PANE}", "terminal_id": f"term-{pane}",
             "state_change_seq": 7, "agent": "claude", "agent_status": "idle",
             "cwd": f"~/{REPO}", "tokens": {}}
        s.update(felder)
        return {k: v for k, v in s.items() if v is not None}

    def aendern(self, **felder):
        self.w.agents(self.rechner, [self.sitzung(**felder)])

    def labels(self, daten):
        self.mp.setenv("FAKE_LABELS", json.dumps(daten))

    def screen(self, text, pane=PANE):
        daten = json.loads(self.screens.read_text())
        daten[pane] = text
        self.screens.write_text(json.dumps(daten))

    def merken(self, repo=REPO):
        import dirigent_fenster
        dirigent_fenster.merken(repo, NR, self.rechner, PANE)
        return self

    def zuordnung(self) -> dict:
        import dirigent_fenster
        return dirigent_fenster.zuordnung()

    def lauf(self, sekunden, auftraege=()) -> bool:
        import dirigent_fenster
        return dirigent_fenster.lauf(T0 + sekunden, list(auftraege))

    def ruhen(self, *zeiten):
        for t in zeiten or (0, 600):
            assert self.lauf(t) is True

    def schliessaufrufe(self) -> list:
        return [a for a in (json.loads(z) for z in
                            self.w.herdr_log.read_text().splitlines() if z.strip())
                if "close" in a]


def test_gestartetes_fenster_ohne_token_wird_geschlossen(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch, status="open")
    f.w.agents("Server", [])
    f.w.issue(970, state="closed")
    f.status[970] = "closed"
    f.w.kette(NR)
    f.w.lauf(T0 - 600)
    assert len(f.w.starts(f"#{NR}")) == 1, "Vorbedingung: der Dienst hat gestartet"
    start = f.w.starts(f"#{NR}")[0]
    rechner = start[1] if start[:1] == ["--machine"] else "Server"
    pane = f"pnew-{NR}"
    assert f"{rechner}|{pane}" in f.zuordnung(), "Eintrag stammt aus _starten (merken)"
    assert f.schliessaufrufe() == [], "Start gelungen, nichts geschlossen"
    f.labels({f"ws-new-{NR}": f"#{NR}"})
    f.w.agents(rechner, [f.sitzung(pane=pane, workspace_id=f"ws-new-{NR}")])
    f.screen(bild(), pane)
    f.status[NR] = "closed"
    f.w.lauf(T0)
    assert f.schliessaufrufe() == []
    f.w.lauf(T0 + 600)
    assert [a[-1] for a in f.schliessaufrufe()] == [f"ws-new-{NR}"]
    assert f"{rechner}|{pane}" not in f.zuordnung()
    zeilen = [z for z in f.w.protokoll() if z["aktion"].get("art") == "fenster"]
    assert len(zeilen) == 1 and zeilen[0]["ergebnis"] == "ok"
    assert zeilen[0]["aktion"]["issue"] == NR and zeilen[0]["aktion"]["pane"] == pane


@pytest.mark.parametrize("rechner", ["Server", "iMac"])
def test_rueckfall_bereichsname(tmp_path, monkeypatch, rechner):
    f = Fenster(tmp_path, monkeypatch, rechner=rechner)
    auftrag = f.w.dd.auftrag_add(REPO, ["#970", "#971"])
    f.labels({f"ws-{PANE}": "notizen"})
    f.lauf(-700, [auftrag])  # Projekt wird dauerhaft gemerkt
    f.labels({f"ws-{PANE}": f"#{NR} Beispiel"})
    f.ruhen()  # ohne Auftrag
    assert [a[-1] for a in f.schliessaufrufe()] == [f"ws-{PANE}"]


def test_genau_einmal_und_wiederholung_bei_fehler(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch).merken()
    monkeypatch.setenv("FAKE_FAIL_CLOSE", "1")
    f.lauf(0)
    assert f.w.lauf(T0 + 600) == 1
    assert KEY in f.zuordnung()
    zeilen = [z for z in f.w.protokoll() if z["aktion"].get("art") == "fenster"]
    assert zeilen and zeilen[-1]["ergebnis"].startswith("fehler")
    monkeypatch.delenv("FAKE_FAIL_CLOSE")
    assert f.w.lauf(T0 + 660) == 0
    assert f.w.lauf(T0 + 1320) == 0
    assert len(f.schliessaufrufe()) == 2, "ein gescheiterter, ein erfolgreicher Aufruf"
    assert f.zuordnung() == {}


def test_arbeitende_sitzung_bleibt(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch, agent_status="working").merken()
    f.ruhen(0, 600, 1200)
    assert f.schliessaufrufe() == []
    f.aendern()
    f.ruhen(1260, 1800)
    assert f.schliessaufrufe() == [], "die Frist beginnt erst nach der Arbeit"
    f.ruhen(1860)
    assert len(f.schliessaufrufe()) == 1


@pytest.mark.parametrize("text", [
    bild(fuss="  ⏵⏵ auto mode on · 1 shell"),
    bild(antwort="Warte.\n✻ Waiting · 1 local agent still running"),
])
def test_hintergrundlauf_bleibt(tmp_path, monkeypatch, text):
    f = Fenster(tmp_path, monkeypatch).merken()
    f.screen(text)
    f.ruhen(0, 600, 1200)
    assert f.schliessaufrufe() == []


@pytest.mark.parametrize("felder,text", [
    ({"agent_status": "blocked"}, bild()),
    ({}, DIALOG),
    ({"tokens": {"wartet": "Antwort"}}, bild()),
    ({"tokens": {"wartet_bis": "2099-01-01T00:00:00"}}, bild()),
    ({"tokens": {"state": "du"}}, bild()),
    ({}, bild(antwort="❗ Du: bitte entscheiden")),
    ({}, bild(antwort="Zwei Wege sind moeglich.\n  Welchen soll ich nehmen?")),
])
def test_offene_frage_bleibt(tmp_path, monkeypatch, felder, text):
    f = Fenster(tmp_path, monkeypatch, **felder).merken()
    f.screen(text)
    f.ruhen(0, 600, 1200)
    assert f.schliessaufrufe() == []


def test_unlesbarer_bildschirm_bleibt(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch).merken()
    f.screen(None)
    f.ruhen(0, 600, 1200)
    assert f.schliessaufrufe() == []
    f.screen(bild())
    f.ruhen(1260)
    assert f.schliessaufrufe() == [], "die Frist beginnt neu"


@pytest.mark.parametrize("aenderung", ["eingabe", "seq"])
def test_po_schreibt_frist_neu(tmp_path, monkeypatch, aenderung):
    f = Fenster(tmp_path, monkeypatch).merken()
    f.ruhen(0)
    if aenderung == "eingabe":
        f.screen(bild(eingabe="erfundener Entwurf"))
    else:
        f.aendern(state_change_seq=8)
    f.ruhen(300, 600, 899)
    assert f.schliessaufrufe() == []
    assert "Entwurf" not in json.dumps(f.zuordnung()), "Eingabetext wird nicht gespeichert"
    f.ruhen(900)
    assert len(f.schliessaufrufe()) == 1


@pytest.mark.parametrize("status", ["open", "fehler"])
def test_offene_aufgabe_bleibt(tmp_path, monkeypatch, status):
    f = Fenster(tmp_path, monkeypatch, status=status).merken()
    f.ruhen(0, 599)
    assert f.abfragen == [], "vor Ablauf der Frist keine Statusabfrage"
    f.ruhen(600, 1199)
    assert f.abfragen == [(REPO, NR)], "nach der Abfrage beginnt die Frist neu"
    assert f.schliessaufrufe() == []


def test_zwei_sitzungen_bleiben(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch).merken()
    f.w.agents("Server", [f.sitzung(), f.sitzung(pane="p42", cwd="~/anderes-projekt")])
    f.screen(bild(), "p42")
    f.ruhen(0, 600, 1200)
    assert f.schliessaufrufe() == []


def test_fremdes_projekt_bleibt(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch)  # nie ein Auftrag, kein Eintrag
    f.ruhen(0, 600, 1200)
    assert f.schliessaufrufe() == [] and f.zuordnung() == {}
    f.merken(repo="anderes-projekt")  # Eintrag passt nicht zum Projekt der Sitzung
    f.ruhen(1260, 1860, 2460)
    assert f.schliessaufrufe() == []


@pytest.mark.parametrize("modul", ["dirigent_stoerung", "dirigent_abnahme", "dirigent_epic",
                                   "dirigent_abschluss", "eigenes", "unlesbar"])
def test_sonderfenster_ausgenommen(tmp_path, monkeypatch, modul):
    import importlib
    f = Fenster(tmp_path, monkeypatch).merken()
    if modul == "eigenes":
        monkeypatch.setenv("HERDR_PANE_ID", PANE)
    elif modul == "unlesbar":
        def kaputt():
            raise ValueError("unlesbar")
        monkeypatch.setattr(importlib.import_module("dirigent_epic"), "offene_panes", kaputt)
    else:
        monkeypatch.setattr(importlib.import_module(modul), "offene_panes", lambda: {KEY})
    f.ruhen(0, 600, 1200)
    assert f.schliessaufrufe() == []


def test_schliesslauf_ohne_auftrag(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch).merken()
    assert f.w.dd.auftrag_list() == []
    assert f.w.lauf(T0) == 0
    assert f.w.lauf(T0 + 600) == 0
    assert len(f.schliessaufrufe()) == 1


def test_wiederverwendete_kennung(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch).merken()
    f.ruhen(0)
    f.labels({f"ws-{PANE}": "notizen"})
    f.aendern(terminal_id="term-neu")
    f.ruhen(60, 660, 1260)
    assert f.schliessaufrufe() == [] and f.zuordnung() == {}
    f.merken()
    f.w.agents("Server", [])
    f.ruhen(1320)
    assert f.zuordnung() == {}, "verschwundenes Fenster: Eintrag entfernt"


def test_rechner_nicht_erreichbar(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch, rechner="iMac").merken()
    f.ruhen(0)
    monkeypatch.setenv("FAKE_WEG", "iMac")
    f.ruhen(600, 1200)
    assert f.schliessaufrufe() == []
    assert f"iMac|{PANE}" in f.zuordnung()


@pytest.mark.parametrize("feld", ["terminal_id", "state_change_seq", "workspace_id"])
def test_fehlende_werte_bleiben_offen(tmp_path, monkeypatch, feld):
    f = Fenster(tmp_path, monkeypatch, **{feld: None}).merken()
    f.ruhen(0, 600, 7200)
    assert f.schliessaufrufe() == []


@pytest.mark.parametrize("tokens", [{"issue": str(NR)}, {"wf": f"#{NR} · Test"}])
def test_token_sitzung_unberuehrt(tmp_path, monkeypatch, tokens):
    f = Fenster(tmp_path, monkeypatch, tokens=tokens).merken()
    f.ruhen(0, 600, 1200)
    assert f.schliessaufrufe() == [] and f.abfragen == []


# === Gegenpruefung (adversary-dialog.md): F001 bis F006 ================================

FRAGE = "Zwei Wege sind moeglich. Welchen soll ich nehmen?"


@pytest.mark.parametrize("nachlauf", [
    "\n\n※ recap: Abnahme laeuft, offen ist die Wahl.\n  Naechster Schritt: Antwort abwarten.",
    "\n❯ /reload-plugins\n  ⎿  Neu geladen: 7 Plugins · 31 Skills\n  ⎿  Hinweis: 1 Plugin neu",
    "\n● How is Claude doing this session? (optional)\n  1: Bad    2: Fine   3: Good   0: Dismiss",
    "\n  ⎿ Stop says: Bitte die Fusszeile pruefen.",
])
@pytest.mark.parametrize("frage", [FRAGE, "❗ Du: bitte zwischen A und B entscheiden"])
def test_f001_frage_mit_einblendung_bleibt(tmp_path, monkeypatch, frage, nachlauf):
    f = Fenster(tmp_path, monkeypatch).merken()
    f.screen(bild(antwort=frage + nachlauf))
    f.ruhen(0, 600, 1200)
    assert f.schliessaufrufe() == []


def test_f001_einblendung_ohne_frage_schliesst(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch).merken()
    f.screen(bild(antwort="Fertig.\n\n※ recap: Alles erledigt."))
    f.ruhen()
    assert len(f.schliessaufrufe()) == 1


def test_f002_kennung_wird_auch_bei_token_gemerkt(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch, tokens={"issue": str(NR)}).merken()
    f.ruhen(0, 60)
    f.labels({f"ws-{PANE}": "eigene notizen"})
    f.aendern(terminal_id="term-fremd")
    f.ruhen(120, 720, 1320)
    assert f.schliessaufrufe() == [] and f.zuordnung() == {}


@pytest.mark.parametrize("datei", ["stoerungen.json", "abnahmen.json", "epic_abnahmen.json"])
def test_f003_kaputte_sonderliste_schliesst_nichts(tmp_path, monkeypatch, datei):
    f = Fenster(tmp_path, monkeypatch).merken()
    (f.w.ordner / datei).write_text("{kaputt")
    f.ruhen(0, 600, 1200)
    assert f.schliessaufrufe() == []


@pytest.mark.parametrize("luecke", ["rechner_weg", "kein_lauf"])
def test_f004_frist_nur_bei_ununterbrochener_beobachtung(tmp_path, monkeypatch, luecke):
    f = Fenster(tmp_path, monkeypatch, rechner="iMac").merken()
    f.ruhen(0)
    if luecke == "rechner_weg":
        monkeypatch.setenv("FAKE_WEG", "iMac")
        f.ruhen(300)
        monkeypatch.setenv("FAKE_WEG", "")
        assert f"iMac|{PANE}" in f.zuordnung(), "der Eintrag selbst bleibt"
        start = 600
    else:
        start = 36000
    f.ruhen(start)
    assert f.schliessaufrufe() == [], "die Frist beginnt nach der Luecke neu"
    f.ruhen(start + 300, start + 600)
    assert len(f.schliessaufrufe()) == 1


@pytest.mark.parametrize("fall", ["workspace_list_scheitert", "bereich_unbekannt"])
def test_f005_unbekannter_bereichsname_bleibt(tmp_path, monkeypatch, fall):
    f = Fenster(tmp_path, monkeypatch).merken()
    if fall == "workspace_list_scheitert":
        monkeypatch.setenv("FAKE_LABELS", "kaputt")
    else:
        f.labels({})
    f.ruhen(0, 600, 1200)
    assert f.schliessaufrufe() == []


def test_f006_kaputter_eintrag_bricht_den_lauf_nicht_ab(tmp_path, monkeypatch):
    f = Fenster(tmp_path, monkeypatch).merken()
    f.labels({f"ws-{PANE}": f"#{NR} Beispiel", "ws-p42": "#42 Beispiel"})
    f.w.agents("Server", [f.sitzung(), f.sitzung(pane="p42", workspace_id="ws-p42")])
    f.screen(bild(), "p42")
    pfad = f.w.ordner / "fenster.json"
    daten = json.loads(pfad.read_text())
    daten["fenster"]["Server|p42"] = {"repo": REPO, "n": 42, "terminal": "term-p42",
                                      "ruhe": "x"}
    pfad.write_text(json.dumps(daten))
    f.ruhen(0, 600)
    assert [a[-1] for a in f.schliessaufrufe()] == [f"ws-{PANE}"]
