#!/usr/bin/env python3
"""
OpenSpec Framework - Configuration Loader

Shared module for loading and accessing framework configuration.
All hooks import this to get consistent config access.

Supports:
- openspec.yaml / config.yaml - Main configuration
- settings.local.json - Local overrides (NOT in git, for credentials etc.)

Eine `config.yaml` direkt im Projekt-Root zaehlt nur als Plugin-Config, wenn sie
mindestens einen Plugin-Block enthaelt (`is_plugin_config()`, Issue #372) — sonst
ist es vermutlich die Config der App selbst und wird uebergangen.
`openspec.yaml`, `.openspec.yaml` und alles unter `.claude/` gelten ungeprueft.
"""

try:  # Mindestversion Python 3.10 (#785), vor allen anderen Importen
    import py_version_guard  # noqa: F401
except ImportError:  # Hooks-Ordner nicht im sys.path oder Guard nicht mitkopiert
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    try:
        import py_version_guard  # noqa: F401
    except ImportError:
        pass

import os
import json
import re
import sys
from pathlib import Path
from functools import lru_cache

# Re-export for projects that imported from config_loader before Plugin migration
from hook_utils import find_main_repo_from_worktree  # noqa: F401

try:
    import yaml
except ImportError:
    print("WARNING: PyYAML not installed. Install with: pip install pyyaml", file=sys.stderr)
    yaml = None

# Config file search order
CONFIG_NAMES = ["openspec.yaml", "config.yaml", ".openspec.yaml"]

# Issue #372: Eine `config.yaml` im Projekt-Root kann der App gehoeren (Fundfall:
# Go-Dienst mit Bot-Token). Sie gilt nur dann als Plugin-Config, wenn sie einen
# dieser unverwechselbaren Plugin-Bloecke enthaelt.
PLUGIN_CONFIG_KEYS = frozenset({
    "framework", "workflow", "specs", "strict_code_gate", "secrets_guard",
    "secret_egress_guard", "credentials_guard", "dependency_dir_guard",
    "fast_track", "pre_commit", "stop_lock", "override_token", "tdd",
    "adversary_gate", "adversary_risk", "adversary_coverage_gate", "adr_gate",
    "po_briefing_gate", "ci_spec_gate", "ci_adversary_gate", "session_banner", "effort_budget",
    "precondition_section_gate", "precondition_origins", "observable_surface",
    "scope_guard", "spec_validation", "bash_gate", "e2e_scope", "claude_md",
    "protected_paths", "always_allowed", "home_assistant", "ios_swiftui",
    "bug_fix", "e2e_tests", "output_specs", "qa_gate", "herdr", "autonomy",
    "context_budget", "auftrag", "next_suggestion", "mention_guard", "time_estimate",
    "issue_claim", "plugin_refresh", "worktree", "main_folder",
})

# Namen, die auch eine App-Config plausibel verwendet — allein qualifizieren
# sie eine Datei NICHT als Plugin-Config (#372).
GENERIC_CONFIG_KEYS = frozenset({"project", "agents", "deploy", "modules", "hooks"})

# Obergrenze fuer die Plugin-Erkennung: groessere Dateien nur per Regex auf
# den ersten 256 KB, ohne YAML-Parse (#372).
_MAX_PROBE_BYTES = 256 * 1024

_TOP_LEVEL_KEY_RE = re.compile(r"^[\"']?([A-Za-z_][\w-]*)[\"']?\s*:", re.MULTILINE)


def is_plugin_config(path: Path) -> bool:
    """True, wenn `path` mindestens einen Plugin-Block auf oberster Ebene hat.

    Schluessel kommen aus PyYAML (deckt auch Flow-/JSON-Stil ab); ist YAML
    kaputt oder PyYAML fehlt, greift ein Regex auf Spalte-0-Schluessel.
    Wirft nie — unlesbar heisst False.
    """
    try:
        p = Path(path)
        if not p.is_file():  # FIFO/Geraet/Ordner: nicht lesen, sonst haengt der Hook
            return False
        with open(p, "r", errors="ignore") as fh:
            text = fh.read(_MAX_PROBE_BYTES + 1)
    except Exception:
        return False
    return is_plugin_config_text(text)


def is_plugin_config_text(text) -> bool:
    """Wie `is_plugin_config`, aber fuer einen Inhalt statt einer Datei (#473).

    Gemeinsame Erkennung fuer Datei und geplanten Schreibinhalt (Write/Edit),
    kein zweiter Parser. Wirft nie — kein String heisst False.
    """
    if not isinstance(text, str):
        return False
    keys: "set[str] | None" = None
    if len(text) > _MAX_PROBE_BYTES:
        text = text[:_MAX_PROBE_BYTES]  # grosse Datei: kein YAML-Parse, nur Regex
    elif yaml is not None:
        try:
            data = yaml.safe_load(text)
            if isinstance(data, dict):
                keys = {str(k) for k in data}
        except Exception:
            keys = None
    if keys is None:
        keys = set(_TOP_LEVEL_KEY_RE.findall(text))
    return bool(keys & PLUGIN_CONFIG_KEYS)


