"""#1095: Kopie von `lagebild.json` auf die anderen Rechner (Seitenleiste dort).

Kein Test ruft echtes ssh: `verteilen` bekommt eine Attrappe `lauf(argv, eingabe)`.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

import dirigent_dienst as dd  # noqa: E402
import dirigent_lagebild as dl  # noqa: E402
import dirigent_messung  # noqa: E402

JETZT = 1_800_000_000.0


def _bild(erreichbar=None):
    erreichbar = erreichbar or {}
    return {"version": 1, "zeitpunkt": JETZT,
            "rechner": [{"name": n, "erreichbar": erreichbar.get(n, True), "plaetze": 2,
                         "frei": 1} for n in ("iMac", "Server", "MacBook Pro", "MacBook Air")],
            "ereignisse": [],
            "vorhaben": [{"schluessel": "a/b#1", "bereich": "w-7", "titel": "T",
                          "zeilen": [{"kennung": "A1", "n": 1}]}]}


def _attrappe(fehler=()):
    aufrufe = []

    def lauf(argv, eingabe):
        aufrufe.append((argv, eingabe))
        if argv[argv.index("--") + 1] in fehler:
            raise subprocess.CalledProcessError(255, argv)
    return aufrufe, lauf


def _ziele(aufrufe):
    return [a[a.index("--") + 1] for a, _ in aufrufe]


def test_jeder_rechner_mit_ssh_bekommt_kopie():
    aufrufe, lauf = _attrappe()
    dl.verteilen(_bild(), JETZT, lauf=lauf)
    assert sorted(_ziele(aufrufe)) == ["imac", "mba", "mbp"]  # Server: ohne ssh


def test_aufruf_ssh_optionen_und_atomar():
    aufrufe, lauf = _attrappe()
    dl.verteilen(_bild(), JETZT, lauf=lauf)
    argv, _ = aufrufe[0]
    assert argv[:1 + len(dirigent_messung.SSH_OPTIONEN)] == ["ssh", *dirigent_messung.SSH_OPTIONEN]
    befehl = argv[-1]
    assert argv[-3] == "--"
    assert "mkdir -p" in befehl and "mv " in befehl and "lagebild.json" in befehl


def test_kopie_ohne_bereich_original_unveraendert():
    bild = _bild()
    aufrufe, lauf = _attrappe()
    dl.verteilen(bild, JETZT, lauf=lauf)
    kopie = json.loads(aufrufe[0][1])
    assert kopie["vorhaben"][0]["bereich"] is None
    assert kopie["vorhaben"][0]["zeilen"] == [{"kennung": "A1", "n": 1}]
    assert bild["vorhaben"][0]["bereich"] == "w-7"


def test_unerreichbar_und_eigener_rechner_ausgelassen(monkeypatch):
    monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", "iMac")
    aufrufe, lauf = _attrappe()
    dl.verteilen(_bild({"MacBook Air": False}), JETZT, lauf=lauf)
    assert _ziele(aufrufe) == ["mbp"]


def test_fehlschlag_bricht_nicht_ab_und_protokolliert(monkeypatch):
    zeilen = []
    monkeypatch.setattr(dd, "_log", lambda a, b, ergebnis, j: zeilen.append(ergebnis))
    aufrufe, lauf = _attrappe(fehler=("imac",))
    dl.verteilen(_bild(), JETZT, lauf=lauf)
    assert sorted(_ziele(aufrufe)) == ["imac", "mba", "mbp"]
    assert len(zeilen) == 1 and "imac" in zeilen[0]


def test_ohne_attrappe_in_tests_kein_ssh(monkeypatch):
    assert os.environ.get("OPENSPEC_LAGEBILD_VERTEILEN") == "0"
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(
        AssertionError("echtes ssh")))
    dl.verteilen(_bild(), JETZT)


def test_schreiben_verteilt_geschriebene_datei(monkeypatch):
    gesehen = []
    monkeypatch.setattr(dl, "_bauen", lambda *a: _bild())
    monkeypatch.setattr(dl, "verteilen", lambda daten, jetzt: gesehen.append(daten))
    dl.schreiben({"alt": ([], [], None)}, {}, [], JETZT)
    assert gesehen and gesehen[0]["vorhaben"][0]["bereich"] == "w-7"
    assert json.loads((dd.ordner() / dl.DATEI).read_text())["vorhaben"][0]["bereich"] == "w-7"


# --- F018: ausgeschaltete mobile Rechner, keine Stoerung durch Fehlschlaege ------------

def test_f018_ausgeschalteter_mobiler_rechner_bekommt_keinen_versuch(monkeypatch):
    """Echter Schreibweg: ausgeschlossene (ausgeschaltete) MacBooks fehlen in `rechner`."""
    monkeypatch.setenv("OPENSPEC_LAGEBILD_VERTEILEN", "1")
    aufrufe, lauf = _attrappe()
    monkeypatch.setattr(dl, "_ssh", lauf)
    ist = {"plaetze": {"iMac": 5, "Server": 2}, "erreichbar": {"iMac": True, "Server": True},
           "ausgeschlossen": ["MacBook Pro", "MacBook Air"], "arbeitend": []}
    dl.schreiben({"alt": ([], [], None), "ist": ist}, {}, [], JETZT)
    assert _ziele(aufrufe) == ["imac"]


def test_f018_zwoelf_laeufe_mit_fehlschlag_ohne_stoerung():
    import dirigent_wiederholung as dw
    _, lauf = _attrappe(fehler=("imac", "mbp", "mba"))
    ablage = {}
    for i in range(12):
        jetzt = JETZT + i * 120
        dl.verteilen(_bild(), jetzt, lauf=lauf)
        ablage = dw.zaehlen(ablage, dw._zeilen_des_laufs(jetzt), jetzt)
    assert "verteilen" in (dd.ordner() / "dirigent.log").read_text()
    assert dw.stoerungen(ablage, JETZT + 11 * 120) == []
