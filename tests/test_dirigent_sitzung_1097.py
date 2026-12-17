"""#1097: Leitstand-Sitzung bekommt das Lagebild bei jeder Nachricht.

Spec: docs/specs/fast/feat-1097-lagebild-sitzung.md (AC-1 bis AC-9).

Der Hook `core/hooks/dirigent_sitzung.py` wird als Prozess aufgerufen (UserPromptSubmit:
JSON mit `session_id` auf stdin, Bereich aus `HERDR_WORKSPACE_ID`). Ordner des Dienstes per
`OPENSPEC_DIRIGENT_DIR` im tmp; gh, herdr und ssh sind Attrappen, die jeden Aufruf vermerken.
Nur erfundene Repos, Nummern und Titel.
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
HOOK = HOOKS_DIR / "dirigent_sitzung.py"
DIRIGENT_PY = HOOKS_DIR / "dirigent.py"

REPO = "repo-alpha"
BEREICH = "w-leitstand"
FREMD = "w-anderer"
K_EIGEN = "kette:repo-alpha#91>repo-alpha#92"
K_FREMD = "kette:repo-alpha#71>repo-alpha#72"
WEITERE = "weitere: `dirigent.py lage`"


# --- Hilfen ------------------------------------------------------------------

def _zeile(kennung, n, zustand, titel=None, **extra):
    z = {"kennung": kennung, "repo": REPO, "n": n, "titel": titel or f"Testaufgabe {n}",
         "zustand": zustand, "phase": "phase6_implement", "modell": "Opus 4.5",
         "rechner": "Testrechner", "pane": None, "seit": time.time() - 120,
         "wartet_auf": [], "grund": ""}
    z.update(extra)
    return z


def _vorhaben(schluessel, zeilen, titel=None):
    return {"schluessel": schluessel, "art": "kette", "titel": titel or f"Vorhaben {schluessel}",
            "bereich": None, "zeitpunkt": time.time() - 30, "ausfall": False, "zeilen": zeilen}


def _bild(vorhaben, alter_s=30, ereignisse=None):
    return {"version": 1, "zeitpunkt": time.time() - alter_s,
            "rechner": [{"name": "Testrechner", "erreichbar": True, "plaetze": 5, "frei": 4}],
            "ereignisse": ereignisse or [], "vorhaben": vorhaben}


def _eigen_bild(zeilen=None, **k):
    zeilen = zeilen if zeilen is not None else [
        _zeile("A1", 91, "arbeitet"), _zeile("A2", 92, "wartet", wartet_auf=["repo-alpha#91"])]
    return _bild([_vorhaben(K_EIGEN, zeilen)], **k)


class Welt:
    def __init__(self, tmp_path: Path):
        self.tmp = tmp_path
        self.ordner = tmp_path / "dirigent"
        self.ordner.mkdir()
        bin_dir, self.marker = tmp_path / "bin", tmp_path / "aufrufe.txt"
        bin_dir.mkdir()
        for name in ("gh", "herdr", "ssh", "hc"):
            p = bin_dir / name
            p.write_text(f"#!/bin/sh\necho {name} >> {self.marker}\nexit 1\n")
            p.chmod(0o755)
        self.bin = bin_dir

    def auftraege(self, liste):
        (self.ordner / "auftraege.json").write_text(json.dumps(liste))

    def anmelden(self, schluessel=K_EIGEN, bereich=BEREICH):
        alt = json.loads((self.ordner / "auftraege.json").read_text()) \
            if (self.ordner / "auftraege.json").exists() else []
        alt.append({"schluessel": schluessel, "art": "kette", "repo": REPO,
                    "glieder": [], **({"bereich": bereich} if bereich else {})})
        self.auftraege(alt)

    def bild(self, daten):
        (self.ordner / "lagebild.json").write_text(json.dumps(daten, ensure_ascii=False))

    def env(self, bereich=BEREICH):
        env = {k: v for k, v in os.environ.items()
               if k not in ("HERDR_WORKSPACE_ID", "HC_TERMINAL_ID", "HC_TERMINAL_SOCKET")}
        env.update({"OPENSPEC_DIRIGENT_DIR": str(self.ordner),
                    "PATH": f"{self.bin}:{os.environ.get('PATH', '')}",
                    "HERDR_BIN_PATH": str(self.bin / "herdr"), "HERDR_BIN": str(self.bin / "herdr")})
        if bereich:
            env["HERDR_WORKSPACE_ID"] = bereich
        return env

    def nachricht(self, sitzung="sitzung-1", bereich=BEREICH, stdin=None):
        eingabe = stdin if stdin is not None else json.dumps(
            {"session_id": sitzung, "prompt": "Testnachricht", "hook_event_name": "UserPromptSubmit"})
        res = subprocess.run([sys.executable, str(HOOK)], input=eingabe, capture_output=True,
                             text=True, env=self.env(bereich), timeout=30, cwd=str(self.tmp))
        assert res.returncode == 0, res.stderr
        assert "Traceback" not in res.stderr and "Traceback" not in res.stdout
        assert not self.marker.exists(), "Hook hat gh, herdr, hc oder ssh aufgerufen"
        return res.stdout.strip()

    def gelesen(self):
        d = self.ordner / "gelesen"
        return sorted(p.name for p in d.iterdir()) if d.exists() else []


@pytest.fixture
def welt(tmp_path):
    return Welt(tmp_path)


def _uhr(t):
    return time.strftime("%H:%M", time.localtime(t))


def _lage_text(welt):
    return subprocess.run([sys.executable, str(DIRIGENT_PY), "lage"], capture_output=True,
                          text=True, env=welt.env(), timeout=60, cwd=str(welt.tmp)).stdout


# --- AC-1 --------------------------------------------------------------------

def test_ac1_bereich_ohne_vorhaben_schweigt(welt):
    welt.anmelden(bereich=FREMD)
    welt.bild(_eigen_bild())
    assert welt.nachricht() == ""
    assert welt.gelesen() == []


def test_ac1_ohne_herdr_bereich_schweigt(welt):
    welt.anmelden()
    welt.bild(_eigen_bild())
    assert welt.nachricht(bereich=None) == ""
    assert welt.gelesen() == []


def test_ac1_bloss_kopie_des_lagebilds_schweigt(welt):
    """Rechner ohne `auftraege.json`, nur die Kopie (bereich null)."""
    welt.bild(_eigen_bild())
    assert welt.nachricht() == ""
    assert welt.gelesen() == []


def test_ac1_kaputte_eingabe_schweigt(welt):
    welt.bild(_eigen_bild())
    assert welt.nachricht(stdin="kein json") == ""
    assert welt.gelesen() == []


# --- AC-2 --------------------------------------------------------------------

def test_ac2_erste_nachricht_volles_bild(welt):
    welt.anmelden()
    bild = _eigen_bild()
    welt.bild(bild)
    aus = welt.nachricht()
    assert f"Stand {_uhr(bild['zeitpunkt'])}" in aus
    assert "A1" in aus and "Testaufgabe 91" in aus and "arbeitet" in aus
    assert "A2" in aus and "wartet auf repo-alpha#91" in aus
    assert len(aus) <= 1500
    assert welt.gelesen() == ["sitzung-1.json"]


def test_ac2_zu_viele_zeilen_als_weitere(welt):
    welt.anmelden()
    zeilen = [_zeile(f"A{i}", 100 + i, "arbeitet", titel=f"Testaufgabe mit langem Titel {i} "
                     + "x" * 60) for i in range(1, 41)]
    zeilen.append(_zeile("A99", 199, "wartet_auf_po", grund="Abnahme"))
    welt.bild(_eigen_bild(zeilen))
    aus = welt.nachricht()
    assert len(aus) <= 1500
    m = re.search(r"\+(\d+) " + re.escape(WEITERE), aus)
    assert m, aus
    gezeigt = len(re.findall(r"\bA\d+ repo-alpha", aus))
    assert gezeigt + int(m.group(1)) == 41
    assert aus.splitlines()[-1].startswith("+")
    # Dringendes zuerst: wartet auf dich steht vor den arbeitenden
    assert "A99" in aus


# --- AC-3 --------------------------------------------------------------------

def test_ac3_nichts_geaendert_eine_zeile(welt):
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    # nur Uhrzeit, Dauer und Modell schreiten fort
    zeilen = [_zeile("A1", 91, "arbeitet", modell="Sonnet 4.5", seit=time.time() - 900),
              _zeile("A2", 92, "wartet", wartet_auf=["repo-alpha#91"])]
    welt.bild(_eigen_bild(zeilen, alter_s=5))
    aus = welt.nachricht()
    assert aus and "\n" not in aus and len(aus) <= 120, aus
    assert "A1" not in aus


# --- AC-4 --------------------------------------------------------------------

@pytest.mark.parametrize("aenderung", [
    {"zustand": "wartet_auf_po", "grund": "Sitzung wartet"},
    {"phase": "phase7_validate"},
    {"grund": "registriert, keine Sitzung sichtbar"},
])
def test_ac4_aenderung_einmal_gemeldet(welt, aenderung):
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    welt.bild(_eigen_bild([dict(_zeile("A1", 91, "arbeitet"), **aenderung),
                           _zeile("A2", 92, "wartet", wartet_auf=["repo-alpha#91"])]))
    aus = welt.nachricht()
    assert "A1" in aus and "A2" not in aus
    assert "Stand" in aus and len(aus) <= 600
    zweite = welt.nachricht()
    assert "A1" not in zweite and "\n" not in zweite and len(zweite) <= 120


def test_ac4_warten_geaendert(welt):
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    welt.bild(_eigen_bild([_zeile("A1", 91, "arbeitet"),
                           _zeile("A2", 92, "wartet", wartet_auf=["repo-alpha#93"])]))
    aus = welt.nachricht()
    assert "A2" in aus and "repo-alpha#93" in aus


def test_ac4_viele_aenderungen_begrenzt(welt):
    welt.anmelden()
    zeilen = [_zeile(f"A{i}", 100 + i, "arbeitet", titel=f"Testaufgabe {i} " + "y" * 50)
              for i in range(1, 21)]
    welt.bild(_eigen_bild(zeilen))
    welt.nachricht()
    welt.bild(_eigen_bild([dict(z, zustand="steht") for z in zeilen]))
    aus = welt.nachricht()
    assert len(aus) <= 600
    m = re.search(r"\+(\d+) " + re.escape(WEITERE), aus)
    assert m, aus
    gezeigt = len(re.findall(r"\bA\d+ repo-alpha", aus))
    assert gezeigt + int(m.group(1)) == 20
    # Zusammengefasstes gilt als gemeldet
    zweite = welt.nachricht()
    assert "\n" not in zweite and len(zweite) <= 120


# --- AC-5 --------------------------------------------------------------------

def test_ac5_fremde_vorhaben_und_ereignisse_fehlen(welt):
    welt.anmelden()
    welt.anmelden(K_FREMD, bereich=FREMD)
    fremd = [_zeile("A7", 71, "wartet_auf_po", titel="Fremdaufgabe"),
             _zeile("A8", 72, "haengt_fest", titel="Fremdaufgabe zwei")]
    ereignisse = [{"zeitpunkt": time.time() - 10, "art": "wartet_auf_po", "kennung": "A7",
                   "aufgabe": "repo-alpha#71", "vorhaben": K_FREMD, "von": "arbeitet",
                   "zu": "wartet_auf_po"}]
    welt.bild(_bild([_vorhaben(K_EIGEN, [_zeile("A1", 91, "arbeitet")]),
                     _vorhaben(K_FREMD, fremd, titel="Fremdes Vorhaben")],
                    ereignisse=ereignisse))
    aus = welt.nachricht()
    for wort in ("A7", "A8", "Fremd", "#71", "#72", K_FREMD, "weitere"):
        assert wort not in aus, aus
    welt.bild(_bild([_vorhaben(K_EIGEN, [_zeile("A1", 91, "arbeitet")]),
                     _vorhaben(K_FREMD, [dict(z, zustand="arbeitet") for z in fremd])]))
    zweite = welt.nachricht()
    assert "A7" not in zweite and "\n" not in zweite


# --- AC-6 --------------------------------------------------------------------

def _fertig_ereignis(schluessel, zeit=None):
    return {"zeitpunkt": time.time() if zeit is None else zeit, "art": "vorhaben_fertig",
            "kennung": None, "aufgabe": None, "vorhaben": schluessel, "von": None, "zu": "fertig"}


def _abmelde_log(welt, schluessel, zeit=None, ergebnis="ok", vorher=""):
    """Zeile wie `dirigent_dienst._abmelden` sie schreibt (`_log`)."""
    zeile = json.dumps({"zeit": time.time() if zeit is None else zeit, "auftrag": schluessel,
                        "aktion": {"art": "abmelden"}, "ergebnis": ergebnis})
    with open(welt.ordner / "dirigent.log", "a") as f:
        f.write(vorher + zeile + "\n")


def _abmelden_zwischenlage(welt):
    """Dienst hat abgemeldet (auftraege.json, dirigent.log), das Lagebild aber noch nicht
    neu geschrieben: es fuehrt das Vorhaben noch, ohne Ereignis."""
    welt.auftraege([])


def test_ac6_f006_zwischenlage_mit_abmeldezeile_meldet_einmal(welt):
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    _abmelden_zwischenlage(welt)
    _abmelde_log(welt, K_EIGEN)
    aus = welt.nachricht()
    assert "Vorhaben fertig" in aus and f"Vorhaben {K_EIGEN}" in aus
    welt.bild(_bild([], ereignisse=[_fertig_ereignis(K_EIGEN)]))
    assert welt.nachricht() == ""
    assert welt.nachricht() == ""


def test_ac6_f006_zwischenlage_ohne_nachweis_behalten_dann_ereignis(welt):
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    _abmelden_zwischenlage(welt)
    assert welt.nachricht() == ""
    assert welt.gelesen() == ["sitzung-1.json"]
    welt.bild(_bild([], ereignisse=[_fertig_ereignis(K_EIGEN)]))
    assert "Vorhaben fertig" in welt.nachricht()
    assert welt.nachricht() == ""
    assert welt.gelesen() == []


def test_ac6_f006_abbruch_in_der_zwischenlage_bleibt_still(welt):
    """Manuelles `auftrag remove` schreibt keine Abmeldezeile."""
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    _abmelden_zwischenlage(welt)
    assert welt.nachricht() == ""
    welt.bild(_bild([]))
    assert welt.nachricht() == ""
    assert welt.gelesen() == []


def test_ac6_f007_ereignis_herausgefallen_abmeldezeile_reicht(welt):
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    welt.auftraege([])
    _abmelde_log(welt, K_EIGEN)
    welt.bild(_bild([], ereignisse=[_fertig_ereignis(K_FREMD)] * 50))
    assert "Vorhaben fertig" in welt.nachricht()


@pytest.mark.parametrize("nachweis", ["ereignis", "log"])
def test_ac6_f008_alter_nachweis_zaehlt_nicht(welt, nachweis):
    alt = time.time() - 3600
    welt.anmelden()
    welt.bild(_eigen_bild(ereignisse=[_fertig_ereignis(K_EIGEN, alt)]))
    _abmelde_log(welt, K_EIGEN, zeit=alt)
    welt.nachricht()
    welt.auftraege([])
    welt.bild(_bild([], ereignisse=[_fertig_ereignis(K_EIGEN, alt)]
                    if nachweis == "ereignis" else []))
    assert welt.nachricht() == ""
    assert welt.gelesen() == []


def test_ac6_f006_abmeldezeile_ohne_ok_zaehlt_nicht(welt):
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    welt.auftraege([])
    _abmelde_log(welt, K_EIGEN, ergebnis="nicht in der Auftragsliste")
    welt.bild(_bild([]))
    assert welt.nachricht() == ""


@pytest.mark.parametrize("gueltig", [True, False])
def test_ac6_f006_kaputte_logzeilen_still_ueberspringen(welt, gueltig):
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    welt.auftraege([])
    (welt.ordner / "dirigent.log").write_text(
        'kaputt\n[1]\n{"zeit": "x", "auftrag": ["y"], "aktion": 3, "ergebnis": "ok"}\n'
        '{"zeit": NaN, "auftrag": "%s", "aktion": {"art": "abmelden"}, "ergebnis": "ok"}\n'
        % K_EIGEN)
    if gueltig:
        _abmelde_log(welt, K_EIGEN)
    aus = welt.nachricht()
    assert ("Vorhaben fertig" in aus) is gueltig


def test_ac6_f002_abgemeldet_ohne_fertig_ereignis_still(welt):
    """Abbruch per `auftrag remove`: kein `vorhaben_fertig`, also keine Fertig-Meldung."""
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    welt.auftraege([])
    welt.bild(_bild([], ereignisse=[_fertig_ereignis(K_FREMD)]))
    assert welt.nachricht() == ""
    assert welt.gelesen() == []


def test_ac6_f002_neuer_bereich_still(welt):
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    welt.auftraege([])
    welt.anmelden(bereich=FREMD)
    assert welt.nachricht() == ""


@pytest.mark.parametrize("inhalt", ["{kaputt", '{"a": 1}'])
def test_ac6_f002_unlesbare_auftraege_weder_fertig_noch_loeschen(welt, inhalt):
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    (welt.ordner / "auftraege.json").write_text(inhalt)
    welt.bild(_bild([], ereignisse=[_fertig_ereignis(K_EIGEN)]))
    assert "fertig" not in welt.nachricht()
    assert welt.gelesen() == ["sitzung-1.json"]
    welt.auftraege([])
    welt.anmelden()
    welt.bild(_eigen_bild())
    assert "A1" not in welt.nachricht()


# --- F004: noch keines der eigenen Vorhaben im Lagebild ----------------------

def test_ac2_f004_volles_bild_kommt_spaeter(welt):
    welt.anmelden()
    welt.bild(_bild([]))
    welt.nachricht()
    assert welt.gelesen() == []
    welt.bild(_eigen_bild())
    aus = welt.nachricht()
    assert "A1" in aus and "A2" in aus


# --- F003: Ausfall wie in `dirigent.py lage` ---------------------------------

def _ausfall_bild(ausfall):
    bild = _eigen_bild()
    bild["vorhaben"][0]["ausfall"] = ausfall
    bild["vorhaben"][0]["zeitpunkt"] = time.time() - 3600
    return bild


def test_ac8_f003_ausfall_gekennzeichnet(welt):
    welt.anmelden()
    bild = _ausfall_bild(True)
    welt.bild(bild)
    aus = welt.nachricht()
    marke = f"(Ausfall, Stand {_uhr(bild['vorhaben'][0]['zeitpunkt'])})"
    assert marke in _lage_text(welt)
    zeilen = [z for z in aus.splitlines() if "repo-alpha #" in z]
    assert zeilen and all(marke in z for z in zeilen), aus


@pytest.mark.parametrize("vorher,nachher", [(False, True), (True, False)])
def test_ac4_f003_wechsel_des_ausfalls_ist_aenderung(welt, vorher, nachher):
    welt.anmelden()
    welt.bild(_ausfall_bild(vorher))
    welt.nachricht()
    welt.bild(_ausfall_bild(nachher))
    aus = welt.nachricht()
    assert "A1" in aus and "A2" in aus
    assert ("Ausfall" in aus) is nachher


# --- F005: unsinnige Werte -------------------------------------------------------

@pytest.mark.parametrize("zeitpunkt", ["NaN", "1e30", "-1e30", "Infinity"])
def test_ac7_f005_unsinniger_zeitpunkt_gibt_hinweis(welt, zeitpunkt):
    welt.anmelden()
    text = json.dumps(_eigen_bild()).replace(
        '"zeitpunkt": ', '"zeitpunkt": %s, "x": ' % zeitpunkt, 1)
    (welt.ordner / "lagebild.json").write_text(text)
    assert "Lagebild nicht lesbar" in welt.nachricht()


def test_ac7_f005_unhashbarer_schluessel_gibt_hinweis(welt):
    welt.anmelden()
    bild = _eigen_bild()
    bild["vorhaben"].insert(0, _vorhaben(["kein", "text"], [_zeile("A5", 95, "arbeitet")]))
    bild["ereignisse"] = [{"art": "vorhaben_fertig", "vorhaben": {"x": 1}}]
    welt.bild(bild)
    aus = welt.nachricht()
    assert aus and "A5" not in aus


def test_ac7_f005_unhashbarer_schluessel_in_auftraegen(welt):
    welt.auftraege([{"schluessel": ["x"], "bereich": BEREICH}])
    welt.anmelden()
    welt.bild(_eigen_bild())
    assert "A1" in welt.nachricht()

def test_ac6_vorhaben_fertig_einmal_dann_still(welt):
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()
    welt.auftraege([])
    welt.bild(_bild([], ereignisse=[_fertig_ereignis(K_EIGEN)]))
    aus = welt.nachricht()
    assert "fertig" in aus and f"Vorhaben {K_EIGEN}" in aus
    assert welt.nachricht() == ""
    assert welt.gelesen() == []


def test_ac6_eines_von_zwei_fertig(welt):
    welt.anmelden()
    welt.anmelden("kette:repo-alpha#81>repo-alpha#82")
    welt.bild(_bild([_vorhaben(K_EIGEN, [_zeile("A1", 91, "arbeitet")]),
                     _vorhaben("kette:repo-alpha#81>repo-alpha#82",
                               [_zeile("A3", 81, "arbeitet")], titel="Zweites Testvorhaben")]))
    welt.nachricht()
    welt.auftraege([a for a in json.loads((welt.ordner / "auftraege.json").read_text())
                    if a["schluessel"] == K_EIGEN])
    welt.bild(_bild([_vorhaben(K_EIGEN, [_zeile("A1", 91, "arbeitet")])],
                    ereignisse=[_fertig_ereignis("kette:repo-alpha#81>repo-alpha#82")]))
    aus = welt.nachricht()
    assert "Zweites Testvorhaben" in aus and "fertig" in aus
    zweite = welt.nachricht()
    assert "Zweites Testvorhaben" not in zweite and zweite and "\n" not in zweite


# --- AC-7 --------------------------------------------------------------------

@pytest.mark.parametrize("alter_s,text", [(7 * 60 + 5, "VERALTET, Stand vor 7 Min"),
                                          (16 * 60, "Dienst steht, Stand vor 16 Min")])
@pytest.mark.parametrize("lesestand", [False, True])
def test_ac7_altes_lagebild(welt, alter_s, text, lesestand):
    welt.anmelden()
    if lesestand:
        welt.bild(_eigen_bild())
        welt.nachricht()
    welt.bild(_eigen_bild(alter_s=alter_s))
    assert text in welt.nachricht()


@pytest.mark.parametrize("inhalt,text", [(None, "Kein Lagebild vorhanden"),
                                         ("{kaputt", "Lagebild nicht lesbar"),
                                         ("[1, 2]", "Lagebild nicht lesbar"),
                                         ('{"zeitpunkt": "x", "vorhaben": 5}',
                                          "Lagebild nicht lesbar")])
def test_ac7_fehlendes_oder_unlesbares_lagebild(welt, inhalt, text):
    welt.anmelden()
    if inhalt is not None:
        (welt.ordner / "lagebild.json").write_text(inhalt)
    assert text in welt.nachricht()


@pytest.mark.parametrize("zeilen", [
    [{"kennung": None}], ["kein dict", 3], [{"zustand": {"x": 1}, "wartet_auf": "x"}]])
def test_ac7_kaputte_zeilen_brechen_nicht_ab(welt, zeilen):
    welt.anmelden()
    bild = _eigen_bild()
    bild["vorhaben"][0]["zeilen"] = zeilen
    welt.bild(bild)
    welt.nachricht()
    welt.nachricht()


def test_ac7_kaputter_lesestand_bricht_nicht_ab(welt):
    welt.anmelden()
    welt.bild(_eigen_bild())
    (welt.ordner / "gelesen").mkdir()
    (welt.ordner / "gelesen" / "sitzung-1.json").write_text("{kaputt")
    assert "A1" in welt.nachricht()


# --- AC-8 --------------------------------------------------------------------

def test_ac8_gleich_wie_lage(welt):
    welt.anmelden()
    zeilen = [_zeile("A1", 91, "arbeitet"), _zeile("A2", 92, "haengt_fest",
                                                   wartet_auf=["repo-beta#5"]),
              _zeile("A3", 93, "wartet_auf_po", grund="Abnahme"),
              _zeile("A4", 94, "als_naechstes")]
    welt.bild(_eigen_bild(zeilen))
    aus = welt.nachricht()
    lage = subprocess.run([sys.executable, str(DIRIGENT_PY), "lage"], capture_output=True,
                          text=True, env=welt.env(), timeout=60, cwd=str(welt.tmp)).stdout
    uhr = re.search(r"Stand (\d\d:\d\d)", lage).group(1)
    assert f"Stand {uhr}" in aus
    for kennung in ("A1", "A2", "A3", "A4"):
        hook_z = next(z for z in aus.splitlines() if f"{kennung} repo-alpha" in z)
        lage_z = next(z for z in lage.splitlines() if f"{kennung} repo-alpha" in z)
        assert hook_z.strip().split(" (")[0] == lage_z.strip().split(" (")[0]


# --- AC-9 --------------------------------------------------------------------

def test_ac9_registriert_und_ausfuehrbar():
    daten = json.loads((REPO_ROOT / "hooks" / "hooks.json").read_text())
    eintraege = [h for g in daten["hooks"]["UserPromptSubmit"] for h in g["hooks"]
                 if "dirigent_sitzung.py" in h.get("command", "")]
    assert len(eintraege) == 1
    assert eintraege[0]["type"] == "command"
    assert isinstance(eintraege[0].get("timeout"), int) and 0 < eintraege[0]["timeout"] <= 10
    assert eintraege[0]["command"] == "${CLAUDE_PLUGIN_ROOT}/core/hooks/dirigent_sitzung.py"
    assert os.access(HOOK, os.X_OK)
    assert HOOK.read_text().startswith("#!/usr/bin/env python3")


def test_ac9_direkt_als_kommando(welt):
    welt.anmelden()
    welt.bild(_eigen_bild())
    res = subprocess.run([str(HOOK)], input=json.dumps({"session_id": "sitzung-9"}),
                         capture_output=True, text=True, env=welt.env(), timeout=30)
    assert res.returncode == 0 and "A1" in res.stdout
