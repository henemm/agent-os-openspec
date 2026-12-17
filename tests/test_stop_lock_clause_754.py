"""Stop-Lock greift nur, wenn die Nachricht selbst ein Halt ist (Issue #754).

Spec: docs/specs/fix-754-stop-wort-fehlalarm.md (AC-1..AC-12, AC-14, AC-15).
Verhalten über den echten Hook core/hooks/phase_listener.py als Subprozess,
geprüft werden .claude/stop_lock.json und die systemMessage auf stdout.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
CONFIG_YAML = REPO_ROOT / "config.yaml"

sys.path.insert(0, str(HOOKS_DIR))
import phase_listener as pl  # noqa: E402

UNSAFE_WARNING = "Freigaben und Phasenwechsel bleiben aus"
INCIDENT = "Bitte prüfe, ob der Dienst nach dem stop wieder läuft"


# --------------------------------------------------------------------------
# Helfer
# --------------------------------------------------------------------------

def _project(tmp_path: Path, *, locked: "bool | None" = None,
             config: "str | None" = None, repo_config: bool = False) -> Path:
    (tmp_path / ".git").mkdir(exist_ok=True)
    if repo_config:
        (tmp_path / "config.yaml").write_text(CONFIG_YAML.read_text())
    if config is not None:
        (tmp_path / "openspec.yaml").write_text(config)
    if locked is not None:
        (tmp_path / ".claude").mkdir(exist_ok=True)
        (tmp_path / ".claude" / "stop_lock.json").write_text(
            json.dumps({"enabled": locked}))
    return tmp_path


def _send(project: Path, prompt: str, workflow: str = "") -> str:
    """Hook ausführen; liefert die systemMessage ('' wenn keine)."""
    env = dict(os.environ)
    env.pop("OPENSPEC_FRAMEWORK", None)
    env["CLAUDE_PROJECT_DIR"] = str(project)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = workflow
    res = subprocess.run(
        [sys.executable, str(HOOKS_DIR / "phase_listener.py")],
        input=json.dumps({"prompt": prompt}), capture_output=True, text=True,
        env=env, cwd=str(project),
    )
    # Ein Absturz darf nie als "Lock nicht gesetzt" durchgehen.
    assert res.returncode == 0, res.stderr
    assert "Traceback" not in res.stderr, res.stderr
    try:
        return json.loads(res.stdout).get("systemMessage", "")
    except (ValueError, AttributeError):
        return ""


def _locked(project: Path) -> bool:
    lock = project / ".claude" / "stop_lock.json"
    if not lock.exists():
        return False
    return json.loads(lock.read_text()).get("enabled") is True


# --------------------------------------------------------------------------
# AC-1 .. AC-6: Sperren
# --------------------------------------------------------------------------

@pytest.mark.parametrize("prompt", [
    "stop",
    "Stopp!",
    "anhalten",
    "bitte stopp",
    "Nein, stopp!",
    "stopp den Lauf",
    "stopp jetzt bitte sofort",
    "Mach bitte erst den Bericht fertig, dann stopp.",
])
def test_ac1_halt_message_sets_lock(tmp_path, prompt):
    project = _project(tmp_path)
    _send(project, prompt)
    assert _locked(project) is True


def test_ac2_incident_sentence_does_not_lock(tmp_path):
    project = _project(tmp_path)
    _send(project, INCIDENT)
    assert _locked(project) is False


@pytest.mark.parametrize("prompt", [
    "stop der Dienst läuft",
    "Der Test ist rot, stop hook prüfen",
    "Mach bitte erst den Bericht fertig und danach stop.",
])
def test_ac3_word_budget_and_mid_sentence_mention_do_not_lock(tmp_path, prompt):
    project = _project(tmp_path)
    _send(project, prompt)
    assert _locked(project) is False


@pytest.mark.parametrize("prompt", [
    "nicht stoppen",
    "stopp nicht",
    "Bitte nicht anhalten",
])
def test_ac4_negated_stop_does_not_lock(tmp_path, prompt):
    project = _project(tmp_path)
    _send(project, prompt)
    assert _locked(project) is False


@pytest.mark.parametrize("prompt", [
    'Schau dir das an\n<pasted_content id="1">\nstop\n</pasted_content>',
    "Der Log:\n```\nstop\n```",
    "Er schrieb\n> stop",
    'Der Knopf heißt: "Stop"',
    "Schau dir den Knopf an. (Stop)",
], ids=["pasted_content", "codeblock", "quote_line", "quotes", "parentheses"])
def test_ac5_stop_in_carried_text_does_not_lock(tmp_path, prompt):
    project = _project(tmp_path)
    _send(project, prompt)
    assert _locked(project) is False


@pytest.mark.parametrize("prompt, expected", [
    ("Hallo\nstop\nDanke für die Hilfe", False),
    ("Der Lauf geht schief.\nHier mehr dazu.\nstopp\n\n", True),
], ids=["middle_line", "last_line"])
def test_ac6_only_first_and_last_line_count(tmp_path, prompt, expected):
    project = _project(tmp_path)
    _send(project, prompt)
    assert _locked(project) is expected


# --------------------------------------------------------------------------
# AC-7 .. AC-9: Aufheben und Vorrang
# --------------------------------------------------------------------------

@pytest.mark.parametrize("prompt, repo_config", [
    ("weiter", False),
    ("ja, weiter", False),
    ("bitte mach weiter", False),
    ("fortfahren", True),
])
def test_ac7_resume_message_lifts_lock(tmp_path, prompt, repo_config):
    project = _project(tmp_path, locked=True, repo_config=repo_config)
    _send(project, prompt)
    assert _locked(project) is False


@pytest.mark.parametrize("prompt", [
    "weiter oben steht es",
    "Der Dienst läuft so nicht weiter",
    "nicht weiter",
    "Hier der Bericht\nweiter",
])
def test_ac8_incidental_resume_word_keeps_lock(tmp_path, prompt):
    project = _project(tmp_path, locked=True)
    _send(project, prompt)
    assert _locked(project) is True


@pytest.mark.parametrize("locked", [None, True], ids=["unlocked", "locked"])
@pytest.mark.parametrize("prompt", [
    "weiter\nstopp",
    "weiter, stopp!",
    "stop, der Dienst läuft so nicht weiter",
])
def test_ac9_halt_wins_over_resume(tmp_path, prompt, locked):
    project = _project(tmp_path, locked=locked)
    _send(project, prompt)
    assert _locked(project) is True


# --------------------------------------------------------------------------
# AC-10 .. AC-12: Hinweis, konfigurierte Phrasen, unsicherer State
# --------------------------------------------------------------------------

def test_ac10_discarded_stop_word_is_reported(tmp_path):
    project = _project(tmp_path)

    note = _send(project, "Bitte prüfe den stop hook").lower()
    assert _locked(project) is False
    assert "stop" in note
    assert "erkannt" in note
    assert "nicht als halt" in note

    assert "nicht als halt" not in _send(project, "Bitte prüfe den Hook").lower()
    assert "nicht als halt" not in _send(project, "stop").lower()


@pytest.mark.parametrize("prompt, expected", [
    ("Der Zug musste kurz anhalten", False),
    ("das ist halt so", False),
    ("anhalten!", True),
    ("bitte", True),
])
def test_ac11_configured_phrases_follow_same_rule(tmp_path, prompt, expected):
    project = _project(
        tmp_path,
        config="stop_lock:\n  stop_keywords: [stop, anhalten, halt, bitte]\n")
    _send(project, prompt)
    assert _locked(project) is expected


def test_ac12_unsafe_state_uses_same_rule(tmp_path):
    project = _project(tmp_path)
    state_dir = project / ".claude" / "workflows"
    state_dir.mkdir(parents=True)
    target = project / "state-target.json"
    target.write_text(json.dumps({"name": "wf-754",
                                  "current_phase": "phase3_spec"}))
    (state_dir / "wf-754.json").symlink_to(target)

    for prompt, expected in ((INCIDENT, False), ("stop", True), ("weiter", False)):
        note = _send(project, prompt, workflow="wf-754")
        assert UNSAFE_WARNING in note, "_finish_unsafe() wurde nicht ausgelöst"
        assert _locked(project) is expected, prompt


# --------------------------------------------------------------------------
# AC-14 / AC-15: Config, Doku, sichtbare Sperre
# --------------------------------------------------------------------------

def test_ac14_config_and_docs_match_code():
    resume = yaml.safe_load(CONFIG_YAML.read_text())["stop_lock"]["resume_keywords"]
    assert "fortfahren" in pl.CONTINUE_PHRASES
    assert set(pl.CONTINUE_PHRASES) <= set(resume)

    # 'halt' als zitiertes Stichwort (deutsches "halt" im Fließtext zählt nicht).
    keyword = re.compile(r"""["'`]halt["'`]|/halt\b|\bhalt/""", re.IGNORECASE)
    for name in ("docs/architektur.md", "docs/WORKFLOW_GUIDE.md"):
        hits = [line for line in (REPO_ROOT / name).read_text().splitlines()
                if keyword.search(line)]
        assert not hits, f"{name} nennt 'halt' als Stop-Wort: {hits}"


@pytest.mark.parametrize("config, resume", [
    (None, "weiter"),
    ("stop_lock:\n  resume_keywords: [losgehts, weiter]\n", "losgehts"),
], ids=["default", "configured"])
def test_ac15_set_lock_is_visible(tmp_path, config, resume):
    project = _project(tmp_path, config=config)
    note = _send(project, "stopp").lower()
    assert _locked(project) is True
    assert "stopp" in note
    assert resume in note


# --------------------------------------------------------------------------
# Gegenprüfung F001..F004
# --------------------------------------------------------------------------

@pytest.mark.parametrize("prompt", [
    "Der Knopf heißt: «Stop»",
    "Der Knopf heißt: »Stop«",
    "Der Knopf heißt: ‚Stop‘",
    "Der Knopf heißt: ‘Stop’",
    'Der Knopf heißt: „Stop"',
], ids=["guillemets", "guillemets_rev", "low_single", "single_curly", "low_ascii"])
def test_f001_more_quote_styles_do_not_lock(tmp_path, prompt):
    project = _project(tmp_path)
    _send(project, prompt)
    assert _locked(project) is False


def test_f001_apostrophe_in_word_is_no_quote(tmp_path):
    project = _project(tmp_path)
    _send(project, "Ich geh’s an, stopp")
    assert _locked(project) is True


@pytest.mark.parametrize("prompt", ["/stop", "!stop", "🛑", "nichts mehr", "bitte /stop"])
def test_f002_configured_phrases_with_signs_or_negation_lock(tmp_path, prompt):
    project = _project(
        tmp_path,
        config='stop_lock:\n  stop_keywords: ["/stop", "!stop", "🛑", "nichts mehr"]\n')
    _send(project, prompt)
    assert _locked(project) is True


@pytest.mark.parametrize("message", [
    "a" + ".!" * 50000 + "b",
    "“" * 100000,
    "„" * 100000,
    "«" * 100000,
    "(" * 100000,
    "/" * 100000,
    "ja " * 33334,
    "stop " + "„x" * 50000,
], ids=["punct_run", "open_curly", "open_low", "open_guillemet", "open_paren",
        "slashes", "fillers", "stop_then_open_low"])
def test_f003_long_messages_stay_linear(message):
    import time
    start = time.monotonic()
    pl._halt_phrase(message, pl.STOP_PHRASES, pl.CONTINUE_PHRASES)
    pl._resume_phrase(message, pl.STOP_PHRASES, pl.CONTINUE_PHRASES)
    assert time.monotonic() - start < 3.0


@pytest.mark.parametrize("locked", [None, True], ids=["unlocked", "locked"])
@pytest.mark.parametrize("prompt", ["weiter — stopp!", "weiter – stopp!"])
def test_f004_dashes_split_clauses(tmp_path, prompt, locked):
    project = _project(tmp_path, locked=locked)
    _send(project, prompt)
    assert _locked(project) is True


@pytest.mark.parametrize("prompt, expected", [
    ("(siehe func()) stopp", True),
    ("(Ticket (alt)) stopp!", True),
    ("(a (b) c). Stopp!", True),
    (":) stopp", True),
    ("Schau mal (offen stopp", False),
], ids=["nested_call", "nested_double", "nested_then_sentence", "smiley", "unclosed"])
def test_f006_nested_parentheses_keep_rest_of_line(tmp_path, prompt, expected):
    project = _project(tmp_path)
    _send(project, prompt)
    assert _locked(project) is expected


def test_f006_lone_closing_parenthesis_swallows_nothing():
    assert pl._own_lines("a) stopp") == ["a) stopp"]
    assert pl._own_lines("x (y) z) stopp")[0].endswith("z) stopp")


@pytest.mark.parametrize("message", [
    "(" * 50000 + ")" * 50000,
    "()" * 50000,
    ")" * 100000,
    "(a" * 50000,
], ids=["deep", "pairs", "closers", "open_words"])
def test_f006_parentheses_stay_linear(message):
    import time
    start = time.monotonic()
    pl._halt_phrase(message, pl.STOP_PHRASES, pl.CONTINUE_PHRASES)
    assert time.monotonic() - start < 3.0
