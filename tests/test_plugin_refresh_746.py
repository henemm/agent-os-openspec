"""Plugin-Aktualisierung aller Sitzungen (Issue #746).

Spec: docs/specs/feat-746-plugin-aktuell.md (AC-1 bis AC-25), ein Test je AC.

Isolation: Jeder Test baut eine eigene "Welt" unter tmp_path: Fake-HOME mit
`~/.claude/plugins/installed_plugins.json` und `~/.claude/openspec/`, Fake-`claude` und
Fake-`ps` in einem eigenen PATH-Ordner, Fake-`herdr` über `HERDR_BIN_PATH`, Fake-`ssh` über
`OPENSPEC_PLUGIN_REFRESH_SSH`. Jede Fake-Binary schreibt jeden Aufruf als JSON-Zeile in eine
Protokolldatei und antwortet aus einer Fixture-Datei. Das Modul läuft als Subprozess mit
`cwd` in tmp_path und vollständig explizitem Environment; es gibt keine echten Netz-,
herdr-, claude- oder ssh-Aufrufe (die Zusatz-Suchordner für Binaries werden per Env geleert,
weil auf dem Server `/usr/local/bin/claude` existiert).

Vertrag für die Implementierung (von der Spec offen gelassen, hier festgelegt)
==============================================================================

Aufruf
- `python3 core/hooks/plugin_refresh.py update|reload|run [--local-only]|hook`.
  Exit immer 0 (auch bei Fehlern, abgeschaltet, ohne Binaries, bei gehaltener Sperre).
- `hook` liest das Ereignis als JSON von stdin (`hook_event_name`, `session_id`), wie bei
  Claude-Code-Hooks üblich. Ereignisse: `SessionStart`, `Stop`, `UserPromptSubmit`.

Pfade (alle unter `HOME`)
- Installationsliste: `~/.claude/plugins/installed_plugins.json`.
- Sicherungskopie vor dem Aufräumen: im selben Ordner, Dateiname beginnt mit
  `installed_plugins.json.bak` (z. B. `installed_plugins.json.bak-<zeit>`).
- Zustand: `~/.claude/openspec/plugin_refresh.json`, JSON-Objekt mit mindestens
  `target_version` (str, Zielversion N), `arrived_at` (Epoch-Sekunden, Ankunft von N auf
  diesem Rechner), `pending` (bool), `last_run` (Epoch-Sekunden, Start des letzten
  `run`/`reload`, Grundlage der 120-s-Schwelle des Stop-Hooks), `last_check`
  (Epoch-Sekunden, letzter vom SessionStart-Hook ausgelöster `run`; der Hook schreibt ihn
  selbst, bevor er den Lauf startet). Erledigte Schlüssel `(pane, pid, N)` und Merker für
  den Einmal-Hinweis liegen frei wählbar ebenfalls dort; die Tests lesen sie nicht direkt.
- Sperrdatei: `~/.claude/openspec/plugin_refresh.lock`, Inhalt = PID des haltenden Laufs
  (Dezimaltext). Lebt der Prozess (`os.kill(pid, 0)`), endet ein zweiter `run`/`reload`
  sofort mit Exit 0; ist er tot, wird die Sperre übernommen.

Environment
- `OPENSPEC_PLUGIN_REFRESH`: `0`/`false`/`off` schaltet alles ab (Vorrang vor Config),
  jeder andere Wert ändert nichts.
- `OPENSPEC_PLUGIN_REFRESH_NOW`: feste Uhr in Epoch-Sekunden. Ist sie gesetzt, gilt
  `jetzt = NOW + Summe der logischen Wartezeiten`; jede Wiederholungsrunde rückt die logische
  Uhr um 60 s vor.
- `OPENSPEC_PLUGIN_REFRESH_SLEEP`: tatsächlich geschlafene Sekunden je Wiederholungsrunde
  (Default 60; Tests setzen 0).
- `OPENSPEC_PLUGIN_REFRESH_SSH`: absoluter Pfad des ssh-Binaries.
- `OPENSPEC_PLUGIN_REFRESH_BIN_DIRS`: ersetzt die Zusatz-Suchordner für `claude`/`herdr`
  (os.pathsep-getrennt; leerer String = keine Zusatzordner). Ungesetzt gilt der Default
  `~/.local/bin`, `/opt/homebrew/bin`, `/usr/local/bin` (zusätzlich zu PATH).
- `herdr`: zuerst `HERDR_BIN_PATH`, sonst PATH und Zusatzordner. `claude` und `ps`: PATH
  (und für `claude` die Zusatzordner). Prozessstart: `LC_ALL=C ps -o lstart= -p <pid>`,
  gelesen als Ortszeit (`time.strptime(..., "%a %b %d %H:%M:%S %Y")` + `time.mktime`);
  die Tests setzen `TZ=UTC`.
- `CLAUDE_PLUGIN_ROOT`: Ordner der geladenen Plugin-Version; die geladene Version steht in
  `$CLAUDE_PLUGIN_ROOT/.claude-plugin/plugin.json` (`version`). Die installierte Version ist
  die höchste `version` der Einträge unter `agent-os-openspec@*` in der Installationsliste.

Config (nur Standardbibliothek, kein Import von `config_loader`/PyYAML)
- Projektordner = `CLAUDE_PROJECT_DIR`, sonst cwd. Gelesen wird die erste vorhandene Datei
  aus `openspec.yaml`, `config.yaml`, `.openspec.yaml`, daraus nur der Block
  `plugin_refresh:` mit eingerückten Zeilen `schluessel: wert` (true/false/Ganzzahl,
  Kommentare ignoriert). Defaults: `enabled: true`, `prune_stale: true`,
  `check_interval_minutes: 60`, `retry_minutes: 30`.
- Wiederholung: `run` und `reload` prüfen in Runden; solange etwas offen ist, folgt nach
  `OPENSPEC_PLUGIN_REFRESH_SLEEP` Sekunden (logisch 60 s) die nächste Runde, bis
  `retry_minutes` (logische Uhr) seit Laufbeginn vergangen sind. `retry_minutes: 0` = genau
  eine Runde. Die meisten Tests setzen `retry_minutes: 0`.

update
- Marketplace = Teil nach `@` im Schlüssel `agent-os-openspec@<marketplace>`.
- Projekt-Wurzel eines `projectPath` = Teil vor `/.claude/worktrees/`, sonst der Pfad selbst.
  `claude plugin update <id> --scope <scope> --json` läuft mit `cwd` = Projekt-Wurzel.
- Die Ausgabe von `plugin update --json` ist ein JSON-Objekt mit `updateOutcome` und
  `newVersion`; die Zielversion ist die höchste gemeldete `newVersion`.

reload (herdr-Schnittstelle wie gemessen, herdr 0.9.5)
- `herdr agent list` -> `{"result": {"agents": [{agent, agent_status, pane_id, ...}]}}`.
- `herdr pane process-info --pane <id>` -> `result.process_info.foreground_processes[]`;
  maßgeblich ist der Prozess mit `name == "claude"` (sonst der erste).
- `herdr pane read <pane> --source visible --format ansi` -> Schirmtext.
- Die erneute Prüfung direkt vor dem Senden ruft erneut `agent list` und `pane read` auf.
- `herdr pane run <pane> "/reload-plugins --force"` (Text als ein Argument).
- `herdr pane wait-output --match Reloaded --timeout <ms> <pane>`: Exit 0 = Treffer,
  sonst Zeitüberschreitung/Fehler.
- `herdr machine list --json` -> `[{"label", "target", "enabled"}]`.

run über weitere Maschinen
- Je Maschine mit `enabled: true`: ssh an `target` (sonst `label`). Kopie: ein ssh-Aufruf,
  der den Modul-Quelltext (Bytes von `plugin_refresh.py`) über stdin erhält und im
  Kommando `.claude/openspec/plugin_refresh.py` nennt. Start: ein ssh-Aufruf, dessen
  Kommando `plugin_refresh.py run --local-only` enthält (dort losgelöst). Nur ssh, kein scp.

hook
- SessionStart und Stop starten den Lauf losgelöst als
  `[sys.executable, <dieses Modul>, "run"|"reload"]` mit `start_new_session=True` und
  DEVNULL-Streams; der Kindprozess erbt das Environment. Ein fehlschlagender Start
  (z. B. `OSError` von Popen) wird geschluckt.
- UserPromptSubmit gibt den Hinweis als JSON
  `{"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": ...}}`
  auf stdout aus; der Text nennt die installierte Version.

scripts/ship.py
- Neue Funktion `start_plugin_refresh(merged: bool, repo_root=None) -> bool`
  (`repo_root` None = `git rev-parse --show-toplevel`). Startet nur bei `merged` und
  vorhandener `<repo_root>/.claude-plugin/plugin.json` per `subprocess.Popen` den Lauf
  `[<python>, <ship.py-Ordner>/../core/hooks/plugin_refresh.py, "run"]` mit `cwd` = HOME
  (`Path.home()`), `stdin`/`stdout`/`stderr` = `subprocess.DEVNULL`,
  `start_new_session=True`. Fehler beim Start werden geschluckt (Rückgabe False).
  `main()` ruft sie erst nach `merge_pr(...)`, wirksam nur bei `MERGED=yes`.
"""

from __future__ import annotations

import ast
import calendar
import hashlib
import importlib.util
import json
import os
import resource
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
MODULE = REPO / "core" / "hooks" / "plugin_refresh.py"
SHIP = REPO / "scripts" / "ship.py"
PY = sys.executable

MARKET = "testmarkt"
PLUGIN_ID = f"agent-os-openspec@{MARKET}"
NOW = calendar.timegm((2026, 12, 5, 21, 0, 0, 0, 0, 0))
ARRIVED = NOW - 600          # Ankunft von N: 10 min vor "jetzt"
OLD_START = ARRIVED - 3600   # Prozessstart deutlich vor Ankunft + 60 s
RELOAD_TEXT = "/reload-plugins --force"

LINE = "\x1b[38;5;244m" + "─" * 60 + "\x1b[39m"


def _screen(box_lines, above=("\x1b[1m●\x1b[22m Fertig.", "")):
    return "\n".join([*above, LINE, *box_lines, LINE, "  \x1b[2m? for shortcuts\x1b[22m"]) + "\n"


SCREEN_EMPTY = _screen(["❯ "])
SCREEN_TYPED = _screen(["❯ hallo welt"])
SCREEN_DIM = _screen(["❯ \x1b[2mTry \"refactor main.py\"\x1b[22m"])
SCREEN_MENU = "\n".join([
    LINE, "Do you want to make this edit to x.py?", " ❯ 1. Yes", "   2. No", LINE,
    "Esc to cancel",
]) + "\n"
SCREEN_MULTI = _screen(["❯ ", "  zweite Zeile"])


def lstart(epoch: float) -> str:
    """Ausgabeformat von `LC_ALL=C ps -o lstart=` (UTC, die Tests setzen TZ=UTC)."""
    return time.strftime("%a %b %e %H:%M:%S %Y", time.gmtime(epoch))


# --------------------------------------------------------------------------- Fakes

