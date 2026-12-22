"""Übersicht zeigt gestartete Sitzungen (Issue #867).

Spec: docs/specs/fast/fix-867-gestartete-sitzungen.md (AC-1 bis AC-8).

Vertrag, den diese Tests festlegen:
- Nach erfolgreichem `herdr_bridge.start_session(...)` (neue Herdr-App; #1385: der alte
  Startweg Arbeitsbereich/Tab/Split ist entfernt) bzw.
  `herdr_bridge.start_session_remote(...)` nimmt die startende Sitzung das gestartete Issue
  als `{"n": N, "status": "open"}` in ihren eigenen Auftrag auf (#1383: das Plan-Fenster
  wird nicht mehr angestoßen).
- Issue-Ableitung `herdr_bridge.started_issue(prompt, label) -> int | None`: Label beginnt
  mit `#N`, sonst `/00-intake #N` im Startauftrag; sonst None. Rein, wirft nie.
- Projekt-Zuordnung `herdr_bridge.same_project(start_cwd, own_root) -> bool`: Repo-Name
  gleich (Regel wie `lage_uebersicht.repo_from_path`). Rein, wirft nie.
- Fremdes Projekt, kein Issue, gescheiterter Start, Kill-Switch `auftrag.enabled: false`:
  nichts geschrieben. Schreibfehler ändern das Start-Ergebnis nie.
- `workflow.py handoff --same --start` trägt nichts ein.

Kein Netz: lokale Starts laufen gegen den `hc`/`herdr-app`-Stub aus
tests/test_herdr_app_uebergabe_1116.py; Fernstarts gegen ein Fake-`herdr` (Muster
tests/test_handoff_workspace_743.py), das jeden Aufruf als JSON-Zeile protokolliert;
`--machine <m>` wird vorn abgestreift. Die Starts laufen in einem Treiber-Subprozess
(frische Config, eigene Env).
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import HOOKS_DIR, _calls, _git, _handoff, _kv, _parse  # noqa: E402
from test_handoff_tab_694 import WS  # noqa: E402
from test_herdr_app_uebergabe_1116 import (  # noqa: E402
    CLAUDE, ICH, NEU, SHELL, STUB, _same_app,
)

PANE = "pane-867"
NEW_PANE = "pane-new-867"
NEW_WS = "w867"
KILL_CFG = "auftrag:\n  enabled: false\n"

FAKE_HERDR = """#!{py}
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_HERDR_LOG"], "a") as f:
    f.write(json.dumps(args) + "\\n")
if args[:1] == ["--machine"]:
    args = args[2:]
kind = args[:2]
def code(name):
    return int(os.environ.get(name, "0"))
if kind == ["workspace", "create"]:
    print(json.dumps({{"result": {{"type": "workspace_created",
        "workspace": {{"workspace_id": "{new_ws}", "label": "x"}},
        "tab": {{"tab_id": "{new_ws}:t1"}},
        "root_pane": {{"pane_id": "{new}", "workspace_id": "{new_ws}"}}}}}}))
    sys.exit(code("FAKE_WS_EXIT"))
if kind == ["tab", "create"]:
    print(json.dumps({{"result": {{"tab": {{"tab_id": "{ws}:t7"}},
        "root_pane": {{"pane_id": "{new}"}}}}}}))
    sys.exit(code("FAKE_TAB_EXIT"))
if kind == ["pane", "split"]:
    print(json.dumps({{"result": {{"pane": {{"pane_id": "{new}"}}}}}}))
    sys.exit(code("FAKE_SPLIT_EXIT"))
if kind == ["pane", "run"]:
    sys.exit(code("FAKE_RUN_EXIT"))
if kind == ["pane", "get"]:
    print(json.dumps({{"result": {{"pane": {{"pane_id": args[2] if len(args) > 2 else "",
        "workspace_id": "{new_ws}", "agent": "claude", "agent_status": "working"}}}}}}))
    sys.exit(0)
if kind == ["pane", "list"]:
    print(json.dumps({{"result": {{"panes": []}}}}))
    sys.exit(0)
if kind == ["agent", "list"]:  # #918
    print(json.dumps({{"result": {{"agents": [{{"pane_id": "{new}", "agent": "claude"}}]}}}}))
    sys.exit(0)