# Issue #622: Reine Anzeige-Abschnitte der wirksamen Config — per Edit/Write ohne
# Override aenderbar (edit_gate 0a). Bewusst eine FESTE Liste statt „jeder neue
# Abschnitt“: ein beliebiger neuer Abschnitt (etwa `adversary_coverage_gate:
# {enabled: false}`) koennte ein Gate abschalten; ob ein Schluessel gate-fremd ist,
# laesst sich nicht aus dem Namen erraten. `herdr`, `autonomy`, `auftrag` und
# `context_budget` steuern Ablaeufe (Auto-/clear, Autonomie, Auto-Kette,
# Kontext-Schnitt) und gehoeren NICHT hierher. Neue Eintraege nur per
# Code-Aenderung mit Workflow (Spec + Test).
DISPLAY_ONLY_CONFIG_KEYS = ("next_suggestion", "time_estimate")


class _StrictConfigError(Exception):
    """Strenger Config-Loader (#622): doppelter Schluessel oder Alias."""


if yaml is not None:
    class _StrictConfigLoader(yaml.SafeLoader):
        """SafeLoader ohne doppelte Schluessel (jede Ebene) und ohne Aliase (#622).

        PyYAML nimmt bei doppelten Schluesseln still den letzten Wert — ein
        verdeckter Schutzschalter fiele so nicht auf. Aliase sind verboten, damit
        der rekursive Vergleich nie geteilte/zyklische Strukturen durchlaeuft.
        """

        def compose_node(self, parent, index):
            if self.check_event(yaml.events.AliasEvent):
                raise _StrictConfigError("Alias")
            return super().compose_node(parent, index)

        def construct_mapping(self, node, deep=False):
            if isinstance(node, yaml.MappingNode):
                self.flatten_mapping(node)
                seen = set()
                for key_node, _value in node.value:
                    key = self.construct_object(key_node, deep=True)
                    if key in seen:
                        raise _StrictConfigError("doppelter Schluessel")
                    seen.add(key)
            return super().construct_mapping(node, deep=deep)


def _typed_items(mapping: dict) -> dict:
    """Schluessel typstrikt machen: 1, True und "1" bleiben verschieden (#622)."""
    return {(type(k), k): v for k, v in mapping.items()}


