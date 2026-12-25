"""Nachprüfung nach neuem Hauptstand (Issue #1006).

Spec: docs/specs/fix-1006-nachpruefung-neuer-hauptstand.md (AC-1 bis AC-17).

Wird nach VERIFIED auf einen neuen Hauptstand aufgesetzt und dabei eine geprüfte
Datei angepasst, ist der Nachweis ungültig (#289), ein neuer Prüferstart aber
gesperrt (#578). Verträge, die diese Tests festlegen:

- `adversary_dialog.recheck_due(wf) -> bool`: fällig, wenn main eine geprüfte Datei
  seit dem Stempel geändert hat und ihr Nachweis #289 nicht überlebt; nur für den
  eigenen aktiven Workflow, nie bei ungelöstem Merge/Rebase, jeder Fehler -> False,
  ohne Hash-Abweichung kein Git-Aufruf.
- `_review_base` nimmt einen MERGE_HEAD aus dem Basiszweig als neue Basis.
- `agent_spawn_gate`: der VERIFIED-Sperrgrund entfällt, wenn die Nachprüfung fällig
  ist; `broken >= 3` sperrt weiter (#1081; vorher `>= 2`).
- #1081: eigene Nacharbeit öffnet die Nachprüfung bei genau einem VERIFIED; die
  Sperrfälle für reine Nacharbeit laufen daher mit zwei VERIFIED.
- `workflow.RECHECK_STEP` („Auto-Nachprüfung …“) in `next_step` (phase6/6b/7, vor
  `step_override`, nach `no_build_reason`), ⏳ in `endstate` und Statusvermerk.

Alle Szenarien laufen in echten temporären Git-Repos mit `refs/remotes/origin/main`
(Muster: tests/test_adversary_rebase_289.py, tests/test_agent_spawn_gate_578.py);
Hooks und CLIs laufen als echte Unterprozesse mit bereinigter Umgebung.
"""

import importlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
GATE = HOOKS_DIR / "agent_spawn_gate.py"
AD_PY = HOOKS_DIR / "adversary_dialog.py"
CI_GATE = REPO_ROOT / "scripts" / "ci_adversary_gate.py"

WF = "fix-1006-nachpruefung-test"
DIALOG_REL = f"docs/artifacts/{WF}/adversary-dialog.md"
RECHECK_REL = f"docs/artifacts/{WF}/adversary-dialog-nachpruefung.md"
FILES = ("alpha.py", "gate.py", "other.py")  # sortiert wie der Stempel-Block
LINES = [f"line_{i} = {i}" for i in range(1, 41)]
OWN_LINE = "line_30 = 'eigene Aenderung'"
CFG_ON = "ci_adversary_gate:\n  enabled: true\n"
ADV = "implementation-validator"
MODS = ("workflow", "hook_utils", "adversary_dialog", "config_loader", "override_token")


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
    return [{"at": "2026-12-16T10:00:00", "verdict": v, "source": "qa_gate"} for v in verdicts]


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


def _update_state(proj: Path, **fields) -> dict:
    data = _read_state(proj)
    data.update(fields)
    _write_state(proj, data)
    return data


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
        "issue_number": "1006", "created": "2026-12-16T09:00:00",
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
    assert f"- base: {base}" in text, text
    _commit(proj, "Adversary-Nachweis")
    ok, msg = _valid(proj)
    assert ok, f"frischer Nachweis muss gelten: {msg}"
    return proj


def _advance_main(proj: Path, change) -> str:
    """main bekommt einen Commit (über `change(proj)`), origin/main zeigt darauf."""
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


def _main_far_away(proj: Path) -> None:
    lines = list(LINES)
    lines[2] = "line_3 = 'upstream'"
    _write_lines(proj, "gate.py", lines)


RESOLVED = list(LINES)
RESOLVED[29] = "line_30 = 'eigene Aenderung + upstream'"


def _resolve_gate(proj: Path) -> None:
    _write_lines(proj, "gate.py", RESOLVED)
    _git(proj, "add", "gate.py")


