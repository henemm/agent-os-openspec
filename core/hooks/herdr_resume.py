#!/usr/bin/env python3
"""SessionStart-/PostToolUse-Hook: meldet der neuen Herdr-App, wie dieses Gespraech weitergeht (#1113).

Die App (herdr-core) startet in einem `keep`-Terminal nach einem Verlust das Programm neu, das
ihr per OSC 7577 einen Fortsetzungsbefehl genannt hat. Claude Code tut das nicht selbst
(herdrdev/herdr-core#510). Gemeldet wird beim Start, nach `/clear` und nach einem Wechsel des
Arbeitsordners (Enter-/ExitWorktree): `claude --resume` findet ein Gespraech nur in seinem Ordner.

Zwei Meldungen je Aufruf: eine fuer den Claude-Prozess, eine fuer einen Waechter. Wird Claude als
erstes Programm des Terminals hart beendet (`kill -9`, Speichernot), verwirft die App dessen
Meldung; die des Waechters bleibt. Er wartet nur auf das Ende von Claude und endet dann selbst.

Ohne `OSC7577_TOKEN`/`HC_TERMINAL_ID` ein No-op. Fail-open: immer Exit 0, keine Ausgabe, das
Token erscheint nirgends.
"""

try:  # Mindestversion Python 3.10 (#785), vor allen anderen Importen
    import py_version_guard  # noqa: F401
except ImportError:  # Hooks-Ordner nicht im sys.path oder Guard nicht mitkopiert
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    try:
        import py_version_guard  # noqa: F401
    except ImportError:
        pass

import base64
import ctypes
import hashlib
import json
import os
import select
import signal
import subprocess
import sys
import time
from pathlib import Path

LIMIT = 8192  # Obergrenze der App fuer eine Meldung samt Rahmen
MAX_ARGS = 64
SETTLE_SECONDS = 0.4  # so lange muss die Prozesskette bis zum Waechter stehen bleiben
WRITE_TIMEOUT = 2

# Startschalter, die eine Fortsetzung behalten muss. Alles andere (Startauftrag, --resume,
# --continue, --session-id, --worktree ...) faellt weg.
FLAGS_BOOL = {
    "--dangerously-skip-permissions", "--allow-dangerously-skip-permissions",
    "--strict-mcp-config", "--restricted", "--safe-mode", "--bare", "--chrome", "--no-chrome",
    "--ide", "--verbose", "--disable-slash-commands",
}
FLAGS_VALUE = {
    "--model", "--fallback-model", "--effort", "--permission-mode", "--agent", "--agents",
    "--settings", "--setting-sources", "--plugin-dir", "--plugin-url", "--name", "-n",
    "--system-prompt", "--system-prompt-file", "--append-system-prompt",
    "--append-system-prompt-file",
}
FLAGS_LIST = {
    "--add-dir", "--mcp-config", "--allowedTools", "--allowed-tools", "--disallowedTools",
    "--disallowed-tools", "--tools", "--betas",
}

# Ein Gespraech ohne Nachricht kennt `--resume` nicht ("No conversation found"); ob es eine gibt,
# steht erst beim Wiederkommen fest. Dann startet Claude mit denselben Schaltern frisch.
RESUME_SCRIPT = (
    'id=$1; shift; for f in "${CLAUDE_CONFIG_DIR:-$HOME/.claude}"/projects/*/"$id".jsonl; do '
    'grep -q \'"type":"user"\' "$f" 2>/dev/null && exec claude "$@" --resume "$id"; done; '
    'exec claude "$@"'
)


def kept_flags(args):
    """Filtert die Startschalter heraus, mit denen auch die Fortsetzung laufen soll."""
    kept, i = [], 0
    while i < len(args):
        arg = args[i]
        name = arg.split("=", 1)[0]
        i += 1
        if arg == "--":
            break
        if arg in FLAGS_BOOL or ("=" in arg and name in FLAGS_VALUE | FLAGS_LIST):
            kept.append(arg)
        elif arg in FLAGS_VALUE and i < len(args):
            kept += [arg, args[i]]
            i += 1
        elif arg in FLAGS_LIST:
            kept.append(arg)
            while i < len(args) and not args[i].startswith("-"):
                kept.append(args[i])
                i += 1
    return kept


def build_report(pid, argv, cwd, token, now):
    """Signierte OSC-7577-Meldung oder None, wenn die App sie ablehnen wuerde."""
    words = [*argv, cwd]
    if len(argv) > MAX_ARGS or any(not c.isprintable() and ord(c) < 160 for w in words for c in w):
        return None

    def b64(text):
        return base64.b64encode(text.encode()).decode()

    body = f"pid={pid}:time={int(now)}:argv={','.join(map(b64, argv))}:cwd={b64(cwd)}"
    mac = hashlib.sha256(f"{body}:{token}".encode()).hexdigest()
    report = f"\x1b]7577;{body}:mac={mac}\x1b\\".encode()
    return report if len(report) <= LIMIT else None