sys.exit(0)
"""

DRIVER = r'''
import json, sys
hooks, spec_path = sys.argv[1], sys.argv[2]
sys.path.insert(0, hooks)
spec = json.loads(open(spec_path).read())
import hook_utils
import herdr_bridge
import herdr_app
herdr_bridge.SS_VERIFY_DELAY_S = 0
if spec.get("fast_fail"):
    herdr_app.READY_WAIT_S = 0.5
    herdr_app.START_TIMEOUT_S = 1.0
if spec.get("write_fails"):
    def boom(*a, **k):
        raise OSError("Schreibfehler (Test #867)")
    hook_utils.write_auftrag = boom
if spec["fn"] == "remote":
    result = herdr_bridge.start_session_remote(spec["prompt"], spec["cwd"], spec["label"],
                                               spec["machine"])
else:
    result = herdr_bridge.start_session(spec["prompt"], spec["cwd"], spec["label"],
                                        workspace=spec.get("workspace", True))
print("RESULT=" + json.dumps({"ok": result[0], "reason": result[1]}))
'''


# --- Helpers ---------------------------------------------------------------

def _proj(root: Path, name: str = "proj", config: "str | None" = None) -> Path:
    """tmp-Projekt `<root>/<name>`: echtes git-Repo, Hook-Kopie, kein Workflow, kein Auftrag."""
    proj = root / name
    proj.mkdir(parents=True)
    (proj / "_home").mkdir()
    _git(proj, "init", "-q", ".")
    hooks = proj / ".claude" / "hooks"
    hooks.mkdir(parents=True)
    for f in HOOKS_DIR.glob("*.py"):
        shutil.copy(f, hooks / f.name)
    if config is not None:
        (proj / ".claude" / "config.yaml").write_text(config)
    return proj


def _herdr(root: Path) -> Path:
    exe = root / "herdr-fake-867"
    exe.write_text(FAKE_HERDR.format(py=sys.executable, new=NEW_PANE, new_ws=NEW_WS, ws=WS))
    exe.chmod(0o755)
    return exe


def _app_root(proj: Path, neu: dict = CLAUDE) -> Path:
    """`hc`/`herdr-app`-Stub der neuen App neben dem Projekt; `neu` = neues Terminal."""
    root = proj.parent / "app-867"
    for name in ("hc", "herdr-app"):
        exe = root / "appbin" / name
        exe.parent.mkdir(parents=True, exist_ok=True)
        exe.write_text(STUB.format(py=sys.executable, neu=NEU))
        exe.chmod(0o755)
    (root / "sock").write_text("")
    (root / "welt.json").write_text(json.dumps({"_neu": neu, ICH: CLAUDE}))
    return root


def _app_calls(proj: Path, name: str) -> list:
    log = proj.parent / "app-867" / "calls.log"
    rows = [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
    return [r for r in rows if r[0] == name and r[1:2] != ["ls"]]


def _drv_env(proj: Path, herdr: Path, *, app: bool = True, neu: dict = CLAUDE,
             **extra) -> dict:
    """Lokal (`app`): Umgebung der neuen App; sonst altes herdr (nur Fernstart).
    CLAUDE_CODE_SESSION_ID ist in beiden Faellen die Auftrags-Kennung (`session-<WS>`, #1386)."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("OPENSPEC_", "HERDR_", "FAKE_", "GIT_", "HC_", "STUB_"))
           and k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID", "CLAUDE_PLUGIN_ROOT",
                         "CLAUDE_CODE_REMOTE", "CLAUDE_PID")}
    env.update(CLAUDE_PROJECT_DIR=str(proj), HOME=str(proj / "_home"),
               GIT_CONFIG_NOSYSTEM="1", CLAUDE_CODE_SESSION_ID=WS)
    if app:
        root = _app_root(proj, neu)
        env.update(STUB_ROOT=str(root), HC_TERMINAL_ID=ICH,
                   HC_TERMINAL_SOCKET=str(root / "sock"))
        env["PATH"] = str(root / "appbin") + os.pathsep + env.get("PATH", "")
    else:
        env.update(HERDR_ENV="1", HERDR_PANE_ID=PANE, HERDR_BIN_PATH=str(herdr),
                   FAKE_HERDR_LOG=str(proj.parent / "herdr.log"))
    env.update(extra)
    return env


