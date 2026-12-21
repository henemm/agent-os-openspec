"""ship.py nennt gh das Zielprojekt, qa_gate schützt die Belegdatei (#1392) — AC-1 bis AC-5.

Spec: docs/specs/fast/issue-1392-ship-repo.md

Kein Netz: ein nachgebildetes `gh` (Python-Skript im PATH) protokolliert jeden Aufruf
samt `GH_REPO` aus seiner Umgebung; ship.py läuft in einem echten Wegwerf-Repo mit echten
Remotes (nur `push` ist ersetzt). qa_gate läuft als echter Prozess gegen eine Sandbox
(Muster: test_qa_gate_run_345.py), der Testbefehl legt eine Marker-Datei an.
"""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ship = _load("ship_1392", "scripts/ship.py")

FAKE_GH = r'''#!{python}
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
state = Path(os.environ["FAKE_GH_STATE"])
with open(os.environ["FAKE_GH_LOG"], "a") as fh:
    fh.write(json.dumps({{"args": args, "GH_REPO": os.environ.get("GH_REPO")}}) + "\n")
created = state.exists()
if args[:2] == ["auth", "status"]:
    sys.exit(0)
if args[:2] == ["pr", "list"]:
    print(json.dumps([{{"number": 42, "url": "https://x/pull/42", "isDraft": False,
                       "baseRefName": "main"}}] if created else []))
    sys.exit(0)
if args[:2] == ["pr", "create"]:
    if os.environ.get("FAKE_GH_CREATE_FAIL"):
        sys.stderr.write("Warning: 2 uncommitted changes\n"
                         "pull request create failed: GraphQL: Head sha can't be blank "
                         "(createPullRequest)\n")
        sys.exit(1)
    state.write_text("1")
    print("https://x/pull/42")
    sys.exit(0)
if args[:2] == ["pr", "view"]:
    print(json.dumps({{"body": "Beschreibung"}}))
    sys.exit(0)
sys.exit(0)
'''


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   cwd=str(cwd), check=True, capture_output=True, text=True)


@pytest.fixture
def shipenv(tmp_path, monkeypatch):
    """Wegwerf-Repo auf Zweig `feat`, nachgebildetes gh im PATH, ship.py ohne Push."""
    for key in list(os.environ):
        if key.startswith("GIT_") or key in ("GH_REPO", "GH_HOST"):
            monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    gh = bindir / "gh"
    gh.write_text(FAKE_GH.format(python=sys.executable))
    gh.chmod(0o755)
    log = tmp_path / "gh-log.jsonl"
    monkeypatch.setenv("FAKE_GH_LOG", str(log))
    monkeypatch.setenv("FAKE_GH_STATE", str(tmp_path / "gh-created"))
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}")

    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    (repo / "a.txt").write_text("a\n")
    _git(repo, "add", "a.txt")
    _git(repo, "commit", "-q", "-m", "init")
    _git(repo, "checkout", "-q", "-b", "feat")
    monkeypatch.chdir(repo)

    monkeypatch.setattr(ship, "push", lambda b: True)
    monkeypatch.setattr(ship, "stage_dialog", lambda: None)
    monkeypatch.setattr(ship, "ensure_direct_trailer", lambda *a, **k: None)
    monkeypatch.setattr(ship, "ship_status", lambda *a, **k: None)
    monkeypatch.setattr(ship, "start_plugin_refresh", lambda *a, **k: True)
    monkeypatch.setattr(ship, "_shipping_workflow",
                        lambda: {"name": "issue-1392-ship-repo", "issue": "1392"})

    class Env:
        root = repo

        def remote(self, name: str, url: str, pushurl: "str | None" = None) -> None:
            _git(repo, "remote", "add", name, url)
            if pushurl:
                _git(repo, "config", f"remote.{name}.pushurl", pushurl)

        def calls(self) -> list:
            if not log.exists():
                return []
            return [json.loads(l) for l in log.read_text().splitlines() if l.strip()]

        def run(self, *extra: str) -> int:
            return ship.main(["--no-wait", "--base", "main", "--title", "fix: x", *extra])

    return Env()


