"""#1121 (Schritt 1) — Hauptordner-Nachziehen scheitert nicht mehr an inhaltsgleichen
unversionierten Dateien.

Spec: docs/specs/fix-1121-hauptordner-reste.md (AC-1 bis AC-13).

Wie in `tests/test_main_folder_sync_1069.py`: Wegwerf-Repos mit echtem Git (Bare-origin,
Hauptordner als Klon, pusher-Klon, echter Worktree), isolierte Git-Umgebung. Die
Hilfsfunktionen und Fixtures (`env`, `repo`) kommen von dort.
"""
from __future__ import annotations

import importlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "core" / "hooks"))

from test_main_folder_sync_1069 import (  # noqa: E402,F401  (Fixtures und Helfer)
    _g, _head, _make_repo, _note, _origin_tip, _post_bash, _push_main_event,
    _sync_main, env, repo,
)

import session_banner  # noqa: E402


# --- Hilfen -------------------------------------------------------------------

def _push_files(r, files: dict, msg="add files", mode_exec=()) -> None:
    """Neuer Commit auf origin/main mit den Dateien (Pfad -> Bytes oder str)."""
    for rel, data in files.items():
        p = r.pusher / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data if isinstance(data, bytes) else data.encode())
        if rel in mode_exec:
            p.chmod(0o755)
        _g(r.pusher, "add", "--", rel)
    _g(r.pusher, "commit", "-q", "-m", msg)
    _g(r.pusher, "push", "-q", "origin", "main")


def _local(r, rel: str, data) -> Path:
    p = r.main / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data if isinstance(data, bytes) else data.encode())
    return p


def _exclude(r, pattern: str) -> None:
    info = Path(_g(r.main, "rev-parse", "--absolute-git-dir")) / "info"
    info.mkdir(exist_ok=True)
    with open(info / "exclude", "a") as f:
        f.write(pattern + "\n")


def _gitdir(r) -> Path:
    return Path(_g(r.main, "rev-parse", "--absolute-git-dir"))


def _reste(r) -> dict:
    """Pfad (relativ zum Zeitstempel-Ordner) -> Bytes aller verschobenen Dateien."""
    base = _gitdir(r) / "agentos-reste"
    out = {}
    if base.is_dir():
        for stamp in base.iterdir():
            for f in stamp.rglob("*"):
                if f.is_file():
                    out[str(f.relative_to(stamp))] = f.read_bytes()
    return out


def _sync(r, **kw):
    return session_banner.sync_folder(r.main, **kw)


# --- AC-1, AC-2 ---------------------------------------------------------------

def test_gleiche_unversionierte_werden_nachgezogen(repo):
    r = repo
    _push_files(r, {"c.txt": "c\n", "d/e.txt": b"e\x00bin\n"})
    _local(r, "c.txt", "c\n")
    _local(r, "d/e.txt", b"e\x00bin\n")
    before = _head(r.main)
    res = _sync_main(r.main)
    assert res.returncode == 0, res.stdout + res.stderr
    assert _head(r.main) == _origin_tip(r) != before
    reste = _reste(r)
    assert reste.get("c.txt") == b"c\n"
    assert reste.get("d/e.txt") == b"e\x00bin\n"
    # nachgezogene Dateien liegen jetzt versioniert am Platz
    assert (r.main / "c.txt").read_text() == "c\n"


def test_gleiche_ignorierte_werden_nachgezogen(repo):
    r = repo
    _exclude(r, "*.log")
    _push_files(r, {"x.log": "log\n"})
    _local(r, "x.log", "log\n")
    res = _sync(r)
    assert res.status == "nachgezogen", res.reason
    assert _head(r.main) == _origin_tip(r)
    assert _reste(r).get("x.log") == b"log\n"


# --- AC-3, AC-4 ---------------------------------------------------------------

def test_eine_abweichende_haelt_alles_an(repo):
    r = repo
    _push_files(r, {"x.txt": "x\n", "y.txt": "y\n"})
    _local(r, "x.txt", "x\n")
    _local(r, "y.txt", "lokal anders\n")
    before = _head(r.main)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert _head(r.main) == before
    assert (r.main / "x.txt").read_text() == "x\n"
    assert (r.main / "y.txt").read_text() == "lokal anders\n"
    assert "y.txt" in res.reason and "x.txt" not in res.reason
    assert "nicht versionierte" in res.reason
    assert _reste(r) == {}


