"""Plan-Fenster-Übersicht für steuernde Sitzungen (Issue #765).

Spec: docs/specs/fast/feat-765-plan-fenster-uebersicht.md (Abschnitt „Inline-Test“).

Vertrag, den diese Tests festlegen:

- Modul `core/hooks/lage_uebersicht.py` (kein Hook) mit
  * `render_uebersicht(auftrag, sessions, unreachable=(), titles=None) -> str` (rein):
    `auftrag` wie `hook_utils.read_auftrag()` (oder None), `sessions` Liste von Dicts
    mit den Schluesseln `issue` (int), `machine` (str), `status` (herdr
    `agent_status`: working/blocked/idle/done), `phase` (str, z. B. "6/8 ADVERSARY");
    `unreachable` Rechnernamen, deren herdr-Abfrage scheiterte; `titles` {Nummer: Titel}.
  * `uebersicht_text(root=None) -> str`: liest den Auftrag der Sitzung, fragt herdr
    (`HERDR_BIN_PATH`) lokal mit `agent list` und je Rechner aus
    `herdr.plan_pane.machines` mit `--machine <M> agent list` ab, behaelt nur
    Sitzungen dieses Projekts (Repo-Name aus dem cwd, Worktree-Anteil
    `/.claude/worktrees/...` und Mac-Pfad `/Users/hem/Developer/<repo>/...`
    beruecksichtigt), holt Titel/Registrierungen fail-open (`gh` auf PATH; hier ein
    scheiternder Stub, also nie Netz) und ruft `render_uebersicht`. Wirft nie,
    tippt nie (keine veraendernden herdr-Aufrufe).
- `herdr_bridge.plan_pane_settings()["machines"]`: Liste der Rechnernamen aus
  `herdr.plan_pane.machines`; Default `[]`, nur Strings, keine Liste -> `[]`.
- `workflow.py queue add <N>` funktioniert auch ohne Herdr.
- #1383: Plan-Pane-Runner, `plan --watch` und das Anstossen durch `queue add` sind
  entfernt; die Übersicht selbst (`lage_uebersicht.py`) und `machines` bleiben.
"""

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"

ME = "pane-claude-765"          # eigenes Claude-Pane
WS = "ws-1"                     # eigener Workspace
PARENT_PID = "4242"             # Claude-Prozess, der Vordergrund von ME ist

MUTATING = ("pane close", "pane split", "pane run", "pane rename",
            "pane report-metadata", "pane send", "pane send-text", "pane send-keys")

# Stub-Herdr: protokolliert jeden Aufruf NUL-getrennt in STUB_LOG und beantwortet
# `[--machine M] agent list` aus STUB_AGENTS (JSON {Rechner: [agents]}, lokal =
# "Server"); STUB_FAIL_MACHINE=M -> Exit 1 fuer M. Alles andere: Exit 0 ohne Ausgabe
# (wie der fruehere #496-Stub fuer `pane read`/`workspace list`).
WRAPPER_SOURCE = r'''
import json, os, sys
args = sys.argv[1:]
log = os.environ.get("STUB_LOG")
if log:
    with open(log, "ab") as fh:
        fh.write(b"".join(a.encode("utf-8", "replace") + b"\0" for a in args) + b"\n")
machine = "Server"
rest = list(args)
if len(rest) >= 2 and rest[0] == "--machine":
    machine, rest = rest[1], rest[2:]
if rest[:2] == ["agent", "list"]:
    if os.environ.get("STUB_FAIL_MACHINE") == machine:
        sys.stderr.write("stub: %s nicht erreichbar\n" % machine)
        sys.exit(1)
    try:
        with open(os.environ.get("STUB_AGENTS", "")) as fh:
            agents = json.load(fh).get(machine, [])
    except Exception:
        agents = []
    print(json.dumps({"result": {"agents": agents}}))
sys.exit(0)
'''

GH_FAIL = "#!/bin/sh\necho 'gh stub: offline' >&2\nexit 1\n"


# --- Fixture ---------------------------------------------------------------

