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

import pytest  # noqa: E402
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


# --- #1815: Befunde der Gegenpruefung ----------------------------------------------------

def _hook(r, name: str, text: str) -> None:
    p = Path(_g(r.main, "rev-parse", "--absolute-git-dir").strip()) / "hooks" / name
    p.parent.mkdir(exist_ok=True)
    p.write_text("#!/bin/sh\n" + text)
    p.chmod(0o755)


@pytest.mark.parametrize("eigener_commit", [False, True])
def test_1815_ignorierte_datei_wird_beim_wechsel_nicht_ueberschrieben(repo, eigener_commit):
    """Der lokale Standardzweig kennt local.cfg noch, der Zweig ignoriert sie schon."""
    r = repo
    _push(r, {"local.cfg": "alt\n"}, "v1")
    _g(r.main, "pull", "-q", "--ff-only")
    _g(r.main, "checkout", "-q", "-b", "feat")
    _g(r.main, "rm", "-q", "local.cfg")
    (r.main / ".gitignore").write_text("local.cfg\n")
    _g(r.main, "add", ".gitignore")
    _g(r.main, "commit", "-q", "-m", "ignorieren")
    _g(r.main, "push", "-q", "-u", "origin", "feat")
    if not eigener_commit:
        _g(r.main, "push", "-q", "origin", "feat:main")
    (r.main / "local.cfg").write_text("MEIN WERT\n")
    res = _sync_main_opt(r.wt)
    inhalt = [b for b in [*_reste(r).values()] if b == b"MEIN WERT\n"]
    da = r.main / "local.cfg"
    assert inhalt or (da.exists() and da.read_text() == "MEIN WERT\n"), _out(res)


def test_1815_abgewichener_standardzweig_aendert_nichts(repo):
    r = repo
    _push(r, {"x.txt": "x1\n"}, "v1")
    _g(r.main, "pull", "-q", "--ff-only")
    _g(r.main, "branch", "feat")
    (r.main / "lokal.txt").write_text("nur lokal\n")
    _g(r.main, "add", "lokal.txt")
    _g(r.main, "commit", "-q", "-m", "nur lokal")
    _g(r.main, "checkout", "-q", "feat")
    _push(r, {"x.txt": "x2\n"}, "v2")
    _local(r, "x.txt", "lokal anders\n")
    res = _sync_main_opt(r.wt)
    assert res.returncode == 1 and "nichts geaendert" in _out(res)
    assert _branch(r) == "feat" and _reste(r) == {}
    assert (r.main / "x.txt").read_text() == "lokal anders\n"


def _merge_scheitert(monkeypatch) -> None:
    monkeypatch.setattr(session_banner, "_ff_merge", lambda *a, **k: "fehler")


def _kern(r):
    return session_banner.sync_folder(r.main, default_branch_only=True, leave_branch=True,
                                      save_differing=True, untouched_ok=True)


def test_1815_scheitert_das_nachziehen_ist_alles_wie_vorher(repo, monkeypatch):
    r = repo
    spitze = _gepushter_eigener_commit(r)
    _local(r, "x.txt", "lokal anders\n")
    (r.main / "y.txt").unlink()
    (r.main / "neu.md").write_text("meins\n")
    vorher = _g(r.main, "status", "--porcelain")
    _merge_scheitert(monkeypatch)
    res = _kern(r)
    assert res.status == "nicht_nachgezogen" and res.switched_from is None
    assert res.left_over == ""
    assert _branch(r) == "feat" and _head(r.main) == spitze
    assert _g(r.main, "status", "--porcelain") == vorher and _reste(r) == {}
    assert (r.main / "x.txt").read_text() == "lokal anders\n"
    assert (r.main / "neu.md").read_text() == "meins\n"


def test_1815_scheitert_auch_das_zurueckwechseln_sagt_die_meldung_es(repo, monkeypatch):
    import session_singleton_guard as guard
    r = repo
    _gepushter_eigener_commit(r)
    _local(r, "x.txt", "lokal anders\n")
    _merge_scheitert(monkeypatch)
    echt = session_banner._switch
    monkeypatch.setattr(session_banner, "_switch",
                        lambda f, b, t: echt(f, b, t) if b == "main" else "fehler")
    res = _kern(r)
    code, msg = guard._sync_main_message(res)
    assert code == 1 and _branch(r) == "main"
    assert "nichts geaendert" not in msg and "agentos-reste" in msg and "x.txt" in msg
    assert _reste(r).get("x.txt") == b"lokal anders\n"


def test_1815_geloeschte_datei_bleibt_bei_abbruch_geloescht(repo):
    r = repo
    _gepushter_eigener_commit(r)
    _g(r.main, "worktree", "add", "-q", str(r.main.parent / "wt-main"), "main")
    (r.main / "y.txt").unlink()
    _local(r, "x.txt", "lokal anders\n")
    vorher = _g(r.main, "status", "--porcelain")
    res = _sync_main_opt(r.wt)
    assert res.returncode == 1 and _branch(r) == "feat"
    assert _g(r.main, "status", "--porcelain") == vorher and _reste(r) == {}


