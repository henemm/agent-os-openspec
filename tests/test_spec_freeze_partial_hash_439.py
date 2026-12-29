"""TDD RED — Feature #439: Spec-Freeze nur fuer den freigegebenen Teil (Teil-Hash).

Belegt AC-1 … AC-29 aus `docs/specs/feat-439-spec-freeze-teilhash.md`
(AC-6 liegt in `tests/test_edit_gate_spec_freeze_230.py`, AC-23 in
`tests/test_po_briefing_gate.py`, AC-24/AC-25 in `tests/test_ci_spec_gate.py`).

Bisher (#230) ist die freigegebene Spec als Ganzes eingefroren; der einzige
Ausweg ist ein Override-Token. Kuenftig sind nur bewegliche Teile (Frontmatter,
Known Limitations, Implementation Details, Changelog, Test Plan, Approval und
die `- Test:`-Zeilen im AC-Abschnitt) ohne Token aenderbar; alles andere bleibt
eingefroren — auch mit Override-Token.

Muster: echte Hooks (`edit_verify.py`, `workflow.py`) als
Subprozess gegen ein hermetisches Fake-Projekt in tmp_path (Vorbild:
test_edit_gate_spec_freeze_230.py, test_adversary_evidence_gate_253.py).
Unit-Tests rufen `workflow.frozen_spec_sha256` direkt auf — per getattr, damit
die Datei auch vor der Implementierung sammelbar bleibt.

RED-Erwartung vor der Implementierung:
  * Erlaubt-Faelle (AC-1, AC-3, AC-8a, AC-14, AC-18a, AC-20, AC-22a) → Exit 2 statt 0
  * Block-Faelle → Exit 2, aber ohne Ruecksprung-Hinweis `phase3_spec`
    (bzw. ohne `präzisieren` / `set-briefing`)
  * Unit-Tests → `frozen_spec_sha256` fehlt
  * Spur (AC-27) → `spec_post_approval_edits` fehlt
Schon gruen (Regressionsschutz): AC-26, AC-28, AC-29.
"""

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
EDIT_VERIFY = HOOKS_DIR / "edit_verify.py"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
CI_SCRIPT = REPO_ROOT / "scripts" / "ci_spec_gate.py"

sys.path.insert(0, str(HOOKS_DIR))
import workflow as _wf  # noqa: E402

WF = "wf-439"
SPEC_REL = "docs/specs/demo-439.md"
BRIEFING_REL = f"docs/briefings/{WF}.md"

RUECKSPRUNG = "phase3_spec"
PRAEZISIEREN = "präzisieren"

SPEC = """---
entity_id: demo-439
status: draft
---

# Demo-Spec

## Approval

- [ ] Approved

## Purpose

Der Zweck ist klar umrissen.

## Scope

- **Affected Files:** `core/x.py`
- Umfang bleibt klein.

## Implementation Details

Details zur Umsetzung.

## Known Limitations

- Eine bekannte Grenze.
- Doppelt vorhanden.

## Definition of Done

- [ ] Jede AC ist belegt

## Acceptance Criteria

- **AC-1:** Given ein Nutzer / When er klickt / Then passiert etwas Sichtbares
  - Test: `tests/test_demo.py::test_alt`
- **AC-2:** Mit Unterpunkten
  - Given ein angemeldeter Nutzer
  - When er auf Senden klickt
  - Then erscheint eine Bestaetigung
  - Test: `tests/test_demo.py::test_zwei`
    Fortsetzung der Testzeile

## Test Plan

- `pytest tests/test_demo.py`
- Doppelt vorhanden.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Reine Ergaenzung ohne Architektur-Relevanz, nur zum Testen.

## Changelog

- 2026-10-13: Initial
"""

# Variante: ADR ist der letzte Abschnitt der Datei (kein Changelog dahinter).
SPEC_ADR_END = SPEC.split("## Changelog")[0].rstrip() + "\n"

BRIEFING = (
    "# PO-Briefing: wf-439\n\n"
    "## Was gebaut wird\n\n"
    "Nutzer koennen kuenftig mit einem Klick etwas ausloesen, das heute fehlt.\n\n"
    "## Definition of Done\n\n"
    "Fertig ist es, wenn der Klick sichtbar etwas ausloest und das automatisch geprueft wird.\n\n"
    "## Wie geprüft wird\n\n"
    "Ein automatischer Test klickt stellvertretend und prueft das sichtbare Ergebnis.\n\n"
    "## Kritische Anmerkungen\n\n"
    "- Die Spec laesst offen, was bei zweimaligem Klicken passiert.\n"
)


