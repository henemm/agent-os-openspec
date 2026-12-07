"""Issue #768: `qa_gate.py --run` ohne `os.waitid` (Python < 3.13 unter macOS).

Spec: docs/specs/fast/fix-768-waitid-macos.md

Unter Linux gibt es `os.waitid` und kein `select.kqueue`. Damit der Mac-Weg auch hier
geprueft wird, nimmt der Test `os.waitid` weg und setzt ein Ersatz-kqueue ein, das die
Semantik von macOS nachbildet (Ende melden, OHNE zu reapen; Zombie/fremde PID ->
EV_ERROR-Ereignis). Der echte kqueue-Weg wird auf dem iMac mit Python 3.12 geprueft.
"""

import io
import os
import select
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

_REAL_WAITID = getattr(os, "waitid", None)
needs_waitid = pytest.mark.skipif(_REAL_WAITID is None,
                                  reason="Ersatz-kqueue baut auf os.waitid (Linux) auf")

KQ_FILTER_PROC = -5
KQ_NOTE_EXIT = 0x80000000
KQ_EV_ADD, KQ_EV_ONESHOT, KQ_EV_ERROR = 0x1, 0x10, 0x4000


class _FakeKevent:
    def __init__(self, ident, filter=0, flags=0, fflags=0, data=0, udata=0):
        self.ident, self.filter, self.flags = ident, filter, flags
        self.fflags, self.data, self.udata = fflags, data, udata


class _FakeKqueue:
    """kqueue nach macOS-Art, gebaut auf dem echten os.waitid(WNOWAIT): reapt nie."""

    registered = []

    def control(self, changelist, max_events, timeout=None):
        (ev,) = changelist
        assert ev.filter == KQ_FILTER_PROC and ev.fflags & KQ_NOTE_EXIT
        _FakeKqueue.registered.append(ev.ident)
        deadline = time.monotonic() + (timeout if timeout is not None else 1e9)
        while True:
            try:
                info = _REAL_WAITID(os.P_PID, ev.ident,
                                    os.WEXITED | os.WNOWAIT | os.WNOHANG)
            except ChildProcessError:  # schon gereapt / fremd: macOS meldet EV_ERROR
                return [_FakeKevent(ev.ident, KQ_FILTER_PROC, KQ_EV_ERROR, data=3)]
            if info is not None:
                return [_FakeKevent(ev.ident, KQ_FILTER_PROC, 0, KQ_NOTE_EXIT)]
            if time.monotonic() >= deadline:
                return []
            time.sleep(0.02)

    def close(self):
        pass


@pytest.fixture
def mac_os(monkeypatch):
    """Python < 3.13 unter macOS: kein os.waitid, dafuer select.kqueue."""
    import qa_gate
    monkeypatch.delattr(os, "waitid", raising=False)
    monkeypatch.setattr(select, "kqueue", _FakeKqueue, raising=False)
    monkeypatch.setattr(select, "kevent", _FakeKevent, raising=False)
    for name, value in (("KQ_FILTER_PROC", KQ_FILTER_PROC), ("KQ_NOTE_EXIT", KQ_NOTE_EXIT),
                        ("KQ_EV_ADD", KQ_EV_ADD), ("KQ_EV_ONESHOT", KQ_EV_ONESHOT)):
        monkeypatch.setattr(select, name, value, raising=False)
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(io.BytesIO()))
    _FakeKqueue.registered = []
    return qa_gate


@needs_waitid
def test_run_and_capture_gruen_ohne_waitid(mac_os, tmp_path):
    out = tmp_path / "out.txt"
    code, timed_out = mac_os.run_and_capture("echo '3 passed in 0.1s'", out, 20)
    assert (code, timed_out) == (0, False)
    assert "3 passed in 0.1s" in out.read_text()
    assert _FakeKqueue.registered, "kqueue-Rueckfall nicht benutzt"


@needs_waitid
def test_run_and_capture_rot_behaelt_exit_code_ohne_waitid(mac_os, tmp_path):
    """Kein Reapen im Rueckfall: proc.wait() muss den echten Exit-Code sehen."""
    code, timed_out = mac_os.run_and_capture("echo '5 passed'; exit 3", tmp_path / "o.txt", 20)
    assert (code, timed_out) == (3, False)


@needs_waitid
def test_timeout_beendet_gruppe_ohne_waitid(mac_os, tmp_path):
    pidfile = tmp_path / "child.pid"
    cmd = f"(trap '' TERM; exec sleep 30) & echo $! > {pidfile}; sleep 30"
    start = time.monotonic()
    code, timed_out = mac_os.run_and_capture(cmd, tmp_path / "o.txt", 1)
    assert timed_out and code != 0
    assert time.monotonic() - start < 15
    pid = int(pidfile.read_text().strip())
    deadline = time.monotonic() + 3
    alive = True
    while alive and time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
            time.sleep(0.1)
        except ProcessLookupError:
            alive = False
    if alive:
        os.kill(pid, 9)
    assert not alive, "Hintergrundkind lebt nach dem Timeout"


def test_leader_exited_ereignis_leer_fehler(monkeypatch):
    """Ereignis -> beendet; leere Antwort bis zur Frist -> laeuft; OSError -> beendet."""
    import qa_gate
    monkeypatch.delattr(os, "waitid", raising=False)
    answers = []

    class _Kq:
        def control(self, changelist, max_events, timeout=None):
            answer = answers.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return answer

        def close(self):
            pass

    monkeypatch.setattr(select, "kqueue", _Kq, raising=False)
    monkeypatch.setattr(select, "kevent", _FakeKevent, raising=False)
    for name, value in (("KQ_FILTER_PROC", KQ_FILTER_PROC), ("KQ_NOTE_EXIT", KQ_NOTE_EXIT),
                        ("KQ_EV_ADD", KQ_EV_ADD), ("KQ_EV_ONESHOT", KQ_EV_ONESHOT)):
        monkeypatch.setattr(select, name, value, raising=False)

    answers[:] = [[_FakeKevent(1)]]
    assert qa_gate._leader_exited(12345, 1) is True
    answers[:] = [[]] * 50
    start = time.monotonic()
    assert qa_gate._leader_exited(12345, 0.2) is False
    assert time.monotonic() - start < 2
    answers[:] = [ProcessLookupError(3, "No such process")]
    assert qa_gate._leader_exited(12345, 1) is True


def test_ohne_waitid_und_ohne_kqueue_klarer_fehler(monkeypatch):
    import qa_gate
    monkeypatch.delattr(os, "waitid", raising=False)
    monkeypatch.delattr(select, "kqueue", raising=False)
    with pytest.raises(RuntimeError, match="waitid"):
        qa_gate._leader_exited(12345, 0.1)


def test_linux_weg_unveraendert(monkeypatch):
    """Mit os.waitid wird kein kqueue angefasst."""
    if _REAL_WAITID is None:
        pytest.skip("kein os.waitid auf dieser Plattform")
    import qa_gate

    def _boom(*a, **k):
        raise AssertionError("kqueue trotz os.waitid benutzt")

    monkeypatch.setattr(select, "kqueue", _boom, raising=False)
    assert qa_gate._leader_exited(os.getpid() + 10_000_000, 0.1) is True  # fremde PID
