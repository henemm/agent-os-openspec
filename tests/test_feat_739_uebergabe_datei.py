"""Übergabe-Datei je Phase und frische Sitzung an jeder Phasengrenze (Issue #739, Epic #734).

Spec: docs/specs/feat-739-uebergabe-datei.md (AC-1 bis AC-25; AC-22 und AC-24 liegen in
tests/test_feat_696_handoff_same.py bzw. tests/test_skills_sync.py).

Schnittstellen-Annahmen, gegen die diese Tests prüfen (die Spec lässt sie offen):
- Datei: `<Projekt-Root>/.claude/workflows/_handoff/<workflow>.md` (Projekt-Root =
  `find_project_root()`, also das Haupt-Repo). Markdown mit Abschnitts-Überschriften
  (`#`-Zeilen), deren Text die Wörter Ziel, Stand, Entscheidungen, Offene Punkte,
  Nächster Schritt (auch „Naechster“) und Dateien enthält (Groß/Klein egal). Stand nennt die
  Phase als State-Wert (z. B. `phase6_implement`) und das Wort „Freigabe“; Nächster Schritt
  nennt `expected_footer_command` (z. B. `/50-implement #547`); Pfade repo-relativ.
- `handoff_file.write_handoff(data)` (Modul `core/hooks/handoff_file.py`): Inhalt nur aus dem
  übergebenen State-Dict, Ziel-Pfad über `find_project_root()`; schreibt nur bei geändertem
  Inhalt, atomar (temporäre Datei + `os.replace`/`os.rename`); wirft nie, Fehler als Warnung
  auf stderr (Wort „Übergabe“ oder „handoff“). Auch ein Fehler, den `write_handoff` selbst
  wirft, lässt den Phasenwechsel durch (Aufrufer fail-open).
- `workflow.py phase` gibt `HANDOFF_FILE=<pfad>` aus (absolut oder relativ zum Projekt-Root).
- `workflow.py note "<Text>" [--offen] [--datei pfad:von-bis]`: Exit 0; ohne aktiven Workflow
  Exit 1 mit Meldung. Jede Notiz wird sofort in die Datei übernommen (State speichern).
- `workflow.py resume <N|name>`: wie `find` + `switch` + `status` + Dateiinhalt; kein Treffer:
  Zeile mit `KEIN laufender Workflow`, Exit 0.
- `workflow.py context`: Zeile `CONTEXT_HANDOFF=on` an jeder Grenze (unabhängig von der Phase
  des States), wenn `_same_handoff_possible()` gilt und die EIGENE Messung
  (`.claude/context_usage/<session>.json`) `tokens - baseline_tokens >=
  autonomy.handoff_min_growth_tokens` (Default 20000) zeigt. `autonomy.handoff_each_phase:
  false` (nur YAML-Literal false) stellt das 4.35.0-Verhalten her.
- Kontext-Hinweis im Modus manual (`post_bash`, `hook_utils.context_cut_note(stop=True)`)
  nennt „Übergabe-Datei“ oder den Pfad `_handoff/` sowie `/clear`.
- Startaufträge: `handoff_same_prompt` enthält `workflow.py resume <workflow>`; der
  Cloud-Startauftrag (`handoff_prompt`, Weg cloud) nennt die Wörter Ziel, Phase und
  nächster Schritt. Beide Startaufträge (`handoff_prompt`, `handoff_same_prompt`) enthalten
  eine Zeile, die sagt, dass die Nachfolgerin die Vorgängerin schließt, mit
  `herdr_bridge.py handoff-cleanup <pane>` (Pane = eigenes Pane der Absenderin oder
  `$OPENSPEC_HANDOFF_PREV_PANE`), ohne `herdr tab close`.
- Vermerk `handoff_same` im Workflow-State bekommt das Feld `pane` (= `HERDR_PANE_ID` der
  Aufruferin). `already` nur bei gleicher Pane oder Vermerk ohne `pane`; dabei kein
  herdr-Aufruf.
- Nachprüfung nach dem Start: die neue Pane muss per `pane get <neu>` (Exit 0) bzw.
  `pane list` auffindbar sein; sonst `STARTED=no` mit `REASON=`, kein Vermerk. Das
  Fake-Binary dieser Datei bedient beide Abfragen (`FAKE_GONE` = Liste verschwundener Panes).
- Runner `herdr_bridge.py handoff-cleanup <prev>` schließt auch bei letzter Marke ✅, wenn
  ein Workflow-State unter `<Projekt-Root>/.claude/workflows/` einen Vermerk
  `handoff_same` mit `pane == <prev>` trägt; nie bei ❗/‼️.
- `workflow.py handoff --same --start` und `handoff --start` geben bei `STARTED=yes` die
  Zeile `FOOTER=⏳ …` aus.

Kein Netz: herdr ist ein Fake-Binary (`HERDR_BIN_PATH`, `HERDR_ENV=1`, `HERDR_PANE_ID`), das
jeden Aufruf protokolliert. Alle Läufe im tmp-Projekt als Subprozess.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import (  # noqa: E402
    COMMANDS_DIR, HOOKS_DIR, NEW_PANE, PANE, REPO_ROOT, WF,
    _auftrag_any, _calls, _env, _git, _handoff, _kv, _of, _parse, _project,
)
from test_handoff_tab_694 import ALERT, DONE, PREV, WS, YOU  # noqa: E402
from test_feat_696_handoff_same import (  # noqa: E402
    BASELINE, BUDGET, NEXT, OVER, UNDER, _ctx_env, _ctx_lines, _full_env, _git_commit,
    _same, _set_state, _state, _state_file, _wf_project, _write_usage,
)
from test_handoff_workspace_743 import (  # noqa: E402
    PREV_WS, _closes, _fake as _fake743, _runner, _runner_env,
)
from test_context_stop_658 import (  # noqa: E402
    _env as _env658, _post_bash_note, _project as _project658,
)
from test_herdr_sidebar_466 import (  # noqa: E402
    PHASE_LISTENER, _env as _env466, _project as _project466, _spec_and_briefing, _write_wf,
)
import test_phase_skip_514 as skip514  # noqa: E402
import test_auto_approve_env_487 as aa487  # noqa: E402

NEXT_PHASE6 = "/50-implement #547"
GOAL = "Ziel-739: Wiedereinstieg ohne Verlauf"
GATE_OK = {"context_file": "docs/context/feat-547-x.md",
           "spec_file": "docs/specs/feat-547-x.md", "spec_approved": True,
           "red_test_done": True}
NEW_WS = "w10"
NEW_TAB = "w9:t2"
P2 = "pane-p2"
AT = "2026-12-05T10:00:00Z"
CONFIG_SHA_4_36_0 = "e6178a2fc2b41ab281769dc4e3495cb94cd01a0b1889f9a38b00f50475f4716a"

FAKE_HERDR = """#!{py}
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_HERDR_LOG"], "a") as f:
    f.write(json.dumps(args) + "\\n")
