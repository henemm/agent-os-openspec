"""Hook-Einblendung je Prompt senken und messen (Issue #740, AC-6 bis AC-10).

Spec: docs/specs/feat-740-texte-kuerzen.md, Implementation Details Punkte 4 und 5.

Schnittstelle (vom Implementierer zu erfüllen):

1. `workflow.status_note(data, session_id=None)` — Statusvermerk für den
   UserPromptSubmit-Hook. Ohne `session_id` immer volle Regeln (fail-open). Mit
   `session_id`: volle Regeln nur beim ersten Prompt je Sitzung + Workflow + Phase +
   nächstem Schritt, danach nur die Kopfzeile (erste Zeile, enthält „AKTIVER WORKFLOW“
   und „Nächster Pflicht-Schritt“), plus Auftragssatz. Der Marker ist eine begrenzte
   Liste im State (Vorbild `plugin_refresh.py`, `notices[-MAX_NOTICES:]`).
2. `core/hooks/phase_listener.py` reicht `session_id` aus dem Hook-Payload an
   `status_note` weiter und hält den Marker fest (über Prozessgrenzen hinweg).
3. `core/hooks/session_banner.py` löscht bei SessionStart mit `source` clear, compact
   oder resume den Marker der Payload-`session_id` (empfohlener Helfer:
   `workflow.reset_status_note_marker(session_id)`); der Banner-Inhalt bleibt gleich.
4. `scripts/hook_report.py`:
   - `measure() -> list[dict]`: je Zeile `{"hook": str, "phase": str, "first": int,
     "follow": int}` = Zeichen der Einblendung beim ersten und beim Folge-Prompt je
     Phase, ohne Auftragssatz; für den Hook `phase_listener` mindestens alle Phasen aus
     `PHASES`. Deterministisch (fester Beispiel-Workflow, kein Bezug auf den echten State).
   - CLI: ohne Argument eine Tabelle (Hook, Phase, erster, Folge), `--json` gibt
     `json.dumps(measure())` aus. Exit 0.

Budgets: erster Prompt ≤ 800, Folge-Prompt ≤ 200 Zeichen (ohne Auftragssatz).
Vorher-Wert (Stand 4.37.0): rund 795 Zeichen je Prompt, bei jedem Prompt.

Geprüft wird das echte Hook-Verhalten als Subprozess in einem isolierten tmp-Projekt
(Muster aus tests/test_status_note_325.py: `.git`-Ordner, Workflow-State unter
`.claude/workflows/`, `OPENSPEC_ACTIVE_WORKFLOW`, eigenes HOME).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)
HOOKS = REPO_ROOT / "core" / "hooks"
LISTENER = HOOKS / "phase_listener.py"
BANNER = HOOKS / "session_banner.py"
HOOK_REPORT = REPO_ROOT / "scripts" / "hook_report.py"

WF = "feat-740-texte-kuerzen"
SID = "sid-740"
FIRST_BUDGET = 800
FOLLOW_BUDGET = 200
BEFORE_CHARS = 795   # Vorher-Wert je Prompt (Stand 4.37.0), steht im CHANGELOG 4.38.0
PHASES = ("phase1_context", "phase2_analyse", "phase3_spec", "phase4_approved",
          "phase5_tdd_red", "phase6_implement", "phase6b_adversary", "phase7_validate")
HEAD_MARKS = ("AKTIVER WORKFLOW", "Nächster Pflicht-Schritt")


# --- Helpers -----------------------------------------------------------------

def _project(root: Path, phase: str = "phase7_validate", **fields) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / ".git").mkdir(exist_ok=True)
    (root / "_home").mkdir(exist_ok=True)
    wf_dir = root / ".claude" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    data = {"name": WF, "workflow_type": "feature", "current_phase": phase, "issue": 740}
    data.update(fields)
    (wf_dir / f"{WF}.json").write_text(json.dumps(data))
    return root


def _update_state(proj: Path, **fields) -> None:
    """Felder ändern, Rest (auch einen Marker) erhalten."""
    path = proj / ".claude" / "workflows" / f"{WF}.json"
    data = json.loads(path.read_text())
    data.update(fields)
    path.write_text(json.dumps(data))


def _env(proj: Path, active: bool = True) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("OPENSPEC_", "HERDR_"))
           and k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID", "CLAUDE_PLUGIN_ROOT",
                         "CLAUDE_CODE_REMOTE")}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    if active:
        env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    return env


def _note(proj: Path, session: "str | None" = SID, prompt: str = "Wie ist der Stand?") -> str:
    """Einblendung des UserPromptSubmit-Hooks (reiner Text oder additionalContext)."""
    payload = {"prompt": prompt, "cwd": str(proj)}
    if session is not None:
        payload["session_id"] = session
    res = subprocess.run([sys.executable, str(LISTENER)], input=json.dumps(payload),
                         capture_output=True, text=True, env=_env(proj), cwd=str(proj),
                         timeout=60)
    assert res.returncode == 0, res.stderr
    assert "Traceback" not in res.stderr, res.stderr
    out = res.stdout.strip()
    if out.startswith("{"):
        try:
            data = json.loads(out)
        except ValueError:
            return out
        return str((data.get("hookSpecificOutput") or {}).get("additionalContext") or "").strip()
    return out


def _banner(proj: Path, source: str, session: str = SID, active: bool = True):
    payload = {"session_id": session, "source": source, "cwd": str(proj),
               "hook_event_name": "SessionStart"}
    res = subprocess.run([sys.executable, str(BANNER)], input=json.dumps(payload),
                         capture_output=True, text=True, env=_env(proj, active), cwd=str(proj),
                         timeout=60)
    assert res.returncode == 0, res.stderr
    assert "Traceback" not in res.stderr, res.stderr
    return res


def _assert_head(note: str, label: str) -> None:
    assert note, (label, "Einblendung fehlt ganz")
    head = note.splitlines()[0]
    for mark in HEAD_MARKS:
        assert mark in head, (label, f"Kopfzeile ohne „{mark}“", note)


def _is_full(note: str) -> bool:
    return len(note.splitlines()) > 1 and "phase8_complete" in note


def _is_head_only(note: str, first: str) -> bool:
    return note == first.splitlines()[0]


def _hook_report():
    if not HOOK_REPORT.is_file():
        pytest.fail("scripts/hook_report.py fehlt (#740)")
    sys.path.insert(0, str(HOOK_REPORT.parent))
    import hook_report  # noqa: PLC0415
    if not callable(getattr(hook_report, "measure", None)):
        pytest.fail("scripts/hook_report.py: Funktion measure() fehlt")
    return hook_report


# --- AC-6 -------------------------------------------------------------------

def test_prompt_budgets(tmp_path):
    """AC-6: je Phase erster Prompt ≤ 800, Folge-Prompt ≤ 200 Zeichen (echter Hook und
    Hook-Report)."""
    over = []
    for phase in PHASES:
        proj = _project(tmp_path / phase, phase=phase)
        first, follow = _note(proj), _note(proj)
        _assert_head(first, phase)
        _assert_head(follow, phase)
        if len(first) > FIRST_BUDGET or len(follow) > FOLLOW_BUDGET:
            over.append(f"{phase}: erster {len(first)}, Folge {len(follow)}")
    assert not over, (f"Über Budget (erster ≤ {FIRST_BUDGET}, Folge ≤ {FOLLOW_BUDGET} "
                      "Zeichen):\n  " + "\n  ".join(over))

    rows = _hook_report().measure()
    assert isinstance(rows, list) and rows, rows
    listener = {r["phase"]: r for r in rows if r.get("hook") == "phase_listener"}
    missing = [p for p in PHASES if p not in listener]
    assert not missing, f"hook_report.measure(): Phasen fehlen für phase_listener: {missing}"
    for phase in PHASES:
        row = listener[phase]
        assert isinstance(row["first"], int) and isinstance(row["follow"], int), row
        assert 0 < row["follow"] <= FOLLOW_BUDGET, row
        assert row["follow"] <= row["first"] <= FIRST_BUDGET, row


# --- AC-7 -------------------------------------------------------------------

def test_before_value_documented_and_report_formats():
    """AC-7: CHANGELOG nennt #740, hook_report.py liefert Tabelle und JSON.

    #817: ohne Abschnitt 4.38.0; der Vorher-Wert stand in einem eigenen Listenpunkt
    unter der #740-Ueberschrift, nicht im Eintrag mit der Nummer (Prosa, entfaellt)."""
    assert_changelog_mentions(740)

    report = _hook_report()
    table = subprocess.run([sys.executable, str(HOOK_REPORT)], capture_output=True,
                           text=True, cwd=str(REPO_ROOT), timeout=120)
    assert table.returncode == 0, table.stderr
    assert "phase_listener" in table.stdout, table.stdout
    for phase in PHASES:
        assert phase in table.stdout, (phase, table.stdout)

    js = subprocess.run([sys.executable, str(HOOK_REPORT), "--json"], capture_output=True,
                        text=True, cwd=str(REPO_ROOT), timeout=120)
    assert js.returncode == 0, js.stderr
    data = json.loads(js.stdout)
    assert data == report.measure(), "--json weicht von measure() ab"


