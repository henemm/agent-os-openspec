"""Warten auf den PO melden (#1205); die Workflow-Zweige entfielen mit #1712.
Die Datei liefert noch Fixtures fuer #1378/#1379.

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


# --- AC-1 -------------------------------------------------------------------------

def test_ac1_footer_beats_workflow_text(hnu, wf):  # #1378: eigene ❗-Zeile vor Standardsatz
    wf.data = dict(SPEC_WAIT)
    _stop(hnu, "Spec steht.\n\n❗ Du: approved — anders formuliert")
    hnu.states[:] = ["done"]
    assert _send(hnu, hnu.started[0]) is True
    assert _msgs(hnu.dev) == [("blocked", "approved — anders formuliert")]


# --- AC-2 -------------------------------------------------------------------------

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


