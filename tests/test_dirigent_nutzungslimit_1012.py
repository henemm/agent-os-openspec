"""#1012: Dirigent erkennt das Nutzungslimit, haelt still und macht danach selbst weiter.

Spec: docs/specs/fast/dirigent-nutzungslimit-1012.md (AC-1 bis AC-12; AC-13 liegt in einem
anderen Repo).

Vertraege, die diese Tests festlegen (Spec laesst die Formen offen):
- Neues Modul `core/hooks/dirigent_limit.py`:
  - `erkennen(text, jetzt) -> float | None`: Ruecksetzzeit (Unix-Zeit) einer gueltigen
    Limit-Meldung im Bildschirmtext, sonst None. Rein, wirft nie, unabhaengig von der
    Zeitzone des Prozesses.
  - `FORTSETZEN`: fester Satz, den der Dienst nach der Ruecksetzzeit genau einmal sendet.
- `dirigent.plan` liest `ist["limit"]` (Form wie `zustand.json["limit"]`:
  `"rechner|pane" -> {"bis": ISO-Zeit mit Zone, "rechner"}`) und liefert fuer pausierte
  Sitzungen `{"art": "melden_pausiert", "bis", ...}`; `melden_pausiert` ist klar.
- Der Dienst liest den Bildschirm ruhender Sitzungen (`ist["sitzungen"]`, `ist["erkannt"]`)
  und seiner eigenen Frage-, Abnahme-, Epic- und Abschluss-Sitzungen ueber herdr
  (`herdr_bridge.pane_lesen` bzw. `_pp_quick`).
- `<Datenordner>/limit.json`: Liste `[{"rechner", "bis"}]` je gesperrtem Rechner, sonst `[]`.
- Protokoll: `{"art": "limit_beginn", "rechner", "bis"}`, `{"art": "limit_ende", "rechner"}`,
  `{"art": "fortsetzen", "rechner", "pane"}`; `melden_pausiert` erscheint nie.
- `herdr_bridge.pane_lesen` meldet eine ruhende Pane mit gueltiger Limit-Meldung als
  `working`.

Alles ueber Attrappen und feste Uhrzeiten: kein echtes herdr, kein gh. Repo- und
Sitzungsdaten sind erfunden.
"""

import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import _protokoll, _umgebung  # noqa: E402
from test_dirigent_fragesitzung_917 import _pp_attrappe  # noqa: E402
from test_dirigent_stoerung_897 import _fragen, _starts  # noqa: E402

BERLIN = ZoneInfo("Europe/Berlin")
REPO = "beispiel-app"
FREMD = "fremdes-repo"
BEFEHL = "/50-implement #5"
LINIE = "─" * 40
MIN = 60


def _berlin(jahr, monat, tag, stunde, minute=0) -> float:
    return datetime(jahr, monat, tag, stunde, minute, tzinfo=BERLIN).timestamp()


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, BERLIN).isoformat()


def _als_ts(wert) -> float:
    """`bis` als Zahl oder ISO-Zeit mit Zone -> Unix-Zeit."""
    if isinstance(wert, (int, float)):
        return float(wert)
    dt = datetime.fromisoformat(str(wert))
    assert dt.tzinfo is not None, f"bis ohne Zeitzone: {wert}"
    return dt.timestamp()


J = _berlin(2026, 12, 16, 15, 0)       # Lauf um 15:00 Berliner Zeit
BIS = _berlin(2026, 12, 16, 15, 40)    # Ruecksetzzeit laut Meldung
FORT = BIS + 61                         # 60 Sekunden nach der Ruecksetzzeit vorbei


# --- Bildschirmtexte nach den echten Meldungen ----------------------------------

def _meldung(zeit="3:40pm", art="5-hour", apo="'", zone=" (Europe/Berlin)") -> str:
    return f"You{apo}ve hit your {art} limit · resets {zeit}{zone}"


def _bildschirm(zeile: str, danach=(), praefix="  ⎿  ") -> str:
    """Claude-Code-Ausgabe mit der Meldung, optional Zeilen danach, dann Eingabefeld."""
    return "\n".join(["❯ /50-implement #5", "⏺ Ich setze AC-3 um.",
                      praefix + zeile,
                      "     /usage-credits to finish what you’re working on.",
                      *danach, "", LINIE, "❯ ", LINIE,
                      "  ⏵⏵ auto mode on (shift+tab to cycle)"])


LIMIT = _bildschirm(_meldung())
NORMAL = "\n".join(["⏺ Tests laufen gruen.", "", LINIE, "❯ ", LINIE])
WEITER = "\n".join(["❯ Das Nutzungslimit ist zurueckgesetzt.",
                    "⏺ Ich setze die Arbeit fort.", "", LINIE, "❯ ", LINIE])


@pytest.fixture(params=["UTC", "America/Los_Angeles"])
def fremde_zone(request, monkeypatch):
    """Der Dienst laeuft in einer anderen Zeitzone als Berlin."""
    monkeypatch.setenv("TZ", request.param)
    time.tzset()
    try:
        yield request.param
    finally:
        monkeypatch.undo()
        time.tzset()


def _erkennen(text, jetzt):
    import dirigent_limit
    return dirigent_limit.erkennen(text, jetzt)


# --- AC-1 / AC-2: Erkennen und Ruecksetzzeit --------------------------------------

def test_ac1_fuenf_stunden_meldung_pausiert_bis_1540_berlin(fremde_zone):
    bis = _erkennen(LIMIT, J)
    assert bis is not None
    assert _als_ts(bis) == BIS


@pytest.mark.parametrize("apo", ["'", "’"])
@pytest.mark.parametrize("praefix", ["  ⎿  ", "⏺ ", "", "   "])
def test_ac1_beide_apostrophe_und_praefixe(apo, praefix):
    assert _als_ts(_erkennen(_bildschirm(_meldung(apo=apo), praefix=praefix), J)) == BIS


