"""Neuer Dirigent 2/6 (#1151): Fragen und Stillstand als „Needs you" melden.

Ersatz-`hc` und Ersatz-Aufgabenliste aus tests/test_dirigent_herdr_1150.py. Angenommene
Schnittstelle von `core/hooks/dirigent_meldung.py` (dm):

- `osc(state, msg) -> str`: OSC 7501 mit `app=openspec` und Base64-`msg`.
- `Melder().melden(state, msg) -> bool`: schreibt nur bei Aenderung, nur auf ein Terminal
  (`dm._strom()` liefert den Ausgabestrom oder None, wenn kein TTY).
- `status(gruende, repo, epic) -> (state, msg)`: `working` ohne Gruende, sonst `blocked`.
- `quittieren(zustand, jetzt)`: eine getippte Zeile (Versuche, Ruhe- und Haengefristen neu).
- `eingabe_fd() -> int | None`: Eingabe nur vom Terminal.
`dirigent_herdr.runde` legt die Gruende in `zustand["gruende"]` ab.
"""
import base64
import importlib
import io
import os
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_herdr_1150 import (  # noqa: E402
    EIGEN, EPIC, REPO, T0, FakeHc, Liste, aufgabe, lagebild, repo_cwd)

OSC_RE = re.compile(r"\x1b\]7501;([^\x1b]*)\x1b\\")


class Tty(io.StringIO):
    def isatty(self):
        return True


@pytest.fixture
def umgebung(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / "Developer" / REPO).mkdir(parents=True)
    dienst = tmp_path / "dirigent"
    dienst.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(dienst))
    monkeypatch.setenv("HC_TERMINAL_ID", EIGEN)
    lagebild(dienst)
    dh = importlib.import_module("dirigent_herdr")
    dm = importlib.import_module("dirigent_meldung")
    hc = FakeHc(home)
    liste = Liste(aufgabe(11), aufgabe(12, vorgaenger=[11]), aufgabe(13))
    monkeypatch.setattr(dh, "_hc", hc)
    monkeypatch.setattr(dh, "_aufgaben", liste)
    strom = Tty()
    monkeypatch.setattr(dm, "_strom", lambda: strom)
    monkeypatch.setattr(dm, "eingabe_fd", lambda: None)
    return dh, dm, hc, liste, dienst, home, strom


def runde(dh, hc, z, jetzt):
    """Eine Runde mit frischem Lagebild (sonst greift nach 15 Minuten die Sperre aus #1150)."""
    lagebild(Path(os.environ["OPENSPEC_DIRIGENT_DIR"]), zeitpunkt=jetzt)
    hc.jetzt = jetzt
    dh.runde(REPO, EPIC, z, jetzt)
    return z.get("gruende") or []


def status(dm, z):
    return dm.status(z.get("gruende") or [], REPO, EPIC)


def meldungen(strom):
    """[(state, kind, msg)] aller geschriebenen OSC-7501-Meldungen."""
    out = []
    for teil in OSC_RE.findall(strom.getvalue()):
        felder = dict(f.partition("=")[::2] for f in teil.split(":"))
        out.append((felder.get("state"), felder.get("kind"), felder.get("app"),
                    base64.b64decode(felder.get("msg", "")).decode("utf-8")))
    return out


def gestartet_und_arbeitet(dh, hc, z, jetzt=T0):
    runde(dh, hc, z, jetzt)
    adr = hc.run_ids[-1]
    hc.status(adr, "working")
    return adr


# --- AC-1: working, nur bei Aenderung, Base64 ----------------------------------

def test_ac1_osc_format_base64_mit_umlauten(umgebung):
    _, dm, *_ = umgebung
    text = "#11 fragt: Größe?"
    s = dm.osc("blocked", text)
    assert s.startswith("\x1b]7501;state=blocked") and s.endswith("\x1b\\")
    assert ":app=openspec:" in s
    b64 = s.split("msg=", 1)[1][:-2]
    assert base64.b64decode(b64).decode("utf-8") == text


def test_ac1_melder_nur_bei_aenderung(umgebung):
    _, dm, *_, strom = umgebung
    m = dm.Melder()
    assert m.melden("working", "a") is True
    assert m.melden("working", "a") is False
    assert m.melden("blocked", "b") is True
    assert [x[0] for x in meldungen(strom)] == ["working", "blocked"]


