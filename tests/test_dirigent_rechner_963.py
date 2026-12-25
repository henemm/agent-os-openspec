"""#963: Dirigent lastet alle bekannten Rechner aus (MacBook Pro, rechner.json, Auslastung).

#1617: Der alte Dirigenten-Dienst ist geloescht; die Datei ist auf die weiterlebenden
Teile zugeschnitten. Unten genannte Vertraege alter Dienst-Module gelten nicht mehr.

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


PLAETZE = {"iMac": 5, "Server": 2, "MacBook Pro": 4, "MacBook Air": 0}
MBP = "MacBook Pro"
MASCHINEN_ALLE = ("8fc8a1\tiMac\timac\tdefault\tenabled\n"
                  "91ab22\tMacBook Pro\tmbp\tdefault\tenabled\n"
                  "77cd33\tMacBook Air\tmba\tdefault\tdisabled\n")
MASCHINEN_NUR_IMAC = "8fc8a1\tiMac\timac\tdefault\tenabled\n"


def _r():
    import dirigent_rechner
    return dirigent_rechner


# --- AC-1: drei Aufgaben, drei Rechner ------------------------------------------


# --- AC-2: herdr kennt nur den iMac -----------------------------------------------

def test_ac2_bekannte_parst_herdr_machine_list():
    r = _r()
    assert r.bekannte(MASCHINEN_ALLE) == {"iMac", MBP, "Server"}
    assert r.bekannte(MASCHINEN_NUR_IMAC) == {"iMac", "Server"}
    assert r.bekannte("") == {"Server"}
    assert r.bekannte(None) is None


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



def test_ac2_anwenden_unbekannter_rechner_null_plaetze(monkeypatch):
    # #1617: unbekannter Rechner bekommt 0 Plaetze und faellt aus `erreichbar`; der eigene bleibt
    monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", "Server")
    r = _r()
    cfg = {"iMac": {"plaetze": 5}, "Server": {"plaetze": 2}, MBP: {"plaetze": 4}}
    plaetze, erreichbar = {"iMac": 5, "Server": 2, MBP: 4}, {"iMac": True, "Server": True, MBP: True}
    p2, e2 = r.anwenden(plaetze, erreichbar, cfg, {"iMac"})
    assert p2 == {"iMac": 5, "Server": 2, MBP: 0}
    assert e2 == {"iMac": True, "Server": True}
    assert plaetze == {"iMac": 5, "Server": 2, MBP: 4}
    assert erreichbar == {"iMac": True, "Server": True, MBP: True}


def test_ac3_anwenden_mobil_aus_kein_ausfall_fester_bleibt(monkeypatch):
    # #1617: mobiler, nicht erreichbarer Rechner -> 0 Plaetze, kein Ausfall; fester bleibt False
    monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", "Server")
    r = _r()
    cfg = {"iMac": {"plaetze": 5}, "Server": {"plaetze": 2}, MBP: {"plaetze": 4, "mobil": True}}
    plaetze, erreichbar = {"iMac": 5, "Server": 2, MBP: 4}, {"iMac": False, "Server": True, MBP: False}
    p2, e2 = r.anwenden(plaetze, erreichbar, cfg, {"iMac", MBP, "Server"})
    assert p2 == {"iMac": 5, "Server": 2, MBP: 0}
    assert e2 == {"iMac": False, "Server": True}
    assert plaetze == {"iMac": 5, "Server": 2, MBP: 4}
    assert erreichbar == {"iMac": False, "Server": True, MBP: False}


# --- AC-3: mobil und aus vs. fester Rechner aus ----------------------------------


# --- AC-4: volle Belegung ---------------------------------------------------------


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


# --- AC-8: Platzzahlen aus rechner.json ----------------------------------------------

def _rechner_json(pfad: Path, inhalt: dict) -> Path:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(inhalt))
    return pfad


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


# --- Adversary-Befunde (F001-F004) ------------------------------------------------------


def test_f002_bekannte_unparsebare_ausgabe_none():
    r = _r()
    assert r.bekannte("garbage") is None
    assert r.bekannte('{"result": {}}\n') is None
    assert r.bekannte("kaputt\n" + MASCHINEN_NUR_IMAC) == {"iMac", "Server"}


def test_f004_unsinnige_platzzahlen_und_bool_last_unlesbar(tmp_path):
    r = _r()
    for wert in (-3, True):
        inhalt = {k: dict(v) for k, v in CFG_ORDNER.items()}
        inhalt["iMac"]["plaetze"] = wert
        assert r.laden(_rechner_json(tmp_path / f"r{wert}.json", inhalt)) == {}  # #1049
    assert r.sperren(_kap(iMac={"load": True, "kerne": 1})) == set()
    assert r.sperren(_kap(iMac={"load": 2.0, "kerne": True})) == set()
