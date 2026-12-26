"""Freigabe per `hc send` setzt genau eine frische Sitzung fort (#1676), AC-1 bis AC-4.

Spec: docs/specs/fast/freigabe-fortsetzung-1676.md (AC-5 ist der Echtbeleg, kein Test hier).

Fixtures wie tests/test_herdr_kontext_1178.py (Fake-`hc`, Wegwerf-Home); zusaetzlich legt
ein kleiner Vorschalt-Fake `hc keys <t> backspace…` den Bildschirm `after_backspace.bin`
auf. Kein Test spricht ein echtes `hc`/`herdr` an.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_herdr_kontext_1178 import (CLEAR_KEYS, ENTER_KEYS, SCREEN_CLEAR,  # noqa: E402
                                     SCREEN_LEER, SID, TERM, Welt, _fresh_session_calls,
                                     _screen, hook, sichere_stand, stop_payload)

REPO_ROOT = Path(__file__).resolve().parent.parent
BASH_GATE = REPO_ROOT / "core" / "hooks" / "bash_gate.py"

UMSCHLAG = '<hc from="t1gp">approved</hc>'

_VORSCHALT = r'''#!{python}
"""Vorschalt-Fake: Ruecktasten legen `after_backspace.bin` auf, sonst Original-Fake."""
import json, os, sys, time
from pathlib import Path
base = Path({base!r})
args = sys.argv[1:]
if args[:1] == ["keys"] and args[2:] and all(a == "backspace" for a in args[2:]):
    with open(base / "hc_log.jsonl", "a") as fh:
        fh.write(json.dumps({{"t": time.time(), "args": args}}) + "\n")
    nach = base / "after_backspace.bin"
    if nach.exists():
        (base / "screen.bin").write_bytes(nach.read_bytes())
    sys.exit(0)
os.execv(sys.executable, [sys.executable, {orig!r}, *args])
'''


class FreigabeWelt(Welt):
    def __init__(self, tmp: Path):
        super().__init__(tmp)
        hc = self.fakebin / "hc"
        orig = self.tmp / "hc_orig.py"
        orig.write_text(hc.read_text())
        hc.write_text(_VORSCHALT.format(python=sys.executable, base=str(self.base),
                                        orig=str(orig)))
        hc.chmod(0o755)

    def nach_ruecktasten(self, schirm: bytes):
        (self.base / "after_backspace.bin").write_bytes(schirm)


@pytest.fixture
def welt(tmp_path):
    return FreigabeWelt(tmp_path)


def _ruecktasten(n: int) -> list:
    return ["keys", TERM] + ["backspace"] * n


def _lauf(welt, **env):
    welt.usage(SID)
    sichere_stand(welt)
    beginn = time.monotonic()
    res = hook(welt, "stop", stop_payload(welt), env=welt.env(**env))
    assert res.returncode == 0, res.stderr
    return time.monotonic() - beginn


# --- AC-1: gesperrte Freigabe-Eingabe wird geloescht, dann normal geleert ----------------

@pytest.mark.parametrize("name,text", [("eingerahmt", UMSCHLAG), ("bloss", "approved")])
def test_ac1_locked_approval_is_deleted_then_cleared_without_rest(welt, name, text):
    welt.screen(_screen(f"❯ {text}"), SCREEN_CLEAR)
    welt.nach_ruecktasten(SCREEN_LEER)
    dauer = _lauf(welt, OPENSPEC_KONTEXT_RUHE="8")
    args = welt.hc_args()
    bs = _ruecktasten(len(text))
    assert args.count(bs) == 1, (name, args)
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, (name, args)
    assert args.index(bs) < args.index(CLEAR_KEYS) < args.index(ENTER_KEYS), args
    assert len(welt.sends()) == 1, welt.sends()
    assert _fresh_session_calls(welt) == [], "genau eine Fortsetzung, keine Ersatzsitzung"
    erlaubt = {tuple(bs), tuple(CLEAR_KEYS), tuple(ENTER_KEYS)}
    assert all(a[:1] == ["send"] or tuple(a) in erlaubt for a in welt.tasten()), welt.tasten()
    assert dauer < 8, f"{name}: Ruhezeit nicht abwarten ({dauer:.1f} s)"


def test_ac1_line_still_text_after_backspaces_no_further_deleting(welt):
    """Nach den Ruecktasten steht noch Text: nie weitere loeschen, Verhalten wie bisher."""
    welt.screen(_screen(f"❯ {UMSCHLAG}"))
    welt.nach_ruecktasten(_screen("❯ halber Satz vom PO"))
    _lauf(welt)
    args = welt.hc_args()
    assert [a for a in welt.tasten()] == [_ruecktasten(len(UMSCHLAG))], args
    assert len(_fresh_session_calls(welt)) == 1, "wie bisher: Ersatzsitzung"


# --- AC-2: fremder Text bleibt unberuehrt -------------------------------------------------

@pytest.mark.parametrize("text", [
    "halber Satz vom PO",
    "approved bitte noch die Doku",
    "bitte approved",
    f"{UMSCHLAG} und noch was",
    '<hc from="t1gp">approved und mehr</hc>',
    "<hc from=\"t1gp\">approved",
])
def test_ac2_foreign_text_gets_no_key(welt, text):
    welt.screen(_screen(f"❯ {text}"))
    welt.nach_ruecktasten(SCREEN_LEER)
    _lauf(welt)
    assert welt.tasten() == [], (text, welt.hc_args())
    assert len(_fresh_session_calls(welt)) == 1, f"{text!r}: wie bisher Ersatzsitzung"


# --- AC-3: beendetes Terminal: Ende ohne Ersatzsitzung ------------------------------------

def _keine_ersatzsitzung(welt):
    assert welt.tasten() == [], welt.hc_args()
    assert _fresh_session_calls(welt) == [], "keine Ersatzsitzung fuer ein beendetes Terminal"
    assert not [a for a in welt.hc_args() if a[:1] == ["run"]], welt.hc_args()
    assert "Terminal beendet" in welt.log_text(), welt.log_text()


def test_ac3_finished_before_replacement_ends_helper(welt):
    welt.plan(state=["done", "finished"])
    welt.screen(_screen("❯ halber Satz vom PO"))
    _lauf(welt)
    _keine_ersatzsitzung(welt)


def test_ac3_not_found_while_waiting_ends_without_waiting(welt):
    welt.plan(tot=[TERM])
    dauer = _lauf(welt, OPENSPEC_KONTEXT_FRIST="20")
    _keine_ersatzsitzung(welt)
    assert dauer < 15, f"nicht bis zur Frist warten ({dauer:.1f} s)"


def test_ac3_finished_while_waiting_ends_without_waiting(welt):
    welt.plan(state=["finished"])
    dauer = _lauf(welt, OPENSPEC_KONTEXT_FRIST="20")
    _keine_ersatzsitzung(welt)
    assert dauer < 15, f"nicht bis zur Frist warten ({dauer:.1f} s)"


def test_ac3_no_screen_and_finished_ends_without_rest(welt):
    welt.plan(state=["done", "finished"])
    welt.screen(b"")
    dauer = _lauf(welt, OPENSPEC_KONTEXT_RUHE="30")
    _keine_ersatzsitzung(welt)
    assert "kein Bildschirm" in welt.log_text()
    assert dauer < 20, f"Ruhezeit nicht abwarten ({dauer:.1f} s)"


# --- AC-4: bash_gate haelt `hc kill` des eigenen Terminals bei ausstehendem Leeren an -------

def _gate_welt(tmp_path: Path, helfer: "str | None", marke: str = "m1676", sid: str = SID):
    home = tmp_path / "home"
    kontext = home / ".claude" / "openspec-kontext"
    kontext.mkdir(parents=True)
    (kontext / f"{TERM}.marke").write_text(marke)
    zustand = {"sid": sid}
    if helfer is not None:
        zustand["helfer"] = helfer
    (kontext / f"{TERM}.zustand.json").write_text(json.dumps(zustand))
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    return home, proj


def _gate(command: str, home: Path, proj: Path) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "HC_", "OPENSPEC_", "CLAUDE_"))}
    env.update(HOME=str(home), CLAUDE_PROJECT_DIR=str(proj), HC_TERMINAL_ID=TERM)
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": SID,
               "cwd": str(proj), "tool_input": {"command": command}}
    return subprocess.run([sys.executable, str(BASH_GATE)], input=json.dumps(payload),
                          cwd=str(proj), env=env, capture_output=True, text=True, timeout=60)


KILL_EIGEN = [
    "hc kill $HC_TERMINAL_ID",
    "(sleep 15; hc kill $HC_TERMINAL_ID) &",
    'hc kill "${HC_TERMINAL_ID}"',
    f"hc kill {TERM}",
]


def test_ac4_kill_own_terminal_held_while_self_clear_pending(tmp_path):
    home, proj = _gate_welt(tmp_path, helfer="m1676")
    falsch = []
    for cmd in KILL_EIGEN:
        res = _gate(cmd, home, proj)
        if res.returncode != 2 or "SCHLIESSEN=nichts" not in res.stderr:
            falsch.append(f"{cmd!r}: rc={res.returncode} stderr={res.stderr.strip()[:200]!r}")
    assert not falsch, "\n".join(falsch)


@pytest.mark.parametrize("fall", ["ohne_helfer", "alte_marke", "andere_sitzung"])
def test_ac4_kill_free_without_pending_self_clear(tmp_path, fall):
    if fall == "ohne_helfer":
        home, proj = _gate_welt(tmp_path, helfer=None)
    elif fall == "alte_marke":
        home, proj = _gate_welt(tmp_path, helfer="alt", marke="neu")
    else:
        home, proj = _gate_welt(tmp_path, helfer="m1676", sid="andere-sitzung")
    falsch = [cmd for cmd in KILL_EIGEN if _gate(cmd, home, proj).returncode != 0]
    assert not falsch, (fall, falsch)


def test_ac4_kill_foreign_terminal_stays_free(tmp_path):
    home, proj = _gate_welt(tmp_path, helfer="m1676")
    for cmd in ("hc kill t1gx", "(sleep 15; hc kill t1gx) &", "echo hc kill $HC_TERMINAL_ID"):
        res = _gate(cmd, home, proj)
        assert res.returncode == 0, (cmd, res.stderr)