def test_ac1_ohne_terminal_keine_ausgabe(umgebung, monkeypatch, capsys):
    _, dm, *_ = umgebung
    monkeypatch.setattr(dm, "_strom", lambda: None)
    dm.Melder().melden("working", "a")
    assert "\x1b]7501" not in capsys.readouterr().out


def test_ac1_strom_nur_bei_tty(monkeypatch):
    dm = importlib.import_module("dirigent_meldung")
    monkeypatch.setattr(sys, "stdout", io.StringIO())
    assert dm._strom() is None
    t = Tty()
    monkeypatch.setattr(sys, "stdout", t)
    assert dm._strom() is t


def test_ac1_runde_ohne_bedarf_meldet_working(umgebung):
    dh, dm, hc, liste, *_ = umgebung
    z = {}
    gestartet_und_arbeitet(dh, hc, z)
    runde(dh, hc, z, T0 + 60)
    assert status(dm, z)[0] == "working"


def test_ac1_main_meldet_working_einmal_und_done(umgebung, monkeypatch):
    dh, dm, hc, liste, *_, strom = umgebung
    liste.eintraege = [aufgabe(11)]
    runden = []

    def warten(*a):
        runden.append(1)
        if len(runden) == 1:
            hc.status(hc.run_ids[0], "working")
            return False
        liste.schliessen(11)
        for adr in hc.run_ids:
            hc.beenden(adr)
        return False

    monkeypatch.setattr(dh, "_warten", warten)
    monkeypatch.setattr(dh.time, "time", lambda: T0 + 30)
    assert dh.main([REPO, f"#{EPIC}"]) == 0
    states = [x[0] for x in meldungen(strom)]
    assert states == ["working", "done"], states
    assert all(x[2] == "openspec" for x in meldungen(strom))


# --- AC-2: Fragen eigener und fremd belegender Sitzungen -------------------------

@pytest.mark.parametrize("state", ["blocked", "error"])
def test_ac2_eigene_sitzung_fragt(umgebung, state):
    dh, dm, hc, *_ = umgebung
    z = {}
    adr = gestartet_und_arbeitet(dh, hc, z)
    hc.terminals[adr]["status"] = {"app": "claude-code", "state": state, "kind": "question",
                                   "msg": "answer: Weiter so? (Ja · Nein)"}
    runde(dh, hc, z, T0 + 60)
    st, msg = status(dm, z)
    assert st == "blocked"
    assert "#11" in msg and adr in msg
    if state == "blocked":
        assert "Weiter so? (Ja · Nein)" in msg and "answer:" not in msg
    hc.status(adr, "working")
    runde(dh, hc, z, T0 + 120)
    assert status(dm, z)[0] == "working"


def test_ac2_fremd_belegende_sitzung_fragt(umgebung):
    dh, dm, hc, liste, _, home, _ = umgebung
    fremd = hc.neu(cwd=repo_cwd(home, 11), labels={"openspec.ticket": "11"}, status="working")
    z = {}
    runde(dh, hc, z, T0)
    assert status(dm, z)[0] == "working"
    hc.terminals[fremd]["status"] = {"app": "claude-code", "state": "blocked",
                                     "msg": "answer: Freigabe?"}
    runde(dh, hc, z, T0 + 60)
    st, msg = status(dm, z)
    assert st == "blocked" and "#11" in msg and fremd in msg and "Freigabe?" in msg
    assert hc.runs() == [] and hc.kills() == []


def test_ac2_fremde_sitzung_ausserhalb_des_epics_zaehlt_nicht(umgebung):
    dh, dm, hc, liste, _, home, _ = umgebung
    hc.neu(cwd=repo_cwd(home, 99), labels={"openspec.ticket": "99"}, status="blocked")
    z = {}
    gestartet_und_arbeitet(dh, hc, z)
    runde(dh, hc, z, T0 + 60)
    assert status(dm, z)[0] == "working"


# --- AC-3: aufgegebene Aufgabe, Zeile im Terminal startet neu -----------------------

def _aufgegeben(dh, hc, liste):
    liste.eintraege = [aufgabe(11)]
    z = {}
    runde(dh, hc, z, T0)
    runde(dh, hc, z, T0 + 181)
    runde(dh, hc, z, T0 + 362)
    return z


def test_ac3_aufgegeben_meldet_blocked(umgebung):
    dh, dm, hc, liste, *_ = umgebung
    z = _aufgegeben(dh, hc, liste)
    st, msg = status(dm, z)
    assert st == "blocked" and "#11" in msg
    assert len(hc.runs()) == 2


def test_ac3_zeile_startet_neu_und_working(umgebung):
    dh, dm, hc, liste, *_ = umgebung
    z = _aufgegeben(dh, hc, liste)
    dm.quittieren(z, T0 + 400)
    runde(dh, hc, z, T0 + 400)
    assert len(hc.runs()) == 3
    assert hc.gestartet()[-1] == f"{REPO}#11"
    assert status(dm, z)[0] == "working"


def test_ac3_schleife_quittiert_bei_eingabe(umgebung, monkeypatch):
    dh, dm, hc, liste, dienst, *_, strom = umgebung
    liste.eintraege = [aufgabe(11)]
    lagebild(dienst, zeitpunkt=T0 + 600)
    uhr = [T0]
    monkeypatch.setattr(dh.time, "time", lambda: uhr[0])
    schritte = []

    def warten(*a):
        schritte.append(1)
        uhr[0] += 181
        hc.jetzt = uhr[0]
        if len(schritte) == 3:
            return True  # PO tippt eine Zeile
        if len(schritte) == 4:
            hc.status(hc.run_ids[-1], "working")
        if len(schritte) == 5:
            liste.schliessen(11)
            for adr in hc.run_ids:
                hc.beenden(adr)
        return False

    monkeypatch.setattr(dh, "_warten", warten)
    assert dh.main([REPO, f"#{EPIC}"]) == 0
    assert len(hc.runs()) == 3
    states = [x[0] for x in meldungen(strom)]
    assert states[:3] == ["working", "blocked", "working"], states


def test_ac3_warten_meldet_getippte_zeile(umgebung, monkeypatch):
    dh, dm, *_ = umgebung
    r, w = os.pipe()
    os.write(w, b"weiter\n")
    monkeypatch.setattr(dm, "eingabe_fd", lambda: r)
    monkeypatch.setattr(dh.herdr_env, "hc_binary", lambda: None)
    monkeypatch.setattr(dh, "TAKT_S", 5)
    monkeypatch.setattr(dh, "TAKT_MIN_S", 0)
    import time
    t = time.monotonic()
    assert dh._warten(REPO, EPIC)
    assert time.monotonic() - t < 2
    os.close(r)
    os.close(w)


def test_ac3_warten_ohne_eingabe_false(umgebung, monkeypatch):
    dh, dm, *_ = umgebung
    monkeypatch.setattr(dh.herdr_env, "hc_binary", lambda: None)
    monkeypatch.setattr(dh, "TAKT_S", 0.3)
    monkeypatch.setattr(dh, "TAKT_MIN_S", 0)
    assert not dh._warten(REPO, EPIC)


# --- AC-4: eigene Sitzung ruht 15 Minuten bei offener Aufgabe -------------------------

def _ruht(dh, hc, z):
    adr = gestartet_und_arbeitet(dh, hc, z)
    hc.jetzt = T0 + 60
    hc.status(adr, "done")
    runde(dh, hc, z, T0 + 60)
    return adr


def test_ac4_ruhe_15_minuten_meldet(umgebung):
    dh, dm, hc, *_ = umgebung
    z = {}
    adr = _ruht(dh, hc, z)
    runde(dh, hc, z, T0 + 60 + 14 * 60)
    assert status(dm, z)[0] == "working"
    hc.status(adr, "idle", seit=0)  # done -> idle beim Ansehen setzt die Frist nicht zurueck
    runde(dh, hc, z, T0 + 60 + 15 * 60)
    st, msg = status(dm, z)
    assert st == "blocked" and "#11" in msg and adr in msg


def test_ac4_arbeitet_wieder_meldung_endet(umgebung):
    dh, dm, hc, *_ = umgebung
    z = {}
    adr = _ruht(dh, hc, z)
    runde(dh, hc, z, T0 + 60 + 15 * 60)
    assert status(dm, z)[0] == "blocked"
    hc.status(adr, "working")
    runde(dh, hc, z, T0 + 60 + 16 * 60)
    assert status(dm, z)[0] == "working"
    hc.status(adr, "idle")
    runde(dh, hc, z, T0 + 60 + 17 * 60)
    assert status(dm, z)[0] == "working", "Frist beginnt neu"