def _start(proj: Path, *, cwd, label="#42 Kurztitel", prompt="Bitte weitermachen.",
           fn: str = "local", workspace: bool = True, machine: str = "imac",
           write_fails: bool = False, neu: dict = CLAUDE, fast_fail: bool = False,
           **env_extra) -> dict:
    """start_session(_remote) im Treiber-Subprozess; Rückgabe {"ok", "reason"}."""
    herdr = _herdr(proj.parent)
    spec = proj.parent / "spec-867.json"
    spec.write_text(json.dumps({"fn": fn, "prompt": prompt, "cwd": str(cwd), "label": label,
                                "machine": machine, "workspace": workspace,
                                "write_fails": write_fails, "fast_fail": fast_fail}))
    driver = proj.parent / "driver_867.py"
    driver.write_text(DRIVER)
    res = subprocess.run(
        [sys.executable, str(driver), str(proj / ".claude" / "hooks"), str(spec)],
        capture_output=True, text=True, env=_drv_env(proj, herdr, app=fn != "remote", neu=neu, **env_extra),
        cwd=str(proj), timeout=120)
    assert res.returncode == 0, (res.stdout, res.stderr)
    line = [l for l in res.stdout.splitlines() if l.startswith("RESULT=")]
    assert line, (res.stdout, res.stderr)
    return json.loads(line[-1][len("RESULT="):])


def _auftrag_file(proj: Path) -> Path:
    return proj / ".claude" / "auftrag" / f"session-{WS}.json"


def _auftrag(proj: Path) -> dict:
    path = _auftrag_file(proj)
    assert path.exists(), f"kein Auftrag unter {path}"
    return json.loads(path.read_text())


def _no_auftrag(proj: Path) -> None:
    assert not _auftrag_file(proj).exists(), _auftrag_file(proj).read_text()
    assert not (proj / ".claude" / "auftrag.json").exists()
    folder = proj / ".claude" / "auftrag"
    if folder.is_dir():
        assert list(folder.glob("*.json")) == [], list(folder.glob("*.json"))


def _issues(proj: Path) -> list:
    return _auftrag(proj)["issues"]


def _hb():
    sys.path.insert(0, str(HOOKS_DIR))
    import herdr_bridge  # noqa: PLC0415
    return herdr_bridge


# --- Reine Funktionen: Issue-Ableitung (AC-1, AC-2) --------------------------

@pytest.mark.parametrize("prompt,label,expected", [
    ("egal", "#42 Kurztitel", 42),
    ("egal", "#42", 42),
    ("/00-intake #43 bitte", "#42 Kurztitel", 42),
    ("/00-intake #43 bitte loslegen", "Paula plant", 43),
    ("Vorrede\n/00-intake #43\nRest", None, 43),
    ("Bitte weitermachen.", "Paula plant", None),
    ("Bitte weitermachen.", None, None),
    ("egal", "Fix #42 irgendwas", None),
    ("/50-implement #44", "Paula", None),
    (None, None, None),
    (42, ["#42"], None),
])
def test_started_issue_derivation(prompt, label, expected):
    """AC-1/AC-2: Label `#N …` zuerst, sonst `/00-intake #N` im Startauftrag, sonst None."""
    assert _hb().started_issue(prompt, label) == expected


# --- Reine Funktionen: Projekt-Zuordnung (AC-1, AC-3, AC-4, AC-8) ------------

@pytest.mark.parametrize("start,own,expected", [
    ("/home/hem/proj", "/home/hem/proj", True),
    ("/home/hem/proj/.claude/worktrees/fix-42", "/home/hem/proj", True),
    ("/home/hem/proj/", "/home/hem/proj", True),
    ("/Users/hem/Developer/proj", "/home/hem/proj", True),
    ("/Users/hem/Developer/proj/.claude/worktrees/x", "/home/hem/proj", True),
    ("/home/hem/other", "/home/hem/proj", False),
    ("/Users/hem/Developer/event-planer", "/home/hem/proj", False),
    # AC-8: verschachtelter Projektordner auf dem Mac
    ("/Users/hem/Developer/Meditationstimer/Meditationstimer",
     "/Users/hem/Developer/Meditationstimer/Meditationstimer", True),
    ("/Users/hem/Developer/Meditationstimer/Meditationstimer/.claude/worktrees/fix-229",
     "/Users/hem/Developer/Meditationstimer/Meditationstimer", True),
    ("/Users/hem/Developer/Meditationstimer",
     "/Users/hem/Developer/Meditationstimer/Meditationstimer", True),
    ("/Users/hem/Developer/event-planer",
     "/Users/hem/Developer/Meditationstimer/Meditationstimer", False),
])
def test_same_project_rule(start, own, expected):
    """AC-1/3/4/8: Repo-Name aus dem Pfad gleich (Worktree- und Mac-Pfad wie repo_from_path)."""
    assert _hb().same_project(start, own) is expected


