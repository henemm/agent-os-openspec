"""Leitstand-Themen, Nacharbeiten aus der Gegenprüfung (#1401), AC-1 bis AC-6.

Spec: docs/specs/fast/leitstand-themen-nacharbeit.md

Nur erfundene Daten; Ablage, HOME, `hc` und `gh` wie in test_leitstand_themen_1379.py.
"""

import os
import subprocess
import sys
import time

import pytest

from test_leitstand_themen_1379 import (  # noqa: F401
    SKRIPT, abgelegt, ablage, eingabe, frage_beet, hnu, hook, lies, marke, protokoll, verlauf, wf,
)


def po_eintraege(ablage_):
    return [e for e in verlauf(ablage_.thema()) if e["von"] == "PO"]


# --- AC-1: automatische Eingaben sind nie der PO ----------------------------------------------

@pytest.mark.parametrize("text", [
    "<bash-input>ls beet</bash-input>",
    "<bash-stdout>moehre.txt</bash-stdout>",
    "<bash-stderr>nichts</bash-stderr>",
    "<local-command-stdout>fertig</local-command-stdout>",
    "<local-command-caveat>Hinweis</local-command-caveat>",
    "Stop hook feedback:\nBitte neu schreiben.",
    "PreToolUse hook feedback: gesperrt",
    "PreToolUse:Bash hook feedback: gesperrt",  # F002
])
def test_ac1_automatische_eingabe_kein_po_eintrag(hook, ablage, protokoll, text):
    abgelegt(ablage, frage_beet(), terminal="t9")
    eingabe(hook, protokoll, text)
    r = ablage.befehl("zuordnen", ablage.schluessel(), terminal="t9")
    assert r.returncode == 0, r.stderr
    assert po_eintraege(ablage) == []


# --- AC-2: Bildsuche ----------------------------------------------------------------------------

@pytest.mark.parametrize("zeichen", [" ", "\\t", "\\u00a0", "\\u202f"])  # F001: auch Tabs und Unicode-Leerzeichen
def test_ac2_offene_klammer_mit_vielen_leerzeichen_ist_schnell(zeichen):
    # eigener Prozess: eine entartete Suche bricht nach der Frist ab, statt den Lauf zu blockieren
    code = (f"import entscheidung; t = '![x](' + '{zeichen}' * 20000; "
            "assert entscheidung.BILD.findall(t) == []")
    subprocess.run([sys.executable, "-c", code], cwd=SKRIPT.parent, check=True, timeout=1)


@pytest.mark.parametrize("ziel, name", [
    ("{d}/mein beet.png", "mein_beet.png"),
    ("{d}/beet (1).png", "beet__1_.png"),
    ('{d}/beet.png "Das Hochbeet"', "beet.png"),
    ("<{d}/mein beet.png>", "mein_beet.png"),
    ("  {d}/beet.png  ", "beet.png"),
    ("{d}/Bildschirmfoto um 10.00.00\u202fPM.png", "Bildschirmfoto_um_10.00.00_PM.png"),  # F001: macOS
    ("{d}/beet\u00a0neu.png", "beet_neu.png"),
])
def test_ac2_gueltige_bilder_werden_erkannt(ablage, tmp_path, ziel, name):
    import entscheidung  # noqa: PLC0415
    for n in ("mein beet.png", "beet (1).png", "beet.png", "Bildschirmfoto um 10.00.00\u202fPM.png", "beet\u00a0neu.png"):
        (tmp_path / n).write_bytes(b"png")
    (tmp_path / "thema").mkdir()
    kopien = entscheidung.bilder_kopieren(tmp_path / "thema", f"![x]({ziel.format(d=tmp_path)})", 0)
    assert kopien == [f"bilder/0-0-{name}"]


# --- AC-3: Merkdatei nur beim Leitstand ----------------------------------------------------------

def test_ac3_fremde_sitzung_merkt_nichts(hook, ablage, protokoll, monkeypatch):
    abgelegt(ablage, frage_beet())
    monkeypatch.setenv("FAKE_LEITSTAND", "t1")  # t9 ist eine gewöhnliche Sitzung
    eingabe(hook, protokoll, "Bau bitte das Hochbeet.")
    assert list(ablage.themen.glob(".eingabe-*")) == []


def test_ac3_leitstand_merkt_die_eingabe(hook, ablage, protokoll):
    abgelegt(ablage, frage_beet())
    eingabe(hook, protokoll, "Ja, mit Link.")
    [datei] = ablage.themen.glob(".eingabe-*")
    assert datei.read_text(encoding="utf-8") == "Ja, mit Link."


# --- AC-4: liegengebliebene Merkdateien ----------------------------------------------------------

def test_ac4_alte_merkdateien_weg_junge_und_themen_bleiben(ablage):
    abgelegt(ablage, frage_beet())
    thema = ablage.ordner_von()
    alt = time.time() - 31 * 86400
    for n in (".eingabe-t1", ".zug-t1", ".eingabe-t2", ".zug-t2"):
        (ablage.themen / n).write_text("x", encoding="utf-8")
    for p in (ablage.themen / ".eingabe-t1", ablage.themen / ".zug-t1", thema, thema / "thema.json"):
        os.utime(p, (alt, alt))
    abgelegt(ablage, frage_beet("g2", **{"--thema": "Link gültig"}))
    namen = {p.name for p in ablage.themen.iterdir()}
    assert not {".eingabe-t1", ".zug-t1"} & namen
    assert {".eingabe-t2", ".zug-t2", thema.name} <= namen


# --- AC-5: ein Ticket, eine Ablage ----------------------------------------------------------------

@pytest.mark.parametrize("zweites, schliessen_als", [
    ("henemm/beispiel#812", "beispiel#812"),
    ("henemm/beispiel#812", "henemm/beispiel#812"),
    ("Henemm/beispiel#812", "HENEMM/beispiel#812"),  # F003: Eigentümer ohne Groß-/Kleinschreibung
])
def test_ac5_beide_schreibweisen_eine_ablage(ablage, zweites, schliessen_als):
    abgelegt(ablage, frage_beet())
    abgelegt(ablage, frage_beet("g2", **{"--ticket": zweites}))
    assert len(ablage.ordner()) == 1
    r = ablage.schliessen("Geteilt wird per Link.", ticket=schliessen_als)
    assert r.returncode == 0, r.stderr
    assert lies(ablage.ordner()[0])["zustand"] == "entschieden"


def test_ac5_anderer_eigentuemer_bleibt_getrennt(ablage):
    abgelegt(ablage, frage_beet())
    abgelegt(ablage, frage_beet("g2", **{"--ticket": "anderer/beispiel#812"}))
    assert len(ablage.ordner()) == 2


# --- AC-6: file:// und %20 ------------------------------------------------------------------------

@pytest.mark.parametrize("datei, ziel", [
    ("beet.png", "file://{d}/beet.png"),
    ("mein beet.png", "{d}/mein%20beet.png"),
    ("mein beet.png", "file://{d}/mein%20beet.png"),
    ("mein%20beet.png", "{d}/mein%20beet.png"),
])
def test_ac6_lokales_bild_wird_kopiert(ablage, tmp_path, datei, ziel):
    import entscheidung  # noqa: PLC0415
    (tmp_path / datei).write_bytes(b"png")
    (tmp_path / "thema").mkdir()
    kopien = entscheidung.bilder_kopieren(tmp_path / "thema", f"![x]({ziel.format(d=tmp_path)})", 0)
    assert len(kopien) == 1
    assert (tmp_path / "thema" / kopien[0]).read_bytes() == b"png"
