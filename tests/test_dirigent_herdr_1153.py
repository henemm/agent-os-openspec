"""Neuer Dirigent 4/6 (#1153): Plaetze, weitere Rechner und Nutzungslimit.

Ersatz-`hc` aus tests/test_dirigent_herdr_1150.py, als Unterklasse erweitert um Rechner:
`hc ls` liefert zusaetzlich `machines` ([{"name", "state"}]), Terminals anderer Rechner haben die
Adresse `<hc-Rechner>/t<N>` und fehlen in `hc ls`, solange ihr Rechner nicht `connected` ist;
`hc run --on <hc-Rechner>` startet dort, `hc send` wird nur aufgezeichnet. `rechner.json` und
die Ersatz-Messung (`dirigent_messung.messen`) liegen in `tmp_path`.

Angenommene Schnittstelle (Spec docs/specs/feat-1153-dirigent-plaetze.md):
- Plaetze und Ort werden ueber `dirigent_herdr.runde` gesteuert; `zustand["ort"][n]` ist der
  Rechnername aus `rechner.json` (hier "iMac", "Server").
- hc-Name eines Rechners: Feld `hc`, sonst `ssh` (iMac -> "imac", Server -> "rennwienix").
- Sperre der Zaehlung: `<Dirigent-Ordner>/plaetze.lock`.
- Nutzungslimit: `info["screen"]` aus `hc get`, Fortsetzen per `hc send` mit
  `dirigent_limit.FORTSETZEN`.
"""
import importlib
import json
import types
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from test_dirigent_herdr_1150 import (  # noqa: E402
    EIGEN, EPIC, REPO, T0, FakeHc, Liste, aufgabe)
from test_dirigent_herdr_1152 import FakeGh  # noqa: E402

dl = importlib.import_module("dirigent_limit")

L_TICKET, L_EPIC, L_PRUEF = ("openspec.dirigent_ticket", "openspec.epic",
                             "openspec.dirigent_pruefung")
EIGENER_RECHNER = "MacBook"
IMAC_ORDNER = "/Users/hem/Developer/kassenbuch"
SERVER_ORDNER = "/home/hem/kassenbuch"
ZONE = ZoneInfo("Europe/Berlin")
FREMD_EPIC = {L_TICKET: f"{REPO}#99", L_EPIC: f"{REPO}#90", "openspec.ticket": "99"}


def eigen_labels(n):
    return {L_TICKET: f"{REPO}#{n}", L_EPIC: f"{REPO}#{EPIC}", "openspec.ticket": str(n)}


# --- Ersatz-hc mit Rechnern -------------------------------------------------------

