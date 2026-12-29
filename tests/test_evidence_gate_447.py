"""TDD RED — #447: Evidence-Gate (Simulator-Beleg vor Phase 8, opt-in).
(Die Bash-Schreibsperre auf den Beleg, AC-27 bis AC-29, ist mit #1712 entfernt.)

Spec: docs/specs/feat-447-evidence-gate.md (AC-1 … AC-30). Unit-Ebene ruft
`evidence_gate.check_evidence` in-process in einem Wegwerf-Git-Repo (cwd/CLAUDE_PROJECT_DIR dort,
lru-Caches der Config geleert); Hook-Ebene läuft über die echten Skripte. `xcrun` ist das
Fake-Skript aus tests/fixtures/evidence_447/ vorn im PATH, gesteuert nur über FAKE_XCRUN_*.
Der Beleg entsteht über `format_proof` der unveränderten Kopie von loose-ends `sim_proof.py`.
`evidence_gate` wird erst nach dem Aufbau importiert: ein fehlendes Modul macht den Test rot,
nicht die Sammlung.
"""

import hashlib
import importlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
FIX = REPO_ROOT / "tests" / "fixtures" / "evidence_447"
sys.path.insert(0, str(HOOKS_DIR))

WF = "wf-447"
ART = f"docs/artifacts/{WF}"
PROOF, RUN = f"{ART}/simulator-run.txt", f"{ART}/simulator-run"
MOD_A, MOD_B = "src/module_a.py", "src/module_b.py"  # MOD_A in der Basis, MOD_B neu
VERIFIED = "VERIFIED:Tests PASSED: 5 passed"
ENTRY = "    - verifier: {v}\n      file: {f}\n"
GATE = "evidence_checks:\n  phase8_complete:\n" + ENTRY.format(v="xcresult_proof",
                                                                 f="simulator-run.txt")
COVERAGE_OFF = "adversary_coverage_gate:\n  enabled: false\n"
DIALOG_MSG = "Dialog-Nachweis"  # Kern der #253/#259-Meldung — darf bei Evidence-Gründen fehlen
OVERRIDE_MSG = "Evidence-Gate per override umgangen"
SUMMARY_TEXT = (FIX / "summary.json").read_text()
SUMMARY = json.loads(SUMMARY_TEXT)
_SCRUBBED = {"CLAUDE_TOOL_INPUT", "CLAUDE_TOOL_NAME", "CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT",
             "CLAUDE_CODE_SESSION_ID", "OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK",
             "PYTHONPATH"}


# ------------------------------------------------------------------ Aufbau
def _env(proj=None, **extra) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in _SCRUBBED and not k.startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    if proj is not None:
        env["CLAUDE_PROJECT_DIR"] = str(proj)
    return {**env, **extra}


def _run(script, args, cwd, env=None, stdin=None, check=False):
    io = {"input": stdin} if stdin is not None else {"stdin": subprocess.DEVNULL}
    r = subprocess.run([sys.executable, str(HOOKS_DIR / script), *args], capture_output=True,
                       text=True, cwd=str(cwd), env=env or _env(cwd), timeout=60, **io)
    assert not check or r.returncode == 0, f"{script} {args}: {r.stdout}{r.stderr}"
    return r


def _git(args, cwd) -> str:
    r = subprocess.run(["git", "-c", "user.email=t@t.invalid", "-c", "user.name=Test",
                        "-c", "commit.gpgsign=false", *args], cwd=str(cwd), capture_output=True,
                       text=True, env=_env())
    assert r.returncode == 0, f"git {args}: {r.stderr}"
    return r.stdout.strip()


def _write(root, rel, text=None) -> Path:
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {rel}\nVALUE = 1\n" if text is None else text)
    return path


