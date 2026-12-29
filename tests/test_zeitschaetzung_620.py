"""Zeitschätzung für Workflows (Issue #620): Intake-Schätzung und Plan-Pane.

Das System lernt aus den archivierten Workflows (`phase_log` in
`.claude/workflows/_archive/*.json`): Restdauer je Vergleichs-Workflow =
`max(0, Dauer aktuelle Phase - verstrichen) + Summe der späteren Phasen`,
Spanne = Quantile 0.25/0.75 (lineare Interpolation), Punktwert = Median.
Zu wenige Erfahrungswerte -> Startwerte aus `time_estimate.defaults`,
skaliert mit dem Anteil offener Plan-Schritte.

Schnittstellen (Spec docs/specs/feat-620-zeitschaetzung.md):
- `load_archive_phase_durations(archive_dir=None) -> list[dict]`
- `estimate_remaining(data, history, config, now) -> dict | None` (pure)
- `render_plan(..., estimate=None)` mit Block `Start` / `Dauer` / `Ende`
- `_estimate_now()` (`_plan_watch` samt Archiv-Cache ist mit #1383 entfernt)
- CLI: `start <name> --score N`, `estimate`, `retro <name>` ("Schätzung vs. Ist")

#642 (docs/specs/fix-642-zeitschaetzung.md) ändert das Anzeigeformat: nur
Archiv-Workflows mit Aktivitätsdatei zählen (`clean`), ohne sie keine Zahl
(keine Startwerte mehr), keine „Dauer“-Zeile in der Prognose, Ende auf
Viertelstunden. Die Rechenlogik (Restdauer, Quantile, Median) prüft diese
Datei weiterhin; die Startwert-Tests sind durch #642 ersetzt.
"""

import json
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"

P1 = "phase1_context"
P2 = "phase2_analyse"
P3 = "phase3_spec"
P4 = "phase4_approved"
P5 = "phase5_tdd_red"
P6 = "phase6_implement"
P6B = "phase6b_adversary"
P7 = "phase7_validate"
P8 = "phase8_complete"
FULL_ORDER = (P1, P2, P3, P4, P5, P6, P6B, P7)

CFG = {"enabled": True, "min_samples": 3, "quantiles": [0.25, 0.75],
       "defaults": {"feature": [60, 240], "feature-fast": [20, 60]}}

CONFIG_ON = """time_estimate:
  enabled: true
  min_samples: 3
  quantiles: [0.25, 0.75]
  defaults:
    feature: [60, 240]
    feature-fast: [20, 60]
"""
CONFIG_OFF = """time_estimate:
  enabled: false
"""

NOW = datetime(2026, 11, 21, 14, 0, 0)
TIME_PREFIXES = ("Start  ", "Dauer  ", "Ende  ")


# --- Helpers ---------------------------------------------------------------

def _wf():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def _state(phase: str, now: datetime = NOW, in_phase_min: float = 0.0,
           elapsed_min: float = 90.0, wtype: str = "feature", score=None,
           name: str = "zeit-aktuell", **fields) -> dict:
    """Aktueller State: seit `elapsed_min` gestartet, seit `in_phase_min` in `phase`."""
    created = now - timedelta(minutes=elapsed_min)
    entered = now - timedelta(minutes=in_phase_min)
    first = P3 if wtype == "feature-fast" else P1
    log = []
    if entered > created:
        log.append({"phase": first, "entered_at": _iso(created), "exited_at": _iso(entered),
                    "duration_min": round((entered - created).total_seconds() / 60, 1)})
    log.append({"phase": phase, "entered_at": _iso(entered), "exited_at": None,
                "duration_min": None})
    data = {"name": name, "workflow_type": wtype, "current_phase": phase,
            "created": _iso(created), "last_updated": _iso(entered),
            "phase_transitions": [], "phase_log": log}
    if score is not None:
        data["intake_score"] = score
    data.update(fields)
    return data


def _h(phases: dict, wtype: str = "feature", stage=None) -> dict:
    """Ein Eintrag der geladenen Historie (Format von load_archive_phase_durations).

    #642: `clean` = mit Aktivitätsdatei; nur solche bilden die Vergleichsgruppe.
    """
    return {"type": wtype, "stage": stage, "phases": dict(phases), "clean": True}


def _activity(proj: Path, name: str, phases: dict) -> None:
    """Aktivitätsdatei (#628) zum Archiv-Workflow: macht ihn „sauber“ (#642)."""
    folder = proj / ".claude" / "workflows" / "_activity"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(json.dumps(
        {"last": "2026-11-01T18:00:00", "phases": {k: float(v) for k, v in phases.items()}}))