class RechnerHc(FakeHc):
    """FakeHc plus Rechner: `machines` in `hc ls`, Adressen `<Rechner>/tN`, `--on`, `send`."""

    def __init__(self, home: Path):
        super().__init__(home)
        # Das Dirigent-Terminal selbst ist kein Claude-Terminal (python, kein Agent).
        self.terminals[EIGEN]["status"] = None
        self.terminals[EIGEN]["status_ms"] = None
        self.machines = {"imac": "connected", "rennwienix": "connected"}
        self.run_unklar = False  # `hc run` startet, liefert aber None (Zeitlimit)
        self.send_fehler = False
        self.ls_fest = False  # True: `hc ls` liefert ab jetzt immer dieselbe Antwort
        self._ls_alt = None
        self.nach_run = None  # Rueckruf nach jedem `hc run` (anderer Dirigent startet)
        self._nr = 200

    # Testhilfen
    def entfernt(self, maschine, labels=None, status=None, cwd=None, seit=0.0, screen=None):
        self._nr += 1
        adr = f"{maschine}/t{self._nr}"
        self.neu(adr, cwd=cwd or IMAC_ORDNER, labels=labels, status=status, seit=seit)
        if status is None:
            self.terminals[adr]["status"] = None
        if screen is not None:
            self.terminals[adr]["screen"] = screen
        return adr

    def lokal(self, labels=None, status=None, seit=0.0, screen=None):
        adr = self.neu(cwd=str(self.home / "Developer" / REPO), labels=labels, status=status,
                       seit=seit)
        if screen is not None:
            self.terminals[adr]["screen"] = screen
        return adr

    def trennen(self, maschine, fehlt=False):
        if fehlt:
            self.machines.pop(maschine, None)
        else:
            self.machines[maschine] = "disconnected"

    def verbinden(self, maschine):
        self.machines[maschine] = "connected"

    @staticmethod
    def _maschine(adr):
        return str(adr).split("/", 1)[0] if "/" in str(adr) else None

    def _sichtbar(self, adr):
        m = self._maschine(adr)
        return m is None or self.machines.get(m) == "connected"

    def starts(self):
        """[(hc-Rechner oder None, Aufgabe)] der Umsetzungsstarts in Startreihenfolge."""
        out = []
        for a in self.run_ids:
            lab = self.terminals[a]["labels"]
            if L_TICKET in lab:
                out.append((self.terminals[a].get("_on"), int(lab[L_TICKET].split("#")[1])))
        return out

    def pruef_starts(self):
        return [(self.terminals[a].get("_on"), self.terminals[a]["labels"][L_PRUEF])
                for a in self.run_ids if L_PRUEF in self.terminals[a]["labels"]]

    def sends(self):
        return [a for a in self.aufrufe if a[0] == "send"]

    def ziel(self, argv):
        """Adresse eines `send`-Aufrufs (mit Vorsilbe), auch bei `--on <Rechner> tN`."""
        rest, on, i = argv[1:], None, 0
        pos = []
        while i < len(rest):
            if rest[i] == "--on" and i + 1 < len(rest):
                on, i = rest[i + 1], i + 2
                continue
            if rest[i].startswith("--"):
                i += 1
                continue
            pos.append(rest[i])
            i += 1
        adr = pos[0] if pos else None
        return f"{on}/{adr}" if on and adr and "/" not in adr else adr

    def fortsetzen_an(self, adr):
        return [s for s in self.sends()
                if self.ziel(s) == adr and any(dl.FORTSETZEN in str(x) for x in s)]

    # hc
    def __call__(self, argv):
        a = [x for x in argv if x != "--json"]
        cmd = a[0] if a else ""
        if cmd in ("get", "kill", "label", "send") and cmd not in self.kaputt:
            ziel = self.ziel(a) if cmd == "send" else (a[1] if len(a) > 1 else "")
            if not self._sichtbar(ziel):
                self.aufrufe.append(list(a))
                return 1, "", json.dumps({"error": {"kind": "machine_unavailable",
                                                    "message": "machine not connected"}})
        if cmd == "send":
            self.aufrufe.append(list(a))
            if self.send_fehler:
                return 1, "", json.dumps({"error": {"kind": "io"}})
            return 0, "{}", ""
        res = super().__call__(argv)
        if cmd == "run":
            if self.nach_run:
                self.nach_run(self)
            if self.run_unklar:
                return None
        return res

    def _ls(self, args):
        if self.ls_fest and self._ls_alt is not None:
            return self._ls_alt
        _rc, text, _err = super()._ls(args)
        daten = json.loads(text)
        daten["terminals"] = [t for t in daten["terminals"] if self._sichtbar(t["address"])]
        daten["machines"] = [{"name": n, "state": s} for n, s in self.machines.items()]
        res = (0, json.dumps(daten), "")
        if self.ls_fest:
            self._ls_alt = res
        return res

    def _run(self, args):
        on = args[args.index("--on") + 1] if "--on" in args else None
        if on is not None and self.machines.get(on) != "connected":
            return 1, "", json.dumps({"error": {"kind": "machine_unavailable"}})
        rc, text, err = super()._run(args)
        if on is None:
            return rc, text, err
        alt = json.loads(text)["address"]
        t = self.terminals.pop(alt)
        neu = f"{on}/{alt}"
        t["address"], t["_on"] = neu, on
        self.terminals[neu] = t
        return rc, json.dumps({"address": neu, "first_message": {"sent": True}}), err


# --- Rechner, Lagebild, Limit-Meldungen -------------------------------------------

def rechner_cfg(imac=None, server=None, eigen=None, vorne=None, eigen_zuerst=False):
    """rechner.json-Inhalt in Dateireihenfolge: iMac (2 Plaetze) vor Server (1), eigener
    Rechner (Steuerrechner, lokal) mit 0 Plaetzen am Ende."""
    cfg = {}
    for name, werte in (vorne or {}).items():
        cfg[name] = werte
    eigener = {"plaetze": 0, "zugang": "lokal", **(eigen or {})}
    if eigen_zuerst:
        cfg[EIGENER_RECHNER] = eigener
    cfg["iMac"] = {"plaetze": 2, "ssh": "imac", "mobil": False,
                   "ordner": {REPO: IMAC_ORDNER}, **(imac or {})}
    cfg["Server"] = {"plaetze": 1, "ssh": "hem@server.example", "hc": "rennwienix",
                     "mobil": False, "ordner": {REPO: SERVER_ORDNER}, **(server or {})}
    if not eigen_zuerst:
        cfg[EIGENER_RECHNER] = eigener
    return cfg