# --- AC-8 -------------------------------------------------------------------

def test_status_note_debounce(tmp_path):
    """AC-8: zweiter Prompt (gleiche Sitzung, Workflow, Phase, Schritt) -> nur Kopfzeile;
    neue Phase oder neuer Schritt -> wieder volle Regeln."""
    proj = _project(tmp_path / "p", phase="phase7_validate")
    first = _note(proj)
    _assert_head(first, "erster Prompt")
    assert _is_full(first), ("erster Prompt ohne volle Regeln", first)

    second = _note(proj)
    _assert_head(second, "Folge-Prompt")
    assert _is_head_only(second, first), (
        "Folge-Prompt soll nur die Kopfzeile enthalten", second)
    assert len(second) <= FOLLOW_BUDGET, len(second)

    other = _note(proj, session="sid-740-andere")
    assert _is_full(other), ("andere Sitzung braucht volle Regeln", other)

    _update_state(proj, current_phase="phase5_tdd_red")      # neue Phase
    new_phase = _note(proj)
    _assert_head(new_phase, "neue Phase")
    assert "/40-tdd-red" in new_phase.splitlines()[0], new_phase
    assert _is_full(new_phase), ("neue Phase braucht volle Regeln", new_phase)
    assert _is_head_only(_note(proj), new_phase), "gleiche Phase erneut: nur Kopfzeile"

    _update_state(proj, red_test_done=True)                    # neuer Schritt, gleiche Phase
    new_step = _note(proj)
    assert "/50-implement" in new_step.splitlines()[0], new_step
    assert _is_full(new_step), ("neuer Schritt braucht volle Regeln", new_step)


