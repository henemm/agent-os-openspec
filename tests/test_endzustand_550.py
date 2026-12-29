"""Genau drei eindeutige Endzustaende (Issue #550, umfasst #547).

Spec: docs/specs/fix-550-endzustand.md (AC-1 bis AC-12).

Vertraege, die diese Tests festlegen (aus der Spec, Abschnitt Implementation Details):
- `workflow.end_state(data, archived=False, deploy="off", autonomous=False)` ->
  `{"kind": "done"|"waiting"|"you", "line": str, "cmd": str|None}`; rein (kein I/O).
- Feste Wortlaute:
    `✅ Erledigt: <was>. Du kannst /clear ausführen und das nächste Issue starten.`
    `⏳ Läuft noch: <worauf>. Du musst nichts tun, ich melde mich.`
    `❗ Du: <Schritt> — <warum>`
- `workflow._plan_deploy_mode`: True/"configured" -> "configured", sonst "off".
- `workflow.NEXT_WHY`: Warum-Texte fuer Phasen < 8.
- `workflow.render_plan(..., deploy=..., autonomous=...)`: Schlusszeile = end_state line.
  (`autonomous` als Schluesselwort ist die Annahme dieses Tests; die Spec verlangt nur,
  dass Plan und Chat dieselbe Zeile zeigen, und AC-2 unterscheidet autonomous true/false.)
- CLI `workflow.py endstate [#N|name]` -> stdout `ENDSTATE=<kind>` und `FOOTER=<line>`;
  Exit 1 ohne Treffer. CLI `workflow.py waiting "<text>"` / `waiting --clear`
  (State-Feld `waiting_on`), jeder Phasenwechsel leert das Feld.
- `herdr_bridge.build_report`: Token `state` in {erledigt, läuft, du} fuer Phasen 1-7.

workflow.py/herdr_bridge.py werden erst im Testkoerper importiert, die CLI laeuft als
Subprozess: fehlende Funktionen erscheinen als Test-FAIL, nicht als Collection-Error.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
COMMANDS_DIR = REPO_ROOT / "core" / "commands"
SKILLS_DIR = REPO_ROOT / "skills"

WF = "fix-550-endzustand-demo"
ISSUE = "550"

DONE_TAIL = "."
WAIT_TAIL = ". Du musst nichts tun, ich melde mich."
LINE_RE = re.compile(r"^(✅ Erledigt|⏳ Läuft noch|❗ Du):")
KIND_PREFIX = {"done": "✅ Erledigt: ", "waiting": "⏳ Läuft noch: ", "you": "❗ Du: "}
STATE_TOKEN = {"done": "erledigt", "waiting": "läuft", "you": "du"}
STEP_MARKS = ("✔", "▶", "○", "✘")

HERDR = "herdr:\n  enabled: true\n"
DEPLOY_CFG = HERDR + "deploy:\n  command: \"echo deploy\"\n  verify: \"echo verify\"\n"
DEPLOY_AUTO_CFG = DEPLOY_CFG + "  autonomous: true\n"
NO_DEPLOY_CFG = HERDR

EARLY_PHASES = ("phase1_context", "phase2_analyse", "phase3_spec", "phase4_approved",
                "phase5_tdd_red", "phase6_implement", "phase6b_adversary",
                "phase7_validate")


# --- Helpers ---------------------------------------------------------------

def _wf():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _bridge():
    sys.path.insert(0, str(HOOKS_DIR))
    import herdr_bridge  # noqa: PLC0415
    return herdr_bridge


def _data(name: str = WF, phase: str = "phase8_complete", wtype: str = "feature",
          **fields) -> dict:
    data = {"name": name, "workflow_type": wtype, "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _last(text: str) -> str:
    return text.splitlines()[-1]


def _step_lines(text: str) -> list:
    return [ln for ln in text.splitlines() if ln[:1] in STEP_MARKS]


def _assert_form(line: str, kind: str):
    assert LINE_RE.match(line), line
    assert line.startswith(KIND_PREFIX[kind]), (kind, line)
    if kind == "done":
        assert line.endswith(DONE_TAIL), line
    elif kind == "waiting":
        assert line.endswith(WAIT_TAIL), line
    else:
        assert " — " in line, line


def _project(root: Path, config: "str | None", active: "dict | None" = None,
             archived: "dict | None" = None) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    wf_dir = proj / ".claude" / "workflows"
    (wf_dir / "_log").mkdir(parents=True)
    (wf_dir / "_archive").mkdir()
    (proj / "_home").mkdir()
    if config is not None:
        (proj / "config.yaml").write_text(config)
    if active is not None:
        (wf_dir / f"{active['name']}.json").write_text(json.dumps(active))
        (proj / ".claude" / "active_workflow").write_text(active["name"])
    if archived is not None:
        (wf_dir / "_archive" / f"{archived['name']}.json").write_text(json.dumps(archived))
    return proj


def _env(proj: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    return env


def _cli(proj: Path, *args: str):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=_env(proj), cwd=str(proj), timeout=30)


def _kv(stdout: str, key: str) -> "str | None":
    for line in stdout.splitlines():
        if line.startswith(key + "="):
            return line[len(key) + 1:]
    return None


# --- AC-1 -------------------------------------------------------------------

# test_no_fachliche_abnahme: gestrichen (#824), reine Prosa-Sperre; AC-1 aus #550 ist erfüllt.


# --- AC-2 -------------------------------------------------------------------


# --- AC-3 -------------------------------------------------------------------


# --- AC-4 -------------------------------------------------------------------

def test_failed_autonomous_is_you():
    wf = _wf()
    for archived in (False, True):
        es = wf.end_state(_data(deploy_status="failed"), archived=archived,
                          deploy="configured", autonomous=True)
        assert es["kind"] == "you", es
        assert es["line"].startswith(f"❗ Du: /70-deploy #{ISSUE} — Deploy fehlgeschlagen"), es
        assert (es.get("cmd") or "").startswith("/70-deploy"), es

    # Grund aus deploy_note, falls vorhanden
    es = wf.end_state(_data(deploy_status="failed", deploy_note="Healthcheck 502"),
                      archived=True, deploy="configured", autonomous=True)
    assert es["kind"] == "you", es
    assert "Healthcheck 502" in es["line"], es

    # Ohne Issue-Nummer: /70-deploy ohne #N
    es = wf.end_state(_data(name="demo-endstate", deploy_status="failed"),
                      archived=True, deploy="configured", autonomous=True)
    assert es["kind"] == "you", es
    assert es["line"].startswith("❗ Du: /70-deploy — Deploy fehlgeschlagen"), es


# --- AC-5 -------------------------------------------------------------------


# --- AC-6 -------------------------------------------------------------------


# --- AC-7 -------------------------------------------------------------------

def _assert_rule_text(text: str, where: str):
    for form in ("✅ Erledigt", "⏳ Läuft noch", "❗ Du"):
        assert form in text, (where, form)
    assert "ℹ️ Nichts zu tun" not in text, where
    assert "Nichts zu tun" not in text, where
    assert "workflow.py waiting" in text, where


    # #824: Datei-Scan auf „ℹ️ Nichts zu tun“ in Befehlen/Skills gestrichen; geprüft wird die Code-Ausgabe.


# --- AC-8 -------------------------------------------------------------------

# Wortlaut bewusst festgeschrieben (#817): "Offen beim PO" ist eine vom PO ausdruecklich verbotene Vorlage (#799)


# --- AC-9 -------------------------------------------------------------------

def test_herdr_state_token(monkeypatch):
    hb = _bridge()
    wf = _wf()
    assert "state" in hb.TOKEN_NAMES, hb.TOKEN_NAMES  # clear() raeumt es mit ab

    samples = [_data(phase=p) for p in EARLY_PHASES]
    samples.append(_data(phase="phase3_spec", spec_file="docs/specs/x.md"))
    for data in samples:
        rep = hb.build_report(data)
        assert rep is not None, data["current_phase"]
        kind = wf.end_state(data)["kind"]
        assert rep["tokens"].get("state") == STATE_TOKEN[kind], (data, rep)
        assert rep["tokens"]["state"] in ("erledigt", "läuft", "du"), rep

    # Auto-Freigabe laeuft -> läuft
    monkeypatch.setattr(wf, "_auto_approval_pending", lambda _d: True)
    data = _data(phase="phase3_spec", spec_file="docs/specs/x.md")
    assert wf.end_state(data)["kind"] == "waiting"
    assert hb.build_report(data)["tokens"].get("state") == "läuft"

    # Phase 8 leert die Leiste weiterhin
    assert hb.build_report(_data(phase="phase8_complete")) is None


# --- AC-10 ------------------------------------------------------------------

def test_early_phase_you_line_has_command_and_why(monkeypatch):
    wf = _wf()
    assert isinstance(wf.NEXT_WHY, dict) and wf.NEXT_WHY, "NEXT_WHY fehlt/leer"
    whys = {str(v) for v in wf.NEXT_WHY.values()}

    samples = [_data(phase=p) for p in EARLY_PHASES]
    samples.append(_data(phase="phase3_spec", spec_file="docs/specs/x.md"))
    for data in samples:
        step = wf.next_step(data)
        assert step, data
        es = wf.end_state(data)
        assert es["kind"] == "you", (data["current_phase"], es)
        line = es["line"]
        assert line.startswith("❗ Du: "), line
        head, sep, why = line[len("❗ Du: "):].partition(" — ")
        assert sep, line
        assert step in head, (step, line)
        assert why.strip(), line
        assert why in whys, (why, line)
        if step.startswith("/"):
            assert (es.get("cmd") or "").startswith(step), (step, es)

    # Konkret phase3_spec mit Spec: Freigabe-Wort, Warum aus NEXT_WHY
    es = wf.end_state(_data(phase="phase3_spec", spec_file="docs/specs/x.md"))
    assert "approved" in es["line"], es

    # Auto-Freigabe -> waiting, kein ❗
    monkeypatch.setattr(wf, "_auto_approval_pending", lambda _d: True)
    es = wf.end_state(_data(phase="phase3_spec", spec_file="docs/specs/x.md"))
    assert es["kind"] == "waiting", es
    _assert_form(es["line"], "waiting")
    assert "Auto-Freigabe der Spec läuft" in es["line"], es


# --- AC-12 ------------------------------------------------------------------


def test_1202_abschlusszeile_nennt_po_nie_als_ausfuehrenden():
    """#1202: Weder /clear noch /00-intake werden dem PO aufgetragen."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "wf1202", Path(__file__).resolve().parent.parent / "core" / "hooks" / "workflow.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for text in (mod.END_DONE, mod.END_DONE_SUGGEST):
        assert "Du kannst" not in text and "/clear" not in text, text
        assert "/00-intake" not in text, text