# --- AC-1: GH_REPO aus der Push-Adresse von origin ------------------------------

@pytest.mark.parametrize("url", [
    "https://github.com/own/rep.git",
    "https://github.com/own/rep",
    "ssh://git@github.com/own/rep.git",
    "ssh://git@ssh.github.com:443/own/rep.git",
    "git@github.com:own/rep.git",
    "git@github.com:own/rep",
    "git@ssh.github.com:own/rep.git",
    "git@github.com:/own/rep.git",
])
def test_ac1_gh_repo_aus_origin(shipenv, capsys, url):
    shipenv.remote("origin", url)
    assert shipenv.run() == 0
    out = capsys.readouterr().out
    assert "PR=https://x/pull/42" in out
    calls = shipenv.calls()
    assert calls, "gh wurde aufgerufen"
    assert all(c["GH_REPO"] == "own/rep" for c in calls), calls
    assert any(c["args"][:1] == ["api"] for c in calls), "auch `gh api` erhält GH_REPO"


def test_ac1_push_adresse_zaehlt(shipenv, capsys):
    shipenv.remote("origin", "https://github.com/fremd/lesen.git",
                   pushurl="git@github.com:own/rep.git")
    assert shipenv.run() == 0
    capsys.readouterr()
    calls = shipenv.calls()
    assert calls and all(c["GH_REPO"] == "own/rep" for c in calls), calls


def test_ac1_upstream_remote_aendert_nichts(shipenv, capsys):
    shipenv.remote("upstream", "https://github.com/haupt/projekt.git")
    shipenv.remote("origin", "git@github.com:own/rep.git")
    assert shipenv.run() == 0
    capsys.readouterr()
    calls = shipenv.calls()
    assert calls and all(c["GH_REPO"] == "own/rep" for c in calls), calls


def test_ac1_anlegen_und_suchen_nennen_head(shipenv, capsys):
    shipenv.remote("origin", "git@github.com:own/rep.git")
    assert shipenv.run() == 0
    capsys.readouterr()
    calls = shipenv.calls()
    found = [c for c in calls if c["args"][:2] in (["pr", "list"], ["pr", "create"])]
    assert {tuple(c["args"][:2]) for c in found} == {("pr", "list"), ("pr", "create")}
    for c in found:
        a = c["args"]
        assert "--head" in a and a[a.index("--head") + 1] == "feat", a
        assert c["GH_REPO"] == "own/rep", c


# --- AC-2: kein eigenes GH_REPO ohne GitHub-origin ------------------------------

@pytest.mark.parametrize("url", [
    "https://gitlab.com/own/rep.git",
    "git@gitlab.example:own/rep.git",
    "https://github.com.evil.example/own/rep.git",
    "LOCAL",
    None,
])
def test_ac2_kein_gh_repo(shipenv, capsys, tmp_path, url):
    if url == "LOCAL":
        bare = tmp_path / "bare.git"
        subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True,
                       capture_output=True)
        url = str(bare)
    if url is not None:
        shipenv.remote("origin", url)
    assert shipenv.run() == 0
    capsys.readouterr()
    calls = shipenv.calls()
    assert calls and all(c["GH_REPO"] is None for c in calls), calls


# --- AC-3: Warnzeile nicht in der Fehlermeldung ---------------------------------

def test_ac3_warnzeile_nicht_in_fehlermeldung(shipenv, capsys, monkeypatch):
    monkeypatch.setenv("FAKE_GH_CREATE_FAIL", "1")
    shipenv.remote("origin", "git@github.com:own/rep.git")
    assert shipenv.run() == 1
    captured = capsys.readouterr()
    assert "PR=none" in captured.out
    assert "gh pr create fehlgeschlagen" in captured.err
    assert "Head sha can't be blank" in captured.err, "eigentlicher Fehlertext bleibt"
    assert "uncommitted change" not in captured.err


