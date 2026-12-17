"""#963: Dirigent lastet alle bekannten Rechner aus (MacBook Pro, rechner.json, Auslastung).

Spec: docs/specs/fast/dirigent-rechner-auslasten.md (AC-1 bis AC-9; AC-10 ist Echtbetrieb).

Vertraege, die diese Tests festlegen (neues Modul `core/hooks/dirigent_rechner.py`):
- `STANDARD`: {Rechner: {"plaetze", "ssh", "mobil"}} mit iMac 5/imac/False, Server 2/None/False,
  "MacBook Pro" 4/mbp/True, "MacBook Air" 0/mba/True.
- `laden(pfad=None) -> dict`: liest rechner.json ({"Rechner": {"plaetze", "ssh", "mobil",
  "ordner": {repo: pfad}}}); `pfad=None` = Kandidaten `~/henemm-infra/scripts/rechner.json`,
  `~/Developer/henemm-infra/scripts/rechner.json`; fehlt/unlesbar -> Kopie von STANDARD.
  #1049: STANDARD entfaellt; `laden()` liest die eigene Rechnerdatei (in den Tests die
  bisherige Liste aus `conftest.BISHERIGE_RECHNER`), `laden(pfad)` ohne Ersatzwerte.
- `bekannte(text) -> set | None`: Ausgabe von `herdr machine list` (tab-getrennt: id, Name,
  ssh, profile, enabled) -> Namen der `enabled`-Eintraege plus "Server"; `None` -> `None`.
- `anwenden(plaetze, erreichbar, cfg, bekannt) -> (plaetze2, erreichbar2)`: unbekannte Rechner
  (ausser "Server") und mobile, nicht erreichbare Rechner -> Plaetze 0, aus `erreichbar`
  entfernt; ein fester Rechner, der nicht antwortet, bleibt mit False stehen. Eingaben bleiben
  unveraendert.
- `ordnerplaetze(repo, plaetze, cfg) -> dict`, `ordner(repo, rechner, cfg) -> str | None`.
- `sperren(kapazitaet) -> set`: erreichbare Rechner mit `druck == "kritisch"` oder
  `load >= kerne`; None/Unlesbares -> leere Menge.
- `kapazitaet_holen(lauf=...) -> dict | None`: #1066 misst ueber `dirigent_messung.messen`;
  `lauf(argv)` liefert die Standardausgabe (str) oder wirft; nichts messbar -> None.
- `dirigent.plan`: optionaler Schluessel `ist["gesperrt"]` (Set von Rechnernamen).
- Der Dienst schlaegt `dirigent_rechner.kapazitaet_holen` zur Laufzeit als Modulattribut
  nach, liest die Rechner ueber `herdr machine list` (Binary aus `HERDR_BIN_PATH`) und die
  Platzzahlen ueber `dirigent_rechner.laden()`.

Module werden erst im Testkoerper importiert: fehlende Funktionen sind Test-FAIL,
kein Collection-Fehler.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import (  # noqa: E402
    FAKE_HERDR, JETZT, _aufrufe, _creates, _protokoll, _umgebung)

PLAETZE = {"iMac": 5, "Server": 2, "MacBook Pro": 4, "MacBook Air": 0}
MBP = "MacBook Pro"
MASCHINEN_ALLE = ("8fc8a1\tiMac\timac\tdefault\tenabled\n"
                  "91ab22\tMacBook Pro\tmbp\tdefault\tenabled\n"
                  "77cd33\tMacBook Air\tmba\tdefault\tdisabled\n")
MASCHINEN_NUR_IMAC = "8fc8a1\tiMac\timac\tdefault\tenabled\n"


def _r():
    import dirigent_rechner
    return dirigent_rechner


def _d():
    import dirigent
    return dirigent


def _offen(n, labels=None):
    return {"n": n, "status": "open", "labels": list(labels or []), "pr_offen": False,
            "vorgaenger": []}


def _ist(erreichbar=None, sitzungen=None, **extra):
    sitzungen = list(sitzungen or [])
    ist = {"sitzungen": sitzungen, "claims": [], "gestartet": {},
           "erreichbar": dict(erreichbar or {}),
           # #969: nur arbeitende Sitzungen belegen Plaetze
           "arbeitend": [{"rechner": s["rechner"], "pane": s["pane"], "repo": "r",
                          "issue": s["issue"]} for s in sitzungen
                         if s.get("zustand") == "arbeitet"]}
    ist.update(extra)
    return ist


def _sitz(n, rechner, phase="phase6_implement"):
    return {"issue": n, "rechner": rechner, "phase": phase, "zustand": "arbeitet",
            "seit": 0.0, "pane": f"p{n}"}


def _starts(aktionen):
    return {a["issue"]: a["rechner"] for a in aktionen if a["art"] == "starten"}


def _arten(aktionen):
    return [a["art"] for a in aktionen]


# --- AC-1: drei Aufgaben, drei Rechner ------------------------------------------

def test_ac1_je_ein_start_auf_imac_server_macbook_pro():
    d = _d()
    soll = [_offen(1), _offen(2), _offen(3)]
    ist = _ist({"iMac": True, "Server": True, MBP: True})
    start = _starts(d.plan(soll, ist, dict(PLAETZE), 1000.0))
    assert sorted(start.values()) == sorted(["iMac", "Server", MBP])


# --- AC-2: herdr kennt nur den iMac -----------------------------------------------

def test_ac2_bekannte_parst_herdr_machine_list():
    r = _r()
    assert r.bekannte(MASCHINEN_ALLE) == {"iMac", MBP, "Server"}
    assert r.bekannte(MASCHINEN_NUR_IMAC) == {"iMac", "Server"}
    assert r.bekannte("") == {"Server"}
    assert r.bekannte(None) is None


def test_ac2_unbekannter_rechner_keine_plaetze_kein_ausfall():
    r, d = _r(), _d()
    cfg = r.laden()  # #1049: bisherige Liste als Einstellungsdatei (conftest)
    erreichbar = {"iMac": True, "Server": True, MBP: False}  # Konfig-Liste, herdr kennt ihn nicht
    plaetze2, erreichbar2 = r.anwenden(dict(PLAETZE), dict(erreichbar), cfg,
                                       r.bekannte(MASCHINEN_NUR_IMAC))
    assert plaetze2[MBP] == 0 and plaetze2["iMac"] == 5 and plaetze2["Server"] == 2
    assert MBP not in erreichbar2
    aktionen = d.plan([_offen(1), _offen(2), _offen(3)], _ist(erreichbar2), plaetze2, 1000.0)
    assert sorted(_starts(aktionen).values()) == ["Server", "iMac"]
    assert "melden_rechner" not in _arten(aktionen)


def test_ac2_bekannt_none_laesst_alles_unveraendert():
    r = _r()
    cfg = r.laden()  # #1049: bisherige Liste als Einstellungsdatei (conftest)
    erreichbar = {"iMac": True, "Server": True, MBP: True}
    plaetze2, erreichbar2 = r.anwenden(dict(PLAETZE), dict(erreichbar), cfg, None)
    assert plaetze2 == PLAETZE and erreichbar2 == erreichbar


def test_ac2_anwenden_aendert_eingaben_nicht():
    r = _r()
    cfg = r.laden()  # #1049: bisherige Liste als Einstellungsdatei (conftest)
    plaetze, erreichbar = dict(PLAETZE), {"iMac": True, MBP: False}
    r.anwenden(plaetze, erreichbar, cfg, {"iMac", "Server"})
    assert plaetze == PLAETZE and erreichbar == {"iMac": True, MBP: False}


# --- AC-3: mobil und aus vs. fester Rechner aus ----------------------------------

def test_ac3_mobiler_rechner_aus_kein_ausfall():
    r, d = _r(), _d()
    cfg = r.laden()  # #1049: bisherige Liste als Einstellungsdatei (conftest)
    erreichbar = {"iMac": True, "Server": True, MBP: False}
    plaetze2, erreichbar2 = r.anwenden(dict(PLAETZE), dict(erreichbar), cfg,
                                       r.bekannte(MASCHINEN_ALLE))
    assert plaetze2[MBP] == 0 and MBP not in erreichbar2
    aktionen = d.plan([_offen(1), _offen(2), _offen(3)], _ist(erreichbar2), plaetze2, 1000.0)
    assert "melden_rechner" not in _arten(aktionen)
    assert MBP not in _starts(aktionen).values()


def test_ac3_fester_rechner_aus_bleibt_ausfall():
    r, d = _r(), _d()
    cfg = r.laden()  # #1049: bisherige Liste als Einstellungsdatei (conftest)
    erreichbar = {"iMac": False, "Server": True, MBP: True}
    plaetze2, erreichbar2 = r.anwenden(dict(PLAETZE), dict(erreichbar), cfg,
                                       r.bekannte(MASCHINEN_ALLE))
    assert erreichbar2.get("iMac") is False
    aktionen = d.plan([_offen(1), _offen(2)], _ist(erreichbar2), plaetze2, 1000.0)
    assert {"art": "melden_rechner", "rechner": "iMac"} in aktionen
    assert "iMac" not in _starts(aktionen).values()


# --- AC-4: volle Belegung ---------------------------------------------------------

def test_ac4_volle_belegung_kein_start_freier_platz_wird_belegt():
    d = _d()
    sitzungen = ([_sitz(100 + i, "iMac") for i in range(5)]
                 + [_sitz(200 + i, "Server") for i in range(2)]
                 + [_sitz(300 + i, MBP) for i in range(4)])
    soll = [_offen(1), _offen(2)]
    erreichbar = {"iMac": True, "Server": True, MBP: True}
    voll = d.plan(soll, _ist(erreichbar, sitzungen), dict(PLAETZE), 1000.0)
    assert _starts(voll) == {}
    frei = [s for s in sitzungen if s["issue"] != 302]  # eine MBP-Sitzung ist weg
    danach = d.plan(soll, _ist(erreichbar, frei), dict(PLAETZE), 2000.0)
    assert list(_starts(danach).values()) == [MBP]


# --- AC-5: Last-Sperre -------------------------------------------------------------

def _kap(**rechner):
    basis = {"erreichbar": True, "plaetze": 2, "druck": "normal", "swap_gb": 0.0, "load": 1.0,
             "kerne": 8, "sitzungen": 0}
    return {name: dict(basis, **werte) for name, werte in rechner.items()}


def test_ac5_sperren_kritisch_und_load_ab_kerne():
    r = _r()
    kap = _kap(iMac={"druck": "kritisch"}, Server={"load": 8.0, "kerne": 8},
               **{MBP: {"load": 7.9, "kerne": 8, "druck": "erhöht"},
                  "MacBook Air": {"erreichbar": False, "druck": "kritisch"}})
    assert r.sperren(kap) == {"iMac", "Server"}


def test_ac5_sperren_ohne_messung_leer():
    r = _r()
    assert r.sperren(None) == set()
    assert r.sperren("kaputt") == set()
    assert r.sperren({"iMac": "kaputt"}) == set()


def test_ac5_plan_gesperrter_rechner_bekommt_nichts_neues():
    d = _d()
    erreichbar = {"iMac": True, "Server": True, MBP: True}
    laufend = [_sitz(50, "iMac")]
    soll = [_offen(50), _offen(1), _offen(2), _offen(3)]
    aktionen = d.plan(soll, _ist(erreichbar, laufend, gesperrt={"iMac"}), dict(PLAETZE),
                      1000.0)
    start = _starts(aktionen)
    assert "iMac" not in start.values()
    assert sorted(start.values()) == sorted(["Server", MBP])
    assert not [a for a in aktionen if a["art"] == "schliessen"]  # laufende bleiben


def test_ac5_plan_ohne_sperre_unveraendert():
    d = _d()
    erreichbar = {"iMac": True, "Server": True, MBP: True}
    soll = [_offen(1), _offen(2), _offen(3)]
    mit = d.plan(soll, _ist(erreichbar, gesperrt=set()), dict(PLAETZE), 1000.0)
    ohne = d.plan(soll, _ist(erreichbar), dict(PLAETZE), 1000.0)
    assert mit == ohne


# --- AC-9 (Plugin-Seite): Messung holen --------------------------------------------

MESSUNG_MAC = "system=macos\nstufe=1\nkerne=8\nloadavg={ 1.20 1.10 1.00 }\n"
MESSUNG_LINUX = ("system=linux\nMemTotal:  16000000 kB\nMemAvailable:  8000000 kB\n"
                 "loadavg=0.50 0.40 0.30 1/400 1234\nkerne=4\n")


def test_ac9_kapazitaet_holen_mit_fehlendem_rechner():
    # #1066: eigene Messung statt lage.py; ein Rechner antwortet nicht -> erreichbar False.
    r = _r()
    aufrufe = []

    def lauf(argv):
        aufrufe.append(list(argv))
        if argv[0] == "sh":
            return MESSUNG_LINUX
        if "mbp" in argv:
            raise OSError("nicht erreichbar")
        return MESSUNG_MAC
    got = r.kapazitaet_holen(lauf=lauf)
    assert got["Server"]["erreichbar"] is True and got["iMac"]["erreichbar"] is True
    assert got[MBP]["erreichbar"] is False
    assert "MacBook Air" not in got  # keine Plaetze, keine Messung
    assert not any("lage.py" in str(x) for a in aufrufe for x in a)
    assert r.sperren(got) == set()


def test_ac9_kapazitaet_holen_fehler_und_unlesbares_none():
    r = _r()

    def wirft(argv):
        raise OSError("ssh fehlt")
    assert r.kapazitaet_holen(lauf=wirft) is None
    assert r.kapazitaet_holen(lauf=lambda argv: "kein json") is None
    assert r.kapazitaet_holen(lauf=lambda argv: "[1, 2]") is None
    assert r.kapazitaet_holen(lauf=lambda argv: "") is None


# --- AC-7: Ordner je Rechner ---------------------------------------------------------

CFG_ORDNER = {
    "iMac": {"plaetze": 5, "ssh": "imac", "mobil": False},
    "Server": {"plaetze": 2, "ssh": None, "mobil": False},
    MBP: {"plaetze": 4, "ssh": "mbp", "mobil": True,
          "ordner": {"gregor_zwanzig": "/Users/hem/Developer/gregor-zwanzig"}},
    "MacBook Air": {"plaetze": 0, "ssh": "mba", "mobil": True},
}


def test_ac7_nicht_eingetragenes_repo_nie_auf_macbook_pro():
    r = _r()
    got = r.ordnerplaetze("agent-os-openspec", dict(PLAETZE), CFG_ORDNER)
    assert got == dict(PLAETZE, **{MBP: 0})
    assert r.ordnerplaetze("gregor_zwanzig", dict(PLAETZE), CFG_ORDNER) == PLAETZE


def test_ac7_ordner_liefert_eingetragenen_pfad():
    r = _r()
    assert r.ordner("gregor_zwanzig", MBP, CFG_ORDNER) == "/Users/hem/Developer/gregor-zwanzig"
    assert r.ordner("agent-os-openspec", MBP, CFG_ORDNER) is None
    assert r.ordner("gregor_zwanzig", "iMac", CFG_ORDNER) is None


def test_ac7_ortsregel_haelt_macbook_pro_frei():
    from test_dirigent_ortsregel_888 import TABELLE
    d = _d()
    infra = d.ortsplaetze("henemm-infra", dict(PLAETZE), TABELLE)
    assert infra[MBP] == 0
    ist = _ist({"iMac": True, "Server": True, MBP: True})
    start = _starts(d.plan([_offen(1), _offen(2), _offen(3)], ist, infra, 1000.0,
                           frei=dict(PLAETZE)))
    assert MBP not in start.values()
    soll = [_offen(1, ["ort:imac"]), _offen(2, ["ort:imac"])]
    nur_imac = _starts(d.plan(soll, ist, dict(PLAETZE), 1000.0, frei=dict(PLAETZE)))
    assert set(nur_imac.values()) == {"iMac"}


# --- AC-8: Platzzahlen aus rechner.json ----------------------------------------------

def _rechner_json(pfad: Path, inhalt: dict) -> Path:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(inhalt))
    return pfad


def test_ac8_standard_werte():
    # #1049: keine festen Werte im Code mehr; die bisherige Liste kommt als Einstellungsdatei
    r = _r()
    cfg = r.laden()
    assert {k: v["plaetze"] for k, v in cfg.items()} == PLAETZE
    assert cfg["iMac"]["mobil"] is False and cfg["Server"]["mobil"] is False
    assert cfg[MBP]["mobil"] is True and cfg["MacBook Air"]["mobil"] is True
    assert cfg[MBP]["ssh"] == "mbp" and cfg["iMac"]["ssh"] == "imac"
    assert cfg["Server"]["ssh"] is None
    assert _d().PLAETZE["iMac"] == 5


def test_ac8_laden_liest_geaenderte_platzzahl(tmp_path):
    r = _r()
    inhalt = {k: dict(v) for k, v in CFG_ORDNER.items()}
    inhalt["iMac"]["plaetze"] = 3
    pfad = _rechner_json(tmp_path / "rechner.json", inhalt)
    cfg = r.laden(pfad)
    assert cfg["iMac"]["plaetze"] == 3
    assert cfg[MBP]["ordner"]["gregor_zwanzig"] == "/Users/hem/Developer/gregor-zwanzig"
    plaetze = {k: v["plaetze"] for k, v in cfg.items()}
    p2, _e2 = r.anwenden(plaetze, {"iMac": True, "Server": True, MBP: True}, cfg,
                         {"iMac", MBP, "Server"})
    assert p2["iMac"] == 3


def test_ac8_laden_fehlt_oder_unlesbar_standard(tmp_path):
    # #1049: keine festen Ersatzwerte mehr; eine fehlende oder kaputte Datei hat keine Rechner
    r = _r()
    assert r.laden(tmp_path / "fehlt.json") == {}
    kaputt = tmp_path / "kaputt.json"
    kaputt.write_text("{kein json")
    assert r.laden(kaputt) == {}


def test_ac8_laden_ohne_pfad_sucht_kandidaten(tmp_path, monkeypatch):
    # #1049: Uebergang (keine eigene Datei) -> alte Kandidaten; ohne sie nur der eigene Rechner
    import os
    from conftest import BISHERIGE_RECHNER
    r = _r()
    (Path(os.environ["OPENSPEC_DIRIGENT_DIR"]) / "rechner.json").unlink()
    monkeypatch.setenv("HOME", str(tmp_path))
    assert r.laden() == {r.systemname(): {"plaetze": 1}}
    inhalt = {k: dict(v) for k, v in BISHERIGE_RECHNER.items()}
    inhalt["Server"]["plaetze"] = 1
    _rechner_json(tmp_path / "Developer" / "henemm-infra" / "scripts" / "rechner.json", inhalt)
    assert r.laden()["Server"]["plaetze"] == 1
    inhalt["Server"]["plaetze"] = 3
    _rechner_json(tmp_path / "henemm-infra" / "scripts" / "rechner.json", inhalt)
    assert r.laden()["Server"]["plaetze"] == 3  # erster Kandidat gewinnt


# --- Dienst-Lauf mit Attrappen (AC-2, AC-3, AC-5, AC-6, AC-7, AC-8) ------------------

HERDR_ZUSATZ = '''\
weg = [m for m in os.environ.get("FAKE_WEG", "").split(",") if m]
if args[:1] == ["--machine"] and args[1] in weg:
    sys.stderr.write("unknown or unreachable machine\\n")
    sys.exit(1)
if rest[:2] == ["machine", "list"]:
    sys.stdout.write(os.environ.get("FAKE_MASCHINEN", ""))
    sys.exit(0)
'''


def _dienst_umgebung(tmp_path, monkeypatch, maschinen=MASCHINEN_ALLE, weg="",
                     kapazitaet=None, konfig=("iMac", MBP)):
    """Dienst auf dem Server, echtes ist_sammeln; herdr kennt `maschinen`, `weg` antwortet
    nicht. Drei unabhaengige Aufgaben 900-902 (Epic #894, agent-os-openspec)."""
    import dirigent_dienst
    import lage_uebersicht as lu
    tmp_path.mkdir(parents=True, exist_ok=True)
    echt = dirigent_dienst.ist_sammeln
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, rechner="Server")
    monkeypatch.setattr(dd, "ist_sammeln", echt)  # echtes Ist ueber collect_sessions
    skript = Path(str(tmp_path / "herdr"))
    text = FAKE_HERDR.format(python=sys.executable)
    text = text.replace("def out(obj):", HERDR_ZUSATZ + "def out(obj):", 1)
    skript.write_text(text)
    monkeypatch.setenv("FAKE_MASCHINEN", maschinen)
    monkeypatch.setenv("FAKE_WEG", weg)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))  # kein echtes rechner.json / lage.py
    (tmp_path / "home").mkdir(exist_ok=True)
    repos = tmp_path / "repos"
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: str(repos / repo))
    monkeypatch.setattr(lu, "_machines", lambda: list(konfig))
    monkeypatch.setattr(lu, "_github_info", lambda nummern, cwd: ({}, {}))
    monkeypatch.setattr(dd, "epic_soll", lambda repo, epic: [_offen(900), _offen(901),
                                                             _offen(902)])
    r = _r()
    monkeypatch.setattr(r, "kapazitaet_holen", lambda *a, **k: kapazitaet)
    dd.auftrag_add("agent-os-openspec", ["#894"])
    return dd, ordner, log


