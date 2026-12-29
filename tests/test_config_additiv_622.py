"""edit_gate: Anzeige-Abschnitte der wirksamen Config ohne Override aendern;
Planungshinweis fuer autarke Auftraege — Issue #622.

Spec: docs/specs/feat-622-config-additiv.md (AC-1 bis AC-9 + Unit-Test fuer
`config_loader.display_only_change`).

Muster wie #473 (tests/test_config_edit_schutz_473.py): `core/hooks/edit_gate.py`
bzw. `bash_gate.py` DIESES Arbeitsbaums laeuft als echter Subprozess gegen eine
Wegwerf-Sandbox in tmp_path (PreToolUse-JSON auf stdin). Abweichungen werden je
Test gesammelt, nicht beim ersten Fehler abgebrochen.

Wirksame Config im Sandbox-Projekt ist eine Root-`config.yaml` mit Plugin-Block
(`adversary_coverage_gate`, `qa_gate`), so wie #473 sie anlegt.

Festgelegte Schnittstelle:
  config_loader.DISPLAY_ONLY_CONFIG_KEYS == ("next_suggestion", "time_estimate")
  config_loader.display_only_change(old_text: str, new_text: str) -> bool

Importfehler des neuen Helfers sind Test-FAIL, kein Collection-Fehler: der
Import passiert erst im Testkoerper.
"""

import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_bash_gate_state_integrity_410 import (  # noqa: E402
    OVERRIDE_HINT, PLUGIN_CONFIG, _expect, _sandbox_ohne_workflow,
)
from test_config_edit_schutz_473 import (  # noqa: E402
    APP_CONFIG, CONFIG_MSG, HOOKS_DIR, REPO_ROOT, _check, _edit, _fail, _multi, _proj, _token, _write,
)

# --------------------------------------------------------------------- #
# Config-Fassungen
# --------------------------------------------------------------------- #

GATES = (
    "# Plugin-Config (Test #622)\n"
    "adversary_coverage_gate:\n"
    "  enabled: true\n"
    "qa_gate:\n"
    "  enabled: true\n"
)
NEXT_BLOCK = (
    "next_suggestion:\n"
    "  enabled: true\n"
    "  timeout_s: 8\n"
)
TIME_BLOCK = (
    "time_estimate:\n"
    "  enabled: true\n"
    "  min_samples: 3\n"
    "  quantiles: [0.25, 0.75]\n"
)
BASE = GATES                                   # ohne Anzeige-Abschnitte
FULL = GATES + NEXT_BLOCK + TIME_BLOCK          # mit beiden Anzeige-Abschnitten


def _cl():
    """Import erst im Test: Fehler = FAIL, nicht Collection-Error."""
    try:
        sys.path.insert(0, str(HOOKS_DIR))
        import config_loader
        return config_loader
    except Exception as exc:  # pragma: no cover
        pytest.fail(f"config_loader nicht importierbar: {exc!r}")


def _doc(cl):
    fn = getattr(cl, "display_only_change", None)
    if fn is None:
        pytest.fail("config_loader.display_only_change fehlt (Spec #622)")
    return fn


# --------------------------------------------------------------------- #
# Unit: config_loader.display_only_change / DISPLAY_ONLY_CONFIG_KEYS
# --------------------------------------------------------------------- #

