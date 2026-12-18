"""#1141 — Heilung der Reste: Tempo bei vielen Commits und abweichende .pyc.

Spec: docs/specs/fix-1141-heilung-tempo.md (AC-1 bis AC-5).

Wegwerf-Repos mit echtem Git unter tmp (Muster `tests/test_reste_nachziehen_1141.py`);
nichts laeuft gegen echte Rechner.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "core" / "hooks"))

from test_main_folder_sync_1069 import (  # noqa: E402,F401  (Fixtures und Helfer)
    _g, _head, _origin_tip, _sync_main, env, repo,
)
from test_reste_nachziehen_1141 import (  # noqa: E402
    _gitdir, _local, _prepare, _push, _reste, _snapshot, _sync,
)

import main_folder_heal  # noqa: E402

PYC = "__pycache__/mod.cpython-312.pyc"


def _final(i: int) -> bytes:
    return ("final %d zeile\n" % i).encode() * 700     # ~11 KB, kein Vielfaches von 4096


# --- AC-1 ---------------------------------------------------------------------

def test_heilt_bei_150_commits_schnell(repo):
    r = repo
    names = [f"datei{i}.md" for i in range(7)]
    _push(r, {n: b"alt\n" for n in names}, "v1")
    _g(r.main, "pull", "-q", "--ff-only")
    for n in range(149):
        for i, name in enumerate(names):
            (r.pusher / name).write_bytes(("zwischen %d %d\n" % (n, i)).encode() * 600)
        _g(r.pusher, "add", "--", *names)
        _g(r.pusher, "commit", "-q", "-m", f"c{n}")
    _push(r, {n: _final(i) for i, n in enumerate(names)}, "final")
    for i, name in enumerate(names):          # 6 abgeschnitten, 1 voll
        _local(r, name, _final(i)[:8192] if i else _final(i))
    _g(r.main, "fetch", "-q")
    before = _head(r.main)
    t0 = time.monotonic()
    reason, moved = main_folder_heal.heal_remnants(r.main, "origin/main", 8.0)
    dauer = time.monotonic() - t0
    assert reason is None, reason
    assert moved
    assert dauer < 3.0, f"Heilung dauerte {dauer:.1f}s"
    assert _head(r.main) == before   # Nachziehen selbst macht der Sync, nicht die Heilung


# --- AC-2 ---------------------------------------------------------------------

def test_merge_im_rueckstand_wird_erkannt(repo):
    r = repo
    mid, final = _final(1), _final(2)
    _push(r, {"a.txt": b"alt\n", "b.txt": b"b1\n"}, "v1")
    _g(r.main, "pull", "-q", "--ff-only")
    _g(r.pusher, "checkout", "-q", "-b", "side")
    (r.pusher / "b.txt").write_bytes(b"b2\n")
    _g(r.pusher, "commit", "-q", "-am", "side")
    _g(r.pusher, "checkout", "-q", "main")
    (r.pusher / "c.txt").write_bytes(b"c\n")
    _g(r.pusher, "add", "--", "c.txt")
    _g(r.pusher, "commit", "-q", "-m", "main")
    _g(r.pusher, "merge", "-q", "--no-ff", "--no-commit", "side")
    (r.pusher / "a.txt").write_bytes(mid)           # Fassung nur im Merge-Commit
    _g(r.pusher, "add", "--", "a.txt")
    _g(r.pusher, "commit", "-q", "-m", "merge")
    _push(r, {"a.txt": final, "b.txt": b"b3\n"}, "final")
    _local(r, "a.txt", mid[:8192])                  # Anfang der Mergefassung
    _local(r, "b.txt", b"b3\n")                     # voller Treffer
    res = _sync(r)
    assert res.status != "nicht_nachgezogen", res.reason
    assert _head(r.main) == _origin_tip(r)
    assert _reste(r).get("a.txt") == mid[:8192]


# --- AC-3 ---------------------------------------------------------------------

def test_abweichende_pyc_wird_gesichert(repo):
    r = repo
    (r.pusher / "__pycache__").mkdir(exist_ok=True)
    (r.pusher / PYC).write_bytes(b"\x00pyc eingehend\n")
    _g(r.pusher, "add", "-f", "--", PYC)
    _g(r.pusher, "commit", "-q", "-m", "pyc")
    _g(r.pusher, "push", "-q", "origin", "main")
    (r.main / "__pycache__").mkdir(exist_ok=True)
    (r.main / PYC).write_bytes(b"\x00pyc lokal anders\n")
    res = _sync_main(r.main)
    assert res.returncode == 0, res.stdout + res.stderr
    assert _head(r.main) == _origin_tip(r)
    assert _reste(r).get(PYC) == b"\x00pyc lokal anders\n"
    assert (r.main / PYC).read_bytes() == b"\x00pyc eingehend\n"


# --- AC-4 ---------------------------------------------------------------------

def test_andere_abweichende_datei_blockiert(repo):
    r = repo
    _push(r, {"neu.txt": "eingehend\n"}, "neu")
    _g(r.main, "fetch", "-q")
    _local(r, "neu.txt", "lokal anders\n")
    before, snap = _head(r.main), _snapshot(r)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert "neu.txt" in res.reason
    assert _head(r.main) == before and _snapshot(r) == snap
    assert _reste(r) == {}


# --- AC-5 ---------------------------------------------------------------------

def test_fehler_blockiert_wie_bisher(repo, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("kaputt")

    monkeypatch.setattr(main_folder_heal, "_run", boom)
    r = repo
    _prepare(r, {"kurz.txt": "alt\n"}, {"kurz.txt": "neu\n"})
    _local(r, "kurz.txt", "neu\n")
    before, snap = _head(r.main), _snapshot(r)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert _head(r.main) == before and _snapshot(r) == snap
    assert _reste(r) == {}
