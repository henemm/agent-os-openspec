"""Zeitschätzung zeigt nur Arbeitszeit (Issue #628).

Ergänzt #620 (`tests/test_zeitschaetzung_620.py`): Wartezeit auf die
Spec-Freigabe des PO und Leerlauf zählen nicht als Arbeitszeit.

Schnittstellen (Spec docs/specs/feat-628-schaetzung-arbeitszeit.md):
- `po_wait_minutes(data)`: Überschneidung [po_briefing.created, Freigabe mit
  trigger "approval"] mit den `phase_log`-Segmenten
- `note_activity(workflow, phase, now)`: schreibt
  `.claude/workflows/_activity/<workflow>.json` atomar, `{"last", "phases"}`
- `load_activity(workflow)`: liest diese Datei (fail-open)
- `awaiting_human_approval(data)`: Zusatz „ + Wartezeit auf dich“ /
  `ESTIMATE_WAITING=po`
- `session_singleton_guard._heartbeat` ruft `note_activity` nur im fälligen
  Throttle-Zweig, fail-open

#642 (docs/specs/fix-642-zeitschaetzung.md): nur Archiv-Workflows mit
Aktivitätsdatei bilden die Vergleichsgruppe (`_write_clean`), vor der Freigabe
gibt es statt eines Endes `approval`, und statt „ + Wartezeit auf dich“ zeigt
der Plan „Freigabe  wartet auf dich“ (keine Prognose der Wartezeit).
"""

import hashlib
import json
import os
import subprocess
import sys
import time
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

CONFIG_ON = """time_estimate:
  enabled: true
  min_samples: 3
  quantiles: [0.25, 0.75]
  defaults:
    feature: [60, 240]
    feature-fast: [20, 60]
"""
WAIT_SUFFIX = " + Wartezeit auf dich"   # seit #642 nie mehr angezeigt
TIME_PREFIXES = ("Start  ", "Dauer  ", "Ende  ", "Freigabe  ")
NOW = datetime(2026, 11, 21, 14, 0, 0)


# --- Helpers ---------------------------------------------------------------

def _wf():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _ssg():
    sys.path.insert(0, str(HOOKS_DIR))
    import session_singleton_guard  # noqa: PLC0415
    return session_singleton_guard


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def _reset_config_cache():
    sys.path.insert(0, str(HOOKS_DIR))
    import config_loader  # noqa: PLC0415
    for fn in (config_loader.find_project_root, config_loader.load_config):
        clear = getattr(fn, "cache_clear", None)
        if clear:
            clear()


def _project(root: Path, config: "str | None" = CONFIG_ON) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_archive").mkdir(parents=True)
    (proj / "_home").mkdir()
    if config is not None:
        (proj / "openspec.yaml").write_text(config)
    return proj


def _set_config(proj: Path, text: str) -> None:
    (proj / "openspec.yaml").write_text(text)
    _reset_config_cache()


@pytest.fixture(autouse=True)
def proj(tmp_path, monkeypatch):
    """Jeder Test läuft in einem eigenen tmp-Projekt: nie im echten
    `.claude/workflows/_activity/` oder `_archive/` des Repos."""
    for k in list(os.environ):
        if k.startswith(("OPENSPEC_", "HERDR_", "GH_")):
            monkeypatch.delenv(k, raising=False)
    root = tmp_path / "inproc"
    root.mkdir()
    project = _project(root)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project))
    monkeypatch.setenv("HOME", str(project / "_home"))
    monkeypatch.chdir(project)
    _reset_config_cache()
    yield project
    monkeypatch.undo()
    _reset_config_cache()


def _case(tmp_path: Path, label: str, config: "str | None" = CONFIG_ON):
    root = tmp_path / label
    root.mkdir()
    project = _project(root, config)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "GH_"))}
    env["CLAUDE_PROJECT_DIR"] = str(project)
    env["HOME"] = str(project / "_home")
    return project, env


def _workflows(project: Path) -> Path:
    return project / ".claude" / "workflows"


def _archive(project: Path) -> Path:
    return _workflows(project) / "_archive"


