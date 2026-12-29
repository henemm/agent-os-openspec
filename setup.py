#!/usr/bin/env python3
"""
OpenSpec Framework - Setup Tool

Installs and configures the OpenSpec framework for a new project.

Usage:
    python3 setup.py /path/to/project [--module home-assistant]
    python3 setup.py /path/to/project --update
    python3 setup.py --help

This tool:
1. Creates .claude/ directory structure
2. Copies core hooks and commands
3. Optionally installs module-specific components
4. Generates settings.json with hook configuration
5. Creates initial docs/ structure
6. Can update existing installations with --update
"""

import argparse
import copy
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from datetime import datetime
import hashlib


FRAMEWORK_ROOT = Path(__file__).parent


def _read_plugin_version() -> str:
    plugin_json = FRAMEWORK_ROOT / ".claude-plugin" / "plugin.json"
    if plugin_json.exists():
        try:
            return json.loads(plugin_json.read_text()).get("version", "3.0.0")
        except Exception:
            pass
    return "3.0.0"


FRAMEWORK_VERSION = _read_plugin_version()
CORE_DIR = FRAMEWORK_ROOT / "core"
MODULES_DIR = FRAMEWORK_ROOT / "modules"
TEMPLATES_DIR = FRAMEWORK_ROOT / "templates"
SCRIPTS_DIR = FRAMEWORK_ROOT / "scripts"

# Alias-Inhalt hat genau eine Quelle (Issue #150). Dieselben Funktionen nutzt
# das SessionStart-Banner, um veraltete Kopien zu erkennen — zwei Fassungen
# derselben Logik wuerden auseinanderlaufen und der Banner meldete falsch.
sys.path.insert(0, str(CORE_DIR / "hooks"))
from alias_sync import (  # noqa: E402
    ALIAS_MARKER,
    _read_or_none,
    alias_content,
    embeds_full_skill,
    is_alias_file,
    skill_names,
)

# Platzhalter, den sync_skills.py fuer skills/ ersetzt. Im Kopiermodus kopierte
# setup.py die Befehle unveraendert — im Zielprojekt landete die rohe
# Platzhalter-Zeile (Issue #150).
VERSION_PLACEHOLDER = "{{OPENSPEC_VERSION}}"

# Laufzeit-Zustand, den das Framework im Projektordner anlegt. Nichts davon
# gehoert je in ein Repository — `.claude/active_workflow` existiert genau
# waehrend eines Workflows, also genau dann, wenn committet wird, und ein
# `git add -A` nimmt sie mit (Issue #78). Das Framework kennt diese Liste als
# einziges, weil es die Dateien selbst anlegt; also traegt es sie auch ein,
# statt es jedem Konsumenten-Projekt einzeln zu ueberlassen.
GITIGNORE_RUNTIME_ENTRIES = [
    ".claude/active_workflow",
    ".claude/workflows/",
    ".claude/session-locks/",
    ".claude/active_workflows/",  # #1031: Zeiger je Sitzung im Haupt-Ordner
    ".claude/stop_lock.json",
    ".claude/user_override_token.json",
    ".claude/pending_validation_*.json",
    ".claude/user_approved_validation_*",
    ".claude/gate-events.jsonl",
    ".claude/staging",
    ".claude/nachweis/",  # #994: Nachweis-Registrierung je Sitzung
    ".worktrees/",
]

GITIGNORE_SECTION_HEADER = "# OpenSpec runtime state (never commit)"

# Issue #325: Der Adversary-Dialog muss in den PR, sonst sieht ihn das CI-Gate
# nie. Ein ignoriertes Verzeichnis oeffnet Git fuer eine Datei-Negation nicht —
# deshalb erst die Unterordner wieder oeffnen, deren Inhalt erneut ignorieren
# und nur den Dialog ausnehmen. Nur noetig, wenn `docs/artifacts` ignoriert ist.
GITIGNORE_DIALOG_RULES = [
    "!docs/artifacts/*/",
    "docs/artifacts/*/*",
    "!docs/artifacts/*/adversary-dialog.md",
]
GITIGNORE_DIALOG_HEADER = "# OpenSpec: Adversary-Nachweis versionieren (CI-Gate, #325)"
_ARTIFACTS_IGNORE_LINES = {"docs/artifacts", "docs/artifacts/", "docs/artifacts/*",
                           "/docs/artifacts", "/docs/artifacts/", "/docs/artifacts/*"}
# Verzeichnisformen: blockieren jede Negation darunter, werden umgeschrieben.
_ARTIFACTS_DIR_IGNORE_LINES = {"docs/artifacts", "docs/artifacts/",
                               "/docs/artifacts", "/docs/artifacts/"}

# Von Claude Code in Hook-Kommandos ersetzt: Projekt-Root, in dem die Sitzung
# gestartet ist. Einzige verlaessliche Verankerung fuer Hook-Pfade — Hooks
# laufen im aktuellen Arbeitsverzeichnis, nicht im Projekt-Root (Issue #165).
# Wird auch von migrate_to_plugin.py importiert: eine Quelle fuer die Schreibweise.
PROJECT_DIR_PLACEHOLDER = "${CLAUDE_PROJECT_DIR}"

# Im Plugin-Modus darf `framework_version.json` KEINE Versionsnummer nennen.
# Sie waere die Version des setup.py, das zufaellig gerade lief: danach laufen
# alle Aktualisierungen ueber `claude plugin update`, und das ruehrt die Datei
# nie an. Die Zahl ist damit ab der ersten Aktualisierung falsch — gemessen in
# henemm/gregor_zwanzig (Datei: 3.4.13, ausgeliefertes Plugin: 3.25.1).
# Im Copy-Modus bleibt sie richtig und wird weiter geschrieben: dort hat
# setup.py die Dateien selbst kopiert, die Datei IST dort die Auskunftsquelle.
PLUGIN_MODE_VERSION_SOURCE = "plugin"
PLUGIN_MODE_VERSION_NOTE = (
    "Im Plugin-Modus pinnt diese Datei keine Version — Updates laufen ueber "
    "`claude plugin update` und aendern sie nicht. Massgeblich ist das geladene "
    "Plugin: `claude plugin list`, oder der Marker am Ende jeder Phase "
    "(⚙ /<befehl> · agent-os-openspec <version>)."
)


def get_file_hash(path: Path) -> str:
    """Get MD5 hash of a file for comparison."""
    if not path.exists():
        return ""
    return hashlib.md5(path.read_bytes()).hexdigest()


def should_update_file(src: Path, dst: Path, force: bool = False) -> tuple[bool, str]:
    """
    Determine if a file should be updated.
    Returns (should_update, reason).
    """
    if not dst.exists():
        return True, "new file"

    if force:
        return True, "forced update"

    src_hash = get_file_hash(src)
    dst_hash = get_file_hash(dst)

    if src_hash != dst_hash:
        return True, "content changed"

    return False, "unchanged"


def ensure_gitignore_entries(project_path: Path) -> None:
    """Laufzeit-Eintraege in die `.gitignore` des Projekts aufnehmen (Issue #78).

    Legt die Datei an, wenn sie fehlt, und haengt nur an, was noch nicht
    drinsteht. Vorhandener Inhalt bleibt unangetastet — eine `.gitignore` ist
    Projekteigentum, das Framework traegt dort nur seine eigenen Spuren ein.
    """
    gitignore = project_path / ".gitignore"
    existing_text = gitignore.read_text() if gitignore.exists() else ""
    present = {line.strip() for line in existing_text.splitlines()}

    missing = [e for e in GITIGNORE_RUNTIME_ENTRIES if e not in present]
    if not missing:
        _ensure_dialog_rules(gitignore)
        return

    parts = []
    if existing_text and not existing_text.endswith("\n"):
        # Sonst klebt der erste neue Eintrag an der letzten vorhandenen Zeile.
        parts.append("\n")
    if existing_text:
        parts.append("\n")
    parts.append(GITIGNORE_SECTION_HEADER + "\n")
    parts.extend(entry + "\n" for entry in missing)

    with open(gitignore, "a") as f:
        f.write("".join(parts))

    print(f"  Updated: .gitignore ({len(missing)} Eintrag/Eintraege ergaenzt)")
    _ensure_dialog_rules(gitignore)


def _flatten_dir_ignore(gitignore: Path) -> str:
    """Verzeichnisform `docs/artifacts[/]` in `docs/artifacts/*` umschreiben (#325).

    Ein ignoriertes Verzeichnis laesst sich per Negation nicht wieder oeffnen;
    `docs/artifacts/*` ignoriert dieselben Dateien, laesst aber den Ordner
    selbst offen, sodass die Dreierregel wirkt. Liefert den (neuen) Text.
    """
    text = gitignore.read_text() if gitignore.exists() else ""
    lines = text.splitlines(keepends=True)
    changed = False
    for i, line in enumerate(lines):
        if line.strip() in _ARTIFACTS_DIR_IGNORE_LINES:
            ending = line[len(line.rstrip("\r\n")):]
            lines[i] = "docs/artifacts/*" + ending
            changed = True
    if changed:
        text = "".join(lines)
        gitignore.write_text(text)
    return text


def _ensure_dialog_rules(gitignore: Path) -> None:
    """Dreierregel fuer den Adversary-Dialog idempotent anhaengen (#325).

    Nur wenn `docs/artifacts` ignoriert wird — sonst ist der Dialog ohnehin
    versionierbar, und die Regel wuerde andere Artefakte neu ausschliessen.
    """
    text = _flatten_dir_ignore(gitignore)
    present = {line.strip() for line in text.splitlines()}
    if not present & _ARTIFACTS_IGNORE_LINES:
        return
    missing = [r for r in GITIGNORE_DIALOG_RULES if r not in present]
    if not missing:
        return
    lead = ("\n" if text and not text.endswith("\n") else "") + ("\n" if text else "")
    with open(gitignore, "a") as f:
        f.write(lead + GITIGNORE_DIALOG_HEADER + "\n" + "".join(r + "\n" for r in missing))
    print(f"  Updated: .gitignore (Adversary-Dialog versionierbar, {len(missing)} Regel(n))")


def create_directory_structure(project_path: Path):
    """Create the .claude/, .agent-os/, and docs/ directory structure."""
    dirs = [
        ".claude/hooks",
        ".claude/agents",
        ".claude/commands",
        ".claude/tools",
        ".claude/scripts",
        ".claude/workflows",
        ".claude/workflows/_archive",
        ".claude/artifacts/screenshots",
        ".agent-os/standards/global",
        "docs/specs",
        "docs/reference",
        "docs/features",
        "docs/project",
    ]

    for d in dirs:
        (project_path / d).mkdir(parents=True, exist_ok=True)
        print(f"  Created: {d}/")


