"""Adversary-Limit mechanisch durchsetzen (Issue #578).

Spec: docs/specs/feat-578-adversary-limit.md (AC-1 bis AC-13).

Vertraege, die diese Tests festlegen:
- `core/hooks/agent_spawn_gate.py` (PreToolUse, matcher `Agent|Task`) sperrt einen
  weiteren Start des Prüf-Agenten (implementation-validator) mit Exit 2, wenn der
  letzte `adversary_results`-Eintrag mit VERIFIED beginnt, mindestens drei
  Einträge mit BROKEN beginnen oder auf zwei BROKEN ein Urteil folgt, das weder
  BROKEN noch VERIFIED ist (#1081). AMBIGUOUS allein, leere Liste, fehlendes Feld: nie.
- Fail-open: jeder Zweifel (kein Workflow, kaputtes JSON, falscher Feldtyp) → Exit 0.
- Gültiges PO-„override“-Token lässt die Zusatzrunde durch.
- `workflow.py set-verdict BROKEN [--source …]` setzt `adversary_verdict` und hängt
  `{at, verdict, source}` an `adversary_results`; VERIFIED/AMBIGUOUS lehnt die CLI ab
  (F001). `qa_gate._set_verdict` schreibt über die interne Funktion
  `workflow.record_verdict`; nur Läufe mit `--checklist` zählen (F002).
- `workflow.py record-spawn [--adversary]` zählt `agent_spawns`/`adversary_spawns`;
  der Hook ruft ihn bei jedem nicht gesperrten Start best-effort.
- Die neuen Felder sind per `set-field` gesperrt.

Jeder Sperr-Test enthält eine Positiv-Kontrolle (Start ist im Gegenzustand
erlaubt), damit er nicht vakuum-grün wird.
"""

import json
import os
import stat
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
GATE = HOOKS_DIR / "agent_spawn_gate.py"

WF_NAME = "feat-578-limit-wf"
ADV = "implementation-validator"
ADV_PLUGIN = "agent-os-openspec:implementation-validator"


# --- Helpers ---------------------------------------------------------------

def _result(verdict: str, source: str = "qa_gate") -> dict:
    return {"at": "2026-12-02T10:00:00", "verdict": verdict, "source": source}


def _results(*verdicts: str) -> list[dict]:
    return [_result(v) for v in verdicts]


