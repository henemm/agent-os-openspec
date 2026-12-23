"""Tests fuer #1113: Fortsetzungsbefehl fuer die neue Herdr-App (core/hooks/herdr_resume.py).

Echte Prozesse und ein echtes Pseudo-Terminal; nur die Herdr-App selbst fehlt. Der Durchlauf
mit App und Claude steht als Beleg im Issue.
"""

import base64
import hashlib
import importlib
import json
import os
import pty
import select
import shlex
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "core" / "hooks" / "herdr_resume.py"
TOKEN = "probe-kennung"
SESSION = "11111111-2222-3333-4444-555555555555"


@pytest.fixture
def hr():
    sys.path.insert(0, str(HOOK.parent))
    try:
        return importlib.import_module("herdr_resume")
    finally:
        sys.path.pop(0)


def _decode(report: bytes) -> dict:
    """Eine Meldung so lesen, wie die App es tut (Rahmen, Signatur, Felder)."""
    assert report.startswith(b"\x1b]7577;") and report.endswith(b"\x1b\\")
    body, mac = report[7:-2].decode().rsplit(":mac=", 1)
    assert mac == hashlib.sha256(f"{body}:{TOKEN}".encode()).hexdigest()
    fields = dict(p.split("=", 1) for p in body.split(":"))
    return {
        "pid": int(fields["pid"]),
        "argv": [base64.b64decode(a).decode() for a in fields["argv"].split(",")],
        "cwd": base64.b64decode(fields["cwd"]).decode(),
    }


# --- AC-5: Startschalter -------------------------------------------------

@pytest.mark.parametrize("args, expected", [
    (["--model", "opus", "/00-intake #1 los"], ["--model", "opus"]),
    (["--model=opus", "--resume", "abc", "--permission-mode", "plan"],
     ["--model=opus", "--permission-mode", "plan"]),
    (["-c", "--session-id", "abc", "--fork-session", "--effort", "high"], ["--effort", "high"]),
    (["-r", "--dangerously-skip-permissions"], ["--dangerously-skip-permissions"]),
    (["--add-dir", "/a", "/b", "--strict-mcp-config", "Auftrag"],
     ["--add-dir", "/a", "/b", "--strict-mcp-config"]),
    (["--disallowedTools", "Bash", "Edit"], ["--disallowedTools", "Bash", "Edit"]),
    (["--worktree", "neu", "Auftrag"], []),
    (["--model", "opus", "--", "--effort", "ist Text"], ["--model", "opus"]),
    ([], []),
])
def test_kept_flags(hr, args, expected):
    assert hr.kept_flags(args) == expected


def test_report_is_signed_and_hides_token(hr):
    argv = ["claude", "--resume", SESSION]
    report = hr.build_report(42, argv, "/tmp/Ordner mit Ä", TOKEN, 1795543200.9)
    assert _decode(report) == {"pid": 42, "argv": argv, "cwd": "/tmp/Ordner mit Ä"}
    assert TOKEN.encode() not in report


def test_report_matches_published_vector(hr):
    """Beispiel aus den Tests von herdr-core v0.1.23 (resume/protocol.rs)."""
    report = hr.build_report(74877, ["lazygit"], "/home/user/src/project",
                             "dummy-token-replace-me", 1795543200)
    assert report.endswith(
        b":mac=35cb909805c380336efd3689a125acc774a9dec8422a1d21492ebec06ca758e1\x1b\\")


@pytest.mark.parametrize("argv", [
    ["claude", "--settings", "{\n}"], ["claude", "x" * 9000], ["claude"] * 65,
], ids=["steuerzeichen", "zu-lang", "zu-viele"])
def test_untransferable_command_is_not_reported(hr, argv):
    assert hr.build_report(1, argv, "/", TOKEN, 1) is None


# --- AC-4: Befehl beim Wiederkommen -------------------------------------

def _run_resume_script(hr, tmp_path, transcript):
    """Fuehrt den gemeldeten Befehl mit einem Claude-Ersatz aus, der seine Argumente ausgibt."""
    fake = tmp_path / "bin" / "claude"
    fake.parent.mkdir()
    fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
    fake.chmod(0o755)
    folder = tmp_path / "home" / ".claude" / "projects" / "-ein-ordner"
    folder.mkdir(parents=True)
    if transcript is not None:
        (folder / f"{SESSION}.jsonl").write_text(transcript)
    env = {"HOME": str(tmp_path / "home"), "PATH": f"{fake.parent}:/usr/bin:/bin"}
    out = subprocess.run(["/bin/sh", "-c", hr.RESUME_SCRIPT, "x", SESSION, "--model", "zwei worte"],
                         env=env, capture_output=True, text=True)
    assert out.returncode == 0 and out.stderr == ""
    return out.stdout.splitlines()


