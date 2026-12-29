"""Spec-Ampel: automatische Spec-Freigabe im Auto-Modus (Issue #470) — Tests zu AC-1 bis AC-22.

Spec: docs/specs/feat-470-spec-ampel.md

Festgelegte Vertraege (die Spec nennt sie nur sinngemaess):
- `workflow.autonomy_mode()` liest nur die wirksame Config-Datei
  (`config_loader.find_config_file(find_project_root())`), nie `settings.local.json`.
- `workflow.parse_ampel(text) -> "green" | "red"`, wirft nie.
- `workflow.py set-briefing` speichert `po_briefing["ampel"]` und
  `po_briefing["briefing_sha256"]` (SHA-256 der Briefing-Datei auf Platte NACH dem Stempeln).
- `workflow.py auto-approve`: stdout enthaelt eine Zeile `AUTO_APPROVE=done|human` und
  eine Zeile `REASON=...`, Exit immer 0; bei `human` bleibt die State-Datei byte-identisch.
- Freigabe schreibt `phase_transitions` (from/to/trigger="auto") und genau einen
  `approvals`-Eintrag (gate=spec, by=auto, mode=auto, evidence mit
  briefing/briefing_sha256/spec_sha256/ampel).
- `next_step`: Auto-Freigabe-Schritt beginnt mit "Auto-" und lautet exakt
  "Auto-Freigabe der Spec (workflow.py auto-approve)".
- `status_note` enthaelt im Auto-Fall den Schritt, aber das Zeichen "❗" gar nicht
  (die sonst allgemeine ❗Du-Anweisung entfaellt in dem Fall komplett).
- `herdr_bridge.build_report`: tokens.next == "auto" beim Auto-Schritt.

Fehlende Funktionen erscheinen pro Test als FAIL (Imports erst im Testkoerper).
"""

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
LISTENER_PY = HOOKS_DIR / "phase_listener.py"

WF = "feat-470-demo"
REL_SPEC = "docs/specs/demo.md"
REL_BRIEFING = "docs/briefings/demo.md"
AUTO_STEP = "Auto-Freigabe der Spec (workflow.py auto-approve)"
HUMAN_STEP = "Freigabe der Spec (Stichwort: approved)"

SPEC_OK = (
    "# Demo Spec\n\n"
    "## Purpose\n\nEin Feature, das etwas tut.\n\n"
    "## Scope\n\n- Eine Datei im Modul.\n\n"
    "## Definition of Done\n\n- Fertig, wenn X sichtbar ist.\n\n"
    "## Acceptance Criteria\n\n"
    "- **AC-1:** Given ein Nutzer / When er klickt / Then passiert etwas Sichtbares.\n\n"
    "## Test Plan\n\n- pytest tests/\n\n"
    "## Architektur-Entscheidung (ADR)\n\n"
    "- **ADR-Nr.:** keine\n"
    "- **Rationale:** Kleine Aenderung, keine Weichenstellung.\n"
)

SPEC_ADR_MISSING = SPEC_OK.replace(
    "- **ADR-Nr.:** keine\n- **Rationale:** Kleine Aenderung, keine Weichenstellung.\n",
    "- **ADR-Nr.:** \n",
)

BRIEFING_BASE = (
    "# PO-Briefing: demo\n\n"
    "- **Spec:** docs/specs/demo.md\n\n"
    "## Was gebaut wird\n\n"
    "Nutzer koennen kuenftig mit einem Klick etwas ausloesen, das heute fehlt.\n\n"
    "## Definition of Done\n\n"
    "Fertig ist es, wenn der Klick sichtbar etwas ausloest und das automatisch geprueft wird.\n\n"
    "## Wie geprueft wird\n\n"
    "Ein automatischer Test klickt stellvertretend und prueft das sichtbare Ergebnis.\n\n"
    "## Kritische Anmerkungen\n\n"
    "- Keine offene Entscheidung fuer den PO.\n"
)


def _briefing(ampel_value: "str | None" = "gruen") -> str:
    if ampel_value is None:
        return BRIEFING_BASE
    return BRIEFING_BASE + f"\n## Ampel\n\nAmpel: {ampel_value}\n"


# --- Helpers ---------------------------------------------------------------