kind = args[:2]
gone = [p for p in os.environ.get("FAKE_GONE", "").split(",") if p]
def entry(pid, tab, ws):
    return {{"pane_id": pid, "tab_id": tab, "workspace_id": ws, "agent": "claude",
            "agent_status": "idle", "label": "", "tokens": {{}}}}
default = {{"{ws}": [entry("{own}", "w9:t1", "{ws}"), entry("{new}", "{new_tab}", "{ws}"),
                     entry("{p2}", "w9:t4", "{ws}")],
           "{new_ws}": [entry("{new}", "w10:t1", "{new_ws}")]}}
if kind == ["workspace", "create"]:
    print(json.dumps({{"result": {{"workspace": {{"workspace_id": "{new_ws}"}},
                                   "tab": {{"tab_id": "w10:t1"}},
                                   "root_pane": {{"pane_id": "{new}"}}}}}}))
    sys.exit(int(os.environ.get("FAKE_WS_EXIT", "0")))
if kind == ["tab", "create"]:
    print(json.dumps({{"result": {{"tab": {{"tab_id": "{new_tab}"}},
                                   "root_pane": {{"pane_id": "{new}"}}}}}}))
    sys.exit(0)
if kind == ["pane", "split"]:
    print(json.dumps({{"result": {{"pane": {{"pane_id": "{new}"}}}}}}))
    sys.exit(0)
if kind == ["pane", "run"]:
    sys.exit(int(os.environ.get("FAKE_RUN_EXIT", "0")))
if kind == ["pane", "get"]:
    pid = args[2] if len(args) > 2 else ""
    if pid in gone:
        print(json.dumps({{"error": {{"code": "pane_not_found", "message": pid}}}}))
        sys.exit(1)
    print(json.dumps({{"result": {{"pane": entry(pid, "{new_tab}", "{ws}")}}}}))
    sys.exit(0)
if kind == ["pane", "list"]:
    ws = args[args.index("--workspace") + 1] if "--workspace" in args else None
    panes = default.get(ws, []) if ws else [p for v in default.values() for p in v]
    print(json.dumps({{"result": {{"panes": [p for p in panes if p["pane_id"] not in gone]}}}}))
    sys.exit(0)
sys.exit(0)
"""


# --- Helpers ---------------------------------------------------------------

def _fake(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    exe = root / "herdr-fake-739"
    exe.write_text(FAKE_HERDR.format(py=sys.executable, ws=WS, own=PANE, new=NEW_PANE,
                                     new_tab=NEW_TAB, new_ws=NEW_WS, p2=P2))
    exe.chmod(0o755)
    return exe


def _wf(proj: Path, *args: str, env: dict, cwd: "Path | None" = None):
    return subprocess.run([sys.executable, str(proj / ".claude" / "hooks" / "workflow.py"),
                           *args], capture_output=True, text=True, env=env,
                          cwd=str(cwd or proj), timeout=60)


def _hf(proj: Path, name: str = WF) -> Path:
    return proj / ".claude" / "workflows" / "_handoff" / f"{name}.md"


def _read_hf(proj: Path, name: str = WF) -> str:
    path = _hf(proj, name)
    assert path.is_file(), f"Übergabe-Datei fehlt: {path}"
    return path.read_text(encoding="utf-8")


def _sections(text: str) -> dict:
    out, cur = {}, None
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            cur = line.strip().strip("#").strip().lower()
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def _section(text: str, *keys: str) -> str:
    for head, body in _sections(text).items():
        if any(k in head for k in keys):
            return body
    raise AssertionError(f"Abschnitt {keys} fehlt:\n{text}")


NEXT_KEYS = ("nächster schritt", "naechster schritt")


def _rich_project(root: Path, **state) -> Path:
    fields = dict(GATE_OK, current_phase="phase5_tdd_red",
                  issue_brief={"problem": "Verlauf zu lang", "goal": GOAL},
                  affected_files=["core/hooks/workflow.py", "core/hooks/handoff_file.py"])
    fields.update(state)
    return _wf_project(root, **fields)


def _phase6(proj: Path, env: dict):
    res = _wf(proj, "phase", "phase6_implement", env=env)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert _state(proj)["current_phase"] == "phase6_implement", _state(proj)
    return res


def _first_lines(text: str, n: int) -> list:
    return [l for l in text.splitlines() if l.strip()][:n]


HF_SCRIPT = """
import json, os, sys
sys.path.insert(0, sys.argv[1])
data = json.loads(open(sys.argv[2], encoding="utf-8").read())
if sys.argv[3] == "fail-replace":
    def boom(*a, **k):
        raise OSError("replace-739")
    os.replace = boom
    os.rename = boom