def _write_clean(proj: Path, data: dict, phases: dict) -> Path:
    """Archiv-Workflow mit passender Aktivitätsdatei (#642)."""
    _activity(proj, data["name"], phases)
    return _write_archived(proj, data)


def _closed_log(phases: dict, start: datetime) -> list:
    """Aufeinanderfolgende, abgeschlossene phase_log-Einträge."""
    log = []
    t = start
    for phase, minutes in phases.items():
        end = t + timedelta(minutes=minutes)
        log.append({"phase": phase, "entered_at": _iso(t), "exited_at": _iso(end),
                    "duration_min": float(minutes)})
        t = end
    return log


def _archived(name: str, phases: dict, wtype: str = "feature", score=None,
              start: datetime = datetime(2026, 11, 1, 9, 0), **fields) -> dict:
    data = {"name": name, "workflow_type": wtype, "current_phase": P8,
            "created": _iso(start), "phase_transitions": [],
            "phase_log": _closed_log(phases, start)}
    if score is not None:
        data["intake_score"] = score
    data.update(fields)
    return data


def _project(root: Path, config: "str | None" = CONFIG_ON) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_archive").mkdir(parents=True)
    (proj / "_home").mkdir()
    if config is not None:
        (proj / "openspec.yaml").write_text(config)
    return proj


def _case(tmp_path: Path, label: str, config: "str | None" = CONFIG_ON):
    root = tmp_path / label
    root.mkdir()
    proj = _project(root, config)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "GH_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    return proj, env


def _archive(proj: Path) -> Path:
    return proj / ".claude" / "workflows" / "_archive"


def _write_active(proj: Path, data: dict) -> None:
    (proj / ".claude" / "workflows" / f"{data['name']}.json").write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(data["name"])


def _write_archived(proj: Path, data: dict) -> Path:
    path = _archive(proj) / f"{data['name']}.json"
    path.write_text(json.dumps(data))
    return path


def _workflow(args, env, cwd, timeout: float = 30):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=env, cwd=str(cwd), timeout=timeout)


def _kv(stdout: str, key: str) -> "str | None":
    for line in stdout.splitlines():
        if line.startswith(key + "="):
            return line[len(key) + 1:]
    return None


def _time_lines(text: str) -> list:
    return [ln for ln in text.splitlines() if ln.startswith(TIME_PREFIXES)]


def _close(a: datetime, b: datetime, seconds: float = 60.0) -> bool:
    return abs((a - b).total_seconds()) <= seconds


# Historie für AC-2: Rest in Phase 6 bei 10 min Verstrichenem
#   W1: max(0, 30-10) + 10 + 20 = 50
#   W2: max(0, 60-10) + 20 + 10 = 80
#   W3: max(0,  5-10) +  5 + 10 = 15
#   W4: max(0, 40-10) +  0 + 30 = 60   (kein 6b)
# sortiert 15, 50, 60, 80 -> q25 = 15 + 0.75*35 = 41.25, Median 55, q75 = 60 + 0.25*20 = 65
HIST_AC2 = [
    _h({P1: 100, P2: 50, P5: 30, P6: 30, P6B: 10, P7: 20}),
    _h({P1: 10, P3: 40, P6: 60, P6B: 20, P7: 10}),
    _h({P1: 300, P6: 5, P6B: 5, P7: 10}),
    _h({P2: 7, P6: 40, P7: 30}),
]

# Historie für AC-3 (alle Phasen)
HIST_AC3 = [
    _h({P1: 10, P2: 10, P3: 20, P4: 5, P5: 15, P6: 30, P6B: 10, P7: 20}),
    _h({P1: 20, P2: 15, P3: 40, P4: 30, P5: 20, P6: 60, P6B: 20, P7: 10}),
    _h({P1: 5, P2: 5, P3: 10, P4: 2, P5: 5, P6: 5, P6B: 5, P7: 10}),
    _h({P1: 15, P2: 10, P3: 30, P4: 60, P5: 25, P6: 40, P7: 30}),
]


# =============================================================================
# AC-1: Archiv-Dauern laden
# =============================================================================

