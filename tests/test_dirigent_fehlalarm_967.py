"""#967: Dirigent meldet arbeitende Sitzungen nicht mehr als Haenger.

Spec: docs/specs/fast/dirigent-fehlalarm-haenger-967.md (AC-1 bis AC-7).

Vertraege, die diese Tests festlegen:
- `dirigent.OBERGRENZE_S` = 180 min.
- Sitzung im Ist: `hintergrund` (bool), gesetzt in `dirigent._ist` nur fuer ruhende Sitzungen
  ueber `lage_uebersicht.hintergrund_laeuft(pane, machine)`.
- `lage_uebersicht.hintergrund_aus_text(text) -> bool` erkennt die Fussleiste (rein);
  `hintergrund_laeuft` liest per `herdr pane read`, Fehler -> False.
"""

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

JETZT = 1_000_000.0
BEFEHL = "/50-implement #5"
MIN = 60


def _s(**extra):
    """Sitzung in Phase 6, Standard: arbeitend, Zustand unveraendert seit 61 min."""
    return dict({"issue": 5, "rechner": "iMac", "phase": "phase6_implement", "pane": "p1",
                 "zustand": "arbeitet", "seit": JETZT - 61 * MIN, "agent_status": "working",
                 "next": BEFEHL, "wartet": "", "steht_seit": None}, **extra)


def _arten(sitzungen, angestossen=None):
    import dirigent
    ist = {"sitzungen": sitzungen, "claims": [], "erreichbar": {}}
    if angestossen is not None:
        ist["angestossen"] = angestossen
    aktionen = dirigent.plan([{"n": 5, "status": "open"}], ist, {"iMac": 0}, JETZT)
    return [a["art"] for a in aktionen]


# --- AC-1 / AC-2: arbeitende Sitzung --------------------------------------------

def test_obergrenze_180_min():
    import dirigent
    assert dirigent.OBERGRENZE_S == 180 * MIN


def test_ac1_arbeitend_unbekannte_phase_21_min_kein_haenger():
    arten = _arten([_s(phase=None, seit=JETZT - 21 * MIN)])
    assert "melden_haenger" not in arten, arten
    assert arten == ["melden_steht"], arten


def test_ac1_arbeitend_phase6_61_min_mit_wartevermerk_kein_haenger():
    arten = _arten([_s(wartet="wartet auf CI")])
    assert "melden_haenger" not in arten, arten
    assert arten == ["melden_steht"], arten


def test_ac2_arbeitend_ueber_obergrenze_haenger():
    assert _arten([_s(seit=JETZT - 181 * MIN)]) == ["melden_haenger"]


# --- AC-3 / AC-4 / AC-5: ruhende Sitzung ----------------------------------------

def _ruht(**extra):
    return _s(**dict({"agent_status": "idle", "steht_seit": JETZT - 10 * MIN}, **extra))


def test_ac3_ruhend_mit_hintergrund_kein_anstoss_kein_haenger():
    arten = _arten([_ruht(hintergrund=True)])
    assert "anstossen" not in arten and "melden_haenger" not in arten, arten
    assert arten == ["melden_steht"], arten


def test_ac3_ruhend_mit_hintergrund_nach_anstoss_kein_haenger():
    angestossen = {"iMac|p1": {"next": BEFEHL, "ts": JETZT - 30 * MIN}}
    arten = _arten([_ruht(hintergrund=True)], angestossen)
    assert "melden_haenger" not in arten and "anstossen" not in arten, arten


def test_ac4_ruhend_mit_hintergrund_ueber_obergrenze_haenger():
    assert _arten([_ruht(hintergrund=True, seit=JETZT - 181 * MIN)]) == ["melden_haenger"]


def test_ac5_ruhend_ohne_hintergrund_wie_bisher():
    assert _arten([_ruht(hintergrund=False)]) == ["anstossen"]
    assert _arten([_ruht()]) == ["anstossen"]
    angestossen = {"iMac|p1": {"next": BEFEHL, "ts": JETZT - 6 * MIN}}
    assert _arten([_ruht()], angestossen) == ["melden_haenger"]
    # ohne naechsten Befehl: Schwelle wie bisher (Phase 6: 30 min, doppelt 60 min)
    assert _arten([_ruht(next="")]) == ["melden_haenger"]


# --- AC-6: Uhren ----------------------------------------------------------------

