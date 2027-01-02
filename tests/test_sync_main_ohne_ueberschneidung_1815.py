"""#1815 — `sync-main` zieht trotz geaenderter Dateien nach, wenn der eingehende Stand sie
nicht beruehrt; bei Ueberschneidung bleibt alles wie es ist. Wegwerf-Repos mit echtem Git."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "core" / "hooks"))

from test_main_folder_sync_1069 import (  # noqa: E402,F401
    _g, _head, _origin_tip, _sync_main, env, repo,
)
from test_reste_nachziehen_1141 import _local, _prepare, _push, _reste  # noqa: E402

import main_folder_heal  # noqa: E402

V1 = {"x.txt": "x1\n", "bild ü.png": "alt\n"}


def _out(res) -> str:
    return res.stdout + res.stderr


def _unberuehrt(r, res, before) -> None:
    assert res.returncode == 1, _out(res)
    assert _head(r.main) == before
    assert _reste(r) == {}


@pytest.mark.parametrize("vorgemerkt", [False, True])
def test_ohne_ueberschneidung_wird_nachgezogen_und_aenderung_bleibt(repo, vorgemerkt):
    r = repo
    _prepare(r, V1, {"x.txt": "x2\n", "neu.txt": "neu\n"})
    bild = _local(r, "bild ü.png", "lokal\n")
    if vorgemerkt:
        _g(r.main, "add", "bild ü.png")
    status = _g(r.main, "status", "--porcelain", "--untracked-files=no")
    _g(r.main, "config", "merge.autoStash", "true")  # darf nie einen Stash anlegen
    res = _sync_main(r.wt)
    assert res.returncode == 0, _out(res)
    assert _head(r.main) == _origin_tip(r)
    assert (r.main / "x.txt").read_text() == "x2\n"
    assert (r.main / "neu.txt").read_text() == "neu\n"
    assert bild.read_text() == "lokal\n"
    assert _g(r.main, "status", "--porcelain", "--untracked-files=no") == status
    assert _reste(r) == {} and _g(r.main, "stash", "list").strip() == ""


def test_geloeschte_datei_ohne_ueberschneidung_bleibt_geloescht(repo):
    r = repo
    _prepare(r, V1, {"x.txt": "x2\n"})
    (r.main / "bild ü.png").unlink()
    res = _sync_main(r.wt)
    assert res.returncode == 0, _out(res)
    assert _head(r.main) == _origin_tip(r)
    assert not (r.main / "bild ü.png").exists()


def test_eine_ueberschneidung_unter_mehreren_haelt_alles_an(repo):
    r = repo
    _prepare(r, V1, {"x.txt": "x2\n"})
    bild, x = _local(r, "bild ü.png", "lokal\n"), _local(r, "x.txt", "eigen\n")
    before = _head(r.main)
    _unberuehrt(r, _sync_main(r.wt), before)
    assert bild.read_text() == "lokal\n" and x.read_text() == "eigen\n"


def test_nur_vorgemerkte_ueberschneidung_haelt_an(repo):
    """Index geaendert, Arbeitsdatei wieder wie HEAD: `diff HEAD` allein saehe das nicht."""
    r = repo
    _prepare(r, V1, {"x.txt": "x2\n"})
    _local(r, "x.txt", "eigen\n")
    _g(r.main, "add", "x.txt")
    _local(r, "x.txt", "x1\n")
    _g(r.main, "fetch", "-q")
    assert main_folder_heal.changes_overlap(r.main, "origin/main", 5) is True
    before = _head(r.main)
    _unberuehrt(r, _sync_main(r.wt), before)


def test_nicht_messbar_gilt_als_ueberschneidung(tmp_path):
    assert main_folder_heal.changes_overlap(tmp_path, "origin/main", 5) is True


@pytest.mark.parametrize("lokal, alt, neu, weg", [
    ("d/y.txt", {"x.txt": "x1\n"}, {"d": "jetzt Datei\n"}, None),
    ("d/y.txt", {"d/alt.txt": "a\n"}, {"d": "jetzt Datei\n"}, "d/alt.txt"),
    ("k", {"x.txt": "x1\n"}, {"k/innen.txt": "i\n"}, None),
])
def test_ordner_gegen_datei_gilt_als_ueberschneidung(repo, lokal, alt, neu, weg):
    """Git loeschte hier sonst die vorgemerkte neue Datei ohne Sicherung."""
    r = repo
    _prepare(r, alt, {"z.txt": "z\n"})
    if weg:
        _g(r.pusher, "rm", "-q", weg)
    _push(r, neu)
    eigen = r.main / lokal
    eigen.parent.mkdir(exist_ok=True)
    eigen.write_text("eigene Arbeit\n")
    _g(r.main, "add", lokal)
    before = _head(r.main)
    _unberuehrt(r, _sync_main(r.wt), before)
    assert eigen.read_text() == "eigene Arbeit\n"
