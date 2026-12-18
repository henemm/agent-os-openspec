#!/usr/bin/env python3
"""CI-seitiges Spec-Gate — prüft auf dem Server, was lokale Hooks nur lokal erzwingen.

Warum es das gibt: Die Hooks in `core/hooks/` sind Leitplanken, keine Mauern.
Wer sie abschaltet, umschreibt oder per Bash umgeht, kommt an ihnen vorbei — und
`.claude/workflows/` ist gitignored, der Workflow-State erreicht die CI nie.
Dieses Gate arbeitet deshalb ausschliesslich mit **committeten** Dateien.

Geprüft wird pro Pull Request:

  1. Ändert der PR Code, liegt ihm eine Spec bei?
  2. Ist die Spec vollständig (Pflicht-Sektionen, AC-N, ausgefüllte ADR,
     keine Platzhalter)?
  3. Gibt es zur Spec ein PO-Briefing, ist es vollständig — und ist es AKTUELL?
     Die Aktualität prüft der `spec_sha256`-Stempel, den `workflow.py
     set-briefing` in den Briefing-Frontmatter schreibt.

Die Regeln kommen aus denselben Funktionen wie die lokalen Gates
(`workflow.check_spec_content`, `workflow.check_briefing_content`,
`workflow.check_adr_content`, `hook_utils.extract_ac_entries`) — eine Regel,
zwei Aufrufer. `check_spec_content` läuft auch lokal bei der Freigabe (#521).

Aufruf:

    python3 scripts/ci_spec_gate.py --base origin/main
    python3 scripts/ci_spec_gate.py --changed-files a.py docs/specs/x.md

Exit 0 = frei, 1 = blockiert (Report auf stdout).

Escape: Commit-Trailer `Spec-Gate: skip <Grund>` — sichtbar in der Historie und
im PR, im Gegensatz zu einem stillen Config-Flip. Kill-Switch:
openspec.yaml bzw. config.yaml → `ci_spec_gate.enabled: false`.
"""

import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

# Pfade, unter denen die geteilten Hook-Funktionen liegen können: im Framework-
# Repo selbst (core/hooks) und in einem Projekt, in das setup.py installiert hat
# (.claude/hooks).
_HOOK_DIRS = ("core/hooks", ".claude/hooks")

# Dateien, die für sich genommen keine Spec verlangen.
DEFAULT_EXEMPT_PREFIXES = (
    "docs/", "tests/", ".github/", ".claude/", "openspec/",
)
DEFAULT_EXEMPT_SUFFIXES = (".md", ".txt", ".lock")
DEFAULT_EXEMPT_FILES = (".gitignore", "LICENSE", "CHANGELOG.md", "README.md")

TRAILER_RE = re.compile(r"^\s*Spec-Gate:\s*skip\b[ \t]*(.*)$", re.IGNORECASE | re.MULTILINE)


def _hook_dir_candidates(root: Path) -> list[Path]:
    """Mögliche Fundorte der geteilten Hook-Module, in Prioritätsreihenfolge.

    Zuerst die des geprüften Projekts, dann die neben diesem Script: Das Gate
    wird zusammen mit den Hooks ausgeliefert (Framework-Repo: `scripts/` neben
    `core/hooks/`, installiertes Projekt: `.claude/scripts/` neben
    `.claude/hooks/`). Ohne diesen zweiten Pfad scheitert das Gate überall dort,
    wo `--root` auf einen Baum ohne eigene Hooks zeigt.
    """
    here = Path(__file__).resolve().parent
    return [root / rel for rel in _HOOK_DIRS] + [
        here.parent / "core" / "hooks", here.parent / "hooks", here,
    ]


def _load_hook_module(root: Path, name: str):
    """Importiere ein Hook-Modul aus dem Projekt oder aus der Script-Nachbarschaft."""
    for candidate in _hook_dir_candidates(root):
        if (candidate / f"{name}.py").exists():
            if str(candidate) not in sys.path:
                sys.path.insert(0, str(candidate))
            try:
                return __import__(name)
            except Exception:
                continue
    return None