def test_display_only_change_pur_und_fail_closed():
    """Unit: `display_only_change` ist pur und gibt bei jedem Fehler False zurueck.

    True: gleiche Fassung (keine Aenderung zaehlt als „nur Anzeige“), nur
    Kommentare/Formatierung anders, Anzeige-Abschnitt hinzu/geaendert/entfernt.
    False: Gate-Wert geaendert, Gate-Abschnitt entfernt, neuer Nicht-Anzeige-
    Schluessel, doppelter Schluessel (top-level und verschachtelt), unlesbares
    YAML, Nicht-Mapping, None/Nicht-String. Wirft nie.
    """
    cl = _cl()
    keys = getattr(cl, "DISPLAY_ONLY_CONFIG_KEYS", None)
    assert keys == ("next_suggestion", "time_estimate"), \
        f"DISPLAY_ONLY_CONFIG_KEYS = {keys!r}"
    assert isinstance(keys, tuple), f"DISPLAY_ONLY_CONFIG_KEYS kein Tupel: {type(keys)}"
    doc = _doc(cl)

    true_cases = {
        "gleiche Fassung": (FULL, FULL),
        "nur Kommentar/Formatierung": (
            FULL, "# anderer Kommentar\n" + FULL.replace("enabled: true\n", "enabled: true   # x\n")),
        "Flow-Stil statt Block-Stil": (
            BASE, "adversary_coverage_gate: {enabled: true}\nqa_gate: {enabled: true}\n"),
        "time_estimate hinzu": (BASE, BASE + TIME_BLOCK),
        "next_suggestion hinzu": (BASE, BASE + NEXT_BLOCK),
        "beide hinzu": (BASE, FULL),
        "time_estimate geaendert": (FULL, FULL.replace("min_samples: 3", "min_samples: 7")),
        "next_suggestion geaendert": (FULL, FULL.replace("timeout_s: 8", "timeout_s: 12")),
        "time_estimate entfernt": (FULL, GATES + NEXT_BLOCK),
        "beide entfernt": (FULL, BASE),
        "Anzeige-Abschnitt auf null": (FULL, GATES + NEXT_BLOCK + "time_estimate:\n"),
    }
    false_cases = {
        "Gate-Wert geaendert": (
            FULL, FULL.replace("adversary_coverage_gate:\n  enabled: true",
                               "adversary_coverage_gate:\n  enabled: false")),
        "Gate-Wert + Anzeige geaendert": (
            FULL, FULL.replace("qa_gate:\n  enabled: true", "qa_gate:\n  enabled: false")
                      .replace("min_samples: 3", "min_samples: 4")),
        "Gate-Abschnitt entfernt": (
            FULL, "qa_gate:\n  enabled: true\n" + NEXT_BLOCK + TIME_BLOCK),
        "neuer Gate-Abschnitt": (
            "qa_gate:\n  enabled: true\n",
            "qa_gate:\n  enabled: true\nadversary_coverage_gate: {enabled: false}\n"),
        "neuer fremder Schluessel": (BASE, BASE + "foo: 1\n" + TIME_BLOCK),
        "Typ eines Gate-Werts geaendert": (
            BASE, BASE.replace("qa_gate:\n  enabled: true", 'qa_gate:\n  enabled: "true"')),
        "doppelter Gate-Schluessel (letzter gleich)": (
            BASE, "qa_gate:\n  enabled: false\n" + BASE + TIME_BLOCK),
        "doppelter Anzeige-Schluessel": (BASE, BASE + TIME_BLOCK + TIME_BLOCK),
        "doppelter verschachtelter Schluessel": (
            BASE, BASE + "time_estimate:\n  enabled: true\n  enabled: false\n"),
        "doppelter Schluessel in alter Fassung": (
            BASE + "qa_gate:\n  enabled: true\n", BASE + "qa_gate:\n  enabled: true\n" + TIME_BLOCK),
        "neue Fassung unlesbar": (BASE, BASE + "time_estimate: [unclosed\n"),
        "alte Fassung unlesbar": ("qa_gate: [x\n", BASE),
        "neue Fassung Liste": (BASE, "- qa_gate\n- time_estimate\n"),
        "neue Fassung Skalar": (BASE, "nur ein text\n"),
        "neue Fassung leer": (BASE, ""),
        "alte Fassung leer": ("", TIME_BLOCK),
        "Tab-Einrueckung (YAML-Fehler)": (BASE, BASE + "time_estimate:\n\tenabled: true\n"),
    }
    weird = [(None, FULL), (FULL, None), (None, None), (1, FULL), (FULL, b"x: 1\n"),
             (FULL, ["x"])]

    wrong = []
    for label, (old, new) in true_cases.items():
        try:
            got = doc(old, new)
        except Exception as exc:
            wrong.append(f"  {label}: wirft {exc!r} (soll True)")
            continue
        if got is not True:
            wrong.append(f"  {label}: {got!r} (soll True)")
    for label, (old, new) in false_cases.items():
        try:
            got = doc(old, new)
        except Exception as exc:
            wrong.append(f"  {label}: wirft {exc!r} (soll False)")
            continue
        if got is not False:
            wrong.append(f"  {label}: {got!r} (soll False)")
    for old, new in weird:
        try:
            got = doc(old, new)
        except Exception as exc:
            wrong.append(f"  ({old!r}, {new!r}): wirft {exc!r} (soll False)")
            continue
        if got is not False:
            wrong.append(f"  ({old!r}, {new!r}): {got!r} (soll False)")
    # pur: Eingaben bleiben unveraendert, gleiche Eingabe -> gleiches Ergebnis
    a, b = BASE, BASE + TIME_BLOCK
    if doc(a, b) != doc(a, b) or a != BASE or b != BASE + TIME_BLOCK:
        wrong.append("  nicht deterministisch/pur")
    _fail("Unit display_only_change", wrong)