def _start_rechner(log) -> list:
    out = []
    for a in _creates(log):
        out.append(a[1] if a[:1] == ["--machine"] else "Server")
    return out


def _melden(ordner) -> list:
    return [z["aktion"].get("rechner") for z in _protokoll(ordner)
            if z["aktion"].get("art") == "melden_rechner"]


def test_dienst_unbekannter_rechner_aus_konfig_exit_0_kein_ausfall(tmp_path, monkeypatch):
    # AC-2: MacBook Pro steht in der Konfig-Liste, herdr auf dem Server kennt nur den iMac.
    dd, ordner, log = _dienst_umgebung(tmp_path, monkeypatch, maschinen=MASCHINEN_NUR_IMAC,
                                       weg=MBP)
    assert dd.run(jetzt=JETZT) == 0
    assert _melden(ordner) == []
    assert sorted(_start_rechner(log)) == ["Server", "iMac"]
    assert not [a for a in _aufrufe(log) if a[:2] == ["--machine", MBP] and "create" in a]


def test_dienst_bekanntes_macbook_pro_bekommt_start(tmp_path, monkeypatch):
    # AC-1 im Dienst: herdr kennt das MacBook Pro, rechner.json traegt das Repo ein.
    inhalt = {k: dict(v) for k, v in CFG_ORDNER.items()}
    inhalt[MBP]["ordner"] = {"agent-os-openspec": "/Users/hem/Developer/agent-os-openspec"}
    dd, ordner, log = _dienst_umgebung(tmp_path, monkeypatch)
    _rechner_json(ordner / "rechner.json", inhalt)  # #1049: eigene Rechnerdatei
    assert dd.run(jetzt=JETZT) == 0
    assert sorted(_start_rechner(log)) == sorted(["iMac", "Server", MBP])
    assert _melden(ordner) == []


