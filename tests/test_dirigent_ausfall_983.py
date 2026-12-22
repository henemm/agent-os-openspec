"""#983: Dirigent-Dienst meldet Rechner-Ausfall an den PO.

Spec: docs/specs/fast/dirigent-ausfall-983.md (AC-1 bis AC-7).

Vertraege, die diese Tests festlegen:
- Erreichbarkeit je Auftrag aus `dirigent_dienst.ist_sammeln(...)["erreichbar"]`; sieht ein
  Auftrag einen Rechner, gilt er als erreichbar. Sperre aus `kapazitaet` zaehlt nicht.
- Nach allen Auftraegen einmal `dirigent.ausfall_pruefen`; Zustand `ausfall.json` im
  Datenordner des Dienstes.
- Versand: `<send.sh> infra broadcast high "<Betreff>" "<Text>"`; Pfad aus
  `OPENSPEC_DIRIGENT_MELDEN`, Standard `~/claude-mq/send.sh`.
- Kaputte Abfrage (Server unerreichbar oder kein Ist): nichts senden, `ausfall.json` bleibt.
- Gescheiterter Versand: Protokollzeile `fehler`, Exit 1, naechster Lauf versucht erneut.
- `dirigent_wiederholung.schluessel` liefert fuer `melden_rechner` None.

Kein Test beruehrt echtes send.sh, herdr, gh oder ~/.openspec (Attrappen, tmp-HOME).
"""

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
DIRIGENT_PY = HOOKS_DIR / "dirigent.py"
sys.path.insert(0, str(HOOKS_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import FAKE_HERDR, JETZT, _protokoll, _umgebung  # noqa: E402
from test_dirigent_rechner_963 import (  # noqa: E402
    HERDR_ZUSATZ, MASCHINEN_ALLE, MBP, _dienst_umgebung)

MIN = 60
TAKT = 5 * MIN


def _betreff(namen: str) -> str:
    return f"Rechner ausgefallen: {namen}"


def _text(namen: str) -> str:
    return (f"Seit zwei Prüfungen nicht erreichbar: {namen}. "
            "Der Dirigent startet dort keine neuen Aufgaben.")


def _nachricht(namen: str) -> list:
    return ["infra", "broadcast", "high", _betreff(namen), _text(namen)]


FAKE_SEND = textwrap.dedent('''\
    #!{python}
    """Test-send.sh: protokolliert argv (eine JSON-Zeile je Aufruf); Exit 7, wenn die
    Datei <log>.fail existiert."""
    import json, os, sys
    log = {log!r}
    with open(log, "a") as f:
        f.write(json.dumps(sys.argv[1:], ensure_ascii=False) + "\\n")
    sys.exit(7 if os.path.exists(log + ".fail") else 0)
''')


def _senden_attrappe(pfad: Path, log: Path) -> Path:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(FAKE_SEND.format(python=sys.executable, log=str(log)))
    pfad.chmod(0o755)
    log.write_text("")
    return pfad


def _gesendet(log: Path) -> list:
    return [json.loads(z) for z in log.read_text().splitlines() if z.strip()]


class Welt:
    """Dienst auf dem Server mit Attrappen; `erreichbar` je Auftrags-Repo (None = Abfrage
    wirft, kein Ist); Versand ueber die Skript-Attrappe in OPENSPEC_DIRIGENT_MELDEN."""

    def __init__(self, tmp_path, monkeypatch, repos=("henemm-infra",)):
        import dirigent
        dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                                     rechner="Server")
        self.dd, self.ordner = dd, ordner
        self.send_log = tmp_path / "send.log"
        _senden_attrappe(tmp_path / "bin" / "send.sh", self.send_log)
        monkeypatch.setenv("OPENSPEC_DIRIGENT_MELDEN", str(tmp_path / "bin" / "send.sh"))
        self.erreichbar = {repo: {"Server": True} for repo in repos}

        def ist(auftrag, soll, jetzt):
            e = self.erreichbar.get(auftrag.get("repo"))
            if e is None:
                raise RuntimeError("Ist nicht ermittelt")
            return {"sitzungen": [], "claims": [], "erreichbar": dict(e)}
        monkeypatch.setattr(dd, "ist_sammeln", ist)

        def plan(soll, ist, *a, **k):  # keine Starts; Ausfall-Zeilen wie der echte Plan
            return [{"art": "melden_rechner", "rechner": r}
                    for r, ok in sorted((ist.get("erreichbar") or {}).items()) if not ok]
        monkeypatch.setattr(dirigent, "plan", plan)
        for repo in repos:
            dd.auftrag_add(repo, ["#888", "#889"])

    def lauf(self, i: int) -> int:
        return self.dd.run(jetzt=JETZT + i * TAKT)

    def gesendet(self) -> list:
        return _gesendet(self.send_log)

    def ausfall_json(self) -> "bytes | None":
        pfad = self.ordner / "ausfall.json"
        return pfad.read_bytes() if pfad.exists() else None


# --- AC-1: zwei Laeufe in Folge -> genau eine Nachricht ---------------------------------

def test_ac1_fester_rechner_genau_beim_zweiten_lauf_eine_nachricht(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    assert w.lauf(0) == 0
    assert w.gesendet() == []
    assert w.lauf(1) == 0
    assert w.gesendet() == [_nachricht("iMac")]
    for i in range(2, 6):
        assert w.lauf(i) == 0
    assert w.gesendet() == [_nachricht("iMac")]
    assert w.ausfall_json() is not None


def test_ac1_betreff_und_text_woertlich(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    w.lauf(0)
    w.lauf(1)
    (aufruf,) = w.gesendet()
    assert aufruf[:3] == ["infra", "broadcast", "high"]
    assert aufruf[3] == "Rechner ausgefallen: iMac"
    assert aufruf[4] == ("Seit zwei Prüfungen nicht erreichbar: iMac. "
                         "Der Dirigent startet dort keine neuen Aufgaben.")


# --- AC-2: Wiederkehr und erneuter Ausfall ------------------------------------------

def test_ac2_wiederkehr_sendet_nichts_erneuter_ausfall_einmal(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    w.lauf(0)
    w.lauf(1)
    assert len(w.gesendet()) == 1
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": True}
    assert w.lauf(2) == 0
    assert len(w.gesendet()) == 1  # Wiederkehr sendet nichts
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    assert w.lauf(3) == 0
    assert len(w.gesendet()) == 1  # erst ab dem zweiten Lauf in Folge
    assert w.lauf(4) == 0
    assert w.gesendet() == [_nachricht("iMac"), _nachricht("iMac")]
    w.lauf(5)
    assert len(w.gesendet()) == 2


# --- AC-3: mobil ausgeschaltet / nur ausgelastet -> nichts ---------------------------

def test_ac3_mobiler_rechner_aus_nie_gesendet(tmp_path, monkeypatch):
    # echtes ist_sammeln (#963): MacBook Pro ist bekannt, mobil und antwortet nicht
    dd, ordner, _log = _dienst_umgebung(tmp_path, monkeypatch, maschinen=MASCHINEN_ALLE,
                                        weg=MBP)
    send_log = tmp_path / "send.log"
    _senden_attrappe(tmp_path / "bin" / "send.sh", send_log)
    monkeypatch.setenv("OPENSPEC_DIRIGENT_MELDEN", str(tmp_path / "bin" / "send.sh"))
    for i in range(5):
        dd.run(jetzt=JETZT + i * TAKT)
    assert _gesendet(send_log) == []


def test_ac3_gegenprobe_fester_rechner_aus_mit_echtem_ist(tmp_path, monkeypatch):
    # dieselbe Umgebung, aber der feste iMac antwortet nicht -> genau eine Nachricht
    dd, ordner, _log = _dienst_umgebung(tmp_path, monkeypatch, maschinen=MASCHINEN_ALLE,
                                        weg="iMac")
    send_log = tmp_path / "send.log"
    _senden_attrappe(tmp_path / "bin" / "send.sh", send_log)
    monkeypatch.setenv("OPENSPEC_DIRIGENT_MELDEN", str(tmp_path / "bin" / "send.sh"))
    for i in range(4):
        dd.run(jetzt=JETZT + i * TAKT)
    assert _gesendet(send_log) == [_nachricht("iMac")]


def test_ac3_nur_ausgelasteter_rechner_sendet_nichts(tmp_path, monkeypatch):
    import dirigent_rechner
    w = Welt(tmp_path, monkeypatch)
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": True}
    monkeypatch.setattr(dirigent_rechner, "kapazitaet_holen", lambda *a, **k: {
        "iMac": {"erreichbar": True, "druck": "kritisch", "load": 12.0, "kerne": 8},
        "Server": {"erreichbar": True, "druck": "normal", "load": 0.1, "kerne": 4}})
    for i in range(5):
        assert w.lauf(i) == 0
    gesperrt = [z for z in _protokoll(w.ordner) if z["aktion"].get("art") == "kapazitaet"]
    assert gesperrt and gesperrt[0]["aktion"].get("gesperrt") == ["iMac"]  # Vorbedingung
    assert w.gesendet() == []


# --- AC-4: zwei Auftraege -----------------------------------------------------------

def test_ac4_zwei_ausfaelle_eine_nachricht_mit_beiden_namen(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, repos=("henemm-infra", "agent-os-openspec"))
    w.erreichbar["henemm-infra"] = {"Server": True, "Mac Pro": False, "Mac Studio": False}
    w.erreichbar["agent-os-openspec"] = {"Server": True, "Mac Studio": False}
    assert w.lauf(0) == 0
    assert w.lauf(1) == 0
    assert w.gesendet() == [_nachricht("Mac Pro, Mac Studio")]
    w.lauf(2)
    assert len(w.gesendet()) == 1


def test_ac4_widerspruch_ein_auftrag_sieht_rechner_nicht_gemeldet(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, repos=("henemm-infra", "agent-os-openspec"))
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False, "Mac Pro": False}
    w.erreichbar["agent-os-openspec"] = {"Server": True, "iMac": True, "Mac Pro": False}
    for i in range(4):
        assert w.lauf(i) == 0
    assert w.gesendet() == [_nachricht("Mac Pro")]


# --- AC-5: kaputte Abfrage ----------------------------------------------------------

def test_ac5_server_unerreichbar_nichts_senden_zustand_unveraendert(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    assert w.lauf(0) == 0
    vorher = w.ausfall_json()
    assert vorher is not None  # erster Ausfall-Lauf ist festgehalten
    w.erreichbar["henemm-infra"] = {"Server": False, "iMac": False}
    w.lauf(1)
    w.lauf(2)
    assert w.gesendet() == []
    assert w.ausfall_json() == vorher
    # kaputte Laeufe zaehlen nicht: der naechste gute Lauf ist erst der zweite
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    w.lauf(3)
    assert w.gesendet() == [_nachricht("iMac")]


def test_ac5_server_unerreichbar_ohne_vorzustand_keine_ausfall_datei(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    w.erreichbar["henemm-infra"] = {"Server": False, "iMac": False}
    for i in range(4):
        w.lauf(i)
    assert w.gesendet() == []
    assert w.ausfall_json() is None


def test_ac5_kein_ist_nichts_senden_zustand_unveraendert(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, repos=("henemm-infra", "agent-os-openspec"))
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    w.erreichbar["agent-os-openspec"] = {"Server": True, "iMac": False}
    w.lauf(0)
    vorher = w.ausfall_json()
    assert vorher is not None
    w.erreichbar["henemm-infra"] = None
    w.erreichbar["agent-os-openspec"] = None
    w.lauf(1)
    w.lauf(2)
    assert w.gesendet() == []
    assert w.ausfall_json() == vorher


# --- AC-6: gescheiterter Versand --------------------------------------------------

def test_ac6_versand_scheitert_exit_1_fehler_naechster_lauf_sendet(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    assert w.lauf(0) == 0
    Path(str(w.send_log) + ".fail").write_text("")
    zeilen_vorher = len(_protokoll(w.ordner))
    assert w.lauf(1) == 1
    assert w.gesendet() == [_nachricht("iMac")]  # versucht
    neu = _protokoll(w.ordner)[zeilen_vorher:]
    assert any(str(z.get("ergebnis", "")).startswith("fehler") for z in neu), neu
    Path(str(w.send_log) + ".fail").unlink()
    assert w.lauf(2) == 0
    assert w.gesendet() == [_nachricht("iMac"), _nachricht("iMac")]
    assert w.lauf(3) == 0
    assert len(w.gesendet()) == 2


def test_ac6_skript_fehlt_exit_1_fehler(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    monkeypatch.setenv("OPENSPEC_DIRIGENT_MELDEN", str(tmp_path / "gibt-es-nicht.sh"))
    assert w.lauf(0) == 0
    zeilen_vorher = len(_protokoll(w.ordner))
    assert w.lauf(1) == 1
    neu = _protokoll(w.ordner)[zeilen_vorher:]
    assert any(str(z.get("ergebnis", "")).startswith("fehler") for z in neu), neu
    monkeypatch.setenv("OPENSPEC_DIRIGENT_MELDEN", str(tmp_path / "bin" / "send.sh"))
    assert w.lauf(2) == 0
    assert w.gesendet() == [_nachricht("iMac")]


# --- AC-7: keine Wiederholungs-Fragesitzung fuer melden_rechner -----------------------

def test_ac7_schluessel_melden_rechner_none():
    import dirigent_wiederholung as dw
    assert dw.schluessel({"art": "melden_rechner", "rechner": "iMac"}, "ok") is None
    assert dw.schluessel({"art": "melden_rechner", "rechner": "Server"}, "ok") is None


def test_ac7_zwoelf_laeufe_ausfall_keine_wiederholung(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    for i in range(12):
        assert w.lauf(i) == 0
    ablage_pfad = w.ordner / "wiederholungen.json"
    ablage = json.loads(ablage_pfad.read_text()) if ablage_pfad.exists() else {}
    assert not [k for k in ablage if k.startswith("melden_rechner")], ablage
    stoer_pfad = w.ordner / "stoerungen.json"
    stoer = json.loads(stoer_pfad.read_text()) if stoer_pfad.exists() else {}
    assert not [k for k in stoer if "wiederholung" in k], stoer
    assert w.gesendet() == [_nachricht("iMac")]


# --- Probelauf: `dirigent.py run` unter Cron-Umgebung ---------------------------------

TREIBER = textwrap.dedent('''\
    """Startet `dirigent.py run` wie Cron; nur gh-Abfragen sind ersetzt (kein gh im PATH)."""
    import runpy, sys
    sys.path.insert(0, {hooks!r})
    import dirigent_dienst as dd
    import lage_uebersicht as lu
    dd.issue_status = lambda repo, n: {{"status": "open", "pr_offen": False, "labels": [],
                                        "grund": None, "text": ""}}
    lu._github_info = lambda nummern, cwd: ({{}}, {{}})
    sys.argv = [{dirigent!r}, "run"]
    runpy.run_path({dirigent!r}, run_name="__main__")
''')


def _probe_umgebung(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    from conftest import bisherige_rechner
    bisherige_rechner(home / ".openspec" / "dirigent")  # #1049: Standardordner des Dienstes
    send_log = tmp_path / "send.log"
    _senden_attrappe(home / "claude-mq" / "send.sh", send_log)  # Standardpfad
    herdr = tmp_path / "herdr"
    text = FAKE_HERDR.format(python=sys.executable)
    herdr.write_text(text.replace("def out(obj):", HERDR_ZUSATZ + "def out(obj):", 1))
    herdr.chmod(0o755)
    (tmp_path / "herdr.log").write_text("")
    treiber = tmp_path / "treiber.py"
    treiber.write_text(TREIBER.format(hooks=str(HOOKS_DIR), dirigent=str(DIRIGENT_PY)))
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin",
           "HERDR_BIN_PATH": str(herdr), "FAKE_HERDR_LOG": str(tmp_path / "herdr.log"),
           "FAKE_MASCHINEN": MASCHINEN_ALLE, "FAKE_WEG": "iMac",
           # #1481: eigener Rechner fest "Server"; sonst gilt der Hostname (auf dem iMac "iMac":
           # herdr-Abfrage ohne --machine, der Ausfall der Attrappe greift nicht)
           "OPENSPEC_DIRIGENT_RECHNER": "Server",
           "OPENSPEC_KAPAZITAET": "0",  # keine ssh-Messung echter Rechner
           "OPENSPEC_LAGEBILD_VERTEILEN": "0"}  # #1095: keine Lagebild-Kopie per ssh
    return env, treiber, send_log, home


def _probelauf(env, treiber, home):
    return subprocess.run([sys.executable, str(treiber)], capture_output=True, text=True,
                          env=env, cwd=str(home), timeout=120)


def test_probelauf_cron_umgebung_genau_eine_nachricht(tmp_path):
    env, treiber, send_log, home = _probe_umgebung(tmp_path)
    ordner = home / ".openspec" / "dirigent"
    r = subprocess.run([sys.executable, str(DIRIGENT_PY), "auftrag", "add", "henemm-infra",
                        "#888", "#889"], capture_output=True, text=True, env=env,
                       cwd=str(home), timeout=60)
    assert r.returncode == 0, r.stderr
    r1 = _probelauf(env, treiber, home)
    melden = [z["aktion"].get("rechner") for z in _protokoll(ordner)
              if z["aktion"].get("art") == "melden_rechner"]
    assert "iMac" in melden, (r1.stdout, r1.stderr)  # Vorbedingung: Ausfall erkannt
    assert _gesendet(send_log) == []
    r2 = _probelauf(env, treiber, home)
    assert _gesendet(send_log) == [_nachricht("iMac")], (r2.stdout, r2.stderr)
    _probelauf(env, treiber, home)
    assert _gesendet(send_log) == [_nachricht("iMac")]
    assert os.path.exists(ordner / "ausfall.json")


# --- Befunde der Pruefung (F002-F004) -----------------------------------------------

def test_f002_unlesbare_ausgabe_des_versands_genau_eine_nachricht(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    skript = tmp_path / "bin" / "send.sh"
    skript.write_text(skript.read_text().replace(
        "sys.exit(", "sys.stdout.buffer.write(b'\\377\\376\\n'); "
        "sys.stderr.buffer.write(b'\\377\\376\\n'); sys.exit(", 1))
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    assert w.lauf(0) == 0
    assert w.lauf(1) == 0
    assert w.lauf(2) == 0
    assert w.gesendet() == [_nachricht("iMac")]


def test_f003_kaputter_eintrag_in_ausfall_json_kein_dauerfehler(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    w.ordner.mkdir(parents=True, exist_ok=True)
    (w.ordner / "ausfall.json").write_text(json.dumps({"Mac Studio": {}, "Mac Pro": "x"}))
    w.erreichbar["henemm-infra"] = {"Server": True, "Mac Studio": False, "Mac Pro": False}
    assert w.lauf(0) == 0
    assert w.lauf(1) == 0
    assert w.gesendet() == [_nachricht("Mac Pro, Mac Studio")]
    assert w.lauf(2) == 0
    assert len(w.gesendet()) == 1


def test_f004_ungesehener_rechner_faellt_nicht_aus_dem_zustand(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    w.lauf(0)
    w.lauf(1)
    assert len(w.gesendet()) == 1
    w.erreichbar["henemm-infra"] = {"Server": True}  # iMac in diesem Lauf nicht gesehen
    assert w.lauf(2) == 0
    w.erreichbar["henemm-infra"] = {"Server": True, "iMac": False}
    for i in range(3, 6):
        assert w.lauf(i) == 0
    assert len(w.gesendet()) == 1  # derselbe Ausfall, keine zweite Nachricht
