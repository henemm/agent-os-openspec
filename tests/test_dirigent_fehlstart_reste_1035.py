"""#1035: Reste aus #981 (F011 Befehlsname, F012 Limit-Frist, F013 Schreibsperre).

Spec: docs/specs/fast/fix-1035-dirigent-fehlstart-reste.md (AC-1 bis AC-9).

Laeuft ueber den echten Dienstlauf mit der Test-Welt aus #966/#981 (Test-gh, Test-herdr je
Rechner). Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.

Vertraege, die diese Tests festlegen:
- Vermerk `fehlstart.json` traegt `limit_seit` (erste Limit-Beobachtung); `merken` setzt ihn
  zurueck.
- `dirigent_fehlstart.WARTEN_S` (Vorgabe 120) ist die Wartezeit von `fehlstart frei` auf die
  Sperre `dirigent.lock` des Dienstlaufs.
"""

import fcntl
import json
import sys
import threading
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_fehlstart_981 import (  # noqa: E402
    LIMIT, NR, PANE, _fehlstarts, _offen, _rechner, _sitzung, _vermerk, _welt, _zweimal)
from test_dirigent_registrierung_966 import JETZT, MIN, REPO, STUNDE  # noqa: E402

KEY = "agent-os-openspec@beispiel-markt"
VOLL = f"/agent-os-openspec:00-intake #{NR}"
KURZ = f"/00-intake #{NR}"
UNBEKANNT = "Unknown command: /agent-os-openspec:00-intake"
UNBEKANNT_SKILL = "Unknown skill: agent-os-openspec:00-intake"
ANDERS = "zeile 001 beispielausgabe\n> \n"


def _befehle(monkeypatch) -> list:
    """Startbefehle, die der Dienst an herdr gibt; Plugin-Schluessel fest vorgegeben."""
    import herdr_bridge
    gesehen: list = []
    echt = herdr_bridge.start_session_remote
    monkeypatch.setattr(herdr_bridge, "_plugin_key", lambda: KEY)
    monkeypatch.setattr(herdr_bridge, "start_session_remote",
                        lambda prompt, *a, **k: (gesehen.append(prompt), echt(prompt, *a, **k))[1])
    return gesehen


def _erster_fehlstart(w, monkeypatch, bildschirm) -> list:
    befehle = _befehle(monkeypatch)
    monkeypatch.setenv("FAKE_BILDSCHIRM", bildschirm)
    w.lauf(JETZT)
    _sitzung(w, status="idle")
    w.lauf(JETZT + 6 * MIN)
    assert len(_fehlstarts(w)) == 1, "Vorbedingung: erster Fehlstart"
    return befehle


# --- AC-1: ohne frueheren Fehlstart voller Name -----------------------------------------

