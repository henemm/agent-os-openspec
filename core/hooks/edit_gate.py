#!/usr/bin/env python3
"""
Edit Gate v3 — Consolidated PreToolUse Hook for Edit|Write

Replaces 17 separate hooks with 1. Sequential short-circuit logic:

1. Protected State Files → BLOCK
1b. Orchestrator-Only Files (settings.json, settings.local.json, active_workflow) → BLOCK
    (Ausnahme #543: settings.json-Aenderung nur an enabledPlugins/extraKnownMarketplaces → weiter)
1c. Path Origin (ausserhalb Projekt/Worktree) → ALLOW
1d. Spec-Freeze: spec_file eines Workflows in Phase >= phase4_approved →
    BLOCK, wenn der Edit den freigegebenen Teil aendert (Teil-Hash, #439;
    Override-Tokens oeffnen das nicht). Muss VOR Schritt 2 stehen, sonst
    winken die Always-Allowed-Regeln "docs/" bzw. ".md" die Spec durch.
2. Always-Allowed (docs, tests, scripts, .md, .json) → ALLOW
3. Not code file → ALLOW
4. Infrastructure (.claude/hooks/, Config-Ergaenzung, im Framework-Repo auch
   core/hooks/) → Override token check
5. Stop-Lock → BLOCK
6. Find workflow for file (affected_files)
7. No workflow → BLOCK
8. Phase < phase6_implement → BLOCK
9. Override token → ALLOW (skip TDD check)
10. RED test artifacts → BLOCK if missing
11. ALLOW

Exit Codes: 0 = allowed, 2 = blocked
"""

import hook_utils
from hook_utils import setup_path, find_project_root, get_tool_input, block, allow, get_active_workflow_name, gate_diagnostics, extract_ac_entries, framework_disabled
setup_path()

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

# --- Defaults (overridable via config.yaml) ---

# Code-Klassifikation: eine Quelle fuer TDD-Gate und Nachweis-Gate (#259).
from hook_utils import CODE_EXTENSIONS, ALWAYS_ALLOWED_DIRS, ALWAYS_ALLOWED_PATTERNS, is_colocated_test_file  # noqa: E402

PROTECTED_STATE_FILES = [
    ".claude/workflows/", "workflow_state.json", "user_override_token.json",
]

# Simulator-Beleg (#447): nur der Erzeuger (scripts/sim_proof.py) schreibt ihn.
# Eng gefasst: Beleg-Datei und Ordner `simulator-run/`, sonst nichts unter docs/artifacts/.
# Parallelkopie in bash_gate.py (PROOF_FILE_PATTERNS).
PROOF_FILE_RE = re.compile(r"(?:^|/)docs/artifacts/[^/]+/simulator-run(?:\.txt|/.*)?$")

# Orchestrator-only files — agents must never touch these directly
ORCHESTRATOR_FILES = [
    ".claude/settings.json",
    ".claude/settings.local.json",
    ".claude/active_workflow",
    ".claude/active_workflows/",  # #1031: Zeiger je Sitzung im Haupt-Ordner
    # #522: Cloud-Startbaustein und Pin — sonst schreibt sich das Modell das Gate weg
    ".claude/cloud_bootstrap.py",
    ".claude/framework_version.json",
]

# Ausnahme von Schritt 1b (#543): nur diese Schluessel der projektlokalen
# `.claude/settings.json` duerfen sich ohne Override aendern (Plugin-Einrichtung).
SETTINGS_PLUGIN_KEYS = ("enabledPlugins", "extraKnownMarketplaces")

INFRASTRUCTURE_DIRS = [".claude/hooks/", ".claude/agents/"]

# Quellverzeichnisse derselben Dateien IM Framework-Repo selbst. In Konsumenten-
# Projekten liegen sie unter .claude/hooks/, hier unter core/hooks/ — ohne diesen
# Eintrag fiel Framework-Wartung durch bis zum "No active workflow"-Block, einer
# Meldung ohne gangbaren Ausweg (#115). Bewusst NICHT in INFRASTRUCTURE_DIRS:
# "core/hooks/" ist zu generisch, um es global zu erzwingen (z.B. React-Hooks
# unter src/core/hooks/). Die Regel gilt nur im nachweislichen Framework-Repo.
FRAMEWORK_SOURCE_DIRS = ["core/hooks/", "core/agents/"]
FRAMEWORK_PLUGIN_NAME = "agent-os-openspec"

IMPL_PHASES = {
    "phase6_implement", "phase6b_adversary", "phase7_validate", "phase8_complete",
}


# --- Config loading (optional, falls back to defaults) ---

def _load_config_values() -> dict:
    """Try to load overrides from config.yaml. Returns empty dict on failure."""
    try:
        from config_loader import load_config
        return load_config()
    except Exception:
        return {}


def _get_config_list(config: dict, section: str, key: str, default: list) -> list:
    return config.get(section, {}).get(key, default)


# --- Helpers ---

_root = find_project_root()


def _measurement_root() -> Path:
    """Working tree to run `git diff` against — the tree actually being worked in.

    `_root` resolves worktrees to the main repo, which is correct for STATE
    (workflow JSONs are shared) but wrong for MEASURING the working tree: from
    inside a worktree it measures a different, usually clean tree, so the delta
    is constantly +0 and the limit never triggers (Issue #96).

    Resolved per call, not at import time, because the worktree context depends
    on CWD.
    """
    worktree_root = hook_utils.find_worktree_root()
    return worktree_root if worktree_root is not None else _root


def _normalized_path(file_path: str) -> str:
    """#545: lexikalisch normalisiert (`//`, `./`, `..`, `~`), `/` als Trenner; Fehler → roh."""
    try:
        return os.path.normpath(os.path.expanduser(file_path)).replace(os.sep, "/")
    except (OSError, RuntimeError, ValueError):
        return file_path


def _path_variants(file_path: str) -> "list[str]":
    """#545: Vergleichsvarianten fuer die Sperren — roh, normalisiert, aufgeloest.

    Sperren treffen bei IRGENDEINER Variante (vergroessert nur die Treffermenge).
    Eine nicht berechenbare Variante entfaellt; die rohe bleibt immer enthalten.
    """
    variants = [file_path, _normalized_path(file_path)]
    try:
        variants.append(str(Path(file_path).expanduser().resolve()).replace(os.sep, "/"))
    except (OSError, RuntimeError, ValueError):
        pass
    return variants


def _skip_release_steps(file_path: str, infra_dirs: list, code_ext: set) -> bool:
    """#545 F001/F002: Freigabe-Schritte 2/2b/3 ueberspringen → Schritt 4 entscheidet.

    True bei Null-Byte im Pfad (Suffix nicht verlaesslich, fail-closed) oder wenn
    ein Symlink den Pfad auf eine Infrastruktur-Code-Datei umlenkt
    (`docs/h -> ../.claude/hooks`, `notes.md -> .claude/hooks/x.py`). Saubere
    Pfade ohne Symlink: False, Verhalten wie bisher. Jeder Fehler: False.
    """
    if "\x00" in file_path:
        return True
    try:
        norm = os.path.abspath(_normalized_path(file_path)).replace(os.sep, "/")
        real = str(Path(file_path).expanduser().resolve()).replace(os.sep, "/")
    except (OSError, RuntimeError, ValueError):
        return False
    return (real != norm and any(d in real for d in infra_dirs)
            and Path(real).suffix.lower() in code_ext)


