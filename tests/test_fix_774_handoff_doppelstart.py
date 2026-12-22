"""Übergabe an frische Sitzung: Vorgängerin hält an, kein Doppelstart (Issue #774).

Spec: docs/specs/fix-774-handoff-doppelstart.md (AC-1 bis AC-9).

Vertraege aus der Spec (Implementation Details), gegen die diese Tests pruefen:
- `workflow.py chain <skill>` gibt `CHAIN=` als ERSTE Zeile aus, danach die Zeilen von
  `autonomy`, `context` (und `handoff --same --start`), `PROMPT_BEGIN…PROMPT_END` am Ende.
- Steht die eigene Pane (`HERDR_ENV=1`, `HERDR_PANE_ID`) in `handed_over_panes` des
  aktiven Workflows, sperren
    * skill_gate.py Phasen-Skills (00-intake, 01-feature, 10…70; mit/ohne `/` und
      Plugin-Praefix) mit Exit 2 und „Übergabe ist erfolgt … ⏳“; 80-workflow u. a. frei,
    * bash_gate.py `workflow.py chain`, `workflow.py handoff … --start`, `workflow.py
      phase …`; lesende Unterbefehle (status, endstate, waiting, context) frei.
  Ohne herdr oder bei kaputtem State: keine Wirkung (fail-open, kein Traceback).
- `_handoff_same_start` schreibt die gestartete Pane (`info["pane"]`) als `to` in den
  Vermerk `handoff_same`. Vermerk mit `to`: Start nur aus der Pane `to`, sonst
  `STARTED=already`. Vermerk ohne `to` (Altstand): Verhalten wie bisher.

Kein Netz: Fake-herdr aus tests/test_handoff_tab_694.py fuer die Gates, Stub der neuen
Herdr-App (tests/test_herdr_app_uebergabe_1116.py, #1385) fuer die Starts (neues Terminal
immer `t77`), Fake-`claude`, tmp-Projekt mit Hook-Kopie.
Die Hooks laufen als echte Subprozesse aus der Hook-Kopie im tmp-Projekt.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_feat_696_handoff_same import (  # noqa: E402
    BUDGET, NEXT, OVER, _app, _app_env, _ctx_env, _fake, _kv, _parse, _same,
    _set_state, _state, _state_file, _wf_project, _write_usage,
)
from test_herdr_app_uebergabe_1116 import ICH, NEU  # noqa: E402
from test_handoff_667 import COMMANDS_DIR, REPO_ROOT, SKILLS_DIR, WF  # noqa: E402
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)

OLD = "w3Z"        # Vorgaengerin (hat uebergeben)
SUCC = "w41"       # gestartete Nachfolgerin
HALT_TEXT = "Übergabe ist erfolgt"
T_OLD, T_SUCC, T_THIRD = ICH, "t41", "t43"  # dieselben Rollen als Terminals der App
PHASE = "phase5_tdd_red"
HOOKS_REL = ".claude/hooks"

PHASE_SKILLS = ["50-implement", "/40-tdd-red", "agent-os-openspec:60-validate"]
BLOCK_BASH = [
    f"python3 {HOOKS_REL}/workflow.py chain 50-implement",
    f"python3 {HOOKS_REL}/workflow.py handoff --same --start",
    f"python3 {HOOKS_REL}/workflow.py phase phase6_implement",
]
FREE_BASH = [
    f"python3 {HOOKS_REL}/workflow.py status",
    f"python3 {HOOKS_REL}/workflow.py endstate",
    f"python3 {HOOKS_REL}/workflow.py waiting",
    f"python3 {HOOKS_REL}/workflow.py context",
]


# --- Helpers ---------------------------------------------------------------

def _gate_env(proj: Path, herdr: "Path | None", pane: "str | None") -> dict:
    """Env fuer die Gates: Projekt, optional Sitzung der neuen App mit eigener Terminal-ID
    (#1386: das alte herdr zaehlt nicht mehr)."""
    env = _ctx_env(proj, herdr=herdr)
    for key in ("CLAUDE_TOOL_INPUT", "CLAUDE_TOOL_NAME"):
        env.pop(key, None)
    if pane is not None:
        env["HC_TERMINAL_ID"] = pane
    return env


def _hook(proj: Path, name: str, payload: dict, env: dict) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(proj / ".claude" / "hooks" / name)],
                          input=json.dumps(payload), cwd=str(proj), env=env,
                          capture_output=True, text=True, timeout=60)


def _skill(proj: Path, skill: str, env: dict) -> subprocess.CompletedProcess:
    payload = {"session_id": "sid-774", "hook_event_name": "PreToolUse",
               "cwd": str(proj), "tool_name": "Skill", "tool_input": {"skill": skill}}
    return _hook(proj, "skill_gate.py", payload, env)