class UCase:
    """Isoliertes Projekt plus Stub-Herdr, Agentenliste, Auftrag,
    Rechner-Einstellung und scheiterndes gh."""

    def __init__(self, tmp_path: Path, label: str, machines=("iMac",)):
        self.root = tmp_path / label
        self.root.mkdir()
        self.proj = self.root / "proj"
        (self.proj / ".git").mkdir(parents=True)
        (self.proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
        (self.proj / "_home").mkdir()
        cfg = "herdr:\n  enabled: true\n  plan_pane:\n    enabled: true\n"
        if machines is not None:
            cfg += "    machines: [" + ", ".join(machines) + "]\n"
        (self.proj / "config.yaml").write_text(cfg)
        self.log = self.root / "stub.log"
        self.stub = self.root / "herdr-stub"
        self.stub.write_text(f"#!{sys.executable}\n" + WRAPPER_SOURCE)
        self.stub.chmod(self.stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        self.agents_file = self.root / "agents.json"
        self.write_agents({})
        self.bindir = self.root / "bin"
        self.bindir.mkdir()
        gh = self.bindir / "gh"
        gh.write_text(GH_FAIL)
        gh.chmod(0o755)

    @property
    def cwd(self) -> str:
        return str(self.proj)

    def calls(self) -> list:
        if not self.log.exists():
            return []
        out = []
        for line in self.log.read_bytes().decode("utf-8", "replace").split("\n"):
            if line:
                parts = line.split("\0")
                out.append(parts[:-1] if line.endswith("\0") else parts)
        return out

    def write_agents(self, by_machine: dict) -> None:
        self.agents_file.write_text(json.dumps(by_machine))

    def auftrag_file(self) -> Path:
        return self.proj / ".claude" / "auftrag" / f"session-{WS}.json"

    def write_auftrag(self, issues) -> None:
        path = self.auftrag_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "issues": [{"n": n, "status": s} for n, s in issues],
            "autark": False, "note": "", "spur": "",
            "created": "2026-12-06T10:00:00Z", "updated": "2026-12-06T10:00:00Z",
            "owner": {"key": f"session-{WS}", "pid": PARENT_PID, "boot": ""},
        }))

    def env(self, **extra) -> dict:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_", "GH_"))}
        env.update({
            "CLAUDE_PROJECT_DIR": self.cwd,
            "HOME": str(self.proj / "_home"),
            "HERDR_ENV": "1",
            "HERDR_PANE_ID": ME,
            "HERDR_WORKSPACE_ID": WS,
            "CLAUDE_CODE_SESSION_ID": WS,
            "HERDR_BIN_PATH": str(self.stub),
            "STUB_LOG": str(self.log),
            "CLAUDE_PID": PARENT_PID,
            "STUB_FG_PID": PARENT_PID,
            "STUB_AGENTS": str(self.agents_file),
            "PATH": f"{self.bindir}{os.pathsep}{os.environ.get('PATH', '')}",
            "PYTHONIOENCODING": "utf-8",
        })
        for k, v in extra.items():
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v
        return env

    def py(self, code: str, **extra):
        return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                              env=self.env(**extra), cwd=self.cwd, timeout=60)

    def workflow(self, args, timeout: float = 60, **extra):
        return subprocess.run([sys.executable, str(WORKFLOW_PY), *args],
                              capture_output=True, text=True, env=self.env(**extra),
                              cwd=self.cwd, timeout=timeout)


def _agent(pane: str, cwd: str, status: str, issue=None, phase="", step="") -> dict:
    tokens = {}
    if issue is not None:
        tokens = {"issue": str(issue), "phase": phase, "step": step,
                  "wf": f"#{issue} · {phase} {step}".strip()}
    return {"pane_id": pane, "workspace_id": f"ws-{pane}", "cwd": cwd, "agent": "claude",
            "agent_status": status, "tokens": tokens}