def test_dienst_macbook_pro_aus_kein_ausfall_imac_aus_ausfall(tmp_path, monkeypatch):
    # AC-3
    dd, ordner, log = _dienst_umgebung(tmp_path, monkeypatch, weg=MBP)
    assert dd.run(jetzt=JETZT) == 0
    assert MBP not in _melden(ordner)
    assert MBP not in _start_rechner(log)

    dd, ordner, log = _dienst_umgebung(tmp_path / "zwei", monkeypatch, weg="iMac")
    dd.run(jetzt=JETZT)
    assert "iMac" in _melden(ordner)
    assert MBP not in _melden(ordner)


def test_dienst_messung_scheitert_start_ohne_sperre_mit_protokollzeile(tmp_path, monkeypatch):
    # AC-6
    dd, ordner, log = _dienst_umgebung(tmp_path, monkeypatch, maschinen=MASCHINEN_NUR_IMAC,
                                       weg=MBP, kapazitaet=None)
    assert dd.run(jetzt=JETZT) == 0
    assert sorted(_start_rechner(log)) == ["Server", "iMac"]
    text = (ordner / "dirigent.log").read_text().lower()
    assert "kapazit" in text or "auslastung" in text


def test_dienst_kritischer_rechner_bekommt_nichts_neues(tmp_path, monkeypatch):
    # AC-5 im Dienst: iMac kritisch -> Starts auf Server (und nichts auf dem iMac)
    kap = _kap(iMac={"druck": "kritisch"}, Server={})
    dd, ordner, log = _dienst_umgebung(tmp_path, monkeypatch, maschinen=MASCHINEN_NUR_IMAC,
                                       weg=MBP, kapazitaet=kap)
    assert dd.run(jetzt=JETZT) == 0
    assert _start_rechner(log) == ["Server"]