def _is_outside_project(file_path: str) -> bool:
    """True wenn der aufgelöste Zielpfad weder unter dem Hauptrepo (`_root`)
    noch unter dem aktuellen Worktree liegt (#80).

    Ein echter Git-Worktree kann AUSSERHALB von `_root` liegen -- Standard-
    `git worktree add`-Verhalten, bereits so nachgebildet in
    tests/test_loc_gate_worktree_root_96.py. Eine reine `_root`-Prüfung würde
    deshalb jede Worktree-Sitzung fälschlich als "außerhalb des Projekts"
    einstufen und ihren gesamten Schutz abschalten -- schlimmer als der
    ursprüngliche Fehlalarm. Beide Wurzeln werden deshalb geprüft.

    `Path.resolve()` folgt Symlinks: ein Link, der außerhalb liegt aber nach
    innen zeigt, rutscht dadurch nicht durch (Issue-Anforderung).
    Nicht auflösbare Pfade gelten als "innerhalb" (fail-safe -- die
    bestehenden Prüfungen greifen dann wie bisher, statt sie zu umgehen).
    """
    try:
        resolved = Path(file_path).expanduser().resolve()
    except (OSError, RuntimeError, ValueError):
        return False
    roots = [_root]
    worktree_root = hook_utils.find_worktree_root()
    if worktree_root is not None:
        roots.append(worktree_root)
    for root in roots:
        try:
            root_resolved = root.resolve()
        except (OSError, RuntimeError, ValueError):
            continue
        try:
            if resolved.is_relative_to(root_resolved):
                return False
        except (ValueError, AttributeError):
            if str(resolved).startswith(str(root_resolved) + os.sep):
                return False
    return True


def _read_active_workflow() -> dict | None:
    """Read the active workflow from OPENSPEC_ACTIVE_WORKFLOW env var.

    Falls back to scanning all workflows if env var is not set.
    The .active symlink is intentionally not used — it causes drift in
    parallel sessions where each session has a different active workflow.

    #416: gelesen wird nur aus echter eigener Datei; ein Verweis wirft
    `hook_utils.UnsafeStateError` an den Aufrufer weiter (kein "kein Workflow").
    """
    name = get_active_workflow_name()
    if not name:
        return None
    wf_dir = _root / ".claude" / "workflows"
    wf_file = wf_dir / f"{name}.json"
    if wf_file.exists():
        try:
            return hook_utils.read_state_json(wf_file, _root)
        except (OSError, json.JSONDecodeError):
            pass
    arch = wf_dir / "_archive" / f"{name}.json"
    if arch.exists():
        try:
            return hook_utils.read_state_json(arch, _root)
        except (OSError, json.JSONDecodeError):
            pass
    return None


def _find_workflow_for_file(file_path: str) -> dict | None:
    """Find workflow that owns a file via affected_files match.

    #416: ein unsicherer State wird nicht uebersprungen — ob er die Datei
    besitzt, ist unbekannt; `UnsafeStateError` geht an den Aufrufer.
    """
    wf_dir = _root / ".claude" / "workflows"
    if not wf_dir.exists():
        return None
    rel = file_path
    root_str = str(_root)
    if rel.startswith(root_str):
        rel = rel[len(root_str):].lstrip("/")
    for f in wf_dir.glob("*.json"):
        try:
            data = hook_utils.read_state_json(f, _root)
        except (json.JSONDecodeError, OSError):
            continue
        phase = data.get("current_phase", "phase0_idle")
        if phase in ("phase8_complete", "phase0_idle"):
            continue
        for af in data.get("affected_files", []):
            if rel == af or rel.endswith("/" + af) or af.endswith("/" + rel):
                return data
    return None


def _relative_to_roots(file_path: str) -> str:
    """Strip the main-repo or worktree root prefix from an absolute path.

    Both roots are tried because `_root` resolves a worktree to the main repo
    (correct for shared STATE), while the edited file itself lives under the
    worktree root (same reasoning as `_measurement_root`, #96).
    """
    rel = file_path
    roots = [str(_root)]
    worktree_root = hook_utils.find_worktree_root()
    if worktree_root is not None:
        roots.append(str(worktree_root))
    for root_str in roots:
        if rel.startswith(root_str):
            return rel[len(root_str):].lstrip("/")
    return rel


def _matches_spec_file(data: dict, file_path: str) -> bool:
    """True wenn `data["spec_file"]` auf dieselbe Datei zeigt wie `file_path`.

    Pfad-Matching wie in `_find_workflow_for_file`: beide Seiten relativ zur
    Projektwurzel vergleichen, plus Suffix-Vergleich in beide Richtungen.
    """
    spec = data.get("spec_file")
    if not spec:
        return False
    rel = _relative_to_roots(file_path)
    spec_rel = _relative_to_roots(spec)
    return (
        rel == spec_rel
        or rel.endswith("/" + spec_rel)
        or spec_rel.endswith("/" + rel)
    )


def _find_workflow_by_spec_file(file_path: str) -> dict | None:
    """Findet den Workflow, dessen `spec_file` dem Zielpfad entspricht (#230).

    Vorbild: `_find_workflow_for_file`, aber Matching-Feld ist `spec_file`
    statt `affected_files`. Anders als dort wird `phase8_complete` NICHT
    uebersprungen: genau dort trat der urspruengliche #230-Fall auf (der
    docs-updater fasst die Spec kurz vor/bei Abschluss an). Der aktive
    Workflow wird zuerst geprueft, damit die eigene Sitzung nicht von einem
    fremden Workflow-JSON verdeckt wird.

    Bewusst NICHT ueber `_read_active_workflow()`: die faellt auf
    `_archive/<name>.json` zurueck. Nach `workflow.py finish` bleibt die
    `OPENSPEC_ACTIVE_WORKFLOW`-Env-Var der aufrufenden Shell stehen (ein
    Kindprozess kann sie nicht loeschen) und `resolve_active_workflow()`
    prueft diese dritte Quelle nicht auf Existenz — der Archiv-Fallback
    wuerde einen abgeschlossenen Workflow als aktiv ausgeben und seine Spec
    fuer immer einfrieren. Hier zaehlt deshalb nur eine noch LIVE Datei
    unter `.claude/workflows/`; `_archive/` ist kein Freeze-Ziel mehr
    (auch der Scan unten erfasst es per `glob("*.json")` korrekt nicht).
    `_read_active_workflow()` selbst bleibt unveraendert — andere Aufrufer
    nutzen den Archiv-Fallback absichtlich.

    #416: ein unsicherer State liefert keinen vertrauenswuerdigen `spec_file`
    und wird hier nicht ausgewertet. Laeuft VOR den Always-Allowed-Pfaden —
    Docs muessen zur Bereinigung editierbar bleiben; den Code-Edit blockt
    Schritt 6 in main() mit der Verweis-Meldung.
    """
    _unsafe = (OSError, json.JSONDecodeError, hook_utils.UnsafeStateError)
    name = get_active_workflow_name()
    if name:
        wf_file = _root / ".claude" / "workflows" / f"{name}.json"
        if wf_file.exists():
            try:
                candidate = hook_utils.read_state_json(wf_file, _root)
                if _matches_spec_file(candidate, file_path):
                    return candidate
            except _unsafe:
                pass
    wf_dir = _root / ".claude" / "workflows"
    if not wf_dir.exists():
        return None
    for f in sorted(wf_dir.glob("*.json")):
        try:
            data = hook_utils.read_state_json(f, _root)
        except _unsafe:
            continue
        if _matches_spec_file(data, file_path):
            return data
    return None