def _strict_equal(a, b) -> bool:
    """Rekursiver Vergleich mit Typ-Gleichheit (1 ≠ True, "true" ≠ True) (#622)."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        ta, tb = _typed_items(a), _typed_items(b)
        return ta.keys() == tb.keys() and all(_strict_equal(ta[k], tb[k]) for k in ta)
    if isinstance(a, list):
        return len(a) == len(b) and all(_strict_equal(x, y) for x, y in zip(a, b))
    return a == b


def display_only_change(old_text, new_text) -> bool:
    """True, wenn `new_text` gegenueber `old_text` nur Anzeige-Abschnitte aendert (#622).

    Beide Fassungen muessen mit dem strengen Loader (keine doppelten Schluessel,
    keine Aliase) als Mapping lesbar sein; jeder Top-Level-Schluessel ausserhalb
    von DISPLAY_ONLY_CONFIG_KEYS ist in beiden gleich vorhanden und typstrikt
    gleich im Wert. Anzeige-Abschnitte duerfen dazukommen, sich aendern oder
    wegfallen; Kommentare/Formatierung zaehlen nicht. Pur; wirft nie — jeder
    Zweifel heisst False (fail-closed).
    """
    try:
        if yaml is None or not isinstance(old_text, str) or not isinstance(new_text, str):
            return False
        old = yaml.load(old_text, Loader=_StrictConfigLoader)  # noqa: S506 (SafeLoader-Basis)
        new = yaml.load(new_text, Loader=_StrictConfigLoader)  # noqa: S506
        if not isinstance(old, dict) or not isinstance(new, dict):
            return False

        def gate_part(data: dict) -> dict:
            return {k: v for k, v in data.items()
                    if not (type(k) is str and k in DISPLAY_ONLY_CONFIG_KEYS)}

        return _strict_equal(gate_part(old), gate_part(new))
    except Exception:
        return False


def _is_root_app_config(root: Path, candidate: Path) -> bool:
    """True fuer eine `config.yaml` direkt im Root ohne Plugin-Block (#372)."""
    return candidate == root / "config.yaml" and not is_plugin_config(candidate)


# Local override file (should be in .gitignore)
LOCAL_OVERRIDE_NAMES = ["settings.local.json", ".settings.local.json"]


@lru_cache(maxsize=1)
def find_project_root() -> Path:
    """Find project root by looking for config file or .git directory.

    Worktree-transparent: if inside a git worktree (.git is a file, not a
    directory), resolves to the main repo root so that workflow state files
    are always written to the same location regardless of worktree context.
    """
    # CLAUDE_PROJECT_DIR hat höchste Priorität (gesetzt von Claude Code im Plugin-Modus)
    env_dir = os.environ.get("CLAUDE_PROJECT_DIR", "").strip()
    if env_dir:
        p = Path(env_dir)
        main = find_main_repo_from_worktree(p)
        return main if main is not None else p

    current = Path.cwd()

    # Worktree-Erkennung: .git ist eine Datei → Haupt-Repo ableiten
    main = find_main_repo_from_worktree(current)
    if main is not None:
        return main

    while current != current.parent:
        # Check for config files
        for config_name in CONFIG_NAMES:
            candidate = current / config_name
            if candidate.exists() and not _is_root_app_config(current, candidate):
                return current
            if (current / ".claude" / config_name).exists():
                return current

        # Check for .git directory (file = worktree, already handled above)
        if (current / ".git").is_dir():
            return current

        current = current.parent

    return Path.cwd()


def _find_config_file(root: Path) -> "Path | None":
    """Erste Config-Datei unter `root` gemaess CONFIG_NAMES, oder None.

    Bewusst NICHT gecacht: `config_source_note()` fragt damit einen zweiten
    Baum ab, waehrend `load_config()` seinen eigenen behaelt.
    Eine Root-`config.yaml` ohne Plugin-Block wird uebergangen (#372).
    """
    for config_name in CONFIG_NAMES:
        candidate = root / config_name
        if candidate.exists() and not _is_root_app_config(root, candidate):
            return candidate
        candidate = root / ".claude" / config_name
        if candidate.exists():
            return candidate
    return None


# Oeffentlicher Name fuer Werkzeuge ausserhalb der Hooks (scripts/ci_spec_gate.py).
find_config_file = _find_config_file


def protected_config_paths(root, new_content=None) -> "list[Path]":
    """Schreibgeschuetzte Config-Pfade unter `root` in Suchreihenfolge (#473).

    Enthalten: die wirksame Datei und jeder Kandidat davor (Anlegen machte ihn
    wirksam), ohne wirksame Datei alle Kandidaten; nachrangige bleiben frei.
    Die Root-`config.yaml` gehoert der App (#372) und zaehlt nur, wenn sie
    schon einen Plugin-Block hat oder `new_content` einen bringt — dann auch
    hinter der wirksamen Datei. `new_content=None`: Inhalt unbekannt.
    Wirft nie (Fehler: leere Liste, die Gates bleiben fail-open).
    """
    try:
        root = Path(root)
        app_config = root / "config.yaml"
        candidates = []
        for name in CONFIG_NAMES:
            candidates += [root / name, root / ".claude" / name]
        effective = find_config_file(root)
        limit = candidates.index(effective) if effective in candidates else len(candidates) - 1
        out = []
        for i, cand in enumerate(candidates):
            if cand == app_config:
                if is_plugin_config(cand) or is_plugin_config_text(new_content):
                    out.append(cand)
            elif i <= limit:
                out.append(cand)
        return out
    except Exception:
        return []


def user_settings_paths() -> "list[Path]":
    """Persoenliche Claude-Einstellungen, die den Autonomie-Schalter tragen (#481).

    `~/.claude/settings.json` und `settings.local.json` — auch wenn sie nicht
    existieren (Anlegen zaehlt). Ihr `env`-Block setzt `OPENSPEC_AUTONOMY`.
    Wirft nie (Fehler: leere Liste).
    """
    try:
        base = Path(os.path.expanduser("~/.claude"))
        return [base / "settings.json", base / "settings.local.json"]
    except Exception:
        return []


def config_path_hit(target, candidates) -> bool:
    """Trifft `target` einen der `candidates`? (#473, gemeinsam fuer edit_gate/bash_gate)

    Treffer ueber normierten absoluten Pfad, aufgeloesten Pfad (Symlink, `..`,
    Symlink-Ordner) oder `samefile` (Hardlink). Wirft nie.
    """
    try:
        target = os.path.expanduser(str(target))
        norm = os.path.normpath(os.path.abspath(target))
        real = Path(target).resolve()
    except Exception:
        return False
    for cand in candidates:
        try:
            if norm == os.path.normpath(os.path.abspath(str(cand))) \
                    or real == Path(cand).resolve():
                return True
            if os.path.exists(target) and os.path.exists(cand) \
                    and os.path.samefile(target, cand):
                return True
        except Exception:
            continue
    return False


def _skipped_app_config(root: Path) -> "Path | None":
    """Root-`config.yaml`, die als App-Config uebergangen wurde, sonst None (#372)."""
    try:
        candidate = root / "config.yaml"
        if candidate.exists() and _is_root_app_config(root, candidate):
            return candidate
    except Exception:
        pass
    return None


def skipped_app_config_note(root: "Path | None" = None) -> str:
    """Hinweis auf eine uebergangene Root-`config.yaml`, sonst "" (#372).

    Nur, wenn die Datei sonst tatsaechlich gewirkt haette — gewinnt ohnehin
    `openspec.yaml` (Root oder `.claude/`), ist ihr Uebergehen belanglos.
    Wirft nie.
    """
    try:
        root = root if root is not None else find_project_root()
        skipped = _skipped_app_config(root)
        if skipped is None:
            return ""
        effective = _find_config_file(root)
        if effective in (root / "openspec.yaml", root / ".claude" / "openspec.yaml"):
            return ""
        return (
            f"{skipped} übergangen — keine Plugin-Schlüssel (App-Config?). "
            "Plugin-Einstellungen gehören in openspec.yaml"
        )
    except Exception:
        return ""


def config_source_note() -> str:
    """Woher die Gate-Grenzen stammen — und ob der Arbeitsbaum etwas anderes sagt.

    Die Config wird bewusst aus dem HAUPTREPO gelesen, auch in Worktree-Sitzungen
    (`find_project_root()` loest dorthin auf). Gemessen wird dagegen im Worktree
    (`edit_gate._measurement_root()`, Issue #96). Diese Trennung ist gewollt: waere
    die Config worktree-first, koennte eine Sitzung ihr eigenes `max_loc_delta` im
    eigenen Branch anheben und weiterarbeiten — ohne Merge, ohne Review. Genau das
    Muster, das die Sperrmeldung des Gates verbietet.

    Der Preis ist Verwirrung: ein Eintrag, den man im Worktree vornimmt, wirkt
    nicht, und die Sperre sah bisher aus wie ein eigener Tippfehler (Issue #153).
    Diese Notiz macht die Quelle sichtbar. Wirft nie — eine Diagnose darf kein
    Gate zum Absturz bringen.
    """
    try:
        main_root = find_project_root()
        effective = _find_config_file(main_root)
        if merged_config_text(main_root) is not None:  # #885
            effective = f"gemergter Stand ({merged_config_ref(main_root)})"
        parts = [f"Grenzen aus: {effective or '<eingebaute Voreinstellung>'}"]
        skipped_note = skipped_app_config_note(main_root)
        if skipped_note:
            parts.append(skipped_note)

        from hook_utils import find_worktree_root
        worktree = find_worktree_root()
        if worktree is not None and worktree != main_root:
            local = _find_config_file(worktree)
            if local is not None:
                local_text = local.read_text()
                effective_text = effective_config_text(main_root)
                if local_text != effective_text:
                    parts.append(
                        f"{local} weicht davon ab und ist NICHT wirksam — die Config "
                        "wird absichtlich aus dem Hauptrepo gelesen, damit eine Sitzung "
                        "ihre eigene Grenze nicht ohne Merge anhebt. Wirksam nach dem "
                        "Merge, vorher: 'override' oder loc_limit_override"
                    )
        return " | ".join(parts)
    except Exception:
        return ""


@lru_cache(maxsize=1)
def load_config() -> dict:
    """
    Load configuration from project root.

    Load order (later overrides earlier):
    1. Default config (built-in)
    2. openspec.yaml / config.yaml (project config)
    3. settings.local.json (local overrides, NOT in git)
    """
    root = find_project_root()
    merged = merged_config_text(root)  # Worktree-Sitzung: gemergter Stand (#885)
    config_path = merged_config_ref(root) if merged is not None else _find_config_file(root)

    # Start with defaults
    config = get_default_config()

    # Merge main config if found
    if config_path and yaml is not None:
        try:
            if merged is None:
                merged = Path(config_path).read_text()
            file_config = yaml.safe_load(merged) or {}
            config = deep_merge(config, file_config)
        except Exception as e:
            print(f"WARNING: Failed to load config {config_path}: {e}", file=sys.stderr)

    # Load local overrides (settings.local.json)
    local_config = load_local_overrides(root)
    if local_config:
        config = deep_merge(config, local_config)

    return config


def secrets_guard_patterns(config: "dict | None" = None) -> "tuple[list, list]":
    """(sensitive_patterns, always_blocked) fuer secrets_guard UND bash_gate (#292).

    Grundsatz wie bei allen Grenzen (#153): die Config kommt aus dem Haupt-Ordner.
    Einzige Ausnahme: ein Worktree darf die secrets_guard-MUSTER seines Zweigs
    selbst setzen — sonst blockt eine im Zweig bereits verengte Liste weiter mit
    der alten, breiten Fassung harmlose Dateinamen (grep, ls, wc).

    Damit eine Sitzung den Schutz im eigenen Zweig nicht abschalten kann, bleiben
    die eingebauten Grundmuster (hook_utils.SECRETS_*: .env, credentials.json,
    private Keys, .pem, .key, *.secret.*) immer Teil der Liste; der Zweig ersetzt
    nur die projekteigenen Zusatzmuster. `enabled` wird nie aus dem Worktree
    gelesen. Ungueltige Regex aus dem Worktree werden verworfen. Wirft nie.
    """
    from hook_utils import SECRETS_ALWAYS_BLOCKED, SECRETS_SENSITIVE_PATTERNS
    base_sensitive, base_always = list(SECRETS_SENSITIVE_PATTERNS), list(SECRETS_ALWAYS_BLOCKED)
    try:
        cfg = (config if config is not None else load_config()).get("secrets_guard") or {}
    except Exception:
        cfg = {}
    sensitive = list(cfg.get("sensitive_patterns", base_sensitive))
    always = list(cfg.get("always_blocked", base_always))
    try:
        override = _worktree_secrets_section()
    except Exception:
        override = None
    if override:
        def floor(base: list, branch) -> list:
            valid = []
            for p in branch if isinstance(branch, list) else []:
                # Nur Text-Muster begrenzter Laenge: `!!binary` liefert bytes, die
                # re.compile annimmt, re.search auf str aber mit TypeError quittiert.
                if not isinstance(p, str) or len(p) > _MAX_BRANCH_PATTERN_LEN:
                    continue
                try:
                    re.compile(p)
                except Exception:  # re.error, TypeError, OverflowError (a{4294967296})
                    continue
                valid.append(p)
            return base + [p for p in valid if p not in base]
        if "sensitive_patterns" in override:
            sensitive = floor(base_sensitive, override["sensitive_patterns"])
        if "always_blocked" in override:
            always = floor(base_always, override["always_blocked"])
    return sensitive, always


_MAX_BRANCH_PATTERN_LEN = 200
# Groessere Zweig-Configs werden fuer secrets_guard ignoriert: YAML-Parsen kostet
# rein in Python ~1,7 s je 230 KB, und der Hook hat 5 s — ein Timeout liesse den
# Zugriff durch, BEVOR die Grundmuster pruefen (Pruefrunde 2 zu #292).
_MAX_BRANCH_CONFIG_BYTES = 64 * 1024


def secrets_guard_floor() -> "tuple[list, list] | None":
    """Eingebaute Grundmuster, wenn ein Worktree-Abschnitt wirkt — sonst None (#292).

    Die Hooks pruefen damit ZUERST allein gegen die Grundmuster: ein Muster aus
    dem Zweig (ReDoS, Absturz) kann die Entscheidung ueber .env & Co. dann nicht
    mehr verhindern. Ohne Worktree-Abschnitt bleibt alles wie bisher.
    """
    try:
        if not _worktree_secrets_section():
            return None
    except Exception:
        return None
    from hook_utils import SECRETS_ALWAYS_BLOCKED, SECRETS_SENSITIVE_PATTERNS
    return list(SECRETS_SENSITIVE_PATTERNS), list(SECRETS_ALWAYS_BLOCKED)


def _is_genuine_worktree_of(worktree: Path, main_root: Path) -> bool:
    """Ist `worktree` ein echter, registrierter Worktree des Repos unter `main_root`?

    Die `.git`-Datei allein beweist nichts (sie ist frei faelschbar). Verlangt:
    das dort genannte gitdir existiert, liegt unter `<main>/.git/worktrees/`
    und verweist seinerseits (Datei `gitdir`) zurueck auf genau diesen Worktree.
    """
    try:
        text = (worktree / ".git").read_text(errors="ignore")
        line = next((l for l in text.splitlines() if l.startswith("gitdir:")), "")
        gitdir = Path(line.split(":", 1)[1].strip())
        if not gitdir.is_absolute():
            gitdir = worktree / gitdir
        gitdir = gitdir.resolve()
        main_git = (main_root / ".git").resolve()
        if gitdir.parent != main_git / "worktrees" or not gitdir.is_dir():
            return False
        back = Path((gitdir / "gitdir").read_text(errors="ignore").strip())
        if not back.is_absolute():
            back = gitdir / back
        return back.resolve() == (worktree / ".git").resolve()
    except Exception:
        return False


def _session_worktree(main_root: Path) -> "Path | None":
    """Worktree-Wurzel der Sitzung, wenn sie ein echter Worktree des Repos unter `main_root` ist."""
    from hook_utils import find_worktree_root
    worktree = find_worktree_root()
    if worktree is None:
        return None
    try:
        if worktree.resolve() == main_root.resolve():
            return None
        # Nur ein echter Worktree DIESES Repos — nicht jeder Ordner mit einer
        # `.git`-Datei, in dem die CWD gerade steht.
        linked = find_main_repo_from_worktree(worktree)
        if linked is None:
            return None
        linked, main_r = linked.resolve(), main_root.resolve()
        if not (main_r == linked or linked in main_r.parents):
            return None
        return worktree if _is_genuine_worktree_of(worktree, linked) else None
    except OSError:
        return None


# Umgebungsvariablen, die einen git-Aufruf auf ein anderes Repo umlenken (#885).
_GIT_REDIRECT_VARS = (
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_NAMESPACE",
    "GIT_PREFIX", "GIT_CEILING_DIRECTORIES", "GIT_DISCOVERY_ACROSS_FILESYSTEM",
    "GIT_IMPLICIT_WORK_TREE", "GIT_GRAFT_FILE", "GIT_SHALLOW_FILE",
    "GIT_REPLACE_REF_BASE", "GIT_NO_REPLACE_OBJECTS",
)
_MERGED_REF = "refs/remotes/origin/HEAD"


_GIT_BUDGET_S = 3.0  # gemeinsame Zeitgrenze aller git-Aufrufe (F004)


def _git_read(root: Path, deadline: float, *args: str) -> "str | None":
    """stdout eines lesenden git-Aufrufs in `root`, None bei Exit != 0.

    Hoechstens 2 s und nie ueber `deadline` (time.monotonic) hinaus; wirft bei
    Timeout. `--no-optional-locks`: `git status` schreibt sonst `.git/index` (F002).
    """
    import subprocess
    import time
    left = min(2.0, deadline - time.monotonic())
    if left <= 0:
        raise TimeoutError("git-Zeitbudget aufgebraucht")
    env = {k: v for k, v in os.environ.items() if k not in _GIT_REDIRECT_VARS}
    res = subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args],
                         capture_output=True, text=True, timeout=left,
                         stdin=subprocess.DEVNULL, env=env)
    return res.stdout if res.returncode == 0 else None