def _bash(proj: Path, command: str, env: dict) -> subprocess.CompletedProcess:
    payload = {"session_id": "sid-774", "transcript_path": str(proj / "t.jsonl"),
               "cwd": str(proj), "hook_event_name": "PreToolUse", "tool_name": "Bash",
               "tool_input": {"command": command, "description": "x"}}
    return _hook(proj, "bash_gate.py", payload, env)


def _assert_halt(res, label) -> None:
    out = res.stdout + res.stderr
    assert res.returncode == 2, (label, "Halt fuer uebergebene Pane erwartet (Exit 2)",
                                 res.returncode, out)
    assert HALT_TEXT in out, (label, f"Meldung „{HALT_TEXT}“ fehlt", out)
    assert "⏳" in out, (label, "Hinweis auf ⏳-Endzeile fehlt", out)


def _assert_free(res, label) -> None:
    out = res.stdout + res.stderr
    assert res.returncode == 0, (label, "durchlassen erwartet (Exit 0)", res.returncode, out)
    assert HALT_TEXT not in out, (label, out)
    assert "Traceback" not in res.stderr, (label, res.stderr)


def _handed_over_project(root: Path, panes=(OLD,)) -> "tuple[Path, Path]":
    proj = _wf_project(root, config=BUDGET)
    _set_state(proj, handed_over_panes=list(panes))
    return proj, _fake(root)


def _wf(proj: Path, *args: str, env: dict) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(proj / ".claude" / "hooks" / "workflow.py"),
                           *args], cwd=str(proj), env=env, capture_output=True, text=True,
                          timeout=60)


# --- AC-1 -------------------------------------------------------------------

def test_chain_decision_is_first_line(tmp_path):
    """AC-1: CHAIN= ist die erste Zeile; Messzeilen danach, Startauftrag am Ende."""
    # Mit Uebergabe: CHAIN=handoff zuerst
    app = _app(tmp_path / "handoff", config=BUDGET)
    proj = app.proj
    _write_usage(proj, OVER)
    res = _wf(proj, "chain", "50-implement", env=_app_env(app))
    assert res.returncode == 0, (res.stdout, res.stderr)
    raw = [l for l in res.stdout.splitlines() if l.strip()]
    assert raw, res.stdout
    assert raw[0] == "CHAIN=handoff", ("CHAIN= muss die erste Zeile sein (#774)", raw)
    assert sum(1 for l in raw if l.startswith("CHAIN=")) == 1, raw
    lines, prompt = _parse(res.stdout)
    for key in ("AUTONOMY", "CONTEXT_HANDOFF", "CONTEXT_STOP", "STARTED"):
        idx = [i for i, l in enumerate(lines) if l.startswith(key + "=")]
        assert idx and idx[0] > 0, (key, "Messzeile muss nach CHAIN= stehen", lines)
    assert prompt, "Startauftrag zwischen PROMPT_BEGIN/PROMPT_END fehlt"
    assert raw[-1] == "PROMPT_END", ("PROMPT_END muss am Ende stehen", raw[-3:])

    # Ohne Uebergabe: call (auto) bzw. wait (manual) als erste Zeile
    for mode, expected in (("auto", "call"), ("manual", "wait")):
        proj = _wf_project(tmp_path / mode, config=BUDGET)
        res = _wf(proj, "chain", "50-implement", env=_ctx_env(proj, autonomy=mode))
        assert res.returncode == 0, (mode, res.stdout, res.stderr)
        raw = [l for l in res.stdout.splitlines() if l.strip()]
        assert raw and raw[0] == f"CHAIN={expected}", (mode, raw)
        assert "PROMPT_BEGIN" not in raw, (mode, raw)

    # Modus manual ueber der Schwelle: stop als erste Zeile
    proj = _wf_project(tmp_path / "stop", config=BUDGET)
    _write_usage(proj, OVER)
    res = _wf(proj, "chain", "50-implement", env=_ctx_env(proj, autonomy="manual"))
    raw = [l for l in res.stdout.splitlines() if l.strip()]
    assert raw and raw[0] == "CHAIN=stop", raw


# --- AC-2 -------------------------------------------------------------------

def test_skill_gate_blocks_phase_skills_for_handed_over_pane(tmp_path):
    """AC-2: uebergebene Pane ruft keinen Phasen-Skill mehr auf; 80-workflow frei."""
    proj, herdr = _handed_over_project(tmp_path / "p")
    env = _gate_env(proj, herdr, OLD)
    for skill in PHASE_SKILLS:
        _assert_halt(_skill(proj, skill, env), skill)
    _assert_free(_skill(proj, "80-workflow", env), "80-workflow")
    _assert_free(_skill(proj, "agent-os-openspec:80-workflow", env), "80-workflow (Praefix)")