def _activity_file(project: Path, name: str) -> Path:
    return _workflows(project) / "_activity" / f"{name}.json"


def _write_active(project: Path, data: dict) -> Path:
    path = _workflows(project) / f"{data['name']}.json"
    path.write_text(json.dumps(data))
    (project / ".claude" / "active_workflow").write_text(data["name"])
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


def _dauer(text: str) -> "str | None":
    return next((ln for ln in text.splitlines() if ln.startswith("Dauer  ")), None)


def _close(a: datetime, b: datetime, seconds: float = 60.0) -> bool:
    return abs((a - b).total_seconds()) <= seconds


def _total(value) -> float:
    """`po_wait_minutes` darf je Phase (dict) oder gesamt (Zahl) liefern."""
    if isinstance(value, dict):
        return float(sum(float(v) for v in value.values()))
    return float(value)


def _seg(phase: str, start: datetime, end: "datetime | None", dur=None) -> dict:
    if end is None:
        return {"phase": phase, "entered_at": _iso(start), "exited_at": None,
                "duration_min": None}
    minutes = round((end - start).total_seconds() / 60, 1) if dur is None else dur
    return {"phase": phase, "entered_at": _iso(start), "exited_at": _iso(end),
            "duration_min": float(minutes)}


def _approval(at: datetime, trigger: str = "approval") -> dict:
    return {"from": P3, "to": P4, "at": _iso(at), "trigger": trigger}


def _archived(name: str, phases: dict, start: datetime = datetime(2026, 11, 1, 9, 0),
              **fields) -> dict:
    log, t = [], start
    for phase, minutes in phases.items():
        end = t + timedelta(minutes=minutes)
        log.append(_seg(phase, t, end, float(minutes)))
        t = end
    data = {"name": name, "workflow_type": "feature", "current_phase": P8,
            "created": _iso(start), "phase_transitions": [], "phase_log": log}
    data.update(fields)
    return data


def _write_archived(project: Path, data: dict) -> Path:
    path = _archive(project) / f"{data['name']}.json"
    path.write_text(json.dumps(data))
    return path


def _write_hist(project: Path, name: str, phases: dict) -> Path:
    """Sauberer Archiv-Workflow (#642): Archivdatei plus Aktivitätsdatei."""
    act = _activity_file(project, name)
    act.parent.mkdir(parents=True, exist_ok=True)
    act.write_text(json.dumps({"last": "2026-11-01T18:00:00",
                               "phases": {k: float(v) for k, v in phases.items()}}))
    return _write_archived(project, _archived(name, phases))


# =============================================================================
# Fixture: über Nacht wartende Spec (AC-1, AC-4)
#   P1 20, P2 10, P3 15 | Briefing 21:45 | P3 480 (Warten) | Freigabe 05:45
#   P4 2, P5 10, P6 30, P7 3
# =============================================================================

T0 = datetime(2026, 11, 9, 21, 0)
BRIEF = T0 + timedelta(minutes=45)
APPROVE = BRIEF + timedelta(minutes=480)


def _overnight(trigger: str = "approval", briefing_at: "datetime | None" = BRIEF,
               seg2_dur=None, **fields) -> dict:
    m = lambda k: T0 + timedelta(minutes=k)  # noqa: E731
    log = [_seg(P1, m(0), m(20)), _seg(P2, m(20), m(30)), _seg(P3, m(30), m(45)),
           _seg(P3, m(45), APPROVE, seg2_dur)]
    t = APPROVE
    for phase, minutes in ((P4, 2), (P5, 10), (P6, 30), (P7, 3)):
        log.append(_seg(phase, t, t + timedelta(minutes=minutes)))
        t += timedelta(minutes=minutes)
    log.append(_seg(P8, t, None))
    data = {"name": "wf-nacht", "workflow_type": "feature", "current_phase": P8,
            "created": _iso(T0), "phase_log": log,
            "phase_transitions": [{"from": P2, "to": P3, "at": _iso(m(30)),
                                   "trigger": "command"},
                                  _approval(APPROVE, trigger)]}
    if briefing_at is not None:
        data["po_briefing"] = {"created": briefing_at.isoformat(timespec="seconds"),
                               "ampel": "red", "file": "docs/briefings/wf-nacht.md"}
    data.update(fields)
    return data


