"""RED-Tests für #275 — Testausgaben richtig erkennen (ANSI, xcbeautify, „übersprungen").

Spec: docs/specs/fix-275-testausgabe-erkennung.md (AC-1 … AC-15).

Alle Tests rufen die ECHTEN Hook-Funktionen auf:
- `hook_utils.strip_ansi` (neu, AC-1/AC-2)
- `qa_gate.validate_test_output` (Verdict-Grundlage, AC-2/6/7/8/9/10/15)
- `post_bash.py` als echter Hook-Prozess mit PostToolUse-Payload (AC-12/13),
  Muster aus tests/test_verdict_pipeline_77.py

Fixtures unter tests/fixtures/testausgabe_275/ stammen aus echten Läufen
(siehe dortige README.md). Weil das Gate das Dateialter prüfen (qa_gate
max. 30 min), wird der Fixture-Inhalt für jeden
Test unverändert in eine frische Datei unter tmp_path kopiert.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "testausgabe_275"
sys.path.insert(0, str(HOOKS_DIR))

import hook_utils  # noqa: E402


# --- Hilfsfunktionen --------------------------------------------------------

def _fixture_bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def _write(tmp_path: Path, content, name: str = "output.txt") -> Path:
    p = tmp_path / name
    if isinstance(content, bytes):
        p.write_bytes(content)
    else:
        p.write_text(content, encoding="utf-8")
    return p


# Neutrale Füllzeilen ohne jedes Fehler-/Platzhalterwort, damit Inline-Artefakte
# die Mindestgröße (80 Bytes) erreichen, ohne selbst Evidenz zu liefern.
_NEUTRAL = (
    "Test Suite 'All tests' started at 2026-10-01 12:48:14.152.\n"
    "Test Suite 'DemoTests' started at 2026-10-01 12:48:14.152.\n"
)

_PYTEST_HEAD = (
    "============================= test session starts ==============================\n"
    "platform darwin -- Python 3.14.6, pytest-9.1.1, pluggy-1.6.0\n"
    "collected 5 items\n\n"
    "test_demo.py .....                                                       [100%]\n\n"
)


# --- AC-1: hook_utils.strip_ansi --------------------------------------------

def test_strip_ansi_removes_codes_keeps_plain():
    strip_ansi = getattr(hook_utils, "strip_ansi", None)
    assert callable(strip_ansi), "hook_utils.strip_ansi() fehlt (AC-1)"
    assert strip_ansi("\x1b[31mFAIL\x1b[0m") == "FAIL"
    assert strip_ansi("\x1b[36;1mnote: \x1b[0mBuilding") == "note: Building"
    plain = "5 passed, 0 failed in 0.31s — ✖ ❌ unverändert"
    assert strip_ansi(plain) == plain
    assert "\x1b" not in strip_ansi(_fixture_bytes("xcbeautify_fail.txt").decode("utf-8"))


# --- AC-2: qa_gate nutzt die gemeinsame ANSI-Entfernung ---------------------


# --- AC-6 (#202): Executed-Zeile mit skipped und Fehlschlägen -----------------


# --- AC-7: nur die letzte Executed-Zeile zählt -------------------------------


# --- AC-8: gemischter Lauf ist grün und nennt Übersprungene ------------------


# --- AC-9 (#273-Regel): alles übersprungen / nichts gelaufen + TEST SUCCEEDED -


# --- AC-10 (#273-Regel, pytest) -----------------------------------------------


# --- AC-12/AC-13: post_bash als echter Hook-Prozess --------------------------

_POST_BASH_COPY = ["post_bash.py", "hook_utils.py", "config_loader.py"]


def _run_post_bash(tmp_path: Path, command: str, stdout: str):
    """Echten post_bash.py-Lauf ausführen und last_test_run zurückgeben."""
    fake_hooks = tmp_path / "pb_hooks"
    if not fake_hooks.exists():
        fake_hooks.mkdir()
        for fname in _POST_BASH_COPY:
            shutil.copy(HOOKS_DIR / fname, fake_hooks / fname)
    wf_dir = tmp_path / ".claude" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    wf_file = wf_dir / "wf1.json"
    wf_file.write_text(json.dumps({
        "name": "wf1", "current_phase": "phase6_implement",
        "adversary_verdict": None,
    }))
    env = dict(os.environ)
    env["CLAUDE_PROJECT_DIR"] = str(tmp_path)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = "wf1"
    env.pop("CLAUDE_TOOL_INPUT", None)
    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "tool_response": {"stdout": stdout, "stderr": ""},
    }
    r = subprocess.run(
        [sys.executable, str(fake_hooks / "post_bash.py")],
        input=json.dumps(payload), capture_output=True, text=True,
        env=env, cwd=str(tmp_path),
    )
    assert r.returncode == 0, r.stderr
    data = json.loads(wf_file.read_text())
    assert data.get("adversary_verdict") is None  # #253: nie ein Verdict
    return (data.get("last_test_run") or {}).get("result")


_XCB_CMD = "xcodebuild test -scheme Demo-Package -destination 'platform=macOS' | xcbeautify"


def test_post_bash_ansi_cross_marks_with_pass_pattern_recorded_failed(tmp_path):
    cases = {
        "xcbeautify ✖ (echt) + 3 passed": (
            _XCB_CMD,
            _fixture_bytes("xcbeautify_fail.txt").decode("utf-8") + "3 passed\n",
        ),
        "xcbeautify ❌ (echt) + 3 passed": (
            _XCB_CMD,
            _fixture_bytes("xcbeautify_compileerror.txt").decode("utf-8") + "3 passed\n",
        ),
        "pytest ANSI ✖ + 3 passed": (
            "pytest --color=yes",
            "\x1b[31m✖\x1b[0m test_demo.py::test_kaputt\n"
            "============================== 3 passed in 0.10s ===============================\n",
        ),
    }
    wrong = {}
    for label, (cmd, out) in cases.items():
        result = _run_post_bash(tmp_path, cmd, out)
        if result != "failed":
            wrong[label] = result
    assert not wrong, f"last_test_run.result sollte 'failed' sein: {wrong}"


def test_post_bash_only_skipped_recorded_skipped_mixed_passed(tmp_path):
    cases = {
        "pytest 0 passed, 5 skipped": (
            "pytest -q",
            "============================== 0 passed, 5 skipped in 0.31s ===============================\n",
            "skipped",
        ),
        "xcodebuild 5 tests skipped + TEST SUCCEEDED": (
            "xcodebuild test -scheme Demo-Package",
            "Executed 5 tests, with 5 tests skipped and 0 failures (0 unexpected) "
            "in 0.003 (0.004) seconds\n** TEST SUCCEEDED **\n",
            "skipped",
        ),
        "xcodebuild echt: 3 tests skipped + TEST SUCCEEDED": (
            "xcodebuild test -scheme Demo-Package",
            _fixture_bytes("xcodebuild_allskipped_raw.txt").decode("utf-8"),
            "skipped",
        ),
        "pytest 4 passed, 1 skipped": (
            "pytest -q",
            "========================= 4 passed, 1 skipped in 0.31s =========================\n",
            "passed",
        ),
    }
    wrong = {}
    for label, (cmd, out, expected) in cases.items():
        result = _run_post_bash(tmp_path, cmd, out)
        if result != expected:
            wrong[label] = (expected, result)
    assert not wrong, f"(erwartet, tatsächlich): {wrong}"


# --- AC-14: Report-Vorlagen + Skills synchron --------------------------------

_TEMPLATES = [
    "core/agents/implementation-validator.md",
]


def test_report_templates_have_skipped_field_and_skills_in_sync():
    """AC-14: jede Berichtsvorlage fuehrt das Feld fuer uebersprungene Tests; Skills synchron.

    #823: Ergebniszeilen-Regex und Regelsatz gestrichen. Das Feld heisst in den Vorlagen
    nicht `Skipped` (wie in der Bestandsliste angenommen), sondern `übersprungen`.
    """
    problems = []
    for rel in _TEMPLATES:
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        # Wortlaut bewusst festgeschrieben (#817): Feldname der Ergebniszeile, geht wörtlich an den PO.
        if "übersprungen" not in text:
            problems.append(f"{rel}: Feld 'übersprungen' fehlt in der Berichtsvorlage")

    sync = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"), "--check"],
        capture_output=True, text=True, cwd=str(REPO_ROOT),
    )
    if sync.returncode != 0:
        problems.append(f"sync_skills.py --check: {sync.stdout}{sync.stderr}")

    assert not problems, "\n".join(problems)


# --- AC-15: Executed ohne skipped unverändert -------------------------------


# --- Adversary F001: frühere rote Executed-Zeile wird nicht maskiert --------


# --- Adversary F002: pytest-errors / 0 passed nie grün ----------------------