def test_ac4_zeile_beendet_meldung_frist_neu(umgebung):
    dh, dm, hc, *_ = umgebung
    z = {}
    _ruht(dh, hc, z)
    runde(dh, hc, z, T0 + 60 + 15 * 60)
    assert status(dm, z)[0] == "blocked"
    dm.quittieren(z, T0 + 60 + 15 * 60)
    runde(dh, hc, z, T0 + 60 + 16 * 60)
    assert status(dm, z)[0] == "working"
    runde(dh, hc, z, T0 + 60 + 30 * 60)
    assert status(dm, z)[0] == "blocked"


def test_ac4_fremde_ruhende_sitzung_wird_nicht_gemeldet(umgebung):
    dh, dm, hc, liste, _, home, _ = umgebung
    hc.neu(cwd=repo_cwd(home, 11), labels={"openspec.ticket": "11"}, status="idle")
    z = {}
    runde(dh, hc, z, T0)
    runde(dh, hc, z, T0 + 20 * 60)
    # keine Ruhe-Meldung fuer fremde Sitzungen (F003: "nichts startbar" darf erscheinen)
    assert "ruht" not in status(dm, z)[1]


# --- AC-5: working < 3 h keine Meldung, ab 3 h vermutlich haengend ---------------------

def test_ac5_working_unter_3h_keine_meldung(umgebung):
    dh, dm, hc, *_ = umgebung
    z = {}
    gestartet_und_arbeitet(dh, hc, z)
    runde(dh, hc, z, T0 + 3 * 3600 - 60)
    assert status(dm, z)[0] == "working"


def test_ac5_working_ab_3h_haengt(umgebung):
    dh, dm, hc, *_ = umgebung
    z = {}
    adr = gestartet_und_arbeitet(dh, hc, z)
    runde(dh, hc, z, T0 + 3 * 3600)
    st, msg = status(dm, z)
    assert st == "blocked" and "#11" in msg and adr in msg and "häng" in msg
    dm.quittieren(z, T0 + 3 * 3600)
    runde(dh, hc, z, T0 + 3 * 3600 + 60)
    assert status(dm, z)[0] == "working"


def test_ac5_fremde_haengende_sitzung_nicht_gemeldet(umgebung):
    dh, dm, hc, liste, _, home, _ = umgebung
    hc.neu(cwd=repo_cwd(home, 11), labels={"openspec.ticket": "11"}, status="working")
    z = {}
    runde(dh, hc, z, T0 + 4 * 3600)
    assert status(dm, z)[0] == "working"


# --- AC-6: Gruende ohne Aufgabennummer -------------------------------------------------

def test_ac6_nichts_startbar_erst_nach_15_minuten(umgebung):
    dh, dm, hc, liste, *_ = umgebung
    liste.eintraege = [aufgabe(11, pr_offen=True)]
    z = {}
    runde(dh, hc, z, T0)
    runde(dh, hc, z, T0 + 14 * 60)
    assert status(dm, z)[0] == "working"
    runde(dh, hc, z, T0 + 15 * 60)
    st, msg = status(dm, z)
    assert st == "blocked" and "startbar" in msg


def test_ac6_unlesbar_erst_nach_15_minuten(umgebung):
    dh, dm, hc, liste, *_ = umgebung
    z = {}
    gestartet_und_arbeitet(dh, hc, z)
    liste.kaputt = True
    runde(dh, hc, z, T0 + 60)
    runde(dh, hc, z, T0 + 60 + 14 * 60)
    assert status(dm, z)[0] == "working"
    runde(dh, hc, z, T0 + 60 + 15 * 60)
    st, msg = status(dm, z)
    assert st == "blocked" and "lesbar" in msg
    liste.kaputt = False
    runde(dh, hc, z, T0 + 60 + 16 * 60)
    assert status(dm, z)[0] == "working"


def test_ac6_sperre_in_der_runde_sofort(umgebung):
    dh, dm, hc, liste, dienst, *_ = umgebung
    lagebild(dienst, vorhaben=[f"epic:{REPO}#{EPIC}"])
    z = {}
    dh.runde(REPO, EPIC, z, T0 + 60)
    st, msg = status(dm, z)
    assert st == "blocked" and msg


def test_ac6_verweigerung_ohne_terminal_exit_1(umgebung, capsys):
    dh, dm, hc, liste, dienst, *_ = umgebung
    lagebild(dienst, vorhaben=[f"epic:{REPO}#{EPIC}"])
    assert dh.main([REPO, f"#{EPIC}"]) == 1
    assert hc.runs() == []