def _env(proj: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    return env


def _cli(args, proj: Path, active: str = WF):
    env = _env(proj)
    if active:
        env["OPENSPEC_ACTIVE_WORKFLOW"] = active
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args],
                          capture_output=True, text=True, env=env,
                          cwd=str(proj), timeout=60)


def _wf_path(proj: Path) -> Path:
    return proj / ".claude" / "workflows" / f"{WF}.json"


def _state(proj: Path) -> dict:
    return json.loads(_wf_path(proj).read_text())


def _write_state(proj: Path, **fields) -> None:
    data = _state(proj)
    data.update(fields)
    _wf_path(proj).write_text(json.dumps(data))


def _project(tmp_path: Path, *, mode: str = "auto", ampel: "str | None" = "gruen",
             spec: str = SPEC_OK, register: bool = True,
             workflow_type: str = "feature") -> Path:
    """Temp-Projekt: Config, Spec, Briefing, Workflow in phase3_spec, ggf. set-briefing."""
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    (proj / "openspec.yaml").write_text(f"autonomy:\n  mode: {mode}\n")
    (proj / REL_SPEC).parent.mkdir(parents=True)
    (proj / REL_SPEC).write_text(spec)
    (proj / REL_BRIEFING).parent.mkdir(parents=True)
    (proj / REL_BRIEFING).write_text(_briefing(ampel))
    _wf_path(proj).write_text(json.dumps({
        "name": WF, "workflow_type": workflow_type, "current_phase": "phase3_spec",
        "context_file": "docs/context.md", "spec_file": REL_SPEC,
        "spec_approved": False, "phase_transitions": [], "phase_log": [],
        "approvals": [],
    }))
    (proj / ".claude" / "active_workflow").write_text(WF)
    if register:
        res = _cli(["set-briefing", REL_BRIEFING], proj)
        assert res.returncode == 0, f"set-briefing: {res.stdout!r} {res.stderr!r}"
    return proj


def _auto_approve(proj: Path):
    res = _cli(["auto-approve"], proj)
    assert res.returncode == 0, (
        f"auto-approve muss immer Exit 0 liefern: rc={res.returncode} "
        f"stdout={res.stdout!r} stderr={res.stderr!r}"
    )
    m = re.search(r"^AUTO_APPROVE=(\w+)\s*$", res.stdout, re.M)
    assert m, f"Zeile AUTO_APPROVE=... fehlt: stdout={res.stdout!r} stderr={res.stderr!r}"
    assert re.search(r"^REASON=.+$", res.stdout, re.M), res.stdout
    return m.group(1), res


def _assert_human_unchanged(proj: Path) -> None:
    before = _wf_path(proj).read_bytes()
    verdict, res = _auto_approve(proj)
    assert verdict == "human", res.stdout
    assert _wf_path(proj).read_bytes() == before, "State darf bei human nicht veraendert werden"


@pytest.fixture
def inproc(tmp_path, monkeypatch):
    """In-Process-Zugriff auf workflow/config_loader mit frischen Caches."""
    proj = tmp_path / "ip"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude").mkdir()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import config_loader  # noqa: PLC0415
    import hook_utils  # noqa: PLC0415
    import workflow  # noqa: PLC0415

    def reset():
        for mod in (config_loader, hook_utils):
            for obj in vars(mod).values():
                clear = getattr(obj, "cache_clear", None)
                if callable(clear):
                    clear()

    reset()

    class Ctx:
        pass

    ctx = Ctx()
    ctx.root = proj
    ctx.workflow = workflow
    ctx.reset = reset
    yield ctx
    reset()


def _write_inproc_briefing(root: Path, ampel: str = "gruen") -> str:
    """Briefing-Datei fuer In-Process-Tests anlegen; liefert ihren SHA-256 (F005)."""
    path = root / REL_BRIEFING
    path.parent.mkdir(parents=True, exist_ok=True)
    text = _briefing(ampel)
    path.write_text(text)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# --- AC-1 -------------------------------------------------------------------