# --- AC-9 -------------------------------------------------------------------

def test_status_note_failopen_and_reset(tmp_path):
    """AC-9: ohne session_id immer volle Regeln; SessionStart clear/compact/resume setzt
    den Marker zurück; die Kopfzeile steht in jedem Fall."""
    proj = _project(tmp_path / "nosid")
    for i in range(2):
        note = _note(proj, session=None)
        _assert_head(note, f"ohne session_id #{i + 1}")
        assert _is_full(note), ("ohne session_id immer volle Regeln", note)

    for source in ("clear", "compact", "resume"):
        proj = _project(tmp_path / source)
        first = _note(proj)
        second = _note(proj)
        _assert_head(second, source)
        assert _is_head_only(second, first), (source, "vor dem Reset nur Kopfzeile", second)
        _banner(proj, source)
        after = _note(proj)
        _assert_head(after, f"nach SessionStart {source}")
        assert _is_full(after), (f"nach SessionStart {source} fehlen die Regeln", after)


# --- AC-10 ------------------------------------------------------------------

# Wortlaut-Wächter (Stand 4.37.0): Sperr-Meldungen und Banner bleiben unverändert.
GATE_MESSAGES = {
    "edit_gate.py": [
        "BLOCKED: Das ändert, was freigegeben wurde ({where}).",
        "BLOCKED: Freigegebene Spec mit altem Briefing-Stempel (nur Gesamt-Hash) ",
        "BLOCKED: Protected state file: {pf}",
        "BLOCKED: Spec-Freeze ({where}): neue Fassung nicht sicher berechenbar ",
    ],
    "bash_gate.py": [
        "BLOCKED: Stop-lock active. {stop_lock_state(_root)[1]}",
        "BLOCKED: Zuweisung an OPENSPEC_AUTONOMY (Autonomie-Schalter, #481).",
        "BLOCKED: Schreibzugriff aus dem Worktree in den Haupt-Ordner (Worktree-Pflicht).",
        "BLOCKED: Commit ohne gültigen Testlauf-Stempel — {reason}",
        "BLOCKED: Merge gesperrt — Adversary verdict missing or not VERIFIED (#444).",
    ],
    "session_banner.py": [
        'lines = [f"agent-os-openspec {version} aktiv"]',
        "Übergabe-Datei des aktiven Workflows `{name}` ",
        "Cloud-Sitzungen nutzen noch einen älteren Stand des Frameworks; ",
    ],
}


def test_gate_messages_and_banner_unchanged(tmp_path):
    """AC-10: Sperr-Meldungen der Gates und SessionStart-Banner unverändert (Wächter).

    Im Kontext steht seit #1115 nur der Umgebungshinweis (höchstens 600 Zeichen)."""
    missing = []
    for name, messages in GATE_MESSAGES.items():
        src = (HOOKS / name).read_text(encoding="utf-8")
        missing += [f"{name}: {m!r}" for m in messages if m not in src]
    assert not missing, "Wortlaut geändert:\n  " + "\n  ".join(missing)

    version = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]
    proj = tmp_path / "leer"
    (proj / ".git").mkdir(parents=True)
    (proj / "_home").mkdir()
    res = _banner(proj, "compact", active=False)
    out = json.loads(res.stdout)
    kontext = out.pop("hookSpecificOutput")["additionalContext"]
    assert kontext.startswith("Umgebung: ") and len(kontext) <= 600, kontext
    assert out == {"systemMessage": f"agent-os-openspec {version} aktiv"}, out
