"""Leitstand lastet die Plaetze aus (#1560), AC-1 bis AC-5.

Spec: docs/specs/fast/leitstand-auslasten-1560.md

Unit-Tests fuer Zaehlung, Soll und Faelligkeit in core/hooks/leitstand_warten.py; dazu
Hook-Laeufe als echter Prozess gegen eine `hc`-Attrappe (Aufbau aus #1209, die Attrappe
schreibt hier zusaetzlich jeden `hc get` in ein Aufruf-Log) und Anleitungstests.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from test_leitstand_warten_1209 import HOOK, Welt

REPO = Path(__file__).resolve().parent.parent
ANLEITUNG = REPO / "core" / "agents" / "leitstand.md"
BEDIENUNG = REPO / "docs" / "bedienung.md"

# Wie in #1209, aber jeder `hc get` landet mit Adresse in "$d/gets".
HC_LOG = """#!/bin/sh
d="$FAKE/${RECHNER:-lokal}"
case "$1" in
  ls) echo x >> "$d/abfragen"; cat "$d/ls.json" ;;
  get) echo "$2" >> "$d/gets"; cat "$d/get-$2.json" ;;
esac
"""

CLAUDE = {"openspec.turn": "claude"}
WARTET = {"openspec.turn": "wartet"}
DU = {"openspec.turn": "du"}


class AuslastWelt(Welt):
    def __init__(self, tmp):
        super().__init__(tmp)
        hc = self.home / ".local" / "bin" / "hc"
        hc.write_text(HC_LOG)
        hc.chmod(0o755)
        self.umgebung["OPENSPEC_LEITSTAND_SOLL"] = "2"

    def gets(self, adr, rechner="lokal"):
        try:
            return (self.fake / rechner / "gets").read_text().split().count(adr)
        except OSError:
            return 0

    def start(self, huelle=False, event="Stop"):
        p = subprocess.Popen([sys.executable, str(HOOK)], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             env=self.umgebung, cwd=self.projekt)
        self.proz.append(p)
        p.stdin.write(json.dumps({"hook_event_name": event, "cwd": str(self.projekt)}))
        p.stdin.close()
        p.stdin = None
        return p


@pytest.fixture
def welt(tmp_path):
    w = AuslastWelt(tmp_path)
    yield w
    for p in w.proz:
        if p.poll() is None:
            p.kill()
            p.communicate()


@pytest.fixture
def lw():
    import leitstand_warten
    return leitstand_warten


# --- AC-1: Zaehlung ------------------------------------------------------------

@pytest.mark.parametrize("status, turn, erwartet", [
    ("working", "claude", True),
    ("working", None, True),
    ("working", "wartet", False),
    ("working", "du", False),
    ("done", "claude", False),
    ("idle", "claude", False),
    ("blocked", "claude", False),
    (None, "claude", False),
])
def test_ac1_zaehlung_bauend(lw, status, turn, erwartet):
    assert lw.ist_bauend(status, turn) is erwartet


# --- AC-2: Soll aus Datei, Env oder Standard -------------------------------------

def test_ac2_soll_standard_ist_drei(lw, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("OPENSPEC_LEITSTAND_SOLL", raising=False)
    assert lw.soll() == 3


def test_ac2_soll_aus_datei(lw, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("OPENSPEC_LEITSTAND_SOLL", raising=False)
    (tmp_path / ".openspec").mkdir()
    (tmp_path / ".openspec" / "leitstand.json").write_text('{"rechner": ["imac"], "soll": 5}')
    assert lw.soll() == 5
    assert lw.rechner_liste() == ["imac"]


def test_ac2_soll_env_geht_vor_datei(lw, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("OPENSPEC_LEITSTAND_SOLL", "2")
    (tmp_path / ".openspec").mkdir()
    (tmp_path / ".openspec" / "leitstand.json").write_text('{"soll": 5}')
    assert lw.soll() == 2


def test_ac2_soll_unlesbare_datei_ist_standard(lw, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("OPENSPEC_LEITSTAND_SOLL", raising=False)
    (tmp_path / ".openspec").mkdir()
    (tmp_path / ".openspec" / "leitstand.json").write_text("{kaputt")
    assert lw.soll() == 3


# --- AC-3: Faelligkeit ------------------------------------------------------------

def test_ac3_frist_standard_und_env(lw, monkeypatch):
    monkeypatch.delenv("OPENSPEC_LEITSTAND_AUSLASTUNG", raising=False)
    assert lw.pruef_frist() == 1800
    monkeypatch.setenv("OPENSPEC_LEITSTAND_AUSLASTUNG", "60")
    assert lw.pruef_frist() == 60


def test_ac3_faelligkeit(lw):
    # erster Lauf (nie geprueft): sofort faellig
    assert lw.faellig(letzte=None, jetzt=1000.0, bauend=0, soll=3, frist=1800) is True
    # gerade geprueft: nicht faellig
    assert lw.faellig(letzte=1000.0, jetzt=1000.0, bauend=0, soll=3, frist=1800) is False
    assert lw.faellig(letzte=1000.0, jetzt=2799.0, bauend=2, soll=3, frist=1800) is False
    # nach Ablauf der Frist wieder faellig
    assert lw.faellig(letzte=1000.0, jetzt=2800.0, bauend=2, soll=3, frist=1800) is True
    # bauen mindestens Soll: nie faellig
    assert lw.faellig(letzte=None, jetzt=1000.0, bauend=3, soll=3, frist=1800) is False
    assert lw.faellig(letzte=0.0, jetzt=99999.0, bauend=4, soll=3, frist=1800) is False


# --- Hook-Laeufe mit hc-Attrappe -------------------------------------------------------

def test_ac2_wartemeldung_enthaelt_auslastungszeile(welt):
    welt.setze("lokal", "t5", labels=CLAUDE)
    welt.setze("lokal", "t6", labels=WARTET)
    p = welt.start()
    welt.still(p)
    welt.setze("lokal", "t7", "blocked", "Freigabe der Spec")
    code, _, err = welt.ende(p)
    assert code == 2 and "Freigabe der Spec" in err
    assert "Auslastung: bauend 1 von 2" in err
    assert "1 Plätze frei" in err


def test_ac2_soll_aus_datei_im_hook(welt):
    del welt.umgebung["OPENSPEC_LEITSTAND_SOLL"]
    (welt.home / ".openspec").mkdir()
    (welt.home / ".openspec" / "leitstand.json").write_text('{"soll": 4}')
    welt.setze("lokal", "t5", labels=CLAUDE)
    welt.setze("lokal", "t7", "blocked", "Frage")
    code, _, err = welt.ende()
    assert code == 2 and "Auslastung: bauend 1 von 4" in err


def test_ac1_turn_nur_bei_meldung_und_nur_fuer_working(welt):
    welt.setze("lokal", "t5", labels=WARTET)         # working, wartet noch
    welt.setze("lokal", "t6", "idle", labels=CLAUDE)  # nicht working
    p = welt.start()
    welt.still(p, 4)
    g5, g6 = welt.gets("t5"), welt.gets("t6")
    welt.still(p, 6)
    # ohne Meldung und ohne faellige Pruefung: kein `hc get` je Runde
    assert (welt.gets("t5"), welt.gets("t6")) == (g5, g6)
    welt.setze("lokal", "t5", labels=CLAUDE)  # baut jetzt; loest selbst nichts aus
    welt.still(p, 3)
    welt.setze("lokal", "t7", "blocked", "Frage")
    code, _, err = welt.ende(p)
    assert code == 2
    # bei der Meldung wird turn frisch gelesen, nur fuer working-Sitzungen
    assert "Auslastung: bauend 1 von 2" in err
    assert welt.gets("t5") > g5
    assert welt.gets("t6") == g6


def test_ac3_faellige_pruefung_weckt_unter_soll(welt):
    welt.setze("lokal", "t5", labels=CLAUDE)
    welt.setze("lokal", "t6", labels=WARTET)
    welt.setze("lokal", "t7", labels=DU)
    welt.setze("lokal", "t8", "idle")
    code, out, err = welt.ende(welt.start(event="SessionStart"))
    assert code == 2 and out == ""
    assert "Auslastungsprüfung" in err and "Plätze frei" in err
    assert "Auslastung: bauend 1 von 2" in err


def test_ac3_volles_soll_weckt_nicht(welt):
    welt.setze("lokal", "t5", labels=CLAUDE)
    welt.setze("lokal", "t6", labels=CLAUDE)
    p = welt.start(event="SessionStart")
    welt.still(p, 6)  # bauend 2 von 2: auch beim Sitzungsstart kein Wecken


def test_ac3_nach_pruefung_erst_nach_frist_wieder(welt):
    welt.umgebung["OPENSPEC_LEITSTAND_AUSLASTUNG"] = "3"
    welt.setze("lokal", "t5", labels=CLAUDE)
    code, _, err = welt.ende(welt.start(event="SessionStart"))
    assert code == 2 and "Auslastungsprüfung" in err
    # Neustart nach dem Wecken: die Pruefzeit liegt in eigener Datei, nicht sofort faellig
    p = welt.start()
    welt.still(p, 4)
    # ohne weiteren Anlass weckt die Pruefung nach Ablauf der Frist wieder
    code, _, err = welt.ende(p)
    assert code == 2 and "Auslastungsprüfung" in err


# --- AC-4: Anleitung -------------------------------------------------------------------

def _abschnitt(text: str, kopf: str) -> str:
    m = re.search(rf"^{re.escape(kopf)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert m, f"Abschnitt {kopf!r} fehlt"
    return m.group(1)


def test_ac4_anleitung_hat_abschnitt_auslasten():
    teil = _abschnitt(ANLEITUNG.read_text(), "## Auslasten")
    klein = teil.lower()
    assert "sitzung-starten.sh --ort" in teil
    # Ausloeser
    for wort in ("wartemeldung", "abschluss", "start", "auslastungsprüfung"):
        assert wort in klein, wort
    # Teilueberschneidung ist Auflage, kein Grund zu warten
    assert "auflage" in klein and "hauptstand" in klein
    # Nicht Startbares je Ticket mit sachlicher Vorbedingung nennen (#1606)
    assert "nicht startbar, weil" in klein and "vorbedingung" in klein
    assert "ausdrückliche anordnung des po" in klein


# --- AC-5: Bedienung nennt Soll und Takt -------------------------------------------

def test_ac5_bedienung_nennt_soll_und_takt():
    text = BEDIENUNG.read_text()
    assert "OPENSPEC_LEITSTAND_SOLL" in text
    assert "OPENSPEC_LEITSTAND_AUSLASTUNG" in text


# --- #1642: stumm bei gleicher startbarer Menge, kein Sofort-Wecken nach Neuladen ---------

def _gh(welt, issues):
    gh = welt.home / ".local" / "bin" / "gh"
    gh.write_text('#!/bin/sh\ncat "$FAKE/gh.json"\n')
    gh.chmod(0o755)
    (welt.fake / "gh.json").write_text(json.dumps(issues))


def test_1642_gleiche_menge_stumm_neues_ticket_weckt(welt):
    welt.umgebung["OPENSPEC_LEITSTAND_AUSLASTUNG"] = "1"
    welt.setze("lokal", "t5", labels=CLAUDE)
    _gh(welt, [{"number": 7, "labels": []}, {"number": 8, "labels": [{"name": "epic"}]}])
    code, _, err = welt.ende(welt.start(event="SessionStart"))
    assert code == 2 and "Auslastungsprüfung" in err   # erste Prüfung meldet
    p = welt.start()
    welt.still(p, 30)                                   # Frist mehrfach um, gleiche Menge: stumm
    assert p.poll() is None
    _gh(welt, [{"number": 7, "labels": []}, {"number": 9, "labels": []}])
    code, _, err = welt.ende(p)                         # neues Ticket: Meldung
    assert code == 2 and "Auslastungsprüfung" in err


def test_1642_signatur_ohne_epics_und_ohne_belegte(welt, lw, monkeypatch):
    _gh(welt, [{"number": 7, "labels": []}, {"number": 9, "labels": []},
               {"number": 5, "labels": [{"name": "Epic"}]}])
    monkeypatch.setenv("PATH", f"{welt.home}/.local/bin:{welt.umgebung['PATH']}")
    monkeypatch.setenv("FAKE", str(welt.fake))
    assert lw.startbar_signatur({"": {"t5": {"name": "#7 Kurztitel"}}}) == "9"


def test_1642_signatur_ohne_gh_ist_none(lw, monkeypatch):
    monkeypatch.setenv("PATH", "/nonexistent")
    assert lw.startbar_signatur({}) is None


def test_1642_neuladen_setzt_frist_nicht_zurueck(welt):
    import time
    welt.umgebung["OPENSPEC_LEITSTAND_AUSLASTUNG"] = "3600"
    welt.setze("lokal", "t5", labels=CLAUDE)
    ordner = welt.home / ".openspec"
    ordner.mkdir(exist_ok=True)
    welt.ende(welt.start(event="SessionStart"))         # erste Prüfung, schreibt die Zeit
    datei = next(welt.home.rglob("*.pruefung"))
    datei.write_text(repr(time.time() - 60))            # vor einer Minute geprüft
    p = welt.start(event="SessionStart")                # Neuladen der Plugins
    welt.still(p, 8)
    assert p.poll() is None                             # nicht sofort wieder fällig


def test_1642_leere_menge_bleibt_stumm(welt):
    welt.umgebung["OPENSPEC_LEITSTAND_AUSLASTUNG"] = "1"
    welt.setze("lokal", "t5", labels=CLAUDE)
    _gh(welt, [{"number": 8, "labels": [{"name": "epic"}]}])  # nichts startbar
    code, _, err = welt.ende(welt.start(event="SessionStart"))
    assert code == 2 and "Auslastungsprüfung" in err
    p = welt.start()
    welt.still(p, 30)
    assert p.poll() is None


def test_1642_sig_laden_leer_und_altes_format(lw, tmp_path):
    f = tmp_path / "x.pruefung"
    lw._pruef_speichern(f, 1.0, "")
    assert lw._sig_laden(f) == ""
    f.write_text("1.0")
    assert lw._sig_laden(f) is None