# --- Helfer -----------------------------------------------------------------

def _frozen_fn():
    """`workflow.frozen_spec_sha256` — fehlt vor der Implementierung (RED-Grund)."""
    fn = getattr(_wf, "frozen_spec_sha256", None)
    assert fn is not None, (
        "workflow.frozen_spec_sha256 fehlt — der Teil-Hash ist noch nicht implementiert (#439)."
    )
    return fn


def _frozen_or_dummy(content: str) -> str:
    """Teil-Hash, falls schon implementiert, sonst ein Platzhalter-Hex-Wert.

    Fixtures, die nur ein NICHT-Legacy-Briefing brauchen (Feld vorhanden),
    sollen vor der Implementierung am Gate-Verhalten scheitern, nicht hier.
    """
    fn = getattr(_wf, "frozen_spec_sha256", None)
    return fn(content) if fn is not None else "f" * 64


def _sha(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


_SCRUBBED = {"CLAUDE_TOOL_INPUT", "CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT",
             "PYTHONPATH"}


def _base_env() -> dict:
    env = {k: v for k, v in os.environ.items()
           if k not in _SCRUBBED and not k.startswith("OPENSPEC_")
           and not k.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _env(proj: Path, home: Path, name: str = WF) -> dict:
    env = _base_env()
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = name
    env["HOME"] = str(home)
    return env


def _make_project(tmp_path: Path, spec: str = SPEC) -> "tuple[Path, Path, Path]":
    proj = tmp_path / "project"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows").mkdir(parents=True)
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    spec_path = proj / SPEC_REL
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(spec)
    return proj, home, spec_path


def _briefing_entry(spec: str = SPEC, *, frozen: bool = True) -> dict:
    entry = {"file": BRIEFING_REL, "spec_sha256": _sha(spec),
             "created": "2026-10-13T10:00:00"}
    if frozen:
        entry["spec_frozen_sha256"] = _frozen_or_dummy(spec)
    return entry


def _write_workflow(proj: Path, *, phase: str = "phase5_tdd_red",
                    po_briefing: "dict | None" = None,
                    workflow_type: str = "feature", **extra) -> Path:
    data = {
        "name": WF,
        "workflow_type": workflow_type,
        "current_phase": phase,
        "context_file": "docs/context.md",
        "spec_file": SPEC_REL,
        "spec_approved": True,
        "affected_files": [],
        "red_test_done": True,
        "phase_transitions": [],
        "phase_log": [],
    }
    if po_briefing is not None:
        data["po_briefing"] = po_briefing
        bpath = proj / po_briefing["file"]
        bpath.parent.mkdir(parents=True, exist_ok=True)
        bpath.write_text(BRIEFING)
    data.update(extra)
    path = proj / ".claude" / "workflows" / f"{WF}.json"
    path.write_text(json.dumps(data, indent=2))
    return path


def _approved_project(tmp_path: Path, spec: str = SPEC, **wf_kwargs):
    """Freigegebene Spec (phase5_tdd_red) mit Teil-Hash-Briefing."""
    proj, home, spec_path = _make_project(tmp_path, spec)
    wf_kwargs.setdefault("po_briefing", _briefing_entry(spec))
    _write_workflow(proj, **wf_kwargs)
    return proj, home, spec_path


def _write_token(proj: Path, key: str) -> None:
    (proj / ".claude" / "user_override_token.json").write_text(json.dumps({
        "version": 2,
        "tokens": {key: {"created": datetime.now().isoformat(),
                         "granted_by": "user_prompt"}},
    }))


def _run_verify(proj: Path, home: Path, payload) -> subprocess.CompletedProcess:
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run(
        [sys.executable, str(EDIT_VERIFY)], input=raw, capture_output=True,
        text=True, env=_env(proj, home), cwd=str(proj), timeout=60,
    )


def _state(proj: Path) -> dict:
    return json.loads((proj / ".claude" / "workflows" / f"{WF}.json").read_text())


def _run_workflow(proj: Path, home: Path, args: list):
    return subprocess.run(
        [sys.executable, str(WORKFLOW_PY), *args], capture_output=True, text=True,
        env=_env(proj, home), cwd=str(proj), timeout=60,
    )


# --- AC-1: `- Test:`-Zeile aendern ist erlaubt -------------------------------


# --- AC-2: Briefing bleibt gueltig, phase8_complete klappt -------------------

AC2_WF = WF
AC2_ART = f"docs/artifacts/{AC2_WF}/adversary-dialog.md"
AC2_EXAMINED = "src/checked_module.py"


def _git(args: list, cwd: Path) -> None:
    res = subprocess.run(
        ["git", "-c", "user.email=t@t.invalid", "-c", "user.name=Test",
         "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main", *args],
        cwd=str(cwd), capture_output=True, text=True, env=_base_env(),
    )
    assert res.returncode == 0, f"git {args} failed: {res.stderr}"


def _dialog_text() -> str:
    return (
        f"# Adversary Dialog — {AC2_WF}\nSpec: {SPEC_REL}\n\n"
        "## Checkliste\n"
        "- [x] AC-1: Test-Zeile beweglich — Beweis: Testlauf\n"
        f"  Code reference: {AC2_EXAMINED}:1\n"
        "- [x] AC-2: Unterpunkte eingefroren — Beweis: Testlauf\n"
        f"  Code reference: {AC2_EXAMINED}:1\n\n"
        "## Dialog\n\n"
        "### Runde 1\n**Adversary:** Angriff 1\n**Implementierer:** Beweis 1\n\n"
        "### Runde 2\n**Adversary:** Angriff 2\n**Implementierer:** Beweis 2\n\n"
        "VERDICT: VERIFIED\n"
    )


def test_briefing_bleibt_gueltig_und_phase8_klappt(tmp_path):
    """AC-2 — GIVEN freigegebene Spec, Briefing per echtem `set-briefing` gestempelt,
    gueltiger VERIFIED-Adversary-Nachweis
    WHEN danach die `- Test:`-Zeile geaendert wird und `phase phase8_complete` laeuft
    THEN gilt das Briefing als aktuell und der Uebergang klappt (Exit 0)."""
    proj = tmp_path / "proj"
    proj.mkdir()
    _git(["init", "-q"], proj)
    (proj / ".claude" / "workflows").mkdir(parents=True)
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    spec_path = proj / SPEC_REL
    spec_path.parent.mkdir(parents=True)
    spec_path.write_text(SPEC)
    (proj / BRIEFING_REL).parent.mkdir(parents=True)
    (proj / BRIEFING_REL).write_text(BRIEFING)

    # Briefing ueber die echte CLI stempeln (Phase 3, vor der Freigabe).
    _write_workflow(proj, phase="phase3_spec", spec_approved=False)
    r = _run_workflow(proj, home, ["set-briefing", BRIEFING_REL])
    assert r.returncode == 0, f"Fixture: set-briefing scheitert: {r.stderr!r}"

    # Freigabe + Adversary-Nachweis wie in test_adversary_evidence_gate_253.
    data = _state(proj)
    data.update({
        "current_phase": "phase6b_adversary", "spec_approved": True,
        "test_artifacts": [{
            "type": "test_output", "path": f"docs/artifacts/{AC2_WF}/test-red-output.txt",
            "description": "red", "phase": "phase5_tdd_red",
            "created": "2026-10-13T09:00:00",
        }],
    })
    (proj / ".claude" / "workflows" / f"{WF}.json").write_text(json.dumps(data, indent=2))
    examined = proj / AC2_EXAMINED
    examined.parent.mkdir(parents=True)
    examined.write_text("VALUE = 1\n")
    art = proj / AC2_ART
    art.parent.mkdir(parents=True, exist_ok=True)
    art.write_text(_dialog_text())
    env = _env(proj, home)
    s = subprocess.run([sys.executable, str(HOOKS_DIR / "adversary_dialog.py"), "stamp",
                        str(art)], capture_output=True, text=True, cwd=str(proj), env=env)
    assert s.returncode == 0, f"Fixture: stamp scheitert: {s.stdout}{s.stderr}"
    a = _run_workflow(proj, home, ["add-artifact", "adversary_dialog", AC2_ART,
                                   "dialog", "phase6b_adversary"])
    assert a.returncode == 0, f"Fixture: add-artifact scheitert: {a.stderr!r}"
    green = proj / "docs" / "artifacts" / AC2_WF / "test-green-output.txt"
    green.write_text(
        "============================= test session starts ==============================\n"
        "collected 5 items\n\ntests/test_gate.py .....\n\n"
        "============================== 5 passed in 0.12s ===============================\n"
    )
    q = subprocess.run([sys.executable, str(HOOKS_DIR / "qa_gate.py"), str(green),
                        "--checklist", str(art)], capture_output=True, text=True,
                       cwd=str(proj), env=env)
    assert q.returncode == 0, f"Fixture: qa_gate scheitert: {q.stdout}{q.stderr}"
    p7 = _run_workflow(proj, home, ["phase", "phase7_validate"])
    assert p7.returncode == 0, f"Fixture: phase7 scheitert: {p7.stderr!r}"

    # Nachtraegliche Aenderung an einer `- Test:`-Zeile (beweglicher Teil).
    spec_path.write_text(SPEC.replace("test_demo.py::test_alt", "test_demo.py::test_neu"))

    p8 = _run_workflow(proj, home, ["phase", "phase8_complete"])
    assert "Dialog-Nachweis" not in p8.stderr, (
        f"Fixture-Fehler: Adversary-Nachweis ungueltig: {p8.stderr!r}"
    )
    assert p8.returncode == 0, (
        "Nach einer Aenderung nur an einer `- Test:`-Zeile muss das Briefing "
        f"aktuell bleiben und phase8_complete klappen. stderr={p8.stderr!r}"
    )
    assert _state(proj)["current_phase"] == "phase8_complete"


# --- AC-3: bewegliche Abschnitte ohne Token erlaubt --------------------------


# --- AC-4: eingefrorene Abschnitte blocken -----------------------------------

FROZEN_EDITS = [
    ("Der Zweck ist klar umrissen.", "Der Zweck ist ganz anders."),
    ("- Umfang bleibt klein.", "- Umfang waechst."),
    ("- [ ] Jede AC ist belegt", "- [ ] Einige AC sind belegt"),
    ("Then passiert etwas Sichtbares", "Then passiert nichts"),
    ("Reine Ergaenzung ohne Architektur-Relevanz", "Neue Architektur"),
    ("# Demo-Spec\n", "# Andere Spec\n"),
]
FROZEN_IDS = ["purpose", "scope", "dod", "ac-text", "adr", "titel"]


# --- AC-5: Override oeffnet den Spec-Freeze nicht ----------------------------


# --- AC-7: eingerueckte Given/When/Then-Zeilen eingefroren -------------------


# --- AC-8: Fortsetzung beweglich, neuer Bullet nicht -------------------------


# --- AC-9: Verschieben in beweglichen Abschnitt ------------------------------


# --- AC-10: Zerteilen durch bewegliche Ueberschrift --------------------------


# --- AC-11: Ueberschriften-Einrueckung und Tab (Unit) ------------------------

def test_ueberschrift_einrueckung_und_tab():
    """AC-11 — GIVEN Ueberschriften mit 0–3 Leerzeichen Einrueckung oder Tab nach ##
    WHEN die Spec zerlegt wird
    THEN sind sie H2 (beweglich bzw. eingefroren korrekt); 4 Leerzeichen sind keine."""
    frozen = _frozen_fn()
    for heading in ("   ## Known Limitations", "##\tKnown Limitations",
                    " ## Known Limitations"):
        base = f"# T\n\n## Scope\n\nA\n\n{heading}\n\nB\n"
        assert frozen(base) == frozen(base.replace("\nB\n", "\nB geaendert\n")), (
            f"{heading!r} muss als bewegliche H2 erkannt werden"
        )
    # Eingeruecktes '   ## Scope' beendet den beweglichen Abschnitt davor.
    base = "# T\n\n## Known Limitations\n\nB\n\n   ## Scope\n\nC\n"
    assert frozen(base) != frozen(base.replace("\nC\n", "\nC geaendert\n")), (
        "'   ## Scope' muss als eingefrorene H2 erkannt werden"
    )
    # Vier Leerzeichen: keine Ueberschrift → B gehoert zum eingefrorenen Scope.
    base = "# T\n\n## Scope\n\nA\n\n    ## Known Limitations\n\nB\n"
    assert frozen(base) != frozen(base.replace("\nB\n", "\nB geaendert\n")), (
        "'    ## Known Limitations' (4 Leerzeichen) darf keine Ueberschrift sein"
    )


# --- AC-12: '##' in Code-Fence ist keine Ueberschrift (Unit) ------------------

@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_code_fence_ueberschrift_ist_keine_ueberschrift(fence):
    """AC-12 — GIVEN ein `##` innerhalb eines Code-Blocks mit ``` bzw. ~~~
    WHEN die Spec zerlegt wird
    THEN ist es keine Ueberschrift."""
    frozen = _frozen_fn()
    # Fence im beweglichen Abschnitt: '## Scope' darin macht x NICHT eingefroren.
    base = f"# T\n\n## Purpose\n\nP\n\n## Known Limitations\n\n{fence}\n## Scope\nx\n{fence}\n"
    assert frozen(base) == frozen(base.replace("\nx\n", "\ny\n"))
    # Fence im eingefrorenen Abschnitt: '## Changelog' darin macht z NICHT beweglich.
    base = f"# T\n\n## Scope\n\n{fence}\n## Changelog\n{fence}\nz\n"
    assert frozen(base) != frozen(base.replace("\nz\n", "\nw\n"))


# --- AC-13: offene Fence blockt -----------------------------------------------

def test_offene_fence_aendert_teilhash():
    """AC-13 — GIVEN freigegebene Spec
    WHEN eine nicht geschlossene Code-Fence in Known Limitations eingefuegt wird
    THEN gilt der Rest als Fence-Inhalt und der Teil-Hash aendert sich."""
    frozen = _frozen_fn()
    opened = SPEC.replace("- Eine bekannte Grenze.", "- Eine bekannte Grenze.\n```")
    assert frozen(SPEC) != frozen(opened)


# --- AC-14: Changelog am Dateiende anhaengen ---------------------------------

def test_changelog_am_dateiende_anhaengen_aendert_teilhash_nicht():
    """AC-14 — GIVEN ein eingefrorener ADR-Abschnitt am Dateiende
    WHEN dahinter ein neuer `## Changelog`-Abschnitt angehaengt wird
    THEN bleibt der Teil-Hash gleich (Trailing-Whitespace zaehlt nicht)."""
    appended = SPEC_ADR_END + "\n## Changelog\n\n- 2026-10-14: Nachtrag\n"
    frozen = _frozen_fn()
    assert frozen(SPEC_ADR_END) == frozen(appended)
    assert frozen(SPEC_ADR_END) == frozen(SPEC_ADR_END + "\n\n   \n")


# --- AC-15: CRLF aendert den Teil-Hash nicht (Unit) ---------------------------

def test_crlf_aendert_teilhash_nicht():
    """AC-15 — GIVEN dieselbe Spec mit \\r\\n- bzw. \\n-Zeilenenden
    WHEN der Teil-Hash berechnet wird
    THEN ist er identisch."""
    frozen = _frozen_fn()
    assert frozen(SPEC) == frozen(SPEC.replace("\n", "\r\n"))


# --- AC-16: Normalisierung der Ueberschriften (Unit) --------------------------

@pytest.mark.parametrize("heading", [
    "## Known Limitations (Stand Oktober)",
    "## KNOWN   limitations",
    "## Implementierungsdetails",
    "## Implementation Details",
    "## Bekannte Einschränkungen",
    "## Testplan",
    "## Test Plan",
    "## Changelog",
    "## Freigabe",
    "## Approval",
])
def test_ueberschrift_normalisierung_und_unbekannt_eingefroren(heading):
    """AC-16 — GIVEN Ueberschriften mit Klammerzusatz, Gross-/Kleinschreibung,
    Mehrfach-Leerzeichen oder deutschem Titel
    WHEN sie gegen die Alias-Tabelle normalisiert werden
    THEN sind sie beweglich; unbekannte Ueberschriften bleiben eingefroren."""
    frozen = _frozen_fn()
    base = f"# T\n\n## Purpose\n\nP\n\n{heading}\n\nB\n"
    assert frozen(base) == frozen(base.replace("\nB\n", "\nB geaendert\n")), (
        f"{heading!r} muss beweglich sein"
    )
    for unknown in ("## Notizen", "## Known Limitation", "## Hinweise (beweglich?)"):
        base = f"# T\n\n## Purpose\n\nP\n\n{unknown}\n\nB\n"
        assert frozen(base) != frozen(base.replace("\nB\n", "\nB geaendert\n")), (
            f"Unbekannte Ueberschrift {unknown!r} muss eingefroren bleiben"
        )


# --- AC-17: Simulation fail-closed --------------------------------------------


# --- AC-18: MultiEdit sequentiell, Write mit vollem Inhalt --------------------


# --- AC-19: Legacy-Briefing behaelt Gesamt-Freeze -----------------------------


# --- AC-20: set-briefing migriert Legacy, wenn Hash passt --------------------

def test_set_briefing_migriert_legacy_wenn_hash_passt(tmp_path):
    """AC-20 — GIVEN Legacy-Briefing, dessen Gesamt-Hash zum aktuellen Inhalt passt
    WHEN `set-briefing` nach der Freigabe (phase5) laeuft
    THEN stehen spec_sha256 + spec_frozen_sha256 in State und Briefing-Frontmatter,
    und danach sind bewegliche Aenderungen erlaubt."""
    proj, home, spec_path = _approved_project(
        tmp_path, po_briefing=_briefing_entry(SPEC, frozen=False))
    r = _run_workflow(proj, home, ["set-briefing", BRIEFING_REL])
    assert r.returncode == 0, f"set-briefing muss migrieren: {r.stdout!r} {r.stderr!r}"

    entry = _state(proj).get("po_briefing", {})
    assert entry.get("spec_sha256") == _sha(SPEC), entry
    assert entry.get("spec_frozen_sha256"), f"Teil-Hash fehlt im State: {entry}"
    assert entry["spec_frozen_sha256"] == _frozen_fn()(SPEC)
    front = _wf.parse_briefing_frontmatter((proj / BRIEFING_REL).read_text())
    assert front.get("spec_sha256") == _sha(SPEC), front
    assert front.get("spec_frozen_sha256") == entry["spec_frozen_sha256"], front


# --- AC-21: set-briefing lehnt ab, wenn Hash nicht passt ---------------------

def test_set_briefing_lehnt_ab_wenn_hash_nicht_passt(tmp_path):
    """AC-21 — GIVEN Legacy-Briefing, dessen Gesamt-Hash nicht mehr zum Inhalt passt
    WHEN `set-briefing` nach der Freigabe laeuft
    THEN lehnt es mit Ruecksprung-Hinweis ab und aendert den Stempel nicht."""
    stale = _briefing_entry(SPEC, frozen=False)
    proj, home, spec_path = _approved_project(tmp_path, po_briefing=stale)
    spec_path.write_text(SPEC.replace("Der Zweck ist klar umrissen.", "Still geaendert."))
    briefing_before = (proj / BRIEFING_REL).read_text()

    r = _run_workflow(proj, home, ["set-briefing", BRIEFING_REL])
    assert r.returncode != 0, (
        f"set-briefing darf nach Freigabe bei abweichendem Hash nicht neu stempeln. "
        f"stdout={r.stdout!r} stderr={r.stderr!r}"
    )
    assert RUECKSPRUNG in r.stderr, f"Ruecksprung-Hinweis fehlt: {r.stderr!r}"
    assert _state(proj)["po_briefing"] == stale
    assert (proj / BRIEFING_REL).read_text() == briefing_before


# --- AC-22: Workflow ohne Briefing nutzt Teil-Hash-Vergleich -----------------


# --- Adversary-Funde (Runde 1) -------------------------------------------------

def test_f001_lone_surrogate_teilhash_wirft_nicht():
    """F001 — GIVEN ein einzelnes Surrogat (\\ud800) im Text
    THEN wirft der Teil-Hash nicht."""
    _frozen_fn()("A\ud800B")  # darf nicht werfen


SPEC_F002 = SPEC.replace("- Doppelt vorhanden.\n\n## Definition of Done",
                         "- Letzte Grenze X\n## Definition of Done")


# --- AC-26: Legacy-Hashfunktionen byte-identisch ------------------------------

# Eingefrorene, byte-identische Kopie von Briefing und Spec fix-230 (#827): der Test haengt
# nicht mehr am Wortlaut der Original-Spec im Repo.
FIXTURE_ROOT = REPO_ROOT / "tests" / "fixtures" / "legacy_briefing_230"
LEGACY_BRIEFING = "docs/briefings/fix-230-briefing-hash.md"
LEGACY_SPEC = "docs/specs/fix-230-spec-freeze-after-approval.md"


def test_legacy_hashfunktionen_byte_identisch():
    """AC-26 — GIVEN das Legacy-Briefing fix-230 mit Gesamt-Hash-Stempel (Fixture-Kopie)
    WHEN `workflow.spec_sha256` bzw. der Byte-Hash im CI-Gate auf die Spec laeuft
    THEN ergeben beide exakt den gestempelten Wert."""
    front = _wf.parse_briefing_frontmatter((FIXTURE_ROOT / LEGACY_BRIEFING).read_text())
    assert front.get("spec_file") == LEGACY_SPEC, front
    stamp = front["spec_sha256"]
    spec_path = FIXTURE_ROOT / LEGACY_SPEC
    assert _wf.spec_sha256(spec_path.read_text()) == stamp
    assert hashlib.sha256(spec_path.read_bytes()).hexdigest() == stamp
    assert "spec_frozen_sha256" not in front, "Fixture muss ein Legacy-Briefing sein"

    spec = importlib.util.spec_from_file_location("ci_spec_gate_439", CI_SCRIPT)
    ci = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ci)
    problems: list = []
    ci._check_briefing(FIXTURE_ROOT, LEGACY_SPEC, problems)
    assert not [p for p in problems if "veraltet" in p.lower()], problems


# --- AC-27: Spur nach Edit an beweglichem Teil --------------------------------

def test_spur_nach_edit_an_beweglichem_teil(tmp_path):
    """AC-27 — GIVEN ein erlaubter Edit an Known Limitations einer freigegebenen Spec
    (Datei auf Disk bereits geaendert)
    WHEN edit_verify.py danach laeuft (Edit, dann Write)
    THEN steht je ein Eintrag {ts, tool, sections} in spec_post_approval_edits."""
    proj, home, spec_path = _approved_project(tmp_path)
    new = "- Eine nachgetragene Grenze."
    spec_path.write_text(SPEC.replace("- Eine bekannte Grenze.", new))
    r = _run_verify(proj, home, {"tool_name": "Edit", "tool_input": {
        "file_path": str(spec_path), "old_string": "- Eine bekannte Grenze.",
        "new_string": new}})
    assert r.returncode == 0, r.stderr

    edits = _state(proj).get("spec_post_approval_edits")
    assert isinstance(edits, list) and len(edits) == 1, (
        f"Spur fehlt: spec_post_approval_edits={edits!r}"
    )
    entry = edits[0]
    assert entry.get("ts") and entry.get("tool") == "Edit", entry
    sections = entry.get("sections")
    assert isinstance(sections, list) and sections, entry
    assert any("known limitations" in str(s).lower() for s in sections), entry

    content = spec_path.read_text().replace("- 2026-10-13: Initial",
                                            "- 2026-10-13: Initial\n- Nachtrag")
    spec_path.write_text(content)
    w = _run_verify(proj, home, {"tool_name": "Write", "tool_input": {
        "file_path": str(spec_path), "content": content}})
    assert w.returncode == 0, w.stderr
    edits = _state(proj).get("spec_post_approval_edits")
    assert len(edits) == 2, edits
    assert edits[1].get("tool") == "Write" and edits[1].get("sections") == ["*"], edits[1]


def test_spur_nach_multiedit_an_beweglichem_teil(tmp_path):
    """AC-27 — GIVEN ein MultiEdit mit zwei Edits an beweglichen Abschnitten
    (Known Limitations, Changelog), auf Disk geschrieben
    WHEN edit_verify.py danach laeuft
    THEN steht ein Eintrag {ts, tool == "MultiEdit", sections} in
    spec_post_approval_edits, der beide beweglichen Abschnitte enthaelt."""
    proj, home, spec_path = _approved_project(tmp_path)
    edits = [
        {"old_string": "- Eine bekannte Grenze.", "new_string": "- Nachgetragene Grenze."},
        {"old_string": "- 2026-10-13: Initial",
         "new_string": "- 2026-10-13: Initial\n- 2026-10-14: Nachtrag"},
    ]
    tool_input = {"file_path": str(spec_path), "edits": edits}
    text = spec_path.read_text()
    for e in edits:
        assert text.count(e["old_string"]) >= 1, f"Fixture-Fehler: {e['old_string']!r}"
        text = text.replace(e["old_string"], e["new_string"], 1)
    spec_path.write_text(text)

    r = _run_verify(proj, home, {"tool_name": "MultiEdit", "tool_input": tool_input})
    assert r.returncode == 0, r.stderr

    trace = _state(proj).get("spec_post_approval_edits")
    assert isinstance(trace, list) and len(trace) == 1, (
        f"Spur fehlt: spec_post_approval_edits={trace!r}"
    )
    entry = trace[0]
    assert entry.get("ts") and entry.get("tool") == "MultiEdit", entry
    sections = [str(s).lower() for s in (entry.get("sections") or [])]
    assert any("known limitations" in s for s in sections), entry
    assert any("changelog" in s for s in sections), entry


# --- AC-28: keine Spur bei geblocktem Edit oder fremder Datei -----------------

def test_keine_spur_bei_geblocktem_edit_oder_fremder_datei(tmp_path):
    """AC-28 — GIVEN ein geblockter Edit (Datei unveraendert), eine fremde Datei
    bzw. eine Spec vor der Freigabe
    WHEN edit_verify.py laeuft
    THEN entsteht kein Spur-Eintrag (schon heute gruen)."""
    proj, home, spec_path = _approved_project(tmp_path)
    blocked = _run_verify(proj, home, {"tool_name": "Edit", "tool_input": {
        "file_path": str(spec_path), "old_string": "Der Zweck ist klar umrissen.",
        "new_string": "Neuer Zweck, der nie auf Disk landete."}})
    assert blocked.returncode == 0
    other = proj / "docs" / "other.md"
    other.write_text("# Andere Datei\n\nNeuer Text.\n")
    o = _run_verify(proj, home, {"tool_name": "Edit", "tool_input": {
        "file_path": str(other), "old_string": "Alt.", "new_string": "Neuer Text."}})
    assert o.returncode == 0
    assert not _state(proj).get("spec_post_approval_edits"), _state(proj)

    proj2, home2, spec2 = _make_project(tmp_path / "draft")
    _write_workflow(proj2, phase="phase3_spec", spec_approved=False)
    spec2.write_text(SPEC.replace("- Eine bekannte Grenze.", "- Entwurf."))
    d = _run_verify(proj2, home2, {"tool_name": "Edit", "tool_input": {
        "file_path": str(spec2), "old_string": "- Eine bekannte Grenze.",
        "new_string": "- Entwurf."}})
    assert d.returncode == 0
    assert not _state(proj2).get("spec_post_approval_edits"), _state(proj2)


# --- AC-29: edit_verify blockt nie ---------------------------------------------

def test_edit_verify_blockt_nie(tmp_path):
    """AC-29 — GIVEN defekter State, unlesbare Datei oder kaputte Eingaben
    WHEN edit_verify.py laeuft
    THEN endet es immer mit Exit 0 (schon heute gruen)."""
    proj, home, spec_path = _approved_project(tmp_path)
    edit_payload = {"tool_name": "Edit", "tool_input": {
        "file_path": str(spec_path), "old_string": "x", "new_string": "Eine"}}

    # Defekter State
    (proj / ".claude" / "workflows" / f"{WF}.json").write_text("{kaputt")
    assert _run_verify(proj, home, edit_payload).returncode == 0

    # Kaputte Eingaben
    for raw in ("kein json", "[]", json.dumps({"tool_input": []}),
                json.dumps({"tool_name": "MultiEdit",
                            "tool_input": {"file_path": str(spec_path), "edits": "x"}}),
                json.dumps({"tool_name": "Edit", "tool_input": {"file_path": 5}})):
        assert _run_verify(proj, home, raw).returncode == 0, raw

    # Unlesbare Datei bei intaktem State
    _write_workflow(proj, po_briefing=_briefing_entry(SPEC))
    if not (hasattr(os, "geteuid") and os.geteuid() == 0):
        spec_path.chmod(0)
        try:
            assert _run_verify(proj, home, edit_payload).returncode == 0
        finally:
            spec_path.chmod(0o644)

    # State-Datei als Verweis (#416): still bleiben, nicht blocken
    real = tmp_path / "elsewhere.json"
    real.write_text(json.dumps(_state(proj)))
    wf_file = proj / ".claude" / "workflows" / f"{WF}.json"
    wf_file.unlink()
    wf_file.symlink_to(real)
    assert _run_verify(proj, home, edit_payload).returncode == 0