def _standard_world(c: UCase) -> None:
    """Server-Sitzung #10 arbeitet (6/8 ADVERSARY), iMac-Sitzung #11 wartet;
    Auftrag #10, #11, #12 offen, #13 erledigt; fremdes Repo #99; eigene Sitzung ohne Issue."""
    c.write_agents({
        "Server": [
            _agent(ME, c.cwd, "working"),  # die steuernde Sitzung selbst, ohne Issue
            _agent("pane-s10", f"{c.cwd}/.claude/worktrees/wt-a", "working",
                   10, "6/8", "ADVERSARY"),
            _agent("pane-s99", "/home/hem/anderes-repo", "working", 99, "3/8", "SPEC"),
        ],
        "iMac": [
            _agent("pane-i11", f"/Users/hem/Developer/{c.proj.name}", "blocked",
                   11, "2/8", "ANALYSE"),
        ],
    })
    c.write_auftrag([(10, "open"), (11, "open"), (12, "open"), (13, "done")])


_TEXT_CODE = (
    "import sys; sys.path.insert(0, {hooks!r}); import lage_uebersicht as m; "
    "sys.stdout.write(m.uebersicht_text())"
)


def _uebersicht(c: UCase, **extra):
    return c.py(_TEXT_CODE.format(hooks=str(HOOKS_DIR)), **extra)


def _line_with(text: str, needle: str) -> str:
    lines = [ln for ln in text.splitlines() if needle in ln]
    assert lines, f"keine Zeile mit {needle!r} in:\n{text}"
    return lines[0]


# --- Inline-Test 1: Übersicht ------------------------------------------------

def test_render_uebersicht_pure():
    sys.path.insert(0, str(HOOKS_DIR))
    try:
        import lage_uebersicht
    finally:
        sys.path.remove(str(HOOKS_DIR))
    auftrag = {"issues": [{"n": 10, "status": "open"}, {"n": 11, "status": "open"},
                          {"n": 12, "status": "open"}, {"n": 13, "status": "done"}],
               "autark": False, "note": "", "spur": "", "created": "", "updated": ""}
    sessions = [
        {"issue": 10, "machine": "Server", "status": "working", "phase": "6/8 ADVERSARY"},
        {"issue": 11, "machine": "iMac", "status": "blocked", "phase": "2/8 ANALYSE"},
    ]
    text = lage_uebersicht.render_uebersicht(auftrag, sessions, unreachable=(),
                                             titles={10: "Plan-Fenster"})
    assert isinstance(text, str)
    l10 = _line_with(text, "#10")
    assert "arbeitet" in l10 and "6/8 ADVERSARY" in l10 and "Server" in l10, text
    l11 = _line_with(text, "#11")
    assert "wartet auf dich" in l11 and "iMac" in l11, text
    assert "offen, keine Sitzung" in _line_with(text, "#12"), text
    assert "erledigt: #13" in text, text
    assert "Plan-Fenster" in text, f"Titel fehlt: {text}"

    # Nicht erreichbarer Rechner ist sichtbar, uebrige Zeilen bleiben
    text2 = lage_uebersicht.render_uebersicht(auftrag, sessions[:1], unreachable=["iMac"])
    assert "iMac: nicht erreichbar" in text2, text2
    assert "arbeitet" in _line_with(text2, "#10"), text2

    # Ohne Titel und ohne Sitzungen: kein Fehler, kein „None“
    text3 = lage_uebersicht.render_uebersicht(auftrag, [], unreachable=(), titles=None)
    assert "None" not in text3 and "offen, keine Sitzung" in _line_with(text3, "#10"), text3