def copy_command_text(text: str) -> str:
    """Befehlstext fuer den Kopiermodus aufbereiten (Issue #150).

    `scripts/sync_skills.py` ersetzt `{{OPENSPEC_VERSION}}` beim Erzeugen von
    `skills/`. Der Kopiermodus kopierte dieselben Quelldateien unveraendert —
    im Zielprojekt stand danach die rohe Platzhalter-Zeile in der Ausgabe, die
    der Befehl woertlich ausgeben soll.
    """
    return text.replace(VERSION_PLACEHOLDER, FRAMEWORK_VERSION)


def copy_command_file(src: Path, dst: Path) -> None:
    """Eine Befehlsdatei kopieren und dabei Platzhalter ersetzen."""
    dst.write_text(copy_command_text(src.read_text()))


def should_update_command(src: Path, dst: Path, force: bool = False) -> tuple[bool, str]:
    """Wie `should_update_file`, aber fuer Befehle mit ersetzten Platzhaltern.

    Ein Hash-Vergleich gegen die *Quelle* meldete jeden Befehl mit Platzhalter
    bei jedem Update als geaendert, weil das Ziel den ersetzten Text traegt.
    Verglichen wird deshalb gegen das, was hier tatsaechlich geschrieben wuerde.
    """
    if not dst.exists():
        return True, "new file"
    if force:
        return True, "forced update"
    if copy_command_text(src.read_text()) != dst.read_text():
        return True, "content changed"
    return False, "unchanged"


# --- Lokale Anpassungen erhalten (#72) ---------------------------------------
# Ein Update ersetzte jede Datei, deren Inhalt von der Framework-Fassung abwich —
# auch Agent-/Befehlsdateien, die ein Projekt bewusst ergaenzt hatte. Das
# Manifest merkt sich pro Datei den Hash dessen, was das Framework zuletzt
# geschrieben hat. Weicht die Datei davon ab, hat das Projekt sie geaendert:
# dann bleibt sie stehen, und die neue Fassung landet daneben als `<name>.new`.
MANIFEST_REL = ".claude/framework_manifest.json"
BACKUP_DIR_REL = ".claude/update-backups"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_manifest(project_path: Path) -> dict:
    """Manifest lesen; fehlend oder unlesbar ergibt ein leeres Manifest."""
    path = project_path / MANIFEST_REL
    try:
        data = json.loads(path.read_text())
        files = data.get("files")
        return dict(files) if isinstance(files, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def save_manifest(project_path: Path, manifest: dict) -> None:
    path = project_path / MANIFEST_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(
        {"version": 1, "framework_version": FRAMEWORK_VERSION,
         "files": dict(sorted(manifest.items()))}, indent=2) + "\n")


class SyncReport:
    """Ergebnis eines Datei-Abgleichs, fuer die Update-Zusammenfassung."""

    def __init__(self, backup_stamp: "str | None" = None):
        self.new: list = []
        self.updated: list = []
        self.unchanged: list = []
        self.kept_local: list = []   # lokal geaendert -> <name>.new daneben
        self.backed_up: list = []    # ohne Manifest ueberschrieben, Kopie gesichert
        self.backup_stamp = backup_stamp or datetime.now().strftime("%Y%m%d-%H%M%S")


def sync_file(project_path: Path, dst: Path, content: bytes, manifest: dict,
              report: SyncReport, force: bool = False, mode: "int | None" = None) -> str:
    """Eine Framework-Datei schreiben, ohne lokale Anpassungen still zu verlieren.

    - fehlt die Datei: schreiben ("new")
    - Inhalt gleich: nichts tun ("unchanged")
    - `force`: ueberschreiben ("updated")
    - Datei entspricht dem, was das Framework zuletzt schrieb: ueberschreiben
    - Datei weicht davon ab (lokal geaendert): stehen lassen; hat sich die
      Framework-Fassung seitdem geaendert, liegt sie als `<name>.new` daneben
      ("kept_local"), sonst passiert nichts
    - kein Manifest-Eintrag (Installation vor #72): ueberschreiben, alte Fassung
      unter `.claude/update-backups/<zeit>/` sichern ("backed_up")
    """
    rel = dst.relative_to(project_path).as_posix()
    new_hash = _sha256(content)
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(content)
        _apply_mode(dst, mode)
        manifest[rel] = new_hash
        report.new.append(rel)
        return "new"
    current = dst.read_bytes()
    if current == content:
        manifest[rel] = new_hash
        stale = dst.with_name(dst.name + ".new")
        if stale.exists() and stale.read_bytes() == content:
            stale.unlink()  # Konflikt von frueher ist erledigt
        report.unchanged.append(rel)
        return "unchanged"
    recorded = manifest.get(rel)
    if not force and recorded and _sha256(current) != recorded:
        if recorded == new_hash:
            # Framework-Fassung seit dem letzten Schreiben unveraendert: es gibt
            # nichts Neues zusammenzufuehren. Kein `.new`, keine Warnung — sonst
            # kaeme beides nach jedem Zusammenfuehren bei jedem Update wieder.
            report.unchanged.append(rel)
            return "unchanged"
        dst.with_name(dst.name + ".new").write_bytes(content)
        # Angebotene Fassung merken: erst eine weitere Framework-Aenderung
        # fuehrt zu einem neuen `.new` und einer neuen Warnung.
        manifest[rel] = new_hash
        report.kept_local.append(rel)
        return "kept_local"
    if not force and not recorded:
        backup = project_path / BACKUP_DIR_REL / report.backup_stamp / rel
        backup.parent.mkdir(parents=True, exist_ok=True)
        backup.write_bytes(current)
        report.backed_up.append(rel)
    dst.write_bytes(content)
    _apply_mode(dst, mode)
    manifest[rel] = new_hash
    report.updated.append(rel)
    return "updated"


def _apply_mode(dst: Path, mode: "int | None") -> None:
    """Rechte der Quelle uebernehmen (wie shutil.copy), v. a. das Ausfuehrbar-Bit."""
    if mode is not None:
        try:
            os.chmod(dst, mode & 0o777)
        except OSError:
            pass


def _record(manifest: "dict | None", project_path: Path, dst: Path) -> None:
    """Hash einer frisch geschriebenen Framework-Datei ins Manifest eintragen."""
    if manifest is not None:
        manifest[dst.relative_to(project_path).as_posix()] = _sha256(dst.read_bytes())


def print_sync_warnings(report: SyncReport) -> None:
    """Lokale Anpassungen laut melden — nie still verlieren (#72)."""
    if report.kept_local:
        print(f"\nLOKAL GEAENDERT — nicht ueberschrieben ({len(report.kept_local)}):")
        for rel in report.kept_local:
            print(f"  ! {rel}  (neue Fassung: {rel}.new)")
        print("  Bitte die Unterschiede zusammenfuehren und die .new-Datei danach loeschen.")
        print("  Alles mit der Framework-Fassung ersetzen: --update --force")
    if report.backed_up:
        print(f"\nUEBERSCHRIEBEN, ALTE FASSUNG GESICHERT ({len(report.backed_up)}):")
        for rel in report.backed_up:
            print(f"  ~ {rel}")
        print(f"  Sicherung: {BACKUP_DIR_REL}/{report.backup_stamp}/")
        print("  Diese Dateien wurden vor dem ersten Update mit Manifest installiert;")
        print("  ob sie lokal angepasst waren, laesst sich nicht feststellen.")
        print("  Eigene Ergaenzungen bitte aus der Sicherung zurueckholen.")


def copy_core_components(project_path: Path, manifest: "dict | None" = None):
    """Copy core hooks, agents, commands, and tools.

    Mit `manifest` wird der Hash jeder geschriebenen Datei festgehalten, damit
    ein spaeteres `--update` lokale Anpassungen erkennt (#72).
    """
    # Copy hooks
    hooks_src = CORE_DIR / "hooks"
    hooks_dst = project_path / ".claude" / "hooks"

    for hook_file in hooks_src.glob("*.py"):
        shutil.copy(hook_file, hooks_dst / hook_file.name)
        _record(manifest, project_path, hooks_dst / hook_file.name)
        print(f"  Copied hook: {hook_file.name}")

    # Copy agents
    agents_src = CORE_DIR / "agents"
    agents_dst = project_path / ".claude" / "agents"

    for agent_file in agents_src.glob("*.md"):
        shutil.copy(agent_file, agents_dst / agent_file.name)
        _record(manifest, project_path, agents_dst / agent_file.name)
        print(f"  Copied agent: {agent_file.name}")

    # Copy commands
    commands_src = CORE_DIR / "commands"
    commands_dst = project_path / ".claude" / "commands"

    for cmd_file in commands_src.glob("*.md"):
        copy_command_file(cmd_file, commands_dst / cmd_file.name)
        _record(manifest, project_path, commands_dst / cmd_file.name)
        print(f"  Copied command: {cmd_file.name}")

    # Copy tools (v2.0 - validation, E2E testing, output validation)
    tools_src = CORE_DIR / "tools"
    tools_dst = project_path / ".claude" / "tools"

    if tools_src.exists():
        tools_dst.mkdir(parents=True, exist_ok=True)
        for tool_file in tools_src.glob("*.py"):
            shutil.copy(tool_file, tools_dst / tool_file.name)
            _record(manifest, project_path, tools_dst / tool_file.name)
            print(f"  Copied tool: {tool_file.name}")

    # Copy standards (v2.0 - scoping limits, testing, etc.)
    standards_src = CORE_DIR / "standards"
    standards_dst = project_path / ".agent-os" / "standards"

    if standards_src.exists():
        for subdir in standards_src.iterdir():
            if subdir.is_dir():
                dst_subdir = standards_dst / subdir.name
                dst_subdir.mkdir(parents=True, exist_ok=True)
                for std_file in subdir.glob("*.md"):
                    shutil.copy(std_file, dst_subdir / std_file.name)
                    print(f"  Copied standard: {subdir.name}/{std_file.name}")