FAKE_CLAUDE = r'''#!__PY__
import json, os, sys, time
LOG = __LOG__
FX = __FX__
args = sys.argv[1:]
with open(LOG, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"args": args, "cwd": os.getcwd()}) + "\n")
try:
    fx = json.load(open(FX, encoding="utf-8"))
except Exception:
    fx = {}
if args[:3] == ["plugin", "marketplace", "update"]:
    time.sleep(float(fx.get("marketplace_sleep", 0)))
    release = fx.get("marketplace_release")
    if release:  # #816: blockiert, bis der Test die Freigabedatei anlegt (max 60 s)
        end = time.time() + 60
        while not os.path.exists(release) and time.time() < end:
            time.sleep(0.05)
    print("Successfully updated marketplace")
    sys.exit(0)
if args[:2] == ["plugin", "update"]:
    target = fx.get("modify_installed")
    if target:
        data = json.load(open(target, encoding="utf-8"))
        data["fremd"] = "ja"
        with open(target, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
    garbage = fx.get("garbage_installed")
    if garbage:  # #751: claude hinterlaesst eine ungueltige Datei
        with open(garbage, "w", encoding="utf-8") as fh:
            fh.write("{kein json")
    print(json.dumps({"updateOutcome": fx.get("outcome", "updated"),
                      "oldVersion": "4.34.0",
                      "newVersion": fx.get("version", "4.35.0")}))
    sys.exit(0)
sys.exit(1)
'''

FAKE_HERDR = r'''#!__PY__
# Fake der Herdr-App `hc` (#1358): ls --json, get --json, keys, attach --observe, read --json,
# machine ls --json.
import json, os, sys
LOG = __LOG__
FX = __FX__
CNT = __CNT__
args = sys.argv[1:]
try:
    fx = json.load(open(FX, encoding="utf-8"))
except Exception:
    fx = {}
try:
    cnt = json.load(open(CNT, encoding="utf-8"))
except Exception:
    cnt = {}


def save():
    with open(CNT, "w", encoding="utf-8") as fh:
        json.dump(cnt, fh)


def nxt(key, seq):
    """Liste = Folge je Aufruf (letzter Wert bleibt), sonst fester Wert."""
    i = cnt.get(key, 0)
    cnt[key] = i + 1
    save()
    if isinstance(seq, list):
        return seq[min(i, len(seq) - 1)] if seq else None
    return seq


def log(extra=None):
    entry = {"args": args}
    entry.update(extra or {})
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")


head = args[:1]
pane = args[1] if len(args) > 1 else None
snaps = fx.get("agent_list", [])
if head == ["ls"]:
    log()
    snap = nxt("ls", snaps) or []
    terms = [{"address": a["pane_id"], "agent": "claude-code", "status": a["agent_status"],
              "cwd": a.get("cwd", "/tmp/projekt")} for a in snap]
    terms += [{"address": m + "/t1", "agent": "claude-code", "status": "done", "cwd": "/x"}
              for m in fx.get("remote", [])]
    terms.append({"address": "t99", "agent": "sh", "status": None, "cwd": "/x"})
    print(json.dumps({"terminals": terms, "machines": [], "hidden_finished": 0}))
elif head == ["get"]:
    log()
    n = cnt.get("get:" + pane, 0)
    cnt["get:" + pane] = n + 1
    save()
    snap = snaps[min(n, len(snaps) - 1)] if isinstance(snaps, list) and snaps else []
    status = next((a["agent_status"] for a in snap if a["pane_id"] == pane), None)
    pid = fx.get("procs", {}).get(pane)
    print(json.dumps({"address": pane, "pid": pid, "status": {"state": status}}))
elif head == ["keys"]:
    keys = args[2:]
    typed = cnt.get("typed:" + pane, "")
    if keys == ["enter"]:
        log({"typed": typed})
        cnt["typed:" + pane] = ""
    elif keys and all(k == "backspace" for k in keys):
        log()
        cnt["typed:" + pane] = typed[:-len(keys)] if len(keys) <= len(typed) else ""
    else:
        log()
        cnt["typed:" + pane] = typed + "".join(" " if k == "space" else k for k in keys)
    save()
elif head == ["attach"]:
    log()
    text = nxt("read:" + str(pane), fx.get("screens", {}).get(pane, ""))
    typed = cnt.get("typed:" + pane, "")
    if typed and text:
        i = text.index("\u276f") if "\u276f" in text else -1
        if i >= 0:
            text = text[:i + 2] + typed + text[i + 2:]
    sys.stdout.write(text or "")
elif head == ["read"]:
    log()
    hit = fx.get("wait", {}).get(pane, "match") == "match" and cnt.get("typed:" + pane, "") == ""
    print(json.dumps({"complete": True, "text": "Reloaded 3 plugins" if hit else ""}))
elif head == ["machine"]:
    log()
    print(json.dumps({"machines": fx.get("machines", [])}))
else:
    sys.exit(2)
'''

FAKE_PS = r'''#!__PY__
import json, sys
FX = __FX__
LOG = __LOG__
args = sys.argv[1:]
with open(LOG, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"args": args}) + "\n")
try:
    table = json.load(open(FX, encoding="utf-8"))
except Exception:
    table = {}
pid = args[args.index("-p") + 1] if "-p" in args and args.index("-p") + 1 < len(args) else None
value = table.get(str(pid)) if pid is not None else None
if not value:
    sys.exit(1)
print(value)
'''

FAKE_SSH = r'''#!__PY__
import hashlib, json, sys
LOG = __LOG__
args = sys.argv[1:]
try:
    data = sys.stdin.buffer.read()
except Exception:
    data = b""
with open(LOG, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"args": args, "stdin_sha": hashlib.sha256(data).hexdigest(),
                         "stdin_len": len(data)}) + "\n")
'''


def _fake(path: Path, template: str, **paths: Path) -> None:
    text = template.replace("__PY__", PY)
    for key, value in paths.items():
        text = text.replace(f"__{key.upper()}__", repr(str(value)))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


def _agent(pane: str, status: str = "idle") -> dict:
    return {"agent": "claude", "agent_status": status, "pane_id": pane,
            "cwd": "/tmp/projekt", "tab_id": "t1", "workspace_id": "w1",
            "agent_session": {"value": f"sess-{pane}"}}