def test_dienst_ordner_und_plaetze_aus_rechner_json(tmp_path, monkeypatch):
    # AC-7 + AC-8: iMac/Server ohne Plaetze laut rechner.json, Start auf dem MacBook Pro
    # im eingetragenen Ordner; ohne Eintrag startet dort nichts.
    inhalt = {k: dict(v) for k, v in CFG_ORDNER.items()}
    inhalt["iMac"]["plaetze"] = 0
    inhalt["Server"]["plaetze"] = 0
    inhalt[MBP]["ordner"] = {"agent-os-openspec": "/Users/hem/Developer/aos-mbp"}
    dd, ordner, log = _dienst_umgebung(tmp_path, monkeypatch)
    _rechner_json(ordner / "rechner.json", inhalt)  # #1049: eigene Rechnerdatei
    assert dd.run(jetzt=JETZT) == 0
    creates = _creates(log)
    assert len(creates) == 1 and creates[0][:2] == ["--machine", MBP]
    assert creates[0][creates[0].index("--cwd") + 1] == "/Users/hem/Developer/aos-mbp"


def test_dienst_nicht_eingetragenes_repo_nie_auf_macbook_pro(tmp_path, monkeypatch):
    # AC-7: ordner gesetzt, Repo fehlt -> kein Start auf dem MacBook Pro
    inhalt = {k: dict(v) for k, v in CFG_ORDNER.items()}
    inhalt["iMac"]["plaetze"] = 0
    inhalt["Server"]["plaetze"] = 0
    dd, ordner, log = _dienst_umgebung(tmp_path, monkeypatch)
    _rechner_json(ordner / "rechner.json", inhalt)  # #1049: eigene Rechnerdatei
    assert dd.run(jetzt=JETZT) == 0
    assert _creates(log) == []