def _approved_phases() -> list:
    """PHASES aus workflow.py — dieselbe Quelle wie `_check_po_briefing`.

    Lazy importiert, damit ein Importfehler das Gate nicht lahmlegt; der
    Fallback haelt dieselbe Reihenfolge.
    """
    try:
        from workflow import PHASES
        return list(PHASES)
    except ImportError:
        return [
            "phase0_idle", "phase1_context", "phase2_analyse", "phase3_spec",
            "phase4_approved", "phase5_tdd_red", "phase6_implement",
            "phase6b_adversary", "phase7_validate", "phase8_complete",
        ]


_SPEC_SIM_HINT = "Edit präzisieren oder Write verwenden"


class _SpecSimError(Exception):
    """Neue Fassung der Spec nicht sicher berechenbar (#439, fail-closed)."""


# Obergrenze der simulierten Fassungen (#473 F001): ohne Deckel waechst die
# Variantenmenge bei MultiEdit mit leerem new_string exponentiell und der Hook
# laeuft in den (nicht blockierenden) Timeout. Darueber: fail-closed.
_SPEC_VARIANT_CAP = 64


class _SpecVariantOverflow(_SpecSimError):
    """Mehr als `_SPEC_VARIANT_CAP` moegliche Fassungen — nicht sicher pruefbar."""


# Gesamt-Zeitbudget der Simulation (#473 F001, Runde 2): jede Pruefung, die
# laenger als das (nicht blockierende) Hook-Timeout von 10 s rechnen kann, ist
# ein Durchlass. Ueberschreitung → `_SpecSimTimeout` (fail-closed beim Aufrufer).
_SIM_BUDGET_S = 3.0


class _SpecSimTimeout(_SpecSimError):
    """Zeitbudget `_SIM_BUDGET_S` ueberschritten — nicht sicher pruefbar."""


def _sim_deadline() -> float:
    return time.monotonic() + _SIM_BUDGET_S


def _check_deadline(deadline: "float | None") -> None:
    if deadline is not None and time.monotonic() > deadline:
        raise _SpecSimTimeout(f"Zeitbudget von {_SIM_BUDGET_S:g} s überschritten")


def _spec_tool_name(tool_input: dict) -> str:
    """Tool aus dem stdin-Payload; fehlt es, eindeutig aus den Feldern ableiten."""
    name = str(hook_utils._STDIN_PAYLOAD.get("tool_name") or "")
    if name:
        return name
    kinds = [n for n, key in (("MultiEdit", "edits"), ("Edit", "old_string"),
                              ("Write", "content")) if key in tool_input]
    return kinds[0] if len(kinds) == 1 else ""


def _apply_spec_edit(text: str, edit) -> str:
    """Ein Edit als exakter str.replace; fehlend/mehrdeutig → _SpecSimError."""
    if not isinstance(edit, dict):
        raise _SpecSimError("Edit-Eintrag ist kein Objekt")
    old, new = edit.get("old_string"), edit.get("new_string")
    if not isinstance(old, str) or not old or not isinstance(new, str):
        raise _SpecSimError("old_string/new_string fehlen")
    count = text.count(old)
    if count == 0:
        raise _SpecSimError("old_string kommt in der Datei nicht vor")
    if edit.get("replace_all") is True:
        return text.replace(old, new)
    if count > 1:
        raise _SpecSimError(f"old_string ist mehrdeutig ({count} Fundstellen)")
    return text.replace(old, new, 1)


def _spec_edit_variants(texts: "list[str]", edit,
                        deadline: "float | None" = None) -> "list[str]":
    """Alle plausiblen Ergebnisse eines Edits auf allen bisherigen Varianten.

    Die erste Variante ist der exakte str.replace auf der Hauptfassung (wirft
    bei Zweifel). Bei leerem new_string entfernt Claude Code ggf. auch das
    folgende \\n — diese Fassung wird zusaetzlich simuliert (F002); sie und
    Folgevarianten sind best effort (nicht anwendbar = kommt nicht vor).
    Gleiche Fassungen zaehlen einmal; mehr als `_SPEC_VARIANT_CAP` werfen
    `_SpecVariantOverflow` (#473 F001, fail-closed beim Aufrufer); ist die
    `deadline` (time.monotonic) ueberschritten, wirft `_SpecSimTimeout`.
    """
    _check_deadline(deadline)
    out = [_apply_spec_edit(texts[0], edit)]
    seen = {out[0]}
    for i, text in enumerate(texts):
        _check_deadline(deadline)
        tries = [edit] if i else []
        old = edit.get("old_string")
        if edit.get("new_string") == "" and not old.endswith("\n"):
            tries.append(dict(edit, old_string=old + "\n"))
        for variant in tries:
            try:
                result = _apply_spec_edit(text, variant)
            except _SpecSimError:
                continue
            if result in seen:
                continue
            seen.add(result)
            out.append(result)
            if len(out) > _SPEC_VARIANT_CAP:
                raise _SpecVariantOverflow(
                    f"mehr als {_SPEC_VARIANT_CAP} mögliche Fassungen")
    return out