def test_autonomy_mode_ignores_settings_local(inproc):
    """AC-1: `auto` nur aus der wirksamen Config; settings.local.json wirkt nicht."""
    wf, root = inproc.workflow, inproc.root
    local = json.dumps({"autonomy": {"mode": "auto"}})

    # a) settings.local.json = auto, wirksame Config ohne autonomy -> manual
    (root / "openspec.yaml").write_text("project:\n  name: x\n")
    (root / ".claude" / "settings.local.json").write_text(local)
    (root / "settings.local.json").write_text(local)
    inproc.reset()
    assert wf.autonomy_mode() == "manual"

    # b) wirksame Config = auto -> auto (kein Dauer-manual)
    (root / "openspec.yaml").write_text("autonomy:\n  mode: auto\n")
    inproc.reset()
    assert wf.autonomy_mode() == "auto"

    # c) kaputte wirksame Config -> manual, ohne Ausnahme
    (root / "openspec.yaml").write_text("autonomy: [unclosed\n  mode: : auto\n\t- x")
    inproc.reset()
    assert wf.autonomy_mode() == "manual"

    # d) fehlende wirksame Config (nur local = auto) -> manual
    (root / "openspec.yaml").unlink()
    inproc.reset()
    assert wf.autonomy_mode() == "manual"


# --- AC-2 -------------------------------------------------------------------

def test_parse_ampel_green_variants():
    """AC-2: gruen / grün / green (case-insensitiv, getrimmt) -> "green"."""
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    for value in ("gruen", "grün", "green", "GRUEN", "Green", "  gruen  "):
        text = _briefing(value)
        assert workflow.parse_ampel(text) == "green", value
    assert workflow.parse_ampel("## Ampel\n\nAmpel: grün\n") == "green"


# --- AC-3 -------------------------------------------------------------------

def test_parse_ampel_everything_else_is_red():
    """AC-3: rot, fehlend, doppelt, mehrzeilig, unklar -> "red"; wirft nie."""
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    cases = {
        "rot": _briefing("rot"),
        "red": _briefing("red"),
        "kein_abschnitt": BRIEFING_BASE,
        "doppelte_zeile": BRIEFING_BASE + "\n## Ampel\n\nAmpel: gruen\nAmpel: gruen\n",
        "zwei_abschnitte": (BRIEFING_BASE + "\n## Ampel\n\nAmpel: gruen\n"
                            "\n## Ampel\n\nAmpel: gruen\n"),
        "mehrere_zeilen": BRIEFING_BASE + "\n## Ampel\n\nAmpel: gruen\nAlles bestens.\n",
        "unklar": _briefing("vielleicht gruen"),
        "gruenlich": _briefing("gruenlich"),
        "leer": _briefing(""),
        "nur_ueberschrift": BRIEFING_BASE + "\n## Ampel\n",
        "zeile_ausserhalb": BRIEFING_BASE + "\nAmpel: gruen\n",
        "leerer_text": "",
    }
    for label, text in cases.items():
        assert workflow.parse_ampel(text) == "red", label
    for junk in (None, 5, b"x", ["Ampel: gruen"]):
        try:
            assert workflow.parse_ampel(junk) == "red", repr(junk)
        except AssertionError:
            raise
        except Exception as exc:  # pragma: no cover
            pytest.fail(f"parse_ampel darf nie werfen: {junk!r} -> {exc!r}")


# --- AC-4 -------------------------------------------------------------------


# --- AC-5 -------------------------------------------------------------------


# --- AC-6 -------------------------------------------------------------------


# --- AC-7 -------------------------------------------------------------------


# --- AC-8 -------------------------------------------------------------------


# --- AC-9 -------------------------------------------------------------------


# --- AC-10 ------------------------------------------------------------------


# --- AC-11 ------------------------------------------------------------------


# --- AC-12 ------------------------------------------------------------------


# --- AC-13 ------------------------------------------------------------------


# --- AC-14 ------------------------------------------------------------------