# Kopie von config_loader.PLUGIN_CONFIG_KEYS — Drift-Test in tests/test_app_config_yaml_372.py
# (Fallback, falls config_loader nicht importierbar ist, #372).
_FALLBACK_PLUGIN_KEYS = frozenset({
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
    "issue_claim", "plugin_refresh", "worktree", "main_folder", "sitzungs_sperre",
})
_MAX_PROBE_BYTES = 256 * 1024
_TOP_LEVEL_KEY_RE = re.compile(r"^[\"']?([A-Za-z_][\w-]*)[\"']?\s*:", re.MULTILINE)


def _find_config_file(root: Path) -> "Path | None":
    """Config-Datei wie `config_loader` auflösen (#372).

    Bevorzugt `config_loader.find_config_file`; ohne importierbare Hooks
    (Gate standalone in einem Konsumenten-Projekt) greift ein lokaler Resolver
    mit derselben Reihenfolge: openspec.yaml, config.yaml (nur mit
    Plugin-Block), .openspec.yaml — jeweils Root vor `.claude/`.
    """
    loader = _load_hook_module(root, "config_loader")
    finder = getattr(loader, "find_config_file", None) if loader else None
    if finder is not None:
        try:
            return finder(root)
        except Exception:
            pass
    keys = getattr(loader, "PLUGIN_CONFIG_KEYS", None) or _FALLBACK_PLUGIN_KEYS
    for name in ("openspec.yaml", "config.yaml", ".openspec.yaml"):
        candidate = root / name
        if candidate.exists():
            if name != "config.yaml":
                return candidate
            text = ""
            try:
                if candidate.is_file():  # kein FIFO/Ordner lesen
                    with open(candidate, "r", errors="ignore") as fh:
                        text = fh.read(_MAX_PROBE_BYTES + 1)
            except OSError:
                text = ""
            big = len(text) > _MAX_PROBE_BYTES
            text = text[:_MAX_PROBE_BYTES]
            found = _TOP_LEVEL_KEY_RE.findall(text)
            if not big:  # grosse Datei: kein YAML-Parse, nur Regex
                try:
                    import yaml  # type: ignore
                    data = yaml.safe_load(text)
                    if isinstance(data, dict):
                        found = [str(k) for k in data]
                except Exception:
                    pass
            if any(k in keys for k in found):
                return candidate
        candidate = root / ".claude" / name
        if candidate.exists():
            return candidate
    return None


def _config(root: Path, section_name: str = "ci_spec_gate") -> dict:
    """Lies einen flachen Abschnitt (Default `ci_spec_gate:`) aus der
    Projekt-Config (openspec.yaml / config.yaml, #372) — ohne PyYAML-Zwang.

    Reicht für flache Schalter; fehlt PyYAML, greift der Mini-Parser.
    """
    path = _find_config_file(root)
    if path is None:
        return {}
    return _section_from_text(path.read_text(), section_name)


def _section_from_text(text: str, section_name: str) -> dict:
    """Flacher Abschnitt aus einem Config-Inhalt (auch für `git show`, #325)."""
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(text) or {}
        section = data.get(section_name, {})
        return section if isinstance(section, dict) else {}
    except Exception:
        pass
    match = re.search(r"^" + re.escape(section_name) + r":\s*$(.*?)(?=^\S|\Z)",
                      text, re.MULTILINE | re.DOTALL)
    if not match:
        return {}
    out = {}
    for line in match.group(1).splitlines():
        if ":" in line and line.startswith((" ", "\t")):
            key, _, value = line.strip().partition(":")
            value = _strip_inline_comment(value).strip()
            out[key.strip()] = {"true": True, "false": False}.get(value.lower(), value)
    return out


def _strip_inline_comment(value: str) -> str:
    """` # Kommentar` nach einem Wert entfernen, nicht innerhalb von Anführungszeichen."""
    quote = None
    for i, ch in enumerate(value):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (i == 0 or value[i - 1] in " \t"):
            return value[:i]
    return value