@pytest.mark.parametrize("start,own", [
    (None, "/home/hem/proj"), ("", "/home/hem/proj"), (42, "/home/hem/proj"),
    ("/home/hem/proj", None), ("/home/hem/proj", ""), (object(), object()),
])
def test_same_project_never_raises_and_rejects_garbage(start, own):
    """Rein und fail-closed: unbrauchbare Eingaben -> False, nie eine Ausnahme."""
    assert _hb().same_project(start, own) is False


def test_same_project_path_objects(tmp_path):
    proj = tmp_path / "proj"
    assert _hb().same_project(proj / ".claude" / "worktrees" / "x", proj) is True


# --- AC-1 -------------------------------------------------------------------

def test_ac1_workspace_start_own_main_folder(tmp_path):
    """AC-1: ohne Workflow/Auftrag, Arbeitsbereich im Haupt-Ordner -> #42 offen."""
    proj = _proj(tmp_path)
    res = _start(proj, cwd=proj, label="#42 Kurztitel")
    assert res["ok"] is True, res
    assert _issues(proj) == [{"n": 42, "status": "open"}]
    starts = _app_calls(proj, "herdr-app")
    assert len(starts) == 1 and starts[0][1:3] == ["do", "space.new"], starts
    assert os.path.samefile(json.loads(starts[0][3])["folder"], proj), starts


def test_ac1_workspace_start_own_worktree(tmp_path):
    """AC-1: Startordner ist ein Worktree des eigenen Projekts."""
    proj = _proj(tmp_path)
    wt = proj / ".claude" / "worktrees" / "fix-42-x"
    wt.mkdir(parents=True)
    res = _start(proj, cwd=wt, label="#42 Kurztitel")
    assert res["ok"] is True, res
    assert _issues(proj) == [{"n": 42, "status": "open"}]
    assert not (wt / ".claude" / "auftrag").exists()


def test_ac1_fallback_hc_run_also_records(tmp_path):
    """AC-1: auch der Rückfallweg der App (`hc run`, kein Fenster) nimmt das Issue auf."""
    proj = _proj(tmp_path)
    res = _start(proj, cwd=proj, label="#42 Kurztitel", STUB_APP="fehler")
    assert res["ok"] is True, res
    assert [c for c in _app_calls(proj, "hc") if c[1:2] == ["run"]], _app_calls(proj, "hc")
    assert _issues(proj) == [{"n": 42, "status": "open"}]


def test_ac1_read_auftrag_sees_open_issue(tmp_path):
    """AC-1: hook_utils.read_auftrag der startenden Sitzung zeigt das offene Issue."""
    proj = _proj(tmp_path)
    assert _start(proj, cwd=proj, label="#42 Kurztitel")["ok"] is True
    probe = subprocess.run(
        [sys.executable, "-c",
         "import json, sys; sys.path.insert(0, sys.argv[1]); import hook_utils; "
         "a = hook_utils.read_auftrag(); print(json.dumps(a['issues'] if a else None))",
         str(proj / ".claude" / "hooks")],
        capture_output=True, text=True, env=_drv_env(proj, _herdr(tmp_path)), cwd=str(proj),
        timeout=60)
    assert probe.returncode == 0, probe.stderr
    assert json.loads(probe.stdout.strip().splitlines()[-1]) == [{"n": 42, "status": "open"}]


# --- AC-2 -------------------------------------------------------------------

def test_ac2_issue_from_intake_in_prompt(tmp_path):
    """AC-2: Label ohne `#N`, Startauftrag mit `/00-intake #43` -> #43 offen."""
    proj = _proj(tmp_path)
    res = _start(proj, cwd=proj, label="Paula plant",
                 prompt="Kontext vorab.\n/00-intake #43\nDanach weiter.")
    assert res["ok"] is True, res
    assert _issues(proj) == [{"n": 43, "status": "open"}]


def test_ac2_no_issue_no_entry(tmp_path):
    """Ohne `#N` im Label und ohne `/00-intake #N`: kein Eintrag."""
    proj = _proj(tmp_path)
    res = _start(proj, cwd=proj, label="Paula plant", prompt="Bitte weitermachen.")
    assert res["ok"] is True, res
    _no_auftrag(proj)