def _ac1_archive(archive: Path) -> None:
    start = datetime(2026, 11, 2, 9, 0)
    t = lambda m: _iso(start + timedelta(minutes=m))  # noqa: E731
    a = {"name": "a", "workflow_type": "feature", "intake_score": 2, "created": t(0),
         "phase_log": [
             {"phase": P1, "entered_at": t(0), "exited_at": t(10), "duration_min": 10.0},
             {"phase": P2, "entered_at": t(10), "exited_at": t(15), "duration_min": 5.0},
             {"phase": P1, "entered_at": t(15), "exited_at": t(22), "duration_min": 7.0},
             # exited_at ohne duration_min -> zaehlt nicht
             {"phase": P4, "entered_at": t(22), "exited_at": t(30), "duration_min": None},
             {"phase": P3, "entered_at": t(30), "exited_at": None, "duration_min": None},
         ]}
    b = _archived("b", {P1: 50, P2: 50}, status="abandoned", intake_score=3)
    c = {"name": "c", "workflow_type": "feature", "created": t(0),
         "phase_log": [{"phase": P1, "entered_at": t(0), "exited_at": None,
                        "duration_min": None}]}
    d = _archived("d", {P3: 20}, wtype="feature-fast")
    e = _archived("e", {P1: 3}, score=0)
    del e["workflow_type"]
    f = _archived("f", {P6: 12.5}, score=6)
    for item in (a, b, c, d, e, f):
        (archive / f"{item['name']}.json").write_text(json.dumps(item))
    (archive / "kaputt.json").write_text("{kaputt")


AC1_EXPECTED = sorted([
    ("feature", "1-3", ((P1, 17.0), (P2, 5.0))),
    ("feature-fast", "None", ((P3, 20.0),)),
    ("feature", "0", ((P1, 3.0),)),
    ("feature", "4-6", ((P6, 12.5),)),
])


def _norm_history(history: list) -> list:
    out = []
    for item in history:
        phases = tuple(sorted((k, float(v)) for k, v in item["phases"].items()))
        out.append((item["type"], str(item["stage"]), phases))
    return sorted(out)


# =============================================================================
# AC-2: Restdauer, Quantile, Median, Ende
# =============================================================================


# =============================================================================
# AC-3: wird präziser, lernt
# =============================================================================


# =============================================================================
# AC-4: Stufe -> Typ -> Startwerte
# =============================================================================


# =============================================================================
# AC-5: Plan-Block Start / Dauer / Ende
# =============================================================================

def _est(**over) -> dict:
    est = {"low_min": 30.0, "mid_min": 60.0, "high_min": 110.0, "elapsed_min": 40.0,
           "total_low_min": 70.0, "total_high_min": 150.0, "n": 7, "source": "archive",
           "start": datetime(2026, 11, 21, 12, 30), "end_low": datetime(2026, 11, 21, 15, 40),
           "end_high": datetime(2026, 11, 21, 17, 0), "now": NOW}
    est.update(over)
    return est


# =============================================================================
# AC-6: abgeschlossen / archiviert -> tatsächliche Werte
# =============================================================================

def _done_data(**over) -> dict:
    data = _archived("zeit-fertig", {P1: 15, P2: 30, P3: 60}, ship_status="done",
                     start=datetime(2026, 11, 20, 9, 0))
    data.update(over)
    return data


ACTUAL = {"actual": True, "now": datetime(2026, 11, 20, 12, 0)}


# =============================================================================
# AC-7: `_estimate_now` (der `plan --watch`-Archiv-Cache entfällt mit #1383)
# =============================================================================


# =============================================================================
# AC-8: start --score N
# =============================================================================

def _state_file(proj: Path, name: str) -> dict:
    return json.loads((proj / ".claude" / "workflows" / f"{name}.json").read_text())


# =============================================================================
# AC-9: CLI estimate
# =============================================================================


# =============================================================================
# AC-10: Retro "Schätzung vs. Ist"
# =============================================================================


# =============================================================================
# AC-11: Kill-Switch und Fail-open
# =============================================================================


# =============================================================================
# AC-12: Befehlstext, Config, Skill-Sync
# =============================================================================


def test_ac12_repo_config_has_time_estimate():
    import yaml  # noqa: PLC0415
    cfg = yaml.safe_load((REPO_ROOT / "config.yaml").read_text(encoding="utf-8"))
    section = cfg.get("time_estimate")
    assert isinstance(section, dict), section
    for key in ("enabled", "min_samples", "quantiles", "defaults"):
        assert key in section, key
    assert section["defaults"].get("feature") and section["defaults"].get("feature-fast")


def test_ac12_sync_skills_no_drift():
    res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                          "--check"], capture_output=True, text=True, cwd=str(REPO_ROOT),
                         timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr
