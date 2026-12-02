#!/usr/bin/env python3
"""CI-seitiges Adversary-Gate — prüft auf dem Server den gestempelten Adversary-Nachweis.

Warum es das gibt: Lokal prüft nur das Commit-Gate 5c (`bash_gate.py`), ob ein
Adversary-Dialog vorliegt. Wer ohne Hooks arbeitet, käme mit ungeprüftem Code
durch. Dieses Gate arbeitet ausschließlich mit **committeten** Dateien (#325).

Geprüft wird pro Pull Request: Jede geänderte Code-Datei (`is_gated_code_path`,
gelöschte ausgenommen) muss von einem im PR enthaltenen, gültigen Dialog
(`docs/artifacts/<wf>/adversary-dialog.md` oder ein anderes Dialog-Artefakt unter
`docs/artifacts/` mit `## Geprüfte Dateien`) gebunden sein: im letzten
`## Geprüfte Dateien`-Block geführt UND (sha256 der Datei im PR-Head == Hash
ODER Änderungs-Fingerabdruck gegen merge-base(<base>, HEAD) == gestempelter `fp`).

Die Dialog-Regeln kommen aus `adversary_dialog.validate_dialog_artifact_ex`
(Mindestrunden `MIN_ROUNDS`); nur der lokale Datei-Hash-Schritt wird durch die
CI-Bindung ersetzt. AMBIGUOUS gilt nur mit nichtleerem Abschnitt
`## Freigabe trotz AMBIGUOUS` (schreibt `workflow.py override-ambiguous`).

Aufruf:

    python3 scripts/ci_adversary_gate.py --base origin/main
    python3 scripts/ci_adversary_gate.py --changed-files a.py docs/artifacts/x/adversary-dialog.md

Exit 0 = frei, 1 = blockiert (Report auf stdout); im Modus `warn` immer 0.

Ausnahmen: keine Code-Datei; Fast-Spec unter `docs/specs/fast/` im PR;
Commit-Trailer `Adversary-Gate: skip <Grund>` (leerer Grund blockiert).
Config (`ci_adversary_gate.enabled`, `.mode: warn|block`, Default block bzw.
`--default-mode`) wird
von der BASIS gelesen (`git show <base>:<config>`), damit ein PR sich nicht
selbst freistellt; Arbeitsbaum nur beim `--changed-files`-Aufruf.

Grenzen (bewusst, #325):

- Dieses Skript und die Hook-Module (`adversary_dialog.py`, `hook_utils.py`)
  kommen aus dem PR-Head — wie beim Spec-Gate. Ein PR, der das Gate selbst
  ändert, prüft sich mit seiner eigenen Fassung; Schutz davor ist das Review
  der Gate-Änderung, nicht dieses Skript.
- Der Änderungs-Fingerabdruck ist positionsunabhängig (Hunk-Köpfe mit
  Zeilennummern fallen weg), damit er einen Rebase übersteht. Dieselben
  Änderungszeilen an anderer Stelle der Datei ergeben denselben Fingerabdruck.
"""

import argparse
import hashlib
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

# Zeilenverankert, nur horizontale Leerzeichen: kein Treffer im Fließtext oder
# über Zeilenumbrüche hinweg (F005). Grund = Rest der Zeile.
TRAILER_RE = re.compile(r"^Adversary-Gate:[ \t]*skip(?:[ \t]+(\S.*?))?[ \t]*$",
                        re.IGNORECASE | re.MULTILINE)
DIALOG_NAME = "adversary-dialog.md"
_CONFIG_CANDIDATES = ("openspec.yaml", ".claude/openspec.yaml", "config.yaml",
                      ".claude/config.yaml", ".openspec.yaml", ".claude/.openspec.yaml")