def test_1815_geloeschte_datei_wird_genannt(repo):
    r = repo
    _gepushter_eigener_commit(r)
    (r.main / "y.txt").unlink()
    res = _sync_main_opt(r.wt)
    assert res.returncode == 0 and _sauber(r)
    assert "y.txt (war gelöscht)" in _out(res)


def test_1815_scheiternder_hook_nach_dem_wechsel_zaehlt_nicht(repo):
    r = repo
    _gepushter_eigener_commit(r)
    _local(r, "x.txt", "lokal anders\n")
    _hook(r, "post-checkout", "[ \"$3\" = 0 ]\n")  # nur beim Zweigwechsel
    res = _sync_main_opt(r.wt)
    assert res.returncode == 0, _out(res)
    assert _branch(r) == "main" and _head(r.main) == _origin_tip(r)
    assert _reste(r).get("x.txt") == b"lokal anders\n"


@pytest.mark.parametrize("symlink", [False, True])
def test_1815_ordner_durch_datei_oder_symlink_ersetzt_blockiert(repo, symlink):
    r = repo
    _auf_zweig(r, {"d/q": "q\n", "x.txt": "x1\n"}, {"x.txt": "x2\n"})
    (r.main / "d" / "q").unlink()
    (r.main / "d").rmdir()
    extern = r.main.parent / "extern"
    extern.mkdir()
    (extern / "q").write_text("WERTVOLL\n")
    if symlink:
        (r.main / "d").symlink_to(extern)
    else:
        (r.main / "d").write_text("WERTVOLL\n")
    res = _sync_main_opt(r.wt)
    assert res.returncode == 1 and "nichts geaendert" in _out(res) and "d/q" in _out(res)
    assert (r.main / "d").is_symlink() == symlink
    assert ((r.main / "d" / "q") if symlink else (r.main / "d")).read_text() == "WERTVOLL\n"
    assert (extern / "q").exists() and _reste(r) == {} and _branch(r) == "feat"


def test_1815_setup_ordner_durch_datei_ersetzt_blockiert(repo):
    r = repo
    _push(r, {".claude/h/a": "a1\n"}, "v1")
    _g(r.main, "pull", "-q", "--ff-only")
    _push(r, {".claude/h/a": "a2\n"}, "v2")
    (r.main / ".claude/h/a").unlink()
    (r.main / ".claude/h").rmdir()
    (r.main / ".claude/h").write_text("WERTVOLL\n")
    res = _sync_main(r.wt)
    assert res.returncode == 1, _out(res)
    assert (r.main / ".claude/h").read_text() == "WERTVOLL\n"


def test_1815_halb_gescheitertes_nachziehen_nennt_die_sicherung(repo, monkeypatch):
    """Der Merge schreibt x.txt noch und scheitert dann: Die Sicherung passt nicht zurueck."""
    import session_singleton_guard as guard
    r = repo
    _gepushter_eigener_commit(r)
    _local(r, "x.txt", "lokal anders\n")

    def halb(folder, *_a, **_k):
        (folder / "x.txt").write_text("x2\n")
        return "fehler"
    monkeypatch.setattr(session_banner, "_ff_merge", halb)
    code, msg = guard._sync_main_message(_kern(r))
    assert code == 1 and _branch(r) == "feat"
    assert "nichts geaendert" not in msg and "x.txt" in msg and "agentos-reste" in msg
    assert _reste(r).get("x.txt") == b"lokal anders\n"


def test_1815_langsamer_wechsel_wird_nicht_abgebrochen(repo):
    import time
    r = repo
    _gepushter_eigener_commit(r)
    _g(r.main, "config", "filter.lahm.smudge", "sleep 2; cat")
    (r.main / ".git" / "info" / "attributes").write_text("lahm.txt filter=lahm\n")
    _g(r.main, "checkout", "-q", "main")
    (r.main / "lahm.txt").write_text("l\n")
    _g(r.main, "add", "lahm.txt")
    _g(r.main, "commit", "-q", "-m", "lahm")
    _g(r.main, "checkout", "-q", "feat")
    assert session_banner._switch(r.main, "main", 0.5) == "laeuft"
    for _ in range(100):
        if _branch(r) == "main":
            break
        time.sleep(0.1)
    assert _branch(r) == "main" and (r.main / "lahm.txt").read_text() == "l\n"
    assert not (r.main / ".git" / "index.lock").exists()


def test_1815_haengender_hook_haelt_das_zeitbudget(repo, monkeypatch):
    import time
    r = repo
    _auf_zweig(r, {"x.txt": "x1\n"}, {"x.txt": "x2\n"})
    _hook(r, "post-checkout", "[ \"$3\" = 0 ] || { echo h >> ../hook.log; sleep 30; }\n")
    _merge_scheitert(monkeypatch)
    start = time.monotonic()
    res = session_banner.sync_folder(r.main, default_branch_only=True, leave_branch=True,
                                     deadline=start + 9)
    assert res.status == "nicht_nachgezogen" and _branch(r) == "feat"
    assert time.monotonic() - start < 10.5
    assert (r.main.parent / "hook.log").read_text() == "h\nh\n"  # hin und zurueck
