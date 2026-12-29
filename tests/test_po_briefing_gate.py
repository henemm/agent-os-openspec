"""Tests für das PO-Briefing-Gate (unabhängiges Freigabe-Briefing vor Phase 4).

Erzwingt bei der Spec-Freigabe (Phase 3→4), dass ein von einem unabhängigen
Agenten (`po-briefer`) erstelltes Briefing vorliegt, das zur AKTUELLEN Spec
passt. Zwei Einhängepunkte — analog zum ADR-Gate (Issue #63):

  A) workflow.py `_validate_transition` (harter Block beim `phase`-Kommando)
  B) phase_listener.py Approval-Block (Soft-Block: spec_approved bleibt False)

Registrierung: `workflow.py set-briefing <pfad>` schreibt Pfad + SHA-256 der
Spec in den Workflow-State. Ändert sich die Spec danach, passt der Hash nicht
mehr → Block ("Briefing veraltet"), damit niemand ein Briefing zu einer
zwischenzeitlich umgeschriebenen Spec abnickt.

Kill-Switch: config.yaml → po_briefing_gate.enabled: false.
Fast-Track: workflow_type feature-fast → kein Block (Default).

Muster: Subprozess-Runner + Workflow-JSON-Fixture + echte tmp-Dateien,
analog tests/test_adr_gate.py.
"""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

REL_SPEC = "docs/specs/m/spec.md"
REL_BRIEFING = "docs/briefings/po-wf.md"


# --- Fixtures ---------------------------------------------------------------

SPEC_BODY = (
    "# Test Spec\n\n"
    "## Purpose\n\nEin Feature, das etwas tut.\n\n"
    "## Scope\n\n- Eine Datei im Modul.\n\n"
    "## Definition of Done\n\n- Fertig, wenn X sichtbar ist.\n\n"
    "## Acceptance Criteria\n\n"
    "- **AC-1:** Given ein Nutzer / When er klickt / Then passiert etwas Sichtbares.\n\n"
    "## Test Plan\n\n- pytest tests/\n"
)

BRIEFING_COMPLETE = (
    "# PO-Briefing: po-wf\n\n"
    "- **Spec:** docs/specs/m/spec.md\n\n"
    "## Was gebaut wird\n\n"
    "Nutzer können künftig mit einem Klick etwas auslösen, das heute fehlt.\n\n"
    "## Definition of Done\n\n"
    "Fertig ist es, wenn der Klick sichtbar etwas auslöst und das automatisch geprüft wird.\n\n"
    "## Wie geprüft wird\n\n"
    "Ein automatischer Test klickt stellvertretend und prüft das sichtbare Ergebnis.\n\n"
    "## Kritische Anmerkungen\n\n"
    "- Die Spec lässt offen, was bei zweimaligem Klicken passiert.\n"
)

# Abschnitt 'Kritische Anmerkungen' fehlt komplett.
BRIEFING_MISSING_SECTION = (
    "# PO-Briefing: po-wf\n\n"
    "## Was gebaut wird\n\n"
    "Nutzer können künftig mit einem Klick etwas auslösen, das heute fehlt.\n\n"
    "## Definition of Done\n\n"
    "Fertig ist es, wenn der Klick sichtbar etwas auslöst und das geprüft wird.\n\n"
    "## Wie geprüft wird\n\n"
    "Ein automatischer Test klickt stellvertretend und prüft das Ergebnis.\n"
)

# Alle Abschnitte da, aber leer gelassen (Agent hat abgebrochen).
BRIEFING_EMPTY_SECTION = (
    "# PO-Briefing: po-wf\n\n"
    "## Was gebaut wird\n\n"
    "Nutzer können künftig mit einem Klick etwas auslösen, das heute fehlt.\n\n"
    "## Definition of Done\n\n\n"
    "## Wie geprüft wird\n\n"
    "Ein automatischer Test klickt stellvertretend und prüft das Ergebnis.\n\n"
    "## Kritische Anmerkungen\n\n"
    "- Die Spec lässt offen, was bei zweimaligem Klicken passiert.\n"
)

# Alle Abschnitte da, aber mit unausgefülltem Platzhalter.
BRIEFING_PLACEHOLDER = BRIEFING_COMPLETE.replace(
    "Ein automatischer Test klickt stellvertretend und prüft das sichtbare Ergebnis.",
    "[TODO: Tests aus dem Test Plan zusammenfassen]",
)


def _write(tmp_path: Path, rel: str, content: str) -> Path:
    p = tmp_path / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    return p