@pytest.mark.parametrize("zeit,jetzt,erwartet", [
    ("3pm", _berlin(2026, 12, 16, 14, 30), _berlin(2026, 12, 16, 15, 0)),
    ("1am", _berlin(2026, 12, 16, 23, 30), _berlin(2026, 12, 17, 1, 0)),  # naechster Tag
    ("12:15am", _berlin(2026, 12, 16, 22, 0), _berlin(2026, 12, 17, 0, 15)),
])
def test_ac1_formen_ohne_datum_naechster_zeitpunkt(zeit, jetzt, erwartet, fremde_zone):
    assert _als_ts(_erkennen(_bildschirm(_meldung(zeit=zeit)), jetzt)) == erwartet


@pytest.mark.parametrize("zone", ["", " (Mars/Olympus_Mons)", " ()"])
def test_ac1_ohne_oder_unbekannte_zone_gilt_berlin(zone, fremde_zone):
    assert _als_ts(_erkennen(_bildschirm(_meldung(zone=zone)), J)) == BIS


def test_ac1_bekannte_andere_zone_gilt(fremde_zone):
    # 15:00 Berlin = 09:00 New York; resets 10am New York = 16:00 Berlin
    text = _bildschirm(_meldung(zeit="10am", zone=" (America/New_York)"))
    assert _als_ts(_erkennen(text, J)) == _berlin(2026, 12, 16, 16, 0)


def test_ac2_wochenlimit_mit_datum(fremde_zone):
    text = _bildschirm(_meldung(zeit="Dec 4 at 1am", art="weekly"))
    jetzt = _berlin(2026, 12, 2, 10, 0)
    assert _als_ts(_erkennen(text, jetzt)) == _berlin(2026, 12, 4, 1, 0)
    assert _als_ts(_erkennen(text, jetzt)) == datetime(2026, 12, 4, 0, 0,
                                                       tzinfo=timezone.utc).timestamp()


def test_ac2_wochenlimit_ueber_den_jahreswechsel():
    text = _bildschirm(_meldung(zeit="Jan 2 at 3:30pm", art="weekly"))
    assert _als_ts(_erkennen(text, _berlin(2026, 12, 30, 9, 0))) == _berlin(2027, 1, 2, 15, 30)


# --- AC-3: keine Pause ------------------------------------------------------------

@pytest.mark.parametrize("text", [
    # Zitat im Fliesstext
    "⏺ Die Meldung „You've hit your 5-hour limit · resets 3:40pm "
    "(Europe/Berlin)“ erkennt der Dienst.\n" + LINIE + "\n❯ \n" + LINIE,
    "⏺ Beispiel: You've hit your 5-hour limit · resets 3:40pm (Europe/Berlin)\n"
    + LINIE + "\n❯ \n" + LINIE,
    # spaetere Antwort
    _bildschirm(_meldung(), danach=["⏺ Ich mache weiter."]),
    # spaetere Eingabe
    _bildschirm(_meldung(), danach=["❯ mach bitte weiter"]),
    # unlesbare Zeit
    _bildschirm(_meldung(zeit="soon")),
    _bildschirm(_meldung(zeit="13:99pm")),
    _bildschirm(_meldung(zeit="Foo 4 at 1am", art="weekly")),
    # 5-Stunden-Meldung, deren Zeit ueber 5 Stunden voraus laege
    _bildschirm(_meldung(zeit="9pm")),          # 6 h voraus
    _bildschirm(_meldung(zeit="2:30pm")),       # schon vorbei -> morgen, alte Meldung
    # nichts
    NORMAL, "", None,
], ids=["zitat", "zitat_beispiel", "antwort_danach", "eingabe_danach", "soon", "99min",
        "monat", "ueber_5h", "alt", "normal", "leer", "none"])
def test_ac3_keine_pause(text):
    assert _erkennen(text, J) is None


@pytest.mark.parametrize("zeit,erwartet", [
    ("Dec 24 at 1am", _berlin(2026, 12, 24, 1, 0)),  # 7,4 Tage voraus: gilt
    ("Dec 30 at 1am", None),                          # 13 Tage voraus: alte Meldung
    ("Dec 16 at 1am", None),                          # heute schon vorbei -> 2027: alt
])
def test_ac3_datierte_meldung_mehr_als_8_tage_voraus_ist_alt(zeit, erwartet):
    bis = _erkennen(_bildschirm(_meldung(zeit=zeit, art="weekly")), J)
    assert (None if bis is None else _als_ts(bis)) == erwartet


def test_ac3_wochenlimit_darf_weit_voraus_liegen():
    text = _bildschirm(_meldung(zeit="Dec 20 at 1am", art="weekly"))
    assert _als_ts(_erkennen(text, J)) == _berlin(2026, 12, 20, 1, 0)


# --- AC-4: plan -------------------------------------------------------------------

def _steht(n=5, rechner="iMac", pane="p5", **extra):
    """Stehende Sitzung (idle, next mit /), Phase seit 10 min, steht seit 6 min."""
    return dict({"issue": n, "rechner": rechner, "phase": "phase6_implement", "pane": pane,
                 "repo": REPO, "zustand": "arbeitet", "seit": J - 600, "agent_status": "idle",
                 "next": BEFEHL, "wartet": "", "wartet_bis": "", "steht_seit": J - 360},
                **extra)