# --- AC-3 -------------------------------------------------------------------

def test_ac3_remote_start_mac_path_own_repo(tmp_path):
    """AC-3: Fernstart auf `/Users/<u>/Developer/<eigenes-repo>` -> Issue im eigenen Auftrag."""
    proj = _proj(tmp_path, name="proj")
    res = _start(proj, cwd="/Users/hem/Developer/proj", label="#44 Fern", fn="remote")
    assert res["ok"] is True, res
    calls = _calls(proj)
    assert any(c[:4] == ["--machine", "imac", "workspace", "create"] for c in calls), calls
    assert _issues(proj) == [{"n": 44, "status": "open"}]


def test_ac3_remote_start_foreign_repo_no_entry(tmp_path):
    """AC-3/AC-4: Fernstart in ein fremdes Repo -> nichts."""
    proj = _proj(tmp_path, name="proj")
    res = _start(proj, cwd="/Users/hem/Developer/event-planer", label="#44 Fern", fn="remote")
    assert res["ok"] is True, res
    _no_auftrag(proj)


# --- AC-4 -------------------------------------------------------------------

def test_ac4_foreign_project_no_entry_no_file(tmp_path):
    """AC-4: Start in einen Ordner eines anderen Projekts -> keine Auftragsdatei, nirgends."""
    proj = _proj(tmp_path / "a", name="proj")
    other = _proj(tmp_path / "b", name="other")
    res = _start(proj, cwd=other, label="#42 Kurztitel")
    assert res["ok"] is True, res
    _no_auftrag(proj)
    _no_auftrag(other)


def test_ac4_foreign_project_existing_auftrag_unchanged(tmp_path):
    """AC-4: vorhandener eigener Auftrag bleibt bytegleich bei fremdem Startordner."""
    proj = _proj(tmp_path / "a", name="proj")
    other = _proj(tmp_path / "b", name="other")
    path = _auftrag_file(proj)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"issues": [{"n": 7, "status": "open"}], "autark": False,
                                "note": "", "created": "2026-12-01T10:00:00Z",
                                "updated": "2026-12-01T10:00:00Z"}))
    before = path.read_bytes()
    assert _start(proj, cwd=other, label="#42 Kurztitel")["ok"] is True
    assert path.read_bytes() == before


# --- AC-5 -------------------------------------------------------------------

def _seed(proj: Path, issues) -> dict:
    data = {"issues": [{"n": n, "status": s} for n, s in issues], "autark": True,
            "note": "Notiz bleibt", "spur": "server",
            "handoff": {"issue": 7, "mode": "herdr", "at": "2026-12-01T10:00:00Z"},
            "created": "2026-12-01T10:00:00Z", "updated": "2026-12-01T10:00:00Z"}
    path = _auftrag_file(proj)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))
    return data


def _assert_fields_kept(proj: Path, seeded: dict) -> None:
    got = _auftrag(proj)
    for key in ("autark", "note", "spur", "handoff"):
        assert got.get(key) == seeded[key], (key, got)


def test_ac5_new_issue_appended_other_fields_kept(tmp_path):
    """AC-5 (Gegenprobe): neues #42 wird angehängt, autark/note/spur/handoff bleiben."""
    proj = _proj(tmp_path)
    seeded = _seed(proj, [(7, "open")])
    assert _start(proj, cwd=proj, label="#42 Kurztitel")["ok"] is True
    assert _issues(proj) == [{"n": 7, "status": "open"}, {"n": 42, "status": "open"}]
    _assert_fields_kept(proj, seeded)


@pytest.mark.parametrize("status", ["open", "done"])
def test_ac5_existing_issue_unchanged_no_duplicate(tmp_path, status):
    """AC-5: #42 schon da (offen oder erledigt) -> unverändert, kein Duplikat."""
    proj = _proj(tmp_path)
    seeded = _seed(proj, [(7, "open"), (42, status)])
    res = _start(proj, cwd=proj, label="#42 Kurztitel")
    assert res["ok"] is True, res
    assert _issues(proj) == [{"n": 7, "status": "open"}, {"n": 42, "status": status}]
    _assert_fields_kept(proj, seeded)