# --------------------------------------------------------------------- #
# AC-1
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-2
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-3
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-4
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-5
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-6
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-7
# --------------------------------------------------------------------- #

def test_bash_schreibzugriff_bleibt_blockiert(tmp_path):
    """AC-7: Bash-Schreibumleitung, die nur einen Anzeige-Abschnitt anhaengt,
    blockt `bash_gate.py` weiterhin ohne Token (Inhalt nicht pruefbar)."""
    wrong = []
    a = _sandbox_ohne_workflow(tmp_path / "a")
    (a / "config.yaml").write_text(BASE)
    wrong += _expect([
        "printf 'time_estimate:\\n  enabled: true\\n' >> config.yaml",
        "echo 'next_suggestion: {enabled: true}' >> config.yaml",
    ], a, 2, OVERRIDE_HINT)
    b = _sandbox_ohne_workflow(tmp_path / "b")
    (b / "openspec.yaml").write_text(BASE)
    wrong += _expect(["echo 'time_estimate: {enabled: true}' >> openspec.yaml"],
                     b, 2, OVERRIDE_HINT)
    _fail("AC-7", wrong)


# --------------------------------------------------------------------- #
# AC-8
# --------------------------------------------------------------------- #


# --------------------------------------------------------------------- #
# AC-9
# --------------------------------------------------------------------- #

PLAN_FILES = (
    "core/commands/00-intake.md",
    "core/commands/30-write-spec.md",
    "skills/00-intake/SKILL.md",
    "skills/30-write-spec/SKILL.md",
)
# Alle Begriffe muessen (case-insensitive) in EINEM Absatz stehen.
PLAN_TERMS = ("autark", "override", "gate-config", "next_suggestion", "time_estimate")


def _paragraphs(text: str) -> list:
    """Absatz = Block zwischen Leerzeilen (Zeilen nur aus Leerraum zaehlen leer)."""
    return [p for p in re.split(r"\n[ \t]*\n", text) if p.strip()]


def test_planungshinweis_in_befehlstexten_und_skills_ohne_drift():
    """AC-9: Planungshinweis fuer autarke Auftraege in 00-intake und 30-write-spec
    (Quelle `core/commands/` und Generat `skills/`), `sync_skills.py --check` Exit 0.

    Pruefregel: In jeder der vier Dateien gibt es mindestens EINEN Absatz (Block
    zwischen Leerzeilen), der alle Begriffe aus PLAN_TERMS enthaelt, ohne
    Gross-/Kleinschreibung: „autark“ (auch „autarken“/„autarker“), „override“,
    „Gate-Config“, `next_suggestion` und `time_estimate`. Das entspricht dem
    Spec-Wortlaut (autarker Auftrag, keine Override-Schritte, Gate-Config-
    Aenderungen vermeiden, Anzeige-Abschnitte ausgenommen). Nur „autark“ +
    „override“ reicht bewusst nicht: 00-intake hat schon heute einen Absatz
    mit „autarker Auftrag … Override“ (Pflichtstopps), der den Hinweis nicht
    enthaelt.
    """
    wrong = []
    for rel in PLAN_FILES:
        path = REPO_ROOT / rel
        if not path.is_file():
            wrong.append(f"  {rel}: fehlt")
            continue
        paras = _paragraphs(path.read_text(encoding="utf-8"))
        if not any(all(t in p.lower() for t in PLAN_TERMS) for p in paras):
            wrong.append(f"  {rel}: kein Absatz mit allen Begriffen {PLAN_TERMS}")
    proc = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                           "--check"], cwd=str(REPO_ROOT), capture_output=True,
                          text=True, timeout=120)
    if proc.returncode != 0:
        wrong.append(f"  sync_skills.py --check: rc={proc.returncode}, "
                     f"{(proc.stdout + proc.stderr).strip()[-300:]!r}")
    _fail("AC-9", wrong)