def lagebild_schreiben(ordner: Path, zeitpunkt, rechner=()):
    (ordner / "lagebild.json").write_text(json.dumps(
        {"version": 1, "zeitpunkt": zeitpunkt, "rechner": list(rechner), "ereignisse": [],
         "vorhaben": []}), encoding="utf-8")


def meldung(bis: float) -> str:
    d = datetime.fromtimestamp(bis, ZONE)
    h, ampm = d.hour % 12 or 12, "am" if d.hour < 12 else "pm"
    zeit = f"{h}:{d.minute:02d}{ampm}" if d.minute else f"{h}{ampm}"
    return f"You've hit your 5-hour limit · resets {zeit} (Europe/Berlin)"


def bildschirm(zeile: str) -> str:
    return f"⏺ Ich arbeite an der Aufgabe weiter.\n  ⎿  {zeile}\n"


BIS = T0 + 3600  # 10am Europe/Berlin, eine Stunde nach T0


@pytest.fixture
def u(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / "Developer" / REPO).mkdir(parents=True)
    dienst = tmp_path / "dirigent"
    dienst.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(dienst))
    monkeypatch.setenv("HC_TERMINAL_ID", EIGEN)
    monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", EIGENER_RECHNER)
    dh = importlib.import_module("dirigent_herdr")
    dha = importlib.import_module("dirigent_herdr_abnahme")
    messung_mod = importlib.import_module("dirigent_messung")
    hc = RechnerHc(home)
    liste = Liste(aufgabe(11), aufgabe(12, vorgaenger=[11]), aufgabe(13))
    gh = FakeGh(liste)
    monkeypatch.setattr(dh, "_hc", hc)
    monkeypatch.setattr(dh, "_aufgaben", liste)
    for name in ("issue_lesen", "kommentare_lesen", "kommentieren", "oeffnen", "freigeben",
                 "auftrag"):
        monkeypatch.setattr(dha, name, getattr(gh, name))
    ns = types.SimpleNamespace(dh=dh, dha=dha, hc=hc, liste=liste, gh=gh, dienst=dienst,
                               home=home, alt_rechner=[], messung=None, messungen=0)

    def messen(cfg, lauf=None):  # Ersatz-Messung: nie ssh
        ns.messungen += 1
        return ns.messung

    monkeypatch.setattr(messung_mod, "messen", messen)

    def cfg(**kw):
        (dienst / "rechner.json").write_text(json.dumps(rechner_cfg(**kw)), encoding="utf-8")

    ns.cfg = cfg
    cfg()
    return ns


def runde(u, z, jetzt):
    lagebild_schreiben(u.dienst, jetzt, u.alt_rechner)
    u.hc.jetzt = u.gh.jetzt = jetzt
    return u.dh.runde(REPO, EPIC, z, jetzt)


def lokal_repo(u):
    return str(u.home / "Developer" / REPO)


# --- Test 1 / AC-12: ohne rechner.json nur der eigene Rechner mit 1 Platz ---------------

def test_01_ohne_rechner_json_nur_eigener_rechner_mit_einem_platz(u):
    (u.dienst / "rechner.json").unlink()
    dr = importlib.import_module("dirigent_rechner")
    assert dr.laden() == {dr.systemname(): {"plaetze": 1}}
    u.liste.eintraege = [aufgabe(11), aufgabe(13), aufgabe(14)]
    runde(u, {}, T0)
    assert len(u.hc.runs()) == 1, u.hc.runs()
    assert u.hc.starts() == [(None, 11)], "lokal, ohne --on"
    assert u.hc.terminals[u.hc.run_ids[0]]["cwd"] == lokal_repo(u)


# --- Test 2 / AC-1: mehrere Starts in Dateireihenfolge der Rechner -----------------------

