"""Kurzlauf des Hilfszweigs greift nie (Issue #1426).

`ci.yml` ruft `release_notes.py scope --parent HEAD~1 --commit HEAD` auf.
`scope_for()` muss `HEAD~1` zur Commit-SHA aufloesen, bevor es den
Tested-Nachweis fragt: `release_check.py --tested-proof` vergleicht mit
`merge_commit_sha` der PRs und findet fuer den Text `HEAD~1` nie einen PR
(`REASON=kein gemergter PR mit Merge-Commit HEAD~1`). Folge war eine volle
Suite von rund 14 min auf jedem Hilfszweig und damit der Release-Stau.

Der Test legt ein Wegwerf-Repo an, dessen `scripts/release_check.py` nur
ausgibt, welches Argument es bekam, und prueft, dass dort die SHA ankommt.
"""

import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import release_notes  # noqa: E402

STUB = """import sys
print("GOT=" + sys.argv[-1])
print("PROOF=no")
"""


def _g(cwd: Path, *args: str) -> str:
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
    res = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True,
                         text=True, env=env, check=True)
    return res.stdout.strip()


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "scripts").mkdir(parents=True)
    (repo / "scripts" / "release_check.py").write_text(STUB)
    _g(repo, "init", "-q")
    _g(repo, "add", "-A")
    _g(repo, "commit", "-q", "-m", "eltern")
    (repo / "x.txt").write_text("x\n")
    _g(repo, "add", "-A")
    _g(repo, "commit", "-q", "-m", "versions-commit")
    return repo


def test_scope_fragt_nachweis_mit_aufgeloester_sha(tmp_path, capsys):
    repo = _repo(tmp_path)
    parent_sha = _g(repo, "rev-parse", "HEAD~1")

    scope = release_notes.scope_for(repo, "HEAD~1", "HEAD")

    err = capsys.readouterr().err
    assert scope == "full"  # Stub liefert PROOF=no: fail-closed bleibt
    assert f"GOT={parent_sha}" in err, err
    assert "GOT=HEAD~1" not in err


def test_scope_unbekannte_revision_ist_full(tmp_path):
    repo = _repo(tmp_path)
    assert release_notes.scope_for(repo, "gibt-es-nicht", "HEAD") == "full"