def _project(root: Path, active: bool = True, raw_state: str | None = None, **fields) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / "_home").mkdir()
    wf_dir = proj / ".claude" / "workflows"
    (wf_dir / "_log").mkdir(parents=True)
    (wf_dir / "_archive").mkdir()
    data = {"name": WF_NAME, "workflow_type": "feature",
            "current_phase": "phase6b_adversary", "issue_number": "578",
            "created": "2026-12-02T09:00:00",
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    state = wf_dir / f"{WF_NAME}.json"
    state.write_text(raw_state if raw_state is not None else json.dumps(data))
    if active:
        (proj / ".claude" / "active_workflow").write_text(WF_NAME)
    return proj


def _env(proj: Path, active: bool = True) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    if active:
        env["OPENSPEC_ACTIVE_WORKFLOW"] = WF_NAME
    env["HOME"] = str(proj / "_home")
    return env


def _state(proj: Path) -> dict:
    return json.loads((proj / ".claude" / "workflows" / f"{WF_NAME}.json").read_text())


def _payload(subagent_type: str = ADV, prompt: str = "Prüfe die Implementierung.",
             tool_name: str = "Agent", cwd: Path | None = None) -> str:
    return json.dumps({
        "session_id": "sess-578", "hook_event_name": "PreToolUse",
        "tool_name": tool_name, "cwd": str(cwd) if cwd else "",
        "tool_input": {"subagent_type": subagent_type, "prompt": prompt,
                       "description": "Gegenprüfung"},
    })


def _gate(proj: Path, payload: str | None = None, active: bool = True,
          **kw) -> subprocess.CompletedProcess:
    if payload is None:
        payload = _payload(cwd=proj, **kw)
    return subprocess.run([sys.executable, str(GATE)], input=payload,
                          capture_output=True, text=True, env=_env(proj, active),
                          cwd=str(proj), timeout=60)


def _cli(proj: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=_env(proj), cwd=str(proj), timeout=60)


def _assert_blocked(res: subprocess.CompletedProcess) -> None:
    assert res.returncode == 2, (
        f"Exit 2 erwartet, war {res.returncode}. stdout={res.stdout!r} stderr={res.stderr!r}")


def _assert_allowed(res: subprocess.CompletedProcess) -> None:
    assert res.returncode == 0, (
        f"Exit 0 erwartet, war {res.returncode}. stdout={res.stdout!r} stderr={res.stderr!r}")


def _gate_exists() -> None:
    assert GATE.exists(), f"{GATE} fehlt (Hook noch nicht gebaut)"


# --- AC-1 ------------------------------------------------------------------

@pytest.mark.parametrize("subagent", [ADV, ADV_PLUGIN])
def test_blocks_adversary_after_verified(tmp_path, subagent):
    _gate_exists()
    proj = _project(tmp_path, adversary_results=_results("BROKEN:x", "VERIFIED"))
    res = _gate(proj, subagent_type=subagent)
    _assert_blocked(res)
    msg = res.stderr.lower()
    assert "po" in msg or "product owner" in msg, res.stderr
    for word in ("weiter", "kleiner", "abbrechen"):
        assert word in msg, f"Eskalationsoption '{word}' fehlt: {res.stderr!r}"

    # Positiv-Kontrolle: Vor jedem Ergebnis ist der Start erlaubt
    ok = _project(tmp_path / "ok", adversary_results=[])
    _assert_allowed(_gate(ok, subagent_type=subagent))


# --- AC-2 ------------------------------------------------------------------

def test_blocks_after_third_broken_allows_after_second(tmp_path):
    _gate_exists()
    one = _project(tmp_path / "one", adversary_results=_results("BROKEN:Test rot"))
    _assert_allowed(_gate(one))

    # #1081: nach dem zweiten BROKEN genau eine enge Nachpruefung
    two = _project(tmp_path / "two", adversary_results=_results("BROKEN", "BROKEN:Test rot"))
    _assert_allowed(_gate(two))

    three = _project(tmp_path / "three",
                     adversary_results=_results("BROKEN", "BROKEN", "BROKEN:Test rot"))
    _assert_blocked(_gate(three))

    # Auch wenn ein AMBIGUOUS dazwischen liegt, bleiben es drei BROKEN
    mixed = _project(tmp_path / "mixed",
                     adversary_results=_results("BROKEN:a", "AMBIGUOUS", "BROKEN:b", "BROKEN:c"))
    _assert_blocked(_gate(mixed))

    # Zwei BROKEN, danach weder BROKEN noch VERIFIED: gesperrt
    after = _project(tmp_path / "after",
                     adversary_results=_results("BROKEN:a", "BROKEN:b", "AMBIGUOUS"))
    _assert_blocked(_gate(after))


# --- AC-3 ------------------------------------------------------------------

def test_ambiguous_empty_and_hanging_never_block(tmp_path):
    _gate_exists()
    amb = _project(tmp_path / "amb", adversary_results=_results("AMBIGUOUS"))
    _assert_allowed(_gate(amb))

    empty = _project(tmp_path / "empty", adversary_results=[])
    _assert_allowed(_gate(empty))

    # Hängender Lauf: gezählter Start, aber kein Ergebnis-Eintrag
    hanging = _project(tmp_path / "hanging", adversary_results=[],
                       agent_spawns=3, adversary_spawns=3)
    _assert_allowed(_gate(hanging))

    # Positiv-Kontrolle: Zustand mit VERIFIED sperrt in derselben Umgebung
    blocked = _project(tmp_path / "blocked", adversary_results=_results("VERIFIED"))
    _assert_blocked(_gate(blocked))


# --- AC-4 ------------------------------------------------------------------

def test_prompt_detection_within_first_400_chars(tmp_path):
    _gate_exists()
    sentence = "Lies zuerst .claude/agents/implementation-validator.md und prüfe dann."
    proj = _project(tmp_path, adversary_results=_results("VERIFIED"))

    _assert_blocked(_gate(proj, subagent_type="general-purpose", prompt=sentence))

    late = "x" * 420 + " " + sentence
    _assert_allowed(_gate(proj, subagent_type="general-purpose", prompt=late))

    _assert_allowed(_gate(proj, subagent_type="general-purpose",
                          prompt="Recherchiere die Hook-Architektur."))


# --- AC-5 ------------------------------------------------------------------

@pytest.mark.parametrize("subagent", ["developer-agent", "agent-os-openspec:developer-agent",
                                      "Explore", "po-briefer", "general-purpose"])
def test_other_agents_never_blocked(tmp_path, subagent):
    _gate_exists()
    proj = _project(tmp_path, adversary_results=_results("BROKEN", "BROKEN", "VERIFIED"))
    _assert_allowed(_gate(proj, subagent_type=subagent))
    # Positiv-Kontrolle: derselbe Zustand sperrt den Prüf-Agenten
    _assert_blocked(_gate(proj, subagent_type=ADV))


# --- AC-6 ------------------------------------------------------------------

def test_fail_open_in_every_doubt(tmp_path):
    _gate_exists()
    # Kein aktiver Workflow
    no_wf = _project(tmp_path / "nowf", active=False,
                     adversary_results=_results("VERIFIED"))
    _assert_allowed(_gate(no_wf, active=False))

    # Bestandsworkflow ohne das neue Feld
    legacy = _project(tmp_path / "legacy", adversary_verdict="VERIFIED")
    _assert_allowed(_gate(legacy))

    # Ungültiges Hook-JSON
    bad_json = _project(tmp_path / "badjson", adversary_results=_results("VERIFIED"))
    _assert_allowed(_gate(bad_json, payload="{kein json"))
    _assert_allowed(_gate(bad_json, payload=""))

    # Kaputter Workflow-Zustand
    broken_state = _project(tmp_path / "badstate", raw_state="{kaputt")
    _assert_allowed(_gate(broken_state))

    # Falscher Feldtyp (Ausnahme im Hook muss abgefangen werden)
    wrong_type = _project(tmp_path / "wrongtype", adversary_results="VERIFIED")
    _assert_allowed(_gate(wrong_type))
    wrong_items = _project(tmp_path / "wrongitems", adversary_results=[None, 42, "VERIFIED"])
    _assert_allowed(_gate(wrong_items))

    # Positiv-Kontrolle
    blocked = _project(tmp_path / "blocked", adversary_results=_results("VERIFIED"))
    _assert_blocked(_gate(blocked))


# --- AC-7 ------------------------------------------------------------------

def test_valid_override_token_allows_extra_round(tmp_path):
    _gate_exists()
    proj = _project(tmp_path, adversary_results=_results("BROKEN", "BROKEN", "BROKEN"))
    _assert_blocked(_gate(proj))

    token_file = proj / ".claude" / "user_override_token.json"
    token_file.write_text(json.dumps({"version": 2, "tokens": {
        WF_NAME: {"created": datetime.now().isoformat(), "granted_by": "user"}}}))
    _assert_allowed(_gate(proj))

    # Abgelaufenes Token öffnet nichts
    token_file.write_text(json.dumps({"version": 2, "tokens": {
        WF_NAME: {"created": "2020-01-01T00:00:00", "granted_by": "user"}}}))
    _assert_blocked(_gate(proj))


# --- AC-8 ------------------------------------------------------------------

def test_set_verdict_appends_result_and_validate_fix_reopens(tmp_path, monkeypatch):
    _gate_exists()
    proj = _project(tmp_path, adversary_results=[])

    # Zustandsvorbereitung über die interne Funktion (die CLI nimmt nur BROKEN, F001)
    monkeypatch.chdir(proj)
    for key, value in _env(proj).items():
        monkeypatch.setenv(key, value)
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    workflow.record_verdict("VERIFIED", "qa_gate")
    data = _state(proj)
    assert data["adversary_verdict"] == "VERIFIED"
    assert len(data["adversary_results"]) == 1
    entry = data["adversary_results"][0]
    assert set(entry) >= {"at", "verdict", "source"}, entry
    assert entry["verdict"] == "VERIFIED"
    _assert_blocked(_gate(proj))

    # /60-validate erzwingt Code-Fix (#259): genau eine neue Runde
    res = _cli(proj, "set-verdict", "BROKEN", "--source", "validate")
    assert res.returncode == 0, res.stderr
    data = _state(proj)
    assert data["adversary_verdict"] == "BROKEN"
    assert [e["verdict"] for e in data["adversary_results"]] == ["VERIFIED", "BROKEN"]
    assert data["adversary_results"][-1]["source"] == "validate"
    _assert_allowed(_gate(proj))

    # qa_gate schreibt über record_verdict: zweites BROKEN erlaubt die enge
    # Nachpruefung (#1081), das dritte sperrt
    import qa_gate  # noqa: PLC0415
    qa_gate._set_verdict("BROKEN:Test rot")
    data = _state(proj)
    assert data["adversary_verdict"] == "BROKEN:Test rot"
    assert len(data["adversary_results"]) == 3
    assert data["adversary_results"][-1]["verdict"] == "BROKEN:Test rot"
    assert data["adversary_results"][-1]["source"] == "qa_gate"
    _assert_allowed(_gate(proj))
    qa_gate._set_verdict("BROKEN:Test wieder rot")
    assert len(_state(proj)["adversary_results"]) == 4
    _assert_blocked(_gate(proj))


# --- AC-9 ------------------------------------------------------------------

@pytest.mark.parametrize("field,value", [("adversary_results", "[]"),
                                         ("agent_spawns", "0"),
                                         ("adversary_spawns", "0")])
def test_new_fields_are_protected(tmp_path, field, value):
    proj = _project(tmp_path, adversary_results=_results("VERIFIED"),
                    agent_spawns=5, adversary_spawns=2)
    res = _cli(proj, "set-field", field, value)
    assert res.returncode != 0, f"set-field {field} wurde akzeptiert: {res.stdout!r}"
    assert "BLOCKED" in res.stderr
    data = _state(proj)
    assert data["adversary_results"] == _results("VERIFIED")
    assert data["agent_spawns"] == 5
    assert data["adversary_spawns"] == 2


# --- AC-10 -----------------------------------------------------------------

def test_spawns_are_counted_best_effort(tmp_path):
    _gate_exists()
    proj = _project(tmp_path, adversary_results=[])

    _assert_allowed(_gate(proj, subagent_type="developer-agent"))
    data = _state(proj)
    assert data.get("agent_spawns") == 1
    assert data.get("adversary_spawns", 0) == 0

    _assert_allowed(_gate(proj, subagent_type=ADV))
    data = _state(proj)
    assert data.get("agent_spawns") == 2
    assert data.get("adversary_spawns") == 1

    # CLI direkt
    res = _cli(proj, "record-spawn", "--adversary")
    assert res.returncode == 0, res.stderr
    data = _state(proj)
    assert data["agent_spawns"] == 3 and data["adversary_spawns"] == 2

    # Gesperrter Start wird nicht gezählt
    blocked = _project(tmp_path / "blocked", adversary_results=_results("VERIFIED"),
                       agent_spawns=4, adversary_spawns=1)
    _assert_blocked(_gate(blocked))
    data = _state(blocked)
    assert data["agent_spawns"] == 4 and data["adversary_spawns"] == 1

    # Zählen schlägt fehl (Ordner schreibgeschützt): Entscheidung bleibt Exit 0
    ro = _project(tmp_path / "ro", adversary_results=[])
    wf_dir = ro / ".claude" / "workflows"
    mode = wf_dir.stat().st_mode
    wf_dir.chmod(stat.S_IRUSR | stat.S_IXUSR)
    try:
        _assert_allowed(_gate(ro, subagent_type=ADV))
    finally:
        wf_dir.chmod(mode)


# --- AC-11 -----------------------------------------------------------------

def test_hook_registered_in_hooks_json():
    cfg = json.loads((REPO_ROOT / "hooks" / "hooks.json").read_text())
    entries = cfg["hooks"]["PreToolUse"]
    found = [
        (e.get("matcher"), h.get("command", ""))
        for e in entries for h in e.get("hooks", [])
        if "agent_spawn_gate.py" in h.get("command", "")
    ]
    assert found, "agent_spawn_gate.py ist nicht unter PreToolUse registriert"
    for matcher, command in found:
        assert set(matcher.split("|")) == {"Agent", "Task"}, matcher
        assert "${CLAUDE_PLUGIN_ROOT}/core/hooks/agent_spawn_gate.py" in command, command


# --- AC-12 -----------------------------------------------------------------

def test_texts_describe_limit_and_skills_in_sync():
    """#823: nur Marker und Sync-Check; das Limit selbst sichern die Verhaltenstests oben."""
    impl = (REPO_ROOT / "core" / "commands" / "50-implement.md").read_text()
    validate = (REPO_ROOT / "core" / "commands" / "60-validate.md").read_text()
    retro = (REPO_ROOT / "core" / "commands" / "90-retro.md").read_text()

    assert "SendMessage" in impl
    assert "set-verdict BROKEN --source validate" in validate

    for key in ("agent_spawns", "adversary_spawns", "adversary_results"):
        assert key in retro, f"90-retro.md nennt {key} nicht"

    res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                          "--check"], capture_output=True, text=True, cwd=str(REPO_ROOT),
                         timeout=60)
    assert res.returncode == 0, f"Skill-Drift: {res.stdout}{res.stderr}"