def _config_candidates() -> "list[str]":
    """Config-Kandidaten relativ zum Projektordner, Reihenfolge wie `_find_config_file`."""
    out = []
    for name in CONFIG_NAMES:
        out += [name, f".claude/{name}"]
    return out


def merged_config_text(root: Path) -> "str | None":
    """Config-Text des gemergten Stands fuer Worktree-Sitzungen (#885).

    Verweis: Ziel von origin/HEAD; fehlt origin/HEAD oder zeigt es ins Leere,
    origin/main, ersatzweise origin/master. None = Rueckfall auf die Config-Datei
    unter `root` (Haupt-Ordner): keine echte Worktree-Sitzung (dann kein
    git-Aufruf), origin/HEAD zeigt nicht unter refs/remotes/origin/ oder ist
    nicht symbolisch, kein nutzbarer Verweis, keine Config oder ein Symlink in
    origin, eigene Aenderung an einem Kandidaten im Haupt-Ordner (uncommittet,
    untracked, ignoriert, committet aber nicht gemergt; App-config.yaml
    ausgenommen), git-Fehler oder Zeitbudget (3 s gesamt) erschoepft. Wirft nie.
    """
    return _merged_config(Path(root))[0]


def merged_config_ref(root: Path) -> "str | None":
    """Kurzname des Verweises hinter `merged_config_text` ("origin/HEAD", "origin/main", ...)."""
    return _merged_config(Path(root))[1]