def install_ci_gate(project_path: Path, force: bool = False):
    """Installiere die serverseitigen Gates (Scripts + GitHub-Action-Vorlagen).

    Die lokalen Hooks sind abschaltbar; diese Gates pruefen dieselben Regeln noch
    einmal auf dem Server, wo niemand sie umschreiben kann: Spec-Gate und
    Adversary-Gate (#325). Die Action-Vorlagen werden NIE ueberschrieben — die
    CI eines Projekts gehoert dem Projekt.
    """
    script_src = SCRIPTS_DIR / "ci_spec_gate.py"
    if not script_src.exists():
        return
    scripts_dst = project_path / ".claude" / "scripts"
    scripts_dst.mkdir(parents=True, exist_ok=True)
    for name, label in (("ci_spec_gate.py", "CI gate"), ("ci_adversary_gate.py", "CI gate"),
                        ("ship.py", "ship tool")):
        src = SCRIPTS_DIR / name
        if src.exists():
            shutil.copy(src, scripts_dst / name)
            print(f"  Copied {label}: .claude/scripts/{name}")
    for template, target in (("ci_spec_gate.yml", "spec-gate.yml"),
                             ("ci_adversary_gate.yml", "adversary-gate.yml")):
        _install_workflow_template(project_path, template, target, force)


def _install_workflow_template(project_path: Path, template: str, target: str,
                               force: bool) -> None:
    workflow_src = TEMPLATES_DIR / template
    workflow_dst = project_path / ".github" / "workflows" / target
    if not workflow_src.exists():
        return
    if workflow_dst.exists() and not force:
        print(f"  Skipped: .github/workflows/{target} (existiert bereits)")
        return
    workflow_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(workflow_src, workflow_dst)
    print(f"  Created: .github/workflows/{target}")


def install_module(project_path: Path, module_name: str, manifest: "dict | None" = None,
                   report: "SyncReport | None" = None, force: bool = True):
    """Install a specific module.

    Mit `manifest` (Update-Pfad) gilt fuer jede Datei `sync_file`: lokal
    geaenderte Dateien bleiben stehen (#72). Ohne Manifest wird kopiert wie bisher.
    """
    report = report if report is not None else SyncReport()

    def put(src: Path, dst: Path, content: "bytes | None" = None) -> None:
        if manifest is None:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if content is None:
                shutil.copy(src, dst)
            else:
                dst.write_bytes(content)
            return
        data = content if content is not None else src.read_bytes()
        sync_file(project_path, dst, data, manifest, report, force, mode=src.stat().st_mode)

    module_dir = MODULES_DIR / module_name

    if not module_dir.exists():
        print(f"  ERROR: Module '{module_name}' not found")
        return False

    # Copy module hooks
    hooks_src = module_dir / "hooks"
    if hooks_src.exists():
        hooks_dst = project_path / ".claude" / "hooks"
        for hook_file in hooks_src.glob("*.py"):
            put(hook_file, hooks_dst / hook_file.name)
            print(f"  Copied module hook: {hook_file.name}")

    # Copy module agents
    agents_src = module_dir / "agents"
    if agents_src.exists():
        agents_dst = project_path / ".claude" / "agents"
        for agent_file in agents_src.glob("*.md"):
            put(agent_file, agents_dst / agent_file.name)
            print(f"  Copied module agent: {agent_file.name}")

    # Copy module commands (slash commands)
    commands_src = module_dir / "commands"
    if commands_src.exists():
        commands_dst = project_path / ".claude" / "commands"
        for cmd_file in commands_src.glob("*.md"):
            put(cmd_file, commands_dst / cmd_file.name, copy_command_text(cmd_file.read_text()).encode())
            print(f"  Copied module command: {cmd_file.name}")

    # Copy module tools
    tools_src = module_dir / "tools"
    if tools_src.exists():
        tools_dst = project_path / "tools"
        tools_dst.mkdir(exist_ok=True)
        for tool_file in tools_src.glob("*"):
            if tool_file.is_file():
                put(tool_file, tools_dst / tool_file.name)
                print(f"  Copied tool: {tool_file.name}")

    # Copy module standards (for ios-swiftui and similar modules)
    standards_src = module_dir / "standards"
    if standards_src.exists():
        standards_dst = project_path / ".agent-os" / "standards"
        for subdir in standards_src.iterdir():
            if subdir.is_dir():
                dst_subdir = standards_dst / subdir.name
                dst_subdir.mkdir(parents=True, exist_ok=True)
                for std_file in subdir.glob("*.md"):
                    put(std_file, dst_subdir / std_file.name)
                    print(f"  Copied standard: {subdir.name}/{std_file.name}")

    # Copy module workflows
    workflows_src = module_dir / "workflows"
    if workflows_src.exists():
        workflows_dst = project_path / ".agent-os" / "workflows"
        workflows_dst.mkdir(parents=True, exist_ok=True)
        for wf_file in workflows_src.glob("*.md"):
            put(wf_file, workflows_dst / wf_file.name)
            print(f"  Copied workflow: {wf_file.name}")

    # Copy module templates
    templates_src = module_dir / "templates"
    if templates_src.exists():
        docs_dst = project_path / "DOCS"
        docs_dst.mkdir(exist_ok=True)
        for tmpl_file in templates_src.glob("*.md"):
            put(tmpl_file, docs_dst / tmpl_file.name)
            print(f"  Copied template: {tmpl_file.name}")

    # Copy module config
    module_config = module_dir / "config.yaml"
    if module_config.exists():
        dst = project_path / ".claude" / f"module_{module_name}.yaml"
        put(module_config, dst)
        print(f"  Copied module config: module_{module_name}.yaml")

    return True


_PLUGIN_HOOK_CMD_RE = re.compile(r"^\$\{CLAUDE_PLUGIN_ROOT\}/core/hooks/(\S+\.py)(.*)$")

# Modul-Hooks (modules/<name>/config.yaml -> hooks:) haengen an diese Gruppen an.
_MODULE_HOOK_SLOTS = {
    "edit_write": ("PreToolUse", "Edit|Write|MultiEdit", 5),
    "bash": ("PreToolUse", "Bash", 300),
    "post_bash": ("PostToolUse", "Bash", 5),
    "user_prompt": ("UserPromptSubmit", None, 5),
}


def copy_mode_hooks(project_path: Path, modules: list) -> dict:
    """Hook-Registrierung fuer den Copy-Modus, abgeleitet aus hooks/hooks.json (#279).

    Vorher fuehrte setup.py eine eigene Liste mit 4 der Kern-Hooks; Worktree-
    Pflicht, Secrets-Guard, Egress-Guard, Edit-Verify und die Events
    SessionStart/SessionEnd fehlten im Copy-Modus still. Jetzt gibt es eine
    Quelle: jeder Eintrag aus hooks.json wird auf die kopierte Datei
    umgeschrieben (`python3 "${CLAUDE_PROJECT_DIR}/.claude/hooks/x.py" [args]`,
    Issue #165). Fehlt eine kopierte Datei, bricht die Erzeugung ab — ein
    halber Schutz, der wie ein ganzer aussieht, ist das, was #279 beseitigt.
    """
    hooks_dir = project_path / ".claude" / "hooks"
    plugin_hooks = json.loads((FRAMEWORK_ROOT / "hooks" / "hooks.json").read_text())["hooks"]

    def project_command(hook_name: str, args: str = "") -> str:
        if not (hooks_dir / hook_name).exists():
            raise FileNotFoundError(
                f".claude/hooks/{hook_name} fehlt — in hooks/hooks.json registriert, aber nicht kopiert"
            )
        return f'python3 "{PROJECT_DIR_PLACEHOLDER}/.claude/hooks/{hook_name}"{args}'

    result: dict = {}
    for event, groups in plugin_hooks.items():
        result[event] = []
        for group in groups:
            entries = []
            for hook in group["hooks"]:
                match = _PLUGIN_HOOK_CMD_RE.match(hook["command"])
                if not match:
                    raise ValueError(f"hooks.json: unbekanntes Kommando-Format: {hook['command']}")
                entries.append({**hook, "command": project_command(match.group(1), match.group(2))})
            result[event].append({**group, "hooks": entries})

    for module_name in modules:
        module_config_path = MODULES_DIR / module_name / "config.yaml"
        if not module_config_path.exists():
            continue
        try:
            import yaml
            with open(module_config_path, 'r') as f:
                module_hooks = (yaml.safe_load(f) or {}).get("hooks", {}) or {}
        except Exception as e:
            print(f"  WARNING: Could not load hooks from {module_name}: {e}")
            continue
        for slot, (event, matcher, timeout) in _MODULE_HOOK_SLOTS.items():
            names = [n for n in module_hooks.get(slot, []) if (hooks_dir / n).exists()]
            if not names:
                continue
            groups = result.setdefault(event, [])
            group = next((g for g in groups if g.get("matcher") == matcher), None)
            if group is None:
                group = {"matcher": matcher, "hooks": []} if matcher else {"hooks": []}
                groups.append(group)
            group["hooks"].extend(
                {"type": "command", "command": project_command(n), "timeout": timeout}
                for n in names
            )
        print(f"  Loaded module hooks from: {module_name}")
    return result


def merge_missing_copy_mode_hooks(project_path: Path, modules: list) -> list:
    """`--update` im Copy-Modus: fehlende Framework-Hooks in settings.json nachtragen (#279).

    Bestehende Eintraege (eigene Hooks, Rechte, geaenderte Timeouts) bleiben
    unangetastet; ergaenzt wird nur, was in der Gruppe mit demselben Matcher
    noch fehlt. Ein Hook gilt als vorhanden, wenn ein Kommando der Gruppe
    `.claude/hooks/<datei>` mit denselben Argumenten aufruft — egal in welcher
    Schreibweise. Eine unerwartete Struktur bricht das Update nicht ab, sondern
    hinterlaesst eine Warnung und eine unveraenderte Datei.
    Rueckgabe: die ergaenzten Kommandos (leer = nichts zu tun).
    """
    settings_path = project_path / ".claude" / "settings.json"
    try:
        settings = json.loads(settings_path.read_text()) if settings_path.exists() else {}
        before = json.dumps(settings, sort_keys=True)
        wanted = copy_mode_hooks(project_path, modules)
        _drop_retired_hooks(settings)
        added = _merge_hook_entries(settings, wanted)
    except Exception as e:  # nie das ganze Update abbrechen (Struktur unbekannt)
        print(f"  WARNING: Hook-Registrierung nicht abgeglichen ({type(e).__name__}: {e}) — "
              ".claude/settings.json bitte pruefen")
        return []
    if json.dumps(settings, sort_keys=True) != before:
        try:
            settings_path.write_text(json.dumps(settings, indent=2) + "\n")
        except OSError as e:
            print(f"  WARNING: .claude/settings.json nicht schreibbar ({e})")
            return []
    return added


