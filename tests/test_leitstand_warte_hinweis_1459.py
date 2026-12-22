"""Leitstand haelt veraltete Warte-Hinweise an (#1459), AC-1 und AC-2.

Spec: docs/specs/fast/leitstand-pruefung-1459.md

Der Stop-Hook laeuft als eigener Prozess mit der Stop-Payload auf stdin, gegen eine
Attrappe von `hc` im Temp-Ordner (kein echtes Terminal). Blockade = Exit 2 mit
Begruendung auf stderr; jeder andere Fall Exit 0.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
HOOK = REPO / "core" / "hooks" / "leitstand_warte_hinweis.py"
HOOKS_JSON = REPO / "hooks" / "hooks.json"

HC = """#!/bin/sh
case "$1" in
  get)
    f="$FAKE/get-$2.json"
    [ -f "$f" ] || { echo "kein Terminal $2" >&2; exit 1; }
    cat "$f" ;;
  *) exit 1 ;;
esac
"""


class Welt:
    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.home, self.fake = tmp / "home", tmp / "fake"
        bin_ = self.home / ".local" / "bin"
        bin_.mkdir(parents=True)
        self.fake.mkdir()
        (bin_ / "hc").write_text(HC)
        (bin_ / "hc").chmod(0o755)
        self.umgebung = {k: v for k, v in os.environ.items()
                         if not k.startswith(("OPENSPEC_", "HERDR_", "HC_", "CLAUDE"))}
        self.umgebung.update(HOME=str(self.home), FAKE=str(self.fake), HC_TERMINAL_ID="t1",
                             PATH=f"{bin_}:{os.environ['PATH']}")
        self.rolle("leitstand")

    def rolle(self, rolle):
        self.setze("t1", "working", labels={"openspec.rolle": rolle} if rolle else {})

    def setze(self, t, status, labels=None):
        (self.fake / f"get-{t}.json").write_text(json.dumps({
            "address": t, "labels": labels if labels is not None else {"openspec.ticket": "1"},
            "status": {"state": status, "msg": None}}))

    def roh(self, t, text):
        (self.fake / f"get-{t}.json").write_text(text)

    def stop(self, antwort, **extra):
        assert HOOK.is_file(), f"Hook fehlt: {HOOK}"
        pfad = self.tmp / "t.jsonl"
        pfad.write_text(json.dumps({"type": "assistant", "message": {
            "role": "assistant", "content": [{"type": "text", "text": antwort}]}},
            ensure_ascii=False) + "\n", encoding="utf-8")
        payload = {"hook_event_name": "Stop", "transcript_path": str(pfad),
                   "cwd": str(self.tmp), "last_assistant_message": antwort}
        payload.update(extra)
        r = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload),
                           capture_output=True, text=True, cwd=str(self.tmp),
                           env=self.umgebung, timeout=20)
        assert "can't open file" not in r.stderr, r.stderr
        return r


@pytest.fixture
def welt(tmp_path):
    return Welt(tmp_path)


DU_ZEILE = "Stand: alles läuft.\n❗ Du: t13m wartet auf deine Antwort"


# --- AC-1: veralteter Hinweis wird angehalten ---------------------------------

def test_ac1_nicht_mehr_wartend_wird_angehalten(welt):
    welt.setze("t13m", "idle")
    r = welt.stop(DU_ZEILE)
    assert r.returncode == 2, r.stderr
    assert "wartet nicht mehr" in r.stderr
    assert "t13m" in r.stderr


def test_ac1_satz_wartet_auf_dich_arbeitend_wird_angehalten(welt):
    welt.setze("t5", "working")
    r = welt.stop("Kurz zum Stand: t5 wartet auf dich, der Rest läuft.")
    assert r.returncode == 2, r.stderr
    assert "wartet nicht mehr" in r.stderr
    assert "t5" in r.stderr


# --- AC-2: nichts passiert ------------------------------------------------------

@pytest.mark.parametrize("status", ["blocked", "waiting"])
def test_ac2_noch_wartend_frei(welt, status):
    welt.setze("t5", status)
    r = welt.stop("Kurz zum Stand: t5 wartet auf dich.")
    assert r.returncode == 0, r.stderr


def test_ac2_hc_get_schlaegt_fehl_frei(welt):
    # get-t13m.json fehlt: die Attrappe endet mit Exit 1
    r = welt.stop(DU_ZEILE)
    assert r.returncode == 0, r.stderr


def test_ac2_unlesbares_json_frei(welt):
    welt.roh("t13m", "{kaputt")
    r = welt.stop(DU_ZEILE)
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize("rolle", ["entwickler", None])
def test_ac2_andere_rolle_frei(welt, rolle):
    welt.rolle(rolle)
    welt.setze("t13m", "idle")
    r = welt.stop(DU_ZEILE)
    assert r.returncode == 0, r.stderr


def test_ac2_stop_hook_active_frei(welt):
    welt.setze("t13m", "idle")
    r = welt.stop(DU_ZEILE, stop_hook_active=True)
    assert r.returncode == 0, r.stderr


def test_ac2_terminal_nur_nebenbei_genannt_frei(welt):
    welt.setze("t13m", "idle")
    r = welt.stop("t13m hat die Übergabe geschrieben und arbeitet weiter.\n❗ Du: nichts")
    assert r.returncode == 0, r.stderr


# --- Registrierung --------------------------------------------------------------

def test_hooks_json_registriert_unter_stop():
    hooks = json.loads(HOOKS_JSON.read_text())["hooks"]
    treffer = [h for g in hooks["Stop"] for h in g["hooks"]
               if h["command"].endswith("/core/hooks/leitstand_warte_hinweis.py")]
    assert len(treffer) == 1
    assert HOOK.is_file()


# --- #1478: wartende Sitzung muss im Cockpit auffindbar sein ------------------

@pytest.mark.parametrize("status", ["blocked", "waiting"])
def test_1478_wartende_sitzung_ohne_ticket_wird_angehalten(welt, status):
    welt.setze("t88", status, labels={})
    r = welt.stop("Stand.\n❗ Du: t88 wartet auf deine Antwort")
    assert r.returncode == 2, r.stderr
    assert "t88" in r.stderr
    assert "openspec.ticket" in r.stderr


def test_1478_wartende_sitzung_mit_ticket_frei(welt):
    welt.setze("t88", "waiting", labels={"openspec.ticket": "1466"})
    r = welt.stop("Stand.\n❗ Du: t88 wartet auf deine Antwort")
    assert r.returncode == 0, r.stderr


def test_1478_name_mit_nummer_frei(welt):
    welt.roh("t88", json.dumps({"address": "t88", "name": "#1466 Spec", "labels": {},
                                 "status": {"state": "waiting"}}))
    r = welt.stop("Stand.\n❗ Du: t88 wartet auf deine Antwort")
    assert r.returncode == 0, r.stderr


def test_1478_unlesbare_labels_frei(welt):
    welt.roh("t88", json.dumps({"address": "t88", "status": "waiting"}))
    r = welt.stop("Stand.\n❗ Du: t88 wartet auf deine Antwort")
    assert r.returncode == 0, r.stderr


def test_1478_anleitung_nennt_den_weg():
    text = (REPO / "core" / "agents" / "leitstand.md").read_text(encoding="utf-8")
    assert "openspec.ticket" in text and "Rechner" in text and "#1478" in text
