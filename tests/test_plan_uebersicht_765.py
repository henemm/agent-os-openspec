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
- Runner `herdr_bridge.py plan-pane`: ohne aktiven Workflow, aber mit eigenem
  Auftrag (offene Issues) -> `pane split` und Token `workflow=Übersicht`; ohne
  Auftrag -> kein `pane split`; ein vorhandenes eigenes Übersicht-Pane wird
  behalten (kein zweites Split, kein `pane close`).
- `workflow.py plan --watch` zeigt mit Auftrag und ohne Workflow die Übersicht,
  ohne Auftrag weiter „Kein aktiver Workflow“.
- `workflow.py queue add <N>` stoesst das Oeffnen des Plan-Fensters an (best effort).
"""

import json
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

import yaml

from test_plan_pane_lifecycle_496 import (  # noqa: E402
    BRIDGE, HOOKS_DIR, ME, PARENT_PID, REPO_ROOT, WF, WORKFLOW_PY, WS,
    Case, _tokens, _version, claude_pane, plan_pane,
)

UEBERSICHT = "Übersicht"
MUTATING = ("pane close", "pane split", "pane run", "pane rename",
            "pane report-metadata", "pane send", "pane send-text", "pane send-keys")

# Wrapper vor dem #496-Stub: beantwortet `[--machine M] agent list` aus STUB_AGENTS
# (JSON {Rechner: [agents]}, lokal = "Server"); STUB_FAIL_MACHINE=M -> Exit 1 fuer M.
# Alles andere geht unveraendert an den #496-Stub (STUB_INNER).
WRAPPER_SOURCE = r'''
import json, os, sys
args = sys.argv[1:]
machine = "Server"
rest = list(args)
if len(rest) >= 2 and rest[0] == "--machine":
    machine, rest = rest[1], rest[2:]
if rest[:2] == ["agent", "list"]:
    log = os.environ.get("STUB_LOG")
    if log:
        with open(log, "ab") as fh:
            fh.write(b"".join(a.encode("utf-8", "replace") + b"\0" for a in args) + b"\n")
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
os.execv(sys.executable, [sys.executable, os.environ["STUB_INNER"]] + args)
'''

GH_FAIL = "#!/bin/sh\necho 'gh stub: offline' >&2\nexit 1\n"


# --- Fixture ---------------------------------------------------------------

class UCase(Case):
    """#496-Case plus Agentenliste, Auftrag, Rechner-Einstellung und scheiterndes gh."""

    def __init__(self, tmp_path: Path, label: str, workflow: bool = False,
                 machines=("iMac",)):
        super().__init__(tmp_path, label, workflow=workflow)
        cfg = "herdr:\n  enabled: true\n  plan_pane:\n    enabled: true\n"
        if machines is not None:
            cfg += "    machines: [" + ", ".join(machines) + "]\n"
        (self.proj / "config.yaml").write_text(cfg)
        self.inner = self.root / "herdr-inner"
        self.stub.rename(self.inner)
        self.stub.write_text(f"#!{sys.executable}\n" + WRAPPER_SOURCE)
        self.stub.chmod(self.stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        self.agents_file = self.root / "agents.json"
        self.write_agents({})
        self.bindir = self.root / "bin"
        self.bindir.mkdir()
        gh = self.bindir / "gh"
        gh.write_text(GH_FAIL)
        gh.chmod(0o755)

    def write_agents(self, by_machine: dict) -> None:
        self.agents_file.write_text(json.dumps(by_machine))

    def auftrag_file(self) -> Path:
        return self.proj / ".claude" / "auftrag" / f"herdr-{WS}.json"

    def write_auftrag(self, issues) -> None:
        path = self.auftrag_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "issues": [{"n": n, "status": s} for n, s in issues],
            "autark": False, "note": "", "spur": "",
            "created": "2026-12-06T10:00:00Z", "updated": "2026-12-06T10:00:00Z",
            "owner": {"key": f"herdr-{WS}", "pid": PARENT_PID, "boot": ""},
        }))

    def env(self, **extra) -> dict:
        env = super().env()
        env.update({
            "STUB_INNER": str(self.inner),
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


def _wait_for(pred, timeout: float = 25.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if pred():
            return True
        time.sleep(0.2)
    return pred()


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


# --- Inline-Test 3: Runner ---------------------------------------------------

def test_runner_opens_uebersicht_with_auftrag_and_keeps_it(tmp_path):
    c = UCase(tmp_path, "runner")
    c.write_world([claude_pane(cwd=c.cwd)])
    c.write_auftrag([(10, "open"), (11, "open")])
    res = c.runner()
    assert res.returncode == 0, res.stderr
    splits = c.of("pane split")
    assert len(splits) == 1, f"erwartet genau ein pane split, gesehen {c.calls()}"
    metas = [_tokens(cl) for cl in c.of("pane report-metadata")]
    assert any(t.get("workflow") == UEBERSICHT and t.get("owner") == ME for t in metas), (
        f"Token workflow={UEBERSICHT} fehlt: {metas}")
    assert c.closed() == [], c.calls()

    # Zweiter Lauf (= Neustart der Sitzung): Fenster bleibt, kein zweites Split
    before = len(c.calls())
    res = c.runner()
    assert res.returncode == 0, res.stderr
    later = c.calls()[before:]
    assert not [cl for cl in later if cl[:2] == ["pane", "split"]], f"zweites Split: {later}"
    assert not [cl for cl in later if cl[:2] == ["pane", "close"]], f"pane close: {later}"
    own = [p for p in c.panes().values() if (p.get("tokens") or {}).get("owner") == ME]
    assert len(own) == 1 and own[0]["tokens"].get("workflow") == UEBERSICHT, c.panes()


def test_runner_keeps_existing_uebersicht_pane_after_restart(tmp_path):
    c = UCase(tmp_path, "restart")
    c.write_auftrag([(10, "open")])
    c.write_world([claude_pane(cwd=c.cwd),
                   plan_pane("pp-ueb", c.cwd, owner=ME, workflow=UEBERSICHT,
                             version=_version())])
    res = c.runner()
    assert res.returncode == 0, res.stderr
    assert c.of("pane split") == [], c.calls()
    assert c.closed() == [], c.calls()
    assert "pp-ueb" in c.panes(), c.panes()


def test_runner_without_auftrag_and_workflow_opens_nothing(tmp_path):
    c = UCase(tmp_path, "leer")
    c.write_world([claude_pane(cwd=c.cwd)])
    res = c.runner()
    assert res.returncode == 0, res.stderr
    assert c.of("pane split") == [], f"ohne Auftrag gesplittet: {c.calls()}"

    # Auftrag ohne offene Issues: ebenfalls nichts
    c2 = UCase(tmp_path, "nur-erledigt")
    c2.write_world([claude_pane(cwd=c2.cwd)])
    c2.write_auftrag([(13, "done")])
    res = c2.runner()
    assert res.returncode == 0, res.stderr
    assert c2.of("pane split") == [], f"ohne offenes Issue gesplittet: {c2.calls()}"

    # Auftrag weg: ein altes eigenes Übersicht-Pane wird geschlossen
    c3 = UCase(tmp_path, "auftrag-weg")
    c3.write_world([claude_pane(cwd=c3.cwd),
                    plan_pane("pp-ueb", c3.cwd, owner=ME, workflow=UEBERSICHT,
                              version=_version())])
    res = c3.runner()
    assert res.returncode == 0, res.stderr
    assert c3.closed() == ["pp-ueb"], c3.calls()


def test_runner_with_workflow_still_shows_workflow(tmp_path):
    c = UCase(tmp_path, "mit-workflow", workflow=True)
    c.write_world([claude_pane(cwd=c.cwd)])
    c.write_auftrag([(10, "open")])
    res = c.runner()
    assert res.returncode == 0, res.stderr
    metas = [_tokens(cl) for cl in c.of("pane report-metadata")]
    assert any(t.get("workflow") == WF for t in metas), metas
    assert not any(t.get("workflow") == UEBERSICHT for t in metas), metas


# --- Inline-Test 4: plan --watch ----------------------------------------------

def test_plan_watch_shows_uebersicht_with_auftrag(tmp_path):
    c = UCase(tmp_path, "watch")
    _standard_world(c)
    res = c.workflow(["plan", "--watch"], OPENSPEC_PLAN_WATCH_ROUNDS="1",
                     OPENSPEC_PLAN_WATCH_INTERVAL="0")
    assert res.returncode == 0, res.stderr
    text = res.stdout
    assert "Kein aktiver Workflow" not in text, text
    l10 = _line_with(text, "#10")
    assert "arbeitet" in l10 and "6/8 ADVERSARY" in l10, text
    assert "wartet auf dich" in _line_with(text, "#11"), text
    assert "offen, keine Sitzung" in _line_with(text, "#12"), text
    assert "erledigt: #13" in text, text


def test_plan_watch_without_auftrag_unchanged(tmp_path):
    c = UCase(tmp_path, "watch-leer")
    res = c.workflow(["plan", "--watch"], OPENSPEC_PLAN_WATCH_ROUNDS="1",
                     OPENSPEC_PLAN_WATCH_INTERVAL="0")
    assert res.returncode == 0, res.stderr
    assert "Kein aktiver Workflow" in res.stdout, res.stdout
    assert "offen, keine Sitzung" not in res.stdout, res.stdout


# --- queue add stoesst das Fenster an ----------------------------------------

def test_queue_add_triggers_plan_pane(tmp_path):
    c = UCase(tmp_path, "queue")
    c.write_world([claude_pane(cwd=c.cwd)])
    res = c.workflow(["queue", "add", "10"])
    assert res.returncode == 0, res.stderr
    assert "QUEUE=" in res.stdout, res.stdout

    def opened() -> bool:
        return any(_tokens(cl).get("workflow") == UEBERSICHT
                   for cl in c.of("pane report-metadata"))

    assert _wait_for(opened), f"queue add hat das Plan-Fenster nicht geöffnet: {c.calls()}"
    assert len(c.of("pane split")) == 1, c.calls()


def test_queue_add_without_herdr_still_works(tmp_path):
    c = UCase(tmp_path, "queue-ohne-herdr")
    res = c.workflow(["queue", "add", "10"], HERDR_ENV=None, HERDR_PANE_ID=None,
                     HERDR_BIN_PATH=None)
    assert res.returncode == 0, res.stderr
    assert "QUEUE=" in res.stdout, res.stdout
    assert "Traceback" not in res.stderr, res.stderr