# --- AC-13 -----------------------------------------------------------------

def test_retro_and_write_log_report_metrics(tmp_path):
    fields = {"agent_spawns": 7, "adversary_spawns": 3,
              "adversary_results": _results("BROKEN:Test rot", "VERIFIED")}
    proj = _project(tmp_path, **fields)

    res = _cli(proj, "write-log")
    assert res.returncode == 0, res.stderr
    logs = list((proj / ".claude" / "workflows" / "_log").glob(f"*_{WF_NAME}.yaml"))
    assert logs, "kein Execution-Log geschrieben"
    log = logs[0].read_text()
    for key in ("agent_spawns", "adversary_spawns", "adversary_results"):
        assert key in log, f"write-log nennt {key} nicht:\n{log}"
    assert "7" in log and "VERIFIED" in log

    archived = proj / ".claude" / "workflows" / "_archive" / f"{WF_NAME}.json"
    archived.write_text((proj / ".claude" / "workflows" / f"{WF_NAME}.json").read_text())
    res = _cli(proj, "retro", WF_NAME)
    assert res.returncode == 0, res.stderr
    for key in ("agent_spawns", "adversary_spawns", "adversary_results"):
        assert key in res.stdout, f"retro nennt {key} nicht:\n{res.stdout}"


# --- Regressionen aus der Gegenprüfung (#578 F001–F003) ---------------------