def _ist(tmp_path, monkeypatch, roh, jetzt, laeuft=False):
    import dirigent
    import lage_uebersicht as lu
    monkeypatch.delenv("HERDR_PANE_ID", raising=False)
    gelesen = []

    def hintergrund(pane, machine):
        gelesen.append(pane)
        return laeuft
    monkeypatch.setattr(lu, "collect_sessions", lambda repo, **k: ([dict(r) for r in roh], []))
    monkeypatch.setattr(lu, "hintergrund_laeuft", hintergrund)
    d = {"repo": "agent-os-openspec", "plaetze": {"iMac": 1}, "gestartet_um": {}}
    return dirigent._ist(tmp_path, d, [], jetzt)["sitzungen"], gelesen


ROH = {"issue": "5", "machine": "iMac", "status": "working", "phase": "6/8 IMPLEMENT",
       "pane": "p1", "next": BEFEHL, "wartet": ""}


def test_ac6_seit_beginnt_bei_wechsel_arbeitend_ruhend_neu(tmp_path, monkeypatch):
    (s,), _ = _ist(tmp_path, monkeypatch, [ROH], JETZT)
    assert s["seit"] == JETZT
    (s,), _ = _ist(tmp_path, monkeypatch, [ROH], JETZT + 100 * MIN)
    assert s["seit"] == JETZT
    (s,), _ = _ist(tmp_path, monkeypatch, [dict(ROH, status="idle")], JETZT + 120 * MIN)
    assert s["seit"] == JETZT + 120 * MIN
    # idle und done gelten als derselbe Zustand
    (s,), _ = _ist(tmp_path, monkeypatch, [dict(ROH, status="done")], JETZT + 130 * MIN)
    assert s["seit"] == JETZT + 120 * MIN
    (s,), _ = _ist(tmp_path, monkeypatch, [ROH], JETZT + 140 * MIN)
    assert s["seit"] == JETZT + 140 * MIN


def test_ac6_steht_seit_beginnt_nach_hintergrundlauf_neu(tmp_path, monkeypatch):
    idle = dict(ROH, status="idle")
    (s,), _ = _ist(tmp_path, monkeypatch, [idle], JETZT, laeuft=True)
    assert s["hintergrund"] is True and s["steht_seit"] is None
    (s,), _ = _ist(tmp_path, monkeypatch, [idle], JETZT + 50 * MIN, laeuft=True)
    assert s["steht_seit"] is None
    (s,), _ = _ist(tmp_path, monkeypatch, [idle], JETZT + 60 * MIN, laeuft=False)
    assert s["hintergrund"] is False and s["steht_seit"] == JETZT + 60 * MIN
    assert s["seit"] == JETZT + 60 * MIN  # Ende des Laufs: auch `seit` neu
    (s,), _ = _ist(tmp_path, monkeypatch, [idle], JETZT + 70 * MIN, laeuft=False)
    assert s["steht_seit"] == JETZT + 60 * MIN and s["seit"] == JETZT + 60 * MIN


def test_ist_liest_bildschirm_nur_fuer_ruhende(tmp_path, monkeypatch):
    roh = [ROH, dict(ROH, issue="6", pane="p2", status="idle"),
           dict(ROH, issue="7", pane="p3", status="done")]
    sitzungen, gelesen = _ist(tmp_path, monkeypatch, roh, JETZT, laeuft=True)
    assert gelesen == ["p2", "p3"]
    assert [s["hintergrund"] for s in sitzungen] == [False, True, True]


# --- AC-7: Fussleiste erkennen --------------------------------------------------

KOPF = "  Organisation | projekt | main\n  ██░░ 25% | Modell\n"
TRENNER = "─" * 40 + "\n❯\n" + "─" * 40 + "\n"


@pytest.mark.parametrize("text, erwartet", [
    (TRENNER + KOPF + "  ⏵⏵ auto mode on · 1 shell · ↓ to manage\n", True),
    (TRENNER + KOPF + "  ⏵⏵ auto mode on · 2 local agents · ↓ to manage\n", True),
    (TRENNER + KOPF + "  ⏵⏵ auto mode on · 1 monitor · ↓ to manage\n", True),
    (TRENNER + KOPF + "  ⏵⏵ auto mode on · 1 background task · ↓ to manage\n", True),
    ("⏺ Ran 2 shell commands\n" + TRENNER + KOPF + "  ⏵⏵ auto mode on (shift+tab)\n", False),
    ("· 1 shell ·\n" + "Verlauf\n" * 20 + TRENNER + KOPF + "  ⏵⏵ auto mode on\n", False),
    ("", False),
    (None, False),
])
def test_ac7_fussleiste(text, erwartet):
    import lage_uebersicht as lu
    assert lu.hintergrund_aus_text(text) is erwartet