_FALLBACK_REFS = ("refs/remotes/origin/main", "refs/remotes/origin/master")


def _pick_merged_ref(root: Path, deadline: float) -> "tuple[str | None, str | None]":
    """(Verweis, Kurzname) des gemergten Stands; (None, None) = Rueckfall.

    Ein `for-each-ref` ueber origin/HEAD, origin/main, origin/master. Namen
    werden exakt verglichen: das git-Muster trifft auch origin/main/x.
    """
    out = _git_read(root, deadline, "for-each-ref", "--format=%(refname) %(symref)",
                    _MERGED_REF, *_FALLBACK_REFS)
    if out is None:
        return None, None
    refs = {}
    for line in out.splitlines():
        name, _, symref = line.partition(" ")
        refs[name] = symref.strip()
    if _MERGED_REF in refs:  # vorhanden und Ziel existiert
        target = refs[_MERGED_REF]
        if not target.startswith("refs/remotes/origin/"):  # F005, auch nicht symbolisch
            return None, None
        return target, "origin/HEAD"
    for ref in _FALLBACK_REFS:
        if ref in refs:
            return ref, ref[len("refs/remotes/"):]
    return None, None


@lru_cache(maxsize=8)
def _merged_config(root: Path) -> "tuple[str | None, str | None]":
    """(Text, Kurzname des Verweises) fuer `merged_config_text`; (None, None) = Rueckfall."""
    import time
    try:
        root = Path(root)
        if _session_worktree(root) is None:
            return None, None
        deadline = time.monotonic() + _GIT_BUDGET_S
        ref, label = _pick_merged_ref(root, deadline)
        if ref is None:
            return None, None
        text, rel = _origin_config(root, deadline, ref)
        if text is None:
            return None, None
        # Eigene Aenderung im Haupt-Ordner; App-config.yaml zaehlt nicht (F006).
        watched = [c for c in _config_candidates() if c != "config.yaml"
                   or rel == c or is_plugin_config(root / c)]
        status = _git_read(root, deadline, "status", "--porcelain", "--untracked-files=all",
                           "--ignored", "--", *watched)  # F003: auch ignorierte
        if status != "":
            return None, None
        if _git_read(root, deadline, "diff", "--name-only", f"{ref}...HEAD", "--", *watched) != "":
            return None, None
        return text, label
    except Exception:
        return None, None


