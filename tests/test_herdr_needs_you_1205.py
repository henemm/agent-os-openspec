"""Warten auf den PO aus dem Workflow-Zustand melden (#1205), AC-1 bis AC-6.

Spec: docs/specs/fast/fix-1205-po-warten-melden.md

Vertrag: `herdr_needs_you.workflow_wartet() -> str | None` liest den aktiven Workflow
(`workflow.read_active_workflow_fast`), bildet den Endzustand (`workflow.end_state` mit
`workflow.end_state_kwargs`) und liefert bei Art `you` den Text hinter „❗ Du: “, gekuerzt
wie `kurztext`; sonst und bei jedem Fehler None. `handle` bei Stop meldet
`kurztext(letzte Antwort) or workflow_wartet()` (Vorrang seit #1378).

Kein Test wirkt auf ein echtes Terminal, ein echtes `hc` oder einen echten Workflow:
Geraet ist eine Temp-Datei, der Workflow-Zustand ist gestubbt, die Messreihe (AC-6)
nutzt eine Attrappe-`hc` als Shell-Skript im Temp-Verzeichnis.
"""

import base64
import json
import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
TESTS_DIR = Path(__file__).resolve().parent
ESC = "\x1b"

for _p in (HOOKS_DIR, TESTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import herdr_needs_you as _hook_orig  # noqa: E402
import workflow  # noqa: E402
from test_herdr_needs_you_1176 import _blocked_msgs, _send, _stop, hnu  # noqa: E402,F401

REAL_HC_STATUS = _hook_orig.hc_status  # vor jedem Patch festgehalten (AC-6)

SPEC_WAIT = {"current_phase": "phase3_spec", "name": "demo-1205",
             "spec_file": "docs/specs/fast/demo-1205.md"}
SPEC_LINE = "Freigabe der Spec (Stichwort: approved) — die Spec wartet auf deine Freigabe"


@pytest.fixture
def wf(monkeypatch):
    """Gestubbter Workflow-Zustand: `wf.data` (None = kein Workflow), `wf.state`
    (None = echtes `end_state`), `wf.fehler` (Ausnahme beim Lesen)."""
    class Zustand:
        data = None
        state = None
        fehler = None
        kwargs_calls = []

    z = Zustand()
    z.kwargs_calls = []

    def lesen():
        if z.fehler is not None:
            raise z.fehler
        return None if z.data is None else (z.data.get("name", "demo"), dict(z.data))

    def kwargs(data):
        z.kwargs_calls.append(data)
        return {"deploy": "off", "autonomous": False, "queue_next": None, "autark": False,
                "self_driven": False, "auto_mode": False, "suggest": None, "partial": None}

    real_end_state = workflow.end_state

    def end_state(data, **kw):
        return z.state if z.state is not None else real_end_state(data, **kw)

    monkeypatch.setattr(workflow, "read_active_workflow_fast", lesen)
    monkeypatch.setattr(workflow, "end_state_kwargs", kwargs)
    monkeypatch.setattr(workflow, "end_state", end_state)
    return z


def _you(line):
    return {"kind": "you", "line": line, "cmd": None}


def _msgs(dev):
    return [(r["state"], base64.b64decode(r["msg"]).decode("utf-8") if "msg" in r else None)
            for r in _blocked_msgs(dev)]


# --- workflow_wartet --------------------------------------------------------------

def test_wartet_you_from_real_end_state(hnu, wf):
    wf.data = dict(SPEC_WAIT)
    assert hnu.workflow_wartet() == SPEC_LINE
    assert wf.kwargs_calls, "Endzustand mit end_state_kwargs gebildet"


def test_wartet_you_stubbed(hnu, wf):
    wf.data = {"current_phase": "phase6_implement", "name": "x"}
    wf.state = _you("❗ Du: go — Umsetzung freigeben")
    assert hnu.workflow_wartet() == "go — Umsetzung freigeben"


@pytest.mark.parametrize("state", [
    {"kind": "waiting", "line": "⏳ Läuft noch: CI. Du musst nichts tun, ich melde mich.",
     "cmd": None},
    {"kind": "done", "line": "✅ Erledigt: x ist fertig. Du kannst /clear ausführen.",
     "cmd": None},
])
def test_wartet_none_for_waiting_and_done(hnu, wf, state):
    wf.data = {"current_phase": "phase6_implement", "name": "x"}
    wf.state = state
    assert hnu.workflow_wartet() is None


def test_wartet_none_without_workflow(hnu, wf):
    wf.data = None
    assert hnu.workflow_wartet() is None


@pytest.mark.parametrize("fehler", [RuntimeError("kaputt"), OSError("weg"),
                                    json.JSONDecodeError("x", "", 0), SystemExit(1)])
def test_wartet_none_on_exception(hnu, wf, fehler):
    wf.fehler = fehler
    assert hnu.workflow_wartet() is None


@pytest.mark.parametrize("state", [None, 42, {"kind": "you"}, {"kind": "you", "line": None}])
def test_wartet_none_on_odd_state(hnu, wf, monkeypatch, state):
    wf.data = {"current_phase": "phase3_spec", "name": "x"}
    monkeypatch.setattr(workflow, "end_state", lambda data, **kw: state)
    assert hnu.workflow_wartet() is None


# --- AC-1 -------------------------------------------------------------------------

def test_ac1_stop_without_footer_reports_workflow_wait(hnu, wf):
    wf.data = dict(SPEC_WAIT)
    _stop(hnu, "Die Spec steht unter docs/specs/fast/demo-1205.md.")  # keine ❗-Zeile
    assert len(hnu.started) == 1
    hnu.states[:] = ["working", "done"]
    assert _send(hnu, hnu.started[0]) is True
    assert _msgs(hnu.dev) == [("blocked", SPEC_LINE)]


def test_ac1_footer_beats_workflow_text(hnu, wf):  # #1378: eigene ❗-Zeile vor Standardsatz
    wf.data = dict(SPEC_WAIT)
    _stop(hnu, "Spec steht.\n\n❗ Du: approved — anders formuliert")
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is True
    assert _msgs(hnu.dev) == [("blocked", "approved — anders formuliert")]


# --- AC-2 -------------------------------------------------------------------------

def test_ac2_workflow_text_cleaned_and_short(hnu, wf):
    wf.data = {"current_phase": "phase3_spec", "name": "x"}
    wf.state = _you("❗ Du: **`approved`** —\x07 \x1b[31m" + "lang " * 60)
    text = hnu.workflow_wartet()
    assert text.startswith("approved — lang")
    assert len(text) <= 100 and text.endswith("…")
    assert "`" not in text and "**" not in text
    assert not any(ord(c) < 32 or ord(c) == 127 for c in text)


# --- AC-3 -------------------------------------------------------------------------

@pytest.mark.parametrize("kind", ["waiting", "done"])
def test_ac3_no_report_from_workflow_without_footer(hnu, wf, kind):
    wf.data = {"current_phase": "phase6_implement", "name": "x"}
    wf.state = {"kind": kind, "line": "⏳ Läuft noch: Tests", "cmd": None}
    _stop(hnu, "Ich arbeite weiter.\n\n⏳ Läuft noch: Tests")
    assert hnu.started == []
    assert hnu.dev.read_bytes() == b""


@pytest.mark.parametrize("kind", ["waiting", "done"])
def test_ac3_footer_fallback_unchanged(hnu, wf, kind):
    wf.data = {"current_phase": "phase6_implement", "name": "x"}
    wf.state = {"kind": kind, "line": "⏳ Läuft noch: Tests", "cmd": None}
    _stop(hnu, "Frage.\n\n❗ Du: Variante A oder B?")
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is True
    assert _msgs(hnu.dev) == [("blocked", "Variante A oder B?")]


# --- AC-4 -------------------------------------------------------------------------

@pytest.mark.parametrize("case", ["kein_workflow", "ausnahme"])
def test_ac4_fallback_silent_without_footer(hnu, wf, capsys, case):
    if case == "ausnahme":
        wf.fehler = RuntimeError("Zustand unlesbar")
    _stop(hnu, "Nur ein Zwischenstand ohne Fusszeile.")
    assert hnu.started == []
    assert hnu.dev.read_bytes() == b""
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""


@pytest.mark.parametrize("case", ["kein_workflow", "ausnahme"])
def test_ac4_fallback_footer_still_reports(hnu, wf, case):
    if case == "ausnahme":
        wf.fehler = RuntimeError("Zustand unlesbar")
    _stop(hnu, "❗ Du: go — weiter?")
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is True
    assert _msgs(hnu.dev) == [("blocked", "go — weiter?")]


def test_ac4_main_exit0_silent_on_exception(hnu, wf, monkeypatch, capsys):
    wf.fehler = RuntimeError("Zustand unlesbar")
    payload = json.dumps({"hook_event_name": "Stop", "last_assistant_message": "kein Fuss"})
    monkeypatch.setattr(sys, "stdin", __import__("io").StringIO(payload))
    monkeypatch.setattr(sys, "argv", ["herdr_needs_you.py"])
    with pytest.raises(SystemExit) as exc:
        hnu.main()
    assert exc.value.code == 0
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""
    assert hnu.started == [] and hnu.dev.read_bytes() == b""


# --- AC-5 -------------------------------------------------------------------------

def test_ac5_prompt_clears_workflow_wait(hnu, wf):
    wf.data = dict(SPEC_WAIT)
    _stop(hnu, "Spec steht.")
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is True
    hnu.states[:] = ["blocked"]
    hnu.handle({"hook_event_name": "UserPromptSubmit", "prompt": "approved"})
    assert [s for s, _ in _msgs(hnu.dev)] == ["blocked", "clear"]


def test_ac5_prompt_invalidates_pending_workflow_wait(hnu, wf):
    wf.data = dict(SPEC_WAIT)
    _stop(hnu, "Spec steht.")
    hnu.handle({"hook_event_name": "UserPromptSubmit", "prompt": "approved"})
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is False
    assert hnu.dev.read_bytes() == b""


@pytest.mark.parametrize("reason", ["clear", "prompt_input_exit", "other"])
def test_ac5_session_end_clears_workflow_wait(hnu, wf, reason):
    wf.data = dict(SPEC_WAIT)
    _stop(hnu, "Spec steht.")
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is True
    hnu.handle({"hook_event_name": "SessionEnd", "reason": reason})
    assert [s for s, _ in _msgs(hnu.dev)] == ["blocked", "clear"]


def test_ac5_session_end_before_report_clears_and_invalidates(hnu, wf):
    wf.data = dict(SPEC_WAIT)
    _stop(hnu, "Spec steht.")
    hnu.handle({"hook_event_name": "SessionEnd", "reason": "clear"})
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is False
    assert [s for s, _ in _msgs(hnu.dev)] == ["clear"]


# --- AC-6: Messreihe mit Attrappe-hc ------------------------------------------------

_HC_SKRIPT = """#!/bin/sh
# Attrappe-hc (#1205): `hc get <t> --json` -> Status aus Datei, jeder Aufruf protokolliert
echo "$*" >> "{log}"
if [ "$1" = "get" ] && [ "$3" = "--json" ]; then
  printf '{{"id":"%s","status":{{"state":"%s"}}}}\\n' "$2" "$(cat "{state}")"
  exit 0
fi
exit 2
"""

# (Art, Workflow-Zustand, letzte Antwort, erwarteter Meldetext)
_FREIGABE_PHASEN = [
    ({"current_phase": "phase3_spec", "name": "w1", "spec_file": "docs/specs/w1.md"},
     SPEC_LINE),
    ({"current_phase": "phase4_approved", "name": "w2"},
     "/40-tdd-red — als Nächstes entstehen die fehlschlagenden Tests"),
    ({"current_phase": "phase6_implement", "name": "w3"},
     "/50-implement — als Nächstes wird umgesetzt"),
    ({"current_phase": "phase3_spec", "name": "w4"},
     "/30-write-spec — als Nächstes wird die Spec geschrieben"),
]


def _wartestellen():
    fälle = []
    for i in range(8):  # Freigaben ohne Fusszeile
        data, text = _FREIGABE_PHASEN[i % len(_FREIGABE_PHASEN)]
        fälle.append(("Freigabe ohne Fusszeile", data, f"Stand {i}: alles vorbereitet.", text))
    for i in range(7):  # Freigaben mit (abweichender) Fusszeile: sie geht vor (#1378)
        data, _ = _FREIGABE_PHASEN[i % len(_FREIGABE_PHASEN)]
        fälle.append(("Freigabe mit Fusszeile", data,
                      f"Stand {i}.\n\n❗ Du: approved — bitte freigeben ({i})", f"approved — bitte freigeben ({i})"))
    for i in range(7):  # freie Fragen mit Fusszeile, ohne Workflow
        frage = f"Soll Variante {chr(65 + i)} gelten?"
        fälle.append(("Freie Frage mit Fusszeile", None, f"Zwei Wege.\n\n❗ Du: {frage}", frage))
    return fälle


def test_ac6_messreihe_attrappe_hc(hnu, wf, monkeypatch, tmp_path):
    log, state = tmp_path / "hc.log", tmp_path / "hc.state"
    hc = tmp_path / "hc"
    hc.write_text(_HC_SKRIPT.format(log=log, state=state))
    hc.chmod(0o755)
    state.write_text("working")
    monkeypatch.setattr(hnu.herdr_env, "hc_binary", lambda: str(hc))
    monkeypatch.setattr(hnu, "hc_status", REAL_HC_STATUS)

    fälle = _wartestellen()
    assert len(fälle) >= 20
    protokoll = []
    for nr, (art, data, antwort, erwartet) in enumerate(fälle, 1):
        wf.data = data
        vorher = len(_blocked_msgs(hnu.dev))
        state.write_text("working")
        _stop(hnu, antwort)
        assert len(hnu.started) == nr, f"#{nr} {art}: kein Nachsender"
        state.write_text("done")  # Claude meldet selbst done
        assert hnu.nachsenden(*hnu.started[-1], frist=5.0, takt=0.01) is True, f"#{nr}"
        neu = _msgs(hnu.dev)[vorher:]
        assert neu == [("blocked", erwartet)], f"#{nr} {art}: {neu}"
        state.write_text("blocked")  # App zeigt den Eintrag unter „Needs you“
        hnu.handle({"hook_event_name": "UserPromptSubmit", "prompt": "approved"})
        neu = _msgs(hnu.dev)[vorher:]
        assert [s for s, _ in neu] == ["blocked", "clear"], f"#{nr} {art}: {neu}"
        protokoll.append(f"{nr:2d} | {art:26s} | blocked: {erwartet} | PO-Antwort -> clear")

    # #1623: der Prompt-Hook setzt zusaetzlich `openspec.turn=claude`
    aufrufe = [a for a in log.read_text().splitlines() if a != f"label {os.environ['HC_TERMINAL_ID']} openspec.turn=claude"]
    assert aufrufe and all(a == f"get {os.environ['HC_TERMINAL_ID']} --json" for a in aufrufe)
    print("\nMessreihe #1205 (Attrappe-hc), "
          f"{len(fälle)} Wartestellen, {len(aufrufe)} hc-Aufrufe:")
    print("\n".join(protokoll))
    print(f"Ergebnis: {len(fälle)}/{len(fälle)} als blocked gemeldet und geraeumt")