# Echte Bildschirmaufbauten (anonymisiert), gelesen mit `herdr pane read --source visible`.
LEISTE = "  ⏵⏵ auto mode on (shift+tab to cycle)\n"
SCHIRM_SHELL = (
    "⏺ Zwischenstand fuer den PO.\n"
    "  ⏳ Läuft noch: der Lauf im Simulator.\n"
    "✻ Cooked for 2m 42s · done 9:38 · 1 shell still running\n"
    + TRENNER + KOPF + "  ⏵⏵ auto mode on · 1 shell · ↓ to manage\n")
SCHIRM_SHELL_OBEN = (  # Zaehlzeile nur ueber der Eingabebox, Hinweiszeile dazwischen
    "⏺ Zwischenstand.\n"
    "✻ Crunched for 1m 14s · done 9:36 · 1 message hidden (/focus to show)"
    " · 1 shell still running\n"
    "                                          ✔ Update installed · /restart to\n"
    + TRENNER + KOPF + LEISTE)
AGENT = "  ◯ projekt:developer…  #5 Aufgabe beheben            {}s · ↓ 83.0k tokens\n"
SCHIRM_TEILAGENT = (
    "⏺ Die Nachbesserung laeuft.\n" + TRENNER + KOPF
    + "  ⏵⏵ auto mode on (shift+tab to cycle) · /tasks to see subagents · ↓ to manage\n"
    + "  ⏺ main\n" + AGENT.format(2))
SCHIRM_FUENF_AGENTEN = (
    "⏺ Fuenf Pruefungen laufen.\n" + TRENNER + KOPF + "  ⏵⏵ auto mode on · ↓ to manage\n"
    + "  ⏺ main\n" + "".join(AGENT.format(i) for i in range(5, 10)))
SCHIRM_FERTIG = (
    "  Ran 3 shell commands\n"
    "⏺ Agent \"Pruefung #5\" finished · 2m 5s\n"
    "✻ Baked for 1m 39s · done 9:40\n" + TRENNER + KOPF + LEISTE)
SCHIRM_FLIESSTEXT = (
    "  Im Log stand: 1 shell still running, das war gestern.\n"
    "  ◯ als Aufzaehlungszeichen im Verlauf\n" + TRENNER + KOPF + LEISTE)


@pytest.mark.parametrize("text, erwartet", [
    (SCHIRM_SHELL, True),
    (SCHIRM_SHELL_OBEN, True),
    (SCHIRM_TEILAGENT, True),
    (SCHIRM_FUENF_AGENTEN, True),
    (SCHIRM_FERTIG, False),
    (SCHIRM_FLIESSTEXT, False),
])
def test_ac7_echte_bildschirme(text, erwartet):
    import lage_uebersicht as lu
    assert lu.hintergrund_aus_text(text) is erwartet


# --- F004 / F005: Vermerke ueberleben keinen Hintergrundlauf ------------------------

def test_anstoss_vermerk_faellt_bei_hintergrundlauf_weg(monkeypatch):
    """F004: der Dienst verwirft den Vermerk, sobald ein Hintergrundlauf gesehen wird."""
    import dirigent_dienst as dd
    monkeypatch.setattr(dd, "_schreiben", lambda *a, **k: None)
    vermerk = {"next": BEFEHL, "ts": JETZT - 60 * MIN}
    zustand = {"angestossen": {"iMac|p1": dict(vermerk), "iMac|p2": dict(vermerk)}}
    ist = {"sitzungen": [_ruht(hintergrund=True, steht_seit=None),
                         _ruht(pane="p2", issue=6)]}
    dd._anstoss_verfall(ist, zustand)
    assert zustand["angestossen"] == {"iMac|p2": vermerk}


def test_nach_hintergrundlauf_ohne_vermerk_neuer_anstoss():
    # angestossen vor dem Lauf, Vermerk vom Dienst verworfen; seit 1 bzw. 6 min ruhend
    # (mit dem Ende des Laufs beginnen `seit` und `steht_seit` neu, siehe _seit-Tests)
    arten = _arten([_ruht(seit=JETZT - 1 * MIN, steht_seit=JETZT - 1 * MIN)], {})
    assert arten == [], arten
    arten = _arten([_ruht(seit=JETZT - 6 * MIN, steht_seit=JETZT - 6 * MIN)], {})
    assert arten == ["anstossen"], arten


def test_f007_done_zu_idle_kein_zweiter_anstoss():
    """F007: done -> idle startet `steht_seit` neu; der Vermerk bleibt, also Haenger."""
    angestossen = {"iMac|p1": {"next": BEFEHL, "ts": JETZT - 12 * MIN}}
    arten = _arten([_ruht(agent_status="idle", steht_seit=JETZT - 6 * MIN)], angestossen)
    assert arten == ["melden_haenger"], arten