# Bestehende Aufrufer leeren den Cache ueber merged_config_text (#1069).
merged_config_text.cache_clear = _merged_config.cache_clear  # type: ignore[attr-defined]


def _origin_config(root: Path, deadline: float, ref: str) -> "tuple[str | None, str | None]":
    """(Text, Kandidat) der wirksamen Config in `ref`; Symlink oder keine Datei: (None, None).

    Kandidaten per einem `ls-tree` (F004). Ein eingecheckter Symlink fuehrt zum
    Rueckfall, `git show` lieferte sonst nur den Zielpfad (F001).
    """
    cands = _config_candidates()
    listing = _git_read(root, deadline, "ls-tree", ref, "--", *[f"./{c}" for c in cands])
    if listing is None:
        return None, None
    modes = {}
    for line in listing.splitlines():
        meta, _, path = line.partition("\t")
        modes[path] = meta.split(" ")[0]
    for rel in cands:
        mode = modes.get(rel)
        if mode is None:
            continue
        if mode not in ("100644", "100755"):
            return None, None
        text = _git_read(root, deadline, "show", f"{ref}:./{rel}")
        if text is None:
            return None, None
        if rel == "config.yaml" and not is_plugin_config_text(text):
            continue
        return text, rel
    return None, None


def effective_config_text(root: Path) -> "str | None":
    """Wirksamer Config-Text: gemergter Stand, sonst die Datei unter `root`, sonst None."""
    text = merged_config_text(root)
    if text is not None:
        return text
    path = _find_config_file(root)
    return path.read_text() if path is not None else None