def test_02_zwei_auf_imac_dann_server_in_dateireihenfolge(u):
    u.liste.eintraege = [aufgabe(11), aufgabe(13), aufgabe(14)]
    runde(u, {}, T0)
    assert u.hc.starts() == [("imac", 11), ("imac", 13), ("rennwienix", 14)]
    for a in u.hc.run_ids:
        t = u.hc.terminals[a]
        ort = IMAC_ORDNER if t["_on"] == "imac" else SERVER_ORDNER
        assert t["cwd"] == ort, "remote mit `--cwd <ordner>` aus rechner.json"
        assert t["labels"][L_EPIC] == f"{REPO}#{EPIC}"
        assert "--on" in t["_optionen"]


def test_02_mehr_bereit_als_plaetze_startet_nur_so_viele_wie_frei(u):
    u.liste.eintraege = [aufgabe(n) for n in (11, 13, 14, 15, 16)]
    z = {}
    runde(u, z, T0)
    assert u.hc.starts() == [("imac", 11), ("imac", 13), ("rennwienix", 14)]
    for a in u.hc.run_ids:
        u.hc.status(a, "working")
    runde(u, z, T0 + 60)
    assert len(u.hc.runs()) == 3, "alle Plaetze belegt: kein weiterer Start"


# --- Test 3 / AC-4: keine Ueberbelegung -----------------------------------------------

def test_03_anderer_dirigent_startet_zwischendurch_frische_zaehlung_unter_sperre(u):
    u.liste.eintraege = [aufgabe(11), aufgabe(13), aufgabe(14)]
    erst = []

    def anderer_dirigent(hc):
        if not erst:  # nach dem ersten Start belegt ein anderer Dirigent den zweiten iMac-Platz
            erst.append(hc.entfernt("imac", labels=FREMD_EPIC, status="working"))

    u.hc.nach_run = anderer_dirigent
    runde(u, {}, T0)
    assert u.hc.starts() == [("imac", 11), ("rennwienix", 13)]
    auf_imac = [a for a, t in u.hc.terminals.items()
                if a.startswith("imac/") and t["state"] == "live"]
    assert len(auf_imac) == 2, "iMac hat 2 Plaetze und ist nicht ueberbelegt"
    cmds = [a[0] for a in u.hc.aufrufe]
    runs = [i for i, c in enumerate(cmds) if c == "run"]
    assert "ls" in cmds[runs[0] + 1:runs[1]], "vor jedem Start frisch zaehlen (hc ls)"
    assert (u.dienst / "plaetze.lock").exists()
    assert u.hc.kills() == [], "Ueberbelegung wird nie durch Beenden geloest"


def test_03_unveraenderte_ls_antwort_ueberbelegt_nicht(u):
    u.liste.eintraege = [aufgabe(n) for n in (11, 13, 14, 15)]
    u.hc.ls_fest = True  # gestartete Sitzungen erscheinen in dieser Runde nicht in `hc ls`
    runde(u, {}, T0)
    assert u.hc.starts() == [("imac", 11), ("imac", 13), ("rennwienix", 14)]


def test_03_zweiter_dirigent_eines_anderen_epics_sieht_die_belegung(u):
    u.liste.eintraege = [aufgabe(11), aufgabe(13), aufgabe(14)]
    runde(u, {}, T0)
    assert len(u.hc.starts()) == 3
    # Zweiter Dirigent: dieselben Rechner, alle Plaetze sind durch Sitzungen des ersten belegt.
    andere = [aufgabe(21), aufgabe(22)]
    u.dh._aufgaben = lambda repo, epic: [dict(e) for e in andere]  # Teardown stellt zurueck
    vorher = len(u.hc.runs())
    u.dh.runde(REPO, 20, {}, T0 + 1)
    assert len(u.hc.runs()) == vorher, "Plaetze voll: der zweite Dirigent startet nichts"


# --- Test 4 / AC-2: Ortslabel ----------------------------------------------------------

def test_04_ort_label_startet_nur_auf_diesem_rechner(u):
    u.liste.eintraege = [aufgabe(11, labels=["ort:server"])]
    runde(u, {}, T0)
    assert u.hc.starts() == [("rennwienix", 11)], "iMac ist frei, aber nicht erlaubt"
    assert u.hc.terminals[u.hc.run_ids[0]]["cwd"] == SERVER_ORDNER


def test_04_ort_label_rechner_voll_startet_nirgends_mit_protokollzeile(u):
    u.liste.eintraege = [aufgabe(11, labels=["ort:server"])]
    u.hc.entfernt("rennwienix", labels=FREMD_EPIC, status="working", cwd=SERVER_ORDNER)
    out = runde(u, {}, T0)
    assert u.hc.runs() == [], "Server voll: nirgends starten, auch nicht auf dem iMac"
    assert any("#11" in z for z in out), out


