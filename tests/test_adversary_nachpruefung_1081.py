"""Nachprüfung ohne override (Issue #1081).

Spec: docs/specs/fast/fix-1081-nachpruefung.md (AC-1 bis AC-5).

Verträge, die diese Tests festlegen:

- `adversary_dialog.recheck_due(wf)`: zusätzlich zum Hauptstand-Fall (#1006) fällig,
  wenn nach VERIFIED selbst geändert wurde (geprüfte Datei weicht ab und überlebt
  #289 nicht, oder eine ungeprüfte Code-Datei kam in die Änderungsmenge) — nur bei
  genau einem VERIFIED; ungelöster Zustand oder fehlende Prüfbasis -> False.
- `agent_spawn_gate.limit_reached`: VERIFIED zuletzt ohne fällige Nachprüfung sperrt;
  drei BROKEN sperren; zwei BROKEN sperren nur, wenn das letzte Urteil weder BROKEN
  noch VERIFIED ist (B,B erlaubt genau einen dritten Start). Die Sperrmeldung nennt
  den Leitstand (ohne Leitstand: PO in Alltagssprache), `override` nur als PO-Wort.
- `workflow.next_step`: genau zwei BROKEN (letztes BROKEN) -> Freitext-Schritt
  „Auto-Nachprüfung der behobenen Befunde …“ (Claude selbst, ⏳), mit Hinweis, bei
  Produktumfang oder sichtbarem Verhalten den PO zu fragen; ab drei BROKEN
  `ESCALATION_STEP`.
- Regelwortlaut in CLAUDE.md („Adversary-Limit“), 50-implement und erzeugtem Skill.

Git-Szenarien laufen in echten temporären Repos (Muster #1006), das Gate als echter
Unterprozess mit bereinigter Umgebung.
"""

import importlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
GATE = HOOKS_DIR / "agent_spawn_gate.py"
AD_PY = HOOKS_DIR / "adversary_dialog.py"

WF = "fix-1081-nachpruefung-test"
DIALOG_REL = f"docs/artifacts/{WF}/adversary-dialog.md"
FILES = ("alpha.py", "gate.py", "other.py")
LINES = [f"line_{i} = {i}" for i in range(1, 41)]
OWN_LINE = "line_30 = 'eigene Aenderung'"
CFG_ON = "ci_adversary_gate:\n  enabled: true\n"
ADV = "implementation-validator"
MODS = ("workflow", "hook_utils", "adversary_dialog", "config_loader", "override_token")
FIX_STEP_PREFIX = "Auto-Nachprüfung der behobenen Befunde"


# --- Umgebung (hermetisch) ---------------------------------------------------

_SCRUBBED = {"CLAUDE_TOOL_INPUT", "CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT",
             "OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK", "OPENSPEC_AUTONOMY",
             "PYTHONPATH"}


def _base_env() -> dict:
    env = {k: v for k, v in os.environ.items()
           if k not in _SCRUBBED and not k.startswith(("GIT_", "HERDR_", "STUB_"))}
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_EDITOR"] = "true"
    return env


def _env(proj: Path, **extra) -> dict:
    env = _base_env()
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    env["HOME"] = str(proj / "_home")
    env["OPENSPEC_ISSUE_CLAIM"] = "0"
    env.update(extra)
    return env