def test_ac5_new_issue_via_intake_appended_to_existing(tmp_path):
    """AC-5/AC-2: Aufnahme per `/00-intake #43` hängt an, Rest bleibt."""
    proj = _proj(tmp_path)
    seeded = _seed(proj, [(42, "done")])
    res = _start(proj, cwd=proj, label="Paula plant", prompt="/00-intake #43")
    assert res["ok"] is True, res
    assert _issues(proj) == [{"n": 42, "status": "done"}, {"n": 43, "status": "open"}]
    _assert_fields_kept(proj, seeded)


# --- AC-6 -------------------------------------------------------------------

def test_ac6_handoff_same_start_records_nothing(tmp_path):
    """AC-6: `handoff --same --start` startet die Nachfolgerin, trägt aber nichts ein."""
    app = _same_app(tmp_path / "p")
    res = _handoff(app.proj, "--same", "--start", env=app.umwelt(CLAUDE_CODE_SESSION_ID=WS))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    assert len(app.starts()) == 1, app.calls()
    _no_auftrag(app.proj)


# --- AC-7 -------------------------------------------------------------------

@pytest.mark.parametrize("kw,reason", [
    ({"neu": SHELL}, "Claude"),  # neues Terminal ohne Claude
    ({"STUB_APP": "haengt"}, "Zeitlimit"),  # Startbefehl haengt
])
def test_ac7_failed_start_writes_nothing(tmp_path, kw, reason):
    """AC-7: gescheiterter Start in der App -> (False, …), kein Eintrag."""
    proj = _proj(tmp_path)
    res = _start(proj, cwd=proj, label="#42 Kurztitel", fast_fail=True, **kw)
    assert res["ok"] is False and reason in res["reason"], res
    assert _app_calls(proj, "herdr-app"), "Start in der App nicht versucht"
    _no_auftrag(proj)


def test_ac7_failed_remote_start_writes_nothing(tmp_path):
    proj = _proj(tmp_path, name="proj")
    res = _start(proj, cwd="/Users/hem/Developer/proj", label="#44 Fern", fn="remote",
                 FAKE_RUN_EXIT="1")
    assert res["ok"] is False, res
    _no_auftrag(proj)


def test_ac7_kill_switch_writes_nothing_result_unchanged(tmp_path):
    """AC-7: Kill-Switch -> kein Eintrag, (ok, reason) wie ein Start ohne Vermerk."""
    base = _proj(tmp_path / "base")
    baseline = _start(base, cwd=base, label="Paula plant")
    _no_auftrag(base)
    proj = _proj(tmp_path / "kill", config=KILL_CFG)
    res = _start(proj, cwd=proj, label="#42 Kurztitel")
    assert (res["ok"], res["reason"]) == (baseline["ok"], baseline["reason"]) == (
        True, baseline["reason"]), (res, baseline)
    _no_auftrag(proj)


def test_ac7_write_error_keeps_start_result(tmp_path):
    """AC-7: Schreibfehler beim Vermerk -> start_session meldet trotzdem (True, Grund)."""
    base = _proj(tmp_path / "base")
    baseline = _start(base, cwd=base, label="Paula plant")
    proj = _proj(tmp_path / "err")
    (proj / ".claude" / "auftrag").write_text("kein Ordner")  # jeder Schreibweg scheitert
    res = _start(proj, cwd=proj, label="#42 Kurztitel", write_fails=True)
    assert res["ok"] is True, res
    assert res["reason"] == baseline["reason"], (res, baseline)


def test_ac7_write_error_remote_keeps_start_result(tmp_path):
    proj = _proj(tmp_path / "err", name="proj")
    (proj / ".claude" / "auftrag").write_text("kein Ordner")
    res = _start(proj, cwd="/Users/hem/Developer/proj", label="#44 Fern", fn="remote",
                 write_fails=True)
    assert res["ok"] is True, res


# --- AC-8 -------------------------------------------------------------------

def test_ac8_nested_project_folder_worktree_start(tmp_path):
    """AC-8: verschachteltes Projekt `<x>/Meditationstimer/Meditationstimer`, Start aus/in
    einen Worktree darunter -> #229 offen im eigenen Auftrag."""
    proj = _proj(tmp_path / "Developer" / "Meditationstimer", name="Meditationstimer")
    wt = proj / ".claude" / "worktrees" / "fix-229-x"
    wt.mkdir(parents=True)
    res = _start(proj, cwd=wt, label="#229 Timer")
    assert res["ok"] is True, res
    assert _issues(proj) == [{"n": 229, "status": "open"}]