def _changed_files_from_git(root: Path, base: str) -> list[str]:
    merge_base = subprocess.run(
        ["git", "merge-base", base, "HEAD"], cwd=root, capture_output=True, text=True
    )
    ref = merge_base.stdout.strip() or base
    result = subprocess.run(
        ["git", "diff", "--name-only", f"{ref}...HEAD"],
        cwd=root, capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(f"WARNUNG: git diff fehlgeschlagen ({result.stderr.strip()}) — Gate übersprungen.")
        return []
    return [line for line in result.stdout.splitlines() if line.strip()]


def _commit_messages(root: Path, base: str) -> str:
    result = subprocess.run(
        ["git", "log", "--format=%B", f"{base}..HEAD"],
        cwd=root, capture_output=True, text=True,
    )
    return result.stdout if result.returncode == 0 else ""


def _is_exempt(path: str) -> bool:
    return (
        path in DEFAULT_EXEMPT_FILES
        or path.startswith(DEFAULT_EXEMPT_PREFIXES)
        or path.endswith(DEFAULT_EXEMPT_SUFFIXES)
    )


def _is_spec(path: str) -> bool:
    return (
        path.startswith("docs/specs/")
        and path.endswith(".md")
        and Path(path).name != "_template.md"
    )


def _is_fast_spec(path: str) -> bool:
    return path.startswith("docs/specs/fast/")


def _check_spec(root: Path, rel: str, problems: list[str]) -> None:
    """Spec-Inhalt per `workflow.check_spec_content` prüfen (#521) — dieselbe
    Regel wie bei der lokalen Freigabe. Fail-closed, wenn sie fehlt."""
    content = (root / rel).read_text()

    workflow = _load_hook_module(root, "workflow")
    if workflow is None:
        problems.append(
            "workflow.py nicht gefunden (weder core/hooks noch .claude/hooks) — "
            "Spec kann nicht geprüft werden."
        )
        return
    check = getattr(workflow, "check_spec_content", None)
    if check is None:
        problems.append(
            f"{rel}: geladenes workflow.py kennt check_spec_content nicht (veraltete "
            "Projekt-Kopie) — Spec kann nicht geprüft werden. Framework aktualisieren "
            "mit setup.py --update (Aufruf: python3 <framework>/setup.py <projekt> --update)."
        )
        return
    for finding in check(content):
        problems.append(f"{rel}: {finding}")


def _find_briefing(root: Path, spec_rel: str, workflow) -> "tuple[Path, dict] | None":
    briefings_dir = root / "docs" / "briefings"
    if not briefings_dir.is_dir():
        return None
    for path in sorted(briefings_dir.rglob("*.md")):
        try:
            front = workflow.parse_briefing_frontmatter(path.read_text())
        except Exception:
            continue
        if front.get("spec_file") == spec_rel:
            return path, front
    return None


def _check_briefing(root: Path, spec_rel: str, problems: list[str]) -> None:
    workflow = _load_hook_module(root, "workflow")
    if workflow is None:
        problems.append(
            "workflow.py nicht gefunden (weder core/hooks noch .claude/hooks) — "
            "Briefing kann nicht geprüft werden."
        )
        return

    found = _find_briefing(root, spec_rel, workflow)
    if found is None:
        problems.append(
            f"{spec_rel}: kein PO-Briefing in docs/briefings/ gefunden, das auf diese Spec "
            "verweist. Erstellen (/30-write-spec Step 3b) und mit "
            "`workflow.py set-briefing <pfad>` registrieren — das schreibt den nötigen "
            "Frontmatter-Stempel."
        )
        return

    path, front = found
    rel = path.relative_to(root).as_posix()

    # Wortgrenze aus po_briefing_gate.max_words — nur, wenn das geladene
    # workflow.py sie schon kennt (ältere Projekt-Kopien: nur Vollständigkeit).
    max_words_fn = getattr(workflow, "po_briefing_max_words", None)
    if max_words_fn is not None:
        limit = max_words_fn(_config(root, "po_briefing_gate"))
        content_err = workflow.check_briefing_content(path.read_text(), limit)
    else:
        content_err = workflow.check_briefing_content(path.read_text())
    if content_err:
        problems.append(f"{rel}: {content_err}")

    stored = front.get("spec_sha256", "")
    if not stored:
        problems.append(
            f"{rel}: ohne `spec_sha256` im Frontmatter — die Bindung an die Spec-Fassung "
            "fehlt. Mit `workflow.py set-briefing <pfad>` registrieren."
        )
        return

    # #439: Doppelstempel → bevorzugt den Teil-Hash (nur der freigegebene Teil).
    # Ältere workflow.py-Kopie ohne frozen_spec_sha256 → Byte-Gesamt-Hash.
    frozen_fn = getattr(workflow, "frozen_spec_sha256", None)
    stored_frozen = front.get("spec_frozen_sha256", "")
    if frozen_fn is not None and stored_frozen:
        spec_text = (root / spec_rel).read_bytes().decode("utf-8", errors="replace")
        stored, current = stored_frozen, frozen_fn(spec_text)
    else:
        current = hashlib.sha256((root / spec_rel).read_bytes()).hexdigest()
    if stored != current:
        problems.append(
            f"{rel}: Briefing ist VERALTET — es beschreibt eine andere Fassung von "
            f"{spec_rel} als die in diesem PR. Briefing neu erstellen und registrieren."
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Projekt-Wurzel (Default: .)")
    parser.add_argument("--base", help="Basis-Ref für git diff, z.B. origin/main")
    parser.add_argument("--changed-files", nargs="*", default=None,
                        help="Explizite Dateiliste statt git diff (für Tests)")
    parser.add_argument("--commit-message", default=None,
                        help="Commit-Text für den Skip-Trailer (statt git log)")
    args = parser.parse_args()

    root = Path(args.root).resolve()

    cfg = _config(root)
    if cfg.get("enabled") is False:
        print("Spec-Gate: per Projekt-Config deaktiviert (ci_spec_gate.enabled: false).")
        return 0

    if args.changed_files is not None:
        changed = list(args.changed_files)
    elif args.base:
        changed = _changed_files_from_git(root, args.base)
    else:
        print("Spec-Gate: weder --base noch --changed-files angegeben — nichts zu prüfen.")
        return 0

    message = args.commit_message
    if message is None and args.base:
        message = _commit_messages(root, args.base)
    if message:
        trailer = TRAILER_RE.search(message)
        if trailer:
            reason = trailer.group(1).strip() or "(kein Grund angegeben)"
            print(f"Spec-Gate: skip per Commit-Trailer — Grund: {reason}")
            return 0

    code_changed = [f for f in changed if not _is_exempt(f)]
    specs = [f for f in changed if _is_spec(f)]

    if not code_changed:
        print("Spec-Gate: keine Code-Änderung im PR — nichts zu prüfen.")
        return 0

    problems: list[str] = []

    if not specs:
        problems.append(
            "Der PR ändert Code, enthält aber keine Spec unter docs/specs/.\n"
            "    Betroffen: " + ", ".join(code_changed[:8])
            + ("" if len(code_changed) <= 8 else f" (+{len(code_changed) - 8} weitere)")
            + "\n    Spec nachreichen — oder bewusst aussteigen mit dem Commit-Trailer "
              "'Spec-Gate: skip <Grund>'."
        )

    for spec_rel in specs:
        if not (root / spec_rel).exists():
            continue  # Im PR gelöschte Spec — nicht prüfbar
        if _is_fast_spec(spec_rel):
            print(f"Spec-Gate: {spec_rel} ist eine Fast-Track-Spec — Briefing nicht verlangt.")
            continue
        _check_spec(root, spec_rel, problems)
        _check_briefing(root, spec_rel, problems)

    if problems:
        print("SPEC-GATE: BLOCKIERT")
        print("=" * 60)
        for problem in problems:
            print(f"  - {problem}")
        print("=" * 60)
        print(
            "Diese Prüfung läuft serverseitig, weil lokale Hooks abschaltbar sind.\n"
            "Kill-Switch fürs ganze Projekt: openspec.yaml/config.yaml → ci_spec_gate.enabled: false"
        )
        return 1

    print("SPEC-GATE: OK")
    if specs:
        print(f"  Geprüfte Specs: {', '.join(specs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