def test_fast_track_requires_briefing_in_auto_mode(inproc):
    """AC-14: Fast Track ohne Briefing -> im Auto-Modus Fehler, im manual-Modus None."""
    wf, root = inproc.workflow, inproc.root
    (root / REL_SPEC).parent.mkdir(parents=True)
    (root / REL_SPEC).write_text(SPEC_OK)
    cfg = "po_briefing_gate:\n  skip_fast_track: true\n"
    data = {"name": WF, "workflow_type": "feature-fast", "current_phase": "phase3_spec",
            "spec_file": REL_SPEC, "spec_approved": False}

    (root / "openspec.yaml").write_text(cfg + "autonomy:\n  mode: manual\n")
    inproc.reset()
    assert wf._check_po_briefing(dict(data)) is None  # Ausnahme bleibt im manual-Modus

    (root / "openspec.yaml").write_text(cfg + "autonomy:\n  mode: auto\n")
    inproc.reset()
    err = wf._check_po_briefing(dict(data))
    assert err and "Briefing" in err, err


# --- AC-15 ------------------------------------------------------------------

def test_next_step_auto_only_with_green_ampel(inproc):
    """AC-15: Auto-Schritt nur bei auto + phase3_spec + Spec + gruener Ampel."""
    wf, root = inproc.workflow, inproc.root

    briefing_sha = _write_inproc_briefing(root)

    def data(ampel):
        d = {"name": WF, "workflow_type": "feature", "current_phase": "phase3_spec",
             "spec_file": REL_SPEC}
        if ampel is not None:
            d["po_briefing"] = {"file": REL_BRIEFING, "ampel": ampel,
                                "briefing_sha256": briefing_sha}
        return d

    def set_mode(mode):
        (root / "openspec.yaml").write_text(f"autonomy:\n  mode: {mode}\n")
        inproc.reset()

    set_mode("auto")
    assert wf.next_step(data("green")) == AUTO_STEP
    assert wf.next_step(data("red")) == HUMAN_STEP
    assert wf.next_step(data(None)) == HUMAN_STEP
    no_spec = data("green")
    del no_spec["spec_file"]
    assert wf.next_step(no_spec) != AUTO_STEP

    note = wf.status_note(data("green"))
    assert note and AUTO_STEP in note, note
    assert "❗" not in note, "Auto-Fall: keine ❗Du-Pflicht fuer diesen Schritt"

    # Gegenprobe: ausserhalb des Auto-Falls bleibt die ❗Du-Anweisung erhalten.
    red_note = wf.status_note(data("red"))
    assert red_note and HUMAN_STEP in red_note and "❗" in red_note

    set_mode("manual")
    # #1497: gruene Ampel gibt auch im Modus manual selbst frei
    assert wf.next_step(data("green")) == AUTO_STEP
    manual_note = wf.status_note(data("green"))
    assert manual_note and AUTO_STEP in manual_note and "❗" not in manual_note
    red_manual = wf.status_note(data("red"))
    assert red_manual and HUMAN_STEP in red_manual and "❗" in red_manual


# --- AC-16 ------------------------------------------------------------------


# --- AC-17 ------------------------------------------------------------------

def test_herdr_report_next_auto(inproc):
    """AC-17: Auto-Schritt -> tokens.next == "auto"; Freigabe-Schritt -> "approved"."""
    import herdr_bridge  # noqa: PLC0415
    root = inproc.root
    briefing_sha = _write_inproc_briefing(root)

    def report(ampel):
        d = {"name": "feat-470-demo", "current_phase": "phase3_spec",
             "spec_file": REL_SPEC}
        if ampel:
            d["po_briefing"] = {"file": REL_BRIEFING, "ampel": ampel,
                                "briefing_sha256": briefing_sha}
        return herdr_bridge.build_report(d)

    (root / "openspec.yaml").write_text("autonomy:\n  mode: auto\n")
    inproc.reset()
    assert report("green")["tokens"]["next"] == "auto"
    assert report("red")["tokens"]["next"] == "approved"
    assert report(None)["tokens"]["next"] == "approved"

    (root / "openspec.yaml").write_text("autonomy:\n  mode: manual\n")
    inproc.reset()
    assert report("green")["tokens"]["next"] == "auto"  # #1497


# --- AC-18 ------------------------------------------------------------------


# --- AC-19 ------------------------------------------------------------------


# --- AC-20 ------------------------------------------------------------------