@pytest.mark.parametrize("verdict", ["VERIFIED", "verified:ok", "AMBIGUOUS", "Ambiguous:x", "OK"])
def test_cli_set_verdict_rejects_non_broken_and_lock_stays(tmp_path, verdict):
    """F001: kein von Claude aufrufbarer Befehl hebt die Sperre auf."""
    _gate_exists()
    proj = _project(tmp_path, adversary_results=_results("VERIFIED"),
                    adversary_verdict="VERIFIED")
    _assert_blocked(_gate(proj))

    res = _cli(proj, "set-verdict", verdict, "--source", "x")
    assert res.returncode != 0, (res.stdout, res.stderr)
    assert "BROKEN" in res.stderr, res.stderr
    data = _state(proj)
    assert [e["verdict"] for e in data["adversary_results"]] == ["VERIFIED"]
    assert data["adversary_verdict"] == "VERIFIED"
    _assert_blocked(_gate(proj))

    # Positiv-Kontrolle: BROKEN (auch klein geschrieben) nimmt die CLI an
    res = _cli(proj, "set-verdict", "broken:Validate-Fix", "--source", "validate")
    assert res.returncode == 0, res.stderr
    assert _state(proj)["adversary_results"][-1]["verdict"] == "broken:Validate-Fix"


def _qa_config(proj: Path, cmd: str) -> None:
    (proj / ".claude" / "config.yaml").write_text(
        "qa_gate:\n  test_command: " + json.dumps(cmd) + "\n  require_run: true\n")