# Mit dem Rückbau (#1712, Epic #1709) entfernte Gates. Ein Copy-Modus-Projekt
# mit altem Stand verliert beim `--update` deren Registrierung; die alte Kopie
# in .claude/hooks bleibt liegen, läuft aber nicht mehr.
RETIRED_HOOKS = frozenset({
    "edit_gate.py", "tdd_enforcement.py", "post_implementation_gate.py",
    "footer_gate.py", "skill_gate.py", "agent_spawn_gate.py",
})


def _drop_retired_hooks(settings: dict) -> None:
    """Einträge für RETIRED_HOOKS entfernen; leer gewordene Gruppen fallen weg."""
    hooks = settings.get("hooks") if isinstance(settings, dict) else None
    if not isinstance(hooks, dict):
        return
    retired = re.compile(r'\.claude/hooks/(\S+?\.py)')

    def keep(hook) -> bool:
        m = retired.search(hook.get("command", "") if isinstance(hook, dict) else "")
        return not (m and m.group(1) in RETIRED_HOOKS)

    for event, groups in hooks.items():
        if not isinstance(groups, list):
            continue
        kept = []
        for g in groups:
            if isinstance(g, dict) and isinstance(g.get("hooks"), list):
                own = [h for h in g["hooks"] if keep(h)]
                if not own and g["hooks"]:
                    continue
                g["hooks"] = own
            kept.append(g)
        hooks[event] = kept


# Vor #279 registrierte der Copy-Modus Edit-Hooks unter "Edit|Write" — MultiEdit
# blieb dort ungeprueft. Gruppen, die NUR Framework-Hooks enthalten, werden auf
# den Plugin-Matcher angehoben.
_LEGACY_MATCHERS = {"Edit|Write": "Edit|Write|MultiEdit"}


def _merge_hook_entries(settings: dict, wanted: dict) -> list:
    if not isinstance(settings, dict):
        raise ValueError("settings.json ist kein JSON-Objekt")
    hooks = settings.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError("'hooks' ist kein JSON-Objekt")

    def key(hook) -> "tuple[str, str] | None":
        command = hook.get("command", "") if isinstance(hook, dict) else ""
        m = re.search(r'\.claude/hooks/(\S+?\.py)"?(.*)$', command or "")
        return (m.group(1), m.group(2).strip()) if m else None

    added = []
    for event, groups in wanted.items():
        existing_groups = hooks.setdefault(event, [])
        if not isinstance(existing_groups, list):
            raise ValueError(f"'hooks.{event}' ist keine Liste")
        if any(not isinstance(g, dict) or not isinstance(g.get("hooks", []), list)
               or not all(isinstance(h, dict) for h in g.get("hooks", []))
               for g in existing_groups):
            raise ValueError(f"'hooks.{event}' enthaelt eine ungueltige Gruppe")
        matchers = {g.get("matcher") for g in existing_groups}
        for g in existing_groups:
            new_matcher = _LEGACY_MATCHERS.get(g.get("matcher"))
            if (new_matcher and new_matcher not in matchers
                    and g.get("hooks") and all(key(h) for h in g["hooks"])):
                g["matcher"] = new_matcher
                matchers.add(new_matcher)
        for group in groups:
            target = next((g for g in existing_groups
                           if g.get("matcher") == group.get("matcher")), None)
            # Eine verbliebene Alt-Gruppe (gemischt oder neben der neuen) zaehlt mit —
            # sonst liefe derselbe Hook bei Edit/Write zweimal.
            legacy = [old for old, new in _LEGACY_MATCHERS.items() if new == group.get("matcher")]
            present = {key(h) for g in existing_groups
                       if g is target or g.get("matcher") in legacy for h in g.get("hooks", [])}
            missing = [h for h in group["hooks"] if key(h) not in present]
            if not missing:
                continue
            if target is None:
                target = {k: v for k, v in group.items() if k != "hooks"}
                target["hooks"] = []
                existing_groups.append(target)
            target.setdefault("hooks", []).extend(missing)
            added += [f"{event}: {h['command']}" for h in missing]
    return added


def generate_settings_json(project_path: Path, modules: list):
    """Generate .claude/settings.json for copy mode — same hooks as the plugin (#279)."""
    settings = {
        "permissions": {
            "allow": ["Bash", "WebSearch", "WebFetch"],
            "deny": [],
            "ask": []
        },
        "hooks": copy_mode_hooks(project_path, modules),
    }

    settings_path = project_path / ".claude" / "settings.json"
    with open(settings_path, 'w') as f:
        json.dump(settings, f, indent=2)

    print(f"  Generated: .claude/settings.json")


def _remove_plugin_root_hooks(settings: dict) -> bool:
    """Entfernt alte `${CLAUDE_PLUGIN_ROOT}/core/hooks/`-Eintraege (#1445).

    Leere Gruppen, Ereignisse und ein leerer `hooks`-Schluessel fallen weg;
    eigene Hooks des Projekts bleiben. Rueckgabe: ob sich etwas geaendert hat."""
    hooks = settings.get("hooks")
    if not isinstance(hooks, dict):
        return False
    marker = "${CLAUDE_PLUGIN_ROOT}/core/hooks/"
    changed = False
    for event in list(hooks):
        groups = hooks[event]
        if not isinstance(groups, list):
            continue
        kept_groups = []
        for group in groups:
            entries = group.get("hooks") if isinstance(group, dict) else None
            if not isinstance(entries, list):
                kept_groups.append(group)
                continue
            kept = [h for h in entries if not (isinstance(h, dict)
                    and marker in str(h.get("command", "")))]
            if len(kept) != len(entries):
                changed = True
                if not kept:
                    continue
                group["hooks"] = kept
            kept_groups.append(group)
        if kept_groups:
            hooks[event] = kept_groups
        else:
            del hooks[event]
    if changed and not hooks:
        del settings["hooks"]
    return changed


def generate_settings_json_plugin_mode(project_path: Path, modules: list):
    """Plugin-Modus (#1435): `enabledPlugins` eintragen, Rest der Datei bleibt.

    Alte Hook-Eintraege mit `${CLAUDE_PLUGIN_ROOT}` sind in Projekt-Einstellungen
    wirkungslos und werden entfernt (#1445). Geschrieben wird nur bei Aenderung."""
    path = project_path / ".claude" / "settings.json"
    try:
        settings = json.loads(path.read_text()) if path.exists() else {}
    except ValueError:
        settings = None
    if not isinstance(settings, dict):
        print("  WARNING: .claude/settings.json nicht lesbar — bleibt unveraendert.")
        return
    enabled = settings.setdefault("enabledPlugins", {})
    added = not any(str(k).startswith("agent-os-openspec@") for k in enabled)
    if added:
        enabled["agent-os-openspec@henemm-private"] = True
    cleaned = _remove_plugin_root_hooks(settings)
    if added or cleaned:
        path.write_text(json.dumps(settings, indent=2) + "\n")
    if added:
        print("  Updated: .claude/settings.json (enabledPlugins)")
    if cleaned:
        print("  Updated: .claude/settings.json (alte Hook-Einträge entfernt)")


def install_plugin_mode(project_path: Path, modules: list):
    """Install in plugin mode — no hook copying, uses ${CLAUDE_PLUGIN_ROOT} references."""
    print(f"\nOpenSpec Framework Setup (Plugin Mode)")
    print(f"=======================================")
    print(f"Framework version: {FRAMEWORK_VERSION}")
    print(f"Project: {project_path}")
    print(f"Modules: {modules or ['core only']}")
    print()

    dirs = [
        ".claude/workflows",
        ".claude/workflows/_archive",
        ".claude/artifacts/screenshots",
        "docs/specs",
        "docs/artifacts",
        "docs/context",
    ]
    print("Creating directory structure...")
    for d in dirs:
        (project_path / d).mkdir(parents=True, exist_ok=True)
        print(f"  Created: {d}/")

    print("\nGenerating configuration...")
    generate_settings_json_plugin_mode(project_path, modules)
    # Vorhandene Projektdateien bleiben unangetastet (#1435).
    if not (project_path / "openspec.yaml").exists():
        generate_config_yaml(project_path, modules)
    if not (project_path / "docs" / "specs" / "_template.md").exists():
        create_spec_template(project_path)
    create_workflows_dir(project_path)
    ensure_gitignore_entries(project_path)

    version_file = project_path / ".claude" / "framework_version.json"
    version_info = {
        # Bewusst None — siehe PLUGIN_MODE_VERSION_NOTE.
        "framework_version": None,
        "version_source": PLUGIN_MODE_VERSION_SOURCE,
        "note": PLUGIN_MODE_VERSION_NOTE,
        "installed": datetime.now().isoformat(),
        "installed_modules": modules,
        "plugin_mode": True,
    }
    with open(version_file, 'w') as f:
        json.dump(version_info, f, indent=2)
    print("  Created: .claude/framework_version.json")

    if not (project_path / "CLAUDE.md").exists():
        print("\nCreating CLAUDE.md...")
        create_claude_md(project_path)

    print("\n" + "=" * 50)
    print("Setup complete! (Plugin Mode)")
    print("=" * 50)
    print(f"""
Plugin mode: hooks run from ${{CLAUDE_PLUGIN_ROOT}}/core/hooks/
No hooks copied to .claude/hooks/ — they live in the plugin.

Workflow via skills (preferred):
  /80-workflow start <name>
  /80-workflow status

Or directly:
  python3 ${{CLAUDE_PLUGIN_ROOT}}/core/hooks/workflow.py start <name>
  python3 ${{CLAUDE_PLUGIN_ROOT}}/core/hooks/workflow.py status

Next steps:
1. Review openspec.yaml and customize for your project
2. Ensure the plugin is installed in Claude Code
""")


# --- Cloud-Gates fuer Plugin-Konsumenten (#522) ---------------------------
# Die Cloud laedt keine Plugins. `--cloud-gates` kopiert den Startbaustein
# core/cloud_bootstrap.py nach .claude/, traegt alle Hooks aus hooks/hooks.json
# (nur fuer CLAUDE_CODE_REMOTE=true) in .claude/settings.json ein und pinnt
# Release-Tag + Commit in .claude/framework_version.json.
CLOUD_REPO_DEFAULT = "https://github.com/henemm/agent-os-openspec"
CLOUD_TAG_PREFIX = "agent-os-openspec--v"
# Erkennt neue (`python3 -I ...`) und Alt-Eintraege ohne `-I` (vor Adversary F008)
# gleichermassen; `--update` ersetzt beide durch die aktuelle Form.
_CLOUD_BOOT_KEY_RE = re.compile(r'\.claude/cloud_bootstrap\.py"?\s+(\S+\.py)(.*)$')
_SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def _cloud_repo_url() -> str:
    # Dieselbe Variable wie der Baustein; `file://` nur fuer Tests.
    return os.environ.get("AGENT_OS_CLOUD_REPO") or CLOUD_REPO_DEFAULT


