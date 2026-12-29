"""Auftragsliste auf der Platte: Mehr-Issue-Auftrag ueberlebt `/clear` (Issue #551).

Spec: docs/specs/feat-551-auftragsliste.md (AC-1 bis AC-9).

Vertraege aus der Spec (Implementation Details), die diese Tests festlegen:
- Datei `<Haupt-Repo>/.claude/auftrag.json` (`find_project_root()`), gitignoriert,
  Form `{"issues": [{"n": int, "status": "open"|"done"}], "autark": bool, "note": str,
  "created": str, "updated": str}`; geschrieben per `atomic_write_text(path, text, root=)`.
- CLI `workflow.py queue [list|add <N..> [--autark] [--note T]|done <N>|clear]`:
  Ausgabe `QUEUE=<offen,kommagetrennt|none>`, `AUTARK=on|off`, `NEXT=<N|none>` und bei
  offenem Auftrag `PROMPT=/00-intake #<NEXT>` (autark ergaenzt um
  ` (autark: Auftrag aus .claude/auftrag.json weiter abarbeiten, kein Halt für /clear)`).
  Kill-Switch `auftrag.enabled: false` -> genau `QUEUE=disabled`, Exit 0, keine Schreibung.
- `end_state(..., queue_next=None, autark=False)`; feste Zeilen fuer ⏳ und ❗ (AC-4).
- `context` -> `CONTEXT_CUT=off` + `CONTEXT_REASON=AUTARK`; `autoclear` -> `AUTO_CLEAR=off`;
  `hook_utils.context_cut_note(tokens, threshold, autark=False)`.
- `hook_utils.auftrag_settings(config) -> {"enabled": bool}` (nur Literal `false` schaltet ab).

workflow.py/hook_utils werden erst im Testkoerper importiert, CLI und Hooks laufen als
Subprozess (frischer Config-Cache je Aufruf): fehlende Funktionen erscheinen als
Test-FAIL, nicht als Collection-Error.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
BANNER_PY = HOOKS_DIR / "session_banner.py"
COMMANDS_DIR = REPO_ROOT / "core" / "commands"
SKILLS_DIR = REPO_ROOT / "skills"

sys.path.insert(0, str(Path(__file__).resolve().parent))

AUTARK_SUFFIX = " (autark: Auftrag aus .claude/auftrag.json weiter abarbeiten, kein Halt für /clear)"
WAIT_548 = "⏳ Läuft noch: Claude startet #548 aus deinem Auftrag. Du musst nichts tun, ich melde mich."
YOU_548 = "❗ Du: /00-intake #548 — nächstes Issue aus deinem Auftrag"
KILL_CFG = "auftrag:\n  enabled: false\n"
CONTEXT_CFG = "context_budget:\n  enabled: true\n  clear_threshold_tokens: 100000\n"
WF547 = "feat-547-x"


# --- Helpers ---------------------------------------------------------------

def _wf():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _hu():
    sys.path.insert(0, str(HOOKS_DIR))
    import hook_utils  # noqa: PLC0415
    return hook_utils


def _env(proj: "Path | None" = None, **extra: str) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("OPENSPEC_", "HERDR_", "STUB_"))
           and k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID", "CLAUDE_PLUGIN_ROOT")}
    if proj is not None:
        env["CLAUDE_PROJECT_DIR"] = str(proj)
        home = proj / "_home"
        home.mkdir(exist_ok=True)
        env["HOME"] = str(home)
    env.update(extra)
    return env


def _cli(proj: Path, *args: str, env: "dict | None" = None, cwd: "Path | None" = None):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=env if env is not None else _env(proj),
                          cwd=str(cwd or proj), timeout=60)


def _kv(stdout: str, key: str) -> "str | None":
    for line in stdout.splitlines():
        if line.startswith(key + "="):
            return line[len(key) + 1:]
    return None


def _plain_project(root: Path, config: "str | None" = None) -> Path:
    """Main-Repo (.git als Verzeichnis), ohne Workflow."""
    root.mkdir(parents=True, exist_ok=True)
    (root / ".git").mkdir(exist_ok=True)
    (root / ".claude" / "workflows").mkdir(parents=True, exist_ok=True)
    if config is not None:
        (root / ".claude" / "config.yaml").write_text(config)
    return root


def _auftrag_path(root: Path) -> Path:
    return root / ".claude" / "auftrag.json"


def _write_auftrag(root: Path, issues, autark: bool = False, note: str = "") -> Path:
    path = _auftrag_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "issues": [{"n": n, "status": s} for n, s in issues],
        "autark": autark, "note": note,
        "created": "2026-11-09T10:00:00Z", "updated": "2026-11-09T10:00:00Z",
    }))
    return path


def _read_auftrag(root: Path) -> dict:
    return json.loads(_auftrag_path(root).read_text())


def _status_of(root: Path) -> dict:
    return {e["n"]: e["status"] for e in _read_auftrag(root)["issues"]}


def _data(name: str = WF547, phase: str = "phase8_complete", **fields) -> dict:
    data = {"name": name, "workflow_type": "feature", "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _active_project(root: Path, data: dict, config: "str | None" = None) -> Path:
    proj = _plain_project(root, config)
    wf_dir = proj / ".claude" / "workflows"
    (wf_dir / "_log").mkdir(exist_ok=True)
    (wf_dir / "_archive").mkdir(exist_ok=True)
    (wf_dir / f"{data['name']}.json").write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(data["name"])
    return proj


def _completable(root: Path, name: str = WF547, config: "str | None" = None) -> Path:
    """Wie tests/test_workflow_finish_alias.py: Fast Track mit erfuellten Vorbedingungen."""
    root.mkdir(parents=True, exist_ok=True)
    spec = root / "docs" / "specs" / "x.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text("## Architektur-Entscheidung (ADR)\n\n- **ADR-Nr.:** keine\n")
    wf_dir = root / ".claude" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / f"{name}.json").write_text(json.dumps({
        "name": name, "workflow_type": "feature-fast", "spec_file": "docs/specs/x.md",
        "spec_approved": True, "current_phase": "phase8_complete",
        "context_file": "docs/context/x.md", "affected_files": [], "test_artifacts": [],
        "adversary_verdict": None,
    }))
    (wf_dir / "_log").mkdir(exist_ok=True)
    (wf_dir / "_log" / f"20261109100000_{name}.yaml").write_text("outcome: success\n")
    (root / ".claude" / "active_workflow").write_text(name)
    if config is not None:
        (root / ".claude" / "config.yaml").write_text(config)
    return root


def _complete(proj: Path, name: str = WF547):
    return _cli(proj, "complete", env=_env(proj, OPENSPEC_ACTIVE_WORKFLOW=name))


# Kontext-Messung (Muster tests/test_kontext_haushalt.py): Hooks in .claude/hooks kopieren

def _ctx_project(root: Path, config: str = CONTEXT_CFG) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    hooks = root / ".claude" / "hooks"
    hooks.mkdir(parents=True)
    for f in HOOKS_DIR.glob("*.py"):
        shutil.copy(f, hooks / f.name)
    (root / ".claude" / "config.yaml").write_text(config)
    subprocess.run(["git", "init", "-q", "."], cwd=root, check=True)
    return root


def _ctx_run(root: Path, script: str, *args: str, stdin: "str | None" = None, **extra):
    # #658: Autonomie explizit (Cloud setzt OPENSPEC_AUTONOMY=auto); _env entfernt HERDR_*
    env = _env(**{"OPENSPEC_AUTONOMY": "manual", **extra})
    return subprocess.run([sys.executable, str(root / ".claude" / "hooks" / script), *args],
                          cwd=root, env=env, capture_output=True, text=True,
                          input=stdin, timeout=60)


def _transcript(path: Path, tokens: int) -> Path:
    rows = [{"type": "user", "message": {}},
            {"type": "assistant", "message": {"usage": {
                "input_tokens": 40, "cache_creation_input_tokens": 2000,
                "cache_read_input_tokens": tokens - 2040, "output_tokens": 5}}}]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    return path


def _post_bash_run(root: Path, tokens: int, session: str) -> subprocess.CompletedProcess:
    tr = _transcript(root / "t.jsonl", tokens)
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"},
                          "tool_response": {"stdout": "", "stderr": ""},
                          "session_id": session, "transcript_path": str(tr)})
    res = _ctx_run(root, "post_bash.py", stdin=payload)
    assert res.returncode == 0, res.stderr
    return res


def _post_bash_note(root: Path, tokens: int = 122_040, session: str = "s1") -> str:
    # #557: der erste Messwert einer Sitzung ist der Grundkontext (Baseline). Ein
    # kleiner Erstwert (20k) laesst die wirksame Schwelle bei 100k, wie vor #557.
    if not (root / ".claude" / "context_usage" / f"{session}.json").exists():
        assert _post_bash_run(root, 20_000, session).stdout.strip() == ""
    res = _post_bash_run(root, tokens, session)
    assert res.stdout.strip(), f"kein Kontext-Hinweis, stderr={res.stderr!r}"
    return json.loads(res.stdout)["hookSpecificOutput"]["additionalContext"]


def _context_lines(root: Path, session: str = "s1") -> list:
    res = _ctx_run(root, "workflow.py", "context", CLAUDE_CODE_SESSION_ID=session)
    assert res.returncode == 0, res.stderr
    return res.stdout.splitlines()


# `workflow.py autoclear` im Herdr-Pane mit eingeschaltetem Auto-/clear-Schalter.
# Lokale Helfer (#663: frueher aus tests/test_herdr_auto_clear_467.py importiert).

AC_WF = "feat-467-herdr-auto-clear"
AC_AUTO_ON = ("herdr:\n  auto_clear:\n    enabled: true\n    grace_s: 0\n"
              "    idle_timeout_s: 5\n    announce: true\n")
AC_STUB = "#!/bin/bash\nexit 0\n"


def _autoclear_case(root: Path, extra_config: str = ""):
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    data = {"name": AC_WF, "workflow_type": "feature", "current_phase": "phase6_implement",
            "phase_transitions": [], "phase_log": []}
    (proj / ".claude" / "workflows" / f"{AC_WF}.json").write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(AC_WF)
    (proj / "config.yaml").write_text(AC_AUTO_ON + extra_config)
    stub = root / "herdr-stub"
    stub.write_text(AC_STUB)
    stub.chmod(0o755)
    env = _env(proj, OPENSPEC_ACTIVE_WORKFLOW=AC_WF, OPENSPEC_AUTONOMY="auto",
               OPENSPEC_HERDR_AUTO_CLEAR="1", HERDR_ENV="1", HERDR_PANE_ID="pane-551",
               HERDR_BIN_PATH=str(stub))
    return proj, env


def _run_autoclear(proj: Path, env: dict):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), "autoclear"],
                          capture_output=True, text=True, env=env, cwd=str(proj),
                          timeout=30)


def _autoclear_state(proj: Path) -> dict:
    return json.loads((proj / ".claude" / "workflows" / f"{AC_WF}.json").read_text())


# status_note / Banner: frischer Prozess je Aufruf (Config-Cache)

def _status_note(proj: Path, data: dict) -> "str | None":
    code = ("import json, sys\n"
            f"sys.path.insert(0, {str(HOOKS_DIR)!r})\n"
            "import workflow\n"
            "print(json.dumps(workflow.status_note(json.loads(sys.stdin.read()))))\n")
    res = subprocess.run([sys.executable, "-c", code], input=json.dumps(data),
                         capture_output=True, text=True, env=_env(proj),
                         cwd=str(proj), timeout=60)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])


def _plugin(root: Path) -> Path:
    plugin = root / "plugin"
    (plugin / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (plugin / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "agent-os-openspec", "version": "9.9.9"}))
    (plugin / "skills").mkdir(exist_ok=True)
    return plugin


def _banner(proj: Path, plugin: Path, source: str) -> dict:
    env = _env(proj, CLAUDE_PLUGIN_ROOT=str(plugin))
    res = subprocess.run([sys.executable, str(BANNER_PY)],
                         input=json.dumps({"source": source, "cwd": str(proj)}),
                         capture_output=True, text=True, env=env, cwd=str(proj),
                         timeout=60)
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip(), f"keine Banner-Ausgabe, stderr={res.stderr!r}"
    return json.loads(res.stdout)


def _banner_context(out: dict) -> str:
    return (out.get("hookSpecificOutput") or {}).get("additionalContext") or ""


# --- AC-1 -------------------------------------------------------------------


# --- AC-2 -------------------------------------------------------------------

def _git(cwd: Path, *args: str):
    return subprocess.run(["git", "-c", "user.email=t@t.invalid", "-c", "user.name=T",
                           "-c", "commit.gpgsign=false", *args], cwd=cwd, check=True,
                          capture_output=True, text=True)


# --- AC-3 -------------------------------------------------------------------


# --- AC-4 -------------------------------------------------------------------


# --- AC-5 -------------------------------------------------------------------


# --- AC-6 -------------------------------------------------------------------


# --- AC-7 -------------------------------------------------------------------

def test_status_note_and_banner_mention_open_queue(tmp_path):
    data = _data(phase="phase7_validate")
    plugin = _plugin(tmp_path)

    # Ohne Auftrag: Referenz
    ref = _plain_project(tmp_path / "ref")
    ref_note = _status_note(ref, data)
    assert ref_note and "auftrag.json" not in ref_note, ref_note
    ref_banner = {src: _banner(ref, plugin, src) for src in ("startup", "clear", "compact")}
    for src, out in ref_banner.items():
        assert "auftrag.json" not in _banner_context(out), (src, out)
        assert "#548" not in _banner_context(out), (src, out)

    for autark in (True, False):
        proj = _plain_project(tmp_path / f"q-{autark}")
        _write_auftrag(proj, [(547, "done"), (548, "open"), (549, "open")], autark=autark,
                       note="Setze 547, 548 und 549 um")
        note = _status_note(proj, data)
        assert note, "status_note liefert einen Vermerk"
        assert note.startswith(ref_note.split("\n", 1)[0]), (ref_note, note)
        texts = {"status_note": note}
        for src in ("startup", "clear", "compact"):
            out = _banner(proj, plugin, src)
            assert out.get("systemMessage") == ref_banner[src].get("systemMessage"), (src, out)
            texts[f"banner:{src}"] = _banner_context(out)
        for where, text in texts.items():
            assert "#548" in text, (autark, where, text)
            assert "/00-intake #548" in text, (autark, where, text)
            if autark:
                assert "autark" in text.lower(), (where, text)
            else:
                assert "kein Halt für /clear" not in text, (where, text)


# --- AC-8 -------------------------------------------------------------------

def _paragraph_with(text: str, needle: str) -> str:
    for para in text.split("\n\n"):
        if needle in para:
            return para
    return ""


# --- AC-9 -------------------------------------------------------------------