def _simulate_spec_write(file_path: str, tool_input: dict,
                         deadline: "float | None" = None) -> "tuple[str, list[str]]":
    """(aktueller Inhalt, simulierte neue Fassungen) — jeder Zweifel wirft.

    `deadline` (time.monotonic): ohne Angabe gilt `_SIM_BUDGET_S` ab jetzt.
    """
    if deadline is None:
        deadline = _sim_deadline()
    try:
        current = Path(file_path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise _SpecSimError(f"Datei nicht lesbar: {exc.__class__.__name__}")
    tool = _spec_tool_name(tool_input)
    if tool == "Write":
        content = tool_input.get("content")
        if not isinstance(content, str):
            raise _SpecSimError("Write ohne Inhalt")
        return current, [content]
    if tool == "Edit":
        return current, _spec_edit_variants([current], tool_input, deadline)
    if tool == "MultiEdit":
        edits = tool_input.get("edits")
        if not isinstance(edits, list) or not edits:
            raise _SpecSimError("MultiEdit ohne Edit-Liste")
        variants = [current]
        for edit in edits:
            variants = _spec_edit_variants(variants, edit, deadline)
        return current, variants
    raise _SpecSimError(f"Werkzeug nicht erkennbar ({tool or 'unbekannt'})")


class _SettingsReject(Exception):
    """Plugin-Ausnahme (#543) greift nicht; Nachricht = Grund fuer die Meldung."""


def _no_duplicate_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise _SettingsReject(f"doppelter Schlüssel `{key}`")
        out[key] = value
    return out


def _reject_constant(name):
    raise _SettingsReject(f"ungültiger JSON-Wert {name}")


def _strict_settings_obj(text, label: str) -> dict:
    """Streng parsen: doppelte Schluessel/NaN → Grund; Ergebnis muss ein Objekt sein."""
    if not isinstance(text, str):
        raise _SettingsReject(f"{label}: kein Text")
    try:
        data = json.loads(text, object_pairs_hook=_no_duplicate_keys,
                          parse_constant=_reject_constant)
    except ValueError as exc:
        raise _SettingsReject(f"{label}: kein gültiges JSON ({exc.__class__.__name__})")
    if not isinstance(data, dict):
        raise _SettingsReject(f"{label}: kein JSON-Objekt")
    return data


def _check_plugin_shape(data: dict) -> None:
    """`enabledPlugins`: Text → true/false; `extraKnownMarketplaces`: Werte sind Objekte."""
    plugins = data.get("enabledPlugins", {})
    if not isinstance(plugins, dict) or not all(
            isinstance(k, str) and type(v) is bool for k, v in plugins.items()):
        raise _SettingsReject("`enabledPlugins` muss ein Objekt mit true/false-Werten sein")
    markets = data.get("extraKnownMarketplaces", {})
    if not isinstance(markets, dict) or not all(
            isinstance(v, dict) for v in markets.values()):
        raise _SettingsReject("`extraKnownMarketplaces` muss ein Objekt mit Objekt-Werten sein")


def _settings_versions(file_path: str, tool_input: dict) -> "tuple[dict, list]":
    """(bisheriges Objekt, neue Fassungen als Text); neue Datei nur per Write."""
    if not os.path.lexists(file_path):
        content = tool_input.get("content")
        if _spec_tool_name(tool_input) != "Write" or not isinstance(content, str):
            raise _SettingsReject("neue Datei nur per Write mit Inhalt")
        return {}, [content]
    try:
        current, variants = _simulate_spec_write(file_path, tool_input)
    except _SpecSimError as exc:
        raise _SettingsReject(f"neue Fassung nicht sicher berechenbar ({exc})")
    return _strict_settings_obj(current, "bisherige Datei"), variants


def _settings_plugin_change_reason(file_path: str, tool_input: dict) -> "str | None":
    """#543: None, wenn die Bearbeitung nur `SETTINGS_PLUGIN_KEYS` aendert.

    Sonst ein kurzer Grund. Jeder Fehler oder Zweifel ergibt einen Grund
    (fail-closed): Symlink, falscher Pfad, kaputtes/doppeltes JSON, falsche
    Form der Plugin-Schluessel, Aenderung an einem anderen Schluessel.
    """
    try:
        file_path = os.path.expanduser(file_path)
        if (not os.path.isabs(file_path) or os.path.normpath(file_path) != file_path
                or "//" in file_path or file_path.endswith(os.sep)):
            return ("Pfad nicht eindeutig (nur sauberer absoluter Pfad ohne `..`, "
                    "`./`, `//` oder abschließenden `/`)")
        if os.path.islink(file_path):
            return "Symlink wird nicht ausgenommen"
        given, real = Path(file_path), Path(file_path).resolve()
        for p in (given, real):
            if p.name != "settings.json" or p.parent.name != ".claude":
                return "Pfad ist nicht `.claude/settings.json`"
        current, variants = _settings_versions(file_path, tool_input)

        def rest(d: dict) -> "dict":
            return {k: v for k, v in d.items() if k not in SETTINGS_PLUGIN_KEYS}

        before = rest(current)
        for text in variants:
            new = _strict_settings_obj(text, "neue Fassung")
            _check_plugin_shape(new)
            after = rest(new)
            if json.dumps(before, sort_keys=True) != json.dumps(after, sort_keys=True):
                changed = sorted(k for k in set(before) | set(after)
                                 if json.dumps(before.get(k), sort_keys=True)
                                 != json.dumps(after.get(k), sort_keys=True)
                                 or (k in before) != (k in after))
                return "geändert: " + ", ".join(f"`{k}`" for k in changed)
        return None
    except _SettingsReject as exc:
        return str(exc)
    except Exception as exc:  # fail-closed: jeder unerwartete Fehler sperrt
        return f"nicht sicher prüfbar ({exc.__class__.__name__})"


def _check_spec_freeze(workflow: dict, file_path: str, tool_input: dict) -> None:
    """Schritt 1d (#439): blockt Aenderungen am freigegebenen Teil der Spec.

    Legacy-Briefing (nur Gesamt-Hash) → Gesamt-Freeze bis `set-briefing`
    migriert. Sonst Teil-Hash aktuell vs. simuliert: gleich → zurueck an
    main() (weitere Pruefungen), verschieden → Block. Kein Override-Ausweg.
    """
    name = workflow.get("name", "unknown")
    phase = workflow.get("current_phase", "")
    where = f"{Path(file_path).name}, Workflow {name}, Phase {phase}"
    backstep = ("→ Änderung am Freigegebenen: `workflow.py phase phase3_spec`, neues "
                "Briefing, neue Freigabe. 'override' öffnet den Spec-Freeze nicht (#439).")
    entry = workflow.get("po_briefing")
    if isinstance(entry, dict) and entry.get("file") and not entry.get("spec_frozen_sha256"):
        block("BLOCKED: Freigegebene Spec mit altem Briefing-Stempel (nur Gesamt-Hash) "
              f"— jede Änderung ist gesperrt ({where}).\n"
              "→ Erst `workflow.py set-briefing <pfad>` ausführen (migriert den Stempel), "
              "danach sind Änderungen an beweglichen Teilen erlaubt.\n" + backstep)
    try:
        deadline = _sim_deadline()
        current, variants = _simulate_spec_write(file_path, tool_input, deadline)
        before = hook_utils.frozen_spec_sha256(current)
        changed = False
        for v in variants:
            _check_deadline(deadline)
            if hook_utils.frozen_spec_sha256(v) != before:
                changed = True
                break
    except _SpecSimError as exc:
        block(f"BLOCKED: Spec-Freeze ({where}): neue Fassung nicht sicher berechenbar "
              f"— {exc}. {_SPEC_SIM_HINT}.")
    if changed:
        block(f"BLOCKED: Das ändert, was freigegeben wurde ({where}).\n" + backstep + "\n"
              "→ Ohne Token änderbar sind nur: Frontmatter, `- Test:`-Zeilen im "
              "AC-Abschnitt, Known Limitations, Implementation Details, Test Plan, "
              "Changelog, Approval.")


# Grenzen fuer den Config-Schritt (#473 F001, Runde 2): darueber wird nicht
# simuliert, sondern fail-closed als Treffer gewertet. 256 KiB = Probe-Grenze von
# `config_loader.is_plugin_config_text` (dahinter nur Regex auf den Anfang).
_CONFIG_MAX_BYTES = 256 * 1024
_CONFIG_MAX_EDITS = 20


def _user_settings_hit(file_path: str) -> bool:
    """Schritt 0a (#481): Ziel ist `~/.claude/settings.json` bzw. `settings.local.json`? Fehler: kein Treffer."""
    try:
        from config_loader import user_settings_paths, config_path_hit
        return config_path_hit(file_path, user_settings_paths())
    except Exception:
        return False


def _display_only_config_edit(file_path: str, tool_input: dict, deadline: float) -> bool:
    """Schritt 0a (#622): aendert Edit/Write/MultiEdit nur Anzeige-Abschnitte der WIRKSAMEN Config?

    Nur fuer die bestehende Datei `find_config_file(_root)` (Anlegen einer
    vorrangigen Config, App-config.yaml ohne Plugin-Block: nie). JEDE simulierte
    Fassung muss `display_only_change` bestehen; die Root-`config.yaml` muss
    zudem Plugin-Config bleiben, sonst wuerde eine nachrangige Config wirksam.
    Jeder Zweifel (Simulation, Groessen-/Edit-/Varianten-/Zeitdeckel, Lesefehler,
    Ausnahme) → False, d.h. Treffer wie bisher (fail-closed).
    """
    try:
        from config_loader import (config_path_hit, display_only_change,
                                   find_config_file, is_plugin_config_text)
        effective = find_config_file(_root)
        if effective is None or not effective.is_file() \
                or not config_path_hit(file_path, [effective]):
            return False
        if effective.stat().st_size > _CONFIG_MAX_BYTES:
            return False
        edits = tool_input.get("edits")
        if isinstance(edits, list) and len(edits) > _CONFIG_MAX_EDITS:
            return False
        old, contents = _simulate_spec_write(str(effective), tool_input, deadline)
        must_stay_plugin = effective == _root / "config.yaml"
        for content in contents:
            if not isinstance(content, str) \
                    or len(content.encode("utf-8", "surrogatepass")) > _CONFIG_MAX_BYTES:
                return False
            if time.monotonic() > deadline or not display_only_change(old, content):
                return False
            if must_stay_plugin and not is_plugin_config_text(content):
                return False
        return bool(contents) and time.monotonic() <= deadline
    except Exception:
        return False


def _config_edit_hit(file_path: str, tool_input: dict) -> "bool | str":
    """Schritt 0a (#473): trifft das Ziel die geschuetzte Config-Pfadmenge?

    Ziel in der Menge → True, ausser alle Fassungen aendern an der bereits
    wirksamen Config nur Anzeige-Abschnitte (#622, `_display_only_config_edit`). Sonst zaehlt der Inhalt nur
    fuer die Root-`config.yaml` ohne Plugin-Block (#372): Write → `content`,
    Edit/MultiEdit → simulierte Fassungen, jede Variante zaehlt. Simulation
    scheitert → Edit scheitert ohnehin → kein Treffer. Nicht sicher pruefbar
    (Datei, Write-Inhalt oder Fassung > `_CONFIG_MAX_BYTES`, MultiEdit mit mehr
    als `_CONFIG_MAX_EDITS` Edits, Varianten-Deckel, Zeitbudget `_SIM_BUDGET_S`)
    → Grund als str, zaehlt als Treffer (fail-closed). Jeder andere Fehler in
    der Pfadermittlung: kein Treffer (fail-open, wie bash_gate #410).
    """
    try:
        from config_loader import protected_config_paths, config_path_hit, is_plugin_config_text
        deadline = _sim_deadline()
        if config_path_hit(file_path, protected_config_paths(_root)):
            # #622: nur Anzeige-Abschnitte der bereits wirksamen Config → kein Treffer.
            return not _display_only_config_edit(file_path, tool_input, deadline)
        app_config = _root / "config.yaml"
        if not config_path_hit(file_path, [app_config]):
            return False
        limit = f"{_CONFIG_MAX_BYTES // 1024} KiB"
        if _spec_tool_name(tool_input) == "Write":
            content = tool_input.get("content")
            if isinstance(content, str) \
                    and len(content.encode("utf-8", "surrogatepass")) > _CONFIG_MAX_BYTES:
                return f"Write-Inhalt größer als {limit}"
            contents = [content]
        else:
            if not app_config.is_file():
                return False
            if app_config.stat().st_size > _CONFIG_MAX_BYTES:
                return f"App-config.yaml größer als {limit}"
            edits = tool_input.get("edits")
            if isinstance(edits, list) and len(edits) > _CONFIG_MAX_EDITS:
                return f"MultiEdit mit mehr als {_CONFIG_MAX_EDITS} Edits"
            try:
                contents = _simulate_spec_write(str(app_config), tool_input, deadline)[1]
            except (_SpecVariantOverflow, _SpecSimTimeout) as exc:
                return str(exc)
            except _SpecSimError:
                return False
        for content in contents:
            if isinstance(content, str) and len(content) > _CONFIG_MAX_BYTES:
                return f"neue Fassung größer als {limit}"
            if time.monotonic() > deadline:
                return f"Zeitbudget von {_SIM_BUDGET_S:g} s überschritten"
            if is_plugin_config_text(content):
                return True
        return False
    except Exception:
        return False


def _has_override_token(workflow_name: str = None) -> bool:
    try:
        from override_token import has_valid_token
        return has_valid_token(workflow_name)
    except ImportError:
        return False


def _is_framework_repo() -> bool:
    """True, wenn das Projekt das agent-os-openspec-Repo SELBST ist.

    Erkennung ueber den Plugin-Marker, nicht ueber die blosse Existenz von
    core/hooks/: ein fremdes Plugin oder ein Projekt mit gleichnamigem
    Verzeichnis darf die Sonderregel nicht ausloesen (#115).
    """
    marker = _root / ".claude-plugin" / "plugin.json"
    try:
        return json.loads(marker.read_text()).get("name") == FRAMEWORK_PLUGIN_NAME
    except (OSError, json.JSONDecodeError, AttributeError):
        return False


def _framework_impl_workflow_active() -> bool:
    """Laeuft im Framework-Repo ein Workflow ab phase6 (Spec freigegeben)? (#322)

    Dann entfaellt fuer core/hooks/ und core/agents/ die zusaetzliche Override-
    Pflicht; Phase, RED-Artefakte, AC- und LoC-Pruefung gelten wie bei jedem Code.
    """
    try:
        workflow = _read_active_workflow()
    except hook_utils.UnsafeStateError as exc:
        block(f"BLOCKED: {exc}")  # #416: kein vertrauenswuerdiger State
    return bool(workflow) and workflow.get("current_phase") in IMPL_PHASES


def _infrastructure_dirs(config: dict) -> list:
    """Infrastruktur-Verzeichnisse: Defaults + Config-Ergaenzung + Framework-Quellen.

    Die Projekt-Config ERGAENZT nur — sie kann .claude/hooks/ nicht abwaehlen.
    Sonst koennte ein Projekt den Kern-Schutz per Config-Zeile aushebeln.
    """
    dirs = list(INFRASTRUCTURE_DIRS)
    extra = _get_config_list(config, "strict_code_gate", "infrastructure_dirs", [])
    if _is_framework_repo():
        extra = list(extra) + FRAMEWORK_SOURCE_DIRS
    for d in extra:
        if d not in dirs:
            dirs.append(d)
    return dirs



# --- S2: Acceptance Criteria check ---

def _check_acceptance_criteria(workflow: dict, file_path: str = None) -> str | None:
    """Block phase6 edits if spec has no valid AC-N acceptance criteria.

    Repo-Scoping: liegt `file_path` ausserhalb von Worktree- und Hauptrepo-
    Wurzel, greift der Check nicht (return None). Ohne `file_path` (direkter
    Aufruf, z.B. Unit-Test) entfaellt das Scoping. Spec-Aufloesung: eine im
    Worktree vorhandene Spec gewinnt vor dem Hauptrepo (dort ist der
    Arbeitsstand). AC-Erkennung ueber die geteilte hook_utils.extract_ac_entries.
    """
    try:
        from hook_utils import _find_worktree_root
        wt = _find_worktree_root()
    except Exception:
        wt = None

    # Repo-Pfad-Scoping: nur Pfade innerhalb Worktree- oder Hauptrepo-Wurzel
    # werden geprueft. Nicht auflösbarer Pfad → fail-safe: nicht blocken.
    if file_path:
        try:
            resolved = Path(file_path).expanduser().resolve()
            roots = [_root.resolve()]
            if wt is not None:
                roots.append(wt.resolve())
            inside = any(
                resolved == r or str(resolved).startswith(str(r) + os.sep)
                for r in roots
            )
            if not inside:
                return None
        except (OSError, RuntimeError, ValueError):
            return None

    spec_file = workflow.get("spec_file")
    if not spec_file:
        return None
    # Worktree gewinnt vor Hauptrepo (Vorbild: _is_stop_locked()).
    spec_path = (wt / spec_file) if (wt is not None and (wt / spec_file).exists()) else (_root / spec_file)
    if not spec_path.exists():
        return None

    # Legacy-Stichtag: Spec erstellt vor ac_format_required_since → durchlassen
    try:
        from config_loader import get_ac_format_required_since
        cutoff = get_ac_format_required_since()
        if cutoff:
            from datetime import datetime, timezone
            mtime = spec_path.stat().st_mtime
            created_dt = datetime.fromtimestamp(mtime, tz=timezone.utc)
            cutoff_dt = datetime.fromisoformat(cutoff).replace(tzinfo=timezone.utc)
            if created_dt < cutoff_dt:
                return None  # Legacy-Spec: durchlassen
    except Exception:
        pass

    content = spec_path.read_text()
    if "## Acceptance Criteria" not in content:
        return ("BLOCKED: Spec missing '## Acceptance Criteria' section. "
                "Add AC-1, AC-2, ... entries before implementing.")

    # Section-gebundene AC-Erkennung (geteilte Funktion). Leere Liste trotz
    # vorhandener Section = keine echten AC-N-Deklarationen.
    entries = extract_ac_entries(content)
    if not entries:
        return ("BLOCKED: '## Acceptance Criteria' has no AC-N entries. "
                "Format: '- **AC-1:** Given ... / When ... / Then ...'")

    # Längencheck: jeder AC-Eintrag muss ≥ 30 Zeichen Beschreibungstext haben
    for label, desc, raw in entries:
        desc = desc.strip()
        if len(desc) < 30:
            return (
                f"BLOCKED: AC entry too short ({len(desc)} chars): '{desc[:50]}'\n"
                "Each AC must have ≥ 30 chars of description text."
            )
    return None


def _loc_diff_base(root: Path) -> str:
    """Return the diff base for the LoC measurement.

    During a merge the working tree is compared against MERGE_HEAD, so changes
    pulled in by the merge do not count (#1654). A rebase stays at HEAD.
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "-q", "--verify", "MERGE_HEAD"],
            cwd=str(root), capture_output=True, text=True, timeout=5
        )
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return "HEAD"
    sha = result.stdout.strip()
    if result.returncode == 0 and sha:
        return sha
    return "HEAD"


# --- S3: LoC delta check ---

def _check_loc_delta(config: dict, workflow: dict) -> str | None:
    """Block when uncommitted LoC delta exceeds the project limits.

    Only ADDED lines count (not added+deleted) and production code is counted
    separately from test code, each against its own threshold (Issue #94).
    """
    from config_loader import (get_scope_loc_config, get_scope_test_loc_config,
                               with_default_loc_excludes)
    max_loc, exclude_patterns = get_scope_loc_config()
    max_test_loc, test_patterns = get_scope_test_loc_config()
    # Explicitly passed config values win over the loaded project config.
    scope = (config or {}).get("scope_guard", {})
    if "max_loc_delta" in scope:
        max_loc = int(scope["max_loc_delta"])
    if "loc_exclude_patterns" in scope:
        exclude_patterns = with_default_loc_excludes(
            list(scope["loc_exclude_patterns"]), scope)
    if "max_test_loc_delta" in scope:
        max_test_loc = int(scope["max_test_loc_delta"])
    if "test_path_patterns" in scope:
        test_patterns = list(scope["test_path_patterns"])
    max_loc = int(workflow.get("loc_limit_override") or max_loc)
    max_test_loc = int(workflow.get("test_loc_limit_override") or max_test_loc)
    try:
        result = subprocess.run(
            ["git", "diff", _loc_diff_base(_measurement_root()), "--numstat"],
            cwd=str(_measurement_root()), capture_output=True, text=True, timeout=5
        )
        prod_total = 0
        test_total = 0
        for line in result.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) < 3:
                continue
            file_name = parts[2]
            if any(re.search(p, file_name) for p in exclude_patterns):
                continue
            added = int(parts[0]) if parts[0].isdigit() else 0
            if any(re.search(p, file_name) for p in test_patterns):
                test_total += added
            else:
                prod_total += added
        if prod_total > max_loc or test_total > max_test_loc:
            # Gemessen wird im Worktree, die Grenzen kommen aus dem Hauptrepo.
            # Ohne diesen Zusatz sah ein wirkungsloser Config-Eintrag im Worktree
            # aus wie ein eigener Tippfehler (Issue #153).
            from config_loader import config_source_note
            source = config_source_note()
            return ("BLOCKED: LoC delta exceeds limit — "
                    f"Produktiv {prod_total}/{max_loc}, "
                    f"Tests {test_total}/{max_test_loc}. "
                    "Split the change or: workflow.py set-field loc_limit_override <N> "
                    "(Produktiv) / test_loc_limit_override <N> (Tests) "
                    + (f"[{source}] " if source else "")
                    + gate_diagnostics(workflow, delta=f"+{prod_total}", limit=max_loc))
        # Store current delta for status display — write directly to the active
        # workflow JSON (no .active symlink; resolution is env/settings only).
        # Deliberately `_root`, not `_measurement_root()`: the value is measured
        # in the worktree but belongs in the SHARED state in the main repo, where
        # all workflow JSONs live (Issue #96 — measurement and state are split).
        try:
            name = get_active_workflow_name()
            if name:
                wf_dir = _root / ".claude" / "workflows"
                target = wf_dir / f"{name}.json"
                if target.exists():
                    import tempfile
                    # #416: Fund wirft → except unten, kein Zurueckschreiben
                    data = hook_utils.read_state_json(target, _root)
                    data["loc_delta_current"] = f"+{prod_total}"
                    data["loc_delta_test_current"] = f"+{test_total}"
                    fd, tmp = tempfile.mkstemp(dir=str(target.parent), suffix=".tmp")
                    with os.fdopen(fd, "w") as f:
                        json.dump(data, f, indent=2)
                    os.rename(tmp, str(target))
        except Exception:
            pass
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return None


# --- Main ---

def main():
    tool_input = get_tool_input()
    file_path = tool_input.get("file_path", "")
    # #440: Muell-Payload (Zahl, Liste, null) → kein Pfad, kein Schreibziel
    if not isinstance(file_path, str) or not file_path:
        allow()

    # 0a. Wirksame Gate-Config (#473): Schutz, kein Workflow-Zwang — gilt wie
    #     bash_gate 1b auch bei framework_disabled() und ohne Workflow; Ausweg nur
    #     der Override-Token. Steht vor 1c/2/3, sonst winkt "kein Code" YAML durch.
    #     #481: dazu die persoenlichen Claude-Einstellungen (Autonomie-Schalter).
    if _user_settings_hit(file_path) \
            and not (_has_override_token("__infra__") or _has_override_token()):
        block(
            "BLOCKED: Schreibzugriff auf die persoenlichen Claude-Einstellungen "
            "(~/.claude/settings.json / settings.local.json) — dort steht der "
            "Autonomie-Schalter OPENSPEC_AUTONOMY (#481).\n"
            "→ Bewusst gewollt? User tippt 'override' (gilt 1 h, protokolliert in "
            ".claude/user_override_token.json)."
        )
    config_hit = _config_edit_hit(file_path, tool_input)
    if config_hit and not (_has_override_token("__infra__") or _has_override_token()):
        overflow = (
            f"→ Grund: {config_hit} — ob die Änderung an der App-config.yaml einen "
            "Plugin-Block einfügt, ist nicht sicher prüfbar (fail-closed). In "
            f"kleinere Edits aufteilen (höchstens {_CONFIG_MAX_EDITS} je MultiEdit, "
            f"Datei und Inhalt höchstens {_CONFIG_MAX_BYTES // 1024} KiB).\n"
        ) if isinstance(config_hit, str) else ""
        block(
            "BLOCKED: Schreibzugriff auf die wirksame Gate-Config (Kill-Switches) "
            "oder Anlegen einer vorrangigen Config.\n" + overflow +
            "→ Aenderungen gehoeren in die Worktree-Kopie und wirken nach dem Merge.\n"
            "→ Bewusst gewollt? User tippt 'override' (gilt 1 h, protokolliert in "
            ".claude/user_override_token.json)."
        )

    # 0. Dieses Projekt arbeitet ohne den Workflow (#132). Vor allem anderen
    #    ausser dem Config-Schutz (0a), denn dieses Gate IST der Workflow-Zwang —
    #    auch seine Schritte 1/1b schuetzen nur Zustand, den es ohne Workflow nicht gibt.
    if framework_disabled():
        allow()

    config = _load_config_values()

    # Configurable lists with defaults
    code_ext = set(_get_config_list(config, "strict_code_gate", "code_extensions", list(CODE_EXTENSIONS)))
    allowed_dirs = _get_config_list(config, "strict_code_gate", "always_allowed_dirs", ALWAYS_ALLOWED_DIRS)
    allowed_patterns = _get_config_list(config, "strict_code_gate", "always_allowed_patterns", ALWAYS_ALLOWED_PATTERNS)

    # #545: Sperren (1, 1b, 4) vergleichen jede Schreibweise (roh/normpath/resolve).
    _variants = _path_variants(file_path)

    # 1. Protected state files
    for pf in PROTECTED_STATE_FILES:
        if any(pf in v for v in _variants):
            block(f"BLOCKED: Protected state file: {pf}")
    # Beleg (#447): normpath ODER aufgeloester Pfad (#448, Symlink-Ordner); nie nur einer,
    # sonst verliert ein Projekt mit Symlink-`docs/artifacts` den Schutz.
    try:
        _proof_real = str(Path(file_path).expanduser().resolve()).replace(os.sep, "/")
    except (OSError, RuntimeError, ValueError):
        _proof_real = ""
    if PROOF_FILE_RE.search(os.path.normpath(file_path).replace(os.sep, "/")) \
            or (_proof_real and PROOF_FILE_RE.search(_proof_real)):
        block("BLOCKED: Simulator-Beleg (#447) — nur der Erzeuger schreibt ihn "
              "(scripts/sim.sh test-proof).")

    # 1b. Orchestrator-only files (checked before json$ always-allowed pattern)
    #     Exception (#48): the GLOBAL user config under ~/.claude/ is not a
    #     project file — the orchestrator lock only protects project-local
    #     settings. Applies EXACTLY to ~/.claude/..., not ~/some-project/.claude/...
    _home_claude = (Path.home() / ".claude").resolve()
    try:
        _resolved_fp = Path(file_path).expanduser().resolve()
    except (OSError, RuntimeError, ValueError):
        _resolved_fp = Path(file_path)
    try:
        _under_home_claude = _resolved_fp.is_relative_to(_home_claude)
    except (ValueError, AttributeError):
        _under_home_claude = str(_resolved_fp).startswith(str(_home_claude) + os.sep)
    if not _under_home_claude:
        for of in ORCHESTRATOR_FILES:
            if not any(of in v for v in _variants):
                continue
            # #543: reine Plugin-Einrichtung in settings.json → Block auslassen
            # (Schritt 2 erlaubt .json). Vor dem Token, damit er nicht verbraucht wird.
            plugin_reason = None
            if of == ".claude/settings.json":
                plugin_reason = _settings_plugin_change_reason(file_path, tool_input)
                if plugin_reason is None:
                    continue
            # Valid user override token releases the file (#48) — same
            # mechanism / consume behaviour as the infrastructure step below.
            if _has_override_token("__infra__") or _has_override_token():
                allow()
            exception = (
                "→ Ausnahme (#543): Änderungen nur an `enabledPlugins` und "
                "`extraKnownMarketplaces` sind erlaubt — hier nicht erfüllt: "
                f"{plugin_reason}.\n"
            ) if plugin_reason else ""
            block(
                f"BLOCKED: {Path(of).name} ist Orchestrator-Domäne — nie direkt bearbeiten.\n"
                + exception +
                "→ Blocker im Report an den Orchestrator zurückmelden.\n"
                "→ Andere Änderungen nur mit Override (User tippt „override“)."
            )

    # 1c. Path origin (#80): a target outside the project is not project code
    # -- the strict code gate (steps 2 onward) protects THIS project's source,
    # not an arbitrary throwaway path elsewhere on disk (e.g. a scratch file
    # far outside any repo). Runs AFTER the protected-state/orchestrator
    # checks above, which keep their existing priority even for an outside
    # path, and BEFORE every other check below.
    if _is_outside_project(file_path):
        allow()

    # 1d. Spec-Freeze nach Freigabe (#230, Teil-Freeze #439): ab
    # phase4_approved darf nur noch der bewegliche Teil der Spec geaendert
    # werden. Verglichen wird der Teil-Hash der aktuellen Datei mit dem der
    # simulierten neuen Fassung; Override-Tokens oeffnen diesen Schritt NICHT.
    # Muss VOR Schritt 2/2b stehen: "docs/" und r"\.md$" wuerden die Spec
    # sonst bedingungslos durchwinken. Gleicher Teil-Hash → weiter mit 2ff.
    spec_workflow = _find_workflow_by_spec_file(file_path)
    if spec_workflow is not None:
        _phases = _approved_phases()
        _phase = spec_workflow.get("current_phase", "phase0_idle")
        if _phase in _phases and _phases.index(_phase) >= _phases.index("phase4_approved"):
            try:
                _check_spec_freeze(spec_workflow, file_path, tool_input)
            except Exception as exc:  # fail-closed: Absturz (Exit 1) liesse durch
                block("BLOCKED: Spec-Freeze-Pruefung fehlgeschlagen "
                      f"({exc.__class__.__name__}) — {_SPEC_SIM_HINT}.")

    # 2. Always-allowed directories (component match — avoids false positives
    # when project folder names happen to contain "test/" etc.)
    # #545: nur die normalisierte Variante — sonst gibt `tests/../.claude/hooks/x.py`
    # den Pfad ueber die Komponente `tests` frei, bevor Schritt 4 laeuft.
    # F001/F002: Symlink auf Infrastruktur-Code oder Null-Byte → 2/2b/3 auslassen.
    _release = not _skip_release_steps(file_path, _infrastructure_dirs(config), code_ext)
    _file_parts = set(Path(_normalized_path(file_path)).parts)
    for d in allowed_dirs:
        if _release and d.rstrip("/") in _file_parts:
            allow()

    # 2b. Always-allowed patterns (#545: ebenso normalisiert — `README/../x.py`)
    for p in allowed_patterns:
        if _release and re.search(p, _normalized_path(file_path), re.IGNORECASE):
            allow()

    # 3. Not a code file
    ext = Path(file_path).suffix.lower()
    if _release and ext not in code_ext:
        allow()

    # 4. Infrastructure file
    for infra in _infrastructure_dirs(config):
        if any(infra in v for v in _variants):
            if _has_override_token("__infra__") or _has_override_token():
                allow()
            if infra in FRAMEWORK_SOURCE_DIRS and _framework_impl_workflow_active():
                break  # #322: laufender Workflow ab phase6 ersetzt den Override
            block(
                f"BLOCKED: Infrastruktur-Datei ({infra}) — Aenderungen an Gates/Agenten "
                "brauchen eine ausdrueckliche Freigabe.\n"
                "→ Regulaerer Weg: User tippt 'override' (gilt 1 h, protokolliert in "
                ".claude/user_override_token.json).\n"
                "→ Nicht per Bash/sed umgehen: der Umweg ist kein Freibrief, sondern "
                "ein Fehler."
            )

    # 5. Stop-lock
    if hook_utils.is_stop_locked(_root):
        block(f"BLOCKED: Stop-lock active. "
              f"{hook_utils.stop_lock_state(_root)[1]}".rstrip())

    # 5b. Testdatei neben dem Code (#335: `foo_test.go`, `x.test.ts`) — erst NACH
    # Infrastruktur (4) und Stop-Lock (5): ein Testname macht einen Hook nicht frei.
    if is_colocated_test_file(file_path):
        allow()

    # 6. Find workflow for file. #416: unsicherer State (Verweis) = keine
    # Freigabe — blocken vor Override-, Phase- und TDD-Pruefung.
    try:
        workflow = _read_active_workflow()
        if not workflow:
            workflow = _find_workflow_for_file(file_path)
    except hook_utils.UnsafeStateError as exc:
        block(f"BLOCKED: {exc}")

    # 7. No workflow — same override fallback as the infrastructure check in
    # step 4. Without it, a valid global override runs into a dead end in
    # every worktree session where framework self-detection fails (#232).
    if not workflow:
        if _has_override_token("__infra__") or _has_override_token():
            allow()
        block(f"BLOCKED: No active workflow for {Path(file_path).name}. Start with /context. "
              + gate_diagnostics())

    phase = workflow.get("current_phase", "phase0_idle")
    wf_name = workflow.get("name", "unknown")

    # 8. Phase check
    if phase not in IMPL_PHASES:
        if not _has_override_token(wf_name):
            block(f"BLOCKED: Phase {phase} does not allow code edits. Need phase6_implement+. "
                  + gate_diagnostics(workflow))

    # 9. Override token skips TDD check
    if _has_override_token(wf_name):
        allow()

    # 10. RED test artifacts
    if phase in IMPL_PHASES:
        # Feature fast-track: TDD gate configurable via openspec.yaml → fast_track.require_tdd.
        # Rueckfall auf den alten Schluessel bug_fix.require_tdd (ein Release lang, #333).
        is_fast = workflow.get("workflow_type") == "feature-fast"
        fast_cfg = config.get("fast_track") or {}
        legacy_cfg = config.get("bug_fix") or {}
        if isinstance(fast_cfg, dict) and "require_tdd" in fast_cfg:
            require_tdd = fast_cfg["require_tdd"]
        elif isinstance(legacy_cfg, dict):
            require_tdd = legacy_cfg.get("require_tdd", False)
        else:
            require_tdd = False
        if not (is_fast and not require_tdd):
            red_done = workflow.get("red_test_done", False) or workflow.get("ui_test_red_done", False)
            if not red_done:
                red_arts = [a for a in workflow.get("test_artifacts", [])
                           if a.get("phase") == "phase5_tdd_red"]
                if not red_arts:
                    block("BLOCKED: No RED test artifacts. Run /tdd-red first. "
                          + gate_diagnostics(workflow))

    # 10b. Acceptance Criteria check (S2)
    ac_error = _check_acceptance_criteria(workflow, file_path)
    if ac_error:
        block(ac_error)

    # 10c. LoC delta check (S3)
    loc_error = _check_loc_delta(config, workflow)
    if loc_error:
        block(loc_error)

    # 11. Allow
    allow()


if __name__ == "__main__":
    main()