def _qa(proj: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(HOOKS_DIR / "qa_gate.py"), *args],
                          capture_output=True, text=True, env=_env(proj), cwd=str(proj),
                          stdin=subprocess.DEVNULL, timeout=120)


def test_one_round_red_tests_appends_exactly_one_result(tmp_path):
    """F002: Prüf-Agent `--run`, Orchestrator `--run --checklist` → ein Eintrag."""
    _gate_exists()
    proj = _project(tmp_path, adversary_results=[], test_artifacts=[])
    red = (f"{sys.executable} -c \"import sys; print('FAILED t.py::x'); "
           f"print('1 failed, 2 passed in 0.10s'); sys.exit(1)\"")
    _qa_config(proj, red)

    res = _qa(proj, "--run")
    assert res.returncode != 0, res.stdout
    data = _state(proj)
    assert str(data.get("adversary_verdict") or "").startswith("BROKEN"), data
    assert data.get("adversary_results") == [], data.get("adversary_results")

    # Formal gueltiges Protokoll: --run prueft die Checkliste vor dem Lauf (#1602).
    # Der rote Lauf endet trotzdem mit BROKEN, bevor _finish das Protokoll liest.
    import hashlib
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    from adversary_dialog import MIN_ROUNDS
    dummy = proj / "geprueft.py"
    dummy.write_text("# unveraendert\n")
    digest = hashlib.sha256(dummy.read_bytes()).hexdigest()
    lines = ["# Adversary Dialog — x", "Spec: docs/specs/x.md", "Datum: 2026-12-25 12:00",
             "Iteration: 1 / 3", "", "## Checkliste", "- [x] Punkt — Beweis: t",
             "", "## Dialog"]
    for n in range(1, MIN_ROUNDS + 1):
        lines += [f"### Runde {n}", "**Adversary:** Versuch.", "**Implementierer:** Beweis.", ""]
    lines += ["## Verdict", "**VERIFIED**", "Offene Punkte: 0 / 1", "",
              "## Geprüfte Dateien", "", f"- sha256:{digest}  {dummy}", ""]
    dialog = proj / "docs" / "artifacts" / "x" / "adversary-dialog.md"
    dialog.parent.mkdir(parents=True, exist_ok=True)
    dialog.write_text("\n".join(lines))

    res = _qa(proj, "--run", "--checklist", "docs/artifacts/x/adversary-dialog.md")
    assert res.returncode != 0, res.stdout
    results = _state(proj)["adversary_results"]
    assert len(results) == 1, results
    assert results[0]["verdict"].startswith("BROKEN")
    assert results[0]["source"] == "qa_gate"
    # Nur ein BROKEN: die erlaubte Zusatzrunde bleibt offen
    _assert_allowed(_gate(proj))