# =============================================================================
# AC-1: PO-Wartezeit wird abgezogen, bei "auto" nicht
# =============================================================================


# =============================================================================
# AC-2: Heartbeat schreibt Aktivität nur im fälligen Throttle-Zweig
# =============================================================================

def _guard_env(monkeypatch, project: Path, name: str, phase: str):
    ssg = _ssg()
    import hook_utils  # noqa: PLC0415
    locks = project / ".claude" / "session-locks"
    locks.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(ssg, "_locks_dir", lambda: locks)
    monkeypatch.setattr(hook_utils, "find_project_root", lambda: project)
    monkeypatch.setattr(ssg, "find_project_root", lambda: project, raising=False)
    monkeypatch.setattr(hook_utils, "resolve_active_workflow", lambda: (name, "file"))
    monkeypatch.setattr(ssg, "resolve_active_workflow", lambda: (name, "file"),
                        raising=False)
    state = _workflows(project) / f"{name}.json"
    state.write_text(json.dumps({"name": name, "current_phase": phase,
                                 "workflow_type": "feature"}))
    return ssg, locks, state


def _lock(ssg, locks: Path, sid: str, last_seen: float, **extra) -> Path:
    path = locks / f"{ssg._safe_sid(sid)}.json"
    path.write_text(json.dumps({"session_id": sid, "cwd": "/x", "pid": 999999999,
                                "started_at": last_seen, "last_seen": last_seen,
                                "agent_name": "agent-628", **extra}))
    return path


def test_heartbeat_schreibt_aktivitaet_nur_im_faelligen_zweig(proj, monkeypatch):
    name = "feat-628-hb"
    ssg, locks, state = _guard_env(monkeypatch, proj, name, P6)
    state_before = state.read_bytes()
    activity = _activity_file(proj, name)

    replaced = []
    real_replace = os.replace

    def spy_replace(src, dst, *a, **k):
        replaced.append(str(dst))
        return real_replace(src, dst, *a, **k)

    monkeypatch.setattr(os, "replace", spy_replace)

    # Innerhalb des Throttle-Fensters: kein Schreiben der Aktivität. Der Eintrag
    # trägt schon workflow/phase, sonst wäre `_note_activity` ohnehin ein No-op (F001).
    now = time.time()
    _lock(ssg, locks, "sess-throttled", now - 10, workflow=name, phase=P6)
    ssg._heartbeat("sess-throttled", str(proj))
    assert not activity.exists(), "Aktivität außerhalb des fälligen Zweigs geschrieben"

    # Fälliger Zweig: Aktivitätsdatei mit last und phases
    lock = _lock(ssg, locks, "sess-due", now - 120)
    ssg._heartbeat("sess-due", str(proj))
    assert json.loads(lock.read_text())["last_seen"] >= now, "Heartbeat lief nicht"
    assert activity.is_file(), "Heartbeat hat keine Aktivitätsdatei geschrieben"
    data = json.loads(activity.read_text())
    assert "last" in data and data["last"] is not None, data
    assert isinstance(data.get("phases"), dict), data

    # Atomar: über os.replace auf die Zieldatei, keine Temp-Reste
    assert str(activity) in replaced, replaced
    assert sorted(p.name for p in activity.parent.iterdir()) == [f"{name}.json"]

    # Workflow-JSON bleibt unverändert
    assert state.read_bytes() == state_before


# =============================================================================
# AC-3: note_activity und idle_gap_min
# =============================================================================

def _phases(project: Path, name: str) -> dict:
    return json.loads(_activity_file(project, name).read_text()).get("phases") or {}