def _git_stdout(args: list, timeout: int = 30) -> "str | None":
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        r = subprocess.run(["git", *args], capture_output=True, text=True,
                           timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def resolve_cloud_pin(version: str = FRAMEWORK_VERSION) -> "tuple[str, str] | None":
    """(Tag, Commit-SHA) des Releases; lokal per rev-parse, sonst per ls-remote. None = nicht aufloesbar."""
    tag = f"{CLOUD_TAG_PREFIX}{version}"
    local = (_git_stdout(["-C", str(FRAMEWORK_ROOT), "rev-parse", "--verify", "--quiet",
                          f"{tag}^{{commit}}"]) or "").strip()
    if _SHA_RE.match(local):
        return tag, local
    url = _cloud_repo_url()
    if url.startswith("-"):
        return None
    out = _git_stdout(["ls-remote", url, f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}"])
    refs = {}
    for line in (out or "").splitlines():
        sha, _, ref = line.partition("\t")
        refs[ref.strip()] = sha.strip()
    # Annotierter Tag: die `^{}`-Zeile nennt den Commit; leichtgewichtiger: der Tag selbst.
    sha = refs.get(f"refs/tags/{tag}^{{}}") or refs.get(f"refs/tags/{tag}") or ""
    return (tag, sha) if _SHA_RE.match(sha) else None


def _consumer_hooks() -> dict:
    """Konsumenten-Block aus hooks/hooks.json — eine Quelle: scripts/sync_cloud_hooks.py."""
    saved = list(sys.path)
    try:
        sys.path.insert(0, str(SCRIPTS_DIR))
        from sync_cloud_hooks import consumer_hooks
    finally:
        sys.path[:] = saved
    return consumer_hooks(json.loads((FRAMEWORK_ROOT / "hooks" / "hooks.json").read_text()))


def _cloud_boot_key(hook) -> "tuple[str, str] | None":
    command = hook.get("command", "") if isinstance(hook, dict) else ""
    m = _CLOUD_BOOT_KEY_RE.search(command or "")
    return (m.group(1), m.group(2).strip()) if m else None


def _splice_boot_entries(existing: list, new: list) -> list:
    """Baustein-Eintraege einer Gruppe an der Stelle des ersten bisherigen ersetzen."""
    pos = next((i for i, h in enumerate(existing) if _cloud_boot_key(h)), None)
    own = [h for h in existing if not _cloud_boot_key(h)]
    if pos is None:
        return own + new
    return own[:pos] + new + own[pos:]


def _validated_hooks(settings: dict) -> dict:
    if not isinstance(settings, dict):
        raise ValueError("settings.json ist kein JSON-Objekt")
    hooks = settings.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise ValueError("'hooks' ist kein JSON-Objekt")
    for event, groups in hooks.items():
        if not isinstance(groups, list) or any(
                not isinstance(g, dict) or not isinstance(g.get("hooks", []), list)
                for g in groups):
            raise ValueError(f"'hooks.{event}' enthaelt eine ungueltige Gruppe")
    return hooks


def merge_cloud_gate_entries(settings: dict, wanted: dict) -> None:
    """Baustein-Eintraege idempotent in `settings` mergen (#522).

    Erkannt am Skriptnamen hinter `cloud_bootstrap.py`. Projekteigene Hooks und
    alle anderen Schluessel bleiben unangetastet. In der ersten Gruppe mit dem
    gewuenschten Matcher werden die Baustein-Eintraege an ihrer Stelle erneuert
    (fehlen sie, angehaengt); veraltete Baustein-Eintraege anderswo fallen weg.
    """
    hooks = _validated_hooks(settings)
    for event in list(hooks):
        wanted_groups = wanted.get(event, [])
        matchers = [g.get("matcher") for g in wanted_groups]
        kept, seen = [], []
        for g in hooks[event]:
            m = g.get("matcher")
            if m in matchers and m not in seen:
                seen.append(m)
                new = copy.deepcopy(wanted_groups[matchers.index(m)]["hooks"])
                g["hooks"] = _splice_boot_entries(g.get("hooks", []), new)
                kept.append(g)
                continue
            own = [h for h in g.get("hooks", []) if not _cloud_boot_key(h)]
            if len(own) != len(g.get("hooks", [])):
                if not own:
                    continue
                g["hooks"] = own
            kept.append(g)
        kept += [copy.deepcopy(g) for g in wanted_groups if g.get("matcher") not in seen]
        if kept or not hooks[event]:
            hooks[event] = kept
        else:
            del hooks[event]
    for event, groups in wanted.items():
        if event not in hooks:
            hooks[event] = copy.deepcopy(groups)


def _sync_cloud_agents_module():
    """scripts/sync_cloud_agents.py laden — eine Quelle fuer Marker und Plan (#577)."""
    saved = list(sys.path)
    try:
        sys.path.insert(0, str(SCRIPTS_DIR))
        import sync_cloud_agents
    finally:
        sys.path[:] = saved
    return sync_cloud_agents


def _cloud_agent_plan(project_path: Path) -> "tuple[list, list, list]":
    """Markierte Agent-Kopien in `.claude/agents` (#577) — berechnet, schreibt nichts.

    Eine Quelle fuer die Regel: scripts/sync_cloud_agents.py. Rueckgabe
    `(writes, removals, skipped)`: Schreibauftraege, veraltete markierte Kopien,
    Meldungen zu unmarkierten Dateien (nie angefasst).
    """
    plan = _sync_cloud_agents_module().plan
    return plan(CORE_DIR / "agents", project_path / ".claude" / "agents")


def adopt_manifest_agents(project_path: Path, manifest: dict) -> list:
    """Unveraenderte Framework-Kopien aus dem Manifest in markierte Kopien ueberfuehren (#577).

    Plugin-Modus (mit und ohne Pin): eine unmarkierte `.claude/agents/<name>.md`
    mit Quelle in `core/agents`, deren SHA-256 dem Manifest-Eintrag entspricht
    (z. B. nach Umstieg vom Copy-Modus), wird durch die markierte Kopie ersetzt;
    der Manifest-Eintrag entfaellt (`manifest` wird in place geaendert, der
    Aufrufer speichert es). Alles andere bleibt unangetastet.
    Rueckgabe: uebernommene Dateien relativ zum Projekt.
    """
    try:
        mod = _sync_cloud_agents_module()
    except (OSError, ImportError) as e:
        print(f"  WARNING: Agent-Kopien nicht geprueft ({e})")
        return []
    adopted = []
    for src in sorted((CORE_DIR / "agents").glob("*.md")):
        rel = f".claude/agents/{src.name}"
        dst = project_path / rel
        if not src.is_file() or dst.is_symlink() or not dst.is_file():
            continue
        try:
            data = dst.read_bytes()
            if manifest.get(rel) != _sha256(data) or mod.is_generated(data.decode("utf-8")):
                continue
            dst.write_bytes(mod.render_agent(src.read_text(encoding="utf-8"), src.stem).encode("utf-8"))
        except (OSError, UnicodeDecodeError) as e:
            print(f"  WARNING: {rel} nicht uebernommen ({e})")
            continue
        manifest.pop(rel, None)
        print(f"  Übernommen: {rel} (unveraenderte Framework-Kopie, jetzt markiert)")
        adopted.append(rel)
    return adopted


def refresh_existing_cloud_agents(project_path: Path) -> list:
    """Plugin-Modus ohne Pin (#577, AC-16): vorhandene markierte Kopien erneuern, nie anlegen.

    Veraltete markierte Kopien entfallen, unmarkierte werden als "Skipped"
    gemeldet. Rueckgabe: geschriebene bzw. entfernte Dateien relativ zum Projekt.
    """
    try:
        writes, _, _ = _cloud_agent_plan(project_path)
    except (OSError, ValueError) as e:
        print(f"  WARNING: Agent-Kopien nicht geprueft ({e})")
        return []
    writes = [(path, data) for path, data in writes if path.is_file()]
    changed = [p.relative_to(project_path).as_posix() for p in _write_changed(writes)]
    return changed + [f"{rel} (entfernt)" for rel in _prune_cloud_agents(project_path)]


def _cloud_gate_plan(project_path: Path) -> list:
    """(Pfad, Bytes) fuer Baustein, settings.json und Agent-Kopien — berechnet, schreibt nichts."""
    settings_path = project_path / ".claude" / "settings.json"
    settings = json.loads(settings_path.read_text(encoding="utf-8")) if settings_path.exists() else {}
    merge_cloud_gate_entries(settings, _consumer_hooks())
    text = json.dumps(settings, indent=2, ensure_ascii=False) + "\n"
    agent_writes, _, _ = _cloud_agent_plan(project_path)
    return [(project_path / ".claude" / "cloud_bootstrap.py",
             (CORE_DIR / "cloud_bootstrap.py").read_bytes()),
            (settings_path, text.encode("utf-8"))] + agent_writes


def _prune_cloud_agents(project_path: Path) -> list:
    """Veraltete markierte Agent-Kopien entfernen, unmarkierte melden (#577).

    Rueckgabe: entfernte Dateien relativ zum Projekt. Fehler brechen nie ab.
    """
    try:
        _, removals, skipped = _cloud_agent_plan(project_path)
    except (OSError, ValueError) as e:
        print(f"  WARNING: Agent-Kopien nicht geprueft ({e})")
        return []
    removed = []
    for path in removals:
        rel = path.relative_to(project_path).as_posix()
        try:
            path.unlink()
        except OSError as e:
            print(f"  WARNING: {rel} nicht entfernt ({e})")
            continue
        removed.append(rel)
    for entry in skipped:
        print(f"  Skipped: .claude/agents/{entry}")
    return removed


def _write_changed(plan: list) -> list:
    """Nur abweichende Dateien schreiben; Rueckgabe: geschriebene Pfade."""
    changed = []
    for path, data in plan:
        if path.exists() and path.read_bytes() == data:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        changed.append(path)
    return changed


def refresh_plugin_rollout(project_path: Path) -> list:
    """#562/#566: vorhandene veraltete Shims und Projekt-Kurzbefehle erneuern (nie anlegen).

    Gilt im ganzen Plugin-Modus, nicht nur mit Cloud-Pin (#566).

    Rueckgabe: geaenderte Dateien relativ zum Projekt. `migrate_to_plugin` wird erst
    hier importiert; fehlt es in der Framework-Kopie, entfallen nur die Shims.
    """
    changed = []
    if (FRAMEWORK_ROOT / "migrate_to_plugin.py").is_file():
        if str(FRAMEWORK_ROOT) not in sys.path:
            sys.path.insert(0, str(FRAMEWORK_ROOT))
        try:
            from migrate_to_plugin import refresh_shims
            changed += [p.relative_to(project_path).as_posix()
                        for p in refresh_shims(project_path)]
        except Exception as e:  # Rollout darf --update/--cloud-gates nie abbrechen
            print(f"  WARNING: Shims nicht erneuert ({e})")
    from alias_sync import refresh_aliases
    skipped: list = []
    refreshed, removed = refresh_aliases(FRAMEWORK_ROOT / "skills",
                                         project_path / ".claude" / "commands",
                                         FRAMEWORK_VERSION, skipped=skipped)
    changed += [f".claude/commands/{name}.md" for name in refreshed]
    changed += [f".claude/commands/{name}" for name in removed]
    for entry in skipped:
        print(f"  Skipped: {entry}")
    return changed


def apply_cloud_gates(project_path: Path) -> int:
    """`--cloud-gates`: Baustein, Eintraege und Pin; Exit-Code (0 = ok, 1 = nichts geschrieben)."""
    version_file = project_path / ".claude" / "framework_version.json"
    try:
        fv = json.loads(version_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        fv = {}
    if not isinstance(fv, dict) or not fv.get("plugin_mode"):
        print("ERROR: --cloud-gates gilt nur fuer Plugin-Modus-Projekte (plugin_mode in "
              ".claude/framework_version.json). Copy-Modus-Projekte haben ihre Hooks bereits "
              "in .claude/settings.json und laufen in der Cloud ohne Baustein.", file=sys.stderr)
        return 1
    pin = resolve_cloud_pin()
    if pin is None:
        print(f"ERROR: Release-Tag {CLOUD_TAG_PREFIX}{FRAMEWORK_VERSION} weder im Framework-"
              f"Checkout noch auf {_cloud_repo_url()} aufloesbar — nichts geschrieben.",
              file=sys.stderr)
        return 1
    try:
        plan = _cloud_gate_plan(project_path)
    except (OSError, ValueError) as e:
        print(f"ERROR: Cloud-Gates nicht eingerichtet ({e}) — nichts geschrieben.", file=sys.stderr)
        return 1
    fv.update(cloud_ref=pin[0], cloud_sha=pin[1])
    plan.append((version_file, json.dumps(fv, indent=2).encode("utf-8")))
    changed = [p.relative_to(project_path).as_posix() for p in _write_changed(plan)]
    removed = _prune_cloud_agents(project_path)
    changed += refresh_plugin_rollout(project_path)
    print(f"Cloud-Gates (#522): Pin {pin[0]} ({pin[1][:12]})")
    for rel in changed:
        print(f"  Geschrieben: {rel}")
    for rel in removed:
        print(f"  Entfernt: {rel}")
    if not changed and not removed:
        print("  Alles aktuell, nichts geaendert.")
    else:
        print(f"Diese Dateien committen: {', '.join(changed + removed)}")
    return 0


def refresh_cloud_gates(project_path: Path, existing: dict, version_info: dict) -> list:
    """`--update` im Plugin-Modus mit Pin: Pin, Baustein und Eintraege erneuern (#522)."""
    version_info["cloud_ref"] = existing.get("cloud_ref")
    version_info["cloud_sha"] = existing.get("cloud_sha")
    pin = resolve_cloud_pin()
    if pin is None:
        print(f"  WARNING: Release-Tag {CLOUD_TAG_PREFIX}{FRAMEWORK_VERSION} nicht aufloesbar — "
              "Cloud-Gates bleiben auf dem bisherigen Pin.")
        return []
    try:
        plan = _cloud_gate_plan(project_path)
    except (OSError, ValueError) as e:
        print(f"  WARNING: Cloud-Gates nicht erneuert ({e}) — bisheriger Pin bleibt.")
        return []
    version_info.update(cloud_ref=pin[0], cloud_sha=pin[1])
    changed = [str(p.relative_to(project_path)) for p in _write_changed(plan)]
    return changed + [f"{rel} (entfernt)" for rel in _prune_cloud_agents(project_path)]


def generate_config_yaml(project_path: Path, modules: list):
    """Generate project-level config.yaml."""
    config_src = FRAMEWORK_ROOT / "config.yaml"
    config_dst = project_path / "openspec.yaml"

    if config_src.exists():
        shutil.copy(config_src, config_dst)

        # Update project path in config
        content = config_dst.read_text()
        content = content.replace(
            'base_path: "/path/to/project"',
            f'base_path: "{project_path}"'
        )
        content = content.replace(
            'name: "My Project"',
            f'name: "{project_path.name}"'
        )

        # Enable modules
        for module in modules:
            content = content.replace(
                f'{module.replace("-", "_")}:\n    enabled: false',
                f'{module.replace("-", "_")}:\n    enabled: true'
            )

        config_dst.write_text(content)
        print(f"  Generated: openspec.yaml")


def create_spec_template(project_path: Path):
    """Create the spec template file."""
    template_content = '''---
entity_id: entity_name
type: module
created: {date}
updated: {date}
status: draft
version: "1.0"
tags: []
---

# Entity Name

## Approval

- [ ] Approved

## Purpose

[1-2 sentences: What does this entity do? Why does it exist?]

## Source

- **File:** `path/to/file`
- **Identifier:** `class/function name`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| | | |

## Scope

- **Affected Files:** `path/to/file`
- **Estimated Changes:** ~N LoC

## Implementation Details

```
[Code or logic description]
```

## Expected Behavior

- **Input:** [description]
- **Output:** [description]
- **Side effects:** [if any]

## Known Limitations

- [Any limitations or edge cases]

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] [beobachtbares Ergebnis, an dem der PO „fertig“ erkennt — kein „Code gemerged“]
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given <Vorbedingung> / When <Aktion> / Then <beobachtbares Ergebnis>
  - Test: *(wird nach der TDD-RED-Phase eingetragen)*

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):
- `pytest tests/test_entity.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** [ADR-NNNN oder "keine"]
- **Rationale:** [kurz: warum diese Entscheidung bzw. warum keine nötig ist]

## Changelog

- {date}: Initial spec created
'''.format(date=datetime.now().strftime("%Y-%m-%d"))

    template_path = project_path / "docs" / "specs" / "_template.md"
    template_path.write_text(template_content)
    print(f"  Created: docs/specs/_template.md")


def create_workflows_dir(project_path: Path):
    """Create .claude/workflows/ directory for v3 isolated workflow state."""
    wf_dir = project_path / ".claude" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    archive_dir = wf_dir / "_archive"
    archive_dir.mkdir(exist_ok=True)
    print(f"  Created: .claude/workflows/ (v3 isolated state)")
    print(f"  Created: .claude/workflows/_archive/")


def create_claude_md(project_path: Path):
    """Create initial CLAUDE.md file."""
    content = f'''# CLAUDE.md

This file provides guidance to Claude Code when working with this repository.

Generated by OpenSpec Framework v{FRAMEWORK_VERSION} on {datetime.now().strftime("%Y-%m-%d")}

---

## How to Start (First Conversation)

**New feature or bug fix:**
```
Start a new workflow for [feature/bug name]:
python3 .claude/hooks/workflow.py start "[workflow-name]"
Then use /10-context to begin.
```

**Check current state:**
```
python3 .claude/hooks/workflow.py status
python3 .claude/hooks/workflow.py list
```

---

## The 8-Phase Workflow

| Phase | Command | Gate |
|-------|---------|------|
| 1 — Context | `/10-context` | — |
| 2 — Analysis | `/20-analyse` | — |
| 3 — Spec | `/30-write-spec` | Spec must have `## Acceptance Criteria` with `AC-N` entries |
| 4 — Approval | User: "approved" | **HUMAN GATE** — hooks detect keyword |
| 5 — TDD RED | `/40-tdd-red` | Real failing test artifacts required |
| 6 — Implement | `/50-implement` | Code edits blocked until RED artifacts exist + AC present |
| 6b — Adversary | Auto after `/50-implement` | VERIFIED verdict + a valid, stamped dialog artifact required to commit |
| 7 — Validate | `/60-validate` | AMBIGUOUS verdict blocks commit |
| 8 — Complete | `workflow.py write-log && workflow.py finish` | Execution log required |

**Hooks enforce every gate.** Skipping phases is blocked, not just discouraged.

---

## Slash Commands

| Command | Purpose |
|---------|---------|
| `/10-context` | Phase 1: Collect relevant context |
| `/20-analyse` | Phase 2: Analyse requirements |
| `/30-write-spec` | Phase 3: Create specification |
| `/40-tdd-red` | Phase 5: Write failing tests |
| `/50-implement` | Phase 6: Implement (make tests green) |
| `/60-validate` | Phase 7: Validate |
| `/01-feature` | Plan a new feature |
| `/80-workflow` | Manage workflows |
| `/81-add-artifact` | Register test artifacts |

---

## Workflow State Management

```bash
# Start / switch
python3 .claude/hooks/workflow.py start "feature-login"
python3 .claude/hooks/workflow.py switch "bugfix-crash"

# Track progress
python3 .claude/hooks/workflow.py status       # phase, LoC delta, log status
python3 .claude/hooks/workflow.py list

# Complete a workflow (requires execution log)
python3 .claude/hooks/workflow.py write-log success
python3 .claude/hooks/workflow.py finish
```

---

## Enforcement Rules

- **Code edits** blocked unless in phase6+ with RED artifacts and `## Acceptance Criteria` in spec
- **LoC limit**: Max 250 lines changed per workflow (override: `workflow.py set-field loc_limit_override <N>`)
- **git commit** blocked unless adversary verdict is VERIFIED and a valid, stamped dialog artifact matches the current code
- **AMBIGUOUS** verdict blocks commit — requires: `workflow.py override-ambiguous "<reason>"`
- **Stop-lock**: Say "stop" to freeze all edits; "resume" to unfreeze

---

## Spec Format

All specs must contain:
```markdown
## Acceptance Criteria

- **AC-1:** Given <precondition> / When <action> / Then <observable outcome>
  - Test: (test file:function after TDD RED)

## Approval
- [ ] Approved
```

Template: `docs/specs/_template.md`

---

## Context Budget (tokens)

Re-reading a 200k-token context costs about five times a 40k one, and most re-reading happens above 100k:
- `post_bash.py` measures the context from the transcript and warns at `context_budget.clear_threshold_tokens` (default 100000). `workflow.py context` prints `CONTEXT_CUT=on|off` and, last, `CONTEXT_STOP=on|off`; at `CONTEXT_STOP=on` (mode manual only) the phase commands end the turn with the checkpoint instead of chaining — state is on disk, `/clear` is safe. In auto mode the chain continues (`CONTEXT_REASON=AUTO_NO_CLEAR`); Herdr types nothing into the session (auto-/clear removed in 4.24.0, #663).
- Delegate lookups ("where is X used?") to an Explore subagent; read with line ranges, not whole files.
- Bundle calls: `workflow.py batch status -- phase phase6_implement`; `python3 .claude/scripts/ship.py [--merge squash]` pushes, opens the PR and waits for CI in one step.

---

## GitHub Issues

All features and bugs are tracked as GitHub Issues:
- Feature: `gh issue create --title "feat: ..." --label "enhancement"`
- Bug: `gh issue create --title "bug: ..." --label "bug"`
- Link to workflow: `workflow.py set-field github_issue <N>`
'''

    claude_md_path = project_path / "CLAUDE.md"
    if not claude_md_path.exists():
        claude_md_path.write_text(content)
        print(f"  Created: CLAUDE.md")
    else:
        print(f"  Skipped: CLAUDE.md (already exists)")


def update_project(project_path: Path, modules: list, force: bool = False):
    """Update an existing project installation."""
    print(f"\nOpenSpec Framework Update")
    print(f"=========================")
    print(f"Framework version: {FRAMEWORK_VERSION}")
    print(f"Project: {project_path}")
    print()

    # Track changes
    new_files = []
    manifest = load_manifest(project_path)
    report = SyncReport()

    def sync_dir(src_dir: Path, pattern: str, dst_dir: Path, render=None) -> None:
        if not src_dir.exists():
            return
        for src in sorted(src_dir.glob(pattern)):
            if not src.is_file():
                continue
            content = render(src).encode() if render else src.read_bytes()
            sync_file(project_path, dst_dir / src.name, content, manifest, report, force,
                      mode=src.stat().st_mode)

    # Vor den Sync-Laeufen gelesen (#562/#566): im Plugin-Modus (mit und ohne
    # Cloud-Pin) erneuert allein refresh_plugin_rollout Shims und Kurzbefehle;
    # ein Spiegeln von core/hooks und core/commands machte sie zu Vollkopien.
    version_file = project_path / ".claude" / "framework_version.json"
    existing = {}
    if version_file.exists():
        try:
            existing = json.loads(version_file.read_text())
        except (json.JSONDecodeError, OSError):
            # Unlesbare Datei wird neu aufgebaut — aber nicht stillschweigend.
            print("  WARNING: .claude/framework_version.json unlesbar, wird neu geschrieben")
            existing = {}
    if not isinstance(existing, dict):
        existing = {}
    pinned = bool(existing.get("plugin_mode")
                  and (existing.get("cloud_ref") or existing.get("cloud_sha")))
    plugin = bool(existing.get("plugin_mode"))

    hooks_dst = project_path / ".claude" / "hooks"
    if hooks_dst.exists() and not plugin:
        sync_dir(CORE_DIR / "hooks", "*.py", hooks_dst)

    # CI-Gate mitziehen (Script immer, Action-Vorlage nur falls fehlend)
    install_ci_gate(project_path)

    commands_dst = project_path / ".claude" / "commands"
    if commands_dst.exists() and not plugin:
        sync_dir(CORE_DIR / "commands", "*.md", commands_dst,
                 render=lambda src: copy_command_text(src.read_text()))

    # #577: im Plugin-Modus pflegt allein refresh_cloud_gates markierte Kopien;
    # sync_dir schriebe unmarkierte Kopien (Flip-Flop, Manifest-.new-Dateien).
    agents_dst = project_path / ".claude" / "agents"
    if agents_dst.exists() and not plugin:
        sync_dir(CORE_DIR / "agents", "*.md", agents_dst)
    if agents_dst.exists() and plugin:  # #577 AC-15: vor save_manifest
        new_files += [f"cloud agents: {rel} (uebernommen)"
                      for rel in adopt_manifest_agents(project_path, manifest)]

    if (CORE_DIR / "tools").exists():
        sync_dir(CORE_DIR / "tools", "*.py", project_path / ".claude" / "tools")

    # Update modules — dieselbe Regel wie fuer Core-Dateien (#72)
    for module in modules:
        module_dir = MODULES_DIR / module
        if module_dir.exists():
            print(f"\nUpdating module: {module}...")
            install_module(project_path, module, manifest=manifest, report=report, force=force)

    save_manifest(project_path, manifest)
    updated = report.updated
    skipped = report.unchanged
    new_files.extend(report.new)

    # Laufzeit-Eintraege nachziehen — auch in Projekten, die vor #78
    # installiert wurden.
    ensure_gitignore_entries(project_path)

    # Update version tracking
    #
    # Der vorherige Stand schrieb die Datei blind neu und verlor dabei
    # `plugin_mode`, `version_source` und `note` — ein Plugin-Modus-Projekt
    # galt nach jedem `--update` als Copy-Modus-Projekt, und die in 3.26.0
    # entfernte Falschauskunft ("framework_version" im Plugin-Modus) kehrte
    # zurueck. Ein Update ist kein Moduswechsel (Issue #159).
    # `existing` wurde vor den Sync-Laeufen gelesen (#562).
    if existing.get("plugin_mode"):
        version_info = {
            # Bewusst None — siehe PLUGIN_MODE_VERSION_NOTE.
            "framework_version": None,
            "version_source": PLUGIN_MODE_VERSION_SOURCE,
            "note": PLUGIN_MODE_VERSION_NOTE,
            "installed": existing.get("installed"),
            "last_updated": datetime.now().isoformat(),
            "installed_modules": modules,
            "plugin_mode": True,
        }
        # #522: gesetzter Cloud-Pin bleibt erhalten und wird erneuert.
        # #566: ohne Pin nur Shims und markierte Kurzbefehle erneuern, kein Pin.
        if pinned:
            new_files += [f"cloud gates: {e}"
                          for e in refresh_cloud_gates(project_path, existing, version_info)]
            new_files += [f"cloud refresh: {e}" for e in refresh_plugin_rollout(project_path)]
        else:
            new_files += [f"plugin refresh: {e}" for e in refresh_plugin_rollout(project_path)]
            new_files += [f"cloud agents: {e}" for e in refresh_existing_cloud_agents(project_path)]
    else:
        version_info = {
            "framework_version": FRAMEWORK_VERSION,
            "last_updated": datetime.now().isoformat(),
            "installed_modules": modules,
        }
        if hooks_dst.exists():
            for entry in merge_missing_copy_mode_hooks(project_path, modules):
                new_files.append(f"hook registration: {entry}")
    with open(version_file, 'w') as f:
        json.dump(version_info, f, indent=2)

    # Print summary
    print("\n" + "=" * 50)
    print("Update Summary")
    print("=" * 50)

    if new_files:
        print(f"\nNew files ({len(new_files)}):")
        for f in new_files:
            print(f"  + {f}")

    if updated:
        print(f"\nUpdated ({len(updated)}):")
        for f in updated:
            print(f"  ~ {f}")

    if skipped and not force:
        print(f"\nUnchanged ({len(skipped)}): Use --force to overwrite all")

    print_sync_warnings(report)

    print(f"\nFramework updated to version {FRAMEWORK_VERSION}")


def generate_command_aliases(project_path: Path) -> None:
    """Generate short command aliases in .claude/commands/<name>.md.

    For every skill under FRAMEWORK_ROOT/skills/ that has a SKILL.md, write a
    command file so that `/name` behaves like `/agent-os-openspec:name`. Each
    generated file carries a marker on the first line after its frontmatter
    (#251; keeps the frontmatter parseable) so migrate_to_plugin.py does not
    mistake it for a legacy duplicate.

    Two alias strategies, depending on the target skill's
    `disable-model-invocation` frontmatter:
      - false (model may self-invoke) → thin text redirect
        (`/agent-os-openspec:name $ARGUMENTS`). Claude resolves this via the
        Skill tool, which is allowed for these skills.
      - true (only direct user `/name` typing allowed, e.g. Implement/
        Validate/Deploy phases) → a text redirect would still make Claude
        resolve it via the Skill tool, which the harness then blocks with
        "cannot be used with Skill tool due to disable-model-invocation" —
        breaking the alias entirely. So instead the full SKILL.md body is
        embedded verbatim: the harness then executes the alias command
        directly as a real user-typed command, no Skill-tool call involved.

    Overwrite rules per target file:
      - missing            → create
      - marker (old or new position) → update (overwrite)
      - no marker          → skip (assumed project-specific custom command)

    KNOWN ISSUE (#87): Claude Code resolves same-named commands from
    `~/.claude/commands/` (user scope) and `<project>/.claude/commands/`
    (project scope) with **user scope winning**, contrary to the documented
    project > user precedence. Running this function against the home
    directory therefore silently shadows any project's own unmarked
    `.claude/commands/<name>.md` for every project on the machine — verified
    live for `70-deploy` (see #87). This is a Claude Code harness behaviour,
    not something this function can correct at runtime; see the warning
    printed below and `docs/specs/short-command-aliases.md` for mitigation.
    """
    skills_dir = FRAMEWORK_ROOT / "skills"
    commands_dir = project_path / ".claude" / "commands"
    commands_dir.mkdir(parents=True, exist_ok=True)

    names = skill_names(skills_dir)

    created = 0
    updated = 0
    skipped: list[str] = []

    for name in names:
        target = commands_dir / f"{name}.md"
        skill_text = (skills_dir / name / "SKILL.md").read_text()
        content = alias_content(name, skill_text)

        if not target.exists():
            target.write_text(content)
            created += 1
            continue

        existing = _read_or_none(target)  # unlesbar (Rechte, kein UTF-8): nie ueberschreiben (#353)
        if existing is None:
            skipped.append(f"{name}.md (unlesbar)")
        elif is_alias_file(existing):
            target.write_text(content)
            updated += 1
        else:
            skipped.append(f"{name}.md")

    print(
        f"Command aliases: {created} created, {updated} updated, "
        f"{len(skipped)} skipped."
    )
    for name in skipped:
        print(f"  SKIPPED (custom command exists or unreadable): {name}")

    if project_path.resolve() == Path.home().resolve():
        full_content_names = [
            name for name in names
            if embeds_full_skill((skills_dir / name / "SKILL.md").read_text())
        ]
        if full_content_names:
            print(
                "\nWARNING: Global run detected (~/.claude/commands/). Claude "
                "Code currently resolves same-named commands with user scope "
                "winning over project scope (confirmed bug, project scope is "
                "documented to win — see issue #87). The files just written "
                f"for {', '.join(full_content_names)} will therefore SHADOW "
                "any project's own .claude/commands/<name>.md of the same "
                "name on this machine, even projects with a real, unmarked "
                "custom command for that name. Check every project that "
                "defines its own version of these commands before relying "
                "on '/<name>' there — prefer running --command-aliases "
                "per-project instead of globally if any project customizes "
                "these names."
            )


def refresh_command_aliases(scope_path: Path) -> None:
    """Erneuert veraltete Framework-Aliase in <scope>/.claude/commands/.

    Anders als generate_command_aliases legt dieser Modus NIE eine Datei an:
    nur bereits vorhandene, markierte und veraltete Kopien werden ueber-
    schrieben. Damit kann er nichts ueberschatten (#87) und ist auch fuer
    `~` sicher. Symlinks und nicht schreibbare Dateien werden als
    `Skipped:` gemeldet statt angefasst (#400).
    """
    sys.path.insert(0, str(FRAMEWORK_ROOT / "core" / "hooks"))
    from alias_sync import refresh_aliases

    # Kernlogik geteilt mit dem Start-Hinweis (#399); Aliase entfernter
    # Befehle (z.B. 00-bug, #333) werden nur geloescht, wenn markiert.
    skipped: list = []
    stale, removed = refresh_aliases(
        FRAMEWORK_ROOT / "skills", scope_path / ".claude" / "commands",
        FRAMEWORK_VERSION, skipped=skipped,
    )
    for name in stale:
        print(f"  Refreshed: {name}.md")
    for name in removed:
        print(f"  Removed: {name}")
    for entry in skipped:
        print(f"  Skipped: {entry}")
    summary = f"Command aliases: {len(stale)} refreshed, {len(removed)} removed, none created"
    print(f"{summary}, {len(skipped)} skipped." if skipped else f"{summary}.")


def remove_command_aliases(scope_path: Path) -> None:
    """Loescht markierte Framework-Aliase in <scope>/.claude/commands/ (#251).

    Nur Dateien mit Alias-Marker werden geloescht; projekteigene (unmarkierte)
    Befehle bleiben stehen und werden als `Kept:` gemeldet. Legt nie etwas an.
    """
    sys.path.insert(0, str(FRAMEWORK_ROOT / "core" / "hooks"))
    from alias_sync import find_aliases

    commands_dir = scope_path / ".claude" / "commands"
    aliases = find_aliases(commands_dir)
    for path in aliases:
        path.unlink()
        print(f"  Removed: {path.name}")
    kept = sorted(
        p for p in commands_dir.glob("*.md") if p.is_file()
    ) if commands_dir.is_dir() else []
    for path in kept:
        print(f"  Kept: {path.name}")
    print(f"Command aliases: {len(aliases)} removed, {len(kept)} kept.")


def main():
    parser = argparse.ArgumentParser(
        description="Install or update OpenSpec Framework for a project",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Fresh installation (legacy mode — hooks copied to .claude/hooks/)
  python3 setup.py /path/to/project
  python3 setup.py /path/to/project --module home-assistant

  # Plugin mode (no file copying — uses ${CLAUDE_PLUGIN_ROOT} references)
  python3 setup.py /path/to/project --plugin-mode
  python3 setup.py /path/to/project --plugin-mode --module ios-swiftui

  # Update existing installation
  python3 setup.py /path/to/project --update
  python3 setup.py /path/to/project --update --force

  # Generate short command aliases (/name → /agent-os-openspec:name)
  python3 setup.py /path/to/project --command-aliases   # recommended default: per-project
  python3 setup.py ~ --command-aliases          # global — see WARNING below if any
                                                 # project has its own custom version of
                                                 # 50-implement/60-validate/70-deploy/
                                                 # 80-workflow/81-add-artifact/99-reset
                                                 # (issue #87: global shadows project
                                                 # commands due to a Claude Code
                                                 # scope-precedence bug)

Available modules:
  ios-swiftui     - iOS/SwiftUI standards, agents, and workflows
  home-assistant  - Home Assistant specific hooks and agents
  generic         - Generic optional hooks (bug tracking, etc.)
"""
    )

    parser.add_argument(
        "project_path",
        help="Path to the project to install framework into"
    )

    parser.add_argument(
        "--module", "-m",
        action="append",
        dest="modules",
        default=[],
        help="Install specific module (can be used multiple times)"
    )

    parser.add_argument(
        "--update", "-u",
        action="store_true",
        help="Update existing installation instead of fresh install"
    )

    parser.add_argument(
        "--force", "-f",
        action="store_true",
        help="Force overwrite all files during update"
    )

    parser.add_argument(
        "--skip-hooks",
        action="store_true",
        help="Skip generating settings.json hooks configuration"
    )

    parser.add_argument(
        "--plugin-mode",
        action="store_true",
        help=(
            "Install in plugin mode: no hooks copied, settings.json references "
            "${CLAUDE_PLUGIN_ROOT}/core/hooks/ instead of local .claude/hooks/"
        )
    )

    parser.add_argument(
        "--cloud-gates", action="store_true",
        help="Plugin-mode only: register all hooks for cloud sessions via "
             ".claude/cloud_bootstrap.py and pin the release tag (#522)")

    parser.add_argument(
        "--command-aliases",
        action="store_true",
        help=(
            "Generate short command aliases in .claude/commands/<name>.md that "
            "redirect to /agent-os-openspec:<name> (opt-in, no install/update)"
        )
    )

    parser.add_argument(
        "--refresh-aliases",
        action="store_true",
        help=(
            "Refresh outdated command aliases that already exist in "
            ".claude/commands/ (never creates files; safe for ~ as well)"
        )
    )

    parser.add_argument(
        "--remove-aliases",
        action="store_true",
        help=(
            "Remove marked command aliases from .claude/commands/ (never "
            "creates files; unmarked project commands are kept)"
        )
    )

    parser.add_argument(
        "--global",
        action="store_true",
        dest="global_scope",
        help="With --remove-aliases: act on ~/.claude/commands/ instead of the project"
    )

    parser.add_argument(
        "--version", "-v",
        action="version",
        version=f"OpenSpec Framework {FRAMEWORK_VERSION}"
    )

    args = parser.parse_args()

    project_path = Path(args.project_path).resolve()

    if not project_path.exists():
        print(f"ERROR: Project path does not exist: {project_path}")
        sys.exit(1)

    if args.global_scope and not args.remove_aliases:
        print("WARNING: --global wirkt nur zusammen mit --remove-aliases "
              "und wird ignoriert.", file=sys.stderr)

    # Command aliases mode
    if args.remove_aliases:
        scope = Path.home() if args.global_scope else project_path
        remove_command_aliases(scope)
        return

    if args.refresh_aliases:
        refresh_command_aliases(project_path)
        return

    if args.command_aliases:
        generate_command_aliases(project_path)
        return

    # Cloud-Gates (#522); mit --update danach weiter
    if args.cloud_gates:
        rc = apply_cloud_gates(project_path)
        if rc or not args.update:
            sys.exit(rc)

    # Update mode
    if args.update:
        update_project(project_path, args.modules, args.force)
        return

    # Plugin mode
    if args.plugin_mode:
        install_plugin_mode(project_path, args.modules)
        return

    # Fresh installation
    print(f"\nOpenSpec Framework Setup")
    print(f"========================")
    print(f"Framework version: {FRAMEWORK_VERSION}")
    print(f"Project: {project_path}")
    print(f"Modules: {args.modules or ['core only']}")
    print()

    print("Creating directory structure...")
    create_directory_structure(project_path)

    # Also create artifacts directory for TDD
    (project_path / "docs" / "artifacts").mkdir(parents=True, exist_ok=True)
    (project_path / "docs" / "context").mkdir(parents=True, exist_ok=True)
    print("  Created: docs/artifacts/")
    print("  Created: docs/context/")

    print("\nCopying core components...")
    manifest = load_manifest(project_path)
    copy_core_components(project_path, manifest)
    install_ci_gate(project_path)

    for module in args.modules:
        print(f"\nInstalling module: {module}...")
        install_module(project_path, module, manifest=manifest, force=True)
    save_manifest(project_path, manifest)

    print("\nGenerating configuration...")
    generate_config_yaml(project_path, args.modules)
    create_spec_template(project_path)
    create_workflows_dir(project_path)
    ensure_gitignore_entries(project_path)

    # Save version info
    version_file = project_path / ".claude" / "framework_version.json"
    version_info = {
        "framework_version": FRAMEWORK_VERSION,
        "installed": datetime.now().isoformat(),
        "installed_modules": args.modules,
    }
    with open(version_file, 'w') as f:
        json.dump(version_info, f, indent=2)
    print("  Created: .claude/framework_version.json")

    if not args.skip_hooks:
        generate_settings_json(project_path, args.modules)

    print("\nCreating CLAUDE.md...")
    create_claude_md(project_path)

    print("\n" + "=" * 50)
    print("Setup complete!")
    print("=" * 50)
    print(f"""
Framework version: {FRAMEWORK_VERSION}

Workflow v3 (consolidated hooks):
  /10-context   -> Gather relevant context (Phase 1)
  /20-analyse   -> Analyse requirements (Phase 2)
  /30-write-spec -> Create specification (Phase 3)
  "approved" -> User approval (Phase 4)
  /40-tdd-red   -> Write failing tests (Phase 5)
  /50-implement -> Make tests pass (Phase 6)
  /60-validate  -> Validation (Phase 7)

Hook architecture: 4 consolidated hooks (edit_gate, bash_gate, post_bash, phase_listener)
State: Isolated per-workflow JSON in .claude/workflows/

Workflow CLI:
  python3 .claude/hooks/workflow.py start <name>
  python3 .claude/hooks/workflow.py switch <name>
  python3 .claude/hooks/workflow.py status
  python3 .claude/hooks/workflow.py list

Migration from v2:
  python3 .claude/hooks/migrate_state.py          # Dry run
  python3 .claude/hooks/migrate_state.py --apply  # Migrate

Next steps:
1. Review openspec.yaml and customize for your project
2. Update protected_paths to match your project structure
3. Add specs to docs/specs/ as you develop
""")


if __name__ == "__main__":
    main()
