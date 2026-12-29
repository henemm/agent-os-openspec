"""Issue #185: Banner warnt, wenn der Haupt-Ordner hinter origin liegt.

Echte Repos: ein Bare-Remote, ein Haupt-Ordner (Klon) und ein zweiter Klon,
der einen Commit pusht. Gemessen wird der Zweig des Haupt-Ordners — auch aus
einer Worktree-Sitzung heraus. Scheitert der Fetch, erscheint keine Zeile.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

import herdr_env  # noqa: E402
import session_banner  # noqa: E402


def _git(args, cwd):
    subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True)


def _identity(repo):
    _git(["config", "user.email", "t@example.invalid"], repo)
    _git(["config", "user.name", "T"], repo)
    _git(["config", "commit.gpgsign", "false"], repo)


@pytest.fixture
def repos(tmp_path):
    origin = tmp_path / "origin.git"
    _git(["init", "-q", "--bare", "-b", "main", str(origin)], tmp_path)
    main = tmp_path / "main"
    _git(["clone", "-q", str(origin), str(main)], tmp_path)
    _identity(main)
    (main / "a.txt").write_text("1\n")
    _git(["add", "-A"], main)
    _git(["commit", "-qm", "init"], main)
    _git(["push", "-q", "-u", "origin", "main"], main)
    return origin, main


def _push_foreign_commit(origin, tmp_path, n=1):
    other = tmp_path / "other"
    _git(["clone", "-q", str(origin), str(other)], tmp_path)
    _identity(other)
    for i in range(n):
        (other / f"b{i}.txt").write_text("x\n")
        _git(["add", "-A"], other)
        _git(["commit", "-qm", f"c{i}"], other)
    _git(["push", "-q"], other)


def test_user_ssh_command_gets_batchmode(monkeypatch, tmp_path):
    seen = {}
    import subprocess as sp
    real = sp.Popen

    def spy(*a, **kw):
        seen.update(kw.get("env") or {})
        return real(*a, **kw)
    monkeypatch.setenv("GIT_SSH_COMMAND", "ssh -i ~/.ssh/deploy")
    monkeypatch.setattr(sp, "Popen", spy)
    # Nur der Fetch nutzt ssh und bekommt BatchMode (#382); kein Remote, scheitert lokal
    session_banner._git(["fetch", "--quiet", "nonexistent-remote"], tmp_path, 2)
    assert seen["GIT_SSH_COMMAND"] == "ssh -i ~/.ssh/deploy -oBatchMode=yes"


# --- #399: Haupt-Ordner wird beim Start selbst nachgezogen (Subprozess) ---

BANNER = REPO_ROOT / "core" / "hooks" / "session_banner.py"
GIT_VOCAB = ("commit", "merge", "branch", "fetch", "origin", "worktree", "rebase",
             "checkout", "push", "pull", "sync-main", "python3")


def _fake_plugin(tmp_path):
    root = tmp_path / "plugin"
    (root / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (root / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "agent-os-openspec", "version": "9.9.9"}))
    return root


def _run_banner(tmp_path, cwd):
    home = tmp_path / "home"
    (home / ".claude" / "commands").mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items()
           if k not in ("OPENSPEC_FRAMEWORK", "CLAUDE_PLUGIN_ROOT")}
    env.update({"HOME": str(home), "CLAUDE_PLUGIN_ROOT": str(_fake_plugin(tmp_path)),
                "CLAUDE_PROJECT_DIR": str(cwd)})
    stdin = json.dumps({"source": "startup", "cwd": str(cwd)})
    res = subprocess.run([sys.executable, str(BANNER)], input=stdin, capture_output=True,
                         text=True, env=env, cwd=str(cwd), timeout=30)
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip(), f"keine Ausgabe, stderr={res.stderr!r}"
    data = json.loads(res.stdout)
    ctx = (data.get("hookSpecificOutput") or {}).get("additionalContext") or ""
    return data["systemMessage"], ctx


def _head(repo, ref="HEAD"):
    return subprocess.run(["git", "rev-parse", ref], cwd=str(repo), check=True,
                          capture_output=True, text=True).stdout.strip()


def _no_vocab(text):
    low = text.lower()
    hits = [w for w in GIT_VOCAB if w in low]
    assert not hits, f"Git-Vokabular im sichtbaren Text {hits}: {text!r}"


def test_behind_sauber_wird_nachgezogen_ohne_git_vokabular(repos, tmp_path):
    """AC-5.
    GIVEN ein sauberer Haupt-Ordner, 2 Aenderungen hinter dem Remote, cwd = Haupt-Ordner
    WHEN der Banner als SessionStart-Hook laeuft
    THEN ist HEAD gleich dem Remote-Stand, die neue Datei liegt im Haupt-Ordner und die
         sichtbare Zeile meldet "Projektstand aktualisiert" ohne Git-Vokabular
    """
    origin, main = repos
    _push_foreign_commit(origin, tmp_path, n=2)
    msg, _ctx = _run_banner(tmp_path, main)
    assert _head(main) == _head(main, "origin/main"), "Haupt-Ordner nicht nachgezogen"
    assert (main / "b0.txt").exists()
    assert "Projektstand aktualisiert" in msg, msg
    _no_vocab(msg)


def test_behind_mit_lokalen_aenderungen_nur_claude_hinweis(repos, tmp_path):
    """AC-6.
    GIVEN ein Haupt-Ordner hinter dem Remote mit geaenderter versionierter Datei
    WHEN der Banner laeuft
    THEN bleibt HEAD stehen, die lokale Aenderung bleibt erhalten, der Hinweis steht in
         additionalContext und systemMessage enthaelt weder Git-Vokabular noch
         "Projektstand aktualisiert"
    """
    origin, main = repos
    _push_foreign_commit(origin, tmp_path)
    (main / "a.txt").write_text("lokal\n")
    before = _head(main)
    msg, ctx = _run_banner(tmp_path, main)
    assert _head(main) == before, "HEAD darf sich bei lokalen Aenderungen nicht bewegen"
    assert (main / "a.txt").read_text() == "lokal\n"
    assert ctx.replace(herdr_env.start_hinweis(), "").strip(), \
        "Hinweis an Claude fehlt in additionalContext"
    assert "Projektstand aktualisiert" not in msg, msg
    _no_vocab(msg)


def test_worktree_cwd_zieht_nicht_nach_und_schweigt(repos, tmp_path):
    """AC-7.
    GIVEN eine Sitzung im Worktree, der Haupt-Ordner liegt hinter dem Remote
    WHEN der Banner laeuft
    THEN bleibt der Haupt-Ordner unveraendert und es erscheint nur die Versionszeile,
         ohne Hinweis an Claude
    """
    origin, main = repos
    wt = tmp_path / "wt"
    _git(["worktree", "add", "-q", "-b", "feat", str(wt)], main)
    _push_foreign_commit(origin, tmp_path)
    before = _head(main)
    msg, ctx = _run_banner(tmp_path, wt)
    assert _head(main) == before
    assert not (main / "b0.txt").exists(), "Haupt-Ordner darf nicht nachgezogen werden"
    assert msg == "agent-os-openspec 9.9.9 aktiv", msg
    assert ctx == herdr_env.start_hinweis(), ctx  # nur die Umgebung (#1115)