def test_check_briefing_content_accepts_ampel_section():
    """AC-20: zusaetzlicher Abschnitt `## Ampel` kippt check_briefing_content nicht."""
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    assert workflow.check_briefing_content(BRIEFING_BASE) is None
    assert workflow.check_briefing_content(_briefing("gruen")) is None
    assert workflow.check_briefing_content(_briefing("rot")) is None
    # Verknuepfung zur neuen Funktion: dasselbe Briefing ist als gruen lesbar.
    assert workflow.parse_ampel(_briefing("gruen")) == "green"


# --- AC-21 ------------------------------------------------------------------

def _run_listener(proj: Path, prompt: str):
    return subprocess.run([sys.executable, str(LISTENER_PY)],
                          input=json.dumps({"prompt": prompt}), capture_output=True,
                          text=True, env={**_env(proj), "OPENSPEC_ACTIVE_WORKFLOW": WF},
                          cwd=str(proj), timeout=60)


# --- AC-22 ------------------------------------------------------------------


# --- Regressionen aus dem Adversary-Dialog (BROKEN, Runde 1) -----------------


def test_regression_f004_parse_ampel_hidden_and_markup_lines():
    """F004: Code-Fences/HTML-Kommentare (auch ungeschlossen) verbergen nichts
    Gruenes; Ampel-Zeilen mit Markdown-Markup zaehlen als Widerspruch."""
    from workflow import parse_ampel  # noqa: PLC0415
    green = "\n## Ampel\n\nAmpel: gruen\n"
    red_cases = {
        "fence unclosed": "```\n" + BRIEFING_BASE + green,
        "tilde fence unclosed": BRIEFING_BASE + "\n~~~\n" + green,
        "fence closed around": BRIEFING_BASE + "\n```" + green + "```\n",
        "comment unclosed": "<!--\n" + BRIEFING_BASE + green,
        "comment around": BRIEFING_BASE + "\n<!--" + green + "-->\n",
        "bold rot": BRIEFING_BASE + "\n**Ampel: rot**\n" + green,
        "bold key rot": BRIEFING_BASE + "\n**Ampel:** rot\n" + green,
        "bullet rot": BRIEFING_BASE + "\n- Ampel: rot, weil\n" + green,
        "star bullet rot": BRIEFING_BASE + "\n* Ampel: rot\n" + green,
        "quote rot": BRIEFING_BASE + "\n> Ampel: rot\n" + green,
        "underscore rot": BRIEFING_BASE + "\n_Ampel_: rot\n" + green,
    }
    for label, text in red_cases.items():
        assert parse_ampel(text) == "red", label
    # Gegenproben: sichtbar eindeutig gruen bleibt gruen.
    assert parse_ampel(BRIEFING_BASE + green) == "green"
    assert parse_ampel(BRIEFING_BASE + "\n<!-- Notiz -->\n" + green) == "green"
    assert parse_ampel(BRIEFING_BASE + "\n```\nbeispiel\n```\n" + green) == "green"
    assert parse_ampel(BRIEFING_BASE + "\n```\nAmpel: rot\n```\n" + green) == "green"


def test_regression_f005_next_step_requires_current_briefing_file(inproc):
    """F005: next_step zeigt den Auto-Schritt nur, wenn die Briefing-Datei zum
    registrierten Hash passt; sonst der normale Freigabe-Schritt mit ❗."""
    wf, root = inproc.workflow, inproc.root
    (root / "openspec.yaml").write_text("autonomy:\n  mode: auto\n")
    inproc.reset()
    sha = _write_inproc_briefing(root)
    data = {"name": WF, "workflow_type": "feature", "current_phase": "phase3_spec",
            "spec_file": REL_SPEC,
            "po_briefing": {"file": REL_BRIEFING, "ampel": "green", "briefing_sha256": sha}}
    assert wf.next_step(dict(data)) == AUTO_STEP

    path = root / REL_BRIEFING
    path.write_text(path.read_text() + "\nNachtrag.\n")
    assert wf.next_step(dict(data)) == HUMAN_STEP
    note = wf.status_note(dict(data))
    assert note and HUMAN_STEP in note and "❗" in note, note

    # Ohne registrierten Hash: ebenfalls kein Auto-Schritt.
    no_hash = dict(data, po_briefing={"file": REL_BRIEFING, "ampel": "green"})
    assert wf.next_step(no_hash) == HUMAN_STEP