def test_resume_with_messages(hr, tmp_path):
    assert _run_resume_script(hr, tmp_path, '{"type":"user","message":{}}\n') == [
        "--model", "zwei worte", "--resume", SESSION]


@pytest.mark.parametrize("transcript", [None, "", '{"type":"summary"}\n'])
def test_resume_without_messages_starts_fresh(hr, tmp_path, transcript):
    assert _run_resume_script(hr, tmp_path, transcript) == ["--model", "zwei worte"]


# --- Prozesssuche --------------------------------------------------------

def test_find_claude(hr):
    table = {
        1: (0, "??", "/sbin/launchd"),
        10: (1, "ttys001", "/bin/zsh -lic x claude"),
        20: (10, "ttys001", "claude --model opus"),
        30: (20, "??", "/bin/sh -c hook"),
        40: (20, "??", "/pfad/claude -p frage"),
        50: (40, "??", "python3 hook"),
    }
    assert hr.find_claude(table, 30) == (20, "ttys001")
    assert hr.find_claude(table, 50) is None, "ein Unterlauf ohne Terminal meldet nichts"
    assert hr.find_claude(table, 10) is None


def test_parse_procargs(hr):
    raw = ((3).to_bytes(4, sys.byteorder)
           + b"/bin/claude\0\0\0\0claude\0--add-dir\0zwei worte\0HOME=/x\0")
    assert hr.parse_procargs(raw) == ["claude", "--add-dir", "zwei worte"]


def test_process_argv_of_real_process(hr):
    proc = subprocess.Popen(["/bin/sleep", "30"])
    try:
        # Kurz nach dem Start kann cmdline noch leer sein (exec läuft noch, #1132).
        for _ in range(100):
            if hr.process_argv(proc.pid):
                break
            time.sleep(0.02)
        assert hr.process_argv(proc.pid) == ["/bin/sleep", "30"]
    finally:
        proc.kill()
        proc.wait()


# --- AC-6 bis AC-8: ganzer Weg ueber ein echtes Pseudo-Terminal ---------

# Ein Prozess namens `claude`, der den Hook wie Claude Code ohne eigenes Terminal startet. Er ist
# eine Bash, weil Python sich auf dem Mac selbst neu startet und dabei den Namen verliert.
FAKE_CLAUDE = """
{python} {runner} "$@"
echo FERTIG
read -r _
"""
HOOK_RUNNER = """
import subprocess, sys
hook, payload, runs = sys.argv[-3:]
for _ in range(int(runs)):
    r = subprocess.run([sys.executable, hook], input=payload.encode(), capture_output=True,
                       start_new_session=True)
    print("HOOK", r.returncode, len(r.stdout), len(r.stderr), flush=True)
"""


class Fake:
    """Haelt den Claude-Ersatz und sammelt seine Terminal-Ausgabe."""

    def __init__(self, tmp_path, payload, env, flags=(), runs=1):
        runner = tmp_path / "hook_start.py"
        runner.write_text(HOOK_RUNNER)
        script = tmp_path / "ersatz.sh"
        script.write_text(FAKE_CLAUDE.format(python=shlex.quote(sys.executable),
                                             runner=shlex.quote(str(runner))))
        argv = ["claude", str(script), *flags, str(HOOK), json.dumps(payload), str(runs)]
        base = {k: v for k, v in os.environ.items()
                if not k.startswith(("HC_", "HERDR_", "OSC7577", "CLAUDE"))}
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.execve("/bin/bash", argv, {**base, **env})
        self.out = b""
        end = time.time() + 20
        while b"FERTIG" not in self.out and time.time() < end:
            if select.select([self.fd], [], [], 0.2)[0]:
                self.out += os.read(self.fd, 65536)
        assert b"FERTIG" in self.out, self.out

    def reports(self):
        parts = self.out.split(b"\x1b]7577;")[1:]
        return [_decode(b"\x1b]7577;" + p.split(b"\x1b\\")[0] + b"\x1b\\") for p in parts]

    def kill(self):
        try:
            os.kill(self.pid, signal.SIGKILL)
            os.waitpid(self.pid, 0)
        except (ProcessLookupError, ChildProcessError):
            pass