def test_note_activity_idle_gap(proj):
    wf = _wf()
    name = "wf-idle"
    t0 = datetime(2026, 11, 21, 9, 0)
    wf.note_activity(name, P3, t0)
    assert _activity_file(proj, name).is_file()
    assert float(_phases(proj, name).get(P3, 0)) == pytest.approx(0.0, abs=0.01)

    # 5 min später (< 15 Standard): Gutschrift 5 min
    wf.note_activity(name, P3, t0 + timedelta(minutes=5))
    assert float(_phases(proj, name)[P3]) == pytest.approx(5.0, abs=0.05)

    # 40 min Lücke (> 15): keine Gutschrift, aber last neu gesetzt
    last_before = json.loads(_activity_file(proj, name).read_text())["last"]
    wf.note_activity(name, P3, t0 + timedelta(minutes=45))
    after = json.loads(_activity_file(proj, name).read_text())
    assert float(after["phases"][P3]) == pytest.approx(5.0, abs=0.05), after
    assert after["last"] != last_before, after

    # Belegt, dass last gesetzt wurde: 5 min später in P6 -> 5 min für P6
    wf.note_activity(name, P6, t0 + timedelta(minutes=50))
    phases = _phases(proj, name)
    assert float(phases[P6]) == pytest.approx(5.0, abs=0.05), phases
    assert float(phases[P3]) == pytest.approx(5.0, abs=0.05), phases

    # idle_gap_min aus der Config: 60 -> 40 min Lücke wird gutgeschrieben
    _set_config(proj, CONFIG_ON + "  idle_gap_min: 60\n")
    other = "wf-idle-60"
    wf.note_activity(other, P6, t0)
    wf.note_activity(other, P6, t0 + timedelta(minutes=40))
    assert float(_phases(proj, other)[P6]) == pytest.approx(40.0, abs=0.05)


# =============================================================================
# AC-4: Archiv nutzt Aktivität, sonst phase_log minus Wartezeit
# =============================================================================

def _norm(phases: dict) -> dict:
    return {k: round(float(v), 1) for k, v in phases.items()}


# =============================================================================
# AC-5: laufender Workflow nutzt Arbeitszeit
# =============================================================================

HIST_PHASES = {P1: 10, P2: 10, P3: 30, P4: 1, P5: 10, P6: 30, P6B: 10, P7: 5}


# =============================================================================
# AC-6: „+ Wartezeit auf dich“ nur bei ausstehender menschlicher Freigabe
# =============================================================================

BRIEF_GREEN = "# Briefing\n\n## Ampel\n\nAmpel: grün\n"
BRIEF_RED = "# Briefing\n\n## Ampel\n\nAmpel: rot\n"