import handoff_file
handoff_file.write_handoff(data)
"""


def _write_handoff(proj: Path, data: dict, mode: str = "ok"):
    state = proj.parent / f"state-{mode}.json"
    state.write_text(json.dumps(data))
    script = proj.parent / "_hf_739.py"
    script.write_text(HF_SCRIPT)
    return subprocess.run([sys.executable, str(script), str(proj / ".claude" / "hooks"),
                           str(state), mode], capture_output=True, text=True,
                          env=_env(proj), cwd=str(proj), timeout=60)


def _prompt_hooks(prompt: str) -> str:
    m = re.search(r"python3 (\S+)/workflow\.py waiting --clear", prompt)
    assert m, prompt
    return m.group(1)


# --- AC-1 -------------------------------------------------------------------

def test_phase_writes_handoff_file_with_sections(tmp_path):
    """AC-1: `phase` schreibt die Übergabe-Datei mit Ziel, Stand, nächstem Schritt, Dateien."""
    proj = _rich_project(tmp_path / "p")
    _phase6(proj, _env(proj))
    text = _read_hf(proj)
    assert GOAL in _section(text, "ziel"), text
    stand = _section(text, "stand")
    assert "phase6_implement" in stand and "freigabe" in stand.lower(), text
    assert NEXT_PHASE6 in _section(text, *NEXT_KEYS), text
    files = _section(text, "dateien")
    for rel in ("docs/specs/feat-547-x.md", "docs/context/feat-547-x.md",
                "core/hooks/workflow.py", "core/hooks/handoff_file.py"):
        assert rel in files, (rel, text)
    assert str(proj) not in text and os.path.realpath(proj) not in text, "Pfade repo-relativ"


# --- AC-2 -------------------------------------------------------------------

def test_all_transition_paths_write_handoff_file(tmp_path):
    """AC-2: Freigabe-Stichwort (phase_listener), phase-skip und auto-approve schreiben die Datei."""
    # (a) Freigabe-Stichwort ueber den phase_listener
    proj = _project466(tmp_path / "listener")
    name = "feat-739-listener"
    _write_wf(proj, name, "phase3_spec", context_file="docs/context.md",
              spec_approved=False, **_spec_and_briefing(proj))
    res = subprocess.run([sys.executable, str(PHASE_LISTENER)],
                         input=json.dumps({"prompt": "approved"}), capture_output=True,
                         text=True, env=_env466(proj, tmp_path / "l.log", None, herdr=False,
                                                active=name),
                         cwd=str(proj), timeout=60)
    assert res.returncode == 0, res.stderr
    state = json.loads((proj / ".claude" / "workflows" / f"{name}.json").read_text())
    assert state["current_phase"] == "phase4_approved", "Testaufbau: Freigabe ging nicht durch"
    assert "phase4_approved" in _read_hf(proj, name)

    # (b) phase-skip
    proj = skip514._project(tmp_path / "skip")
    res = skip514._skip(proj)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert skip514._state(proj)["current_phase"] == "phase6_implement"
    assert "phase6_implement" in _read_hf(proj, skip514.WF_NAME)

    # (c) Spec-Freigabe per auto-approve (_apply_spec_approval)
    proj = aa487._project(tmp_path / "auto", "project:\n  name: x\n")
    res = aa487._cli(["auto-approve"], proj, "auto")
    assert aa487._state(proj)["current_phase"] == "phase4_approved", (res.stdout, res.stderr)
    assert "phase4_approved" in _read_hf(proj, aa487.WF)


# --- AC-3 -------------------------------------------------------------------

def test_handoff_file_limit_60_lines_4000_bytes_oldest_notes_dropped(tmp_path):
    """AC-3: viele Notizen -> höchstens 60 Zeilen/4000 Bytes, die ältesten fallen zuerst weg;
    lange Dateiliste -> Grenzen halten weiter."""
    proj = _rich_project(tmp_path / "p")
    env = _env(proj)
    total = 65
    for i in range(1, total + 1):
        res = _wf(proj, "note", f"Entscheidung Nr {i:03d}: " + "x" * 60, env=env)
        assert res.returncode == 0, (i, res.stdout, res.stderr)
    raw = _hf(proj).read_bytes() if _hf(proj).exists() else b""
    assert raw, "Übergabe-Datei fehlt"
    text = raw.decode("utf-8")
    assert len(raw) <= 4000, len(raw)
    assert len(text.splitlines()) <= 60, len(text.splitlines())
    kept = sorted(int(n) for n in re.findall(r"Entscheidung Nr (\d{3})", text))
    assert kept and kept[-1] == total, kept
    assert 1 not in kept, kept
    assert kept == list(range(kept[0], total + 1)), ("nur die ältesten fallen weg", kept)

    _set_state(proj, affected_files=[f"src/modul_{i:03d}/ein_recht_langer_dateiname_{i}.py"
                                     for i in range(150)])
    res = _wf(proj, "note", "Noch eine Entscheidung", env=env)
    assert res.returncode == 0, (res.stdout, res.stderr)
    raw = _hf(proj).read_bytes()
    assert len(raw) <= 4000 and len(raw.decode("utf-8").splitlines()) <= 60, len(raw)


# --- AC-4 -------------------------------------------------------------------

BOOM_WRAPPER = """
import runpy, sys
hooks = sys.argv[1]
sys.path.insert(0, hooks)
import handoff_file
def boom(*a, **k):
    raise RuntimeError("boom-739")
