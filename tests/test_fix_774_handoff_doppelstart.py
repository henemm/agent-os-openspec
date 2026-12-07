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

Kein Netz: Fake-herdr aus tests/test_handoff_tab_694.py (protokolliert jeden Aufruf,
neue Pane per `FAKE_TAB_OUT` konfigurierbar), Fake-`claude`, tmp-Projekt mit Hook-Kopie.
Die Hooks laufen als echte Subprozesse aus der Hook-Kopie im tmp-Projekt.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_feat_696_handoff_same import (  # noqa: E402
    BUDGET, NEXT, OVER, _calls, _ctx_env, _fake, _full_env, _kv, _of, _parse, _same,
    _set_state, _state, _state_file, _wf_project, _write_usage,
)
from test_handoff_667 import COMMANDS_DIR, REPO_ROOT, SKILLS_DIR, WF  # noqa: E402

OLD = "w3Z"        # Vorgaengerin (hat uebergeben)
SUCC = "w41"       # gestartete Nachfolgerin
THIRD = "w43"      # dritte Sitzung
HALT_TEXT = "Übergabe ist erfolgt"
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

def _tab_out(pane: str) -> str:
    """Antwort von `tab create` des Fake-herdr mit der neuen Pane `pane`."""
    return json.dumps({"result": {"tab": {"tab_id": "w9:t2"},
                                  "root_pane": {"pane_id": pane}}})


def _gate_env(proj: Path, herdr: "Path | None", pane: "str | None") -> dict:
    """Env fuer die Gates: Projekt, optional herdr mit eigener Pane."""
    env = _ctx_env(proj, herdr=herdr)
    for key in ("CLAUDE_TOOL_INPUT", "CLAUDE_TOOL_NAME"):
        env.pop(key, None)
    if pane is not None:
        env["HERDR_PANE_ID"] = pane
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
    proj = _wf_project(tmp_path / "handoff", config=BUDGET)
    herdr = _fake(tmp_path / "handoff")
    _write_usage(proj, OVER)
    res = _wf(proj, "chain", "50-implement", env=_full_env(proj, herdr))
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
    """AC-5: Vermerk mit to=w41 -> dritte Pane bekommt already ohne Start;
    die Nachfolgerin w41 selbst startet genau eine Sitzung (#706-2)."""
    note = {"phase": PHASE, "next": NEXT, "at": "2026-12-07T10:00:00Z",
            "pane": OLD, "to": SUCC}

    proj = _wf_project(tmp_path / "third", config=BUDGET)
    herdr = _fake(tmp_path / "third")
    _set_state(proj, handoff_same=note, handed_over_panes=[OLD])
    res = _same(proj, "--start", env=_full_env(proj, herdr, HERDR_PANE_ID=THIRD))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "already", ("dritte Pane darf nicht neu starten",
                                               lines, _calls(proj))
    for kind in ("workspace create", "tab create", "pane split", "pane run"):
        assert _of(_calls(proj), kind) == [], (kind, _calls(proj))

    proj = _wf_project(tmp_path / "succ", config=BUDGET)
    herdr = _fake(tmp_path / "succ")
    _set_state(proj, handoff_same=note, handed_over_panes=[OLD])
    res = _same(proj, "--start", env=_full_env(proj, herdr, HERDR_PANE_ID=SUCC,
                                               FAKE_TAB_OUT=_tab_out("w44")))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (lines, res.stderr)
    assert len(_of(_calls(proj), "tab create")) == 1, _calls(proj)
    assert len(_of(_calls(proj), "pane run")) == 1, _calls(proj)


# --- AC-6 -------------------------------------------------------------------