def _spec_sha(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _env(tmp_path: Path) -> dict:
    return {
        "CLAUDE_PROJECT_DIR": str(tmp_path),
        "OPENSPEC_ACTIVE_WORKFLOW": "po-wf",
    }


def _make_workflow(
    tmp_path: Path,
    phase: str = "phase4_approved",
    *,
    workflow_type: str = "feature",
    spec_approved: bool = True,
    po_briefing: dict | None = None,
) -> Path:
    wf_dir = tmp_path / ".claude" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "_log").mkdir(parents=True, exist_ok=True)
    data = {
        "name": "po-wf",
        "workflow_type": workflow_type,
        "current_phase": phase,
        "context_file": "docs/context.md",
        "spec_file": REL_SPEC,
        "spec_approved": spec_approved,
        "red_test_done": True,
        "phase_transitions": [],
        "phase_log": [],
    }
    if po_briefing is not None:
        data["po_briefing"] = po_briefing
    wf_file = wf_dir / "po-wf.json"
    wf_file.write_text(json.dumps(data))
    return wf_file


def _briefing_entry(spec_content: str = SPEC_BODY, rel: str = REL_BRIEFING) -> dict:
    return {
        "file": rel,
        "spec_sha256": _spec_sha(spec_content),
        "created": "2026-01-01T00:00:00",
    }


def _run_workflow(env: dict, args: list[str], cwd: str) -> subprocess.CompletedProcess:
    full_env = dict(os.environ)
    full_env.update(env)
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "workflow.py"), *args],
        capture_output=True, text=True, env=full_env, cwd=cwd,
    )


def _run_phase(env: dict, target: str, cwd: str) -> subprocess.CompletedProcess:
    return _run_workflow(env, ["phase", target], cwd)


def _run_phase_listener(env: dict, prompt: str, cwd: str) -> subprocess.CompletedProcess:
    full_env = dict(os.environ)
    full_env.update(env)
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "phase_listener.py")],
        input=json.dumps({"prompt": prompt}), capture_output=True, text=True,
        env=full_env, cwd=cwd,
    )


# --- Einhängepunkt A: workflow.py phase-Transition -------------------------


def test_10_fast_track_gate_configurable(tmp_path):
    """Test 10 — Fast Track ist konfigurierbar: skip_fast_track: false → Block."""
    _write(tmp_path, REL_SPEC, SPEC_BODY)
    _make_workflow(tmp_path, workflow_type="feature-fast")
    (tmp_path / "config.yaml").write_text(
        "po_briefing_gate:\n  enabled: true\n  skip_fast_track: false\n"
    )
    result = _run_phase(_env(tmp_path), "phase5_tdd_red", cwd=str(tmp_path))
    assert result.returncode != 0, (
        "Erwartet: Block auch im Fast Track bei skip_fast_track: false.\n"
        f"stdout={result.stdout!r} stderr={result.stderr!r}"
    )


# --- Einhängepunkt B: phase_listener.py Approval-Pfad ----------------------

def test_12_approval_blocked_without_briefing(tmp_path):
    """Test 12 — Soft-Block: 'approved' in phase3_spec ohne Briefing →
    spec_approved bleibt False, Phase bleibt phase3_spec."""
    _write(tmp_path, REL_SPEC, SPEC_BODY)
    wf_file = _make_workflow(tmp_path, phase="phase3_spec", spec_approved=False)
    result = _run_phase_listener(_env(tmp_path), "approved", cwd=str(tmp_path))
    data = json.loads(wf_file.read_text())
    assert data.get("spec_approved") is not True, (
        "Erwartet: spec_approved bleibt False ohne PO-Briefing. "
        f"state={data} stderr={result.stderr!r}"
    )
    assert data.get("current_phase") == "phase3_spec", data
    assert "Briefing" in result.stderr, result.stderr


def test_13_approval_passes_with_briefing(tmp_path):
    """Test 13 — Pass: vollständiges, aktuelles Briefing → Freigabe wirkt."""
    _write(tmp_path, REL_SPEC, SPEC_BODY)
    _write(tmp_path, REL_BRIEFING, BRIEFING_COMPLETE)
    wf_file = _make_workflow(
        tmp_path, phase="phase3_spec", spec_approved=False,
        po_briefing=_briefing_entry(),
    )
    result = _run_phase_listener(_env(tmp_path), "approved", cwd=str(tmp_path))
    data = json.loads(wf_file.read_text())
    assert data.get("spec_approved") is True, (
        f"Erwartet: Freigabe wirkt mit Briefing. state={data} stderr={result.stderr!r}"
    )
    assert data.get("current_phase") == "phase4_approved", data