def test_mehr_als_fuenf_pfade_gekuerzt(repo):
    r = repo
    names = [f"f{i}.txt" for i in range(7)]
    _push_files(r, {n: "neu\n" for n in names})
    for n in names:
        _local(r, n, "anders\n")
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert len(re.findall(r"f\d\.txt", res.reason)) == 5
    assert "und 2 weitere" in res.reason


# --- AC-5 ---------------------------------------------------------------------

def test_ignorierte_abweichende_nicht_ueberschrieben(repo):
    r = repo
    _exclude(r, "*.log")
    _push_files(r, {"i.log": "upstream\n"})
    _local(r, "i.log", "lokal\n")
    before = _head(r.main)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert (r.main / "i.log").read_text() == "lokal\n"
    assert "i.log" in res.reason
    assert _head(r.main) == before


def test_ff_merge_allein_ueberschreibt_ignorierte_nicht(repo):
    r = repo
    _exclude(r, "*.log")
    _push_files(r, {"i.log": "upstream\n"})
    _g(r.main, "fetch", "-q")
    _local(r, "i.log", "lokal\n")
    before = _head(r.main)
    session_banner._ff_merge(r.main, "origin/main", 10)
    assert (r.main / "i.log").read_text() == "lokal\n"
    assert _head(r.main) == before


# --- AC-6 ---------------------------------------------------------------------

@pytest.mark.parametrize("fall", ["ausfuehrbit", "symlink", "verzeichnis", "elternpfad"])
def test_abweichende_arten_gelten_als_abweichend(repo, fall):
    r = repo
    if fall == "elternpfad":
        _push_files(r, {"dir/z.txt": "z\n"})
        _local(r, "dir", "ich bin eine Datei\n")
        ziel, name = r.main / "dir", "z.txt"
    else:
        _push_files(r, {"p.txt": "p\n"})
        ziel, name = r.main / "p.txt", "p.txt"
        if fall == "ausfuehrbit":
            _local(r, "p.txt", "p\n").chmod(0o755)
        elif fall == "symlink":
            (r.main / "echt.txt").write_text("p\n")
            ziel.symlink_to("echt.txt")
        else:
            _local(r, "p.txt/inner.txt", "i\n")
    before = _head(r.main)
    res = _sync(r)
    assert res.status == "nicht_nachgezogen"
    assert _head(r.main) == before
    assert name in res.reason
    assert _reste(r) == {}
    assert ziel.is_symlink() or ziel.exists()
    if fall == "symlink":
        assert ziel.is_symlink()
    if fall == "verzeichnis":
        assert (ziel / "inner.txt").read_text() == "i\n"
    if fall == "ausfuehrbit":
        assert os.access(ziel, os.X_OK)


# --- AC-7 ---------------------------------------------------------------------

def test_merge_scheitert_dateien_zurueck(repo):
    r = repo
    _push_files(r, {"c.txt": "c\n", "d/e.txt": "e\n"})
    _local(r, "c.txt", "c\n")
    _local(r, "d/e.txt", "e\n")
    before = _head(r.main)
    lock = _gitdir(r) / "index.lock"
    lock.write_text("")  # Git kann den Merge nicht ausfuehren
    try:
        res = _sync(r)
    finally:
        lock.unlink(missing_ok=True)
    assert res.status == "nicht_nachgezogen"
    assert _head(r.main) == before
    assert (r.main / "c.txt").read_text() == "c\n"
    assert (r.main / "d" / "e.txt").read_text() == "e\n"
    assert _reste(r) == {}  # nichts bleibt verschoben liegen
    # Positivkontrolle: der Merge wurde nach dem Verschieben wirklich versucht
    assert (_gitdir(r) / "agentos-nachziehen.log").is_file()


# --- AC-8 ---------------------------------------------------------------------

def test_langsamer_merge_laeuft_zu_ende(repo, monkeypatch):
    r = repo
    _push_files(r, {"b2.txt": "b2\n"})
    hook = _gitdir(r) / "hooks" / "post-merge"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nsleep 2\n")
    hook.chmod(0o755)
    monkeypatch.setattr(session_banner, "_MERGE_TIMEOUT_S", 0.3)
    res = _sync(r)
    assert res.status == "laeuft_noch", (res.status, res.reason)
    guard = importlib.import_module("session_singleton_guard")
    code, msg = guard._sync_main_message(res)
    assert code == 1
    assert "nichts geaendert" not in msg
    assert "im Hintergrund" in msg
    end = time.monotonic() + 15
    while time.monotonic() < end and _head(r.main) != _origin_tip(r):
        time.sleep(0.2)
    assert _head(r.main) == _origin_tip(r), "Merge wurde abgebrochen statt zu Ende zu laufen"