def _briefing(project: Path, ampel: str) -> dict:
    text = BRIEF_GREEN if ampel == "green" else BRIEF_RED
    rel = "docs/briefings/wf-wait.md"
    (project / "docs" / "briefings").mkdir(parents=True, exist_ok=True)
    (project / rel).write_text(text)
    return {"file": rel, "briefing_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "ampel": ampel, "created": _iso(datetime.now() - timedelta(minutes=20))}


def _running(phase: str, **fields) -> dict:
    now = datetime.now()
    created = now - timedelta(minutes=60)
    entered = now - timedelta(minutes=30)
    data = {"name": "wf-wait", "workflow_type": "feature", "current_phase": phase,
            "created": _iso(created), "last_updated": _iso(entered),
            "phase_transitions": [],
            "phase_log": [_seg(P1, created, entered), _seg(phase, entered, None)],
            "spec_file": "docs/specs/wf-wait.md"}
    data.update(fields)
    return data


WAIT_CASES = [
    # (label, mode, phase, ampel or None, extra, erwartet)
    ("ampel-rot-auto", "auto", P3, "red", {}, True),
    ("gruen-manual", "manual", P3, "green", {}, False),  # #1497
    ("gruen-auto", "auto", P3, "green", {}, False),
    ("ohne-briefing", "manual", P3, None, {}, False),
    ("andere-phase", "manual", P5, "red", {}, False),
    # #1491: auch manual wartet in phase6 nie auf den PO (auto-green gibt frei)
    ("p6-gruen-manual", "manual", P6, None,
     {"last_test_run": {"result": "passed", "runner": "pytest", "at": "x"},
      "green_approved": False}, False),
    ("p6-gruen-auto", "auto", P6, None,
     {"last_test_run": {"result": "passed", "runner": "pytest", "at": "x"},
      "green_approved": False}, False),
    # „go“ schon erteilt: wartet nicht mehr (F004, M6c)
    ("p6-go-erteilt-manual", "manual", P6, None,
     {"last_test_run": {"result": "passed", "runner": "pytest", "at": "x"},
      "green_approved": True}, False),
]


# =============================================================================
# AC-7: Ist-Block zeigt Arbeitszeit und Gesamtzeit
# =============================================================================


# =============================================================================
# AC-8: fail-open und Rückfall auf #620
# =============================================================================

def _env_mit_pytest() -> dict:
    """#689: HOME ist hier umgebogen, ein nur im Benutzerordner installiertes
    pytest fände der Unterprozess sonst nicht."""
    pfade = [str(Path(pytest.__file__).parents[1]), os.environ.get("PYTHONPATH")]
    return {**os.environ, "PYTHONPATH": os.pathsep.join(p for p in pfade if p)}


# =============================================================================
# Nachschärfung nach Adversary-Runde 1 (F002, F003, F004, F005)
# =============================================================================


def test_guard_schluckt_systemexit(proj, monkeypatch):
    """F004 (M18): ein SystemExit aus note_activity bricht den Guard nie ab."""
    wf = _wf()
    name = "feat-628-exit"
    ssg, locks, _state = _guard_env(monkeypatch, proj, name, P6)

    def leave(*_a, **_k):
        raise SystemExit(2)

    monkeypatch.setattr(wf, "note_activity", leave)
    lock = _lock(ssg, locks, "sess-exit", time.time() - 120)
    ssg._heartbeat("sess-exit", str(proj))
    assert json.loads(lock.read_text())["last_seen"] >= time.time() - 5


# =============================================================================
# AC-9: Archiv-Nachrechnung, 75-%-Grenze unter 2 h
# =============================================================================

_PHASE_CODE = {"1": P1, "2": P2, "3": P3, "4": P4, "5": P5, "6": P6, "6b": P6B,
               "7": P7, "8": P8}

# Minimale Kopien von .claude/workflows/_archive/*.json (Stand 2026-11-21, rechnerlokal
# und gitignored): Name, Status, Start, Briefing (created, ampel), Übergang nach
# phase4_approved (at, trigger), phase_log (Phase, entered, exited, duration_min).
ARCHIVE_FIXTURES = [
    ('feat-522-cloud-plugin-gates', None, '2026-11-09T19:39:15', '2026-11-09T19:39:23', 'green',
     '2026-11-09T19:39:29', 'auto', [
         ('1', '2026-11-09T19:39:15', '2026-11-09T19:39:23', 0.1),
         ('2', '2026-11-09T19:39:23', '2026-11-09T19:39:23', 0.0),
         ('3', '2026-11-09T19:39:23', '2026-11-09T19:39:29', 0.1),
         ('4', '2026-11-09T19:39:29', '2026-11-09T19:39:47', 0.3),
         ('5', '2026-11-09T19:39:47', '2026-11-09T19:39:47', 0.0),
         ('6', '2026-11-09T19:39:47', '2026-11-09T20:16:13', 36.4),
         ('6b', '2026-11-09T20:16:13', '2026-11-09T20:41:23', 25.2),
         ('7', '2026-11-09T20:41:23', '2026-11-09T20:59:46', 18.4),
         ('8', '2026-11-09T20:59:46', None, None),
     ]),
    ('feat-535-token-analyse', None, '2026-11-12T21:02:25', '2026-11-12T21:05:31', 'green',
     '2026-11-12T21:05:31', 'auto', [
         ('1', '2026-11-12T21:02:25', '2026-11-12T21:03:08', 0.7),
         ('2', '2026-11-12T21:03:08', '2026-11-12T21:03:26', 0.3),
         ('3', '2026-11-12T21:03:26', '2026-11-12T21:05:31', 2.1),
         ('4', '2026-11-12T21:05:31', '2026-11-12T21:44:03', 38.5),
         ('5', '2026-11-12T21:44:03', '2026-11-12T21:49:37', 5.6),
         ('6', '2026-11-12T21:49:37', '2026-11-12T22:00:13', 10.6),
         ('6b', '2026-11-12T22:00:13', '2026-11-12T22:01:39', 1.4),
         ('6', '2026-11-12T22:01:39', '2026-11-12T22:03:06', 1.4),
         ('6b', '2026-11-12T22:03:06', '2026-11-12T22:04:19', 1.2),
         ('7', '2026-11-12T22:04:19', '2026-11-12T22:04:37', 0.3),
         ('8', '2026-11-12T22:04:37', None, None),
     ]),
    ('feat-562-cloud-cache-finder', None, '2026-11-09T21:12:22', '2026-11-09T21:47:06', 'red',
     '2026-11-10T05:49:07', 'approval', [
         ('1', '2026-11-09T21:12:22', '2026-11-09T21:31:25', 19.1),
         ('2', '2026-11-09T21:31:25', '2026-11-09T21:34:31', 3.1),
         ('3', '2026-11-09T21:34:31', '2026-11-09T21:47:06', 12.6),
         ('3', '2026-11-09T21:47:06', '2026-11-10T05:49:07', 482.0),
         ('4', '2026-11-10T05:49:07', '2026-11-10T05:50:39', 1.5),
         ('5', '2026-11-10T05:50:39', '2026-11-10T05:56:58', 6.3),
         ('6', '2026-11-10T05:56:58', '2026-11-10T05:57:07', 0.2),
         ('5', '2026-11-10T05:57:07', '2026-11-10T05:57:18', 0.2),
         ('6', '2026-11-10T05:57:18', '2026-11-10T06:22:27', 25.2),
         ('6b', '2026-11-10T06:22:27', '2026-11-10T06:34:08', 11.7),
         ('7', '2026-11-10T06:34:08', '2026-11-10T06:34:27', 0.3),
         ('8', '2026-11-10T06:34:27', None, None),
     ]),
    ('feat-589-naechster-vorschlag', None, '2026-11-12T22:16:30', '2026-11-12T22:23:27', 'red',
     '2026-11-13T06:05:53', 'approval', [
         ('1', '2026-11-12T22:16:30', '2026-11-12T22:19:15', 2.7),
         ('2', '2026-11-12T22:19:15', '2026-11-12T22:21:08', 1.9),
         ('3', '2026-11-12T22:21:08', '2026-11-13T06:05:53', 464.8),
         ('4', '2026-11-13T06:05:53', '2026-11-13T06:06:02', 0.1),
         ('5', '2026-11-13T06:06:02', '2026-11-13T06:13:56', 7.9),
         ('6', '2026-11-13T06:13:56', '2026-11-13T06:31:38', 17.7),
         ('6b', '2026-11-13T06:31:38', '2026-11-13T06:42:27', 10.8),
         ('7', '2026-11-13T06:42:27', '2026-11-13T06:42:27', 0.0),
         ('8', '2026-11-13T06:42:27', None, None),
     ]),
    ('feat-591-spur', None, '2026-11-13T06:51:25', '2026-11-13T06:54:33', 'green',
     '2026-11-13T06:54:34', 'auto', [
         ('1', '2026-11-13T06:51:25', '2026-11-13T06:52:47', 1.4),
         ('2', '2026-11-13T06:52:47', '2026-11-13T06:52:47', 0.0),
         ('3', '2026-11-13T06:52:47', '2026-11-13T06:54:34', 1.8),
         ('4', '2026-11-13T06:54:34', '2026-11-13T06:54:36', 0.0),
         ('5', '2026-11-13T06:54:36', '2026-11-13T07:01:50', 7.2),
         ('6', '2026-11-13T07:01:50', '2026-11-13T07:15:21', 13.5),
         ('6b', '2026-11-13T07:15:21', '2026-11-13T07:29:41', 14.3),
         ('6', '2026-11-13T07:29:41', '2026-11-13T07:32:14', 2.5),
         ('6b', '2026-11-13T07:32:14', '2026-11-13T07:43:59', 11.8),
         ('7', '2026-11-13T07:43:59', '2026-11-13T07:44:00', 0.0),
         ('8', '2026-11-13T07:44:00', None, None),
     ]),
    ('feat-620-zeitschaetzung', None, '2026-11-21T13:06:51', '2026-11-21T13:11:02', 'green',
     '2026-11-21T13:11:02', 'auto', [
         ('1', '2026-11-21T13:06:51', '2026-11-21T13:07:54', 1.1),
         ('2', '2026-11-21T13:07:54', '2026-11-21T13:08:35', 0.7),
         ('3', '2026-11-21T13:08:35', '2026-11-21T13:11:02', 2.5),
         ('4', '2026-11-21T13:11:02', '2026-11-21T13:11:25', 0.4),
         ('5', '2026-11-21T13:11:25', '2026-11-21T13:18:47', 7.4),
         ('6', '2026-11-21T13:18:47', '2026-11-21T14:03:38', 44.9),
         ('6b', '2026-11-21T14:03:38', '2026-11-21T14:07:42', 4.1),
         ('7', '2026-11-21T14:07:42', '2026-11-21T14:08:22', 0.7),
         ('8', '2026-11-21T14:08:22', None, None),
     ]),
    ('feat-622-config-additiv', None, '2026-11-21T14:21:43', '2026-11-21T14:27:19', 'green',
     '2026-11-21T14:27:19', 'auto', [
         ('1', '2026-11-21T14:21:43', '2026-11-21T14:23:51', 2.1),
         ('2', '2026-11-21T14:23:51', '2026-11-21T14:23:51', 0.0),
         ('3', '2026-11-21T14:23:51', '2026-11-21T14:27:19', 3.5),
         ('4', '2026-11-21T14:27:19', '2026-11-21T14:27:48', 0.5),
         ('5', '2026-11-21T14:27:48', '2026-11-21T14:31:05', 3.3),
         ('6', '2026-11-21T14:31:05', '2026-11-21T14:47:25', 16.3),
         ('6b', '2026-11-21T14:47:25', '2026-11-21T15:01:58', 14.6),
         ('7', '2026-11-21T15:01:58', '2026-11-21T15:02:12', 0.2),
         ('8', '2026-11-21T15:02:12', None, None),
     ]),
    ('fix-561-nachpruefung-broken', None, '2026-11-10T07:21:23', '2026-11-10T07:24:03', 'green',
     '2026-11-10T07:24:04', 'auto', [
         ('1', '2026-11-10T07:21:23', '2026-11-10T07:21:48', 0.4),
         ('2', '2026-11-10T07:21:48', '2026-11-10T07:22:09', 0.3),
         ('3', '2026-11-10T07:22:09', '2026-11-10T07:24:04', 1.9),
         ('4', '2026-11-10T07:24:04', '2026-11-10T07:24:18', 0.2),
         ('5', '2026-11-10T07:24:18', '2026-11-10T07:25:36', 1.3),
         ('6', '2026-11-10T07:25:36', '2026-11-10T07:38:33', 12.9),
         ('6b', '2026-11-10T07:38:33', '2026-11-10T07:41:01', 2.5),
         ('7', '2026-11-10T07:41:01', '2026-11-10T07:57:52', 16.8),
         ('8', '2026-11-10T07:57:52', None, None),
     ]),
    ('fix-563-foreign-repo-commit', 'abandoned', '2026-11-10T15:12:00', '2026-11-10T15:15:30',
     'green', '2026-11-10T15:15:30', 'auto', [
         ('1', '2026-11-10T15:12:00', '2026-11-10T15:12:48', 0.8),
         ('2', '2026-11-10T15:12:48', '2026-11-10T15:13:37', 0.8),
         ('3', '2026-11-10T15:13:37', '2026-11-10T15:15:30', 1.9),
         ('4', '2026-11-10T15:15:30', '2026-11-10T15:15:41', 0.2),
         ('5', '2026-11-10T15:15:41', '2026-11-10T15:17:23', 1.7),
         ('6', '2026-11-10T15:17:23', '2026-11-10T15:17:34', 0.2),
         ('5', '2026-11-10T15:17:34', '2026-11-10T15:17:45', 0.2),
         ('6', '2026-11-10T15:17:45', '2026-11-10T15:54:07', 36.4),
         ('6b', '2026-11-10T15:54:07', '2026-11-10T16:01:48', 7.7),
         ('6', '2026-11-10T16:01:48', '2026-11-10T16:17:33', 15.8),
         ('6b', '2026-11-10T16:17:33', '2026-11-10T16:41:45', 24.2),
         ('6', '2026-11-10T16:41:45', None, None),
     ]),
    ('fix-566-plugin-update-sync', None, '2026-11-10T09:40:54', '2026-11-10T09:44:49', 'green',
     '2026-11-10T09:44:49', 'auto', [
         ('1', '2026-11-10T09:40:54', '2026-11-10T09:41:50', 0.9),
         ('2', '2026-11-10T09:41:50', '2026-11-10T09:42:30', 0.7),
         ('3', '2026-11-10T09:42:30', '2026-11-10T09:44:49', 2.3),
         ('4', '2026-11-10T09:44:49', '2026-11-10T12:18:19', 153.5),
         ('5', '2026-11-10T12:18:19', '2026-11-10T12:19:51', 1.5),
         ('6', '2026-11-10T12:19:51', '2026-11-10T12:19:59', 0.1),
         ('5', '2026-11-10T12:19:59', '2026-11-10T12:20:09', 0.2),
         ('6', '2026-11-10T12:20:09', '2026-11-10T12:31:30', 11.4),
         ('6b', '2026-11-10T12:31:30', '2026-11-10T12:36:43', 5.2),
         ('7', '2026-11-10T12:36:43', '2026-11-10T12:37:18', 0.6),
         ('8', '2026-11-10T12:37:18', None, None),
     ]),
    ('fix-572-git-lex-escapes', None, '2026-11-10T18:38:58', '2026-11-10T18:45:47', 'green',
     '2026-11-10T18:45:47', 'auto', [
         ('1', '2026-11-10T18:38:58', '2026-11-10T18:40:42', 1.7),
         ('2', '2026-11-10T18:40:42', '2026-11-10T18:43:45', 3.0),
         ('3', '2026-11-10T18:43:45', '2026-11-10T18:45:47', 2.0),
         ('4', '2026-11-10T18:45:47', '2026-11-10T19:18:21', 32.6),
         ('5', '2026-11-10T19:18:21', '2026-11-10T19:19:49', 1.5),
         ('6', '2026-11-10T19:19:49', '2026-11-10T19:33:23', 13.6),
         ('6b', '2026-11-10T19:33:23', '2026-11-10T19:42:17', 8.9),
         ('6', '2026-11-10T19:42:17', '2026-11-10T19:57:46', 15.5),
         ('6b', '2026-11-10T19:57:46', '2026-11-10T20:00:37', 2.8),
         ('7', '2026-11-10T20:00:37', '2026-11-10T20:16:16', 15.6),
         ('8', '2026-11-10T20:16:16', None, None),
     ]),
]


def _fixture_json(item) -> dict:
    name, status, created, brief, ampel, at, trigger, log = item
    data = {"name": name, "workflow_type": "feature", "created": created,
            "current_phase": _PHASE_CODE[log[-1][0]],
            "po_briefing": {"created": brief, "ampel": ampel},
            "phase_transitions": [{"from": P3, "to": P4, "at": at, "trigger": trigger}],
            "phase_log": [{"phase": _PHASE_CODE[p], "entered_at": e, "exited_at": x,
                           "duration_min": d} for p, e, x, d in log]}
    if status:
        data["status"] = status
    return data


def _q(values: list, q: float) -> float:
    values = sorted(values)
    pos = (len(values) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (pos - lo)