@pytest.mark.parametrize("extra", [
    {},                                                             # Anstoss faellig
    {"zustand": "wartet_auf_dich", "next": "", "state": "du"},      # state=du
    {"wartet": "Aussenpruefung", "wartet_bis": _iso(J - 60), "next": ""},  # Frist vorbei
    {"seit": J - 10 * 3600, "next": "", "steht_seit": None},        # waere Haenger
], ids=["anstoss", "state_du", "frist_vorbei", "haenger"])
def test_ac4_plan_liefert_nur_melden_pausiert(extra):
    import dirigent
    import dirigent_po
    import dirigent_stoerung
    s = _steht(**extra)
    ist = {"sitzungen": [s], "claims": [], "erreichbar": {},
           "limit": {"iMac|p5": {"bis": _iso(BIS), "rechner": "iMac"}}}
    soll = [{"n": 5, "status": "open", "repo": REPO}]
    aktionen = [a for a in dirigent.plan(soll, ist, {"iMac": 2}, J) if a.get("issue") == 5]
    assert [a["art"] for a in aktionen] == ["melden_pausiert"], aktionen
    assert _als_ts(aktionen[0]["bis"]) == BIS
    assert aktionen[0]["pane"] == "p5" and aktionen[0]["rechner"] == "iMac"
    assert "melden_pausiert" in dirigent_stoerung.KLARE_ARTEN
    assert not dirigent_stoerung.ist_unklar(aktionen[0])
    assert dirigent_po._steht(soll, {"sitzungen": [], "gestartet": {}}, aktionen) is False


# --- Dienst: Attrappen ------------------------------------------------------------

class Herdr:
    """`_pp_quick`-Attrappe: `bildschirm` (Pane -> Text) und `status` (Pane -> agent_status)
    sind veraenderbar; Pane nicht in `status` = weg."""

    def __init__(self, monkeypatch):
        import herdr_bridge
        self.bildschirm, self.status, self.lesefehler = {}, {}, False
        monkeypatch.setattr(herdr_bridge, "_binary", lambda: "/fake/herdr")
        monkeypatch.setattr(herdr_bridge, "_pp_quick", self.quick)

    def quick(self, binary, argv, timeout, with_err=False):
        rest = list(argv[2:] if list(argv[:1]) == ["--machine"] else argv)
        if self.lesefehler and rest[:2] in (["pane", "read"], ["agent", "list"]):
            out = None
        elif rest[:2] == ["pane", "get"]:
            pane = rest[2]
            out = ((0, json.dumps({"result": {"pane": {"pane_id": pane,
                                                        "workspace_id": "ws-" + pane}}}))
                   if pane in self.status else (1, ""))
        elif rest[:2] == ["agent", "list"]:
            out = (0, json.dumps({"result": {"agents": [
                {"pane_id": p, "agent": "claude", "agent_status": st}
                for p, st in self.status.items()]}}))
        elif rest[:2] == ["pane", "read"]:
            out = (0, self.bildschirm.get(rest[2], ""))
        else:
            out = (0, json.dumps({"result": {}}))
        if out is not None and with_err:
            return out + ("",)
        return out


class Lage:
    """Ist-Attrappe: Sitzungen und fremde Sitzungen (`erkannt`) zur Laufzeit aenderbar."""

    def __init__(self, herdr):
        self.herdr, self.sitzungen, self.erkannt = herdr, [], []

    def setzen(self, sitzungen=None, erkannt=None, bildschirm=None):
        if sitzungen is not None:
            self.sitzungen = list(sitzungen)
        if erkannt is not None:
            self.erkannt = list(erkannt)
        self.herdr.status = {s["pane"]: s["agent_status"]
                             for s in self.sitzungen + self.erkannt}
        self.herdr.status.update({p: "idle" for p in (bildschirm or {})
                                  if p not in self.herdr.status})
        self.herdr.bildschirm.update(bildschirm or {})

    def __call__(self, auftrag, soll, jetzt):
        nummern = {int(s["n"]) for s in soll}
        return {"sitzungen": [dict(s) for s in self.sitzungen  # ohne Soll: alle des Repos
                              if not soll or s["issue"] in nummern],
                "claims": [], "erreichbar": {}, "erkannt": [dict(e) for e in self.erkannt]}


def _dienst(tmp_path, monkeypatch, ketten, status):
    """Dienst auf dem Server; Rueckgabe: (Modul, Datenordner, Lage, Prompts, Starts)."""
    import herdr_bridge
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status=status, rechner="Server")
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: f"~/{repo}")
    lage = Lage(Herdr(monkeypatch))
    monkeypatch.setattr(dd, "ist_sammeln", lage)
    prompts, geschlossen = [], []

    def prompt(pane, text, machine=None):
        prompts.append({"pane": pane, "text": text, "machine": machine})
        return True, "gesendet"

    def zu(pane, machine=None):
        geschlossen.append((pane, machine))
        return True, "zu"
    monkeypatch.setattr(herdr_bridge, "prompt_pane", prompt)
    monkeypatch.setattr(herdr_bridge, "close_pane_workspace", zu)
    monkeypatch.setattr(herdr_bridge, "kein_agent", lambda pane, machine=None: False)
    monkeypatch.setattr(dd, "issue_kommentar", lambda repo, n, text: (True, "ok"))
    starts = _starts(monkeypatch)
    for glieder in ketten:
        dd.auftrag_add(REPO, glieder)
    return dd, ordner, lage, prompts, starts, geschlossen


def _limit_json(ordner):
    pfad = ordner / "limit.json"
    return json.loads(pfad.read_text()) if pfad.exists() else None


def _zeilen(ordner, art):
    return [z for z in _protokoll(ordner) if z["aktion"].get("art") == art]


def _fortsetzen(prompts):
    import dirigent_limit
    assert isinstance(dirigent_limit.FORTSETZEN, str) and dirigent_limit.FORTSETZEN.strip()
    return [p for p in prompts if p["text"] == dirigent_limit.FORTSETZEN]


def _umsetzungs_starts(starts):
    return [s for s in starts if str(s["label"]).startswith("#")]


# --- AC-5: Stillhalten je Rechner ------------------------------------------------