def _git(proj: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    res = subprocess.run(
        ["git", "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main",
         "-c", "merge.conflictstyle=merge", *args],
        cwd=str(proj), capture_output=True, text=True, env=_base_env(), timeout=60)
    if check:
        assert res.returncode == 0, f"git {args} failed: {res.stdout}{res.stderr}"
    return res


def _out(proj: Path, *args: str) -> str:
    return _git(proj, *args).stdout.strip()


def _write_lines(proj: Path, rel: str, lines: list) -> None:
    path = proj / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


def _commit(proj: Path, msg: str) -> str:
    _git(proj, "add", "-A")
    _git(proj, "commit", "-q", "--allow-empty", "-m", msg)
    return _out(proj, "rev-parse", "HEAD")


def _res(*verdicts: str) -> list:
    return [{"at": "2026-12-21T10:00:00", "verdict": v, "source": "qa_gate"} for v in verdicts]


def _dialog_body(verdict: str = "VERIFIED") -> str:
    lines = [f"# Adversary Dialog — {WF}", "Spec: docs/specs/feat-x.md", "",
             "## Checkliste"]
    for i, rel in enumerate(FILES, 1):
        lines.append(f"- [x] AC-{i}: Verhalten belegt — Beweis: Testlauf")
        lines.append(f"  Code reference: {rel}:30")
    lines += ["", "## Dialog", ""]
    for n in (1, 2):
        lines += [f"### Runde {n}", f"**Adversary:** Angriff {n}",
                  f"**Implementierer:** Beweis {n}", ""]
    lines += ["## Verdict", f"**{verdict}**", ""]
    return "\n".join(lines)


def _state_path(proj: Path) -> Path:
    return proj / ".claude" / "workflows" / f"{WF}.json"


def _read_state(proj: Path) -> dict:
    return json.loads(_state_path(proj).read_text())


def _write_state(proj: Path, data: dict) -> None:
    _state_path(proj).write_text(json.dumps(data, indent=2))


def _stamp(proj: Path, rel: str = DIALOG_REL) -> None:
    res = subprocess.run([sys.executable, str(AD_PY), "stamp", rel], capture_output=True,
                         text=True, env=_env(proj), cwd=str(proj), timeout=60)
    assert res.returncode == 0, f"stamp fehlgeschlagen: {res.stdout}{res.stderr}"


def _valid(proj: Path, rel: str = DIALOG_REL) -> "tuple[bool, str]":
    res = subprocess.run([sys.executable, str(AD_PY), "validate", rel], capture_output=True,
                         text=True, env=_env(proj), cwd=str(proj), timeout=60)
    return res.returncode == 0, res.stdout + res.stderr


def _project(root: Path, results=("VERIFIED",), phase: str = "phase7_validate") -> Path:
    """main (= origin/main) mit drei Dateien; Zweig `feature` mit eigener Änderung an
    gate.py:30; Dialog gestempelt (mit Prüfbasis) und committet; Workflow aktiv."""
    proj = root / "proj"
    proj.mkdir(parents=True)
    _git(proj, "init", "-q", "-b", "main")
    (proj / ".gitignore").write_text(".claude/\n_home/\n_bin/\n")
    (proj / "openspec.yaml").write_text(CFG_ON)
    for rel in FILES:
        _write_lines(proj, rel, LINES)
    base = _commit(proj, "base")
    _git(proj, "update-ref", "refs/remotes/origin/main", base)
    _git(proj, "checkout", "-q", "-b", "feature")
    own = list(LINES)
    own[29] = OWN_LINE
    _write_lines(proj, "gate.py", own)
    _commit(proj, "eigene Aenderung")

    wf_dir = proj / ".claude" / "workflows"
    (wf_dir / "_log").mkdir(parents=True)
    (wf_dir / "_archive").mkdir()
    (proj / "_home").mkdir()
    _write_state(proj, {
        "name": WF, "workflow_type": "feature", "current_phase": phase,
        "issue_number": "1081", "created": "2026-12-21T09:00:00",
        "spec_file": "docs/specs/feat-x.md", "red_test_done": True,
        "phase_transitions": [], "phase_log": [],
        "adversary_verdict": results[-1] if results else None,
        "adversary_results": _res(*results),
        "test_artifacts": [{"type": "adversary_dialog", "path": DIALOG_REL,
                            "description": "Adversary Dialog Protokoll",
                            "phase": "phase6b_adversary"}],
    })
    (proj / ".claude" / "active_workflow").write_text(WF)

    art = proj / DIALOG_REL
    art.parent.mkdir(parents=True, exist_ok=True)
    art.write_text(_dialog_body())
    _stamp(proj)
    text = art.read_text()
    assert "## Geprüfte Dateien" in text and "## Prüfbasis" in text, text
    _commit(proj, "Adversary-Nachweis")
    ok, msg = _valid(proj)
    assert ok, f"frischer Nachweis muss gelten: {msg}"
    return proj


def _advance_main(proj: Path, change) -> str:
    _git(proj, "checkout", "-q", "main")
    change(proj)
    sha = _commit(proj, "upstream")
    _git(proj, "update-ref", "refs/remotes/origin/main", sha)
    _git(proj, "checkout", "-q", "feature")
    return sha


def _main_same_line(proj: Path) -> None:
    lines = list(LINES)
    lines[29] = "line_30 = 'upstream'"
    _write_lines(proj, "gate.py", lines)


def _nacharbeit_other(proj: Path) -> None:
    _write_lines(proj, "other.py", LINES[:-1] + ["line_40 = 'nacharbeit'"])


def _payload(proj: Path, subagent_type: str = ADV) -> str:
    return json.dumps({
        "session_id": "sess-1081", "hook_event_name": "PreToolUse",
        "tool_name": "Agent", "cwd": str(proj),
        "tool_input": {"subagent_type": subagent_type, "prompt": "Prüfe die Implementierung.",
                       "description": "Nachprüfung"},
    })


def _gate(proj: Path, env: "dict | None" = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(GATE)], input=_payload(proj),
                          capture_output=True, text=True, env=env or _env(proj),
                          cwd=str(proj), timeout=60)