@lru_cache(maxsize=1)
def _worktree_secrets_section() -> "dict | None":
    """secrets_guard-Abschnitt der Worktree-Config, wenn er vom wirksamen Stand abweicht."""
    main_root = find_project_root()
    if yaml is None:
        return None
    worktree = _session_worktree(main_root)
    if worktree is None:
        return None
    local = _find_config_file(worktree)
    if local is None:
        return None
    try:
        if not local.is_file() or local.stat().st_size > _MAX_BRANCH_CONFIG_BYTES:
            return None
    except OSError:
        return None
    section = (yaml.safe_load(local.read_text()) or {}).get("secrets_guard")
    if not isinstance(section, dict):
        return None
    main_text = effective_config_text(main_root)
    main_section = {}
    if main_text is not None:
        main_section = (yaml.safe_load(main_text) or {}).get("secrets_guard") or {}
    return section if section != main_section else None


def load_local_overrides(root: Path) -> dict | None:
    """
    Load local override settings.

    These are for:
    - API keys and credentials
    - Local paths
    - Developer-specific preferences

    Should be in .gitignore!
    """
    for override_name in LOCAL_OVERRIDE_NAMES:
        # Check in .claude/
        candidate = root / ".claude" / override_name
        if candidate.exists():
            try:
                with open(candidate, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, Exception):
                pass

        # Check in root
        candidate = root / override_name
        if candidate.exists():
            try:
                with open(candidate, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, Exception):
                pass

    return None


def get_default_config() -> dict:
    """Return default configuration."""
    return {
        "project": {
            "name": "Unnamed Project",
            "base_path": str(find_project_root()),
        },
        "workflow": {
            "phases": [
                "idle",
                "analyse_done",
                "spec_written",
                "spec_approved",
                "implemented",
                "validated"
            ],
            "approval_phrases": [
                "approved", "freigabe", "spec ok", "lgtm", "looks good"
            ],
        },
        "protected_paths": [],
        "always_allowed": [
            r"\.claude/",
            r"docs/",
            r"\.md$",
            r"\.gitignore",
        ],
        "specs": {
            "base_path": "docs/specs",
            "template_file": "docs/specs/_template.md",
            "categories": {},
        },
        "claude_md": {
            "max_lines": 600,
            "forbidden_patterns": [],
        },
        "modules": {
            "core": {
                "workflow_gate": True,
                "spec_enforcement": True,
                "claude_md_protection": True,
                "notification": True,
            },
            "generic": {
                "bug_fix_blocker": False,
                "test_before_commit": False,
                "scope_drift_guard": False,
            },
        },
        "hooks": {
            "timeout": 5,
        },
        # Issue #746: Plugin-Aktualisierung aller Sitzungen (Default an).
        "plugin_refresh": {
            "enabled": True,
            "prune_stale": True,
            "check_interval_minutes": 60,
            "retry_minutes": 30,
        },
        # Issue #1069: Hauptordner nach Push/Merge selbst nachziehen (Default an).
        "main_folder": {
            "auto_sync": True,
        },
    }