def test_f007_eine_runde_unsichtbar_kein_zweiter_anstoss(tmp_path, monkeypatch):
    """F007: nach einer Runde ohne Sicht beginnt `steht_seit` neu; trotzdem kein 2. Anstoss."""
    import dirigent
    idle = dict(ROH, status="idle")
    _ist(tmp_path, monkeypatch, [idle], JETZT)
    _ist(tmp_path, monkeypatch, [], JETZT + 6 * MIN)
    (s,), _ = _ist(tmp_path, monkeypatch, [idle], JETZT + 7 * MIN)
    assert s["steht_seit"] == JETZT + 7 * MIN
    ist = {"sitzungen": [s], "claims": [], "erreichbar": {},
           "angestossen": {"iMac|p1": {"next": BEFEHL, "ts": JETZT + 5 * MIN}}}
    arten = [a["art"] for a in dirigent.plan([{"n": 5, "status": "open"}], ist,
                                             {"iMac": 0}, JETZT + 13 * MIN)]
    assert arten == ["melden_haenger"], arten


def test_anstoss_vermerk_nach_stillstand_bleibt_haenger():
    angestossen = {"iMac|p1": {"next": BEFEHL, "ts": JETZT - 6 * MIN}}
    assert _arten([_ruht(steht_seit=JETZT - 12 * MIN)], angestossen) == ["melden_haenger"]


def _frist_plan(sitzung, geweckt):
    import dirigent
    ist = {"sitzungen": [sitzung], "claims": [], "erreichbar": {}, "geweckt": geweckt}
    aktionen = dirigent.plan([{"n": 5, "status": "open"}], ist, {"iMac": 0}, JETZT)
    return [a["art"] for a in aktionen]


def test_frist_abgelaufen_mit_hintergrund_kein_haenger_vor_obergrenze():
    from datetime import datetime, timezone
    bis = datetime.fromtimestamp(JETZT - 30 * MIN, timezone.utc).isoformat()
    s = _ruht(wartet="wartet auf Lauf", wartet_bis=bis, hintergrund=True, steht_seit=None)
    assert _frist_plan(s, {}) == ["wecken"]
    geweckt = {"iMac|p1": {"bis": bis, "ts": JETZT - 20 * MIN}}
    assert "melden_haenger" not in _frist_plan(s, geweckt)
    lang = {"iMac|p1": {"bis": bis, "ts": JETZT - 181 * MIN}}
    assert _frist_plan(s, lang) == ["melden_haenger"]
    assert _frist_plan(dict(s, hintergrund=False), geweckt) == ["melden_haenger"]


def test_ac7_lesefehler_kein_hintergrund(monkeypatch):
    import lage_uebersicht as lu
    monkeypatch.setattr(lu, "_binary", lambda: "/bin/herdr")

    def kaputt(*a, **k):
        raise subprocess.TimeoutExpired("herdr", 5)
    monkeypatch.setattr(lu.subprocess, "run", kaputt)
    assert lu.hintergrund_laeuft("p1", "iMac") is False


def test_ac7_exit_ungleich_null_kein_hintergrund(monkeypatch):
    import lage_uebersicht as lu
    monkeypatch.setattr(lu, "_binary", lambda: "/bin/herdr")
    monkeypatch.setattr(lu.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a[0], 1, stdout="· 1 shell ·", stderr="kaputt"))
    assert lu.hintergrund_laeuft("p1", "iMac") is False


def test_ac7_liest_sichtbaren_bildschirm_mit_machine(monkeypatch):
    import lage_uebersicht as lu
    monkeypatch.setattr(lu, "_binary", lambda: "/bin/herdr")
    aufrufe = []

    def run(argv, **k):
        aufrufe.append(argv)
        return subprocess.CompletedProcess(argv, 0, stdout="  auto mode on · 1 shell ·\n",
                                           stderr="")
    monkeypatch.setattr(lu.subprocess, "run", run)
    assert lu.hintergrund_laeuft("p1", "iMac") is True
    assert aufrufe[0][:3] == ["/bin/herdr", "--machine", "iMac"]
    assert "read" in aufrufe[0] and "p1" in aufrufe[0] and "visible" in aufrufe[0]
    assert lu.hintergrund_laeuft("p1", lu.LOCAL_MACHINE) is True
    assert "--machine" not in aufrufe[1]
    monkeypatch.setattr(lu, "_binary", lambda: None)
    assert lu.hintergrund_laeuft("p1", "iMac") is False