def parse_procargs(raw):
    """argv aus dem Puffer von sysctl KERN_PROCARGS2 (macOS)."""
    argc = int.from_bytes(raw[:4], sys.byteorder)
    rest = raw[4:]
    rest = rest[rest.index(b"\0"):].lstrip(b"\0")
    return [os.fsdecode(a) for a in rest.split(b"\0")[:argc]]


def process_argv(pid):
    if sys.platform != "darwin":
        raw = Path(f"/proc/{pid}/cmdline").read_bytes()
        return [os.fsdecode(a) for a in raw.split(b"\0")[:-1]]
    libc = ctypes.CDLL(None, use_errno=True)
    mib = (ctypes.c_int * 3)(1, 49, pid)  # CTL_KERN, KERN_PROCARGS2
    size = ctypes.c_size_t(1 << 20)
    buf = ctypes.create_string_buffer(size.value)
    if libc.sysctl(mib, 3, buf, ctypes.byref(size), None, ctypes.c_size_t(0)) != 0:
        raise OSError(ctypes.get_errno(), "sysctl")
    return parse_procargs(buf.raw[:size.value])


def process_table():
    # ww: ungekuerzt, sonst schneidet ps unter Linux `args` auf die Terminalbreite
    out = subprocess.run(["ps", "-axwwo", "pid=,ppid=,tty=,args="], capture_output=True,
                         text=True, errors="replace", timeout=3).stdout
    table = {}
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4:
            table[int(parts[0])] = (int(parts[1]), parts[2], parts[3])
    return table


def find_claude(table, start):
    """(pid, tty) des naechsten Claude-Vorfahren oder None, wenn er kein Terminal hat."""
    pid = start
    while pid in table and pid > 1:
        ppid, tty, args = table[pid]
        if args.split() and os.path.basename(args.split()[0]) == "claude":
            return None if tty in ("?", "??", "-") else (pid, tty)
        pid = ppid
    return None


def stop_old_watchers(table, claude_pid):
    marker = f"{os.path.basename(__file__)} waechter {claude_pid}"
    for pid, (_, _, args) in table.items():
        if args.endswith(marker):
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass


def start_watcher(claude_pid):
    env = {k: v for k, v in os.environ.items() if k != "OSC7577_TOKEN"}
    return subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "waechter", str(claude_pid)],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True, cwd="/", env=env).pid


def wait_for_exit(pid):
    """Wartet ohne Abfragetakt auf das Ende eines fremden Prozesses."""
    if hasattr(select, "kqueue"):
        event = select.kevent(pid, select.KQ_FILTER_PROC, select.KQ_EV_ADD, select.KQ_NOTE_EXIT)
        select.kqueue().control([event], 1)
    else:
        select.select([os.pidfd_open(pid)], [], [])


def write_tty(tty, data):
    def give_up(*_):
        raise TimeoutError

    signal.signal(signal.SIGALRM, give_up)
    signal.alarm(WRITE_TIMEOUT)
    fd = os.open(f"/dev/{tty}", os.O_WRONLY | os.O_NOCTTY)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)
        signal.alarm(0)


def report_session(payload, env):
    import herdr_env  # erst hier: ein Importfehler bleibt so im fail-open von main()

    token = env.get("OSC7577_TOKEN")
    session = payload.get("session_id")
    cwd = payload.get("cwd")
    if not (token and session and cwd) or payload.get("agent_id"):
        return
    if herdr_env.umgebung() != "hc":  # altes herdr gewinnt, wenn beide gesetzt sind
        return
    table = process_table()
    found = find_claude(table, os.getppid())
    if not found:
        return
    pid, tty = found
    args = process_argv(pid)[1:]
    if "-p" in args or "--print" in args:
        return
    argv = ["/bin/sh", "-c", RESUME_SCRIPT, "claude-fortsetzen", session, *kept_flags(args)]
    if env.get("CLAUDE_CONFIG_DIR"):
        argv = ["/usr/bin/env", f"CLAUDE_CONFIG_DIR={env['CLAUDE_CONFIG_DIR']}", *argv]
    report = build_report(pid, argv, cwd, token, time.time())
    if not report:
        return
    watcher = start_watcher(pid)
    write_tty(tty, report + build_report(watcher, argv, cwd, token, time.time()))
    stop_old_watchers(table, pid)
    time.sleep(SETTLE_SECONDS)


def main():
    try:
        if sys.argv[1:2] == ["waechter"]:
            wait_for_exit(int(sys.argv[2]))
        elif os.environ.get("OSC7577_TOKEN"):
            report_session(json.load(sys.stdin), os.environ)
    except Exception:  # fail-open: eine fehlende Meldung darf keine Sitzung stoeren
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
