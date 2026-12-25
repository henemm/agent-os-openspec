"""#1613: Selbst-/clear bleibt nicht mehr haengen, Leitstand erfaehrt vom Stillstand.

Spec: docs/specs/fast/fix-1613-selbst-clear.md (AC-1 bis AC-6)
Neue Umgebungsvariable: `OPENSPEC_KONTEXT_NACHLAUF` (Sekunden, Standard 15) fuer das Lesen der
Eingabezeile nach fehlgeschlagenem `hc keys /clear`; `OPENSPEC_LEITSTAND_STILLSTAND` (Sekunden,
Standard 600) fuer die Stillstandsmeldung des Leitstand-Warters.
Aufbau wie tests/test_herdr_kontext_1178.py, aber mit eigenem Fake-`hc`: Bildschirmfolge je
`attach`-Aufruf, `keys`-Fehler, `enter` das erst beim n-ten Mal wirkt.
"""
import json
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))

import test_herdr_kontext_1178 as base  # noqa: E402
from test_herdr_kontext_1178 import (  # noqa: E402
    ENTER_KEYS, HOOK_PY, SCREEN_CLEAR, SCREEN_LEER, TERM, Welt, _fresh_session_calls,
    hook, sichere_stand, stop_payload,
)

BACKSPACE_KEYS = ["keys", TERM] + ["backspace"] * 6

_FAKE_HC = r'''#!{python}
import json, os, subprocess, sys, time
from pathlib import Path
base = Path({base!r})
plan_p = base / "hc_plan.json"
plan = json.loads(plan_p.read_text())
args = sys.argv[1:]
with open(base / "hc_log.jsonl", "a") as fh:
    fh.write(json.dumps({{"t": time.time(), "args": args}}) + "\n")
cmd = args[0] if args else ""
pos = [a for a in args[1:] if not a.startswith("-")]
term = pos[0] if pos else None
if cmd == "get":
    print(json.dumps({{"id": term, "state": "live", "status": {{"state": "done", "app": plan.get("app")}},
                      "labels": {{}}}}))
elif cmd == "ls":
    print(json.dumps({{"terminals": [{{"address": "x/" + term, "id": term}}]}}))
elif cmd == "attach":
    if os.environ.get("HC_TERMINAL_ID") == term:
        sys.stderr.write("refused: attach from another terminal\n")
        sys.exit(1)
    seq = plan.get("attach_seq")
    if seq:
        name = seq.pop(0) if len(seq) > 1 else seq[0]
        plan_p.write_text(json.dumps(plan))
        sys.stdout.buffer.write((base / name).read_bytes())
    else:
        sys.stdout.buffer.write((base / "screen.bin").read_bytes())
    sys.stdout.buffer.flush()
elif cmd == "keys":
    if args[2:] == ["/", "c", "l", "e", "a", "r"]:
        if plan.get("on_clear_cmd"):
            subprocess.run(plan["on_clear_cmd"][0], input=plan["on_clear_cmd"][1], text=True)
        if plan.get("keys_exit"):
            sys.stderr.write("timeout\n")
            sys.exit(plan["keys_exit"])
    if args[2:] == ["enter"]:
        plan["enters"] = plan.get("enters", 0) + 1
        plan_p.write_text(json.dumps(plan))
        if plan["enters"] == plan.get("start_on_enter", 1):
            code = ("import json,subprocess,sys,time;time.sleep(0.3);"
                    "subprocess.run(json.loads(sys.argv[1]),input=sys.argv[2],text=True)")
            subprocess.Popen([sys.executable, "-c", code, json.dumps(plan["start_cmd"]),
                              json.dumps(plan["start_payload"])], start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
elif cmd == "send":
    pass
else:
    print(json.dumps({{"terminal": "t42", "address": "t42"}}))
'''


class Welt1613(Welt):
    def __init__(self, tmp):
        super().__init__(tmp)
        (self.fakebin / "hc").write_text(
            _FAKE_HC.format(python=sys.executable, base=str(self.base)))
        (self.base / "leer.bin").write_bytes(SCREEN_LEER)
        (self.base / "clear.bin").write_bytes(SCREEN_CLEAR)

    def folge(self, *namen, **plan):
        """Bildschirmfolge (je attach-Aufruf ein Eintrag, der letzte bleibt) plus Planfelder."""
        p = self.base / "hc_plan.json"
        daten = json.loads(p.read_text())
        daten["attach_seq"] = [f"{n}.bin" for n in namen]
        daten.update(plan)
        p.write_text(json.dumps(daten))

    def env(self, **extra):
        return super().env(**dict(dict(OPENSPEC_KONTEXT_NACHLAUF="2"), **extra))


@pytest.fixture
def welt(tmp_path):
    return Welt1613(tmp_path)


def _lauf(welt, **env):
    welt.usage(base.SID)
    sichere_stand(welt)
    return hook(welt, "stop", stop_payload(welt), env=welt.env(**env))