# --- AC-3 -------------------------------------------------------------------

def test_bash_gate_blocks_start_and_phase_for_handed_over_pane(tmp_path):
    """AC-3: chain / handoff --start / phase aus der uebergebenen Pane -> Exit 2;
    lesende Unterbefehle gehen durch."""
    proj, herdr = _handed_over_project(tmp_path / "p")
    env = _gate_env(proj, herdr, OLD)
    for cmd in FREE_BASH:
        _assert_free(_bash(proj, cmd, env), cmd)
    for cmd in BLOCK_BASH:
        _assert_halt(_bash(proj, cmd, env), cmd)


# --- AC-4 -------------------------------------------------------------------

def test_successor_pane_is_never_blocked(tmp_path):
    """AC-4: die Nachfolgerin (andere Pane) wird von keinem Gate angehalten."""
    proj, herdr = _handed_over_project(tmp_path / "p")
    env = _gate_env(proj, herdr, SUCC)
    _assert_free(_skill(proj, "50-implement", env), "Skill 50-implement (Nachfolgerin)")
    _assert_free(_bash(proj, f"python3 {HOOKS_REL}/workflow.py chain 60-validate", env),
                 "chain 60-validate (Nachfolgerin)")
    # Gegenprobe im selben Projekt: die Vorgaengerin wird angehalten
    old = _gate_env(proj, herdr, OLD)
    _assert_halt(_skill(proj, "50-implement", old), "Skill 50-implement (Vorgaengerin)")
    _assert_halt(_bash(proj, f"python3 {HOOKS_REL}/workflow.py chain 60-validate", old),
                 "chain 60-validate (Vorgaengerin)")


# --- AC-5 -------------------------------------------------------------------

def test_third_pane_gets_already_successor_may_restart(tmp_path):
    """AC-5: Vermerk mit to=Nachfolgerin -> dritte Pane bekommt already ohne Start;
    die Nachfolgerin selbst startet genau eine Sitzung (#706-2)."""
    note = {"phase": PHASE, "next": NEXT, "at": "2026-12-07T10:00:00Z",
            "pane": T_OLD, "to": T_SUCC}

    app = _app(tmp_path / "third", config=BUDGET)
    proj = app.proj
    _set_state(proj, handoff_same=note, handed_over_panes=[T_OLD])
    res = _same(proj, "--start", env=_app_env(app, me=T_THIRD))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "already", ("dritte Pane darf nicht neu starten",
                                               lines, app.calls())
    assert app.starts() == [], app.calls()

    app = _app(tmp_path / "succ", config=BUDGET)
    proj = app.proj
    _set_state(proj, handoff_same=note, handed_over_panes=[T_OLD])
    res = _same(proj, "--start", env=_app_env(app, me=T_SUCC))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (lines, res.stderr)
    assert len(app.starts()) == 1, app.calls()


# --- AC-6 -------------------------------------------------------------------

def test_note_records_target_pane_and_legacy_note_unchanged(tmp_path):
    """AC-6: erfolgreicher Start aus T_OLD -> handoff_same.to == neues Terminal,
    .pane == T_OLD; Altvermerk ohne `to` verhaelt sich wie bisher."""
    app = _app(tmp_path / "new", config=BUDGET)
    proj = app.proj
    res = _same(proj, "--start", env=_app_env(app, me=T_OLD))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (lines, res.stderr)
    note = _state(proj).get("handoff_same")
    assert isinstance(note, dict), _state(proj)
    assert note.get("pane") == T_OLD, note
    assert note.get("to") == NEU, ("Ziel-Pane fehlt im Vermerk (#774)", note)
    assert T_OLD in (_state(proj).get("handed_over_panes") or []), _state(proj)

    # Altvermerk ohne `to`: gleiche Pane -> already; andere Pane -> Start wie bisher
    legacy = {"phase": PHASE, "next": NEXT, "at": "2026-12-07T10:00:00Z", "pane": T_OLD}
    app = _app(tmp_path / "legacy_same", config=BUDGET)
    proj = app.proj
    _set_state(proj, handoff_same=legacy)
    res = _same(proj, "--start", env=_app_env(app, me=T_OLD))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "already", res.stdout
    assert app.starts() == [], app.calls()

    app = _app(tmp_path / "legacy_other", config=BUDGET)
    proj = app.proj
    _set_state(proj, handoff_same=legacy)
    res = _same(proj, "--start", env=_app_env(app, me=T_THIRD))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "yes", (res.stdout, res.stderr)
    assert len(app.starts()) == 1, app.calls()

    # Altvermerk ganz ohne Pane -> already (wie bisher)
    app = _app(tmp_path / "legacy_nopane", config=BUDGET)
    proj = app.proj
    _set_state(proj, handoff_same={"phase": PHASE, "next": NEXT,
                                   "at": "2026-12-07T10:00:00Z"})
    res = _same(proj, "--start", env=_app_env(app, me=T_THIRD))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "already", res.stdout
    assert app.starts() == [], app.calls()


