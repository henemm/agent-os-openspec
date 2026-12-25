"""Dirigentenmodus, Plugin-Kern (Issue #881).

#1617: Der alte Dirigenten-Dienst ist geloescht; die Datei ist auf die weiterlebenden
Teile zugeschnitten. Unten genannte Vertraege alter Dienst-Module gelten nicht mehr.

Spec: docs/specs/feat-881-dirigent-kern.md (AC-1 bis AC-12).

Vertraege, die diese Tests festlegen (Spec laesst die Formen offen):
- `dirigent.plan(soll, ist, plaetze, jetzt) -> list[dict]`, ohne I/O. Jede Aktion hat `art`
  in {starten, schliessen, melden_wartet, melden_steht, melden_haenger, melden_rechner}
  sowie `issue` bzw. `rechner`. Zeiten sind Sekunden (float).
- soll: `[{"n": int, "status": "open"|"closed", "labels": [str], "pr_offen": bool,
  "vorgaenger": [int]}]` in Plan-Reihenfolge des Epics.
- ist: `{"sitzungen": [{"issue", "rechner", "zustand": "arbeitet"|"wartet_auf_dich",
  "phase": "phase2_analyse"|..., "seit": ts}], "claims": [issue],
  "gestartet": {issue: {"rechner", "ts"}}, "erreichbar": {rechner: bool}}`.
- plaetze: `{rechner: anzahl}`.
- `dirigent.warten(quelle, uhr, schlaf, poll=10) -> dict` mit `ereignis` in
  {"aenderung", "zeitlimit"} und `t`; CLI `dirigent.py plan|warten` endet mit Exit 0.
- hook_utils: `dirigent_uebernehmen(root, repo, epic, plaetze) -> bool` (False, wenn eine
  andere Sitzung das Epic haelt); Feld `dirigent` im Auftrag (`epic`, `repo`, `plaetze`,
  `gestartet_um`) ueberlebt `read_auftrag`.

Module werden erst im Testkoerper importiert: fehlende Funktionen sind Test-FAIL,
kein Collection-Error.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))


# --- AC-1 ------------------------------------------------------------------


# --- AC-2 ------------------------------------------------------------------


# --- AC-3 ------------------------------------------------------------------


# --- AC-4 ------------------------------------------------------------------


# --- AC-5 ------------------------------------------------------------------


# --- AC-6 ------------------------------------------------------------------


# --- AC-7 ------------------------------------------------------------------


# --- AC-8 ------------------------------------------------------------------


# --- AC-9 ------------------------------------------------------------------


# --- AC-10 -----------------------------------------------------------------


# --- AC-11 -----------------------------------------------------------------


# --- AC-12 -----------------------------------------------------------------


# --- Regression Gegenpruefung (F001-F005) ------------------------------------


# --- #882: Abstimmung mit dem Aufraeumer, Rechner-Ausfall --------------------

def _fake_pane(monkeypatch, zustaende, beleg=False):
    """herdr_bridge mit Zustandsfolge einer Pane; `_hc_close` setzt sie auf 'gone'."""
    import herdr_bridge as hb
    folge = list(zustaende)
    geschlossen = []

    def zustand(binary, pane):
        return folge[0] if len(folge) == 1 else folge.pop(0)

    def schliessen(binary, pane, me):
        geschlossen.append(pane)
        folge[:] = ["gone"]
    # #1386: nur noch die neue App; Aufruf per ssh ohne eigene Sitzung (`OPENSPEC_HC_BIN`)
    monkeypatch.setattr(hb, "_app_target", lambda: None)
    monkeypatch.setattr(hb, "_hc_bin_env", lambda: "/x/hc")
    monkeypatch.setattr(hb, "_hc_state", zustand)
    monkeypatch.setattr(hb, "_hc_marker_for", lambda prev: beleg)
    monkeypatch.setattr(hb, "_hc_close", schliessen)
    monkeypatch.setattr(hb.time, "sleep", lambda s: None)
    return hb, geschlossen


def test_882_fertig_schliesst_ohne_beleg(monkeypatch):
    hb, zu = _fake_pane(monkeypatch, ["idle"])
    ok, grund = hb.close_predecessor("p1", 1000, 0, 0, fertig=True)
    assert ok, grund
    assert zu == ["p1"]


def test_882_ohne_fertig_bleibt_verweigerung(monkeypatch):
    hb, zu = _fake_pane(monkeypatch, ["idle"])
    ok, grund = hb.close_predecessor("p1", 1000, 0, 0)
    assert not ok and "kein Beleg" in grund
    assert zu == []


def test_882_schon_weg_ist_erfolg_mit_und_ohne_fertig(monkeypatch):
    for fertig in (False, True):
        hb, zu = _fake_pane(monkeypatch, ["gone"])
        ok, _ = hb.close_predecessor("p1", 1000, 0, 0, fertig=fertig)
        assert ok and zu == []


def test_882_wettlauf_zweiter_schliesser_meldet_erfolg(monkeypatch):
    hb, zu = _fake_pane(monkeypatch, ["idle"], beleg=True)
    assert hb.close_predecessor("p1", 1000, 0, 0, fertig=True)[0]
    assert hb.close_predecessor("p1", 1000, 0, 0, fertig=True)[0]
    assert zu == ["p1"]


def test_882_fertig_schliesst_nie_arbeitende_oder_eigene_pane(monkeypatch):
    hb, zu = _fake_pane(monkeypatch, ["working"])
    ok, _ = hb.close_predecessor("p1", 50, 0, 0.01, fertig=True)
    assert not ok and zu == []
    monkeypatch.setattr(hb, "_app_target", lambda: ("/x/hc", "p1"))  # eigene Sitzung
    ok, _ = hb.close_predecessor("p1", 1000, 0, 0, fertig=True)
    assert not ok and zu == []


def test_882_cli_reicht_fertig_durch(monkeypatch, capsys):
    import workflow
    import herdr_bridge as hb
    aufrufe = []
    monkeypatch.setattr(hb, "close_predecessor",
                        lambda *a, **k: aufrufe.append((a, k)) or (True, "weg"))
    try:
        workflow._cmd_handoff_close_prev(["p1", "--fertig"])
    except SystemExit as e:
        assert e.code == 0
    assert aufrufe and aufrufe[0][1].get("fertig") is True
    assert aufrufe[0][0][0] == "p1"
    assert "CLOSED=yes" in capsys.readouterr().out


def test_882_cli_unbekanntes_flag_bleibt_ungueltig(monkeypatch):
    import workflow
    import pytest
    with pytest.raises(SystemExit) as e:
        workflow._cmd_handoff_close_prev(["p1", "--quatsch"])
    assert e.value.code not in (0, None)


# --- #891: Belegung ohne eigene Pane und ohne fertige Sitzungen --------------
# Spec: docs/specs/fast/dirigent-belegung-891.md (AC-1 bis AC-5).