def _assert_allowed(res: subprocess.CompletedProcess) -> None:
    assert res.returncode == 0, (
        f"Exit 0 erwartet, war {res.returncode}. stderr={res.stderr!r}")


def _assert_blocked(res: subprocess.CompletedProcess) -> None:
    assert res.returncode == 2, (
        f"Exit 2 erwartet, war {res.returncode}. stderr={res.stderr!r}")


def _no_token(proj: Path) -> None:
    assert not (proj / ".claude" / "user_override_token.json").exists(), \
        "Test braucht einen Zustand ohne Override-Token"


def _plain_project(root: Path, results, phase: str = "phase6b_adversary") -> Path:
    """Ohne Git-Inhalt (Muster #578): nur Workflow-State; Nachprüfung nie fällig."""
    proj = root / "plain"
    (proj / ".git").mkdir(parents=True)
    (proj / "_home").mkdir()
    wf_dir = proj / ".claude" / "workflows"
    (wf_dir / "_log").mkdir(parents=True)
    (wf_dir / "_archive").mkdir()
    _write_state(proj, {
        "name": WF, "workflow_type": "feature", "current_phase": phase,
        "issue_number": "1081", "created": "2026-12-21T09:00:00",
        "phase_transitions": [], "phase_log": [],
        "adversary_results": _res(*results)})
    (proj / ".claude" / "active_workflow").write_text(WF)
    return proj


@pytest.fixture
def inproc(monkeypatch):
    """Lädt adversary_dialog und workflow frisch im Kontext eines Test-Repos."""
    saved = {k: sys.modules.get(k) for k in MODS + ("herdr_bridge",)}

    def load(proj: Path):
        monkeypatch.chdir(proj)
        for key in _SCRUBBED:
            monkeypatch.delenv(key, raising=False)
        for key in [k for k in os.environ if k.startswith(("GIT_", "HERDR_", "STUB_"))]:
            monkeypatch.delenv(key, raising=False)
        monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
        monkeypatch.setenv("OPENSPEC_ACTIVE_WORKFLOW", WF)
        monkeypatch.setenv("HOME", str(proj / "_home"))
        monkeypatch.setenv("OPENSPEC_ISSUE_CLAIM", "0")
        monkeypatch.syspath_prepend(str(HOOKS_DIR))
        for key in saved:
            sys.modules.pop(key, None)
        ad = importlib.import_module("adversary_dialog")
        wfm = importlib.import_module("workflow")
        return ad, wfm

    yield load
    for key, mod in saved.items():
        if mod is None:
            sys.modules.pop(key, None)
        else:
            sys.modules[key] = mod