# --- Test 5 / AC-2: ordner fehlt --------------------------------------------------------

def test_05_ordner_ohne_repo_gibt_null_plaetze_und_startet_dort_nicht(u):
    u.cfg(imac={"ordner": {"anderes": "/Users/hem/Developer/anderes"}})
    dr = importlib.import_module("dirigent_rechner")
    assert dr.repo_plaetze(REPO, dr.laden())["iMac"] == 0
    u.liste.eintraege = [aufgabe(11)]
    runde(u, {}, T0)
    assert u.hc.starts() == [("rennwienix", 11)]


def test_05_ohne_ordner_eintrag_startet_remote_nichts(u):
    u.cfg(imac={"ordner": None}, server={"plaetze": 0})
    u.liste.eintraege = [aufgabe(11)]
    out = runde(u, {}, T0)
    assert u.hc.runs() == [], "remote nur mit Pfad aus `ordner`; lokal ist kein Platz"
    assert any("#11" in z for z in out), out


# --- Test 6 / AC-2: ohne_repos ---------------------------------------------------------

def test_06_ohne_repos_keine_plaetze_auf_dem_rechner(u):
    u.cfg(imac={"ohne_repos": [REPO]})
    dr = importlib.import_module("dirigent_rechner")
    assert dr.repo_plaetze(REPO, dr.laden())["iMac"] == 0
    u.liste.eintraege = [aufgabe(11), aufgabe(13)]
    runde(u, {}, T0)
    assert u.hc.starts() == [("rennwienix", 11)], "iMac ausgeschlossen, Server hat 1 Platz"


# --- Test 7 / AC-3: fremde Terminals zaehlen mit --------------------------------------

def test_07_fremder_dirigent_und_arbeitendes_claude_zaehlen_ruhendes_nicht(u):
    u.cfg(imac={"plaetze": 3})
    fremde = [
        u.hc.entfernt("imac", labels=FREMD_EPIC, status="working"),
        u.hc.entfernt("imac", status="working"),  # Claude ohne Label, arbeitet
        u.hc.entfernt("imac", status="idle", seit=600),  # Claude ohne Label, ruht
        u.hc.entfernt("imac"),  # Shell, kein Claude
    ]
    u.liste.eintraege = [aufgabe(11), aufgabe(13)]
    runde(u, {}, T0)
    assert u.hc.starts() == [("imac", 11), ("rennwienix", 13)], \
        "iMac: 3 Plaetze, 2 belegt (fremder Dirigent, arbeitendes Claude) -> 1 frei"
    assert u.hc.kills() == []
    assert all(u.hc.live(a) for a in fremde), "fremde Terminals werden nie beendet"
    for a in fremde:
        assert L_TICKET not in u.hc.terminals[a]["labels"] or a == fremde[0], \
            "fremde Terminals werden nicht uebernommen"


# --- Test 8 / AC-3: Sitzungen des alten Dirigenten laut Lagebild --------------------------

def test_08_lagebild_des_alten_dirigenten_zaehlt_eigene_nicht_doppelt(u):
    u.cfg(imac={"plaetze": 3})
    u.alt_rechner = [{"name": "iMac", "erreichbar": True, "plaetze": 4, "frei": 3}]
    eigen = u.hc.entfernt("imac", labels=eigen_labels(11), status="working")
    u.liste.eintraege = [aufgabe(11), aufgabe(13), aufgabe(14)]
    runde(u, {}, T0)
    assert u.hc.starts() == [("imac", 13), ("rennwienix", 14)], \
        "iMac: 3 Plaetze - 1 eigene - 1 alter Dirigent = 1 frei"
    assert u.hc.live(eigen) and u.hc.kills() == []


def test_08_lagebild_nicht_erreichbar_zaehlt_nicht(u):
    u.cfg(imac={"plaetze": 3})
    u.alt_rechner = [{"name": "iMac", "erreichbar": False, "plaetze": 4, "frei": 0}]
    u.liste.eintraege = [aufgabe(11), aufgabe(13), aufgabe(14)]
    runde(u, {}, T0)
    assert u.hc.starts() == [("imac", 11), ("imac", 13), ("imac", 14)]


# --- Test 9 / AC-7: Sperre durch Auslastung -------------------------------------------------

