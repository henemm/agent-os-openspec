"""#1550 — `sync-main` holt einen Hauptordner von einem ausgelieferten Zweig mit Resten zurueck.

Spec: docs/specs/fast/sync-main-zweig-1550.md (AC-1, AC-2, AC-3, AC-5).
Wegwerf-Repos mit echtem Git, Muster wie tests/test_reste_nachziehen_1141.py.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "core" / "hooks"))

from test_main_folder_sync_1069 import (  # noqa: E402,F401
    GUARD, _g, _head, _hook_env, _origin_tip, _sync_main, env, repo,
)
from test_reste_nachziehen_1141 import _local, _prepare, _push, _reste, _snapshot  # noqa: E402

import session_banner  # noqa: E402

PYC = "__pycache__/mod.cpython-312.pyc"


def _auf_zweig(r, v1: dict, v2: dict) -> None:
    """Hauptordner steht auf Zweig `feat` (= alter Stand von main); origin/main ist weiter."""
    _push(r, {**v1, PYC: b"pyc-alt"}, "v1")
    _g(r.main, "pull", "-q", "--ff-only")
    _g(r.main, "checkout", "-q", "-b", "feat")
    _g(r.main, "push", "-q", "-u", "origin", "feat")  # ausgeliefert, Zweig mit Upstream
    _push(r, v2, "v2")


# sync-main laeuft aus einem Worktree (im Hauptordner sperrt der Worktree-Zwang Bash, #1034)


def _branch(r) -> str:
    return _g(r.main, "rev-parse", "--abbrev-ref", "HEAD").strip()


def _out(res) -> str:
    return res.stdout + res.stderr


def test_ac1_ausgelieferter_zweig_mit_resten_landet_sauber_auf_main(repo):
    r = repo
    _auf_zweig(r, {"x.txt": "x1\n"}, {"x.txt": "x2\n", "neu.md": "neu\n"})
    _local(r, "x.txt", "x2\n")                 # versionierter Rest, gleich origin
    (r.main / "neu.md").write_text("neu\n")    # unversionierter Rest am Zielpfad
    (r.main / PYC).write_bytes(b"pyc-lokal")   # getrackte .pyc geaendert
    res = _sync_main(r.wt)
    assert res.returncode == 0, _out(res)
    assert _branch(r) == "main"
    assert _head(r.main) == _origin_tip(r)
    rest = [z for z in _g(r.main, "status", "--porcelain").splitlines()
            if not z.endswith(".claude/")]  # .claude/ = Worktree der Fixture
    assert rest == []
    reste = _reste(r)
    assert reste.get("x.txt") == b"x2\n"
    assert reste.get("neu.md") == b"neu\n"
    assert "agentos-reste" in _out(res) and "feat" in _out(res)


def test_ac2_abweichende_datei_laesst_alles_unveraendert(repo):
    r = repo
    _auf_zweig(r, {"x.txt": "x1\n"}, {"x.txt": "x2\n"})
    _local(r, "x.txt", "lokal anders\n")
    before, snap = _head(r.main), _snapshot(r)
    res = _sync_main(r.wt)
    assert _branch(r) == "feat" and _head(r.main) == before
    assert _snapshot(r) == snap
    assert _reste(r) == {}
    assert "x.txt" in _out(res)


def test_ac3_zweig_mit_eigenem_commit_bleibt_unveraendert(repo):
    r = repo
    _auf_zweig(r, {"x.txt": "x1\n"}, {"y.txt": "y\n"})
    (r.main / "eigen.txt").write_text("eigen\n")
    _g(r.main, "add", "eigen.txt")
    _g(r.main, "commit", "-q", "-m", "eigener commit")
    before = _head(r.main)
    res = _sync_main(r.wt)
    assert _branch(r) == "feat" and _head(r.main) == before
    assert _reste(r) == {}
    assert _out(res).strip() != ""


def test_ac5_automatisches_nachziehen_wechselt_den_zweig_nicht(repo):
    r = repo
    _auf_zweig(r, {"x.txt": "x1\n"}, {"x.txt": "x2\n"})
    before = _head(r.main)
    res = session_banner.sync_folder(r.main, default_branch_only=True)
    assert res.status == "nicht_nachgezogen"
    assert _branch(r) == "feat" and _head(r.main) == before


def _sync_main_opt(cwd) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(GUARD), "sync-main", "--abweichende-sichern"],
                          cwd=str(cwd), env=_hook_env(cwd), stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=60)


def test_ac6_option_sichert_abweichende_datei_und_nennt_sie(repo):
    r = repo
    _auf_zweig(r, {"x.txt": "x1\n"}, {"x.txt": "x2\n"})
    _local(r, "x.txt", "lokal anders\n")
    res = _sync_main_opt(r.wt)
    assert res.returncode == 0, _out(res)
    assert _branch(r) == "main" and _head(r.main) == _origin_tip(r)
    assert _reste(r).get("x.txt") == b"lokal anders\n"
    assert "x.txt" in _out(res) and "agentos-reste" in _out(res)
    rest = [z for z in _g(r.main, "status", "--porcelain").splitlines()
            if not z.endswith(".claude/")]
    assert rest == []


def test_ac7_option_wirkt_nicht_bei_zweig_mit_eigenem_commit(repo):
    r = repo
    _auf_zweig(r, {"x.txt": "x1\n"}, {"y.txt": "y\n"})
    (r.main / "eigen.txt").write_text("eigen\n")
    _g(r.main, "add", "eigen.txt")
    _g(r.main, "commit", "-q", "-m", "eigener commit")
    _local(r, "x.txt", "lokal anders\n")
    before = _head(r.main)
    res = _sync_main_opt(r.wt)
    assert _branch(r) == "feat" and _head(r.main) == before
    assert _reste(r) == {}
    assert (r.main / "x.txt").read_text() == "lokal anders\n"
    assert _out(res).strip() != ""


# --- #1559: abweichende NICHT versionierte Dateien mit der Option sichern ---------------

def _sauber(r) -> bool:
    rest = [z for z in _g(r.main, "status", "--porcelain").splitlines()
            if not z.endswith(".claude/")]
    return rest == []


def test_1559_ac1_option_sichert_abweichende_unversionierte_datei(repo):
    r = repo
    _auf_zweig(r, {"x.txt": "x1\n"}, {"x.txt": "x2\n", "neu.md": "neu in main\n"})
    (r.main / "neu.md").write_text("lokal anders\n")  # unversioniert, in main anders
    res = _sync_main_opt(r.wt)
    assert res.returncode == 0, _out(res)
    assert _branch(r) == "main" and _head(r.main) == _origin_tip(r)
    assert (r.main / "neu.md").read_text() == "neu in main\n"
    assert _reste(r).get("neu.md") == b"lokal anders\n"
    assert "neu.md" in _out(res) and "agentos-reste" in _out(res)
    assert _sauber(r)


def test_1559_ac2_ohne_option_bleibt_alles_unveraendert(repo):
    r = repo
    _auf_zweig(r, {"x.txt": "x1\n"}, {"x.txt": "x2\n", "neu.md": "neu in main\n"})
    (r.main / "neu.md").write_text("lokal anders\n")
    before, snap = _head(r.main), _snapshot(r)
    res = _sync_main(r.wt)
    assert _branch(r) == "feat" and _head(r.main) == before
    assert _snapshot(r) == snap and _reste(r) == {}
    assert (r.main / "neu.md").read_text() == "lokal anders\n"
    assert "neu.md" in _out(res)


def test_1559_ac3_option_wirkt_nicht_bei_zweig_mit_eigenem_commit(repo):
    r = repo
    _auf_zweig(r, {"x.txt": "x1\n"}, {"neu.md": "neu in main\n"})
    (r.main / "eigen.txt").write_text("eigen\n")
    _g(r.main, "add", "eigen.txt")
    _g(r.main, "commit", "-q", "-m", "eigener commit")
    (r.main / "neu.md").write_text("lokal anders\n")
    before = _head(r.main)
    res = _sync_main_opt(r.wt)
    assert _branch(r) == "feat" and _head(r.main) == before
    assert _reste(r) == {}
    assert (r.main / "neu.md").read_text() == "lokal anders\n"
    assert _out(res).strip() != ""


def test_1559_ac4_versionierte_und_unversionierte_abweichende_zugleich(repo):
    r = repo
    _auf_zweig(r, {"x.txt": "x1\n"}, {"x.txt": "x2\n", "neu.md": "neu in main\n"})
    _local(r, "x.txt", "lokal anders\n")
    (r.main / "neu.md").write_text("lokal anders\n")
    res = _sync_main_opt(r.wt)
    assert res.returncode == 0, _out(res)
    assert _branch(r) == "main" and _head(r.main) == _origin_tip(r)
    reste = _reste(r)
    assert reste.get("x.txt") == b"lokal anders\n"
    assert reste.get("neu.md") == b"lokal anders\n"
    assert "x.txt" in _out(res) and "neu.md" in _out(res)
    assert _sauber(r)


# --- #1815: Zweig mit anderem Verlauf, dessen Stand aber auf origin liegt ---------------

def _gepushter_eigener_commit(r) -> str:
    _auf_zweig(r, {"x.txt": "x1\n", "y.txt": "y1\n"}, {"x.txt": "x2\n", "neu.md": "neu\n"})
    (r.main / "eigen.txt").write_text("eigen\n")
    _g(r.main, "add", "eigen.txt")
    _g(r.main, "commit", "-q", "-m", "ueber anderen Zweig ausgeliefert")
    _g(r.main, "push", "-q", "origin", "feat")
    return _head(r.main)


def test_1815_option_verlaesst_gepushten_zweig_und_sichert_geaendertes(repo):
    r = repo
    spitze = _gepushter_eigener_commit(r)
    _local(r, "x.txt", "lokal anders\n")
    _local(r, "y.txt", "y lokal\n")  # vom eingehenden Stand nicht beruehrt
    res = _sync_main_opt(r.wt)
    assert res.returncode == 0, _out(res)
    assert _branch(r) == "main" and _head(r.main) == _origin_tip(r)
    assert _sauber(r) and not (r.main / "eigen.txt").exists()
    reste = _reste(r)
    assert reste.get("x.txt") == b"lokal anders\n" and reste.get("y.txt") == b"y lokal\n"
    assert _g(r.main, "rev-parse", "refs/heads/feat").strip() == spitze  # Zweig bleibt


def test_1815_ohne_option_bleibt_gepushter_zweig_und_wird_erklaert(repo):
    r = repo
    spitze = _gepushter_eigener_commit(r)
    _local(r, "x.txt", "lokal anders\n")
    res = _sync_main(r.wt)
    assert res.returncode == 1
    assert _branch(r) == "feat" and _head(r.main) == spitze and _reste(r) == {}
    assert "--abweichende-sichern" in _out(res)


def test_1815_option_wirkt_nicht_wenn_ein_commit_nur_lokal_ist(repo):
    r = repo
    _gepushter_eigener_commit(r)
    (r.main / "eigen.txt").write_text("nur lokal\n")
    _g(r.main, "commit", "-q", "-am", "nur lokal")
    before = _head(r.main)
    res = _sync_main_opt(r.wt)
    assert res.returncode == 1
    assert _branch(r) == "feat" and _head(r.main) == before and _reste(r) == {}