def test_14_approval_blocked_on_stale_briefing(tmp_path):
    """Test 14 — Soft-Block: Briefing veraltet (Spec danach geändert)."""
    _write(tmp_path, REL_SPEC, SPEC_BODY + "\n## Nachtrag\n\nStillschweigend ergänzt.\n")
    _write(tmp_path, REL_BRIEFING, BRIEFING_COMPLETE)
    wf_file = _make_workflow(
        tmp_path, phase="phase3_spec", spec_approved=False,
        po_briefing=_briefing_entry(SPEC_BODY),
    )
    result = _run_phase_listener(_env(tmp_path), "approved", cwd=str(tmp_path))
    data = json.loads(wf_file.read_text())
    assert data.get("spec_approved") is not True, (
        f"Erwartet: keine Freigabe auf veraltetem Briefing. state={data} "
        f"stderr={result.stderr!r}"
    )
    assert "Briefing" in result.stderr, result.stderr


# --- CLI: workflow.py set-briefing ----------------------------------------


def test_16_set_briefing_rejects_missing_file(tmp_path):
    """Test 16 — CLI: set-briefing auf nicht existierende Datei → Exit != 0,
    State bleibt unverändert (kein Geister-Briefing)."""
    _write(tmp_path, REL_SPEC, SPEC_BODY)
    wf_file = _make_workflow(tmp_path, phase="phase3_spec", spec_approved=False)
    result = _run_workflow(
        _env(tmp_path), ["set-briefing", "docs/briefings/gibtsnicht.md"], cwd=str(tmp_path)
    )
    assert result.returncode != 0, f"stdout={result.stdout!r} stderr={result.stderr!r}"
    assert "po_briefing" not in json.loads(wf_file.read_text())


def test_17_set_briefing_rejects_incomplete_briefing(tmp_path):
    """Test 17 — CLI: set-briefing prüft dieselben Pflicht-Abschnitte wie das Gate
    → der Fehler fällt bei der Registrierung auf, nicht erst bei der Freigabe."""
    _write(tmp_path, REL_SPEC, SPEC_BODY)
    wf_file = _make_workflow(tmp_path, phase="phase3_spec", spec_approved=False)
    _write(tmp_path, REL_BRIEFING, BRIEFING_MISSING_SECTION)
    result = _run_workflow(_env(tmp_path), ["set-briefing", REL_BRIEFING], cwd=str(tmp_path))
    assert result.returncode != 0, f"stdout={result.stdout!r} stderr={result.stderr!r}"
    assert "po_briefing" not in json.loads(wf_file.read_text())


# --- Wortgrenze (knappes Briefing, 3.23.0) ---------------------------------

import workflow as _wf  # noqa: E402  (HOOKS_DIR steht oben in sys.path)


def _long_briefing(extra_words: int) -> str:
    """BRIEFING_COMPLETE plus Freigabe-Frage mit genau `extra_words` Wörtern."""
    return (
        BRIEFING_COMPLETE
        + "\n## Freigabe-Frage\n\n"
        + " ".join(["Wort"] * extra_words)
        + "?\n"
    )


def test_20_word_count_ignores_title_meta_and_bullets():
    """Titel, Meta-Zeilen und Aufzählungszeichen zählen nicht als Wörter."""
    base = _wf.count_briefing_words(BRIEFING_COMPLETE)
    with_meta = BRIEFING_COMPLETE.replace(
        "- **Spec:** docs/specs/m/spec.md\n",
        "- **Spec:** docs/specs/m/spec.md\n- **Issue:** #42 mit vielen Worten hier\n",
    )
    assert _wf.count_briefing_words(with_meta) == base
    expected = sum(
        len([t for t in body.split() if t != "-"])
        for body in (
            "Nutzer können künftig mit einem Klick etwas auslösen, das heute fehlt.",
            "Fertig ist es, wenn der Klick sichtbar etwas auslöst und das automatisch geprüft wird.",
            "Ein automatischer Test klickt stellvertretend und prüft das sichtbare Ergebnis.",
            "- Die Spec lässt offen, was bei zweimaligem Klicken passiert.",
        )
    )
    assert base == expected