@pytest.fixture
def wfmod(tmp_path, monkeypatch):
    """workflow.py ohne Git-Kontext (Muster #794)."""
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    monkeypatch.syspath_prepend(str(HOOKS_DIR))
    spec = importlib.util.spec_from_file_location("workflow_1081", WORKFLOW_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _wf_state(phase: str, *verdicts: str) -> dict:
    return {"name": WF, "workflow_type": "feature-fast", "current_phase": phase,
            "red_test_done": True, "issue_number": "1081",
            "spec_file": "docs/specs/fast/x.md", "adversary_results": _res(*verdicts)}


# --- AC-1 ------------------------------------------------------------------------

@pytest.mark.parametrize("results", [("VERIFIED",), ("BROKEN:x", "VERIFIED")])
def test_eigene_aenderung_nach_verified_oeffnet_nachpruefung(tmp_path, inproc, results):
    proj = _project(tmp_path, results=results)
    _assert_blocked(_gate(proj))  # Positiv-Kontrolle: unverändert gesperrt

    _nacharbeit_other(proj)
    ok, msg = _valid(proj)
    assert not ok and "other.py" in msg, msg
    _no_token(proj)

    ad, wfm = inproc(proj)
    state = _read_state(proj)
    assert ad.recheck_due(state) is True
    assert wfm.next_step(state) == wfm.RECHECK_STEP
    assert wfm.RECHECK_STEP.startswith("Auto-Nachprüfung"), wfm.RECHECK_STEP
    _assert_allowed(_gate(proj))
    # Urteil bleibt im State, die Freigabe folgt aus dem geänderten Stand
    assert [e["verdict"] for e in _read_state(proj)["adversary_results"]] == list(results)


def test_eigene_aenderung_nach_aufsetzen_oeffnet_nachpruefung(tmp_path, inproc):
    proj = _project(tmp_path)
    _advance_main(proj, lambda p: (p / "fremd.txt").write_text("x\n"))
    _git(proj, "rebase", "-q", "main")
    text = (proj / "gate.py").read_text().replace("line_10 = 10", "line_10 = 'nacharbeit'")
    (proj / "gate.py").write_text(text)
    ok, msg = _valid(proj)
    assert not ok and "gate.py" in msg, msg

    ad, wfm = inproc(proj)
    state = _read_state(proj)
    assert ad.recheck_due(state) is True
    assert wfm.next_step(state) == wfm.RECHECK_STEP
    _assert_allowed(_gate(proj))


def test_ungepruefte_code_datei_oeffnet_nachpruefung(tmp_path, inproc):
    proj = _project(tmp_path)
    # Gegenprobe: eine Nicht-Code-Datei öffnet nichts
    (proj / "NOTIZ.md").write_text("nur Text\n")
    _commit(proj, "Notiz")
    ad, _ = inproc(proj)
    assert ad.recheck_due(_read_state(proj)) is False
    _assert_blocked(_gate(proj))

    _write_lines(proj, "neu.py", ["x = 1"])
    _commit(proj, "neue Code-Datei")
    assert _valid(proj)[0], "geprüfte Dateien unverändert, Nachweis gilt formal"
    ad, wfm = inproc(proj)
    state = _read_state(proj)
    assert ad.recheck_due(state) is True
    assert wfm.next_step(state) == wfm.RECHECK_STEP
    _assert_allowed(_gate(proj))


# --- AC-2 ------------------------------------------------------------------------

def test_zwei_verified_bleiben_gesperrt(tmp_path, inproc):
    proj = _project(tmp_path, results=("VERIFIED", "VERIFIED"))
    _nacharbeit_other(proj)
    ad, wfm = inproc(proj)
    state = _read_state(proj)
    assert ad.recheck_due(state) is False
    assert wfm.next_step(state) != wfm.RECHECK_STEP
    _assert_blocked(_gate(proj))


def test_unveraenderter_pruefling_bleibt_gesperrt(tmp_path, inproc):
    proj = _project(tmp_path)
    ad, wfm = inproc(proj)
    state = _read_state(proj)
    assert ad.recheck_due(state) is False
    assert wfm.next_step(state) == "/60-validate"
    _assert_blocked(_gate(proj))


def test_altdialog_ohne_pruefbasis_mit_nacharbeit_oeffnet_nachpruefung(tmp_path, inproc):
    # #1598: Altdialog ohne Prüfbasis + genau ein VERIFIED + Abweichung ist fällig
    # (Hauptstand und Eigenänderung lassen sich ohne Basis nicht trennen); vorher gesperrt.
    proj = _project(tmp_path)
    art = proj / DIALOG_REL
    art.write_text(art.read_text().rsplit("## Prüfbasis", 1)[0])
    _nacharbeit_other(proj)
    ad, _ = inproc(proj)
    assert ad.recheck_due(_read_state(proj)) is True
    _assert_allowed(_gate(proj))


def test_laufender_rebase_oeffnet_keine_nachpruefung(tmp_path, inproc):
    proj = _project(tmp_path)
    _advance_main(proj, _main_same_line)
    assert _git(proj, "rebase", "main", check=False).returncode != 0
    ad, _ = inproc(proj)
    assert ad.recheck_due(_read_state(proj)) is False
    _assert_blocked(_gate(proj))


def test_hauptstand_fall_unveraendert(tmp_path, inproc):
    proj = _project(tmp_path)
    _advance_main(proj, _main_same_line)
    res = _git(proj, "rebase", "main", check=False)
    assert res.returncode != 0
    lines = list(LINES)
    lines[29] = "line_30 = 'eigene Aenderung + upstream'"
    _write_lines(proj, "gate.py", lines)
    _git(proj, "add", "gate.py")
    _git(proj, "rebase", "--continue")
    ad, wfm = inproc(proj)
    state = _read_state(proj)
    assert ad.recheck_due(state) is True
    assert wfm.next_step(state) == wfm.RECHECK_STEP
    _assert_allowed(_gate(proj))


# --- AC-3 ------------------------------------------------------------------------

def test_zwei_broken_erlauben_genau_einen_weiteren_start(tmp_path):
    proj = _plain_project(tmp_path / "two", ("BROKEN:a", "BROKEN:b"))
    _no_token(proj)
    _assert_allowed(_gate(proj))
    # Gegenprobe: das dritte BROKEN sperrt
    three = _plain_project(tmp_path / "three", ("BROKEN:a", "BROKEN:b", "BROKEN:c"))
    _assert_blocked(_gate(three))


@pytest.mark.parametrize("phase", ["phase6_implement", "phase6b_adversary"])
def test_next_step_nennt_auto_nachpruefung_der_befunde(wfmod, phase):
    data = _wf_state(phase, "BROKEN:a", "BROKEN:b")
    step = wfmod.next_step(data)
    assert step != wfmod.ESCALATION_STEP, step
    assert isinstance(step, str) and step.startswith(FIX_STEP_PREFIX), step
    assert not re.search(r"(?<![\w.])/\d\d-", step), f"kein Slash-Befehl: {step}"
    assert "Produktumfang" in step and "sichtbares Verhalten" in step, step
    assert "PO" in step, step
    assert "override" not in step.lower(), step


@pytest.mark.parametrize("kw", [{}, {"auto_mode": True}])
def test_auto_nachpruefung_der_befunde_ist_wartend(wfmod, kw):
    state = wfmod.end_state(_wf_state("phase6_implement", "BROKEN:a", "BROKEN:b"), **kw)
    assert state["kind"] == "waiting", state
    assert "❗ Du" not in state["line"], state
    assert "override" not in state["line"].lower(), state


# --- AC-4 ------------------------------------------------------------------------

def _assert_leitstand_message(res: subprocess.CompletedProcess) -> None:
    msg = res.stderr
    assert "Leitstand" in msg, msg
    assert "Alltagssprache" in msg, msg
    for line in msg.splitlines():
        if "override" in line.lower():
            assert "PO" in line, f"override nur als Wort des PO: {line!r}"


@pytest.mark.parametrize("results", [
    ("BROKEN:a", "BROKEN:b", "BROKEN:c"),
    ("BROKEN:a", "BROKEN:b", "AMBIGUOUS"),
])
def test_drittes_urteil_sperrt_mit_leitstand_meldung(tmp_path, results):
    proj = _plain_project(tmp_path, results)
    res = _gate(proj)
    _assert_blocked(res)
    _assert_leitstand_message(res)


def test_override_des_po_wirkt_weiter(tmp_path):
    proj = _plain_project(tmp_path, ("BROKEN:a", "BROKEN:b", "BROKEN:c"))
    _assert_blocked(_gate(proj))
    (proj / ".claude" / "user_override_token.json").write_text(json.dumps({
        "version": 2, "tokens": {WF: {"created": datetime.now().isoformat(),
                                      "granted_by": "user"}}}))
    _assert_allowed(_gate(proj))


@pytest.mark.parametrize("phase", ["phase6_implement", "phase6b_adversary"])
def test_drei_broken_eskalieren(wfmod, phase):
    data = _wf_state(phase, "BROKEN:a", "BROKEN:b", "BROKEN:c")
    assert wfmod.next_step(data) == wfmod.ESCALATION_STEP


# --- AC-5 ------------------------------------------------------------------------

def _rule_text(rel: str) -> str:
    text = (REPO_ROOT / rel).read_text(encoding="utf-8")
    if rel == "CLAUDE.md":
        assert "## Adversary-Limit" in text, rel
        text = text.split("## Adversary-Limit", 1)[1].split("\n## ", 1)[0]
    return text


# #1714: CLAUDE.md nach Projektvorlage ohne Phasen, Regelwortlaut nur noch im Befehl.
@pytest.mark.parametrize("rel", ["core/commands/50-implement.md",
                                 "skills/50-implement/SKILL.md"])
def test_regelwortlaut_in_anleitungen(rel):
    text = _rule_text(rel)
    assert re.search(r"zweiten BROKEN[^\n]*Nachprüfung|Nachprüfung[^\n]*zweiten BROKEN",
                     text), f"{rel}: enge Nachprüfung nach dem zweiten BROKEN fehlt"
    assert "Produktumfang" in text and "sichtbares Verhalten" in text, rel
    assert re.search(r"[Kk]eine Sitzung tippt\W+override", text), \
        f"{rel}: 'keine Sitzung tippt override' fehlt"


def test_skill_ohne_drift():
    res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                          "--check"], capture_output=True, text=True, cwd=str(REPO_ROOT),
                         timeout=60)
    assert res.returncode == 0, f"Skill-Drift: {res.stdout}{res.stderr}"