def test_ac6_verweigerung_prueft_nach_eingabe_erneut(umgebung, monkeypatch):
    dh, dm, hc, liste, dienst, *_, strom = umgebung
    lagebild(dienst, vorhaben=[f"epic:{REPO}#{EPIC}"])
    liste.eintraege = [aufgabe(11, status="closed")]
    r, w = os.pipe()
    monkeypatch.setattr(dm, "eingabe_fd", lambda: r)
    eingaben = []

    def zeile(fd):
        eingaben.append(fd)
        lagebild(dienst)  # alter Dirigent hat das Epic abgegeben
        return True

    monkeypatch.setattr(dm, "zeile_lesen", zeile)
    monkeypatch.setattr(dh, "_warten", lambda *a: pytest.fail("darf nicht warten"))
    assert dh.main([REPO, f"#{EPIC}"]) == 0
    states = [x[0] for x in meldungen(strom)]
    assert states[0] == "blocked" and states[-1] == "done", states
    assert len(eingaben) == 2  # erneut pruefen, dann am Ende offen halten
    os.close(r)
    os.close(w)


# --- AC-7: done, offen halten nur mit Terminal-Eingabe --------------------------------

def test_ac7_done_ohne_terminal_endet_sofort(umgebung, monkeypatch):
    dh, dm, hc, liste, *_, strom = umgebung
    liste.eintraege = [aufgabe(11, status="closed")]
    monkeypatch.setattr(dm, "zeile_lesen", lambda fd: pytest.fail("darf nicht lesen"))
    assert dh.main([REPO, f"#{EPIC}"]) == 0
    assert [x[0] for x in meldungen(strom)] == ["done"]


def test_ac7_done_wartet_auf_zeile(umgebung, monkeypatch):
    dh, dm, hc, liste, *_, strom = umgebung
    liste.eintraege = [aufgabe(11, status="closed")]
    r, w = os.pipe()
    os.write(w, b"\n")
    monkeypatch.setattr(dm, "eingabe_fd", lambda: r)
    assert dh.main([REPO, f"#{EPIC}"]) == 0
    assert [x[0] for x in meldungen(strom)] == ["done"]
    import select
    assert not select.select([r], [], [], 0)[0], "Zeile wurde gelesen"
    assert "openspec.dirigent" not in hc.terminals[EIGEN]["labels"]
    os.close(r)
    os.close(w)


# --- Gegenpruefung F001/F003: "leer" nur durch eigene oder arbeitende Sitzung an offener Aufgabe unterdrueckt

def test_f001_fremde_sitzung_an_erledigter_aufgabe_unterdrueckt_leer_nicht(umgebung):
    dh, dm, hc, liste, _, home, _ = umgebung
    liste.eintraege = [aufgabe(11, status="closed"), aufgabe(12, pr_offen=True)]
    hc.neu(cwd=repo_cwd(home, 11), labels={"openspec.ticket": "11"}, status="done")
    z = {}
    runde(dh, hc, z, T0)
    runde(dh, hc, z, T0 + 16 * 60)
    st, msg = status(dm, z)
    assert st == "blocked" and "startbar" in msg


def test_f003_fremde_ruhende_sitzung_an_offener_aufgabe_unterdrueckt_leer_nicht(umgebung):
    dh, dm, hc, liste, _, home, _ = umgebung
    liste.eintraege = [aufgabe(11)]
    hc.neu(cwd=repo_cwd(home, 11), labels={"openspec.ticket": "11"}, status="idle")
    z = {}
    runde(dh, hc, z, T0)
    runde(dh, hc, z, T0 + 16 * 60)
    st, msg = status(dm, z)
    assert st == "blocked" and "startbar" in msg and "fremd belegt" in msg
    assert hc.runs() == []


def test_f003_fremde_arbeitende_sitzung_an_offener_aufgabe_keine_meldung(umgebung):
    dh, dm, hc, liste, _, home, _ = umgebung
    liste.eintraege = [aufgabe(11)]
    hc.neu(cwd=repo_cwd(home, 11), labels={"openspec.ticket": "11"}, status="working")
    z = {}
    runde(dh, hc, z, T0)
    runde(dh, hc, z, T0 + 16 * 60)
    assert status(dm, z)[0] == "working"