# --- Regressionen aus dem Adversary-Dialog (BROKEN, Runde 2) — Ursachen-Fix ---
# Eine Config-Quelle fuer den Auto-Pfad: `workflow.trusted_config()`, Wurzel
# `hook_utils.find_project_root()` (wie bash_gate._writes_effective_config).

_SUB_CONFIGS = ("openspec.yaml", "config.yaml", ".claude/openspec.yaml")


def _cli_in(proj: Path, cwd: Path, args, *, project_dir: bool = False):
    """CLI-Aufruf mit beliebigem cwd; CLAUDE_PROJECT_DIR standardmaessig UNGESETZT."""
    env = _env(proj)
    if not project_dir:
        env.pop("CLAUDE_PROJECT_DIR", None)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args],
                          capture_output=True, text=True, env=env,
                          cwd=str(cwd), timeout=30)


def _verdict(res) -> str:
    m = re.search(r"^AUTO_APPROVE=(\w+)\s*$", res.stdout, re.M)
    assert res.returncode == 0 and m, (res.returncode, res.stdout, res.stderr)
    return m.group(1)


def _sub_config(proj: Path, rel: str, text: str) -> Path:
    sub = proj / "sub"
    target = sub / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    return sub


def test_trusted_config_uses_bash_gate_root(inproc, monkeypatch):
    """trusted_config: dieselbe Wurzel wie bash_gate (hook_utils.find_project_root),
    nur YAML dieser Datei, Fehler → None (Aufrufer fail-closed)."""
    import config_loader  # noqa: PLC0415
    import hook_utils  # noqa: PLC0415
    wf, root = inproc.workflow, inproc.root
    (root / "openspec.yaml").write_text("autonomy:\n  mode: auto\n")
    (root / ".claude" / "settings.local.json").write_text(
        json.dumps({"autonomy": {"mode": "manual"}}))
    inproc.reset()
    seen = []
    real = hook_utils.find_project_root
    monkeypatch.setattr(wf, "find_project_root", lambda: seen.append(1) or real())
    monkeypatch.setattr(config_loader, "find_project_root",
                        lambda: (_ for _ in ()).throw(AssertionError("falsche Wurzel")))
    assert wf.trusted_config() == {"autonomy": {"mode": "auto"}}
    assert seen, "trusted_config muss workflow.find_project_root (hook_utils) nutzen"
    assert wf.find_project_root is not config_loader.find_project_root
    (root / "openspec.yaml").write_text("autonomy: [kaputt\n")
    assert wf.trusted_config() is None
    assert wf.autonomy_mode() == "manual"
    (root / "openspec.yaml").write_text("- liste\n")
    assert wf.trusted_config() is None
    (root / "openspec.yaml").unlink()
    assert wf.trusted_config() == {}


@pytest.fixture
def auto_inproc(tmp_path, monkeypatch):
    """Vollstaendiges Projekt (per CLI registriert) fuer In-Process-Entscheidungen."""
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import config_loader  # noqa: PLC0415
    import hook_utils  # noqa: PLC0415
    import workflow  # noqa: PLC0415

    def enter(proj: Path):
        for k in [k for k in os.environ if k.startswith(("HERDR_", "OPENSPEC_"))]:
            monkeypatch.delenv(k, raising=False)
        monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
        monkeypatch.setenv("HOME", str(proj / "_home"))
        monkeypatch.setenv("OPENSPEC_ACTIVE_WORKFLOW", WF)
        monkeypatch.chdir(proj)
        for mod in (config_loader, hook_utils):
            for obj in vars(mod).values():
                clear = getattr(obj, "cache_clear", None)
                if callable(clear):
                    clear()
        return workflow

    return enter


def _forbid_load_config(monkeypatch):
    """load_config (in config_loader und als hook_utils-Re-Import) zaehlt jeden
    Aufruf und schlaegt fehl."""
    import config_loader  # noqa: PLC0415
    import hook_utils  # noqa: PLC0415
    calls = []

    def boom(*a, **k):
        calls.append(1)
        raise RuntimeError("load_config im Auto-Pfad verboten")

    monkeypatch.setattr(config_loader, "load_config", boom)
    if hasattr(hook_utils, "load_config"):
        monkeypatch.setattr(hook_utils, "load_config", boom)
    return calls