def test_note_records_target_pane_and_legacy_note_unchanged(tmp_path):
    """AC-6: erfolgreicher Start aus w3Z -> handoff_same.to == w41, .pane == w3Z;
    Altvermerk ohne `to` verhaelt sich wie bisher."""
    proj = _wf_project(tmp_path / "new", config=BUDGET)
    herdr = _fake(tmp_path / "new")
    res = _same(proj, "--start", env=_full_env(proj, herdr, HERDR_PANE_ID=OLD,
                                               FAKE_TAB_OUT=_tab_out(SUCC)))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (lines, res.stderr)
    note = _state(proj).get("handoff_same")
    assert isinstance(note, dict), _state(proj)
    assert note.get("pane") == OLD, note
    assert note.get("to") == SUCC, ("Ziel-Pane fehlt im Vermerk (#774)", note)
    assert OLD in (_state(proj).get("handed_over_panes") or []), _state(proj)

    # Altvermerk ohne `to`: gleiche Pane -> already; andere Pane -> Start wie bisher
    legacy = {"phase": PHASE, "next": NEXT, "at": "2026-12-07T10:00:00Z", "pane": OLD}
    proj = _wf_project(tmp_path / "legacy_same", config=BUDGET)
    herdr = _fake(tmp_path / "legacy_same")
    _set_state(proj, handoff_same=legacy)
    res = _same(proj, "--start", env=_full_env(proj, herdr, HERDR_PANE_ID=OLD))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "already", res.stdout
    assert _of(_calls(proj), "tab create") == [], _calls(proj)

    proj = _wf_project(tmp_path / "legacy_other", config=BUDGET)
    herdr = _fake(tmp_path / "legacy_other")
    _set_state(proj, handoff_same=legacy)
    res = _same(proj, "--start", env=_full_env(proj, herdr, HERDR_PANE_ID=THIRD))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "yes", (res.stdout, res.stderr)
    assert len(_of(_calls(proj), "tab create")) == 1, _calls(proj)

    # Altvermerk ganz ohne Pane -> already (wie bisher)
    proj = _wf_project(tmp_path / "legacy_nopane", config=BUDGET)
    herdr = _fake(tmp_path / "legacy_nopane")
    _set_state(proj, handoff_same={"phase": PHASE, "next": NEXT,
                                   "at": "2026-12-07T10:00:00Z"})
    res = _same(proj, "--start", env=_full_env(proj, herdr, HERDR_PANE_ID=THIRD))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "already", res.stdout
    assert _of(_calls(proj), "tab create") == [], _calls(proj)


# --- AC-7 -------------------------------------------------------------------

def test_no_herdr_no_effect(tmp_path):
    """AC-7: ohne herdr (kein HERDR_ENV/HERDR_PANE_ID) keine Wirkung der Sperre."""
    proj, _ = _handed_over_project(tmp_path / "p")
    env = _gate_env(proj, None, None)
    assert "HERDR_PANE_ID" not in env and "HERDR_ENV" not in env, env
    for skill in PHASE_SKILLS:
        _assert_free(_skill(proj, skill, env), skill)
    _assert_free(_bash(proj, f"python3 {HOOKS_REL}/workflow.py chain 50-implement", env),
                 "chain")
    # Pane-ID ohne HERDR_ENV=1 zaehlt ebenfalls nicht
    env["HERDR_PANE_ID"] = OLD
    _assert_free(_skill(proj, "50-implement", env), "Pane ohne HERDR_ENV")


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
VERSION = "4.44.1"


def test_docs_skills_and_version_consistent():
    """AC-9: Befehlstexte nennen die erste Zeile, skills/ synchron, Version 4.44.1 mit #774."""
    for fname in PHASE_END_FILES:
        text = (COMMANDS_DIR / fname).read_text(encoding="utf-8")
        lines = [l for l in text.splitlines() if "workflow.py chain" in l]
        assert lines, (fname, "Phasenende mit `chain` fehlt")
        assert any(re.search(r"erste[nr]? Zeile", l) for l in lines), (
            fname, "Phasenende muss die erste Zeile als Ort der Entscheidung nennen", lines)
        skill = SKILLS_DIR / fname[:-3] / "SKILL.md"
        assert skill.exists(), skill
        assert any(re.search(r"erste[nr]? Zeile", l)
                   for l in skill.read_text(encoding="utf-8").splitlines()
                   if "workflow.py chain" in l), (str(skill), "Skill nicht neu generiert")

    res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                          "--check"], cwd=str(REPO_ROOT), capture_output=True, text=True,
                         timeout=60)
    assert res.returncode == 0, ("skills/ nicht synchron", res.stdout, res.stderr)

    plugin = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())
    # Seit 4.45.0 (#782) nicht mehr auf 4.44.1 festgenagelt: Versionen stimmen ueberein.
    version = plugin.get("version")
    assert tuple(map(int, version.split("."))) >= (4, 44, 1), version
    claude_md = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert f"**Version**: {version}" in claude_md, "CLAUDE.md-Versionszeile"
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(r"^## \[4\.44\.1\][^\n]*\n(.*?)(?=^## \[)", changelog, re.S | re.M)
    assert m, "CHANGELOG-Eintrag 4.44.1 fehlt"
    assert "#774" in m.group(1), "CHANGELOG 4.44.1 ohne Verweis auf #774"