def test_ac5_gesperrter_imac_startet_nichts_freier_rechner_wie_bisher(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, starts, _zu = _dienst(
        tmp_path, monkeypatch, [["#5", "#6", "#7", "#11"], ["#8", "#9"]],
        {n: "open" for n in (5, 6, 7, 8, 9, 11)})
    lage.setzen(sitzungen=[
        _steht(5, pane="p5", seit=J - 10 * 3600),                          # pausiert
        _steht(6, pane="p6"),                                              # Anstoss faellig
        _steht(7, pane="p7", next="", wartet="Aussenpruefung", wartet_bis=_iso(J - 60)),
        _steht(11, rechner="MacBook Pro", pane="m11")],                    # freier Rechner
        bildschirm={"p5": LIMIT, "p6": NORMAL, "p7": NORMAL, "m11": NORMAL})
    assert dd.run(jetzt=J) == 0
    assert [p for p in prompts if p["machine"] == "iMac"] == [], prompts
    assert {"pane": "m11", "text": BEFEHL, "machine": "MacBook Pro"} in prompts
    neu = _umsetzungs_starts(starts)
    assert [s["label"] for s in neu] == ["#8"], starts
    assert neu[0]["machine"] != "iMac"
    assert not _fragen(starts)  # keine Haenger-/Steht-Frage fuer iMac-Sitzungen
    assert not _zeilen(ordner, "melden_pausiert")


# --- AC-6: Fragesitzungen weichen aus ------------------------------------------

def _haenger(n=11, rechner="MacBook Pro", pane="m11"):
    return _steht(n, rechner=rechner, pane=pane, agent_status="working", next="",
                  steht_seit=None, seit=J - 10 * 3600)


def test_ac6_frage_auf_rechner_des_dienstes_wenn_imac_gesperrt(tmp_path, monkeypatch):
    dd, ordner, lage, _p, starts, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#11"]],
                                                {5: "open", 11: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5"), _haenger()],
                bildschirm={"p5": LIMIT, "m11": NORMAL})
    assert dd.run(jetzt=J) == 0
    fragen = _fragen(starts)
    assert len(fragen) == 1, starts
    assert fragen[0]["machine"] is None  # Server = Rechner des Dienstes, nicht der iMac


def test_ac6_beide_gesperrt_keine_frage_ohne_fehler_und_anlauf(tmp_path, monkeypatch):
    dd, ordner, lage, _p, starts, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#11", "#12"]],
                                                {5: "open", 11: "open", 12: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5"), _haenger(),
                           _steht(12, rechner="Server", pane="s12")],
                bildschirm={"p5": LIMIT, "m11": NORMAL, "s12": LIMIT})
    for t in (J, J + MIN):
        assert dd.run(jetzt=t) == 0
    assert not _fragen(starts), starts
    ablage = json.loads((ordner / "stoerungen.json").read_text()) \
        if (ordner / "stoerungen.json").exists() else {}
    assert not [e for e in ablage.values()
                if isinstance(e, dict) and ("anlauf" in e or "pane" in e)], ablage
    assert not [z for z in _protokoll(ordner)
                if str(z["ergebnis"]).startswith("fehler")], _protokoll(ordner)


# --- AC-7: Fortsetzen genau einmal -----------------------------------------------

