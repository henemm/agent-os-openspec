"""Schlanke Plugin-Fassung ueber den Auslieferungszweig plugin-dist (#1628).

AC-1..AC-5 der Spec docs/specs/fast/plugin-fassung-schlank-1628.md. Alle Laeufe
arbeiten in einem Wegwerf-Klon (``git clone --shared``) unter tmp_path; das
echte Repo wird nur gelesen.
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "build_plugin_dist.py"
EXCLUDED = ("docs/artifacts", "docs/specs", "docs/context", "docs/briefings", "tests")
LIMIT = 20 * 1024 * 1024
GIT_ENV = {
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}


def _git(cwd: Path, *args: str) -> str:
    env = {**os.environ, **GIT_ENV}
    env.pop("GIT_INDEX_FILE", None)
    out = subprocess.run(["git", *args], cwd=cwd, env=env, check=True,
                         capture_output=True, text=True)
    return out.stdout.strip()


def _run_build(clone: Path, source: str, parent: str | None = None):
    cmd = [sys.executable, str(SCRIPT), "--root", str(clone), "--source", source]
    if parent is not None:
        cmd += ["--parent", parent]
    env = {**os.environ, **GIT_ENV}
    env.pop("GIT_INDEX_FILE", None)
    return subprocess.run(cmd, cwd=clone, env=env, capture_output=True, text=True)


def _parse(stdout: str) -> dict[str, str]:
    vals = {}
    for line in stdout.splitlines():
        if "=" in line:
            key, _, val = line.partition("=")
            vals[key.strip()] = val.strip()
    return vals


def _ls_tree(cwd: Path, rev: str) -> dict[str, str]:
    out = _git(cwd, "ls-tree", "-r", "-z", rev)
    entries = {}
    for item in out.split("\0"):
        if not item:
            continue
        meta, _, path = item.partition("\t")
        entries[path] = meta.split()[2]
    return entries


def _excluded(path: str) -> bool:
    return any(path == e or path.startswith(e + "/") for e in EXCLUDED)


@pytest.fixture(scope="module")
def source_sha() -> str:
    return _git(REPO, "rev-parse", "HEAD")


@pytest.fixture()
def clone(tmp_path: Path) -> Path:
    target = tmp_path / "clone"
    _git(tmp_path, "clone", "-q", "--shared", "--no-checkout", str(REPO), str(target))
    _git(target, "read-tree", "HEAD")
    return target


@pytest.fixture(scope="module")
def dist(tmp_path_factory, source_sha) -> dict:
    base = tmp_path_factory.mktemp("dist")
    target = base / "clone"
    _git(base, "clone", "-q", "--shared", "--no-checkout", str(REPO), str(target))
    res = _run_build(target, source_sha)
    assert res.returncode == 0, res.stdout + res.stderr
    vals = _parse(res.stdout)
    tree_dir = base / "tree"
    tree_dir.mkdir()
    data = subprocess.run(["git", "archive", "--format=tar", vals["DIST_SHA"]],
                          cwd=target, check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(tree_dir)
    return {"clone": target, "vals": vals, "tree": tree_dir}


# --- AC-1 ----------------------------------------------------------------

def test_ac1_tree_filtered_and_identical(dist, source_sha):
    clone, vals = dist["clone"], dist["vals"]
    src = _ls_tree(clone, source_sha)
    out = _ls_tree(clone, vals["DIST_SHA"])
    assert not [p for p in out if _excluded(p)]
    expected = {p: s for p, s in src.items() if not _excluded(p)}
    assert out == expected
    for must in (".claude-plugin/plugin.json", "hooks/hooks.json"):
        assert must in out
    for prefix in ("core/", "skills/", "scripts/", "docs/befehle/"):
        assert any(p.startswith(prefix) for p in out), prefix
    assert vals["DIST_TREE"] == _git(clone, "rev-parse", vals["DIST_SHA"] + "^{tree}")


def test_ac1_dist_bytes_within_limit(dist):
    clone, vals = dist["clone"], dist["vals"]
    total = 0
    for line in _git(clone, "ls-tree", "-r", "-l", vals["DIST_TREE"]).splitlines():
        size = line.split()[3]
        if size != "-":
            total += int(size)
    assert int(vals["DIST_BYTES"]) == total
    assert total <= LIMIT


# --- AC-2 ----------------------------------------------------------------

def test_ac2_root_commit_without_parent(dist):
    clone, vals = dist["clone"], dist["vals"]
    parents = _git(clone, "rev-list", "--parents", "-n", "1", vals["DIST_SHA"]).split()
    assert parents == [vals["DIST_SHA"]]
    assert vals["CHANGED"] == "yes"


def test_ac2_same_tree_no_new_commit(clone, source_sha):
    first = _parse(_run_build(clone, source_sha, "").stdout)
    second = _run_build(clone, source_sha, first["DIST_SHA"])
    assert second.returncode == 0, second.stderr
    vals = _parse(second.stdout)
    assert vals["CHANGED"] == "no"
    assert vals["DIST_SHA"] == first["DIST_SHA"]


def _synthetic_older(clone: Path, source_sha: str, tmp_path: Path) -> str:
    """Quell-Commit mit anderem Baum (Zusatzdatei), unabhaengig von Git-Historie (flacher CI-Checkout)."""
    env = {**os.environ, **GIT_ENV, "GIT_INDEX_FILE": str(tmp_path / "probe.index")}

    def run(*args: str, stdin: str | None = None) -> str:
        return subprocess.run(["git", *args], cwd=clone, env=env, check=True,
                              capture_output=True, text=True, input=stdin).stdout.strip()

    run("read-tree", source_sha)
    blob = run("hash-object", "-w", "--stdin", stdin="probe\n")
    run("update-index", "--add", "--cacheinfo", f"100644,{blob},dist-probe.txt")
    tree = run("write-tree")
    return run("commit-tree", tree, "-m", "synthetic older source")


def test_ac2_new_commit_descends_from_parent(clone, source_sha, tmp_path):
    older = _synthetic_older(clone, source_sha, tmp_path)
    first = _parse(_run_build(clone, older).stdout)
    res = _run_build(clone, source_sha, first["DIST_SHA"])
    assert res.returncode == 0, res.stderr
    vals = _parse(res.stdout)
    if _git(clone, "rev-parse", older + "^{tree}") == _git(clone, "rev-parse", source_sha + "^{tree}"):
        pytest.skip("Quell-Baeume gleich")
    if first["DIST_TREE"] == vals["DIST_TREE"]:
        assert vals["CHANGED"] == "no"
        return
    assert vals["CHANGED"] == "yes"
    parents = _git(clone, "rev-list", "--parents", "-n", "1", vals["DIST_SHA"]).split()
    assert parents == [vals["DIST_SHA"], first["DIST_SHA"]]
    subprocess.run(["git", "merge-base", "--is-ancestor", first["DIST_SHA"], vals["DIST_SHA"]],
                   cwd=clone, check=True)


def test_ac2_head_and_index_untouched(clone, source_sha):
    head = _git(clone, "rev-parse", "HEAD")
    ref = _git(clone, "rev-parse", "--symbolic-full-name", "HEAD")
    index = clone / ".git" / "index"
    before = hashlib.sha256(index.read_bytes()).hexdigest()
    res = _run_build(clone, source_sha)
    assert res.returncode == 0, res.stderr
    assert _git(clone, "rev-parse", "HEAD") == head
    assert _git(clone, "rev-parse", "--symbolic-full-name", "HEAD") == ref
    assert hashlib.sha256(index.read_bytes()).hexdigest() == before
    assert sorted(p.name for p in clone.iterdir()) == [".git"]


def test_ac2_limit_exceeded_exit_1(tmp_path):
    repo = tmp_path / "big"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "blob.bin").write_bytes(os.urandom(LIMIT + 1024))
    _git(repo, "add", "blob.bin")
    _git(repo, "commit", "-q", "-m", "big")
    res = _run_build(repo, "HEAD")
    assert res.returncode == 1
    assert "20" in (res.stdout + res.stderr)


# --- AC-3 ----------------------------------------------------------------

BROKEN = ("No such file", "ModuleNotFoundError", "can't open file")


def _hook_commands(tree: Path) -> list[str]:
    data = json.loads((tree / "hooks" / "hooks.json").read_text())
    cmds = []
    for groups in data["hooks"].values():
        for group in groups:
            for hook in group["hooks"]:
                if hook["command"] not in cmds:
                    cmds.append(hook["command"])
    return cmds


def _start_hook(cmd: str, tree: Path, cwd: Path, home: Path) -> tuple[str, str]:
    path = os.pathsep.join([str(Path(sys.executable).parent), "/usr/bin", "/bin"])
    env = {"PATH": path, "HOME": str(home), "CLAUDE_PLUGIN_ROOT": str(tree),
           "CLAUDE_PROJECT_DIR": str(cwd), "OPENSPEC_PLUGIN_REFRESH": "0", "LANG": "C.UTF-8"}
    try:
        res = subprocess.run(["/bin/bash", "-c", cmd], cwd=cwd, env=env, input="{}",
                             capture_output=True, text=True, timeout=20)
        return cmd, res.stderr
    except subprocess.TimeoutExpired as exc:
        err = exc.stderr or b""
        return cmd, err.decode(errors="replace") if isinstance(err, bytes) else err


def test_ac3_hooks_start_from_dist_tree(dist, tmp_path):
    tree = dist["tree"]
    project = tmp_path / "project"
    project.mkdir()
    _git(project, "init", "-q")
    home = tmp_path / "home"
    home.mkdir()
    cmds = _hook_commands(tree)
    assert cmds
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda c: _start_hook(c, tree, project, home), cmds))
    broken = [(c, e) for c, e in results if any(m in e for m in BROKEN)]
    assert not broken, broken


def test_ac3_skill_paths_exist_in_dist_tree(dist):
    tree = dist["tree"]
    pattern = re.compile(r"(?:docs/befehle/[\w./-]+\.md|core/hooks/[\w./-]+\.py|scripts/[\w./-]+\.py)")
    refs = set()
    for skill in (tree / "skills").glob("*/SKILL.md"):
        refs.update(pattern.findall(skill.read_text()))
    assert any(r.startswith("docs/befehle/") for r in refs)
    missing = sorted(r for r in refs if not (tree / r).exists())
    assert not missing, missing


# --- AC-4 ----------------------------------------------------------------

def test_ac4_marketplace_points_to_plugin_dist():
    data = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text())
    entry = next(p for p in data["plugins"] if p["name"] == "agent-os-openspec")
    assert entry["source"] == {"source": "github", "repo": "henemm/agent-os-openspec",
                               "ref": "plugin-dist"}


def test_ac4_claude_plugin_validate(dist):
    if shutil.which("claude") is None:
        pytest.skip("claude nicht im PATH")
    res = subprocess.run(["claude", "plugin", "validate", str(dist["tree"])],
                         capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stdout + res.stderr


# --- AC-5 ----------------------------------------------------------------

def _dist_step() -> dict:
    yaml = pytest.importorskip("yaml")
    wf = yaml.safe_load((REPO / ".github" / "workflows" / "release.yml").read_text())
    steps = wf["jobs"]["release"]["steps"]
    found = [s for s in steps if "build_plugin_dist.py" in s.get("run", "")]
    assert len(found) == 1, "genau ein Schritt baut plugin-dist"
    return found[0]


def test_ac5_release_step_pushes_plugin_dist_without_force():
    step = _dist_step()
    run = step["run"]
    assert "refs/heads/plugin-dist" in run
    assert "--force" not in run
    assert not re.search(r"git push[^\n]*\s-f\b", run)
    assert "+$DIST_SHA" not in run and "+${DIST_SHA" not in run
    assert step.get("continue-on-error") is not True
    assert "|| true" not in [l for l in run.splitlines() if "build_plugin_dist.py" in l][0]


def test_ac5_release_step_runs_whenever_version_is_tagged():
    step = _dist_step()
    cond = str(step.get("if", ""))
    assert "always()" in cond and "steps.ensure.outputs.tagged" in cond  # #1806
    yaml = pytest.importorskip("yaml")
    wf = yaml.safe_load((REPO / ".github" / "workflows" / "release.yml").read_text())
    steps = wf["jobs"]["release"]["steps"]
    publish = next(s for s in steps if s.get("id") == "publish")
    ensure = next(s for s in steps if s.get("id") == "ensure")
    assert steps.index(publish) < steps.index(ensure) < steps.index(step)