@pytest.mark.parametrize("werte", [
    {"erreichbar": True, "druck": "kritisch", "load": 1.0, "kerne": 8},
    {"erreichbar": True, "druck": "normal", "load": 8.0, "kerne": 8},
], ids=["druck_kritisch", "volle_last"])
def test_09_messung_sperrt_neue_starts_laufende_bleiben(u, werte):
    u.messung = {"iMac": werte,
                 "Server": {"erreichbar": True, "druck": "normal", "load": 0.5, "kerne": 4}}
    eigen = u.hc.entfernt("imac", labels=eigen_labels(11), status="working")
    u.liste.eintraege = [aufgabe(11), aufgabe(13), aufgabe(14)]
    runde(u, {}, T0)
    assert u.messungen >= 1, "Messung ueber dirigent_rechner.kapazitaet_holen"
    assert u.hc.starts() == [("rennwienix", 13)], "kein neuer Start auf dem gesperrten iMac"
    assert u.hc.live(eigen) and u.hc.kills() == [], "laufende Sitzung bleibt"


def test_09_ohne_messung_sperrt_nichts(u):
    u.messung = None
    u.liste.eintraege = [aufgabe(11), aufgabe(13)]
    runde(u, {}, T0)
    assert u.hc.starts() == [("imac", 11), ("imac", 13)]


# --- Test 10 / AC-5: Verbindungsabriss mit bekanntem Ort ------------------------------------

def test_10_abriss_bekannter_ort_kein_neustart_nach_rueckkehr_weiter(u):
    u.liste.eintraege = [aufgabe(11)]
    z = {}
    runde(u, z, T0)
    assert u.hc.starts() == [("imac", 11)]
    adr = u.hc.run_ids[0]
    u.hc.status(adr, "working")
    u.hc.trennen("imac")
    runde(u, z, T0 + 60)
    assert len(u.hc.runs()) == 1, "kein Neustart, der Platz auf dem iMac haelt"
    assert z["ort"][11] == "iMac"
    assert u.hc.kills() == []
    u.hc.verbinden("imac")
    runde(u, z, T0 + 120)
    assert len(u.hc.runs()) == 1, "nach der Rueckkehr ueber das Label wiedergefunden"
    assert u.hc.kills() == [] and u.hc.live(adr)


# --- Test 11 / AC-5: unbekannter Ort nach Neustart --------------------------------------------

@pytest.mark.parametrize("fehlt", [False, True], ids=["getrennt", "fehlt_in_ls"])
def test_11_unbekannter_ort_und_rechner_nicht_lesbar_startet_nirgends(u, fehlt):
    u.liste.eintraege = [aufgabe(11)]
    u.hc.entfernt("imac", labels=eigen_labels(11), status="working")
    u.hc.trennen("imac", fehlt=fehlt)
    out = runde(u, {}, T0)  # frischer Zustand = Neustart des Dirigenten
    assert u.hc.runs() == [], "Server waere frei, aber die Aufgabe koennte auf dem iMac laufen"
    assert out, "eine Zeile im Protokoll"
    # Gegenprobe: lesbar -> die Sitzung wird gefunden, auch dann kein Start
    u.hc.verbinden("imac")
    runde(u, {}, T0 + 60)
    assert u.hc.runs() == []


# --- Test 12 / AC-5: mobiler Rechner fehlt --------------------------------------------------

def test_12_mobiler_rechner_fehlt_blockiert_nichts(u):
    u.cfg(vorne={"MacBook Air": {"plaetze": 1, "ssh": "mba", "mobil": True,
                                 "ordner": {REPO: "/Users/hem/Developer/kassenbuch"}}})
    assert "mba" not in u.hc.machines
    u.liste.eintraege = [aufgabe(11)]
    runde(u, {}, T0)
    assert u.hc.starts() == [("imac", 11)]


# --- Test 13 / AC-6: Start unklar -------------------------------------------------------------

def test_13_start_unklar_ort_bleibt_und_kein_zweiter_start(u):
    u.liste.eintraege = [aufgabe(11)]
    u.hc.run_unklar = True
    z = {}
    out = runde(u, z, T0)
    assert any("Start unklar" in zeile for zeile in out), out
    assert z["ort"][11] == "iMac"
    u.hc.run_unklar = False
    adr = u.hc.run_ids[0]
    assert adr.startswith("imac/")
    u.hc.status(adr, "working")
    u.hc.trennen("imac")
    runde(u, z, T0 + 60)
    assert len(u.hc.runs()) == 1
    assert z["ort"][11] == "iMac"
    u.hc.verbinden("imac")
    runde(u, z, T0 + 120)
    assert len(u.hc.runs()) == 1, "nach der Rueckkehr ueber das Label gefunden, kein 2. Start"