# --- Adversary-Befunde (F001-F004) ------------------------------------------------------

def test_f001_sperre_gilt_auch_fuer_abnahme_und_epic_wahl(tmp_path, monkeypatch):
    # F001/AC-5: gesperrter Rechner ist fuer Abnahme- und Epic-Starts nicht waehlbar,
    # ohne Ausfallmeldung und mit Exit 0.
    import dirigent_abnahme as da
    import dirigent_epic as de
    kap = _kap(iMac={"druck": "kritisch"}, Server={})
    dd, ordner, log = _dienst_umgebung(tmp_path, monkeypatch, maschinen=MASCHINEN_NUR_IMAC,
                                       weg=MBP, kapazitaet=kap)
    gesehen = {}

    def abnahme_lauf(schluessel, erreichbar, jetzt):
        gesehen["abnahme"] = dict(erreichbar)
        return True, [], set()

    def epic_lauf(epics, erreichbar, jetzt):
        gesehen["epic"] = dict(erreichbar)
        return True, []
    monkeypatch.setattr(da, "lauf", abnahme_lauf)
    monkeypatch.setattr(de, "lauf", epic_lauf)
    assert dd.run(jetzt=JETZT) == 0
    assert gesehen["abnahme"].get("iMac") is False
    assert gesehen["epic"].get("iMac") is False
    assert _melden(ordner) == []
    assert da._rechner("agent-os-openspec", gesehen["abnahme"]) == "Server"