def test_ac1_erster_start_voller_name(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    befehle = _befehle(monkeypatch)
    w.lauf(JETZT)
    assert befehle == [VOLL], befehle


# --- AC-2: unbekannter Befehl beim ersten Fehlstart -> Kurzbefehl -----------------------

def test_ac2_unbekannter_befehl_zweiter_start_kurz(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    befehle = _erster_fehlstart(w, monkeypatch, f"> {VOLL}\n{UNBEKANNT}\n")
    assert befehle == [VOLL, KURZ], befehle


def test_ac2_unbekannter_skill_zweiter_start_kurz(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    befehle = _erster_fehlstart(w, monkeypatch, f"> {VOLL}\n{UNBEKANNT_SKILL}\n")
    assert befehle == [VOLL, KURZ], befehle


# --- AC-8: andere Ursache -> voller Name bleibt ------------------------------------------

def test_ac8_andere_ursache_voller_name(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    befehle = _erster_fehlstart(w, monkeypatch, ANDERS)
    assert befehle == [VOLL, VOLL], befehle


def test_ac8_bildschirm_unlesbar_voller_name(tmp_path, monkeypatch):
    import herdr_bridge
    w = _welt(tmp_path, monkeypatch)
    befehle = _befehle(monkeypatch)
    monkeypatch.setenv("FAKE_BILDSCHIRM", f"{UNBEKANNT}\n")
    w.lauf(JETZT)
    _sitzung(w, status="idle")
    echt = herdr_bridge.pane_lesen
    # Limit-Pruefung liest roh (lesbar, ohne Meldung); der Bildschirm fuer die Ursache nicht
    monkeypatch.setattr(herdr_bridge, "pane_lesen",
                        lambda p, m=None, roh=False: ("idle", "") if roh else None)
    w.lauf(JETZT + 6 * MIN)
    monkeypatch.setattr(herdr_bridge, "pane_lesen", echt)
    assert len(_fehlstarts(w)) == 1, "unlesbarer Bildschirm haelt den ersten Fehlstart nicht auf"
    assert befehle == [VOLL, VOLL], befehle


def test_zwei_fehlstarts_sperren_weiter(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _zweimal(w)
    for t in (JETZT + 2 * 24 * STUNDE, JETZT + 3 * 24 * STUNDE):
        w.lauf(t)
    assert len(w.starts(f"#{NR}")) == 2, "auch nach Tagen kein dritter Start"


# --- AC-3 / AC-4 / AC-9: Limit gilt hoechstens 6 Stunden ---------------------------------

def _am_limit(w, monkeypatch, bildschirm):
    monkeypatch.setenv("FAKE_BILDSCHIRM", bildschirm)
    w.lauf(JETZT)
    _sitzung(w, status="idle")


def test_ac3_stehengebliebene_meldung_nach_6h_fehlstart(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _am_limit(w, monkeypatch, f"> {KURZ}\n{LIMIT}\n")
    # Rechner gesperrt bis JETZT + 53 min; die Zaehlung beginnt mit der ersten Beobachtung
    # ohne Sperre (55 min)
    for t in (JETZT + 6 * MIN, JETZT + 55 * MIN, JETZT + 2 * STUNDE, JETZT + 5 * STUNDE,
              JETZT + 6 * STUNDE + 50 * MIN):
        w.lauf(t)
        assert _fehlstarts(w) == [], f"Stunde {(t - JETZT) / STUNDE:.1f}: noch Limit"
    assert _offen(w)
    w.lauf(JETZT + 7 * STUNDE)
    assert len(_fehlstarts(w)) == 1, "nach 6 Stunden zaehlt es als Fehlstart"
    assert not _offen(w), "Bereich geschlossen"
    assert int(_vermerk(w).get("fehl") or 0) == 1


def test_ac4_innerhalb_6h_nur_frist(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _am_limit(w, monkeypatch, f"> {KURZ}\n{LIMIT}\n")
    w.lauf(JETZT + 6 * MIN)
    w.lauf(JETZT + 5 * STUNDE + 50 * MIN)
    assert _fehlstarts(w) == [] and _offen(w)
    assert float(_vermerk(w).get("ts")) == JETZT + 5 * STUNDE + 50 * MIN, "Frist neu gesetzt"


def test_ac4_gesperrter_rechner_auch_nach_6h_nur_frist(tmp_path, monkeypatch):
    import dirigent_limit
    w = _welt(tmp_path, monkeypatch)
    _am_limit(w, monkeypatch, f"> {KURZ}\n{LIMIT}\n")
    rechner = _rechner(w)
    monkeypatch.setattr(dirigent_limit, "gesperrt_jetzt", lambda jetzt: {rechner})
    for t in (JETZT + 6 * MIN, JETZT + 3 * STUNDE, JETZT + 7 * STUNDE, JETZT + 9 * STUNDE):
        w.lauf(t)
    assert _fehlstarts(w) == [], "gueltiges Nutzungslimit zaehlt nie"
    assert _offen(w)
    assert float(_vermerk(w).get("ts")) == JETZT + 9 * STUNDE


def test_ac9_pauseneintrag_nach_6h_fehlstart(tmp_path, monkeypatch):
    import dirigent_limit
    w = _welt(tmp_path, monkeypatch)
    _am_limit(w, monkeypatch, ANDERS)
    rechner = _rechner(w)
    monkeypatch.setattr(dirigent_limit, "pausierte_panes", lambda: {f"{rechner}|{PANE}"})
    monkeypatch.setattr(dirigent_limit, "gesperrt_jetzt", lambda jetzt: set())
    for t in (JETZT + 6 * MIN, JETZT + 3 * STUNDE):
        w.lauf(t)
        assert _fehlstarts(w) == []
    w.lauf(JETZT + 6 * STUNDE + 10 * MIN)
    assert len(_fehlstarts(w)) == 1, "Pauseneintrag ohne Sperre gilt hoechstens 6 Stunden"
    assert not _offen(w)


# --- Nachbesserung F001: Sperre laenger als 6 Stunden zaehlt nicht mit -------------------

def _wochenlimit(stunden: int) -> "tuple[str, float]":
    """Erfundene Wochenlimit-Meldung mit Ruecksetzzeit `stunden` nach JETZT (volle Stunde)."""
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo
    bis = datetime.fromtimestamp(JETZT, ZoneInfo("Europe/Berlin")).replace(
        minute=0, second=0) + timedelta(hours=stunden)
    zeit = f"{bis.strftime('%I').lstrip('0')}{bis.strftime('%p').lower()}"
    return (f"You've hit your weekly limit · resets {bis.strftime('%b')} {bis.day} at {zeit} "
            f"(Europe/Berlin)", bis.timestamp())


def test_f001_lange_sperre_kein_fehlstart_nach_ruecksetzzeit(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    meldung, bis = _wochenlimit(30)
    _am_limit(w, monkeypatch, f"> {KURZ}\n{meldung}\n")
    t = JETZT + 6 * MIN
    while t < bis - 10 * MIN:  # stuendlich waehrend der Sperre
        w.lauf(t)
        t += STUNDE
    w.lauf(bis + MIN)
    w.lauf(bis + 10 * MIN)
    assert _fehlstarts(w) == [], "Sperre zaehlt nicht in die 6 Stunden"
    assert _offen(w), "die pausierte Sitzung bleibt fuer das Fortsetzen offen"


def test_f001_dienst_lief_waehrend_sperre_nicht(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    meldung, bis = _wochenlimit(20)  # unter 24 h: der Vermerk verfaellt noch nicht (F003)
    _am_limit(w, monkeypatch, f"> {KURZ}\n{meldung}\n")
    w.lauf(JETZT + 6 * MIN)  # Sperre beobachtet, danach kein Lauf bis nach der Ruecksetzzeit
    w.lauf(bis + MIN)
    w.lauf(bis + 10 * MIN)
    assert _fehlstarts(w) == [], "Zaehlung beginnt erst nach der Sperre"
    assert _offen(w)


# --- Nachbesserung F002: ohne Limit faellt `limit_seit` weg ------------------------------

def test_f002_ohne_limit_kein_limit_seit(monkeypatch):
    import dirigent_fehlstart
    import dirigent_limit
    import herdr_bridge
    monkeypatch.setattr(dirigent_limit, "gesperrt_jetzt", lambda jetzt: set())
    monkeypatch.setattr(dirigent_limit, "pausierte_panes", lambda: set())
    monkeypatch.setattr(herdr_bridge, "pane_lesen", lambda p, m=None, roh=False: ("idle", ANDERS))
    e = {"rechner": "Server", "pane": PANE, "limit_seit": JETZT}
    assert dirigent_fehlstart._am_limit(e, JETZT + STUNDE) is False
    assert "limit_seit" not in e, e


# --- AC-5: neuer Start setzt die 6-Stunden-Zaehlung zurueck ------------------------------

def test_ac5_neuer_start_setzt_zaehlung_neu(tmp_path, monkeypatch):
    import dirigent_fehlstart
    w = _welt(tmp_path, monkeypatch)
    _am_limit(w, monkeypatch, f"> {KURZ}\n{LIMIT}\n")
    w.lauf(JETZT + 6 * MIN)
    assert float(_vermerk(w).get("limit_seit")) == JETZT + 6 * MIN, _vermerk(w)
    dirigent_fehlstart.merken(REPO, NR, _rechner(w), "pneu-1", JETZT + STUNDE)
    assert "limit_seit" not in _vermerk(w), _vermerk(w)
    assert _vermerk(w).get("pane") == "pneu-1"


def test_merken_gesperrt_pruefen_werfen_nie(monkeypatch):
    import dirigent_fehlstart
    monkeypatch.setattr(dirigent_fehlstart, "_ablage", lambda: 1 / 0)
    dirigent_fehlstart.merken(REPO, NR, "Server", PANE, JETZT)
    assert dirigent_fehlstart.gesperrt(REPO, NR) is False
    assert dirigent_fehlstart.kurzbefehl(REPO, NR) is False


# --- AC-6 / AC-7: `fehlstart frei` nimmt die Sperre des Dienstlaufs ----------------------

def _sperre_halten(w):
    w.ordner.mkdir(parents=True, exist_ok=True)
    fd = open(w.ordner / "dirigent.lock", "a")
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    return fd


def _dateien(w) -> dict:
    return {p.name: p.read_bytes() for p in sorted(w.ordner.iterdir()) if p.is_file()}


def test_ac6_frei_wartet_auf_sperre(tmp_path, monkeypatch):
    import dirigent
    import dirigent_fehlstart
    assert dirigent_fehlstart.WARTEN_S == 120
    w = _welt(tmp_path, monkeypatch)
    _zweimal(w)
    monkeypatch.setattr(dirigent_fehlstart, "WARTEN_S", 10)
    fd = _sperre_halten(w)
    threading.Timer(1.0, lambda: (fcntl.flock(fd, fcntl.LOCK_UN), fd.close())).start()
    beginn = time.monotonic()
    assert dirigent.main(["dirigent.py", "fehlstart", "frei", f"{REPO}#{NR}"]) == 0
    assert time.monotonic() - beginn >= 0.9, "der Aufruf hat auf die Sperre gewartet"
    assert _vermerk(w) == {}
    zaehler = json.loads((w.ordner / "wiederholungen.json").read_text()) \
        if (w.ordner / "wiederholungen.json").exists() else {}
    assert f"starten|{REPO}#{NR}" not in zaehler


def test_ac7_sperre_belegt_fehler_ohne_schreiben(tmp_path, monkeypatch, capsys):
    import dirigent
    import dirigent_fehlstart
    w = _welt(tmp_path, monkeypatch)
    _zweimal(w)
    monkeypatch.setattr(dirigent_fehlstart, "WARTEN_S", 1)
    fd = _sperre_halten(w)
    try:
        vorher = _dateien(w)
        capsys.readouterr()
        assert dirigent.main(["dirigent.py", "fehlstart", "frei", f"{REPO}#{NR}"]) == 1
        assert '"fehler"' in capsys.readouterr().out
        assert _dateien(w) == vorher, "keine Datei geaendert"
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        fd.close()
    assert _vermerk(w).get("gesperrt"), "Sperre bleibt"
