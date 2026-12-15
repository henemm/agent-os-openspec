"""#947 Nacharbeit: ungesicherte Arbeit blockiert `skipped`, `ship-sweep` raeumt Altfaelle auf.

Nutzt die Fake-gh- und Wegwerf-Repo-Helfer aus test_endstate_ohne_pr_947.py.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_endstate_ohne_pr_947 import (  # noqa: E402
    ISSUE, MERGED_PR, WF, _case, _data, _endstate, _git, _kv, _wf_dir, _write_active,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_PY = REPO_ROOT / "core" / "hooks" / "workflow.py"
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))


def _run_open(proj, env):
    _write_active(proj, _data(ship_status="open", ship_note="x"))
    res = _endstate(env, proj)
    assert res.returncode == 0, res.stderr
    return res


def _assert_open(res, proj):
    assert _kv(res.stdout, "SHIP_STATUS") == "open", res.stdout
    assert not (_kv(res.stdout, "FOOTER") or "").startswith("✅"), res.stdout
    assert not any((_wf_dir(proj) / "_archive").iterdir()), res.stdout


def test_dirty_bleibt_open(tmp_path):
    proj, env = _case(tmp_path, "dirty")
    (proj / "README.md").write_text("geaendert\n")
    _assert_open(_run_open(proj, env), proj)


def test_zweig_voraus_bleibt_open(tmp_path):
    proj, env = _case(tmp_path, "voraus")
    _git(proj, "checkout", "-q", "-b", "arbeit")
    (proj / "neu.txt").write_text("y\n")
    _git(proj, "add", "neu.txt")
    _git(proj, "commit", "-q", "-m", "fix: ohne Nummer")
    _assert_open(_run_open(proj, env), proj)


def test_zweig_mit_nummer_bleibt_open(tmp_path):
    proj, env = _case(tmp_path, "nummer")
    _git(proj, "checkout", "-q", "-b", f"analyse/{ISSUE}-foo")
    (proj / "neu.txt").write_text("y\n")
    _git(proj, "add", "neu.txt")
    _git(proj, "commit", "-q", "-m", "docs: Analyse")
    _git(proj, "checkout", "-q", "main")
    _assert_open(_run_open(proj, env), proj)


def test_sauber_wird_skipped(tmp_path):
    proj, env = _case(tmp_path, "sauber")
    res = _run_open(proj, env)
    assert _kv(res.stdout, "SHIP_STATUS") == "skipped", res.stdout
    assert (_kv(res.stdout, "FOOTER") or "").startswith("✅"), res.stdout


def _sweep(env, proj):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), "ship-sweep"],
                          capture_output=True, text=True, env=env, cwd=str(proj), timeout=120)


def _status(proj, name):
    for d in (_wf_dir(proj), _wf_dir(proj) / "_archive"):
        p = d / f"{name}.json"
        if p.exists():
            return json.loads(p.read_text()).get("ship_status")
    return None


def test_sweep_raeumt_auf_idempotent(tmp_path):
    # Ein Projekt, Issue 9470 geschlossen und sauber -> skipped; eine zweite Nummer mit
    # gemergtem PR -> done; offenes Issue und gh-Fehler bleiben open.
    proj, env = _case(tmp_path, "sweep", prs_all=MERGED_PR, prs_merged=MERGED_PR)
    # Fake-gh unterscheidet die Issues nicht -> pro Lauf eine Konstellation.
    wf = _wf_dir(proj)
    (wf / "a-sauber.json").write_text(json.dumps(_data(name="a-sauber", ship_status="open", issue_number=ISSUE)))
    first = _sweep(env, proj)
    assert first.returncode == 0, first.stderr
    assert _status(proj, "a-sauber") in ("done", "skipped")
    snap = {p.name: p.read_bytes() for p in (wf / "_archive").iterdir()}
    second = _sweep(env, proj)
    assert second.returncode == 0, second.stderr
    assert {p.name: p.read_bytes() for p in (wf / "_archive").iterdir()} == snap
    assert "done=" in first.stdout and "skipped=" in first.stdout and "open=" in first.stdout

    proj2, env2 = _case(tmp_path, "sweep-err", fail=True)
    (_wf_dir(proj2) / "b.json").write_text(json.dumps(_data(name="b", ship_status="open", issue_number=ISSUE)))
    res = _sweep(env2, proj2)
    assert res.returncode == 0, res.stderr
    assert _status(proj2, "b") == "open"

    proj3, env3 = _case(tmp_path, "sweep-offen", issue_state="OPEN")
    (_wf_dir(proj3) / "c.json").write_text(json.dumps(_data(name="c", ship_status="open", issue_number=ISSUE)))
    assert _sweep(env3, proj3).returncode == 0
    assert _status(proj3, "c") == "open"

    proj4, env4 = _case(tmp_path, "sweep-skip")
    (_wf_dir(proj4) / "d.json").write_text(json.dumps(_data(name="d", ship_status="open", issue_number=ISSUE)))
    assert _sweep(env4, proj4).returncode == 0
    assert _status(proj4, "d") == "skipped"


def test_banner_startet_sweep_failopen(tmp_path, monkeypatch):
    import session_banner
    calls = []

    class Spy:
        def __init__(self, cmd, *a, **kw):
            calls.append((cmd, kw))

    monkeypatch.setattr(session_banner.subprocess, "Popen", Spy)
    session_banner.start_ship_sweep(tmp_path)
    assert calls and "ship-sweep" in calls[0][0]
    assert calls[0][1].get("start_new_session") is True

    def boom(*a, **kw):
        raise OSError("kein Start")

    monkeypatch.setattr(session_banner.subprocess, "Popen", boom)
    session_banner.start_ship_sweep(tmp_path)  # darf nicht werfen
    assert "start_ship_sweep" in Path(session_banner.__file__).read_text().split("def main()")[1]


def test_main_voraus_bleibt_open(tmp_path):
    proj, env = _case(tmp_path, "main-voraus")
    (proj / "neu.txt").write_text("y\n")
    _git(proj, "add", "neu.txt")
    _git(proj, "commit", "-q", "-m", "fix: direkt auf main")
    _assert_open(_run_open(proj, env), proj)