class World:
    """Fake-HOME, Fake-Binaries, Fixtures und Protokolle für einen Modullauf."""

    def __init__(self, base: Path):
        self.root = base
        base.mkdir(parents=True, exist_ok=True)
        self.home = base / "home"
        (self.home / ".claude" / "plugins").mkdir(parents=True)
        (self.home / ".claude" / "openspec").mkdir(parents=True)
        self.bin = base / "bin"
        self.bin.mkdir()
        self.logs = base / "logs"
        self.logs.mkdir()
        self.fx = base / "fx"
        self.fx.mkdir()
        self.claude_log = self.logs / "claude.jsonl"
        self.herdr_log = self.logs / "herdr.jsonl"
        self.ssh_log = self.logs / "ssh.jsonl"
        self.ps_log = self.logs / "ps.jsonl"
        self.claude_fx = self.fx / "claude.json"
        self.herdr_fx = self.fx / "herdr.json"
        self.herdr_cnt = self.fx / "herdr_counter.json"
        self.ps_fx = self.fx / "ps.json"
        self.herdr_bin = base / "herdr-bin" / "herdr"
        self.ssh_bin = base / "ssh-bin" / "ssh"
        _fake(self.bin / "claude", FAKE_CLAUDE, log=self.claude_log, fx=self.claude_fx)
        _fake(self.bin / "ps", FAKE_PS, log=self.ps_log, fx=self.ps_fx)
        _fake(self.herdr_bin, FAKE_HERDR, log=self.herdr_log, fx=self.herdr_fx, cnt=self.herdr_cnt)
        _fake(self.ssh_bin, FAKE_SSH, log=self.ssh_log)
        self.installed = self.home / ".claude" / "plugins" / "installed_plugins.json"
        self.state = self.home / ".claude" / "openspec" / "plugin_refresh.json"
        self.lock = self.home / ".claude" / "openspec" / "plugin_refresh.lock"
        self.set_config()
        self.set_claude()
        self.set_herdr()
        self.set_ps({})

    # ---- Fixtures
    def set_config(self, **values) -> None:
        cfg = {"enabled": True, "prune_stale": True, "check_interval_minutes": 60,
               "retry_minutes": 0}
        cfg.update(values)
        lines = ["project:", "  name: testprojekt", "plugin_refresh:"]
        for key, value in cfg.items():
            if isinstance(value, bool):
                value = "true" if value else "false"
            lines.append(f"  {key}: {value}")
        (self.root / "config.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def set_claude(self, **values) -> None:
        self.claude_fx.write_text(json.dumps(values), encoding="utf-8")

    def set_herdr(self, agent_list=None, procs=None, screens=None, wait=None, machines=None):
        self.herdr_fx.write_text(json.dumps({
            "agent_list": agent_list if agent_list is not None else [[]],
            "procs": procs or {}, "screens": screens or {}, "wait": wait or {},
            "machines": machines or [],
        }), encoding="utf-8")
        if self.herdr_cnt.exists():
            self.herdr_cnt.unlink()

    def set_ps(self, table: dict) -> None:
        self.ps_fx.write_text(json.dumps({str(k): v for k, v in table.items()}), encoding="utf-8")

    def entry(self, scope: str, path=None, version: str = "4.34.0") -> dict:
        e = {"scope": scope,
             "installPath": str(self.home / ".claude" / "plugins" / "cache" / MARKET
                                / "agent-os-openspec" / version),
             "version": version, "installedAt": "2026-11-01T10:00:00.000Z",
             "lastUpdated": "2026-11-20T10:00:00.000Z", "gitCommitSha": "abc1234"}
        if path is not None:
            e["projectPath"] = str(path)
        return e

    def write_installed(self, entries: list, extra_plugins=None) -> None:
        plugins = {PLUGIN_ID: entries}
        plugins.update(extra_plugins or {})
        self.installed.write_text(json.dumps({"version": 2, "plugins": plugins}, indent=2),
                                  encoding="utf-8")

    def write_state(self, **fields) -> None:
        data = {"target_version": "4.35.0", "arrived_at": ARRIVED, "pending": False}
        data.update(fields)
        self.state.write_text(json.dumps(data), encoding="utf-8")

    def read_state(self) -> dict:
        return json.loads(self.state.read_text(encoding="utf-8"))

    def sessions(self, panes: dict, status: str = "idle", screen: str = SCREEN_EMPTY,
                 start: float = OLD_START) -> None:
        """panes: {pane_id: pid}; alle mit gleichem Status, Schirm und Prozessstart."""
        self.set_herdr(agent_list=[[_agent(p, status) for p in panes]], procs=panes,
                       screens={p: screen for p in panes})
        self.set_ps({pid: lstart(start) for pid in panes.values()})

    # ---- Protokolle
    @staticmethod
    def _read(path: Path) -> list:
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]

    def claude_calls(self) -> list:
        return self._read(self.claude_log)

    def herdr_calls(self) -> list:
        return [c["args"] for c in self._read(self.herdr_log)]

    def ssh_calls(self) -> list:
        return self._read(self.ssh_log)

    def runs(self) -> list:
        return [(c["args"][1], c.get("typed")) for c in self._read(self.herdr_log)
                if c["args"][:1] == ["keys"] and c["args"][2:] == ["enter"]]

    def run_panes(self) -> list:
        return [r[0] for r in self.runs()]

    def count(self, head: list) -> int:
        return sum(1 for a in self.herdr_calls() if a[:len(head)] == head)

    def clear_logs(self) -> None:
        for p in (self.claude_log, self.herdr_log, self.ssh_log, self.ps_log):
            if p.exists():
                p.unlink()

    # ---- Aufruf
    def env(self, **extra) -> dict:
        env = {
            "HOME": str(self.home), "PATH": str(self.bin), "TZ": "UTC", "LC_ALL": "C",
            "HC_TERMINAL_ID": "p-own", "OPENSPEC_PLUGIN_REFRESH_HC": str(self.herdr_bin), "OPENSPEC_PLUGIN_REFRESH_WAIT_MS": "1500",
            "OPENSPEC_PLUGIN_REFRESH": "1",
            "OPENSPEC_PLUGIN_REFRESH_SSH": str(self.ssh_bin),
            "OPENSPEC_PLUGIN_REFRESH_BIN_DIRS": "",
            "OPENSPEC_PLUGIN_REFRESH_NOW": str(NOW),
            "OPENSPEC_PLUGIN_REFRESH_SLEEP": "0",
            "CLAUDE_PROJECT_DIR": str(self.root),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        for key, value in extra.items():
            if value is None:
                env.pop(key, None)
            else:
                env[key] = str(value)
        return env

    def run(self, *args, stdin: str = "", timeout: float = 60, preexec=None, **env):
        return subprocess.run([PY, str(MODULE), *args], cwd=str(self.root), env=self.env(**env),
                              input=stdin, capture_output=True, text=True, timeout=timeout,
                              preexec_fn=preexec)

    def hook(self, event: str, session: str = "s1", **env):
        payload = json.dumps({"hook_event_name": event, "session_id": session,
                              "cwd": str(self.root), "prompt": "hallo"})
        return self.run("hook", stdin=payload, **env)


def wait_for(pred, timeout: float = 10.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if pred():
            return True
        time.sleep(0.1)
    return bool(pred())


def ok(res) -> None:
    assert res.returncode == 0, f"Exit {res.returncode}\nstdout={res.stdout}\nstderr={res.stderr}"


@pytest.fixture
def world(tmp_path) -> World:
    return World(tmp_path / "w")


def _reload_world(world: World) -> World:
    world.write_installed([world.entry("user", version="4.35.0")])
    world.write_state()
    return world


# --------------------------------------------------------------------------- AC-1 .. AC-5


def test_update_once_per_root_and_scope(world, tmp_path):
    """AC-1. GIVEN Installationsliste mit mehreren Einträgen (zwei mit gleicher Wurzel und
    gleichem Scope, Worktree-Pfad unter derselben Wurzel, user-Eintrag ohne Pfad)
    WHEN `update` THEN zuerst `plugin marketplace update <m>`, dann je (Wurzel, Scope) genau
    ein `plugin update <id> --scope <s> --json` (cwd = Wurzel) und genau einer für user."""
    root1 = tmp_path / "proj1"
    wt = root1 / ".claude" / "worktrees" / "wt1"
    root2 = tmp_path / "proj2"
    for p in (root1, wt, root2):
        p.mkdir(parents=True, exist_ok=True)
    world.write_installed([
        world.entry("user"),
        world.entry("project", root1),
        world.entry("project", root1),
        world.entry("local", root1),
        world.entry("local", wt),
        world.entry("project", root2),
    ], extra_plugins={"anderes@x": [{"scope": "user", "version": "1.0.0", "installPath": "/x"}]})

    res = world.run("update")
    ok(res)
    calls = world.claude_calls()
    assert calls, "Fake-claude wurde nicht aufgerufen"
    assert calls[0]["args"] == ["plugin", "marketplace", "update", MARKET]
    assert sum(1 for c in calls if c["args"][:3] == ["plugin", "marketplace", "update"]) == 1

    updates = [c for c in calls if c["args"][:2] == ["plugin", "update"]]
    for c in updates:
        assert c["args"][2] == PLUGIN_ID, c
        assert "--json" in c["args"], c
    def scope(c):
        a = c["args"]
        return a[a.index("--scope") + 1]
    seen = sorted((scope(c), c["cwd"]) for c in updates if scope(c) != "user")
    assert seen == sorted([("project", str(root1)), ("local", str(root1)),
                           ("project", str(root2))]), seen
    assert sum(1 for c in updates if scope(c) == "user") == 1
    assert len(updates) == 4


def test_prune_removes_only_missing_paths_with_backup(world, tmp_path):
    """AC-2. GIVEN Einträge mit fehlendem `projectPath`, `prune_stale` an WHEN `update`
    THEN genau diese Einträge entfernt, Sicherungskopie (Originalinhalt) vorhanden, übrige
    Einträge und user-Eintrag unverändert."""
    live = tmp_path / "live"
    live.mkdir()
    keep = [world.entry("user"), world.entry("project", live), world.entry("local", live)]
    stale = [world.entry("local", tmp_path / "weg1" / ".claude" / "worktrees" / "a"),
             world.entry("project", tmp_path / "weg2")]
    world.write_installed([keep[0], stale[0], keep[1], stale[1], keep[2]])
    original = world.installed.read_bytes()

    ok(world.run("update"))
    data = json.loads(world.installed.read_text(encoding="utf-8"))
    assert data["version"] == 2
    assert data["plugins"][PLUGIN_ID] == keep
    backups = list(world.installed.parent.glob("installed_plugins.json.bak*"))
    assert backups, "keine Sicherungskopie"
    assert any(b.read_bytes() == original for b in backups)
    assert not any(c["cwd"].startswith(str(tmp_path / "weg")) for c in world.claude_calls())


def test_prune_skips_when_file_changed(world, tmp_path):
    """#751 AC-1. GIVEN Fake-claude schreibt die Installationsliste während `plugin update`
    neu WHEN `update` THEN bleibt die Änderung von claude erhalten UND der verwaiste Eintrag
    wird im selben Lauf entfernt; Sicherungskopie der frisch gelesenen Fassung, Exit 0."""
    live = tmp_path / "live"
    live.mkdir()
    stale = world.entry("project", tmp_path / "weg")
    keep = [world.entry("user"), world.entry("project", live)]
    world.write_installed([keep[0], keep[1], stale])
    world.set_claude(modify_installed=str(world.installed))

    res = world.run("update")
    ok(res)
    assert any(c["args"][:2] == ["plugin", "update"] for c in world.claude_calls())
    data = json.loads(world.installed.read_text(encoding="utf-8"))
    assert data.get("fremd") == "ja", "Änderung von claude überschrieben"
    assert data["plugins"][PLUGIN_ID] == keep, "verwaister Eintrag nicht im selben Lauf entfernt"
    backups = list(world.installed.parent.glob("installed_plugins.json.bak*"))
    assert backups, "keine Sicherungskopie"
    assert any(json.loads(b.read_text(encoding="utf-8")).get("fremd") == "ja"
               and stale in json.loads(b.read_text(encoding="utf-8"))["plugins"][PLUGIN_ID]
               for b in backups), "Sicherungskopie ist nicht die frisch gelesene Fassung"
    assert "Traceback" not in res.stderr


def test_751_prune_skips_when_changed_after_read(world, tmp_path, monkeypatch):
    """#751 AC-3. GIVEN die Datei ändert sich zwischen dem Lesen (Argument von
    `prune_stale`) und dem Schreiben WHEN der Aufräumschritt schreiben will THEN schreibt er
    nicht, die fremde Änderung bleibt erhalten, keine Sicherungskopie."""
    live = tmp_path / "live"
    live.mkdir()
    stale = world.entry("project", tmp_path / "weg")
    world.write_installed([world.entry("user"), world.entry("project", live), stale])
    read_bytes = world.installed.read_bytes()
    data = json.loads(read_bytes)
    data["fremd"] = "ja"
    world.installed.write_text(json.dumps(data), encoding="utf-8")
    changed = world.installed.read_bytes()

    monkeypatch.setenv("HOME", str(world.home))
    mod = _load_module()
    mod.prune_stale(read_bytes)
    assert world.installed.read_bytes() == changed, "trotz Änderung von außen geschrieben"
    assert not list(world.installed.parent.glob("installed_plugins.json.bak*"))


def test_751_invalid_file_after_update_untouched(world, tmp_path):
    """#751 AC-4. GIVEN claude hinterlässt nach dem Update eine ungültige Installationsliste
    WHEN `update` THEN bleibt die Datei unangetastet, kein Traceback, Exit 0."""
    live = tmp_path / "live"
    live.mkdir()
    world.write_installed([world.entry("user"), world.entry("project", live),
                           world.entry("project", tmp_path / "weg")])
    world.set_claude(garbage_installed=str(world.installed))

    res = world.run("update")
    ok(res)
    assert world.installed.read_text(encoding="utf-8") == "{kein json"
    assert not list(world.installed.parent.glob("installed_plugins.json.bak*"))
    assert "Traceback" not in res.stderr


def test_prune_disabled_switch(world, tmp_path):
    """AC-4. GIVEN `prune_stale: false` WHEN `update` THEN Installationsliste byte-identisch,
    keine Sicherungskopie, Updates laufen trotzdem."""
    live = tmp_path / "live"
    live.mkdir()
    world.write_installed([world.entry("user"), world.entry("project", live),
                           world.entry("project", tmp_path / "weg")])
    world.set_config(prune_stale=False)
    before = world.installed.read_bytes()

    ok(world.run("update"))
    assert world.installed.read_bytes() == before
    assert not list(world.installed.parent.glob("installed_plugins.json.bak*"))
    assert any(c["args"][:2] == ["plugin", "update"] for c in world.claude_calls())


def test_state_target_version_and_arrival(world):
    """AC-5. GIVEN Update meldet `newVersion` N WHEN `update` abgeschlossen THEN Zustand
    enthält Zielversion N und Ankunftszeit; gleiche Version erneut -> Ankunft unverändert,
    höhere Version -> Ankunft neu gesetzt."""
    world.write_installed([world.entry("user")])
    world.set_claude(version="4.35.0")
    ok(world.run("update", OPENSPEC_PLUGIN_REFRESH_NOW=NOW))
    st = world.read_state()
    assert st["target_version"] == "4.35.0"
    assert float(st["arrived_at"]) == pytest.approx(NOW, abs=1)

    world.set_claude(version="4.35.0", outcome="up_to_date")
    ok(world.run("update", OPENSPEC_PLUGIN_REFRESH_NOW=NOW + 1000))
    st = world.read_state()
    assert st["target_version"] == "4.35.0"
    assert float(st["arrived_at"]) == pytest.approx(NOW, abs=1)

    world.set_claude(version="4.36.0")
    ok(world.run("update", OPENSPEC_PLUGIN_REFRESH_NOW=NOW + 2000))
    st = world.read_state()
    assert st["target_version"] == "4.36.0"
    assert float(st["arrived_at"]) == pytest.approx(NOW + 2000, abs=1)


# --------------------------------------------------------------------------- AC-6 .. AC-13


def test_reload_decision_by_process_start(world):
    """AC-6. GIVEN Sitzungen mit Prozessstart vor Ankunft + 60 s, nach Ankunft + 60 s,
    unbekannt (ps leer) und zwischen Ankunft und Ankunft + 60 s WHEN `reload` THEN neu
    geladen wird die erste, die unbekannte und die Grenzfall-Sitzung, nicht die spätere."""
    _reload_world(world)
    panes = {"p1": 101, "p2": 102, "p3": 103, "p4": 104}
    world.set_herdr(agent_list=[[_agent(p) for p in panes]], procs=panes,
                    screens={p: SCREEN_EMPTY for p in panes})
    world.set_ps({101: lstart(ARRIVED - 3600), 102: lstart(ARRIVED + 120),
                  104: lstart(ARRIVED + 30)})

    ok(world.run("reload"))
    assert sorted(world.run_panes()) == ["p1", "p3", "p4"]


def test_reload_key_only_once(world):
    """AC-7. GIVEN Sitzung erfolgreich neu geladen WHEN `reload` erneut THEN kein weiterer
    Befehl; neuer pid oder neue Zielversion N machen sie wieder offen."""
    _reload_world(world)
    world.sessions({"p1": 101})
    ok(world.run("reload"))
    assert world.run_panes() == ["p1"]

    ok(world.run("reload"))
    assert world.run_panes() == ["p1"], "zweiter Befehl trotz erledigtem Schlüssel"

    world.set_herdr(agent_list=[[_agent("p1")]], procs={"p1": 202},
                    screens={"p1": SCREEN_EMPTY})
    world.set_ps({202: lstart(OLD_START)})
    ok(world.run("reload"))
    assert world.run_panes() == ["p1", "p1"], "neuer pid gilt nicht als offen"

    st = world.read_state()
    st["target_version"] = "4.36.0"
    st["arrived_at"] = NOW - 300
    world.state.write_text(json.dumps(st), encoding="utf-8")
    ok(world.run("reload"))
    assert world.run_panes() == ["p1", "p1", "p1"], "neue Version gilt nicht als offen"


def test_send_only_when_idle_or_done(world):
    """AC-8. GIVEN Sitzungen working, blocked, idle, done mit leerer Box WHEN `reload`
    THEN nie in working/blocked, genau einmal in idle und done."""
    _reload_world(world)
    status = {"p-work": "working", "p-block": "blocked", "p-idle": "idle", "p-done": "done"}
    pids = {p: 100 + i for i, p in enumerate(status)}
    world.set_herdr(agent_list=[[_agent(p, s) for p, s in status.items()]], procs=pids,
                    screens={p: SCREEN_EMPTY for p in status})
    world.set_ps({pid: lstart(OLD_START) for pid in pids.values()})

    ok(world.run("reload"))
    panes = world.run_panes()
    assert sorted(panes) == ["p-done", "p-idle"]
    assert world.read_state().get("pending") is True


def test_input_box_positive_check_cases(world):
    """AC-9. GIVEN Schirme (a) leere Box, (b) getippter Text, (c) nur gedimmter Vorschlag,
    (d) Menü ohne `❯`-Box, (e) mehrzeilige Eingabe WHEN `reload` THEN nur (a) und (c)
    bekommen `pane run`; (b), (d), (e) bleiben offen (`pending`)."""
    _reload_world(world)
    screens = {"pa": SCREEN_EMPTY, "pb": SCREEN_TYPED, "pc": SCREEN_DIM,
               "pd": SCREEN_MENU, "pe": SCREEN_MULTI}
    pids = {p: 300 + i for i, p in enumerate(screens)}
    world.set_herdr(agent_list=[[_agent(p) for p in screens]], procs=pids, screens=screens)
    world.set_ps({pid: lstart(OLD_START) for pid in pids.values()})

    ok(world.run("reload"))
    assert sorted(world.run_panes()) == ["pa", "pc"]
    assert world.read_state().get("pending") is True


def test_own_pane_never_touched(world):
    """AC-10. GIVEN eigene Pane (`HERDR_PANE_ID`) idle mit leerer Box und offenem Schlüssel,
    dazu eine Kontrollsitzung WHEN `reload` THEN die eigene Pane bekommt weder `pane run`
    noch `pane read` noch `pane process-info`; die Kontrollsitzung bekommt den Befehl."""
    _reload_world(world)
    world.sessions({"p-own": 501, "p-other": 502})

    ok(world.run("reload", HC_TERMINAL_ID="p-own"))
    assert world.run_panes() == ["p-other"]
    for args in world.herdr_calls():
        if args[:1] == ["pane"]:
            assert "p-own" not in args, args


def test_recheck_right_before_send(world):
    """AC-11. GIVEN erstes Lesen idle + leere Box, zweites Lesen direkt vor dem Senden
    working (p1) bzw. getippter Text (p2) WHEN `reload` THEN kein Senden, Schlüssel offen."""
    _reload_world(world)
    pids = {"p1": 601, "p2": 602}
    world.set_herdr(
        agent_list=[[_agent("p1"), _agent("p2")],
                    [_agent("p1", "working"), _agent("p2")]],
        procs=pids,
        screens={"p1": SCREEN_EMPTY, "p2": [SCREEN_EMPTY, SCREEN_TYPED]})
    world.set_ps({601: lstart(OLD_START), 602: lstart(OLD_START)})

    ok(world.run("reload"))
    assert world.runs() == []
    assert world.count(["get"]) >= 2, "Status vor dem Senden nicht erneut geprüft"
    reads_p2 = [a for a in world.herdr_calls() if a[:1] == ["attach"] and "p2" in a]
    assert len(reads_p2) >= 2, "Eingabebox vor dem Senden nicht erneut gelesen"
    assert world.read_state().get("pending") is True


def test_sent_text_is_exact_command(world):
    """AC-12. GIVEN geeignete Sitzung WHEN gesendet THEN einziger `pane run`-Text ist exakt
    `/reload-plugins --force`; kein anderer Tipp-/Sendeaufruf im herdr-Protokoll."""
    _reload_world(world)
    world.sessions({"p1": 701})

    ok(world.run("reload"))
    assert world.runs() == [("p1", RELOAD_TEXT)]
    keys = [a for a in world.herdr_calls() if a[:1] == ["keys"]]
    typed = "".join(" " if k == "space" else k for a in keys for k in a[2:] if k != "enter")
    assert typed == RELOAD_TEXT and keys[-1] == ["keys", "p1", "enter"]
    allowed = {"ls", "get", "keys", "attach", "read", "machine"}
    for args in world.herdr_calls():
        assert args[0] in allowed, f"unerwarteter hc-Aufruf: {args}"  # nie `send`, nie `run`
    assert world.count(["read"]) >= 1, "kein Warten auf Reloaded"


def test_success_check_reloaded(world):
    """AC-13. GIVEN `wait-output` meldet Treffer (p-hit) bzw. Zeitüberschreitung (p-to)
    WHEN `reload` THEN nur p-hit gilt als erledigt; p-to bleibt offen, `pending` gesetzt
    und bekommt beim nächsten Lauf erneut den Befehl."""
    _reload_world(world)
    pids = {"p-hit": 801, "p-to": 802}
    world.set_herdr(agent_list=[[_agent(p) for p in pids]], procs=pids,
                    screens={p: SCREEN_EMPTY for p in pids},
                    wait={"p-hit": "match", "p-to": "timeout"})
    world.set_ps({801: lstart(OLD_START), 802: lstart(OLD_START)})

    ok(world.run("reload"))
    assert sorted(world.run_panes()) == ["p-hit", "p-to"]
    assert world.read_state().get("pending") is True

    ok(world.run("reload"))
    panes = world.run_panes()
    assert panes.count("p-hit") == 1
    assert panes.count("p-to") == 2


# --------------------------------------------------------------------------- AC-14 .. AC-15


def test_pending_retry_until_retry_minutes(tmp_path):
    """AC-14. GIVEN offene, nicht sendbare Sitzung im `run --local-only` mit
    `retry_minutes: 3`, Uhr per `OPENSPEC_PLUGIN_REFRESH_NOW`, Schlaf 0 WHEN Zeit (logisch,
    60 s je Runde) fortschreitet THEN wird je Runde erneut geprüft, sobald idle genau einmal
    gesendet; bleibt sie nicht sendbar, endet der Lauf nach `retry_minutes` mit `pending`."""
    # Fall 1: zwei Runden working, dann idle
    w1 = World(tmp_path / "w1")
    _reload_world(w1)
    w1.set_config(retry_minutes=3)
    w1.set_claude(version="4.35.0", outcome="up_to_date")
    w1.set_herdr(agent_list=[[_agent("p1", "working")], [_agent("p1", "working")],
                             [_agent("p1", "idle")]],
                 procs={"p1": 901}, screens={"p1": SCREEN_EMPTY})
    w1.set_ps({901: lstart(OLD_START)})
    t0 = time.time()
    ok(w1.run("run", "--local-only", timeout=60))
    assert time.time() - t0 < 30, "Wartezeit nicht über OPENSPEC_PLUGIN_REFRESH_SLEEP steuerbar"
    assert w1.runs() == [("p1", RELOAD_TEXT)]
    assert w1.count(["ls", "--json"]) >= 3, "keine Wiederholung bis die Sitzung idle war"

    # Fall 2: bleibt working -> Ende nach retry_minutes mit pending
    w2 = World(tmp_path / "w2")
    _reload_world(w2)
    w2.set_config(retry_minutes=3)
    w2.set_claude(version="4.35.0", outcome="up_to_date")
    w2.set_herdr(agent_list=[[_agent("p1", "working")]], procs={"p1": 902},
                 screens={"p1": SCREEN_EMPTY})
    w2.set_ps({902: lstart(OLD_START)})
    t0 = time.time()
    ok(w2.run("run", "--local-only", timeout=60))
    assert time.time() - t0 < 30
    assert w2.runs() == []
    rounds = w2.count(["ls", "--json"])
    assert 3 <= rounds <= 4, f"{rounds} Runden statt alle 60 s über 3 min"
    assert w2.read_state().get("pending") is True


def test_run_over_machines_via_ssh(tmp_path):
    """AC-15 (#1358). GIVEN `hc machine ls --json` mit verbundener (imac) und getrennter (altmac)
    Maschine, Fake-ssh über `OPENSPEC_PLUGIN_REFRESH_SSH` WHEN `run` THEN Modul per ssh nach
    `~/.claude/openspec/plugin_refresh.py` auf imac kopiert und dort `run --local-only`
    gestartet, altmac unberührt; mit `--local-only` kein ssh und kein `machine list`."""
    w = World(tmp_path / "w")
    _reload_world(w)
    w.set_claude(version="4.35.0", outcome="up_to_date")
    w.set_herdr(agent_list=[[]], machines=[
        {"name": "imac", "target": "imac", "state": "connected"},
        {"name": "altmac", "target": "altmac", "state": "disconnected"}])
    module_sha = hashlib.sha256(MODULE.read_bytes()).hexdigest() if MODULE.exists() else "-"

    ok(w.run("run"))

    def imac_calls():
        return [c for c in w.ssh_calls() if "imac" in c["args"]]

    def copied():
        return any(c["stdin_sha"] == module_sha
                   and ".claude/openspec/plugin_refresh.py" in " ".join(c["args"])
                   for c in imac_calls())

    def started():
        return any("plugin_refresh.py run --local-only" in " ".join(c["args"])
                   for c in imac_calls())

    assert wait_for(lambda: copied() and started()), w.ssh_calls()
    time.sleep(0.5)
    for c in w.ssh_calls():
        assert "altmac" not in " ".join(c["args"]), c

    w.clear_logs()
    ok(w.run("run", "--local-only"))
    time.sleep(1.0)
    assert w.ssh_calls() == []
    assert w.count(["machine", "ls", "--json"]) == 0
    assert w.count(["ls", "--json"]) >= 1, "lokaler Neuladen-Schritt fehlt"


# --------------------------------------------------------------------------- AC-16 .. AC-19


def test_hook_session_start_throttled(tmp_path):
    """AC-16. GIVEN `check_interval_minutes: 60` WHEN SessionStart-Hook zweimal innerhalb
    60 min THEN nur der erste startet losgelöst `run` (ohne darauf zu warten), der zweite
    nicht, nach Ablauf wieder; bei `check_interval_minutes: 0` nie; Exit 0 ohne Ausgabe."""
    w = World(tmp_path / "w")
    _reload_world(w)
    # #816: Freigabe-Schalter statt Wanduhr. Das Fake-claude blockiert beim
    # marketplace update, bis der Test die Freigabedatei anlegt; ein wartender
    # Hook liefe gegen die Testgrenze (TimeoutExpired) und waere rot.
    release = tmp_path / "marketplace.release"
    w.set_claude(version="4.35.0", outcome="up_to_date",
                 marketplace_release=str(release))

    def markets():
        return sum(1 for c in w.claude_calls()
                   if c["args"][:3] == ["plugin", "marketplace", "update"])

    try:
        res = w.hook("SessionStart", OPENSPEC_PLUGIN_REFRESH_NOW=NOW, timeout=30)
        ok(res)
        assert res.stdout.strip() == ""
        assert not release.exists() and w.count(["ls", "--json"]) == 0, \
            "Hook kehrte erst nach dem Ende des Laufs zurueck (wartet auf den Subprozess)"
        assert wait_for(lambda: markets() == 1, timeout=30), "kein losgelöster run gestartet"
    finally:
        release.write_text("")
    # Lauf zu Ende kommen lassen (danach ruft er agent list), Sperre frei
    assert wait_for(lambda: w.count(["ls", "--json"]) >= 1, timeout=30)
    time.sleep(1.0)

    ok(w.hook("SessionStart", OPENSPEC_PLUGIN_REFRESH_NOW=NOW + 600))
    time.sleep(2.0)
    assert markets() == 1, "zweiter SessionStart innerhalb 60 min nicht gedrosselt"

    ok(w.hook("SessionStart", OPENSPEC_PLUGIN_REFRESH_NOW=NOW + 3700))
    assert wait_for(lambda: markets() == 2), "nach Ablauf des Intervalls kein neuer Lauf"

    w0 = World(tmp_path / "w0")
    _reload_world(w0)
    w0.set_config(check_interval_minutes=0)
    res = w0.hook("SessionStart")
    ok(res)
    assert res.stdout.strip() == ""
    time.sleep(2.0)
    assert w0.claude_calls() == [] and w0.herdr_calls() == []


def test_hook_stop_pending_threshold(tmp_path):
    """AC-17. GIVEN `pending` gesetzt und letzter Lauf älter als 120 s bzw. jünger, oder
    `pending` nicht gesetzt WHEN Stop-Hook THEN nur im ersten Fall losgelöst `reload`
    (herdr `agent list`, kein claude-Update), sonst nichts; Exit 0 ohne Ausgabe."""
    old = World(tmp_path / "old")
    _reload_world(old)
    old.write_state(pending=True, last_run=NOW - 300)
    res = old.hook("Stop")
    ok(res)
    assert res.stdout.strip() == ""
    assert wait_for(lambda: old.count(["ls", "--json"]) >= 1), "kein reload gestartet"
    time.sleep(0.5)
    assert old.claude_calls() == [], "Stop startet reload, nicht run"

    young = World(tmp_path / "young")
    _reload_world(young)
    young.write_state(pending=True, last_run=NOW - 60)
    ok(young.hook("Stop"))

    idle = World(tmp_path / "idle")
    _reload_world(idle)
    idle.write_state(pending=False, last_run=NOW - 300)
    ok(idle.hook("Stop"))

    time.sleep(2.0)
    assert young.herdr_calls() == [] and young.claude_calls() == []
    assert idle.herdr_calls() == [] and idle.claude_calls() == []


def test_hook_user_prompt_notice_once(world, tmp_path):
    """AC-18. GIVEN geladene Version 4.34.0 < installierte 4.35.0 WHEN UserPromptSubmit
    THEN außerhalb herdr genau einmal je Sitzung und Version ein Hinweis per
    `additionalContext`; in herdr, bei gleicher Version und beim zweiten Aufruf nichts."""
    world.write_installed([world.entry("user", version="4.35.0"),
                           world.entry("project", tmp_path, version="4.35.0")])
    world.write_state()
    old_root = tmp_path / "cache" / "4.34.0"
    (old_root / ".claude-plugin").mkdir(parents=True)
    (old_root / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "agent-os-openspec", "version": "4.34.0"}), encoding="utf-8")
    new_root = tmp_path / "cache" / "4.35.0"
    (new_root / ".claude-plugin").mkdir(parents=True)
    (new_root / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "agent-os-openspec", "version": "4.35.0"}), encoding="utf-8")
    outside = {"HC_TERMINAL_ID": None, "CLAUDE_PLUGIN_ROOT": old_root}

    res = world.hook("UserPromptSubmit", session="s1", **outside)
    ok(res)
    out = json.loads(res.stdout)
    hso = out["hookSpecificOutput"]
    assert hso["hookEventName"] == "UserPromptSubmit"
    assert "4.35.0" in hso["additionalContext"]

    res = world.hook("UserPromptSubmit", session="s1", **outside)
    ok(res)
    assert res.stdout.strip() == "", "Hinweis doppelt in derselben Sitzung"

    res = world.hook("UserPromptSubmit", session="s2", **outside)
    ok(res)
    assert "4.35.0" in json.loads(res.stdout)["hookSpecificOutput"]["additionalContext"]

    res = world.hook("UserPromptSubmit", session="s3", CLAUDE_PLUGIN_ROOT=old_root)
    ok(res)
    assert res.stdout.strip() == "", "Hinweis in herdr"

    res = world.hook("UserPromptSubmit", session="s4",
                     **{**outside, "CLAUDE_PLUGIN_ROOT": new_root})
    ok(res)
    assert res.stdout.strip() == "", "Hinweis trotz gleicher Version"