_REF_RE = re.compile(r"(Abschnitt|Zeile) „([^“]+)“ in 50-implement")


def _assert_ref_exists(where: str, name: str) -> None:
    text = (REPO_ROOT / "core" / "commands" / "50-implement.md").read_text(encoding="utf-8")
    if where == "Abschnitt":
        assert re.search(rf"(?m)^#+ {re.escape(name)}\s*$", text), \
            f"Abschnitt „{name}“ fehlt in 50-implement"
    else:
        assert f"**{name}:**" in text, f"Zeile „{name}“ fehlt in 50-implement"


def test_verweise_auf_50_implement_existieren(wfmod):
    """F001: jeder vom Code genannte Ort in 50-implement existiert dort wirklich."""
    texts = [wfmod.FIX_RECHECK_STEP, wfmod.RECHECK_STEP]
    for step in (wfmod.FIX_RECHECK_STEP, wfmod.RECHECK_STEP):
        state = _wf_state("phase6_implement", "BROKEN:a", "BROKEN:b")
        wfmod.next_step = lambda _d, s=step: s  # Statusvermerk je Schritt
        note = wfmod._status_note_base(state)
        assert note, step
        texts.append(note)
    refs = [m for t in texts for m in _REF_RE.findall(t)]
    assert len(refs) >= 4, (refs, texts)
    for where, name in refs:
        _assert_ref_exists(where, name)