def _sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _sim_proof():
    spec = importlib.util.spec_from_file_location("sim_proof_447", FIX / "sim_proof.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_proof(root, wf=WF, files=(MOD_A, MOD_B), summary=None, bundle=True, **header) -> Path:
    """Beleg wie `sim_proof.main`: summary.json, run.xcresult, Kopf, Hash-Block (Obermenge MOD_A,
    `head:` ungleich HEAD). `header` überschreibt einzelne Kopfzeilen."""
    sp, rel = _sim_proof(), f"docs/artifacts/{wf}/simulator-run"
    sj = _write(root, f"{rel}/summary.json",
                SUMMARY_TEXT if summary is None else json.dumps(summary, separators=(",", ":")))
    if bundle:
        _write(root, f"{rel}/run.xcresult/Info.plist", "<plist/>\n")
    s = sp.parse_summary(SUMMARY if summary is None else summary, 0)
    hdr = {"erzeugt": "2026-10-22T10:00:00+0200", "befehl": "scripts/sim.sh test-proof",
           "workflow": wf, "head": "0" * 40, "basis": f"{'1' * 40} (merge-base origin/main HEAD)",
           "testklasse": "LooseEndsUITests", "ergebnis": s["ergebnis"],
           "xcodebuild": "** TEST SUCCEEDED **",
           "tests": f"{s['gesamt']} gesamt, {s['bestanden']} bestanden, "
                    f"{s['fehlgeschlagen']} fehlgeschlagen, {s['uebersprungen']} übersprungen",
           "start": f"{s['start']}  ende: {s['ende']}", "geraet": s["geraet"],
           "summary": f"{rel}/summary.json  sha256:{_sha256(sj)}",
           "xcresult": f"{rel}/run.xcresult  (gitignored)", "screenshots": f"{rel}/*.png (1 Stück)",
           **header}
    return _write(root, f"docs/artifacts/{wf}/simulator-run.txt",
                  sp.format_proof(hdr, [(_sha256(Path(root) / p), p) for p in files]))


def _make_dialog(root, cited=(MOD_A, MOD_B)) -> Path:
    refs = "".join(f"  Code reference: {c}:1\n" for c in cited)
    art = _write(root, f"{ART}/adversary-dialog.md", (
        "# Adversary Dialog\n\n## Checkliste\n- [x] AC-1: deckt die Änderung ab — Beweis: Test\n"
        f"{refs}\n## Dialog\n\n### Runde 1\n**Adversary:** A1\n**Implementierer:** B1\n\n"
        "### Runde 2\n**Adversary:** A2\n**Implementierer:** B2\n\nVERDICT: VERIFIED\n"))
    _run("adversary_dialog.py", ["stamp", str(art)], root, check=True)
    _run("adversary_dialog.py", ["validate", str(art)], root, check=True)
    return art


def _project(tmp_path, cfg=GATE, *, git=True, dialog=False, proof=True, phase="phase7_validate",
             wf_type="feature", token=None) -> Path:
    """Wegwerf-Projekt: MOD_A in der Basis, MOD_B neu (Gate-Menge = {MOD_B}); Config unter
    .claude/config.yaml; optional gestempelter Dialog (#253/#259 bestanden) und gültiger Beleg."""
    proj = (tmp_path / "proj").resolve()
    proj.mkdir(parents=True)
    extra = {}
    _write(proj, MOD_A)
    if git:
        _git(["init", "-q", "-b", "main"], proj)
        _write(proj, ".gitignore", ".claude/\n")
        _git(["add", "-A"], proj)
        _git(["commit", "-q", "-m", "init"], proj)
        extra["base_commit"] = _git(["rev-parse", "HEAD"], proj)
    _write(proj, MOD_B)
    _write(proj, ".claude/active_workflow", WF)
    _write(proj, f".claude/workflows/_log/2026-10-22_{WF}.yaml", f"workflow_id: {WF}\n")
    # #444 F004: Phase 8 liest die spec_file fail-closed -> Fixture-Spec existiert;
    # die Freigabe-Gates (ADR, PO-Briefing) gehören nicht zu diesem Test.
    _write(proj, "docs/specs/s.md", "# Spec\n\n## Acceptance Criteria\n\n- **AC-1:** a\n")
    _write(proj, ".claude/config.yaml", (cfg or "")
           + "adr_gate:\n  enabled: false\npo_briefing_gate:\n  enabled: false\n")
    if token:
        _write(proj, ".claude/user_override_token.json", json.dumps({"version": 2, "tokens": {
            token: {"created": datetime.now().isoformat(), "granted_by": "user_prompt"}}}))
    arts = [("test_output", f"{ART}/red.txt", "phase5_tdd_red")]
    if dialog:
        _make_dialog(proj)
        arts.append(("adversary_dialog", f"{ART}/adversary-dialog.md", "phase6b_adversary"))
    data = {"name": WF, "workflow_type": wf_type, "current_phase": phase,
            "context_file": "docs/context.md", "spec_file": "docs/specs/s.md",
            "spec_approved": True, "red_test_done": True, "adversary_verdict": VERIFIED,
            "phase_transitions": [], "phase_log": [], **extra,
            "test_artifacts": [{"type": t, "path": p, "description": "fixture", "phase": ph,
                                "created": "2026-10-22T10:00:00"} for t, p, ph in arts]}
    _write(proj, f".claude/workflows/{WF}.json", json.dumps(data, indent=2))
    if proof:
        _make_proof(proj)
    return proj


def _state(proj) -> dict:
    return json.loads((proj / ".claude" / "workflows" / f"{WF}.json").read_text())


def _xcrun_text(summary=None) -> str:
    """Semantisch gleich, aber bytegleich NIE: umsortiert, eingerückt, anderes finishTime."""
    d = dict(SUMMARY if summary is None else summary)
    d["finishTime"] = float(d.get("finishTime", 0)) + 0.25
    return json.dumps(dict(reversed(list(d.items()))), indent=2)


def _xc_env(tmp_path, summary=None, *, tool=True, **fake) -> dict:
    """PATH mit Fake-`xcrun` (tool=False: PATH ohne jedes xcrun) und FAKE_XCRUN_*-Steuerung."""
    path = [d for d in os.environ.get("PATH", "").split(os.pathsep)
            if d and not (Path(d) / "xcrun").exists()]
    out = {"FAKE_XCRUN_LOG": str(tmp_path / "xcrun.log")}
    # Auf dem Mac liegen xcrun und git beide in /usr/bin: ohne eigene git-Verknüpfung fehlt git im gefilterten PATH.
    gitbin = tmp_path / "gitbin"
    gitbin.mkdir(exist_ok=True)
    real_git = shutil.which("git")
    if real_git and not (gitbin / "git").exists():
        (gitbin / "git").symlink_to(real_git)
    path.append(str(gitbin))
    if tool:
        bindir = tmp_path / "fakebin"
        bindir.mkdir(exist_ok=True)
        shutil.copy(FIX / "xcrun", bindir / "xcrun")
        (bindir / "xcrun").chmod(0o755)
        path.insert(0, str(bindir))
        out["FAKE_XCRUN_OUT"] = str(_write(tmp_path, "xcrun-out.json", _xcrun_text(summary)))
    out.update({f"FAKE_XCRUN_{k.upper()}": str(v) for k, v in fake.items()})
    return {"PATH": os.pathsep.join(path), **out}


def _xcrun_log(tmp_path) -> str:
    log = tmp_path / "xcrun.log"
    return log.read_text() if log.exists() else ""


def _clear_caches():
    import config_loader
    for fn in ("find_project_root", "load_config", "_worktree_secrets_section"):
        getattr(getattr(config_loader, fn, None), "cache_clear", lambda: None)()


@pytest.fixture(autouse=True)
def _cache_hygiene():
    _clear_caches()
    yield
    _clear_caches()


def _inproc(mp, proj, xc=None):
    """Unit-Ebene: Umgebung auf das Wegwerf-Projekt, DANN erst evidence_gate importieren."""
    for key in _SCRUBBED:
        mp.delenv(key, raising=False)
    mp.setenv("CLAUDE_PROJECT_DIR", str(proj))
    mp.chdir(proj)
    for key, val in (xc if xc is not None else _xc_env(proj.parent)).items():
        mp.setenv(key, val)
    _clear_caches()
    return importlib.import_module("evidence_gate")


def _check(mp, proj, data=None, xc=None, **kw):
    eg = _inproc(mp, proj, xc)
    return eg.check_evidence("phase8_complete", data or _state(proj), **kw)


def _wf(proj, *cmd, env=None, tmp_path=None):
    return _run("workflow.py", list(cmd), proj, env or _env(proj, **_xc_env(tmp_path or proj.parent)))


def _rejected_by_evidence(r, needle):
    assert r.returncode != 0, f"Übergang erlaubt: {r.stdout}{r.stderr}"
    assert re.search(needle, r.stderr), f"Grund nennt {needle!r} nicht: {r.stderr}"
    assert DIALOG_MSG not in r.stderr, f"am Dialog-Gate statt am Evidence-Gate: {r.stderr}"


# ------------------------------------------------------------------ AC-1 … AC-8: Config, Menge, Pfad


BROKEN = {"not-list": "  phase8_complete: simulator-run.txt\n",
          "entry-not-object": "  phase8_complete:\n    - xcresult_proof\n",
          "no-verifier": "  phase8_complete:\n    - file: simulator-run.txt\n",
          "no-file": "  phase8_complete:\n    - verifier: xcresult_proof\n",
          "file-slash": "  phase8_complete:\n" + ENTRY.format(v="xcresult_proof", f="sub/x.txt"),
          "file-dotdot": "  phase8_complete:\n" + ENTRY.format(v="xcresult_proof", f="'..'"),
          "file-dotdot-prefix": "  phase8_complete:\n"
                                + ENTRY.format(v="xcresult_proof", f="../simulator-run.txt")}


# ------------------------------------------------------------------ AC-9 … AC-22: Prüfkette


# ------------------------------------------------------------------ AC-23 … AC-26: Wege, Ausweg, Naht


# ------------------------------------------------------------------ AC-30: Template
def test_ac30_config_template_documents_evidence_checks():
    import yaml
    text = (REPO_ROOT / "config.yaml").read_text()
    assert "evidence_checks" in text, "Abschnitt evidence_checks fehlt im Template"
    assert "exempt_paths" in text, "exempt_paths nicht dokumentiert"
    section = (yaml.safe_load(text) or {}).get("evidence_checks") or {}
    assert not section.get("phase8_complete"), f"Default nicht leer: {section}"
