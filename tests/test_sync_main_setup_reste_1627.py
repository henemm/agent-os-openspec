"""#1627 — `sync-main` sichert versionierte Setup-Reste unter .claude/ als Patch (nie loeschen).

Spec: docs/specs/fast/sync-main-setup-reste-1627.md (AC-1 bis AC-4).
Wegwerf-Repos mit echtem Git, Muster wie tests/test_reste_nachziehen_1141.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "core" / "hooks"))

from test_main_folder_sync_1069 import (  # noqa: E402,F401
    _g, _head, _origin_tip, _sync_main, env, repo,
)
from test_reste_nachziehen_1141 import _gitdir, _local, _prepare, _reste, _snapshot  # noqa: E402

import session_banner  # noqa: E402

V1 = {".claude/settings.json": "{\"v\": 1}\n", ".claude/hooks/alt.py": "alt\n",
      ".claude/framework_version.json": "1\n", "code.py": "c1\n"}
V2 = {".claude/settings.json": "{\"v\": 2}\n", ".claude/framework_version.json": "2\n",
      "code.py": "c2\n"}


def _setup_reste(r) -> None:
    _prepare(r, V1, V2)
    _local(r, ".claude/settings.json", "{\"v\": \"februar\"}\n")
    (r.main / ".claude/hooks/alt.py").unlink()                 # gelöschte Alt-Datei
    _local(r, ".claude/framework_version.json", "feb\n")


def _patch(r) -> str:
    return _reste(r).get("setup-reste.patch", b"").decode()


def test_ac1_setup_reste_werden_als_patch_gesichert_und_nachgezogen(repo):
    r = repo
    _setup_reste(r)
    res = _sync_main(r.wt)
    out = res.stdout + res.stderr
    assert res.returncode == 0, out
    assert _head(r.main) == _origin_tip(r)
    assert (r.main / ".claude/settings.json").read_text() == "{\"v\": 2}\n"
    patch = _patch(r)
    assert "februar" in patch and "feb" in patch and "alt.py" in patch
    assert "setup-reste.patch" in out and "settings.json" in out


def test_ac2_aenderung_ausserhalb_claude_bricht_ab(repo):
    r = repo
    _setup_reste(r)
    _local(r, "code.py", "lokal anders\n")
    before, snap = _head(r.main), _snapshot(r)
    res = _sync_main(r.wt)
    assert res.returncode == 1
    assert _head(r.main) == before
    assert _snapshot(r) == snap
    assert (r.main / ".claude/settings.json").read_text() == "{\"v\": \"februar\"}\n"
    assert not (r.main / ".claude/hooks/alt.py").exists()
    assert _patch(r) == ""
    assert "code.py" in res.stdout + res.stderr


def test_ac3_scheitert_der_merge_wird_zurueckgespielt(repo, monkeypatch):
    r = repo
    _setup_reste(r)
    monkeypatch.setattr(session_banner, "_ff_merge", lambda *a, **k: "fehler")
    res = session_banner.sync_folder(r.main, save_setup=True)
    assert res.status == "nicht_nachgezogen"
    assert (r.main / ".claude/settings.json").read_text() == "{\"v\": \"februar\"}\n"
    assert (r.main / ".claude/framework_version.json").read_text() == "feb\n"
    assert not (r.main / ".claude/hooks/alt.py").exists()
    assert "alt.py" in _patch(r)  # der Patch bleibt liegen


def test_ac4_ohne_sync_main_aendert_sich_nichts(repo):
    r = repo
    _setup_reste(r)
    before, snap = _head(r.main), _snapshot(r)
    res = session_banner.sync_folder(r.main)
    assert res.status == "nicht_nachgezogen"
    assert _head(r.main) == before and _snapshot(r) == snap
    assert not (_gitdir(r) / "agentos-reste").exists() or _reste(r) == {}