def _no_fork():
    resource.setrlimit(resource.RLIMIT_NPROC, (0, resource.getrlimit(resource.RLIMIT_NPROC)[1]))


def test_hooks_fail_open_and_registered(tmp_path):
    """AC-19. GIVEN beschädigte Zustandsdatei, fehlende Installationsliste bzw. scheiternder
    Start des Subprozesses WHEN SessionStart-, Stop- oder UserPromptSubmit-Hook THEN Exit 0
    und leere Ausgabe; `hooks/hooks.json` registriert
    `${CLAUDE_PLUGIN_ROOT}/core/hooks/plugin_refresh.py hook` für alle drei Ereignisse."""
    root = tmp_path / "pluginroot"
    (root / ".claude-plugin").mkdir(parents=True)
    (root / ".claude-plugin" / "plugin.json").write_text('{"version": "4.35.0"}',
                                                          encoding="utf-8")
    events = ("SessionStart", "Stop", "UserPromptSubmit")
    no_bins = {"PATH": str(tmp_path / "leer"), "OPENSPEC_PLUGIN_REFRESH_HC": None,
               "CLAUDE_PLUGIN_ROOT": root}

    broken = World(tmp_path / "broken")
    broken.write_installed([broken.entry("user", version="4.35.0")])
    broken.state.write_text("{kaputt", encoding="utf-8")
    missing = World(tmp_path / "missing")
    missing.write_state(pending=True, last_run=0)
    nofork = World(tmp_path / "nofork")
    nofork.write_installed([nofork.entry("user", version="4.35.0")])
    nofork.write_state(pending=True, last_run=0)

    for w in (broken, missing):
        for event in events:
            res = w.hook(event, HC_TERMINAL_ID=None, **no_bins)
            assert res.returncode == 0, (w.root.name, event, res.stderr)
            assert res.stdout == "" and res.stderr == "", (w.root.name, event, res)
    for event in ("SessionStart", "Stop"):
        payload = json.dumps({"hook_event_name": event, "session_id": "s1"})
        res = nofork.run("hook", stdin=payload, preexec=_no_fork, **no_bins)
        assert res.returncode == 0, (event, res.stderr)
        assert res.stdout == "" and res.stderr == "", (event, res)

    hooks = json.loads((REPO / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    want = "${CLAUDE_PLUGIN_ROOT}/core/hooks/plugin_refresh.py hook"
    for event in events:
        cmds = [h.get("command", "") for group in hooks.get(event, [])
                for h in group.get("hooks", [])]
        assert any(want in c for c in cmds), f"{event}: {cmds}"


# --------------------------------------------------------------------------- AC-20


def _load_ship():
    spec = importlib.util.spec_from_file_location("ship_746_under_test", SHIP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _FakePopen:
    calls: list = []
    fail = False

    def __init__(self, args, **kwargs):
        if _FakePopen.fail:
            raise OSError("fork failed")
        _FakePopen.calls.append((list(args), kwargs))
        self.args = args
        self.pid = 4242
        self.returncode = None

    def poll(self):
        return None

    def wait(self, timeout=None):
        return 0


def test_ship_trigger_only_after_merge_in_plugin_repo(tmp_path, monkeypatch):
    """AC-20. GIVEN Merge mit `MERGED=yes` im Repo mit `.claude-plugin/plugin.json` bzw.
    ohne diese Datei bzw. ohne Merge WHEN Auslöser `start_plugin_refresh` THEN nur im
    ersten Fall `plugin_refresh.py run` losgelöst gestartet (cwd = HOME, DEVNULL,
    eigene Session); `main()` löst nie vor `merge_pr` und nie bei MERGED=no aus."""
    ship = _load_ship()
    assert hasattr(ship, "start_plugin_refresh"), "ship.start_plugin_refresh fehlt"
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    plugin_repo = tmp_path / "plugin_repo"
    (plugin_repo / ".claude-plugin").mkdir(parents=True)
    (plugin_repo / ".claude-plugin" / "plugin.json").write_text('{"version": "9.9.9"}')
    other_repo = tmp_path / "other_repo"
    other_repo.mkdir()
    _FakePopen.calls = []
    _FakePopen.fail = False
    monkeypatch.setattr(ship.subprocess, "Popen", _FakePopen)

    ship.start_plugin_refresh(True, repo_root=plugin_repo)
    assert len(_FakePopen.calls) == 1
    args, kw = _FakePopen.calls[0]
    assert args[-1] == "run"
    assert any(Path(a).resolve() == MODULE.resolve() for a in args if a.endswith(".py")), args
    assert Path(kw.get("cwd")).resolve() == home.resolve()
    for stream in ("stdin", "stdout", "stderr"):
        assert kw.get(stream) is subprocess.DEVNULL, (stream, kw)
    assert kw.get("start_new_session") is True

    ship.start_plugin_refresh(True, repo_root=other_repo)
    ship.start_plugin_refresh(False, repo_root=plugin_repo)
    assert len(_FakePopen.calls) == 1, "Start ohne Plugin-Repo oder ohne Merge"

    _FakePopen.fail = True
    ship.start_plugin_refresh(True, repo_root=plugin_repo)  # darf nicht werfen
    _FakePopen.fail = False

    # Integration in main(): erst nach merge_pr, wirksam nur bei MERGED=yes
    def drive(merge_result: bool, extra_args=()):
        events = []
        ok_proc = subprocess.CompletedProcess([], 0, "", "")
        monkeypatch.setattr(ship, "_git", lambda *a: ok_proc)
        monkeypatch.setattr(ship, "_gh", lambda *a: ok_proc)
        monkeypatch.setattr(ship, "current_branch", lambda: "feat-x")
        monkeypatch.setattr(ship, "default_branch", lambda: "main")
        monkeypatch.setattr(ship, "stage_dialog", lambda: None)
        monkeypatch.setattr(ship, "ship_status", lambda *a, **k: None)
        monkeypatch.setattr(ship, "push", lambda b: True)
        monkeypatch.setattr(ship.shutil, "which", lambda name: "/usr/bin/" + name)
        monkeypatch.setattr(ship, "find_pr", lambda b: {"number": 7, "url": "u", "isDraft": False})
        monkeypatch.setattr(ship, "_issue_number", lambda: 746)  # #906
        monkeypatch.setattr(ship, "ensure_closes", lambda n, i: True)  # #906
        monkeypatch.setattr(ship, "wait_ci",
                            lambda n, t, i: ("green", [], {"mergeable": "MERGEABLE"}))

        def fake_merge(*a, **k):
            events.append("merge")
            return merge_result

        def spy(*a, **k):
            merged = k.get("merged", a[0] if a else True)
            events.append(("refresh", bool(merged)))
            return False

        monkeypatch.setattr(ship, "merge_pr", fake_merge)
        monkeypatch.setattr(ship, "start_plugin_refresh", spy)
        ship.main(["--title", "t", *extra_args])
        return events

    ev = drive(True, ["--merge", "squash"])
    assert ("refresh", True) in ev, ev
    assert ev.index("merge") < ev.index(("refresh", True)), ev
    ev = drive(False, ["--merge", "squash"])
    assert ("refresh", True) not in ev, ev
    ev = drive(True, [])  # MERGED=skipped
    assert ("refresh", True) not in ev, ev


# --------------------------------------------------------------------------- AC-21 .. AC-25


def test_disable_by_config_and_env(tmp_path):
    """AC-21. GIVEN `plugin_refresh.enabled: false` bzw. `OPENSPEC_PLUGIN_REFRESH=0` (bei
    Config an) WHEN `update`, `reload`, `run` oder ein Hook THEN kein Aufruf von claude,
    herdr, ssh, Zustand und Installationsliste unverändert, Exit 0. Gegenprobe: derselbe
    Aufbau eingeschaltet ruft claude auf."""

    def setup(name: str) -> World:
        w = World(tmp_path / name)
        w.write_installed([w.entry("user"), w.entry("project", tmp_path / "weg")])
        w.write_state(pending=True, last_run=0, last_check=0)
        w.sessions({"p1": 1001})
        w.set_herdr(agent_list=[[_agent("p1")]], procs={"p1": 1001},
                    screens={"p1": SCREEN_EMPTY},
                    machines=[{"label": "iMac", "target": "imac", "enabled": True}])
        return w

    control = setup("control")
    ok(control.run("update"))
    assert control.claude_calls(), "Gegenprobe: eingeschaltet kein claude-Aufruf"

    by_config = setup("cfg")
    by_config.set_config(enabled=False)
    by_env = setup("env")
    cases = [(by_config, {}), (by_env, {"OPENSPEC_PLUGIN_REFRESH": "0"})]
    for w, env in cases:
        installed = w.installed.read_bytes()
        state = w.state.read_bytes()
        for args in (["update"], ["reload"], ["run"]):
            ok(w.run(*args, **env))
        for event in ("SessionStart", "Stop", "UserPromptSubmit"):
            ok(w.hook(event, **env))
        time.sleep(1.5)
        assert w.claude_calls() == [], w.root.name
        assert w.herdr_calls() == [], w.root.name
        assert w.ssh_calls() == [], w.root.name
        assert w.installed.read_bytes() == installed
        assert w.state.read_bytes() == state
        assert not list(w.installed.parent.glob("installed_plugins.json.bak*"))


def test_fail_open_without_binaries(tmp_path):
    """AC-22. GIVEN weder claude noch herdr auffindbar (PATH leer, `HERDR_BIN_PATH`
    ungesetzt) WHEN `run` und `reload` THEN Exit 0, keine Ausnahme, kein als erfolgreich
    geltender Zustand. Gegenprobe: mit claude, ohne herdr läuft das Update normal."""
    w = World(tmp_path / "w")
    w.write_installed([w.entry("user")])
    none = {"PATH": "", "OPENSPEC_PLUGIN_REFRESH_HC": None, "OPENSPEC_PLUGIN_REFRESH_BIN_DIRS": ""}
    for args in (["run"], ["reload"]):
        res = w.run(*args, **none)
        ok(res)
        assert "Traceback" not in res.stderr
    if w.state.exists():
        st = json.loads(w.state.read_text(encoding="utf-8") or "{}")
        assert not st.get("target_version"), st
        assert not st.get("done"), st
    assert w.claude_calls() == [] and w.herdr_calls() == []

    w2 = World(tmp_path / "w2")
    w2.write_installed([w2.entry("user")])
    res = w2.run("run", OPENSPEC_PLUGIN_REFRESH_HC=None)
    ok(res)
    assert any(c["args"][:2] == ["plugin", "update"] for c in w2.claude_calls())
    assert w2.herdr_calls() == []
    assert w2.read_state().get("target_version") == "4.35.0"


def test_lock_prevents_parallel_runs(world):
    """AC-23. GIVEN ein lebender Prozess hält die Sperrdatei WHEN zweiter `run` oder `reload`
    THEN sofortiges Ende mit Exit 0 ohne claude-/herdr-Aufrufe; ist der Halter tot, wird die
    verwaiste Sperre übernommen und der Lauf arbeitet."""
    _reload_world(world)
    world.sessions({"p1": 1101})
    holder = subprocess.Popen([PY, "-c", "import time; time.sleep(120)"])
    try:
        world.lock.write_text(str(holder.pid), encoding="utf-8")
        for args in (["run"], ["reload"]):
            t0 = time.time()
            ok(world.run(*args))
            assert time.time() - t0 < 10
        assert world.claude_calls() == [] and world.herdr_calls() == []
    finally:
        holder.kill()
        holder.wait()
    ok(world.run("run"))
    assert world.claude_calls(), "verwaiste Sperre nicht übernommen"
    assert world.count(["ls", "--json"]) >= 1


def test_no_changes_to_bridge_and_workflow_and_stdlib_only():
    """AC-24. GIVEN der fertige Stand WHEN `herdr_bridge.py` und `workflow.py` gegen
    origin/main (Merge-Basis) verglichen und `plugin_refresh.py` auf Importe geprüft wird
    THEN beide Dateien unverändert, `plugin_refresh.py` importiert nur Standardbibliothek."""
    files = ["core/hooks/herdr_bridge.py", "core/hooks/workflow.py"]
    has_main = subprocess.run(["git", "rev-parse", "--verify", "-q", "origin/main"],
                              cwd=REPO, capture_output=True, text=True).returncode == 0
    if has_main:
        mb = subprocess.run(["git", "merge-base", "HEAD", "origin/main"], cwd=REPO,
                            capture_output=True, text=True)
        # Flacher CI-Checkout: keine Merge-Basis auffindbar -> gegen origin/main selbst vergleichen
        base = mb.stdout.strip() if mb.returncode == 0 and mb.stdout.strip() else "origin/main"
    else:
        base = "HEAD"
    # Die Zusage gilt fuer die Aenderung #746 selbst: enthaelt die Basis das Modul schon
    # (spaetere Aenderungen wie #739), duerfen beide Dateien sich wieder aendern.
    shipped = subprocess.run(["git", "cat-file", "-e", f"{base}:core/hooks/plugin_refresh.py"],
                             cwd=REPO, capture_output=True, text=True).returncode == 0
    diff = subprocess.run(["git", "diff", "--stat", base, "--", *files], cwd=REPO,
                          capture_output=True, text=True)
    assert diff.returncode == 0, diff.stderr
    assert shipped or diff.stdout.strip() == "", diff.stdout

    assert MODULE.is_file(), "core/hooks/plugin_refresh.py fehlt"
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    foreign = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                foreign.append("." * node.level + (node.module or ""))
                continue
            names = [(node.module or "").split(".")[0]]
        else:
            continue
        foreign += [n for n in names if n not in sys.stdlib_module_names and n != "__future__"]
    assert foreign == [], f"Nicht-Standardbibliothek importiert: {foreign}"


def test_docs_and_config_defaults():
    """AC-25. GIVEN `docs/architektur.md`, `config.yaml`, `config_loader` WHEN gelesen
    THEN der Abschnitt mit der Ausnahme `/reload-plugins --force` nennt die Schalter
    `plugin_refresh` und `OPENSPEC_PLUGIN_REFRESH`; `config.yaml` und `PLUGIN_CONFIG_KEYS`
    enthalten `plugin_refresh` mit Default an. #826: nur Schnittstellen-Tokens, keine Prosa."""
    import yaml

    text = (REPO / "docs" / "architektur.md").read_text(encoding="utf-8")
    sections, current = [], []
    for line in text.splitlines():
        if line.startswith("#") and current:
            sections.append("\n".join(current))
            current = []
        current.append(line)
    sections.append("\n".join(current))
    hits = [s for s in sections if RELOAD_TEXT in s]
    assert hits, "Ausnahme `/reload-plugins --force` nicht dokumentiert"
    assert any("plugin_refresh" in s and "OPENSPEC_PLUGIN_REFRESH" in s for s in hits), \
        "Abschnitt ohne Schalter `plugin_refresh`/`OPENSPEC_PLUGIN_REFRESH`"

    cfg = yaml.safe_load((REPO / "config.yaml").read_text(encoding="utf-8"))
    section = cfg.get("plugin_refresh")
    assert isinstance(section, dict), "config.yaml ohne plugin_refresh"
    assert section.get("enabled") is True
    assert section.get("prune_stale") is True
    assert section.get("check_interval_minutes") == 60
    assert section.get("retry_minutes") == 30

    hooks_dir = str(REPO / "core" / "hooks")
    if hooks_dir not in sys.path:
        sys.path.insert(0, hooks_dir)
    import config_loader

    assert "plugin_refresh" in config_loader.PLUGIN_CONFIG_KEYS
    defaults = config_loader.get_default_config().get("plugin_refresh")
    assert isinstance(defaults, dict) and defaults.get("enabled") is True


# --------------------------------------------------------------------------- Regression
# Befunde der Gegenprüfung (docs/artifacts/feat-746-plugin-aktuell/adversary-dialog.md)


def test_f001_colored_typed_text_is_not_dim(world):
    """F001 (AC-9 Fall b). GIVEN getippter Text in Farben, deren SGR-Folge eine 2 enthält
    (`38;2;…`, `38;5;2`, `48;2;…`, Doppelpunkt-Schreibweise) oder Text nach einem Reset
    WHEN `reload` THEN kein Senden; reiner gedimmter Vorschlag (Ende per 0 oder 22) und die
    leere Box bekommen weiterhin `pane run`."""
    _reload_world(world)
    screens = {
        "rgb": _screen(["❯ \x1b[38;2;255;255;255mhello\x1b[39m"]),
        "c256": _screen(["❯ \x1b[38;5;2mhello\x1b[39m"]),
        "bg": _screen(["❯ \x1b[48;2;0;0;0mhello\x1b[49m"]),
        "colon": _screen(["❯ \x1b[38:2::255:255:255mhello\x1b[39m"]),
        "ul": _screen(["❯ \x1b[58;2;1;2;3mhello\x1b[59m"]),
        "dimcol": _screen(["❯ \x1b[2;38;5;2mhello\x1b[0m"]),
        "reset": _screen(["❯ \x1b[2mvorschlag \x1b[0mtext"]),
        "undim": _screen(["❯ \x1b[2mvorschlag \x1b[22mtext"]),
        "dim0": _screen(["❯ \x1b[2mVorschlag\x1b[0m"]),
        "dim22": _screen(["❯ \x1b[2mVorschlag\x1b[22m"]),
        "empty": SCREEN_EMPTY,
    }
    pids = {p: 400 + i for i, p in enumerate(screens)}
    world.set_herdr(agent_list=[[_agent(p) for p in screens]], procs=pids, screens=screens)
    world.set_ps({pid: lstart(OLD_START) for pid in pids.values()})

    ok(world.run("reload"))
    assert sorted(world.run_panes()) == ["dim0", "dim22", "empty"]
    assert world.read_state().get("pending") is True


def test_f002_fresh_empty_lock_is_respected(world):
    """F002 (AC-23). GIVEN eine soeben angelegte, noch leere Sperrdatei (Halter hat die PID
    noch nicht geschrieben) WHEN `run` und `reload` THEN Ende ohne claude-/herdr-Aufrufe,
    die Sperrdatei bleibt bestehen."""
    _reload_world(world)
    world.sessions({"p1": 1201})
    world.lock.write_text("", encoding="utf-8")
    for args in (["run"], ["reload"]):
        ok(world.run(*args))
    assert world.claude_calls() == [] and world.herdr_calls() == []
    assert world.lock.exists()


def test_f002_old_empty_lock_is_taken_over(world):
    """F002 (AC-23). GIVEN eine leere Sperrdatei, deren Änderungszeit lange zurückliegt
    WHEN `run` THEN gilt sie als verwaist, wird übernommen und der Lauf arbeitet; danach ist
    die Sperre wieder frei."""
    _reload_world(world)
    world.sessions({"p1": 1202})
    world.lock.write_text("", encoding="utf-8")
    old = time.time() - 3600
    os.utime(world.lock, (old, old))
    ok(world.run("run"))
    assert world.claude_calls(), "alte leere Sperre nicht übernommen"
    assert world.count(["ls", "--json"]) >= 1
    assert not world.lock.exists()


def test_f002_dead_pid_lock_taken_over_and_released(world):
    """F002 (AC-23). GIVEN Sperrdatei mit PID eines beendeten Prozesses WHEN `reload`
    THEN Übernahme, Lauf arbeitet, Sperre danach freigegeben."""
    _reload_world(world)
    world.sessions({"p1": 1203})
    dead = subprocess.Popen([PY, "-c", "pass"])
    dead.wait()
    world.lock.write_text(str(dead.pid), encoding="utf-8")
    ok(world.run("reload"))
    assert world.count(["ls", "--json"]) >= 1
    assert not world.lock.exists()


def _raw_config(w: World, body: str) -> None:
    (w.root / "config.yaml").write_text(
        "project:\n  name: testprojekt\n" + body, encoding="utf-8")


def test_f003_inline_mapping_and_word_booleans(tmp_path):
    """F003 (AC-21). GIVEN `plugin_refresh: {enabled: false}` (Inline), `enabled: nein`,
    `enabled: Off`, `enabled: 0` oder ein unbekannter Wert WHEN `update` THEN kein
    claude-Aufruf. Gegenprobe: `enabled: ja`, `{enabled: yes, retry_minutes: 0}` und `1`
    rufen claude auf."""
    off = {
        "inline": "plugin_refresh: {enabled: false, retry_minutes: 0}\n",
        "inline_nein": "plugin_refresh: { enabled: Nein }  # aus\n",
        "nein": "plugin_refresh:\n  enabled: nein\n  retry_minutes: 0\n",
        "off": "plugin_refresh:\n  enabled: Off\n  retry_minutes: 0\n",
        "null": "plugin_refresh:\n  enabled: 0\n  retry_minutes: 0\n",
        "quoted": "plugin_refresh:\n  enabled: \"false\"\n  retry_minutes: 0\n",
        "unknown": "plugin_refresh:\n  enabled: vielleicht\n  retry_minutes: 0\n",
    }
    on = {
        "ja": "plugin_refresh:\n  enabled: ja\n  retry_minutes: 0\n",
        "inline_yes": "plugin_refresh: {enabled: yes, retry_minutes: 0}\n",
        "eins": "plugin_refresh:\n  enabled: 1\n  retry_minutes: 0\n",
    }
    for name, body in {**off, **on}.items():
        w = World(tmp_path / name)
        w.write_installed([w.entry("user")])
        _raw_config(w, body)
        ok(w.run("update"))
        called = any(c["args"][:2] == ["plugin", "update"] for c in w.claude_calls())
        assert called == (name in on), name


def test_f003_prune_stale_word_and_unknown_values(tmp_path):
    """F003 (AC-4). GIVEN `prune_stale: nein`, Inline `{prune_stale: off}` oder ein
    unbekannter Wert WHEN `update` THEN Installationsliste byte-identisch, keine
    Sicherungskopie. Gegenprobe: `prune_stale: ja` räumt auf."""
    cases = {
        "nein": ("plugin_refresh:\n  prune_stale: nein\n  retry_minutes: 0\n", False),
        "inline": ("plugin_refresh: {prune_stale: off, retry_minutes: 0}\n", False),
        "unknown": ("plugin_refresh:\n  prune_stale: kaputt\n  retry_minutes: 0\n", False),
        "ja": ("plugin_refresh:\n  prune_stale: ja\n  retry_minutes: 0\n", True),
    }
    for name, (body, prunes) in cases.items():
        w = World(tmp_path / name)
        live = tmp_path / f"live-{name}"
        live.mkdir()
        w.write_installed([w.entry("user"), w.entry("project", live),
                           w.entry("project", tmp_path / f"weg-{name}")])
        _raw_config(w, body)
        before = w.installed.read_bytes()
        ok(w.run("update"))
        assert any(c["args"][:2] == ["plugin", "update"] for c in w.claude_calls()), name
        backups = list(w.installed.parent.glob("installed_plugins.json.bak*"))
        if prunes:
            assert w.installed.read_bytes() != before and backups, name
        else:
            assert w.installed.read_bytes() == before and not backups, name


# --- #1358: obere Trennlinie mit gekürztem Sitzungstitel (`<Titel>… ─`) ---

TITLE_LINE = "\x1b[38;5;244m" + "fix-1358-titelrahmen Ruhende Sitzung nachladen… ─" + "\x1b[39m"


def _title_screen(box_lines):
    return "\n".join(["\x1b[1m●\x1b[22m Fertig.", "", TITLE_LINE, *box_lines, LINE,
                      "  \x1b[2m? for shortcuts\x1b[22m"]) + "\n"


def _load_module():
    spec = importlib.util.spec_from_file_location("plugin_refresh_1358_under_test", MODULE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_1358_title_rule_empty_box_is_empty():
    """AC-1. GIVEN leeres `❯` unter der Titel-Trennlinie `<Titel>… ─` WHEN geprüft
    THEN gilt die Eingabezeile als leer (auch mit grauem Vorschlag)."""
    mod = _load_module()
    assert mod._is_rule(TITLE_LINE)
    assert mod.input_box_empty(_title_screen(["❯ "]))
    assert mod.input_box_empty(_title_screen(["❯ \x1b[2mTry \"x\"\x1b[22m"]))


def test_1358_title_rule_empty_box_gets_reload(world):
    """AC-1 (Ende zu Ende). GIVEN ruhende Sitzung mit Titel-Trennlinie und leerem `❯`
    WHEN `reload` THEN genau diese Sitzung bekommt `pane run`; getippter Text nicht (AC-2)."""
    _reload_world(world)
    screens = {"t-empty": _title_screen(["❯ "]), "t-typed": _title_screen(["❯ hallo welt"])}
    pids = {p: 500 + i for i, p in enumerate(screens)}
    world.set_herdr(agent_list=[[_agent(p) for p in screens]], procs=pids, screens=screens)
    world.set_ps({pid: lstart(OLD_START) for pid in pids.values()})

    ok(world.run("reload"))
    assert sorted(world.run_panes()) == ["t-empty"]


def test_1358_title_rule_typed_text_not_empty():
    """AC-2. GIVEN Titel-Trennlinie und getippter, nicht grauer Text hinter `❯`
    WHEN geprüft THEN nicht leer."""
    mod = _load_module()
    assert not mod.input_box_empty(_title_screen(["❯ hallo welt"]))
    assert mod.typed_text(_title_screen(["❯ hallo welt"])) == "hallo welt"


def test_1358_short_or_prompt_lines_are_no_rule():
    """AC-3. GIVEN kurze Inhaltszeile (< 20 Zeichen) oder Zeile mit `❯`, die auf `─` endet
    WHEN geprüft THEN keine Trennlinie."""
    mod = _load_module()
    for line in ("Ja… ─", "kurzer Text… ─", "\x1b[38;5;244mFertig… ─\x1b[39m",
                 "❯ ein langer getippter Text der endet… ─", "❯ abc ─"):
        assert not mod._is_rule(line), line


# --- #1358 Nachladen-Sperre: Auftrag bei belegter Sperre, neuester Stand, Protokoll ---

IMAC = [{"name": "imac", "target": "imac", "state": "connected"}]


def _rerun(world: World) -> Path:
    return world.home / ".claude" / "openspec" / "plugin_refresh.rerun"


def _refresh_log(world: World) -> Path:
    return world.home / ".claude" / "openspec" / "plugin_refresh.log"


def _spread_starts(world: World) -> int:
    return sum(1 for c in world.ssh_calls()
               if "plugin_refresh.py run --local-only" in " ".join(c["args"]))


def test_1358_busy_lock_leaves_rerun_order(world):
    """AC-1. GIVEN ein lebender Lauf hält die Sperre WHEN `run` / `run --local-only` /
    `update` startet THEN Ende ohne claude-/hc-Aufrufe, Auftrag `plugin_refresh.rerun` mit
    `spread` bzw. `local`, Zeile im Protokoll."""
    _reload_world(world)
    world.sessions({"p1": 1201})
    holder = subprocess.Popen(["sleep", "30"])
    try:
        world.lock.write_text(str(holder.pid), encoding="utf-8")
        for args, erwartet in ((["run"], "spread"), (["run", "--local-only"], "local"),
                               (["update"], "local")):
            if _rerun(world).exists():
                _rerun(world).unlink()
            t0 = time.time()
            ok(world.run(*args))
            assert time.time() - t0 < 10
            assert _rerun(world).exists(), f"kein Auftrag bei {args}"
            assert _rerun(world).read_text(encoding="utf-8").strip() == erwartet, args
        assert world.claude_calls() == [] and world.herdr_calls() == []
        assert _refresh_log(world).exists() and _refresh_log(world).read_text(
            encoding="utf-8").strip(), "Sperre nicht im Protokoll"
    finally:
        holder.kill()
        holder.wait()


def test_1358_running_loop_takes_over_rerun_order(world):
    """AC-2. GIVEN laufender `run` (Sitzung bleibt working, retry_minutes 2) WHEN während des
    Laufs ein Auftrag `spread` hinterlegt wird THEN installiert er neu (marketplace update 2x),
    verteilt erneut (2 Starts auf imac) und löscht den Auftrag."""
    world.write_installed([world.entry("user", version="4.35.0")])
    world.write_state()
    world.set_config(retry_minutes=2)
    world.set_claude(version="4.35.0", outcome="up_to_date")
    world.set_herdr(agent_list=[[_agent("p1", "working")]], procs={"p1": 1301},
                    screens={"p1": SCREEN_EMPTY}, machines=IMAC)
    world.set_ps({1301: lstart(OLD_START)})
    proc = subprocess.Popen([PY, str(MODULE), "run"], cwd=str(world.root),
                            env=world.env(OPENSPEC_PLUGIN_REFRESH_SLEEP="1"),
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    try:
        assert wait_for(lambda: world.count(["ls", "--json"]) >= 1, timeout=15)
        _rerun(world).write_text("spread", encoding="utf-8")
        proc.wait(timeout=40)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    updates = [c for c in world.claude_calls()
               if c["args"][:3] == ["plugin", "marketplace", "update"]]
    assert len(updates) == 2, f"{len(updates)} Installationen statt 2"
    assert _spread_starts(world) == 2, world.ssh_calls()
    assert not _rerun(world).exists(), "Auftrag nicht gelöscht"


def test_1358_spread_copies_newest_installed_module(world):
    """AC-3. GIVEN installierte Versionen 4.35.0 und 4.36.0 mit eigenem
    `core/hooks/plugin_refresh.py` WHEN `run` verteilt THEN geht die Datei der höchsten
    Version per ssh-stdin raus, nicht `__file__`."""
    entries = [world.entry("user", version="4.35.0"), world.entry("user", version="4.36.0")]
    world.write_installed(entries)
    world.write_state(target_version="4.36.0")
    sources = {}
    for e in entries:
        f = Path(e["installPath"]) / "core" / "hooks" / "plugin_refresh.py"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(f"# Stand {e['version']}\n".encode("utf-8"))
        sources[e["version"]] = hashlib.sha256(f.read_bytes()).hexdigest()
    world.set_claude(version="4.36.0", outcome="up_to_date")
    world.set_herdr(agent_list=[[]], machines=IMAC)
    ok(world.run("run"))
    assert wait_for(lambda: any(c["stdin_len"] for c in world.ssh_calls()))
    copies = [c["stdin_sha"] for c in world.ssh_calls() if c["stdin_len"]]
    assert copies == [sources["4.36.0"]], (copies, sources)


def test_1358_spread_without_installed_module_copies_own_file(world):
    """AC-3 (Rückfall). GIVEN Installationsordner ohne `plugin_refresh.py` WHEN verteilt
    THEN geht die eigene Datei raus."""
    _reload_world(world)
    world.set_claude(version="4.35.0", outcome="up_to_date")
    world.set_herdr(agent_list=[[]], machines=IMAC)
    ok(world.run("run"))
    assert wait_for(lambda: any(c["stdin_len"] for c in world.ssh_calls()))
    copies = [c["stdin_sha"] for c in world.ssh_calls() if c["stdin_len"]]
    assert copies == [hashlib.sha256(MODULE.read_bytes()).hexdigest()]


def test_1358_log_lines_with_time_and_bounded_size(world):
    """AC-4. GIVEN ein Lauf WHEN er läuft THEN Zeilen mit Uhrzeit in
    `~/.claude/openspec/plugin_refresh.log`; vorbefüllt mit 100 KB bleibt die Datei klein."""
    import re
    _reload_world(world)
    world.set_claude(version="4.35.0", outcome="up_to_date")
    world.set_herdr(agent_list=[[]], machines=IMAC)
    ok(world.run("run"))
    log = _refresh_log(world)
    assert log.exists(), "kein Protokoll"
    lines = [ln for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= 2, lines
    for ln in lines:
        assert re.match(r"^[\d\-./T: ]{8,}", ln) and re.search(r"\d{2}:\d{2}", ln[:30]), ln

    log.write_text(("x" * 99 + "\n") * 1000, encoding="utf-8")
    assert log.stat().st_size == 100_000
    ok(world.run("run"))
    assert log.stat().st_size <= 70_000, log.stat().st_size


def test_1358_indented_draft_line_is_no_title_rule():
    """AC-5. GIVEN Entwurfs-Folgezeile mit zwei führenden Leerzeichen, die auf `… ─` endet
    WHEN `_is_rule` THEN keine Trennlinie; Titel-Linie mit einem Leerzeichen bleibt eine."""
    mod = _load_module()
    assert mod._is_rule("  Entwurf der Antwort endet hier lang genug für die Prüfung… ─") is False
    assert mod._is_rule(" Ich sehe jetzt zum ersten mal die neuen Ansichten… ─") is True


def test_1358_f003_tab_or_nbsp_indent_is_no_title_rule():
    """F003. GIVEN Titel-Linie mit Tab oder NBSP als Einzug WHEN `_is_rule` THEN keine
    Trennlinie (Einzug nur aus echten Leerzeichen)."""
    mod = _load_module()
    title = "Ich sehe jetzt zum ersten mal die neuen Ansichten… ─"
    assert mod._is_rule("\t" + title) is False
    assert mod._is_rule("\xa0" + title) is False


def test_1358_f001_final_order_runs_full_reload(world):
    """F001/F002. GIVEN ein liegender Auftrag beim Ende eines `reload`- bzw. `update`-Laufs
    WHEN der Lauf in den Schlussteil kommt THEN übernimmt er ihn vollständig: installiert
    neu und lädt nach (weitere `ls`-Runde), die Datei ist danach weg."""
    _reload_world(world)
    world.set_claude(version="4.35.0", outcome="up_to_date")
    world.sessions({"p1": 1401}, status="working")
    _rerun(world).write_text("local", encoding="utf-8")
    ok(world.run("reload"))
    assert world.count(["ls", "--json"]) >= 2, "Auftrag ohne Nachladen übernommen"
    assert any(c["args"][:3] == ["plugin", "marketplace", "update"] for c in world.claude_calls())
    assert not _rerun(world).exists()

    world.clear_logs()
    _rerun(world).write_text("local", encoding="utf-8")
    ok(world.run("update"))
    assert world.count(["ls", "--json"]) >= 1, "update-Lauf lädt für den Auftrag nicht nach"
    assert not _rerun(world).exists()


@pytest.mark.parametrize("inhalt,local_only,erwartet", [
    ("spread", False, ("run",)),
    ("local", False, ("run", "--local-only")),
    ("spread", True, ("run", "--local-only")),
])
def test_1358_f002_order_after_release_spawns_follow_up(tmp_path, monkeypatch, inhalt,
                                                       local_only, erwartet):
    """F002. GIVEN ein Auftrag erscheint erst nach dem Freigeben der Sperre WHEN `main` endet
    THEN startet es einen losgelösten Folgelauf mit passenden Argumenten und lässt die Datei
    liegen."""
    home = tmp_path / "home"
    (home / ".claude" / "openspec").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("OPENSPEC_PLUGIN_REFRESH", "1")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    mod = _load_module()
    rerun = home / ".claude" / "openspec" / "plugin_refresh.rerun"
    calls = []
    original_release = mod.release_lock

    def late_release():
        original_release()
        rerun.write_text(inhalt, encoding="utf-8")

    monkeypatch.setattr(mod, "release_lock", late_release)
    monkeypatch.setattr(mod, "do_update", lambda *a, **k: None)
    monkeypatch.setattr(mod, "find_binary", lambda *a, **k: None)
    monkeypatch.setattr(mod, "spawn", lambda *args: calls.append(args))
    argv = ["run", "--local-only"] if local_only else ["run"]
    mod.main(argv)
    assert calls == [erwartet]
    assert rerun.read_text(encoding="utf-8") == inhalt, "Datei darf nicht gelöscht werden"


def test_1403_spread_ssh_clears_forwardings(world):
    """#1403. Belegte Weiterleitungen aus der SSH-Konfiguration dürfen das Verteilen nicht
    scheitern lassen: jeder ssh-Aufruf trägt `-o ClearAllForwardings=yes`."""
    _reload_world(world)
    world.set_claude(version="4.35.0", outcome="up_to_date")
    world.set_herdr(agent_list=[[]], machines=IMAC)
    ok(world.run("run"))
    assert wait_for(lambda: _spread_starts(world) == 1), world.ssh_calls()
    for call in world.ssh_calls():
        before_host = call["args"][:call["args"].index("imac")]
        assert "ClearAllForwardings=yes" in before_host, call["args"]


def test_1397_undeletable_rerun_order_starts_no_followup(world, monkeypatch):
    """#1397. Lässt sich die Auftragsdatei lesen, aber nicht löschen, startet kein Folgelauf."""
    module = _load_module()
    monkeypatch.setenv("HOME", str(world.home))
    _rerun(world).write_text("spread", encoding="utf-8")
    spawned = []
    monkeypatch.setattr(module, "spawn", lambda *a: spawned.append(a))

    def refuse(self, *args, **kwargs):
        raise PermissionError(str(self))

    monkeypatch.setattr(module.Path, "unlink", refuse)
    assert module.take_rerun() is None
    module._respawn_if_pending(False)
    assert spawned == []