def deep_merge(base: dict, override: dict) -> dict:
    """Deep merge two dictionaries."""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def get_project_root() -> Path:
    """Get the project root path."""
    config = load_config()
    return Path(config["project"].get("base_path", find_project_root()))


def get_workflow_phases() -> list:
    """Get configured workflow phases."""
    return load_config()["workflow"]["phases"]


def get_approval_phrases() -> list:
    """Get phrases that trigger spec approval."""
    return load_config()["workflow"]["approval_phrases"]


def get_protected_paths() -> list:
    """Get protected path patterns."""
    return load_config().get("protected_paths", [])


def get_always_allowed() -> list:
    """Get always-allowed path patterns."""
    return load_config().get("always_allowed", [])


def get_specs_config() -> dict:
    """Get specs configuration."""
    return load_config().get("specs", {})


def is_module_enabled(category: str, module: str) -> bool:
    """Check if a module is enabled."""
    modules = load_config().get("modules", {})
    return modules.get(category, {}).get(module, False)


def get_state_file_path() -> Path:
    """Get path to workflow state file."""
    return get_project_root() / ".claude" / "workflow_state.json"


def get_ac_format_required_since() -> "str | None":
    """Return ac_format_required_since date string from config, or None."""
    return load_config().get("spec_validation", {}).get("ac_format_required_since")


# Workflow documents the framework itself writes (/10-context, /30-write-spec,
# po-briefer). A framework convention, not a project decision — so they never
# count as production code, without any project config (Issue #294).
# Same for evidence the workflow writes (`docs/artifacts/`) and ADRs
# (`docs/adr/`): no app code (Issue #1674).
DEFAULT_LOC_EXCLUDE_PATTERNS = [
    r"^docs/(specs|context|briefings)/",
    r"^docs/artifacts/",
    r"^docs/adr/",
]


def with_default_loc_excludes(patterns: list, scope: "dict | None" = None) -> list:
    """Prepend DEFAULT_LOC_EXCLUDE_PATTERNS to project patterns (Issue #294).

    Additive: a project's own `loc_exclude_patterns` never drops the defaults.
    Opt-out only via `scope_guard.exclude_framework_docs: false`.
    """
    if isinstance(scope, dict) and scope.get("exclude_framework_docs") is False:
        return list(patterns)
    return DEFAULT_LOC_EXCLUDE_PATTERNS + [p for p in patterns
                                           if p not in DEFAULT_LOC_EXCLUDE_PATTERNS]


def get_scope_loc_config() -> tuple[int, list]:
    """Return (max_loc_delta, loc_exclude_patterns) from config.

    Defaults: (250, DEFAULT_LOC_EXCLUDE_PATTERNS) when scope_guard section is
    absent. Project patterns are added to the defaults, not replacing them.
    """
    cfg = load_config()
    scope = cfg.get("scope_guard", {})
    max_loc = int(scope.get("max_loc_delta", 250))
    excludes = with_default_loc_excludes(list(scope.get("loc_exclude_patterns", [])), scope)
    return max_loc, excludes


def get_effort_budget(workflow_type: str) -> "dict | None":
    """Return the effort budget of a stage (Issue #250, Teil B) or None.

    None when the block is absent or `enabled` is explicitly false. Unknown
    types (legacy `bug`, `express`) fall back to the values of `feature`.
    """
    block = load_config().get("effort_budget")
    if not isinstance(block, dict) or block.get("enabled") is False:
        return None
    stage = block.get(workflow_type)
    if not isinstance(stage, dict):
        stage = block.get("feature")
    return dict(stage) if isinstance(stage, dict) else None


# Built-in test path conventions (regex, matched via re.search on the path)
DEFAULT_TEST_PATH_PATTERNS = [
    r"(^|/)tests?/",
    r"(^|/)test_[^/]*\.py$",
    r"[^/]*_test\.py$",
    r"(^|/)__tests__/",
    r"[^/]*\.test\.[jt]sx?$",
    r"[^/]*\.spec\.[jt]sx?$",
    r"[^/]*_test\.go$",  # #335: Go-Tests liegen neben dem Code
]


def get_scope_test_loc_config() -> tuple[int, list]:
    """Return (max_test_loc_delta, test_path_patterns) from config.

    Defaults: (500, DEFAULT_TEST_PATH_PATTERNS) when the keys are absent —
    no project config change required (Issue #94, AC-6).
    """
    cfg = load_config()
    scope = cfg.get("scope_guard", {})
    max_test_loc = int(scope.get("max_test_loc_delta", 500))
    patterns = list(scope.get("test_path_patterns", DEFAULT_TEST_PATH_PATTERNS))
    return max_test_loc, patterns


if __name__ == "__main__":
    # Test: Print loaded config
    import json
    config = load_config()
    print(json.dumps(config, indent=2, default=str))