def test_f002_bekannte_unparsebare_ausgabe_none():
    r = _r()
    assert r.bekannte("garbage") is None
    assert r.bekannte('{"result": {}}\n') is None
    assert r.bekannte("kaputt\n" + MASCHINEN_NUR_IMAC) == {"iMac", "Server"}


def test_f003_abnahme_wahl_nimmt_plaetze_aus_rechner_json(tmp_path, monkeypatch):
    import dirigent
    import dirigent_abnahme as da
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(dirigent, "_tabelle_text", lambda: None)
    inhalt = {k: dict(v) for k, v in CFG_ORDNER.items()}
    inhalt["iMac"]["plaetze"] = 0
    import os
    _rechner_json(Path(os.environ["OPENSPEC_DIRIGENT_DIR"]) / "rechner.json", inhalt)  # #1049
    assert da._rechner("agent-os-openspec", {}) == "Server"


def test_f004_unsinnige_platzzahlen_und_bool_last_unlesbar(tmp_path):
    r = _r()
    for wert in (-3, True):
        inhalt = {k: dict(v) for k, v in CFG_ORDNER.items()}
        inhalt["iMac"]["plaetze"] = wert
        assert r.laden(_rechner_json(tmp_path / f"r{wert}.json", inhalt)) == {}  # #1049
    assert r.sperren(_kap(iMac={"load": True, "kerne": 1})) == set()
    assert r.sperren(_kap(iMac={"load": 2.0, "kerne": True})) == set()