def test_uebersicht_text_collects_sessions_per_machine(tmp_path):
    c = UCase(tmp_path, "uebersicht")
    _standard_world(c)
    res = _uebersicht(c)
    assert res.returncode == 0, res.stderr
    text = res.stdout
    l10 = _line_with(text, "#10")
    assert "arbeitet" in l10 and "6/8 ADVERSARY" in l10, text
    l11 = _line_with(text, "#11")
    assert "wartet auf dich" in l11 and "iMac" in l11, text
    assert "offen, keine Sitzung" in _line_with(text, "#12"), text
    assert "erledigt: #13" in text, text
    assert "#99" not in text, f"Sitzung eines fremden Repos angezeigt:\n{text}"
    assert "None" not in text, text

    calls = c.calls()
    agent_lists = [cl for cl in calls if "agent" in cl and "list" in cl]
    assert any(cl[:2] == ["agent", "list"] for cl in agent_lists), f"lokal nicht abgefragt: {calls}"
    assert any(cl[:4] == ["--machine", "iMac", "agent", "list"] for cl in agent_lists), (
        f"iMac (herdr.plan_pane.machines) nicht abgefragt: {calls}")
    for cl in calls:
        kind = " ".join(cl[2:4] if cl[:1] == ["--machine"] else cl[:2])
        assert kind not in MUTATING, f"Übersicht hat herdr veraendert: {cl}"


# --- Inline-Test 2: Rechner nicht erreichbar ------------------------------

def test_uebersicht_unreachable_machine_is_visible(tmp_path):
    c = UCase(tmp_path, "unreachable")
    _standard_world(c)
    res = _uebersicht(c, STUB_FAIL_MACHINE="iMac")
    assert res.returncode == 0, res.stderr
    text = res.stdout
    assert "iMac: nicht erreichbar" in text, text
    l10 = _line_with(text, "#10")
    assert "arbeitet" in l10 and "6/8 ADVERSARY" in l10, text
    assert "erledigt: #13" in text, text


def test_uebersicht_text_fail_open_without_herdr(tmp_path):
    c = UCase(tmp_path, "noherdr")
    c.write_auftrag([(10, "open")])
    res = _uebersicht(c, HERDR_BIN_PATH="/nicht/vorhanden/herdr")
    assert res.returncode == 0, res.stderr
    assert "#10" in res.stdout, res.stdout
    assert "Traceback" not in res.stderr, res.stderr


# --- Rechner-Einstellung -----------------------------------------------------

_MACHINES_CODE = (
    "import sys, json; sys.path.insert(0, {hooks!r}); import herdr_bridge as b; "
    "print(json.dumps(b.plan_pane_settings().get('machines', 'FEHLT')))"
)


def test_plan_pane_machines_setting(tmp_path):
    code = _MACHINES_CODE.format(hooks=str(HOOKS_DIR))
    c = UCase(tmp_path, "machines")
    res = c.py(code)
    assert res.returncode == 0, res.stderr
    assert json.loads(res.stdout) == ["iMac"], res.stdout

    c2 = UCase(tmp_path, "machines-default", machines=None)
    res = c2.py(code)
    assert json.loads(res.stdout) == [], f"Default muss [] sein: {res.stdout}"

    c3 = UCase(tmp_path, "machines-kaputt", machines=None)
    (c3.proj / "config.yaml").write_text(
        "herdr:\n  enabled: true\n  plan_pane:\n    machines: iMac\n")
    res = c3.py(code)
    assert json.loads(res.stdout) == [], f"keine Liste -> []: {res.stdout}"

    c4 = UCase(tmp_path, "machines-gemischt", machines=None)
    (c4.proj / "config.yaml").write_text(
        "herdr:\n  enabled: true\n  plan_pane:\n    machines: [iMac, 5, null]\n")
    res = c4.py(code)
    assert json.loads(res.stdout) == ["iMac"], f"nur Strings: {res.stdout}"


def test_repo_config_lists_imac():
    cfg = yaml.safe_load((REPO_ROOT / "config.yaml").read_text())
    machines = cfg["herdr"]["plan_pane"].get("machines")
    assert machines == ["iMac"], machines


# --- queue add stoesst das Fenster an ----------------------------------------


def test_queue_add_without_herdr_still_works(tmp_path):
    c = UCase(tmp_path, "queue-ohne-herdr")
    res = c.workflow(["queue", "add", "10"], HERDR_ENV=None, HERDR_PANE_ID=None,
                     HERDR_BIN_PATH=None)
    assert res.returncode == 0, res.stderr
    assert "QUEUE=" in res.stdout, res.stdout
    assert "Traceback" not in res.stderr, res.stderr