def test_21_freigabe_frage_counts_when_present():
    """Die Freigabe-Frage zählt mit; fehlt sie, zählt sie 0 (kein Block)."""
    base = _wf.count_briefing_words(BRIEFING_COMPLETE)
    assert _wf.count_briefing_words(_long_briefing(5)) == base + 5
    assert _wf.check_briefing_content(BRIEFING_COMPLETE) is None


def test_22_default_limit_blocks_too_long_briefing():
    """Default 150: genau an der Grenze ok, ein Wort darüber → klare Blockmeldung."""
    limit = _wf._PO_BRIEFING_MAX_WORDS
    assert limit == 150
    base = _wf.count_briefing_words(BRIEFING_COMPLETE)
    at_limit = _long_briefing(limit - base)
    assert _wf.count_briefing_words(at_limit) == limit
    assert _wf.check_briefing_content(at_limit) is None

    err = _wf.check_briefing_content(_long_briefing(limit - base + 1))
    assert err is not None
    assert "Briefing zu lang (151 Wörter, max 150)" in err
    assert "po-briefer erneut dispatchen" in err


def test_23_explicit_limit_parameter():
    """check_briefing_content(max_words=N) überstimmt den Default."""
    base = _wf.count_briefing_words(BRIEFING_COMPLETE)
    assert _wf.check_briefing_content(BRIEFING_COMPLETE, max_words=base) is None
    assert "zu lang" in _wf.check_briefing_content(BRIEFING_COMPLETE, max_words=base - 1)


def test_24_max_words_config_parsing():
    """po_briefing_max_words: gültige Zahl übernehmen, Unbrauchbares → Default."""
    assert _wf.po_briefing_max_words({"max_words": 80}) == 80
    assert _wf.po_briefing_max_words({"max_words": "90"}) == 90
    for bad in ({}, {"max_words": 0}, {"max_words": -5}, {"max_words": "viel"},
                {"max_words": True}, {"max_words": None}, "kaputt"):
        assert _wf.po_briefing_max_words(bad) == _wf._PO_BRIEFING_MAX_WORDS, bad


def test_26_configured_limit_blocks_approval(tmp_path):
    """Auch der Freigabe-Pfad (phase_listener) respektiert die Wortgrenze."""
    _write(tmp_path, REL_SPEC, SPEC_BODY)
    _write(tmp_path, REL_BRIEFING, BRIEFING_COMPLETE)
    wf_file = _make_workflow(
        tmp_path, phase="phase3_spec", spec_approved=False,
        po_briefing=_briefing_entry(),
    )
    (tmp_path / "config.yaml").write_text("po_briefing_gate:\n  max_words: 20\n")
    result = _run_phase_listener(_env(tmp_path), "approved", cwd=str(tmp_path))
    data = json.loads(wf_file.read_text())
    assert data.get("spec_approved") is not True, data
    assert "Briefing zu lang" in result.stderr, result.stderr


# --- #439: Teil-Hash-Stempel (spec_frozen_sha256) --------------------------

SPEC_BODY_439 = SPEC_BODY + "\n## Known Limitations\n\n- Eine bekannte Grenze.\n"


# --- #1315: Abschnitt "Sichtbare Änderung" -------------------------------

def _with_visible(n_words: int) -> str:
    return BRIEFING_COMPLETE + "\n## Sichtbare Änderung\n\n" + " ".join(["wort"] * n_words) + "\n"


def test_visible_section_optional_and_counted_separately():
    """Ohne den Abschnitt unverändert; mit ihm zählt er nicht zur Gesamtgrenze."""
    assert _wf.check_briefing_content(BRIEFING_COMPLETE) is None
    base = _wf.count_briefing_words(BRIEFING_COMPLETE)
    assert _wf.count_briefing_words(_with_visible(100)) == base
    assert _wf.check_briefing_content(_with_visible(130)) is None


def test_visible_section_own_limit():
    err = _wf.check_briefing_content(_with_visible(131))
    assert err is not None and "Sichtbare Änderung" in err and "131" in err


def test_decision_structure_present_in_leitstand():
    """Der Leitstand trägt den Entscheidungsaufbau Heute / Danach / wegfällt."""
    text = (REPO_ROOT / "core/agents/leitstand.md").read_text()
    assert "Heute" in text and "Danach" in text and "wegfällt" in text


def test_visible_section_ae_spelling_also_limited():
    text = BRIEFING_COMPLETE + "\n## Sichtbare Aenderung\n\n" + " ".join(["wort"] * 131) + "\n"
    assert "zu lang" in _wf.check_briefing_content(text)