# --- AC-7 -------------------------------------------------------------------

def test_no_herdr_no_effect(tmp_path):
    """AC-7: ohne eigene Sitzung (kein HC_TERMINAL_ID) keine Wirkung der Sperre."""
    proj, _ = _handed_over_project(tmp_path / "p")
    env = _gate_env(proj, None, None)
    assert "HC_TERMINAL_ID" not in env and "HERDR_ENV" not in env, env
    for skill in PHASE_SKILLS:
        _assert_free(_skill(proj, skill, env), skill)
    _assert_free(_bash(proj, f"python3 {HOOKS_REL}/workflow.py chain 50-implement", env),
                 "chain")
    # #1386: die Pane-ID des alten herdr zaehlt nicht mehr, auch mit HERDR_ENV=1
    env.update(HERDR_PANE_ID=OLD, HERDR_ENV="1")
    _assert_free(_skill(proj, "50-implement", env), "Pane des alten herdr")


# --- AC-8 -------------------------------------------------------------------

def test_broken_state_fails_open(tmp_path):
    """AC-8: kaputter State (ungueltiges JSON bzw. handed_over_panes kein Array) -> fail-open."""
    # handed_over_panes als String, der die Pane enthaelt (naive `in`-Pruefung waere True)
    proj, herdr = _handed_over_project(tmp_path / "str")
    _set_state(proj, handed_over_panes=OLD)
    env = _gate_env(proj, herdr, OLD)
    _assert_free(_skill(proj, "50-implement", env), "String-Liste: Skill")
    _assert_free(_bash(proj, f"python3 {HOOKS_REL}/workflow.py chain 50-implement", env),
                 "String-Liste: chain")

    # handed_over_panes als Objekt mit der Pane als Schluessel
    proj, herdr = _handed_over_project(tmp_path / "dict")
    _set_state(proj, handed_over_panes={OLD: True})
    env = _gate_env(proj, herdr, OLD)
    _assert_free(_skill(proj, "50-implement", env), "Objekt: Skill")
    _assert_free(_bash(proj, f"python3 {HOOKS_REL}/workflow.py chain 50-implement", env),
                 "Objekt: chain")

    # Workflow-State ist kein gueltiges JSON
    proj, herdr = _handed_over_project(tmp_path / "json")
    _state_file(proj).write_text('{"current_phase": "phase5_tdd_red", "handed_over_panes": ["w3Z"')
    env = _gate_env(proj, herdr, OLD)
    _assert_free(_skill(proj, "50-implement", env), "kaputtes JSON: Skill")
    _assert_free(_bash(proj, f"python3 {HOOKS_REL}/workflow.py chain 50-implement", env),
                 "kaputtes JSON: chain")


# --- AC-9 -------------------------------------------------------------------

PHASE_END_FILES = ["10-context.md", "20-analyse.md", "30-write-spec.md", "40-tdd-red.md",
                   "50-implement.md"]


def test_docs_skills_and_version_consistent():
    """AC-9: Phasenende nennt `workflow.py chain` mit dem Marker `CHAIN=`, skills/ synchron,
    #774 im CHANGELOG. #825: Token `CHAIN=` statt Prosa „erste Zeile“; dass die Entscheidung
    in der ersten Zeile steht, prüft test_chain_decision_is_first_line."""
    for fname in PHASE_END_FILES:
        for path in (COMMANDS_DIR / fname, SKILLS_DIR / fname[:-3] / "SKILL.md"):
            assert path.exists(), path
            lines = [l for l in path.read_text(encoding="utf-8").splitlines()
                     if "workflow.py chain" in l]
            assert lines, (str(path), "Phasenende mit `chain` fehlt")
            assert any("CHAIN=" in l for l in lines), (str(path), "Marker `CHAIN=` fehlt", lines)

    res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                          "--check"], cwd=str(REPO_ROOT), capture_output=True, text=True,
                         timeout=60)
    assert res.returncode == 0, ("skills/ nicht synchron", res.stdout, res.stderr)

    # #817: Versionen prueft zentral tests/test_readme_version_195.py.
    assert_changelog_mentions(774)