def _rebase_with_resolved_conflict(proj: Path) -> None:
    res = _git(proj, "rebase", "main", check=False)
    assert res.returncode != 0, "Rebase sollte am Konflikt in gate.py anhalten"
    assert _out(proj, "ls-files", "-u"), "kein ungelöster Konflikt nach dem Rebase"
    _resolve_gate(proj)
    _git(proj, "rebase", "--continue")
    assert not (proj / ".git" / "rebase-merge").exists()


def _due_project(root: Path, results=("VERIFIED",), phase: str = "phase7_validate") -> Path:
    """Fälliger Fall (AC-1): main ändert gate.py an derselben Stelle, Konflikt gelöst."""
    proj = _project(root, results, phase)
    _advance_main(proj, _main_same_line)
    _rebase_with_resolved_conflict(proj)
    ok, msg = _valid(proj)
    assert not ok and "gate.py" in msg, f"Nachweis muss ungültig sein: {msg}"
    return proj


# --- Hook-Aufruf (Muster #578) -------------------------------------------------

def _payload(proj: Path, subagent_type: str = ADV) -> str:
    return json.dumps({
        "session_id": "sess-1006", "hook_event_name": "PreToolUse",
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


# --- In-Prozess (Module frisch, Umgebung des Test-Repos) -------------------------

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


def _recheck(ad):
    assert hasattr(ad, "recheck_due"), "adversary_dialog.recheck_due fehlt (#1006)"
    return ad.recheck_due


def _recheck_step(wfm) -> str:
    assert hasattr(wfm, "RECHECK_STEP"), "workflow.RECHECK_STEP fehlt (#1006)"
    return wfm.RECHECK_STEP


def _examined(proj: Path, rel: str = DIALOG_REL) -> list:
    text = (proj / rel).read_text()
    block = text.rsplit("## Geprüfte Dateien", 1)[1].split("## Prüfbasis", 1)[0]
    return re.findall(r"(?m)^-\s*sha256:[0-9a-f]{64}\s+(.+?)\s*$", block)


def _last_base(proj: Path, rel: str = DIALOG_REL) -> str:
    text = (proj / rel).read_text()
    m = re.search(r"(?m)^-\s*base:\s*([0-9a-f]{7,64})\s*$", text.rsplit("## Prüfbasis", 1)[1])
    assert m, text
    return m.group(1)


# --- AC-1 ------------------------------------------------------------------------

def test_konflikt_in_gepruefter_datei_oeffnet_nachpruefung(tmp_path):
    proj = _project(tmp_path)
    # Positiv-Kontrolle: ohne neuen Hauptstand sperrt VERIFIED den Start
    _assert_blocked(_gate(proj))

    _advance_main(proj, _main_same_line)
    _rebase_with_resolved_conflict(proj)
    ok, msg = _valid(proj)
    assert not ok and "gate.py" in msg, msg
    token = proj / ".claude" / "user_override_token.json"
    assert not token.exists(), "Test braucht einen Zustand ohne Override-Token"

    _assert_allowed(_gate(proj))


# --- AC-2 ------------------------------------------------------------------------

def test_reine_nacharbeit_bleibt_gesperrt(tmp_path):
    # #1081: mit genau einem VERIFIED öffnet Nacharbeit die Nachprüfung; gesperrt
    # bleibt sie nach zwei VERIFIED
    two = ("VERIFIED", "VERIFIED")
    # (a) Basis unverändert, Nacharbeit an other.py
    proj = _project(tmp_path / "a", two)
    _write_lines(proj, "other.py", LINES[:-1] + ["line_40 = 'nacharbeit'"])
    ok, msg = _valid(proj)
    assert not ok and "other.py" in msg, f"Nacharbeit muss den Nachweis entwerten: {msg}"
    _assert_blocked(_gate(proj))

    # (b) Basis vorgerückt (main ändert gate.py fern, Nachweis überlebt), Nacharbeit an other.py
    proj = _project(tmp_path / "b", two)
    old_base = _last_base(proj)
    _advance_main(proj, _main_far_away)
    _git(proj, "rebase", "-q", "main")
    assert _out(proj, "merge-base", "origin/main", "HEAD") != old_base
    assert _valid(proj)[0], "gate.py muss das konfliktfreie Aufsetzen überleben"
    _write_lines(proj, "other.py", LINES[:-1] + ["line_40 = 'nacharbeit'"])
    ok, msg = _valid(proj)
    assert not ok and "other.py" in msg, msg
    _assert_blocked(_gate(proj))

    # (c) Basis vorgerückt (main ändert eine fremde Datei), Nacharbeit an gate.py
    proj = _project(tmp_path / "c", two)
    _advance_main(proj, lambda p: (p / "fremd.txt").write_text("x\n"))
    _git(proj, "rebase", "-q", "main")
    text = (proj / "gate.py").read_text().replace("line_10 = 10", "line_10 = 'heimlich'")
    (proj / "gate.py").write_text(text)
    ok, msg = _valid(proj)
    assert not ok and "gate.py" in msg, msg
    _assert_blocked(_gate(proj))


# --- AC-3 ------------------------------------------------------------------------

def test_konfliktfreies_aufsetzen_bleibt_gesperrt(tmp_path):
    # Nur die Basis ist vorgerückt, die eigene Änderung ist geprüft (#289): gesperrt
    proj = _project(tmp_path)
    old_hash = (proj / "gate.py").read_bytes()
    _advance_main(proj, _main_far_away)
    _git(proj, "rebase", "-q", "main")
    assert (proj / "gate.py").read_bytes() != old_hash, "gate.py muss vom Prüfstand abweichen"
    ok, msg = _valid(proj)
    assert ok, f"Nachweis muss laut #289 weiter gelten: {msg}"
    _assert_blocked(_gate(proj))


# --- AC-4 ------------------------------------------------------------------------

def test_loeschung_und_spaeterer_eintrag_zaehlen(tmp_path, inproc):
    # (a) main löscht gate.py, Konflikt per Löschung gelöst
    proj = _project(tmp_path / "del")
    _advance_main(proj, lambda p: _git(p, "rm", "-q", "gate.py"))
    assert _git(proj, "merge", "main", check=False).returncode != 0
    _git(proj, "rm", "-q", "gate.py")
    _git(proj, "commit", "-q", "--no-edit")
    assert not (proj / "gate.py").exists()
    ad, _ = inproc(proj)
    assert _recheck(ad)(_read_state(proj)) is True

    # (b) main benennt gate.py um, konfliktfreier Merge
    proj = _project(tmp_path / "mv")
    _advance_main(proj, lambda p: _git(p, "mv", "gate.py", "core_gate.py"))
    _git(proj, "merge", "-q", "--no-edit", "main")
    assert not (proj / "gate.py").exists()
    assert OWN_LINE in (proj / "core_gate.py").read_text()
    ad, _ = inproc(proj)
    assert _recheck(ad)(_read_state(proj)) is True

    # (c) erste Abweichung ist reine Nacharbeit (alpha.py), erst gate.py hat main geändert
    proj = _due_project(tmp_path / "order")
    _write_lines(proj, "alpha.py", LINES[:-1] + ["line_40 = 'nacharbeit'"])
    assert _examined(proj)[0] == "alpha.py", _examined(proj)
    ad, _ = inproc(proj)
    assert _recheck(ad)(_read_state(proj)) is True


# --- AC-5 ------------------------------------------------------------------------

def test_ungeloester_zustand_noch_nicht_faellig(tmp_path, inproc):
    # (a) Merge mit ungelösten Dateien
    proj = _project(tmp_path / "merge")
    _advance_main(proj, _main_same_line)
    assert _git(proj, "merge", "main", check=False).returncode != 0
    assert _out(proj, "ls-files", "-u"), "Merge muss ungelöste Dateien haben"
    ad, _ = inproc(proj)
    assert _recheck(ad)(_read_state(proj)) is False
    _assert_blocked(_gate(proj))
    # Gegenprobe: gelöst (MERGE_HEAD aus dem Basiszweig) -> fällig
    _resolve_gate(proj)
    assert not _out(proj, "ls-files", "-u")
    assert _recheck(ad)(_read_state(proj)) is True

    # (b) laufender Rebase
    proj = _project(tmp_path / "rebase")
    _advance_main(proj, _main_same_line)
    assert _git(proj, "rebase", "main", check=False).returncode != 0
    ad, _ = inproc(proj)
    assert _recheck(ad)(_read_state(proj)) is False
    # gelöst und hinzugefügt, Rebase läuft aber noch
    _resolve_gate(proj)
    assert not _out(proj, "ls-files", "-u")
    assert (proj / ".git" / "rebase-merge").exists() or (proj / ".git" / "rebase-apply").exists()
    assert _recheck(ad)(_read_state(proj)) is False
    _git(proj, "rebase", "--continue")
    assert _recheck(ad)(_read_state(proj)) is True


# --- AC-6 ------------------------------------------------------------------------

def test_offener_merge_nutzt_merge_head(tmp_path, inproc):
    proj = _project(tmp_path)
    new_main = _advance_main(proj, _main_same_line)
    assert _git(proj, "merge", "main", check=False).returncode != 0
    _resolve_gate(proj)
    merge_head = _out(proj, "rev-parse", "MERGE_HEAD")
    assert merge_head == new_main

    ad, _ = inproc(proj)
    assert _recheck(ad)(_read_state(proj)) is True, "vor dem Stempel fällig"

    top = ad.git_toplevel(proj)
    assert ad._review_base(top, _read_state(proj)) == merge_head
    _stamp(proj)
    assert _last_base(proj) == merge_head, "Stempel muss MERGE_HEAD als Basis nennen"

    _git(proj, "add", "-A")
    _git(proj, "commit", "-q", "--no-edit")
    ok, msg = _valid(proj)
    assert ok, f"nach dem Commit muss der Nachweis gelten: {msg}"
    assert _recheck(ad)(_read_state(proj)) is False


# --- AC-7 ------------------------------------------------------------------------

def test_fremder_merge_head_zaehlt_nicht(tmp_path, inproc):
    # #1081: mit genau einem VERIFIED wäre das eingemergte gate.py eine eigene Änderung
    # (fällig); hier geht es nur um den Hauptstand-Fall, daher zwei VERIFIED
    proj = _project(tmp_path, ("VERIFIED", "VERIFIED"))
    base = _out(proj, "rev-parse", "origin/main")
    _git(proj, "checkout", "-q", "-b", "fremd", base)
    lines = list(LINES)
    lines[29] = "line_30 = 'fremd'"
    _write_lines(proj, "gate.py", lines)
    fremd = _commit(proj, "fremder Zweig")
    _git(proj, "checkout", "-q", "feature")
    assert _git(proj, "merge", "fremd", check=False).returncode != 0
    _resolve_gate(proj)
    assert _out(proj, "rev-parse", "MERGE_HEAD") == fremd
    assert _git(proj, "merge-base", "--is-ancestor", fremd, "origin/main",
                check=False).returncode != 0, "MERGE_HEAD darf nicht aus dem Basiszweig stammen"

    ad, _ = inproc(proj)
    top = ad.git_toplevel(proj)
    assert ad._review_base(top, _read_state(proj)) == base
    _assert_blocked(_gate(proj))
    assert _recheck(ad)(_read_state(proj)) is False


# --- AC-8 ------------------------------------------------------------------------

def _scaffold_recheck(proj: Path) -> Path:
    res = subprocess.run([sys.executable, str(AD_PY), "scaffold", WF, "docs/specs/feat-x.md"],
                         capture_output=True, text=True, env=_env(proj), cwd=str(proj),
                         timeout=60)
    assert res.returncode == 0, res.stderr
    path = proj / RECHECK_REL
    path.write_text(res.stdout)
    return path


def _finish_recheck(proj: Path, move: bool = True) -> None:
    """Prüfer schreibt VERIFIED in die neue Datei; stempeln; über den alten Dialog legen."""
    (proj / RECHECK_REL).write_text(_dialog_body())
    _stamp(proj, RECHECK_REL)
    if move:
        shutil.move(str(proj / RECHECK_REL), str(proj / DIALOG_REL))


def test_neue_datei_haelt_offen_stempel_sperrt(tmp_path):
    proj = _due_project(tmp_path)
    old_dialog = (proj / DIALOG_REL).read_text()
    _assert_allowed(_gate(proj))

    _scaffold_recheck(proj)
    assert (proj / DIALOG_REL).read_text() == old_dialog, "alter Dialog bleibt unangetastet"
    _assert_allowed(_gate(proj))

    _finish_recheck(proj)
    assert not (proj / RECHECK_REL).exists()
    assert _last_base(proj) == _out(proj, "rev-parse", "origin/main")
    ok, msg = _valid(proj)
    assert ok, msg
    _assert_blocked(_gate(proj))


# --- AC-9 ------------------------------------------------------------------------

def _ci(proj: Path) -> "tuple[int, str]":
    res = subprocess.run([sys.executable, str(CI_GATE), "--base", "origin/main"],
                         cwd=str(proj), capture_output=True, text=True, env=_base_env(),
                         timeout=120)
    return res.returncode, res.stdout + res.stderr


def test_ci_gate_akzeptiert_nach_nachpruefung(tmp_path):
    proj = _due_project(tmp_path / "ok")
    _scaffold_recheck(proj)
    _finish_recheck(proj)
    _commit(proj, "Nachprüfung")
    code, out = _ci(proj)
    assert code == 0, out
    assert f"Dialoge: {DIALOG_REL}" in out, out
    dialogs = [l for l in out.splitlines() if l.strip().startswith("Dialoge:")]
    assert dialogs and "," not in dialogs[0], f"genau ein Dialog erwartet: {out}"

    # Gegenprobe: ohne Verschieben liegt der veraltete Dialog daneben -> CI rot
    proj = _due_project(tmp_path / "stale")
    _scaffold_recheck(proj)
    _finish_recheck(proj, move=False)
    _commit(proj, "Nachprüfung ohne Verschieben")
    code, out = _ci(proj)
    assert code != 0, out


# --- AC-10 -----------------------------------------------------------------------

def test_drei_broken_dann_verified_nachpruefung_erlaubt_1643(tmp_path, inproc):
    # Derselbe Git-Zustand mit nur VERIFIED öffnet die Nachprüfung, nach #1081 auch
    # mit zwei BROKEN davor; #1643 löst die alte Drei-BROKEN-Sperre ab: VERIFIED zuletzt
    # und fällige Nachprüfung erlauben den Start auch nach drei BROKEN.
    ok = _due_project(tmp_path / "ok")
    _assert_allowed(_gate(ok))
    two = _due_project(tmp_path / "two", results=("BROKEN:a", "BROKEN:b", "VERIFIED"))
    _assert_allowed(_gate(two))

    proj = _due_project(tmp_path / "three",
                        results=("BROKEN:a", "BROKEN:b", "BROKEN:c", "VERIFIED"))
    _assert_allowed(_gate(proj))
    _, wfm = inproc(proj)
    step = wfm.next_step(_read_state(proj))
    assert step == _recheck_step(wfm), step


# --- AC-11 -----------------------------------------------------------------------

def test_zweifel_und_fremder_workflow_sperren(tmp_path, inproc):
    proj = _due_project(tmp_path / "foreign")
    ad, _ = inproc(proj)
    state = _read_state(proj)
    assert _recheck(ad)(state) is True, "Positiv-Kontrolle: eigener Workflow ist fällig"
    assert _recheck(ad)({**state, "name": "fremder-workflow"}) is False

    # Dialog ohne Prüfbasis, zwei VERIFIED (#1598: mit genau einem gilt der Altdialog-Fall)
    proj = _due_project(tmp_path / "nobase", results=("VERIFIED", "VERIFIED"))
    art = proj / DIALOG_REL
    art.write_text(art.read_text().rsplit("## Prüfbasis", 1)[0])
    assert "## Prüfbasis" not in art.read_text()
    ad, _ = inproc(proj)
    assert _recheck(ad)(_read_state(proj)) is False
    _assert_blocked(_gate(proj))

    # Git-Fehler: unbekannte Basis im Stempel
    proj = _due_project(tmp_path / "badbase")
    art = proj / DIALOG_REL
    art.write_text(re.sub(r"(?m)^- base: [0-9a-f]+$", "- base: " + "0" * 40, art.read_text()))
    ad, _ = inproc(proj)
    assert _recheck(ad)(_read_state(proj)) is False
    _assert_blocked(_gate(proj))

    # Git-Fehler: kein git im PATH des Hooks
    proj = _due_project(tmp_path / "nogit")
    bindir = proj / "_bin"
    bindir.mkdir()
    (bindir / "python3").symlink_to(sys.executable)
    _assert_blocked(_gate(proj, env=_env(proj, PATH=str(bindir))))
    _assert_allowed(_gate(proj))  # Gegenprobe mit git


# --- AC-12 -----------------------------------------------------------------------

def _git_spy(monkeypatch) -> list:
    calls = []
    real = subprocess.Popen

    def spy(args, *a, **kw):
        argv = [args] if isinstance(args, (str, bytes)) else list(args)
        if argv and os.path.basename(str(argv[0])) == "git":
            calls.append(argv)
        return real(args, *a, **kw)

    monkeypatch.setattr(subprocess, "Popen", spy)
    return calls


def test_ohne_abweichung_kein_git(tmp_path, inproc, monkeypatch):
    # (a) alle Hashes passen; zwei VERIFIED, denn bei genau einem prüft #1081 per Git
    # auf ungeprüfte Code-Dateien
    proj = _project(tmp_path / "clean", ("VERIFIED", "VERIFIED"))
    ad, wfm = inproc(proj)
    state = _read_state(proj)
    recheck = _recheck(ad)
    calls = _git_spy(monkeypatch)
    assert recheck(state) is False
    assert wfm.next_step(state) == "/60-validate"
    assert calls == [], f"Git-Aufrufe ohne Abweichung: {calls}"
    monkeypatch.undo()  # Spion und Umgebung zurücksetzen

    # (b) letztes Ergebnis nicht VERIFIED (fälliger Git-Zustand)
    proj = _due_project(tmp_path / "broken", results=("VERIFIED", "BROKEN:x"))
    ad, wfm = inproc(proj)
    state = _read_state(proj)
    calls = _git_spy(monkeypatch)
    assert wfm.next_step(state) == "/60-validate"
    assert calls == [], f"Git-Aufrufe trotz BROKEN: {calls}"


# --- AC-13 -----------------------------------------------------------------------

@pytest.mark.parametrize("phase", ["phase6_implement", "phase6b_adversary", "phase7_validate"])
def test_next_step_nennt_nachpruefung(tmp_path, inproc, phase):
    proj = _due_project(tmp_path, phase=phase)
    _, wfm = inproc(proj)
    step = _recheck_step(wfm)
    assert step.startswith("Auto-Nachprüfung"), step
    assert not re.search(r"(?<![\w.])/\d\d-", step), f"kein Slash-Befehl: {step}"

    state = _read_state(proj)
    assert wfm.next_step(state) == step
    overridden = {**state, "step_override": {"phase": phase, "step": "/50-implement",
                                             "at": "2026-12-16T10:00:00"}}
    assert wfm._valid_step_override(overridden, phase) == "/50-implement"
    assert wfm.next_step(overridden) == step
    assert wfm.next_step({**state, "no_build_reason": "nichts bauen"}) == "/99-reset"


# --- AC-14 -----------------------------------------------------------------------

def _endstate_cli(proj: Path, autonomy: str) -> subprocess.CompletedProcess:
    bindir = proj / "_bin"
    bindir.mkdir(exist_ok=True)
    for tool, target in (("python3", sys.executable), ("git", shutil.which("git"))):
        link = bindir / tool
        if target and not link.exists():
            link.symlink_to(target)
    env = _env(proj, PATH=str(bindir), OPENSPEC_AUTONOMY=autonomy)
    return subprocess.run([sys.executable, str(WORKFLOW_PY), "endstate"], capture_output=True,
                          text=True, env=env, cwd=str(proj), timeout=60)


def _assert_recheck_line(line: str) -> None:
    assert "⏳" in line, line
    assert "Nachprüfung" in line, line
    assert "❗ Du" not in line, line
    assert "/50-implement" not in line, line
    assert "override" not in line.lower(), line


@pytest.mark.parametrize("autonomy", ["manual", "auto"])
def test_endstate_zeigt_nachpruefung_als_laufend(tmp_path, inproc, autonomy):
    proj = _due_project(tmp_path, phase="phase6_implement")
    res = _endstate_cli(proj, autonomy)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "ENDSTATE=waiting" in res.stdout, res.stdout
    footer = next(l for l in res.stdout.splitlines() if l.startswith("FOOTER="))
    _assert_recheck_line(footer)

    _, wfm = inproc(proj)
    note = wfm._status_note_base(_read_state(proj))
    assert note, "Statusvermerk fehlt"
    _assert_recheck_line(note)

    spec = importlib.util.spec_from_file_location("herdr_bridge_1006",
                                                  HOOKS_DIR / "herdr_bridge.py")
    hb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hb)
    rep = hb.build_report(_read_state(proj))
    assert rep["tokens"]["next"] == "auto", rep


# --- AC-15 -----------------------------------------------------------------------

def test_phase8_nur_bei_offener_auslieferung(tmp_path, inproc):
    proj = _due_project(tmp_path, phase="phase8_complete")
    _, wfm = inproc(proj)
    due = _read_state(proj)
    # Vergleichszustand: derselbe Git-Stand, Nachprüfung laut Historie nicht offen
    calm = {**due, "adversary_results": _res("BROKEN:a", "BROKEN:b", "BROKEN:c", "VERIFIED")}

    for status in ("open", "failed"):
        for auto in (False, True):
            state = wfm.end_state({**due, "ship_status": status}, auto_mode=auto)
            assert state["kind"] == "waiting", (status, auto, state)
            _assert_recheck_line(state["line"])

    for extra in ({"ship_status": "running"}, {"ship_status": "done"}, {}):
        got = wfm.end_state({**due, **extra})
        want = wfm.end_state({**calm, **extra})
        assert got == want, (extra, got, want)
        assert "Nachprüfung" not in got["line"], got

    got = wfm.end_state({**due, "ship_status": "open"}, archived=True)
    assert got == wfm.end_state({**calm, "ship_status": "open"}, archived=True), got
    assert "Nachprüfung" not in got["line"], got

    assert wfm.next_step(due) is None
    assert wfm._status_note_base(due) is None


# --- AC-16 -----------------------------------------------------------------------

def test_phase7_zweites_broken_nach_nachpruefung(tmp_path, inproc):
    proj = _project(tmp_path)
    _, wfm = inproc(proj)
    state = _read_state(proj)
    mixed = {**state, "current_phase": "phase7_validate",
             "adversary_results": _res("BROKEN:a", "VERIFIED", "BROKEN:b")}
    assert wfm.next_step(mixed) == wfm.FIX_RECHECK_STEP  # #1081: enge Nachprüfung
    third = {**mixed, "adversary_results": _res("BROKEN:a", "VERIFIED", "BROKEN:b", "BROKEN:c")}
    assert wfm.next_step(third) == wfm.ESCALATION_STEP
    plain = {**state, "current_phase": "phase7_validate",
             "adversary_results": _res("BROKEN:a", "BROKEN:b")}
    assert wfm.next_step(plain) == "/60-validate"


# --- AC-17 -----------------------------------------------------------------------

def test_anleitung_und_generate_aktuell():
    for script in ("sync_skills.py", "sync_cloud_agents.py"):
        res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / script), "--check"],
                             capture_output=True, text=True, cwd=str(REPO_ROOT), timeout=60)
        assert res.returncode == 0, f"{script}: Drift\n{res.stdout}{res.stderr}"

    for rel in ("core/commands/50-implement.md", "skills/50-implement/SKILL.md"):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "Nachprüfung nach neuem Hauptstand" in text, rel
        assert "adversary-dialog-nachpruefung.md" in text, rel
    for rel in ("core/agents/implementation-validator.md",
                ".claude/agents/implementation-validator.md"):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert re.search(r"Nachpr(ü|ue)fung", text), f"{rel}: kein abweichender Dialog-Pfad"