# --- Test 14 / AC-5: fertige Sitzung auf nicht lesbarem Rechner -----------------------------

def test_14_fertige_sitzung_erst_nach_rueckkehr_per_kill_mit_adresse(u):
    u.liste.eintraege = [aufgabe(11)]
    z = {}
    runde(u, z, T0)
    assert u.hc.starts() == [("imac", 11)]
    adr = u.hc.run_ids[0]
    u.gh.schliessen(11)
    u.hc.status(adr, "idle", seit=120)
    u.hc.trennen("imac")
    runde(u, z, T0 + 300)
    assert u.hc.kills() == [], "auf einem nicht lesbaren Rechner wird nichts beendet"
    u.hc.verbinden("imac")
    runde(u, z, T0 + 360)
    assert u.hc.kills() == [adr], "nach der Rueckkehr: hc kill <R>/tN"
    assert "/" in adr


# --- Test 15 / AC-11: Pruefsitzung lokal mit eigenem Platz ----------------------------------

def test_15_pruefsitzung_lokal_belegt_den_lokalen_platz(u):
    u.cfg(eigen={"plaetze": 1}, eigen_zuerst=True)
    u.liste.eintraege = [aufgabe(11), aufgabe(13)]
    u.gh.schliessen(11)
    runde(u, {}, T0)
    assert u.hc.pruef_starts() == [(None, f"{REPO}#11")], "Pruefsitzung lokal, ohne --on"
    pruef = next(a for a in u.hc.run_ids if L_PRUEF in u.hc.terminals[a]["labels"])
    assert u.hc.terminals[pruef]["cwd"] == lokal_repo(u)
    assert u.hc.starts() == [("imac", 13)], \
        "der lokale Platz ist durch die Pruefung belegt, #13 geht auf den iMac"


def test_15_ohne_lokalen_platz_startet_die_pruefung_nicht(u):
    u.cfg(eigen={"plaetze": 1}, eigen_zuerst=True)
    u.hc.lokal(status="working")  # sonstiges arbeitendes Claude belegt den lokalen Platz
    u.liste.eintraege = [aufgabe(11), aufgabe(13)]
    u.gh.schliessen(11)
    runde(u, {}, T0)
    assert u.hc.pruef_starts() == []
    assert u.hc.starts() == [("imac", 13)], "andere Rechner starten weiter"


# --- Test 16 / AC-8: Limit sperrt den Rechner ----------------------------------------------

def _limit_sitzung_imac(u, n=11, bis=BIS, labels=None):
    screen = bildschirm(meldung(bis))
    assert dl.auswerten(screen, T0)[0] == bis, "Testannahme: Meldung lesbar"
    return u.hc.entfernt("imac", labels=labels or eigen_labels(n), status="idle", seit=120,
                         screen=screen)


def test_16_limit_in_der_zukunft_sperrt_rechner_andere_starten_weiter(u):
    u.liste.eintraege = [aufgabe(11), aufgabe(12), aufgabe(13)]
    adr = _limit_sitzung_imac(u)
    z = {}
    runde(u, z, T0)
    assert u.hc.starts() == [("rennwienix", 12)], "iMac gesperrt, Server startet weiter"
    assert z["limit"]["iMac"] == BIS
    assert u.hc.sends() == [] and u.hc.kills() == [] and u.hc.live(adr)


def test_16_limit_sperrt_auch_die_pruefsitzung(u):
    u.cfg(eigen={"plaetze": 2}, eigen_zuerst=True)
    screen = bildschirm(meldung(BIS))
    u.hc.lokal(labels=eigen_labels(13), status="idle", seit=120, screen=screen)
    u.liste.eintraege = [aufgabe(11), aufgabe(13), aufgabe(14)]
    u.gh.schliessen(11)
    runde(u, {}, T0)
    assert u.hc.pruef_starts() == [], "lokaler Rechner gesperrt: auch keine Pruefsitzung"
    assert u.hc.starts() == [("imac", 14)], "andere Rechner laufen weiter"