# --- AC-4: qa_gate --run bricht bei Umleitung auf die Belegdatei ab -------------

WF = "wf-1392"
BELEG = Path("docs", "artifacts", WF, "test-run-output.txt")
STAMP = "qa_run_stamp"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    (root / ".git").mkdir(parents=True)
    claude = root / ".claude"
    (claude / "workflows").mkdir(parents=True)
    (claude / "active_workflow").write_text(WF + "\n")
    (claude / "workflows" / f"{WF}.json").write_text(json.dumps({
        "name": WF, "workflow_type": "feature", "current_phase": "phase6_implement",
        "adversary_verdict": None, "test_artifacts": [], "phase_log": [],
    }, indent=2))
    cmd = "touch marker.txt; echo '3 passed in 0.1s'"
    (claude / "config.yaml").write_text(f"qa_gate:\n  test_command: {json.dumps(cmd)}\n")
    (root / BELEG).parent.mkdir(parents=True)
    return root


def _env(root: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if k not in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK",
                        "CLAUDE_TOOL_INPUT", "PYTHONPATH")
           and not k.startswith("GIT_")}
    env["CLAUDE_PROJECT_DIR"] = str(root)
    return env


def _gate(root: Path, stdout, stderr):
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "qa_gate.py"), "--run", "--infra", "--no-visual", "test"],
        cwd=str(root), env=_env(root), stdin=subprocess.DEVNULL,
        stdout=stdout, stderr=stderr, timeout=60,
    )


def _state(root: Path) -> dict:
    return json.loads((root / ".claude" / "workflows" / f"{WF}.json").read_text())


@pytest.mark.parametrize("ziel", ["stdout", "stderr", "beide"])
def test_ac4_umleitung_auf_belegdatei_bricht_ab(project, ziel):
    beleg = project / BELEG
    rest = project / "rest.txt"
    with open(beleg, "w") as fb, open(rest, "w") as fr:
        out = fb if ziel in ("stdout", "beide") else fr
        err = fb if ziel in ("stderr", "beide") else fr
        r = _gate(project, out, err)
    text = beleg.read_text() + rest.read_text()
    assert r.returncode != 0, text
    assert not (project / "marker.txt").exists(), "Testbefehl darf nicht laufen"
    assert STAMP not in _state(project), "kein Stempel"
    assert "test-run-output.txt" in text, "Hinweis nennt die Belegdatei"


def test_ac4_gegenprobe_andere_datei(project):
    other = project / "anderswo.txt"
    with open(other, "w") as fo:
        r = _gate(project, fo, subprocess.STDOUT)
    assert r.returncode == 0, other.read_text()
    assert (project / "marker.txt").exists()
    assert STAMP in _state(project)


def test_ac4_gegenprobe_pipe(project):
    r = _gate(project, subprocess.PIPE, subprocess.PIPE)
    assert r.returncode == 0, r.stdout.decode() + r.stderr.decode()
    assert (project / "marker.txt").exists()
    assert STAMP in _state(project)


# --- AC-5: Anleitung zu Schritt 8d ---------------------------------------------

def _schritt_8d(rel: str) -> str:
    text = (REPO_ROOT / rel).read_text()
    start = text.index("#### 8d.")
    end = text.find("\n####", start + 1)
    return text[start:end if end != -1 else None]


@pytest.mark.parametrize("rel", ["core/commands/50-implement.md", "skills/50-implement/SKILL.md"])
def test_ac5_anleitung_8d_warnt_vor_umleitung(rel):
    teil = _schritt_8d(rel)
    assert "test-run-output.txt" in teil
    assert "selbst" in teil, "Gate schreibt die Belegdatei selbst"
    assert "umleit" in teil.lower() or "umgeleitet" in teil.lower(), teil
    assert "nie" in teil.lower()