# --- AC-9 ---------------------------------------------------------------------

def test_gescheiterter_merge_wird_protokolliert(repo):
    r = repo
    _push_files(r, {"b3.txt": "b3\n"})
    lock = _gitdir(r) / "index.lock"
    lock.write_text("")
    try:
        res = _sync(r)
    finally:
        lock.unlink(missing_ok=True)
    assert res.status == "nicht_nachgezogen"
    log = _gitdir(r) / "agentos-nachziehen.log"
    assert log.is_file(), "kein Merge-Protokoll"
    text = log.read_text()
    assert "exit=" in text
    assert "index.lock" in text  # Git-Meldung
    assert str(log) in res.reason or "agentos-nachziehen.log" in res.reason


# --- AC-10 --------------------------------------------------------------------

def test_fehler_im_heilmodul_verliert_nichts(repo, monkeypatch):
    r = repo
    heal = importlib.import_module("main_folder_heal")

    def boom(*a, **k):
        raise RuntimeError("kaputt")

    monkeypatch.setattr(heal, "heal_untracked", boom)
    _push_files(r, {"c.txt": "c\n"})
    _local(r, "c.txt", "c\n")
    before = _head(r.main)
    res = _sync(r)
    assert res.status != "nicht_messbar", res.reason  # keine Ausnahme nach aussen
    assert (r.main / "c.txt").read_text() == "c\n"
    assert _head(r.main) == before  # Git verweigert den Merge selbst


# --- AC-11 --------------------------------------------------------------------

def test_unbeteiligte_dateien_bleiben(repo):
    r = repo
    _push_files(r, {"c.txt": "c\n"})
    _local(r, "c.txt", "c\n")
    _local(r, "notizen.txt", "meine\n")
    _local(r, "sub/leer.txt", "leer\n")
    res = _sync(r)
    assert res.status == "nachgezogen", res.reason
    assert (r.main / "notizen.txt").read_text() == "meine\n"
    assert (r.main / "sub" / "leer.txt").read_text() == "leer\n"
    assert set(_reste(r)) == {"c.txt"}


# --- AC-12 --------------------------------------------------------------------

def test_gross_kleinschreibung_und_sonderpfade(repo):
    r = repo
    _push_files(r, {"Case.txt": "case\n"})
    assert _sync(r).status == "nachgezogen"
    _g(r.pusher, "pull", "-q")
    _g(r.pusher, "mv", "Case.txt", "tmp.txt")
    _g(r.pusher, "mv", "tmp.txt", "case.txt")
    sonder = "Sonder Ordner/ä ö[1]*.txt"
    p = r.pusher / sonder
    p.parent.mkdir(parents=True)
    p.write_text("sonder\n")
    _g(r.pusher, "add", "-A")
    _g(r.pusher, "commit", "-q", "-m", "rename und sonderpfad")
    _g(r.pusher, "push", "-q", "origin", "main")
    _local(r, sonder, "sonder\n")
    res = _sync(r)
    assert res.status == "nachgezogen", res.reason
    assert _head(r.main) == _origin_tip(r)
    reste = _reste(r)
    assert reste.get(sonder) == b"sonder\n"
    assert not [k for k in reste if k.lower() == "case.txt"]


# --- AC-13 --------------------------------------------------------------------

def test_hinweis_nach_push_und_banner_nennt_pfade(repo, monkeypatch):
    r = repo
    ev = _push_main_event(r, "x.txt")
    _local(r, "x.txt", "lokal anders\n")
    note = _note(_post_bash(r.wt, {"cwd": str(r.wt), **ev}))
    assert "x.txt" in note, note
    # Banner beim Start im Hauptordner
    _g(r.pusher, "pull", "-q")
    (r.pusher / "y.txt").write_text("y\n")
    _g(r.pusher, "add", "y.txt")
    _g(r.pusher, "commit", "-q", "-m", "y")
    _g(r.pusher, "push", "-q", "origin", "main")
    (r.main / "x.txt").unlink()
    _local(r, "y.txt", "lokal anders\n")
    monkeypatch.chdir(r.main)
    lines, notes = session_banner.main_folder_sync(r.main)
    assert any("y.txt" in n for n in notes), (lines, notes)