@pytest.fixture
def fake(tmp_path):
    made = []

    def make(payload=None, env=None, **kw):
        payload = payload or {"session_id": SESSION, "cwd": str(tmp_path)}
        env = {"OSC7577_TOKEN": TOKEN, "HC_TERMINAL_ID": "t1"} if env is None else env
        made.append(Fake(tmp_path, payload, env, **kw))
        return made[-1]

    yield make
    for f in made:
        f.kill()
        os.close(f.fd)


def _alive(pid):
    out = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
    return bool(out.stdout.strip()) and not out.stdout.strip().startswith("Z")


def _gone(pid):
    end = time.time() + 10
    while _alive(pid) and time.time() < end:
        time.sleep(0.1)
    return not _alive(pid)


def test_reports_for_claude_and_watcher(fake, tmp_path):
    f = fake(flags=["--model", "opus"])
    claude, watcher = f.reports()
    assert b"HOOK 0 0 0" in f.out
    assert claude["pid"] == f.pid and watcher["pid"] != f.pid
    assert claude["argv"] == watcher["argv"] and claude["cwd"] == str(tmp_path)
    assert claude["argv"][0] == "/bin/sh"
    assert claude["argv"][4:] == [SESSION, "--model", "opus"]
    assert TOKEN.encode() not in f.out
    shown = subprocess.run(["ps", "eww", "-p", str(watcher["pid"])],
                           capture_output=True, text=True).stdout
    assert "waechter" in shown and TOKEN not in shown
    assert _alive(watcher["pid"])
    f.kill()
    assert _gone(watcher["pid"]), "der Waechter ueberlebt Claude"


@pytest.mark.parametrize("extra", [{}, {"COLUMNS": "80"}], ids=["ohne-breite", "80-spalten"])
def test_new_report_replaces_old_watcher(fake, extra):
    """`ps` kuerzt unter Linux auf COLUMNS; der alte Waechter muss trotzdem gefunden werden."""
    reports = fake(env={"OSC7577_TOKEN": TOKEN, "HC_TERMINAL_ID": "t1", **extra}, runs=2).reports()
    assert len(reports) == 4
    old = str(reports[1]["pid"])
    assert _gone(old), subprocess.run(["ps", "-ww", "-o", "pid,ppid,stat,args", "-p", old],
                                      capture_output=True, text=True).stdout
    assert _alive(reports[3]["pid"])


def test_config_dir_is_carried_over(fake):
    f = fake(env={"OSC7577_TOKEN": TOKEN, "HC_TERMINAL_ID": "t1",
                  "CLAUDE_CONFIG_DIR": "/zweites konto"})
    assert f.reports()[0]["argv"][:3] == [
        "/usr/bin/env", "CLAUDE_CONFIG_DIR=/zweites konto", "/bin/sh"]


@pytest.mark.parametrize("kw", [
    {"env": {}},
    {"env": {"OSC7577_TOKEN": TOKEN}},
    {"env": {"HC_TERMINAL_ID": "t1"}},
    {"env": {"OSC7577_TOKEN": TOKEN, "HC_TERMINAL_ID": "t1", "HERDR_ENV": "1"}},
    {"payload": {"session_id": SESSION, "cwd": "/", "agent_id": "a1"}},
    {"payload": {"cwd": "/"}},
    {"flags": ["-p"]},
    {"flags": ["--settings", "{\n}"]},
], ids=["nichts", "nur-token", "nur-id", "verschachtelt", "teilagent", "ohne-sitzung", "print",
        "nicht-uebertragbar"])
def test_silent_cases(fake, kw):
    f = fake(**kw)
    assert f.reports() == []
    assert b"HOOK 0 0 0" in f.out


def test_broken_input_is_fail_open():
    env = {**os.environ, "OSC7577_TOKEN": TOKEN, "HC_TERMINAL_ID": "t1"}
    out = subprocess.run([sys.executable, str(HOOK)], input="kein json", env=env,
                         capture_output=True, text=True)
    assert (out.returncode, out.stdout, out.stderr) == (0, "", "")


def test_registered_in_hooks_json():
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text())["hooks"]

    def matchers(event):
        return [g.get("matcher") for g in hooks[event] for h in g["hooks"]
                if "herdr_resume.py" in h["command"]]

    assert matchers("SessionStart") == [None]
    assert matchers("PostToolUse") == ["EnterWorktree|ExitWorktree"]