def test_ac7_fortsetzen_genau_einmal_dann_5_min_kein_anstoss(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, _s, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                                 {5: "open", 6: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5")], bildschirm={"p5": LIMIT})
    assert dd.run(jetzt=J) == 0
    assert dd.run(jetzt=BIS + 30) == 0
    assert prompts == [], prompts  # vor Ablauf der 60 Sekunden nichts
    assert dd.run(jetzt=FORT) == 0
    assert _fortsetzen(prompts) == prompts
    assert prompts[0]["pane"] == "p5" and prompts[0]["machine"] == "iMac"
    zeilen = _zeilen(ordner, "fortsetzen")
    assert len(zeilen) == 1 and zeilen[0]["ergebnis"] == "ok"
    assert zeilen[0]["aktion"].get("rechner") == "iMac"
    assert zeilen[0]["aktion"].get("pane") == "p5"
    lage.setzen(bildschirm={"p5": WEITER})  # steht wieder, Anstoss waere sonst faellig
    for t in (FORT + MIN, FORT + 3 * MIN, FORT + 5 * MIN - 10):
        assert dd.run(jetzt=t) == 0
    assert len(prompts) == 1, prompts
    assert len(_zeilen(ordner, "fortsetzen")) == 1


# --- AC-8: fremde Sitzung --------------------------------------------------------

def _fremd(rechner="iMac", pane="f1", status="idle"):
    return {"rechner": rechner, "pane": pane, "repo": FREMD, "issue": 42,
            "agent_status": status, "wartet": "", "phase": "phase6_implement"}


def test_ac8_fremde_sitzung_sperrt_aber_bekommt_nichts(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, starts, _zu = _dienst(tmp_path, monkeypatch, [["#8", "#9"]],
                                                     {8: "open", 9: "open"})
    lage.setzen(erkannt=[_fremd()], bildschirm={"f1": LIMIT})
    assert dd.run(jetzt=J) == 0
    neu = _umsetzungs_starts(starts)
    assert neu and all(s["machine"] != "iMac" for s in neu), starts
    eintraege = _limit_json(ordner)
    assert [e["rechner"] for e in eintraege] == ["iMac"]
    assert dd.run(jetzt=FORT) == 0
    assert dd.run(jetzt=FORT + MIN) == 0
    assert [p for p in prompts if p["pane"] == "f1"] == []


# --- AC-9: neue Meldung nach dem Fortsetzen --------------------------------------

def _bis_fortgesetzt(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, starts, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                                     {5: "open", 6: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5")], bildschirm={"p5": LIMIT})
    assert dd.run(jetzt=J) == 0
    assert dd.run(jetzt=FORT) == 0
    assert len(_fortsetzen(prompts)) == 1
    lage.setzen(sitzungen=[_steht(5, pane="p5", agent_status="working", steht_seit=None)],
                bildschirm={"p5": WEITER})
    assert dd.run(jetzt=FORT + 2 * MIN) == 0
    return dd, ordner, lage, prompts, starts


def test_ac9_neue_meldung_pausiert_erneut(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, starts = _bis_fortgesetzt(tmp_path, monkeypatch)
    t = FORT + 5 * MIN + 10                       # 15:46:11
    neu_bis = _berlin(2026, 12, 16, 20, 40)       # 4 h 54 min voraus
    lage.setzen(sitzungen=[_steht(5, pane="p5", steht_seit=t - 120)],
                bildschirm={"p5": _bildschirm(_meldung(zeit="8:40pm"))})
    assert dd.run(jetzt=t) == 0
    eintraege = _limit_json(ordner)
    assert len(eintraege) == 1 and eintraege[0]["rechner"] == "iMac"
    assert _als_ts(eintraege[0]["bis"]) == neu_bis
    assert len(prompts) == 1, prompts  # kein Anstoss, kein zweites Fortsetzen
    assert not _fragen(starts)


def test_ac9_nur_alte_meldung_verhalten_wie_bisher(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, starts = _bis_fortgesetzt(tmp_path, monkeypatch)
    t = FORT + 5 * MIN + 10
    lage.setzen(sitzungen=[_steht(5, pane="p5", steht_seit=J - 360)],
                bildschirm={"p5": LIMIT})
    assert dd.run(jetzt=t) == 0
    assert dd.run(jetzt=t + 6 * MIN) == 0
    assert _limit_json(ordner) == []
    angestossen = [p for p in prompts if p["text"] == BEFEHL]
    assert angestossen or _fragen(starts), (prompts, starts)  # nicht mehr still
    assert len(_fortsetzen(prompts)) == 1


# --- AC-10: frueher frei ----------------------------------------------------------

def test_ac10_konto_frueher_frei_sperre_endet_rest_wird_fortgesetzt(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, _s, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                                 {5: "open", 6: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5"), _steht(6, pane="p6")],
                bildschirm={"p5": LIMIT, "p6": LIMIT})
    assert dd.run(jetzt=J) == 0
    assert [e["rechner"] for e in _limit_json(ordner)] == ["iMac"]
    t = J + 10 * MIN  # 15:10, nach Kontowechsel arbeitet p5 weiter
    lage.setzen(sitzungen=[_steht(5, pane="p5", agent_status="working", steht_seit=None),
                           _steht(6, pane="p6")],
                bildschirm={"p5": WEITER})
    assert dd.run(jetzt=t) == 0
    assert prompts == [], prompts  # noch keine 60 Sekunden frei
    assert dd.run(jetzt=t + 65) == 0
    assert _limit_json(ordner) == []
    assert _fortsetzen(prompts) == [{"pane": "p6", "text": prompts[0]["text"],
                                     "machine": "iMac"}], prompts
    ende = _zeilen(ordner, "limit_ende")
    assert len(ende) == 1 and ende[0]["aktion"].get("rechner") == "iMac"


# --- AC-11: einmal sichtbar --------------------------------------------------------

def test_ac11_drei_pausierte_ein_eintrag_eine_zeile(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, _s, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6", "#7"]],
                                                 {5: "open", 6: "open", 7: "open"})
    lage.setzen(sitzungen=[_steht(n, pane=f"p{n}") for n in (5, 6, 7)],
                bildschirm={f"p{n}": LIMIT for n in (5, 6, 7)})
    for t in (J, J + MIN, J + 2 * MIN):
        assert dd.run(jetzt=t) == 0
    eintraege = _limit_json(ordner)
    assert len(eintraege) == 1, eintraege
    assert set(eintraege[0]) == {"rechner", "bis"}
    assert eintraege[0]["rechner"] == "iMac" and _als_ts(eintraege[0]["bis"]) == BIS
    beginn = _zeilen(ordner, "limit_beginn")
    assert len(beginn) == 1 and beginn[0]["aktion"].get("rechner") == "iMac"
    assert not _zeilen(ordner, "melden_pausiert")
    assert dd.run(jetzt=FORT) == 0
    assert _limit_json(ordner) == []
    assert len(_zeilen(ordner, "limit_ende")) == 1
    assert sorted(p["pane"] for p in _fortsetzen(prompts)) == ["p5", "p6", "p7"]
    assert len(_zeilen(ordner, "fortsetzen")) == 3


def test_merken_ruecksetzzeit_bleibt_auch_wenn_pane_verschwindet(tmp_path, monkeypatch):
    dd, ordner, lage, _p, starts, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                                {5: "open", 6: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5")], bildschirm={"p5": LIMIT})
    assert dd.run(jetzt=J) == 0
    zustand = json.loads((ordner / "zustand.json").read_text())
    eintrag = zustand["limit"]["iMac|p5"]
    assert eintrag["rechner"] == "iMac" and _als_ts(eintrag["bis"]) == BIS
    lage.setzen(sitzungen=[], bildschirm={})
    lage.herdr.status = {}  # Pane weg
    assert dd.run(jetzt=J + 5 * MIN) == 0
    eintraege = _limit_json(ordner)
    assert [e["rechner"] for e in eintraege] == ["iMac"]
    assert _als_ts(eintraege[0]["bis"]) == BIS
    assert all(s["machine"] != "iMac" for s in _umsetzungs_starts(starts)), starts


# --- AC-12: eigene Sondersitzungen ------------------------------------------------

def test_ac12_pane_lesen_limit_meldung_gilt_als_working(tmp_path, monkeypatch):
    import herdr_bridge
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(tmp_path / "leer"))
    tag = datetime.fromtimestamp(time.time(), BERLIN) + timedelta(days=2)  # gilt immer
    woche = _bildschirm(_meldung(zeit=f"{tag:%b} {tag.day} at 1am", art="weekly"))
    for status in ("idle", "done"):
        agents = {"result": {"agents": [{"pane_id": "pF", "agent_status": status}]}}
        _pp_attrappe(monkeypatch, {
            ("pane", "get"): (0, json.dumps({"result": {"pane": {"pane_id": "pF"}}})),
            ("agent", "list"): (0, json.dumps(agents)),
            ("pane", "read"): (0, woche)})
        gelesen = herdr_bridge.pane_lesen("pF", "iMac")
        assert gelesen is not None and gelesen[0] == "working", (status, gelesen)
        assert "weekly limit" in gelesen[1]


@pytest.mark.parametrize("text", [
    NORMAL, _bildschirm(_meldung(zeit="Dec 4 at 1am", art="weekly"),
                        danach=["⏺ Ich mache weiter."])])
def test_ac12_pane_lesen_ohne_gueltige_meldung_unveraendert(monkeypatch, text):
    import herdr_bridge
    agents = {"result": {"agents": [{"pane_id": "pF", "agent_status": "idle"}]}}
    _pp_attrappe(monkeypatch, {
        ("pane", "get"): (0, json.dumps({"result": {"pane": {"pane_id": "pF"}}})),
        ("agent", "list"): (0, json.dumps(agents)),
        ("pane", "read"): (0, text)})
    assert herdr_bridge.pane_lesen("pF")[0] == "idle"


def test_ac12_fragesitzung_am_limit_bleibt_und_wird_fortgesetzt(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, _s, geschlossen = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                                         {5: "open", 6: "open"})
    auftrag = dd.auftrag_list()[0]
    key = f"{auftrag['schluessel']}|melden_haenger|5"
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "stoerungen.json").write_text(json.dumps({key: {
        "seit": J - 3600, "pane": "pF", "workspace": "wF", "rechner": "iMac",
        "issue": f"{REPO}#5", "anlauf": 1, "idle_seit": J - 3600}}))
    lage.setzen(bildschirm={"pF": LIMIT})
    for t in (J, J + 20 * MIN, BIS - MIN):
        assert dd.run(jetzt=t) == 0
    assert geschlossen == [], geschlossen
    assert not _zeilen(ordner, "fragesitzung_schliessen")
    ablage = json.loads((ordner / "stoerungen.json").read_text())
    assert ablage[key].get("pane") == "pF"
    assert dd.run(jetzt=FORT) == 0
    assert _fortsetzen(prompts) == [{"pane": "pF", "text": prompts[0]["text"],
                                     "machine": "iMac"}], prompts
    assert geschlossen == []


# --- Was sich nicht aendern darf ---------------------------------------------------

def test_ohne_limit_meldung_wie_bisher(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, starts, _zu = _dienst(tmp_path, monkeypatch,
                                                     [["#5", "#6"], ["#8", "#9"]],
                                                     {n: "open" for n in (5, 6, 8, 9)})
    lage.setzen(sitzungen=[_steht(5, pane="p5")], bildschirm={"p5": NORMAL})
    assert dd.run(jetzt=J) == 0
    assert prompts == [{"pane": "p5", "text": BEFEHL, "machine": "iMac"}]
    assert [s["machine"] for s in _umsetzungs_starts(starts)] == ["iMac"]
    assert _limit_json(ordner) in (None, [])


def test_arbeitende_sitzung_mit_meldung_sperrt_nicht(tmp_path, monkeypatch):
    dd, ordner, lage, _p, starts, _zu = _dienst(tmp_path, monkeypatch, [["#8", "#9"]],
                                                {8: "open", 9: "open"})
    lage.setzen(erkannt=[_fremd(status="working")], bildschirm={"f1": LIMIT})
    assert dd.run(jetzt=J) == 0
    assert [s["machine"] for s in _umsetzungs_starts(starts)] == ["iMac"]
    assert _limit_json(ordner) in (None, [])


def test_lesefehler_bricht_nicht_ab_und_sperrt_nicht(tmp_path, monkeypatch):
    dd, ordner, lage, _p, starts, _zu = _dienst(tmp_path, monkeypatch, [["#8", "#9"]],
                                                {8: "open", 9: "open"})
    lage.setzen(erkannt=[_fremd()], bildschirm={"f1": LIMIT})
    lage.herdr.lesefehler = True
    assert dd.run(jetzt=J) == 0
    assert [s["machine"] for s in _umsetzungs_starts(starts)] == ["iMac"]
    assert _limit_json(ordner) in (None, [])


def test_alte_zustand_json_ohne_limit_lesbar(tmp_path, monkeypatch):
    dd, ordner, _l, _p, _s, _zu = _dienst(tmp_path, monkeypatch, [["#8", "#9"]],
                                          {8: "open", 9: "open"})
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "zustand.json").write_text(json.dumps({"gestartet": {}, "angestossen": {}}))
    gelesen = dd._zustand_lesen(J)
    assert gelesen.get("limit") == {}, sorted(gelesen)
    assert dd.run(jetzt=J) == 0


# --- Nachtrag: alte Meldung sperrt nie erneut; Sperre vor dem ersten Auftrag ---------

TAG = 24 * 3600


@pytest.mark.parametrize("zeit,art,bis", [
    ("Dec 18 at 1am", "weekly", _berlin(2026, 12, 18, 1, 0)),
    ("1am", "weekly", _berlin(2026, 12, 17, 1, 0)),
    ("1am", "Opus", _berlin(2026, 12, 17, 1, 0)),
    ("3:40pm", "5-hour", BIS),  # F003: am Folgetag waere dieselbe Zeile wieder "gueltig"
], ids=["woche_datiert", "woche_ohne_datum", "opus_ohne_datum", "fuenf_stunden"])
def test_ac9_alte_meldung_fremder_sitzung_sperrt_nie_erneut(tmp_path, monkeypatch, zeit, art,
                                                           bis):
    dd, ordner, lage, prompts, starts, _zu = _dienst(tmp_path, monkeypatch, [["#8", "#9"]],
                                                     {8: "open", 9: "open"})
    lage.setzen(erkannt=[_fremd()], bildschirm={"f1": _bildschirm(_meldung(zeit=zeit, art=art))})
    assert dd.run(jetzt=J) == 0
    assert [e["rechner"] for e in _limit_json(ordner)] == ["iMac"]
    for t in (bis + 61, bis + 120, bis + 10 * MIN, bis + 20 * 3600, bis + 21 * 3600,
              bis + TAG, bis + 44 * 3600, bis + 2 * TAG + 5,
              bis + 8 * TAG):
        del starts[:]
        assert dd.run(jetzt=t) == 0
        assert _limit_json(ordner) == [], t
        assert [s["machine"] for s in _umsetzungs_starts(starts)] in ([], ["iMac"]), t
        gelesen = dd._zustand_lesen(t)
        assert gelesen["limit"] == {}, (t, gelesen["limit"])
    assert prompts == []
    assert len(_zeilen(ordner, "limit_beginn")) == 1


@pytest.mark.parametrize("art", ["weekly", "Opus"])
def test_ac9_alte_meldung_ohne_datum_eigene_sitzung_wie_bisher(tmp_path, monkeypatch, art):
    dd, ordner, lage, prompts, starts, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                                     {5: "open", 6: "open"})
    text = _bildschirm(_meldung(zeit="1am", art=art))
    bis = _berlin(2026, 12, 17, 1, 0)
    lage.setzen(sitzungen=[_steht(5, pane="p5")], bildschirm={"p5": text})
    assert dd.run(jetzt=J) == 0
    assert dd.run(jetzt=bis + 61) == 0
    assert len(_fortsetzen(prompts)) == 1
    for t in (bis + 61 + 5 * MIN + 10, bis + TAG, bis + 3 * TAG):
        assert dd.run(jetzt=t) == 0
        assert _limit_json(ordner) == [], t
    assert len(_fortsetzen(prompts)) == 1
    assert [p for p in prompts if p["text"] == BEFEHL] or _fragen(starts)


def test_ac5_erster_lauf_sperre_vor_jedem_auftrag(tmp_path, monkeypatch):
    # Auftrag mit Start und Anstoss auf dem iMac kommt zuerst, die Limit-Sitzung danach
    dd, ordner, lage, prompts, starts, _zu = _dienst(
        tmp_path, monkeypatch, [["#8", "#9", "#10"], ["#5", "#6"]],
        {n: "open" for n in (5, 6, 8, 9, 10)})
    lage.setzen(sitzungen=[
        _steht(9, pane="p9"),
        _steht(10, pane="p10", next="", wartet="Aussenpruefung", wartet_bis=_iso(J - 60)),
        _steht(5, pane="p5")],
        bildschirm={"p9": NORMAL, "p10": NORMAL, "p5": LIMIT})
    assert dd.run(jetzt=J) == 0
    assert [p for p in prompts if p["machine"] == "iMac"] == [], prompts
    neu = _umsetzungs_starts(starts)
    assert [s["label"] for s in neu] == ["#8"] and neu[0]["machine"] != "iMac", starts
    assert [e["rechner"] for e in _limit_json(ordner)] == ["iMac"]


# --- Gegenpruefung (F001-F011) ------------------------------------------------------

@pytest.mark.parametrize("box", ['\u276f Try "how do I log an error?"', "\u276f continue",
                                 "\u276f /usage-credits", "\u276f"])
def test_f001_entwurf_im_eingabefeld_hebt_meldung_nicht_auf(box):
    text = LIMIT.replace("\u276f \n", box + "\n") + "\n\n  \u23fa main\n  \u25ef agent"
    assert _als_ts(_erkennen(text, J)) == BIS


def test_f001_abgeschickte_eingabe_im_verlauf_zaehlt_weiter():
    text = _bildschirm(_meldung(), danach=["\u276f mach weiter"]).replace(
        "\u276f \n", '\u276f Try "x"\n')
    assert _erkennen(text, J) is None


@pytest.mark.parametrize("antwort", ["\u25cf Weiter.", "\u203a Weiter.", "\u23fa Weiter."])
def test_f010_alle_antwort_marker(antwort):
    assert _erkennen(_bildschirm(_meldung(), danach=[antwort]), J) is None


def _zustand_datei(ordner, daten):
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "zustand.json").write_text(json.dumps(daten))


def test_f004_pane_lesen_alte_meldung_nie_working(tmp_path, monkeypatch):
    import dirigent_dienst as dd
    import herdr_bridge
    ordner = tmp_path / "daten"
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(ordner))
    monkeypatch.setattr(dd, "eigener_rechner", lambda: "Server")
    tag = datetime.fromtimestamp(time.time(), BERLIN) + timedelta(days=2)
    zeile = _meldung(zeit=f"{tag:%b} {tag.day} at 1am", art="weekly")
    agents = {"result": {"agents": [{"pane_id": "pF", "agent_status": "idle"}]}}
    _pp_attrappe(monkeypatch, {
        ("pane", "get"): (0, json.dumps({"result": {"pane": {"pane_id": "pF"}}})),
        ("agent", "list"): (0, json.dumps(agents)),
        ("pane", "read"): (0, _bildschirm(zeile))})
    assert herdr_bridge.pane_lesen("pF")[0] == "working"
    _zustand_datei(ordner, {"limit_alt": {"Server|pF": zeile}})
    assert herdr_bridge.pane_lesen("pF")[0] == "idle"
    _zustand_datei(ordner, {"limit_alt": {"iMac|pF": zeile}})
    assert herdr_bridge.pane_lesen("pF", "iMac")[0] == "idle"


def test_f002_abnahme_frage_nicht_auf_gesperrtem_imac(tmp_path, monkeypatch):
    dd, ordner, lage, _p, starts, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                                {5: "open", 6: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5")], bildschirm={"p5": LIMIT})
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "abnahmen.json").write_text(json.dumps({f"{REPO}#77": {
        "status": "laeuft", "ohne_ergebnis": True, "gestartet": J - 3600}}))
    dd.run(jetzt=J)
    assert [e["rechner"] for e in _limit_json(ordner)] == ["iMac"]
    assert [s["machine"] for s in _fragen(starts)] in ([], [None]), starts


def test_f002_behandeln_liest_sperre_selbst(tmp_path, monkeypatch):
    import dirigent_stoerung as ds
    dd, ordner, _l, _p, starts, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                              {5: "open", 6: "open"})
    sperre = {"bis": _iso(BIS), "rechner": "iMac"}
    _zustand_datei(ordner, {"limit": {"iMac|p5": sperre}})
    auftrag = dd.auftrag_list()[0]
    assert ds.behandeln(auftrag, [{"art": "melden_haenger", "issue": 5, "rechner": "x"}], J,
                        {5: REPO}) is True
    assert [s["machine"] for s in _fragen(starts)] == [None]
    del starts[:]
    _zustand_datei(ordner, {"limit": {"iMac|p5": sperre,
                                      "Server|s1": dict(sperre, rechner="Server")}})
    assert ds.behandeln(auftrag, [{"art": "melden_haenger", "issue": 6, "rechner": "x"}], J,
                        {6: REPO}) is True
    assert _fragen(starts) == []


def test_f006_abschluss_startet_nicht_auf_gesperrtem_rechner(tmp_path, monkeypatch):
    import dirigent_abschluss
    dd, ordner, _l, _p, starts, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                              {5: "open", 6: "open"})
    _zustand_datei(ordner, {"limit": {"Server|s1": {"bis": _iso(BIS), "rechner": "Server"}}})
    a = {"status": "angefordert"}
    ok = dirigent_abschluss._starten(f"{REPO}#100", {"repo": REPO, "n": 100}, {}, a, True, J)
    assert ok is True and starts == [] and a["status"] == "angefordert"


def test_f005_ohne_meldung_ein_schliessen_vorgemerkt(tmp_path, monkeypatch):
    import herdr_bridge
    dd, ordner, lage, _p, _s, geschlossen = _dienst(
        tmp_path, monkeypatch, [["#5", "#6"], ["#5", "#9"]], {5: "closed", 6: "open", 9: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5")], bildschirm={"p5": NORMAL})

    def zu(pane, machine=None):
        ok = bool(lage.sitzungen)
        geschlossen.append((pane, ok))
        lage.sitzungen = []
        return (ok, "zu") if ok else (False, "Pane weg")
    monkeypatch.setattr(herdr_bridge, "close_pane_workspace", zu)
    rc = dd.run(jetzt=J)
    import dirigent_fenster  # #1074: der Lauf merkt nur vor, geschlossen wird nach Ruhe
    assert geschlossen == []
    assert [v.get("zu") for v in dirigent_fenster.zuordnung().values()] == [5]
    assert rc == 0


def test_f007_schreibfehler_nie_zweites_senden(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, _s, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                                 {5: "open", 6: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5")], bildschirm={"p5": LIMIT})
    dd.run(jetzt=J)
    echt, kaputt = dd._schreiben, {"limit.json"}

    def schreiben(name, daten):
        if name in kaputt:
            raise OSError("voll")
        return echt(name, daten)
    monkeypatch.setattr(dd, "_schreiben", schreiben)
    dd.run(jetzt=FORT)
    dd.run(jetzt=FORT + MIN)
    assert len(_fortsetzen(prompts)) == 1
    kaputt.add("zustand.json")
    dd.run(jetzt=FORT + 2 * MIN)
    kaputt.clear()
    dd.run(jetzt=FORT + 3 * MIN)
    assert len(_fortsetzen(prompts)) == 1


def test_f007_zustand_nicht_schreibbar_kein_senden(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, _s, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                                 {5: "open", 6: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5")], bildschirm={"p5": LIMIT})
    dd.run(jetzt=J)
    echt = dd._schreiben

    def schreiben(name, daten):
        if name == "zustand.json":
            raise OSError("voll")
        return echt(name, daten)
    monkeypatch.setattr(dd, "_schreiben", schreiben)
    dd.run(jetzt=FORT)
    dd.run(jetzt=FORT + MIN)
    assert _fortsetzen(prompts) == []
    monkeypatch.setattr(dd, "_schreiben", echt)
    dd.run(jetzt=FORT + 2 * MIN)
    dd.run(jetzt=FORT + 3 * MIN)
    assert len(_fortsetzen(prompts)) == 1


def test_f008_limit_schritt_auch_ohne_auftraege(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, _s, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                                 {5: "open", 6: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5")], bildschirm={"p5": LIMIT})
    dd.run(jetzt=J)
    monkeypatch.setattr(dd, "auftrag_list", lambda: [])
    assert dd.run(jetzt=FORT + 24 * 3600) == 0
    assert _limit_json(ordner) == []
    assert len(_fortsetzen(prompts)) == 1


def test_f009_nicht_an_wieder_arbeitende_senden(tmp_path, monkeypatch):
    dd, ordner, lage, prompts, _s, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                                 {5: "open", 6: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5")], bildschirm={"p5": LIMIT})
    dd.run(jetzt=J)
    lage.setzen(sitzungen=[_steht(5, pane="p5", agent_status="working", steht_seit=None)],
                bildschirm={"p5": WEITER})
    dd.run(jetzt=BIS + 10)
    dd.run(jetzt=FORT)
    dd.run(jetzt=FORT + MIN)
    assert _fortsetzen(prompts) == []


def test_f011_lesefehler_hebt_sperre_nicht_auf(tmp_path, monkeypatch):
    dd, ordner, lage, _p, _s, _zu = _dienst(tmp_path, monkeypatch, [["#5", "#6"]],
                                            {5: "open", 6: "open"})
    lage.setzen(sitzungen=[_steht(5, pane="p5")], bildschirm={"p5": LIMIT})
    dd.run(jetzt=J)
    lage.setzen(bildschirm={"p5": NORMAL})
    dd.run(jetzt=J + 60)
    lage.herdr.lesefehler = True
    dd.run(jetzt=J + 125)
    assert [e["rechner"] for e in _limit_json(ordner)] == ["iMac"]