def _spec_gate():
    """Geschwister `ci_spec_gate.py` (Hook-Laden, Config-Parser) — eine Quelle."""
    path = Path(__file__).resolve().parent / "ci_spec_gate.py"
    spec = importlib.util.spec_from_file_location("ci_spec_gate_for_adversary", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(root: Path, *args: str) -> "str | None":
    try:
        proc = subprocess.run(["git", *args], cwd=str(root), capture_output=True,
                              encoding="utf-8", errors="surrogateescape", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout if proc.returncode == 0 else None


def _base_config_text(root: Path, base: str, plugin_keys) -> str:
    """Config-Inhalt aus dem Basis-Stand; Root-config.yaml nur mit Plugin-Block (#372)."""
    for name in _CONFIG_CANDIDATES:
        text = _git(root, "show", f"{base}:{name}")
        if text is None:
            continue
        if name != "config.yaml" or set(re.findall(r"(?m)^([A-Za-z_][\w-]*)\s*:", text)) & plugin_keys:
            return text
    return ""


def _load_config(root: Path, base: "str | None", sg) -> "tuple[dict, dict]":
    """(Abschnitt ci_adversary_gate, ganze Config für is_gated_code_path)."""
    if base is None:
        path = sg._find_config_file(root)
        text = path.read_text() if path else ""
    else:
        loader = sg._load_hook_module(root, "config_loader")
        keys = set(getattr(loader, "PLUGIN_CONFIG_KEYS", None) or sg._FALLBACK_PLUGIN_KEYS)
        text = _base_config_text(root, base, keys)
    full: dict = {}
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(text) or {}
        full = data if isinstance(data, dict) else {}
    except Exception:
        full = {}
    return sg._section_from_text(text, "ci_adversary_gate"), full


def _changes_from_git(root: Path, base: str) -> "tuple[list[str], str, str] | None":
    """(geänderte Dateien, merge-base, Commit-Texte) gegen merge-base(base, HEAD)."""
    mb = (_git(root, "merge-base", base, "HEAD") or "").strip()
    if not mb:
        return None
    names = _git(root, "diff", "-z", "--name-only", "--no-renames", mb, "HEAD")
    if names is None:
        return None
    log = _git(root, "log", "--format=%B", f"{mb}..HEAD") or ""
    return [n for n in names.split("\0") if n], mb, log


def _trailer(message: str) -> "tuple[bool, str | None]":
    """(Trailer vorhanden, erster nichtleerer Grund oder None)."""
    reasons = [(m.group(1) or "").strip() for m in TRAILER_RE.finditer(message or "")]
    return bool(reasons), next((r for r in reasons if r), None)


def _is_fast_spec_change(root: Path, rel: str, mb: "str | None") -> bool:
    """Fast-Spec (`docs/specs/fast/*.md`), die der PR hinzufügt oder ändert (F003).

    `present` enthält nur vorhandene Dateien der Änderungsmenge; bei bekannter
    merge-base muss die Datei sich zusätzlich gegen sie unterscheiden (wichtig
    beim expliziten `--changed-files`-Aufruf).
    """
    if not (rel.startswith("docs/specs/fast/") and rel.endswith(".md")):
        return False
    if mb is None:
        return True
    if _git(root, "cat-file", "-e", f"{mb}:{rel}") is None:
        return True  # auf der Basis nicht vorhanden → im PR hinzugefügt
    try:
        proc = subprocess.run(["git", "diff", "--quiet", mb, "--", rel], cwd=str(root),
                              capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return False
    return proc.returncode == 1


def _is_dialog(root: Path, rel: str) -> bool:
    if not (rel.startswith("docs/artifacts/") and rel.endswith(".md")):
        return False
    if Path(rel).name == DIALOG_NAME:
        return True
    try:
        return "## Geprüfte Dateien" in (root / rel).read_text(errors="replace")
    except OSError:
        return False


def _norm(rel: str, root: Path) -> str:
    p = Path(rel)
    if p.is_absolute():
        return os.path.relpath(p, root)
    return os.path.normpath(rel)


def _is_bound(ad, root: Path, path: str, expected: str, stamped_fp, mb) -> bool:
    """Datei-Hash im PR-Head passt ODER Fingerabdruck gegen die merge-base == `fp`."""
    if hashlib.sha256((root / path).read_bytes()).hexdigest() == expected:
        return True
    if not (mb and stamped_fp):
        return False
    return ad.change_fingerprint(path, mb, top=str(root)) == stamped_fp


def _binding_check(ad, root: Path, code: set, mb: "str | None", bound: set):
    """Ersatz für den lokalen Datei-Hash-Schritt: Bindung an den PR-Stand."""
    def check(scan: str) -> "tuple[bool, str]":
        entries = ad._parse_examined_files_section(scan)
        if entries is None:
            return False, "Kein Datei-Hash-Block (## Geprüfte Dateien) im Artifact gefunden."
        fps = (ad._parse_review_base_section(scan) or {}).get("fps", {})
        for expected, rel in entries:
            path = _norm(rel, root)
            if path not in code:
                continue
            if not _is_bound(ad, root, path, expected, fps.get(rel), mb):
                return False, (f"Prüfling seit dem Dialog geändert: {path} "
                               "(weder Datei-Hash noch Änderungs-Fingerabdruck passen)")
            bound.add(path)
        return True, ""
    return check


def _check_dialog(ad, root: Path, rel: str, check) -> "str | None":
    """Befund zu einem Dialog oder None, wenn er gültig ist."""
    path = str(root / rel)
    ok, msg, _kind = ad.validate_dialog_artifact_ex(path, min_rounds=ad.MIN_ROUNDS,
                                                    file_check=check)
    if not ok:
        return f"{rel}: {msg}"
    if ad.dialog_verdict(path) == "AMBIGUOUS":
        scan = ad._strip_fenced_code_blocks(Path(path).read_text(errors="replace"))
        if not ad.ambiguous_release_text(scan):
            return (f"{rel}: Verdict AMBIGUOUS ohne nichtleeren Abschnitt "
                    f"'{ad.AMBIGUOUS_RELEASE_SECTION}' (workflow.py override-ambiguous <grund>)")
    return None


def _findings(ad, root: Path, code: list, dialogs: list, mb: "str | None") -> list:
    problems, bound = [], set()
    for rel in dialogs:
        mine: set = set()
        problem = _check_dialog(ad, root, rel, _binding_check(ad, root, set(code), mb, mine))
        if problem:
            problems.append(problem)
        else:
            bound |= mine
    if not dialogs:
        problems.append("kein Adversary-Dialog im PR (Nachweis fehlt) — erwartet unter "
                        f"docs/artifacts/<workflow>/{DIALOG_NAME}, gestempelt und committet")
    for rel in code:
        if rel not in bound:
            problems.append(f"{rel}: von keinem gültigen Adversary-Dialog im PR gebunden")
    return problems


def _report(problems: list, mode: str) -> int:
    head = "ADVERSARY-GATE: WARNUNG (mode warn)" if mode == "warn" else "ADVERSARY-GATE: BLOCKIERT"
    print(head)
    print("=" * 60)
    for problem in problems:
        print(f"  - {problem}")
    print("=" * 60)
    print("Weg: Adversary-Dialog führen, `adversary_dialog.py stamp <pfad>`, Dialog committen.\n"
          "Aussteigen für einen PR: Commit-Trailer 'Adversary-Gate: skip <Grund>'.\n"
          "Kill-Switch: openspec.yaml/config.yaml → ci_adversary_gate.enabled: false (Basis-Stand)")
    return 0 if mode == "warn" else 1


def _parse_args():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", default=".", help="Projekt-Wurzel (Default: .)")
    parser.add_argument("--base", help="Basis-Ref, z.B. origin/main")
    parser.add_argument("--changed-files", nargs="*", default=None,
                        help="Explizite Dateiliste statt git diff (für Tests)")
    parser.add_argument("--commit-message", default=None,
                        help="Commit-Text für den Skip-Trailer (statt git log)")
    parser.add_argument("--default-mode", choices=("warn", "block"), default="block",
                        help="Modus, wenn die Config keinen setzt (Konsumenten-Vorlage: warn)")
    return parser.parse_args()


def _collect(args, root: Path) -> "tuple[list, str | None, str] | None":
    if args.changed_files is not None:
        mb = None
        if args.base:
            mb = (_git(root, "merge-base", args.base, "HEAD") or "").strip() or None
        return list(args.changed_files), mb, args.commit_message or ""
    found = _changes_from_git(root, args.base)
    if found is None:
        return None
    changed, mb, log = found
    return changed, mb, (args.commit_message if args.commit_message is not None else log)


def main() -> int:
    args = _parse_args()
    root = Path(args.root).resolve()
    if args.changed_files is None and not args.base:
        print("Adversary-Gate: weder --base noch --changed-files angegeben — nichts zu prüfen.")
        return 0
    sg = _spec_gate()
    cfg, full = _load_config(root, None if args.changed_files is not None else args.base, sg)
    if cfg.get("enabled") is False:
        print("Adversary-Gate: per Basis-Config deaktiviert (ci_adversary_gate.enabled: false).")
        return 0
    mode = "warn" if str(cfg.get("mode", args.default_mode)).lower() == "warn" else "block"
    collected = _collect(args, root)
    if collected is None:
        return _report([f"Änderungsmenge gegen {args.base} nicht ermittelbar "
                        "(Basis-Ref geholt? fetch-depth: 0?)"], mode)
    changed, mb, message = collected
    present = [f for f in changed if (root / f).is_file()]
    has_trailer, reason = _trailer(message)
    if reason:
        print(f"Adversary-Gate: skip per Commit-Trailer — Grund: {reason}")
        return 0
    if has_trailer:
        return _report(["Commit-Trailer 'Adversary-Gate: skip' ohne Grund — Grund angeben"], mode)
    if any(_is_fast_spec_change(root, f, mb) for f in present):
        print("Adversary-Gate: Fast-Track-Spec im PR — kein Adversary-Dialog verlangt.")
        return 0
    return _gate(root, present, mb, full, mode, sg)


def _gate(root: Path, present: list, mb, full: dict, mode: str, sg) -> int:
    ad = sg._load_hook_module(root, "adversary_dialog")
    hook_utils = sg._load_hook_module(root, "hook_utils")
    if ad is None or hook_utils is None or not hasattr(ad, "change_fingerprint"):
        return _report(["adversary_dialog.py (mit change_fingerprint) nicht gefunden — "
                        "Framework aktualisieren (setup.py --update)"], mode)
    code = [f for f in present if hook_utils.is_gated_code_path(f, full)]
    if not code:
        print("Adversary-Gate: keine Code-Änderung im PR — nichts zu prüfen.")
        return 0
    dialogs = [f for f in present if _is_dialog(root, f)]
    problems = _findings(ad, root, code, dialogs, mb)
    if problems:
        return _report(problems, mode)
    print("ADVERSARY-GATE: OK")
    print(f"  Gebundene Code-Dateien: {', '.join(code)}")
    print(f"  Dialoge: {', '.join(dialogs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