# --- Test 17 / AC-9: einmal FORTSETZEN nach bis + NACHLAUF_S ---------------------------------

def test_17_fortsetzen_genau_einmal_dann_ruhe_und_rechner_frei(u):
    u.liste.eintraege = [aufgabe(11), aufgabe(12), aufgabe(13)]
    adr = _limit_sitzung_imac(u)
    z = {}
    runde(u, z, T0)
    assert u.hc.starts() == [("rennwienix", 12)]
    u.hc.status(u.hc.run_ids[0], "working")
    assert u.hc.sends() == []
    runde(u, z, BIS + dl.NACHLAUF_S - 5)
    assert u.hc.sends() == [], "vor bis + NACHLAUF_S kein Anstoss"
    runde(u, z, BIS + dl.NACHLAUF_S + 1)
    assert len(u.hc.fortsetzen_an(adr)) == 1, u.hc.sends()
    assert len(u.hc.sends()) == 1
    assert ("imac", 13) in u.hc.starts(), "iMac ist wieder frei"
    runde(u, z, BIS + dl.NACHLAUF_S + 61)
    runde(u, z, BIS + dl.NACHLAUF_S + dl.RUHE_S - 5)
    assert len(u.hc.sends()) == 1, "innerhalb von RUHE_S kein zweiter Anstoss"


# --- Test 18 / AC-10: Meldung von gestern beim ersten Sehen -----------------------------------

def test_18_alte_meldung_sperrt_nicht_und_setzt_einmal_fort(u):
    screen = bildschirm(meldung(T0 - 3600))
    bis, zeile = dl.auswerten(screen, T0)
    assert bis is None and zeile, "Testannahme: Meldung sichtbar, Zeit abgelaufen"
    adr = u.hc.entfernt("imac", labels=eigen_labels(11), status="idle", seit=120, screen=screen)
    u.liste.eintraege = [aufgabe(11), aufgabe(12)]
    z = {}
    runde(u, z, T0)
    assert u.hc.starts() == [("imac", 12)], "keine Sperre (#1020): iMac nimmt #12 auf"
    assert len(u.hc.fortsetzen_an(adr)) == 1, u.hc.sends()
    runde(u, z, T0 + 60)
    assert len(u.hc.sends()) == 1, "nur einmal"


# --- Test 19: Limit auf fremder Sitzung ----------------------------------------------------

def test_19_limit_auf_fremder_sitzung_weder_sperre_noch_send(u):
    fremd = _limit_sitzung_imac(u, labels=FREMD_EPIC)
    u.liste.eintraege = [aufgabe(11), aufgabe(13)]
    z = {}
    runde(u, z, T0)
    assert u.hc.starts() == [("imac", 11), ("rennwienix", 13)], \
        "iMac nicht gesperrt; die fremde Sitzung belegt einen der zwei Plaetze"
    assert "iMac" not in (z.get("limit") or {})
    runde(u, z, BIS + dl.NACHLAUF_S + 1)
    assert u.hc.sends() == [] and u.hc.live(fremd)


# --- Test 20: Grund erst, wenn die Sperre eine Aufgabe ueber 15 Minuten nach bis festhaelt -----

def test_20_sperre_haelt_aufgabe_fest_grund_erst_nach_15_minuten_nach_bis(u):
    u.liste.eintraege = [aufgabe(11), aufgabe(12, labels=["ort:imac"])]
    adr = _limit_sitzung_imac(u)
    z = {}
    out = runde(u, z, T0)
    assert u.hc.runs() == [], "#12 darf nur auf den iMac, der ist gesperrt"
    assert any("imac" in zeile.lower() for zeile in out), "Sperre: eine Zeile im Protokoll"
    assert not [g for g in z["gruende"] if "#12" in g], "die Sperre allein ist kein Grund"
    u.hc.send_fehler = True  # Fortsetzen gelingt nicht: die Sperre haelt ueber bis hinaus
    runde(u, z, BIS + dl.NACHLAUF_S + 1)
    runde(u, z, BIS + 10 * 60)
    assert not [g for g in z["gruende"] if "#12" in g], "vor 15 Minuten nach bis kein Grund"
    assert not [s for s in u.hc.starts() if s[1] == 12]
    runde(u, z, BIS + 16 * 60)
    gruende = [g for g in z["gruende"] if "#12" in g]
    assert len(gruende) == 1 and "imac" in gruende[0].lower(), z["gruende"]
    assert u.hc.live(adr)