handoff_file.write_handoff = boom
sys.argv = [hooks + "/workflow.py", "phase", sys.argv[2]]
runpy.run_path(hooks + "/workflow.py", run_name="__main__")
"""


def test_write_failure_is_fail_open_phase_still_changes(tmp_path):
    """AC-4: Zielordner nicht beschreibbar bzw. write_handoff wirft -> Phase wechselt, Exit 0,
    Warnung auf stderr."""
    proj = _rich_project(tmp_path / "blocked")
    blocker = proj / ".claude" / "workflows" / "_handoff"
    blocker.write_text("kein Ordner")  # Datei statt Ordner: Schreiben muss scheitern
    res = _phase6(proj, _env(proj))
    assert re.search(r"(?i)übergabe|handoff", res.stderr), res.stderr
    assert blocker.is_file() and blocker.read_text() == "kein Ordner"

    proj = _rich_project(tmp_path / "boom")
    script = tmp_path / "_boom_739.py"
    script.write_text(BOOM_WRAPPER)
    res = subprocess.run([sys.executable, str(script), str(proj / ".claude" / "hooks"),
                          "phase6_implement"], capture_output=True, text=True,
                         env=_env(proj), cwd=str(proj), timeout=60)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "Traceback" not in res.stderr, res.stderr
    assert _state(proj)["current_phase"] == "phase6_implement", _state(proj)


# --- AC-5 -------------------------------------------------------------------

def test_write_only_on_change_and_atomic(tmp_path):
    """AC-5: gleicher Inhalt -> Datei unberührt; scheitert das Umbenennen, bleibt die alte
    Datei vollständig und kein Rest im Ordner."""
    proj = _rich_project(tmp_path / "p")
    data = _state(proj)
    res = _write_handoff(proj, data)
    assert res.returncode == 0, (res.stdout, res.stderr)
    path = _hf(proj)
    assert path.is_file(), res.stderr
    first = path.read_bytes()
    st = path.stat()
    time.sleep(0.05)

    res = _write_handoff(proj, data)
    assert res.returncode == 0, (res.stdout, res.stderr)
    again = path.stat()
    assert (again.st_mtime_ns, again.st_ino) == (st.st_mtime_ns, st.st_ino), \
        "unveränderter Inhalt darf nicht neu geschrieben werden"

    changed = dict(data, current_phase="phase6_implement")
    res = _write_handoff(proj, changed, "fail-replace")
    assert res.returncode == 0, ("write_handoff muss Fehler schlucken", res.stdout, res.stderr)
    assert path.read_bytes() == first, "keine halbe/neue Datei ohne erfolgreiches Umbenennen"
    assert sorted(p.name for p in path.parent.iterdir()) == [path.name], \
        list(path.parent.iterdir())

    res = _write_handoff(proj, changed)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "phase6_implement" in path.read_text(encoding="utf-8")
    assert sorted(p.name for p in path.parent.iterdir()) == [path.name]


# --- AC-6 -------------------------------------------------------------------

def test_complete_removes_handoff_file(tmp_path):
    """AC-6: `complete` entfernt die Übergabe-Datei; `.claude/workflows/` bleibt ignoriert."""
    proj = _wf_project(tmp_path / "c", workflow_type="feature-fast",
                       current_phase="phase7_validate",
                       spec_file="docs/specs/feat-547-x.md", spec_approved=True,
                       config="adr_gate:\n  enabled: false\npo_briefing_gate:\n  enabled: false\n")
    log = proj / ".claude" / "workflows" / "_log" / f"20261205100000_{WF}.yaml"
    log.write_text("outcome: success\n")
    spec = proj / "docs" / "specs" / "feat-547-x.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text("# Spec\n\n## Acceptance Criteria\n\n- **AC-1:** a\n")
    path = _hf(proj)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Übergabe\n\n## Ziel\n\nx\n", encoding="utf-8")
    res = _wf(proj, "complete", env=_env(proj))
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert (proj / ".claude" / "workflows" / "_archive" / f"{WF}.json").exists(), res.stdout
    assert not path.exists(), "Übergabe-Datei muss bei complete verschwinden"

    ignored = subprocess.run(["git", "check-ignore", "-q", f".claude/workflows/_handoff/{WF}.md"],
                             cwd=str(REPO_ROOT), capture_output=True, timeout=30)
    assert ignored.returncode == 0, ".claude/workflows/ muss von Git ignoriert bleiben"


# --- AC-7 -------------------------------------------------------------------

def test_note_command_sections_and_no_workflow_error(tmp_path):
    """AC-7: `note` landet unter Entscheidungen / offene Punkte / Dateien; ohne Workflow Exit 1."""
    proj = _rich_project(tmp_path / "p")
    env = _env(proj)
    for args in (("Entscheidung X",), ("Frage Y", "--offen"),
                 ("Z", "--datei", "core/hooks/workflow.py:10-20")):
        res = _wf(proj, "note", *args, env=env)
        assert res.returncode == 0, (args, res.stdout, res.stderr)
    text = _read_hf(proj)
    assert "Entscheidung X" in _section(text, "entscheidung"), text
    assert "Frage Y" in _section(text, "offene punkte"), text
    assert "Frage Y" not in _section(text, "entscheidung"), text
    assert "core/hooks/workflow.py:10-20" in _section(text, "dateien"), text

    (proj / ".claude" / "active_workflow").unlink()
    res = _wf(proj, "note", "ohne Workflow", env=env)
    assert res.returncode == 1, (res.stdout, res.stderr)
    assert (res.stdout + res.stderr).strip(), "Fehlermeldung erwartet"
    assert "Unknown command" not in res.stderr, res.stderr


# --- AC-8 -------------------------------------------------------------------

def test_resume_switches_and_prints_handoff(tmp_path):
    """AC-8: `resume 739` aktiviert den ersten Treffer, gibt Status und Dateiinhalt aus;
    kein Treffer -> `KEIN laufender Workflow`, Exit 0."""
    proj = _rich_project(tmp_path / "p")
    env = _env(proj)
    base = _state(proj)
    target, second = "feat-739-uebergabe", "fix-739-zwei"
    for name in (target, second):
        data = dict(base, name=name, issue_brief={"problem": "p", "goal": f"Ziel {name}"})
        (proj / ".claude" / "workflows" / f"{name}.json").write_text(json.dumps(data))
    assert _wf(proj, "switch", target, env=env).returncode == 0
    res = _wf(proj, "phase", "phase6_implement", env=env)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert _wf(proj, "switch", WF, env=env).returncode == 0
    text = _read_hf(proj, target)

    res = _wf(proj, "resume", "739", env=env)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert target in res.stdout and "Phase" in res.stdout, res.stdout
    for line in _first_lines(text, 3):
        assert line in res.stdout, (line, res.stdout)
    status = _wf(proj, "status", env=env)
    assert f"Workflow: {target}" in status.stdout, status.stdout

    res = _wf(proj, "resume", "999", env=env)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "KEIN laufender Workflow" in res.stdout, res.stdout
    assert f"Workflow: {target}" in _wf(proj, "status", env=env).stdout


# --- AC-9 -------------------------------------------------------------------

def _plugin(root: Path) -> Path:
    plugin = root / "plugin"
    (plugin / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (plugin / ".claude-plugin" / "plugin.json").write_text(json.dumps({"version": "9.9.9"}))
    (plugin / "skills").mkdir(exist_ok=True)
    return plugin


def _banner_context(proj: Path, plugin: Path, source: str) -> str:
    env = _env(proj, CLAUDE_PLUGIN_ROOT=str(plugin))
    res = subprocess.run([sys.executable, str(proj / ".claude" / "hooks" / "session_banner.py")],
                         input=json.dumps({"source": source, "cwd": str(proj)}),
                         capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip(), f"keine Banner-Ausgabe, stderr={res.stderr!r}"
    out = json.loads(res.stdout)
    return (out.get("hookSpecificOutput") or {}).get("additionalContext") or ""


def test_session_banner_embeds_handoff_for_all_sources(tmp_path):
    """AC-9: aktiver Workflow -> additionalContext enthält den Dateiinhalt (startup, clear,
    compact); ohne aktiven Workflow nicht."""
    proj = _rich_project(tmp_path / "p")
    plugin = _plugin(tmp_path)
    _phase6(proj, _env(proj))
    text = _read_hf(proj)
    head = _first_lines(text, 2)
    for source in ("startup", "clear", "compact"):
        ctx = _banner_context(proj, plugin, source)
        for line in head:
            assert line in ctx, (source, line, ctx)
        assert GOAL in ctx, (source, ctx)

    (proj / ".claude" / "active_workflow").unlink()
    for source in ("startup", "clear", "compact"):
        ctx = _banner_context(proj, plugin, source)
        assert GOAL not in ctx, (source, ctx)


# --- AC-10 ------------------------------------------------------------------

def test_start_prompts_use_resume_and_cloud_prompt_inlines_core(tmp_path):
    """AC-10: Startauftrag `--same` verweist auf `workflow.py resume <Workflow>`; der
    Cloud-Startauftrag nennt Ziel, Phase und nächsten Schritt selbst."""
    proj = _wf_project(tmp_path / "same")
    herdr = _fake(tmp_path / "same")
    res = _same(proj, env=_full_env(proj, herdr))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "HANDOFF") == "herdr" and prompt, res.stdout
    assert re.search(r"workflow\.py resume " + re.escape(WF) + r"\b", prompt), prompt

    proj = _project(tmp_path / "cloud")
    res = _handoff(proj, env=_env(proj, remote=True))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "HANDOFF") == "cloud" and prompt, res.stdout
    low = prompt.lower()
    for word in ("ziel", "phase", "nächster schritt"):
        assert word in low, (word, prompt)


# --- AC-11 ------------------------------------------------------------------

def test_phase_prints_handoff_file_line(tmp_path):
    """AC-11: `phase` gibt `HANDOFF_FILE=<pfad>` auf die vorhandene Datei aus."""
    proj = _rich_project(tmp_path / "p")
    res = _phase6(proj, _env(proj))
    value = _kv(res.stdout.splitlines(), "HANDOFF_FILE")
    assert value, res.stdout
    path = Path(value) if os.path.isabs(value) else proj / value
    assert path.is_file(), (value, res.stdout)
    assert os.path.realpath(path) == os.path.realpath(_hf(proj)), value


# --- AC-12 ------------------------------------------------------------------

BOUNDARY_PHASES = ("phase1_context", "phase2_analyse", "phase4_approved", "phase5_tdd_red",
                   "phase7_validate")


def test_context_handoff_on_at_each_boundary_with_growth(tmp_path):
    """AC-12: Auto, herdr, eigene Messung mit >= 20000 Wachstum, unter der Schwelle ->
    CONTEXT_HANDOFF=on an jeder Grenze 10->20 bis 50->60."""
    assert UNDER - BASELINE >= 20_000
    for phase in BOUNDARY_PHASES:
        proj = _wf_project(tmp_path / phase, config=BUDGET, current_phase=phase)
        herdr = _fake(tmp_path / phase)
        _write_usage(proj, UNDER)
        lines = _ctx_lines(proj, _full_env(proj, herdr))
        assert _kv(lines, "CONTEXT_CUT") == "off", (phase, lines)
        assert _kv(lines, "CONTEXT_HANDOFF") == "on", (phase, lines)
        assert lines[-2] == "CONTEXT_HANDOFF=on", (phase, lines)
        assert lines[-1] == "CONTEXT_STOP=off", (phase, lines)


# --- AC-13 ------------------------------------------------------------------

def _ctx_case(root: Path, tokens: int, extra_cfg: str = "", **env_kw) -> "list[str]":
    proj = _wf_project(root, config=BUDGET + extra_cfg)
    herdr = _fake(root)
    _write_usage(proj, tokens)
    return _ctx_lines(proj, _full_env(proj, herdr, **env_kw))


def test_context_handoff_off_below_min_growth_and_configurable(tmp_path):
    """AC-13: Wachstum unter `autonomy.handoff_min_growth_tokens` (Default 20000) -> off;
    gesetzter Wert verschiebt die Grenze."""
    small = BASELINE + 15_000
    assert _kv(_ctx_case(tmp_path / "default", small), "CONTEXT_HANDOFF") == "off"
    low = "autonomy:\n  mode: auto\n  handoff_min_growth_tokens: 10000\n"
    assert _kv(_ctx_case(tmp_path / "low", small, low), "CONTEXT_HANDOFF") == "on"
    high = "autonomy:\n  mode: auto\n  handoff_min_growth_tokens: 40000\n"
    assert _kv(_ctx_case(tmp_path / "high", UNDER, high), "CONTEXT_HANDOFF") == "off"
    assert _kv(_ctx_case(tmp_path / "high_ok", BASELINE + 45_000, high),
               "CONTEXT_HANDOFF") == "on"


# --- AC-14 ------------------------------------------------------------------

def test_handoff_each_phase_false_restores_threshold_behaviour(tmp_path):
    """AC-14: nur das Literal `false` schaltet ab (altes Schwellen-Verhalten)."""
    off = "autonomy:\n  mode: auto\n  handoff_each_phase: false\n"
    assert _kv(_ctx_case(tmp_path / "false_under", UNDER, off), "CONTEXT_HANDOFF") == "off"
    lines = _ctx_case(tmp_path / "false_over", OVER, off)
    assert _kv(lines, "CONTEXT_HANDOFF") == "on" and _kv(lines, "CONTEXT_CUT") == "on", lines
    for name, value in (("string", '"false"'), ("zero", "0"), ("empty", "")):
        cfg = f"autonomy:\n  mode: auto\n  handoff_each_phase: {value}\n"
        lines = _ctx_case(tmp_path / name, UNDER, cfg)
        assert _kv(lines, "CONTEXT_HANDOFF") == "on", (name, lines)


# --- AC-15 ------------------------------------------------------------------

def test_no_own_measurement_keeps_old_behaviour(tmp_path):
    """AC-15: nur fremde Messung -> altes Schwellen-Verhalten (unter Schwelle off);
    Gegenprobe mit eigener Messung -> on."""
    proj = _wf_project(tmp_path / "p", config=BUDGET)
    herdr = _fake(tmp_path / "p")
    _write_usage(proj, UNDER, session="fremde-sitzung")
    lines = _ctx_lines(proj, _full_env(proj, herdr))
    assert _kv(lines, "CONTEXT_HANDOFF") == "off", lines
    _write_usage(proj, UNDER)
    assert _kv(_ctx_lines(proj, _full_env(proj, herdr)), "CONTEXT_HANDOFF") == "on"


# --- AC-16 ------------------------------------------------------------------

def test_without_herdr_or_cloud_unchanged_manual_note_names_file(tmp_path):
    """AC-16: ohne Herdr-Pane oder in der Cloud -> CONTEXT_HANDOFF=off, Zeilen wie 4.35.0,
    kein herdr-Aufruf; im Modus manual nennt der Kontext-Hinweis Übergabe-Datei und /clear."""
    keys = ["CONTEXT_TOKENS", "CONTEXT_CUT", "CONTEXT_THRESHOLD", "CONTEXT_HANDOFF",
            "CONTEXT_STOP"]
    for name in ("no_pane", "cloud"):
        proj = _wf_project(tmp_path / name, config=BUDGET)
        herdr = _fake(tmp_path / name)
        _write_usage(proj, UNDER)
        env = _full_env(proj, herdr)
        if name == "no_pane":
            env.pop("HERDR_PANE_ID")
        else:
            env["CLAUDE_CODE_REMOTE"] = "true"
        lines = _ctx_lines(proj, env)
        assert [l.split("=", 1)[0] for l in lines] == keys, (name, lines)
        assert _kv(lines, "CONTEXT_HANDOFF") == "off", (name, lines)
        assert _kv(lines, "CONTEXT_STOP") == "off", (name, lines)
        assert _calls(proj) == [], (name, _calls(proj))

    root = _project658(tmp_path / "manual")
    note = _post_bash_note(root, _env658(root, autonomy="manual"))
    assert "/clear" in note, note
    assert re.search(r"Übergabe-Datei|_handoff/", note), note


# --- AC-17 ------------------------------------------------------------------

def test_same_handoff_hooks_path_relative_to_worktree(tmp_path):
    """AC-17 (#701): `handoff --same` aus einem Worktree -> Hook-Pfad relativ zur
    Worktree-Wurzel und dort vorhanden; kein Pfad über das Haupt-Repo. Plugin-Betrieb: absolut."""
    main = _wf_project(tmp_path / "m")
    _git_commit(main)
    wt = main / ".claude" / "worktrees" / "wt"
    _git(main, "worktree", "add", "-q", str(wt))
    shutil.copytree(main / ".claude" / "hooks", wt / ".claude" / "hooks")
    (wt / ".claude" / "active_workflow").write_text(WF)
    herdr = _fake(tmp_path / "m")
    env = _full_env(main, herdr)
    env.pop("CLAUDE_PROJECT_DIR", None)

    res = subprocess.run([sys.executable, str(wt / ".claude" / "hooks" / "workflow.py"),
                          "handoff", "--same"], capture_output=True, text=True, env=env,
                         cwd=str(wt), timeout=60)
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "HANDOFF") == "herdr" and prompt, (res.stdout, res.stderr)
    hooks = _prompt_hooks(prompt)
    assert not os.path.isabs(hooks), hooks
    assert (wt / hooks / "workflow.py").is_file(), hooks
    assert ".claude/worktrees" not in prompt, prompt

    plugin_hooks = tmp_path / "plugin" / "core" / "hooks"
    shutil.copytree(main / ".claude" / "hooks", plugin_hooks)
    env["CLAUDE_PLUGIN_ROOT"] = str(tmp_path / "plugin")
    res = subprocess.run([sys.executable, str(plugin_hooks / "workflow.py"), "handoff", "--same"],
                         capture_output=True, text=True, env=env, cwd=str(wt), timeout=60)
    lines, prompt = _parse(res.stdout)
    assert prompt, (res.stdout, res.stderr)
    hooks = _prompt_hooks(prompt)
    assert os.path.isabs(hooks) and (Path(hooks) / "workflow.py").is_file(), hooks


# --- AC-18 ------------------------------------------------------------------

def test_already_only_for_same_pane_legacy_marker_counts(tmp_path):
    """AC-18 (#706-2): Vermerk mit Pane P1 -> aus P1 already, aus P2 neuer Start; Vermerk ohne
    Pane -> already; bei already kein herdr-Aufruf. Ein Start vermerkt die eigene Pane."""
    proj = _wf_project(tmp_path / "fresh")
    herdr = _fake(tmp_path / "fresh")
    res = _same(proj, "--start", env=_full_env(proj, herdr))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "yes", (res.stdout, res.stderr)
    assert _state(proj)["handoff_same"].get("pane") == PANE, _state(proj)

    note = {"phase": "phase5_tdd_red", "next": NEXT, "at": AT, "pane": PANE}
    proj = _wf_project(tmp_path / "p1", red_test_done=True, current_phase="phase5_tdd_red",
                       handoff_same=note)
    herdr = _fake(tmp_path / "p1")
    res = _same(proj, "--start", env=_full_env(proj, herdr))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "already", (res.stdout, res.stderr)
    assert _calls(proj) == [], _calls(proj)

    proj = _wf_project(tmp_path / "p2", red_test_done=True, current_phase="phase5_tdd_red",
                       handoff_same=note)
    herdr = _fake(tmp_path / "p2")
    res = _same(proj, "--start", env=_full_env(proj, herdr, HERDR_PANE_ID=P2))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "yes", (res.stdout, res.stderr)
    # #763: Phasen-Uebergabe als eigener Arbeitsbereich, kein Tab
    assert len(_of(_calls(proj), "workspace create")) == 1, _calls(proj)
    assert _of(_calls(proj), "tab create") == [], _calls(proj)
    assert _state(proj)["handoff_same"].get("pane") == P2, _state(proj)

    legacy = {"phase": "phase5_tdd_red", "next": NEXT, "at": AT}
    proj = _wf_project(tmp_path / "legacy", red_test_done=True, current_phase="phase5_tdd_red",
                       handoff_same=legacy)
    herdr = _fake(tmp_path / "legacy")
    res = _same(proj, "--start", env=_full_env(proj, herdr, HERDR_PANE_ID=P2))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "already", (res.stdout, res.stderr)
    assert _calls(proj) == [], _calls(proj)


# --- AC-19 ------------------------------------------------------------------

def test_started_yes_only_after_pane_exists(tmp_path):
    """AC-19 (#719-1): pane run meldet Erfolg, die neue Pane existiert aber nicht ->
    STARTED=no mit REASON, kein Vermerk; existiert sie -> STARTED=yes."""
    proj = _wf_project(tmp_path / "gone")
    herdr = _fake(tmp_path / "gone")
    before = _state_file(proj).read_bytes()
    res = _same(proj, "--start", env=_full_env(proj, herdr, FAKE_GONE=NEW_PANE))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "no", (res.stdout, res.stderr)
    assert (_kv(lines, "REASON") or "").strip(), res.stdout
    assert _state_file(proj).read_bytes() == before, "kein Vermerk ohne vorhandene Pane"
    assert _of(_calls(proj), "pane run"), "pane run muss gelaufen sein (Testaufbau)"

    proj = _wf_project(tmp_path / "ok")
    herdr = _fake(tmp_path / "ok")
    res = _same(proj, "--start", env=_full_env(proj, herdr))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "yes", (res.stdout, res.stderr)

    # Weg ueber den Auftrag (`handoff --start`, Arbeitsbereich): gleiche Nachpruefung
    proj = _project(tmp_path / "auftrag")
    herdr = _fake(tmp_path / "auftrag")
    env = _env(proj, claude=True, herdr=herdr, HERDR_WORKSPACE_ID=WS, FAKE_GONE=NEW_PANE)
    res = _handoff(proj, "--start", env=env)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "no", (res.stdout, res.stderr)
    assert (_kv(lines, "REASON") or "").strip(), res.stdout
    assert "handoff" not in _auftrag_any(proj, WS), _auftrag_any(proj, WS)


# --- AC-20 ------------------------------------------------------------------

def _assert_close_sentence(prompt: str, label: str) -> None:
    hits = [l for l in prompt.splitlines() if "handoff-cleanup" in l]
    assert hits, (label, prompt)
    line = hits[0]
    assert re.search(r"schlie(ß|ss)", line) and "Vorgänger" in line, (label, line)
    m = re.search(r"herdr_bridge\.py handoff-cleanup (\S+)", line)
    assert m, (label, line)
    arg = m.group(1).strip("`\"'")
    assert arg == PANE or "OPENSPEC_HANDOFF_PREV_PANE" in arg, (label, arg)
    assert "herdr tab close" not in prompt, (label, prompt)


def test_start_prompts_contain_close_sentence_with_cleanup_fallback(tmp_path):
    """AC-20 (#719-2): beide Startaufträge nennen das Schließen der Vorgängerin samt
    Rückfall `handoff-cleanup <pane>`, ohne `herdr tab close`."""
    proj = _wf_project(tmp_path / "same")
    herdr = _fake(tmp_path / "same")
    res = _same(proj, env=_full_env(proj, herdr))
    _, prompt = _parse(res.stdout)
    assert prompt, (res.stdout, res.stderr)
    _assert_close_sentence(prompt, "handoff_same_prompt")

    proj = _project(tmp_path / "plain")
    herdr = _fake(tmp_path / "plain")
    res = _handoff(proj, env=_env(proj, claude=True, herdr=herdr))
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "HANDOFF") == "herdr" and prompt, (res.stdout, res.stderr)
    _assert_close_sentence(prompt, "handoff_prompt")


# --- AC-21 ------------------------------------------------------------------

def test_cleanup_closes_on_done_mark_with_marker_never_on_alarm_marks(tmp_path):
    """AC-21 (#716): letzte Marke ✅ + Vermerk mit Vorgänger-Pane -> schließen; ohne
    belegenden Vermerk oder bei ❗/‼️ nichts; `handoff` gibt `FOOTER=⏳ …` aus."""
    mark = {"phase": "phase5_tdd_red", "next": NEXT, "at": AT, "pane": PREV}
    cases = {
        "done_mark": (DONE, mark, True),
        "done_no_mark": (DONE, None, False),
        "done_other_pane": (DONE, dict(mark, pane="pane-fremd"), False),
        "you_mark": (YOU, mark, False),
        "alert_mark": (ALERT, mark, False),
    }
    for name, (screen, note, close) in cases.items():
        proj = _wf_project(tmp_path / name)
        if note is not None:
            _set_state(proj, handoff_same=note)
        herdr = _fake743(tmp_path / name)
        res = _runner(proj, _runner_env(proj, herdr, FAKE_SCREEN=f"Fertig.\n\n{screen}\n"))
        assert res.returncode == 0, (name, res.stdout, res.stderr)
        closes = _closes(proj)
        if close:
            assert closes == [["workspace", "close", PREV_WS]], (name, _calls(proj))
        else:
            assert closes == [], (name, _calls(proj))

    proj = _wf_project(tmp_path / "footer")
    herdr = _fake(tmp_path / "footer")
    res = _same(proj, "--start", env=_full_env(proj, herdr))
    lines = res.stdout.splitlines()
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    assert (_kv(lines, "FOOTER") or "").startswith("⏳"), res.stdout


# --- AC-23 ------------------------------------------------------------------

RESUME_COMMANDS = ("10-context", "20-analyse", "30-write-spec", "40-tdd-red", "50-implement",
                   "60-validate", "70-deploy", "80-workflow", "81-add-artifact", "82-test",
                   "83-user-story", "99-reset")


def test_command_texts_within_budget_and_use_resume():
    """AC-23: Summe der Befehlstexte <= 84250 Bytes; der Wiedereinstieg nennt
    `workflow.py resume` statt des Blocks find/switch/status."""
    total = sum(p.stat().st_size for p in COMMANDS_DIR.glob("*.md"))
    assert total <= 84250, total
    for name in RESUME_COMMANDS:
        text = (COMMANDS_DIR / f"{name}.md").read_text(encoding="utf-8")
        assert "workflow.py resume" in text, name
        assert "<NAME-aus-obigem-Output>" not in text, (name, "alter Wiedereinstieg-Block")


# --- AC-25 ------------------------------------------------------------------

def test_version_4_36_0_consistent_and_effective_config_unchanged():
    """AC-25: Versionsdateien und CHANGELOG stimmen; wirksame config.yaml unverändert.

    Abweichung vom Spec-Wortlaut (4.36.0): der Hauptstand hat 4.36.0 inzwischen selbst
    (#746), diese Auslieferung bekommt deshalb 4.37.0. Die Version darf später steigen,
    der CHANGELOG-Eintrag 4.37.0 mit #739 bleibt Pflicht. Die Config-Prüfung vergleicht
    das geparste YAML mit dem Stand von origin/main bei 4.36.0 (Hash, ohne git-Aufruf,
    damit der Test auch in einem flachen Checkout läuft); erlaubt sind nur Kommentare.
    """
    import hashlib
    import yaml
    plugin = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())
    version = plugin.get("version", "0")
    assert tuple(int(x) for x in version.split(".")) >= (4, 37, 0), version
    for name in ("CLAUDE.md", "README.md"):
        text = (REPO_ROOT / name).read_text(encoding="utf-8")
        assert f"**Version**: {version}" in text, name
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(r"^## \[4\.37\.0\][^\n]*\n(.*?)(?=^## \[)", changelog, re.M | re.S)
    assert m, "CHANGELOG ohne Abschnitt 4.37.0"
    assert "#739" in m.group(1), m.group(1)

    cfg = yaml.safe_load((REPO_ROOT / "config.yaml").read_text(encoding="utf-8"))
    (cfg.get("autonomy") or {}).pop("handoff_ort", None)  # #770: gewollte Einstellung
    (cfg.get("autonomy") or {}).pop("session_model", None)  # #782: gewollte Einstellung
    if not cfg.get("autonomy"):
        cfg["autonomy"] = None
    cfg["herdr"]["plan_pane"].pop("machines", None)  # #765: gewollte Einstellung
    digest = hashlib.sha256(json.dumps(cfg, sort_keys=True, ensure_ascii=False)
                            .encode("utf-8")).hexdigest()
    assert digest == CONFIG_SHA_4_36_0, "wirksame config.yaml geändert (nur Kommentare erlaubt)"