# --- AC-1: Eingabe verspaetet angenommen ---------------------------------------------

def test_ac1_keys_timeout_late_clear_is_sent(welt):
    welt.folge("leer", "leer", "clear", keys_exit=1)
    _lauf(welt)
    args = welt.hc_args()
    assert args.count(ENTER_KEYS) == 1, args
    assert len(welt.sends()) == 1, args
    assert BACKSPACE_KEYS not in args, args


# --- AC-2: Eingabe nie angenommen -> Ersatzsitzung -----------------------------------

def test_ac2_keys_failed_never_lands_falls_back_to_replacement(welt):
    welt.folge("leer", keys_exit=1)
    _lauf(welt)
    args = welt.hc_args()
    assert ENTER_KEYS not in args, args
    assert _fresh_session_calls(welt), args
    log = welt.log_text()
    assert "hc keys" in log and ("Ersatzsitzung" in log or "frische Sitzung" in log), log


# --- AC-3: enter verpufft -------------------------------------------------------------

def test_ac3_enter_repeated_once_when_clear_still_in_line(welt):
    welt.folge("leer", "clear", start_on_enter=2)
    _lauf(welt, OPENSPEC_KONTEXT_START_FRIST="1")
    args = welt.hc_args()
    assert args.count(ENTER_KEYS) == 2, args
    assert len(welt.sends()) == 1, args


def test_ac3_enter_still_nothing_takes_back_and_falls_back(welt):
    welt.folge("leer", "clear", start_on_enter=99)
    _lauf(welt, OPENSPEC_KONTEXT_START_FRIST="1")
    args = welt.hc_args()
    assert args.count(ENTER_KEYS) == 2, args  # genau eine Wiederholung
    assert welt.sends() == [], args
    assert BACKSPACE_KEYS in args, args
    assert _fresh_session_calls(welt), args


# --- AC-4: Nachricht zwischen Antwort und /clear -------------------------------------

def test_ac4_message_during_keys_aborts_without_fallback(welt):
    prompt = [sys.executable, str(HOOK_PY), "prompt"]
    welt.folge("leer", "clear", keys_exit=1,
               on_clear_cmd=[prompt, json.dumps({"hook_event_name": "UserPromptSubmit",
                                                 "prompt": "noch etwas"})])
    _lauf(welt)
    args = welt.hc_args()
    assert ENTER_KEYS not in args, args
    assert BACKSPACE_KEYS in args, args
    assert _fresh_session_calls(welt) == [], args
    assert welt.sends() == [], args


# --- AC-5/AC-6: Leitstand meldet Stillstand ruhender Sitzungen ------------------------

import leitstand_warten as lw  # noqa: E402


def _fake_lw(monkeypatch, status="done", turn="claude", nxt="/50-implement #896",
             alter_min=11):
    jetzt_ms = int(time.time() * 1000)

    def hc(rechner, args):
        if args[0] == "ls":
            return {"terminals": [{"address": "t65", "agent": True, "labels": None,
                                   "cwd": "/home/hem/proj", "status": status, "where": "x"}]}
        labels = {"openspec.projekt": "proj"}
        if turn:
            labels["openspec.turn"] = turn
        if nxt:
            labels["openspec.next"] = nxt
        return {"labels": labels, "status": {"state": status},
                "status_ms": jetzt_ms - alter_min * 60_000}
    monkeypatch.setattr(lw, "_hc", hc)
    monkeypatch.setattr(lw, "_hc_text", lambda rechner, args: "")  # #1633: kein echtes SSH
    lw._ROLLEN.clear()
    lw._PROJEKTE.clear()


@pytest.mark.parametrize("status", ["done", "idle"])
def test_ac5_resting_session_with_turn_claude_reported_once(monkeypatch, status):
    monkeypatch.setenv("OPENSPEC_LEITSTAND_STILLSTAND", "600")
    _fake_lw(monkeypatch, status=status)
    stand, zeilen = lw.abgleich({}, {"server": lw.lesen("server", "proj", "tx")})
    assert len(zeilen) == 1 and "steht still" in zeilen[0] and "/50-implement #896" in zeilen[0], zeilen
    stand, zeilen = lw.abgleich(stand, {"server": lw.lesen("server", "proj", "tx")})
    assert zeilen == [], zeilen


@pytest.mark.parametrize("fall", ["fuenf_min", "turn_wartet", "turn_du", "ohne_next", "working"])
def test_ac6_no_false_alarms(monkeypatch, fall):
    monkeypatch.setenv("OPENSPEC_LEITSTAND_STILLSTAND", "600")
    kw = {"fuenf_min": dict(alter_min=5), "turn_wartet": dict(turn="wartet"),
          "turn_du": dict(turn="du"), "ohne_next": dict(nxt=""),
          "working": dict(status="working")}[fall]
    _fake_lw(monkeypatch, **kw)
    stand, zeilen = lw.abgleich({}, {"server": lw.lesen("server", "proj", "tx")})
    assert zeilen == [], zeilen