def test_green_run_without_checklist_sets_verdict_but_no_result(tmp_path):
    """F002: ein grüner Lauf ohne Checkliste schließt keine Runde ab."""
    _gate_exists()
    proj = _project(tmp_path, adversary_results=_results("BROKEN:x"), test_artifacts=[])
    green = f"{sys.executable} -c \"print('3 passed in 0.10s')\""
    _qa_config(proj, green)

    res = _qa(proj, "--run")
    assert res.returncode == 0, (res.stdout, res.stderr)
    data = _state(proj)
    assert str(data.get("adversary_verdict") or "").startswith("VERIFIED"), data
    assert [e["verdict"] for e in data["adversary_results"]] == ["BROKEN:x"]
    _assert_allowed(_gate(proj))


@pytest.mark.parametrize("subagent,prompt", [
    ("Implementation-Validator", "Prüfe."),
    ("agent-os-openspec:IMPLEMENTATION-VALIDATOR", "Prüfe."),
    ("general-purpose", "lies zuerst .claude/agents/Implementation-Validator.MD und prüfe."),
])
def test_detection_is_case_insensitive(tmp_path, subagent, prompt):
    """F003: Gross-/Kleinschreibung umgeht die Erkennung nicht."""
    _gate_exists()
    proj = _project(tmp_path, adversary_results=_results("VERIFIED"))
    _assert_blocked(_gate(proj, subagent_type=subagent, prompt=prompt))

    # Positiv-Kontrolle: vor jedem Ergebnis erlaubt
    ok = _project(tmp_path / "ok", adversary_results=[])
    _assert_allowed(_gate(ok, subagent_type=subagent, prompt=prompt))
