#!/usr/bin/env python3
"""Versionen erst bei der Veroeffentlichung (Issue #1326).

Jede Aenderung bringt nur eine eigene Notizdatei `changes/<Issue>-<kurz>.md`
mit (erste Zeile `bump: patch|minor|major`, danach ein CHANGELOG-Block ab
`### `, der `#<Issue>` nennt). Weil keine Aenderung mehr Versionsnummer oder
CHANGELOG-Kopf anfasst, geraten zwei Auslieferungen dort nie in Konflikt.
`release.yml` fuehrt die Notizen bei der Veroeffentlichung zusammen.

    python3 scripts/release_notes.py plan  --root .   # MODE=legacy|notes|none
    python3 scripts/release_notes.py build --root .   # VERSION=x.y.z | NOTES=none
    python3 scripts/release_notes.py scope --parent SHA --commit SHA  # SCOPE=short|full
    python3 scripts/release_notes.py wait-checks --sha SHA            # CHECKS=green|red|timeout|unknown
    python3 scripts/release_notes.py decide --key-present yes --checks green --main-moved no
    python3 scripts/release_notes.py ensure-release --tag T --notes-file F   # Release anlegen, falls es fehlt
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS.parent
NOTES_DIR = "changes"
NOTES_README = "README.md"
TAG_TEMPLATE = "{name}--v{version}"
BUMPS = ("patch", "minor", "major")

# Kurzer Testumfang auf release/** (nur versionsabhaengige Tests, AC-5).
SHORT_TESTS = [
    "tests/test_release_notes_1326.py",
    "tests/test_readme_version_195.py",
    "tests/test_release_check_93.py",
    "tests/test_skills_sync.py",
    "tests/test_commands_slim_740.py",
    "tests/test_alias_marker_position_251.py",
    "tests/test_repo_own_aliases_147.py",
    "tests/test_changelog_helper_817.py",
    "tests/test_cloud_agents_577.py",
]

_NOTE_NAME_RE = re.compile(r"^\d+-[a-z0-9][a-z0-9._-]*\.md$")
_BUMP_RE = re.compile(r"^bump:\s*(\S+)\s*$")
_ISSUE_RE = re.compile(r"(?<![#\w&])#(\d+)\b")
_VERSION_HEADING_RE = re.compile(r"^##\s*\[([^\]]+)\]", re.MULTILINE)
_MARKER_VERSION_RE = re.compile(r"^(\*\*Version\*\*:\s*)\d+(?:\.\d+)*", re.MULTILINE)
_JSON_VERSION_RE = re.compile(r'("version"\s*:\s*")[^"]*(")')


# --- reine Funktionen ----------------------------------------------------------

def bump_version(version: str, bump: str) -> str:
    major, minor, patch = (int(x) for x in version.strip().split("."))
    if bump == "major":
        return f"{major + 1}.0.0"
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    if bump == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ValueError(f"unbekannte bump-Stufe {bump!r}")


def highest_bump(bumps) -> str:
    bumps = list(bumps)
    if not bumps or any(b not in BUMPS for b in bumps):
        raise ValueError(f"ungueltige bump-Stufen {bumps!r}")
    return max(bumps, key=BUMPS.index)


def parse_note(text: str) -> dict:
    """Notiz zerlegen: {'bump', 'issue', 'block'}; ValueError mit Grund."""
    lines = text.splitlines()
    first = next((line for line in lines if line.strip()), "")
    match = _BUMP_RE.match(first.strip())
    if not match or match.group(1) not in BUMPS:
        raise ValueError("erste Zeile muss 'bump: patch|minor|major' sein")
    start = next((i for i, line in enumerate(lines) if line.startswith("### ")), None)
    if start is None:
        raise ValueError("kein CHANGELOG-Block ab '### '")
    block = "\n".join(lines[start:]).strip()
    issues = _ISSUE_RE.findall(lines[start]) or _ISSUE_RE.findall(block)
    if not issues:
        raise ValueError("keine Issue-Nummer (#<N>) im Block")
    return {"bump": match.group(1), "issue": int(issues[0]), "block": block}


def note_paths(root: Path) -> "list[Path]":
    """Alle Notizdateien unter `changes/` (ohne README.md), sortiert."""
    folder = Path(root) / NOTES_DIR
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if p.is_file() and p.name != NOTES_README)


def validate_notes(root: Path) -> "list[tuple[str, str]]":
    """Formatfehler aller Notizen als [(Datei, Grund)]; leer = alles gueltig."""
    errors = []
    for path in note_paths(root):
        rel = f"{NOTES_DIR}/{path.name}"
        if not _NOTE_NAME_RE.match(path.name):
            errors.append((rel, "Dateiname muss changes/<Issue>-<kurzname>.md sein"))
            continue
        try:
            parse_note(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            errors.append((rel, str(exc)))
    return errors


def decide_test_scope(proof, rebuilt_tree, commit_tree) -> str:
    """'short' nur bei Tested-Nachweis UND identischem, nichtleerem Baum."""
    if proof is not True:
        return "full"
    if not isinstance(rebuilt_tree, str) or not isinstance(commit_tree, str):
        return "full"
    if not rebuilt_tree or rebuilt_tree != commit_tree:
        return "full"
    return "short"


def determine_test_scope(parent: str, *, proof, rebuild_tree, commit_tree) -> str:
    """Testumfang mit Zugriffsfunktionen bestimmen; jeder Fehler ergibt 'full'."""
    try:
        return decide_test_scope(proof(parent), rebuild_tree(parent), commit_tree(parent))
    except Exception:
        return "full"


def publish_decision(key_present, checks, main_moved) -> dict:
    """Was der Veroeffentlichungsschritt tun darf (AC-6). Hilfszweig immer weg."""
    def result(push, ok, reason):
        return {"push_main": push, "tag": push, "delete_branch": True,
                "ok": ok, "reason": reason}

    if key_present is not True:
        return result(False, False, "Schluessel RELEASE_DEPLOY_KEY fehlt")
    if checks != "green":
        return result(False, False, f"Pflicht-Checks nicht gruen ({checks})")
    if main_moved is None:
        return result(False, False, "Stand von main unbekannt")
    if main_moved is True:
        return result(False, True, "main ist weitergelaufen; der naechste Lauf "
                                   "nimmt alle Notizen zusammen")
    if main_moved is not False:
        return result(False, False, "Stand von main unbekannt")
    return result(True, True, "Checks gruen, main unveraendert")


# --- Git- und Dateizugriffe ----------------------------------------------------

def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True)


def _manifest(root: Path) -> dict:
    return json.loads((Path(root) / ".claude-plugin" / "plugin.json").read_text())


def head_date(root: Path) -> str:
    """Tag des HEAD-Commits (Commit-Datum, UTC) als YYYY-MM-DD."""
    res = _git(root, "log", "-1", "--format=%ct", "HEAD")
    if res.returncode != 0 or not res.stdout.strip():
        raise RuntimeError("Datum des HEAD-Commits nicht lesbar")
    stamp = int(res.stdout.strip())
    return datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).date().isoformat()


def merge_changelog(text: str, version: str, date: str, blocks: "list[str]") -> str:
    """Neuen Abschnitt `## [version] - date` unter `[Unreleased]` einsetzen;
    ein gefuellter Unreleased-Text wandert mit hinein."""
    headings = list(_VERSION_HEADING_RE.finditer(text))
    unreleased = next((i for i, m in enumerate(headings)
                       if m.group(1).strip().lower() == "unreleased"), None)
    parts = [b.strip() for b in blocks if b.strip()]
    if unreleased is not None:
        match = headings[unreleased]
        line_end = text.find("\n", match.end())
        line_end = len(text) if line_end < 0 else line_end + 1
        rest_start = (headings[unreleased + 1].start()
                      if unreleased + 1 < len(headings) else len(text))
        carried = text[line_end:rest_start].strip()
        head = text[:line_end]
        rest = text[rest_start:]
    else:
        carried = ""
        cut = headings[0].start() if headings else len(text)
        head = text[:cut].rstrip("\n") + "\n\n## [Unreleased]\n"
        rest = text[cut:]
    if carried:
        parts.insert(0, carried)
    section = f"## [{version}] - {date}\n\n" + "\n\n".join(parts) + "\n"
    return head + "\n" + section + ("\n" + rest if rest else "")


def _sync_generated(root: Path, version: str) -> None:
    """skills/ und .claude/commands/ auf die neue Version nachziehen."""
    commands, skills = root / "core" / "commands", root / "skills"
    if commands.is_dir() and skills.is_dir():
        sys.path.insert(0, str(SCRIPTS))
        import sync_skills
        sync_skills.write(commands, skills, version=version)
    aliases = root / ".claude" / "commands"
    if aliases.is_dir() and skills.is_dir():
        hooks = str(REPO_ROOT / "core" / "hooks")
        if hooks not in sys.path:
            sys.path.insert(0, hooks)
        import alias_sync
        for path in sorted(aliases.glob("*.md")):
            skill = skills / path.stem / "SKILL.md"
            current = path.read_text()
            if skill.is_file() and alias_sync.is_alias_file(current):
                wanted = alias_sync.alias_content(path.stem, skill.read_text())
                if wanted != current:
                    path.write_text(wanted)


def build(root: Path) -> "str | None":
    """Notizen zu einer Version zusammenfuehren. None = keine Notizen."""
    root = Path(root)
    paths = note_paths(root)
    if not paths:
        return None
    errors = validate_notes(root)
    if errors:
        raise ValueError("; ".join(f"{name}: {reason}" for name, reason in errors))
    notes = [(parse_note(p.read_text(encoding="utf-8")), p.name) for p in paths]
    notes.sort(key=lambda item: (item[0]["issue"], item[1]))
    old = _manifest(root)["version"]
    new = bump_version(old, highest_bump(n["bump"] for n, _ in notes))
    date = head_date(root)

    changelog = root / "CHANGELOG.md"
    changelog.write_text(merge_changelog(changelog.read_text(), new, date,
                                         [n["block"] for n, _ in notes]))
    plugin = root / ".claude-plugin" / "plugin.json"
    plugin.write_text(_JSON_VERSION_RE.sub(rf"\g<1>{new}\g<2>", plugin.read_text(), count=1))
    for name in ("README.md", "CLAUDE.md"):
        path = root / name
        if path.is_file():
            path.write_text(_MARKER_VERSION_RE.sub(rf"\g<1>{new}", path.read_text(), count=1))
    _sync_generated(root, new)
    for path in paths:
        path.unlink()
    return new


def plan(root: Path) -> str:
    """legacy = Version auf main noch ohne Tag; notes = Notizen liegen; sonst none."""
    root = Path(root)
    manifest = _manifest(root)
    tag = TAG_TEMPLATE.format(name=manifest.get("name", ""), version=manifest.get("version", ""))
    res = _git(root, "rev-parse", "-q", "--verify", f"refs/tags/{tag}")
    if res.returncode != 0:
        return "legacy"
    return "notes" if note_paths(root) else "none"


# --- Testumfang auf release/** -------------------------------------------------

def _tree(root: Path, rev: str) -> str:
    res = _git(root, "rev-parse", "--verify", "--quiet", f"{rev}^{{tree}}")
    if res.returncode != 0 or not res.stdout.strip():
        raise RuntimeError(f"Baum von {rev} nicht lesbar")
    return res.stdout.strip()


def scope_for(root: Path, parent: str, commit: str) -> str:
    """Tested-Nachweis und Nachbau in einem Wegwerf-Arbeitsbaum des Elterncommits."""
    root = Path(root)
    tmp = Path(tempfile.mkdtemp(prefix="release-scope-"))
    work = tmp / "wt"
    try:
        # Revisionen wie HEAD~1 zur SHA aufloesen: der Tested-Nachweis vergleicht
        # mit merge_commit_sha und findet sonst nie einen PR (#1426).
        res = _git(root, "rev-parse", "--verify", "--quiet", f"{parent}^{{commit}}")
        if res.returncode != 0 or not res.stdout.strip():
            return "full"
        parent = res.stdout.strip()
        if _git(root, "worktree", "add", "--detach", "--quiet", str(work), parent).returncode:
            return "full"

        def proof(sha):
            res = subprocess.run([sys.executable, str(work / "scripts" / "release_check.py"),
                                  "--tested-proof", sha], cwd=str(work),
                                 capture_output=True, text=True, timeout=600)
            print(res.stdout.strip(), file=sys.stderr)
            return "PROOF=yes" in res.stdout.splitlines()

        def rebuild_tree(_sha):
            if build(work) is None:
                return None
            if _git(work, "add", "-A").returncode:
                return None
            res = _git(work, "write-tree")
            return res.stdout.strip() if res.returncode == 0 else None

        return determine_test_scope(parent, proof=proof, rebuild_tree=rebuild_tree,
                                    commit_tree=lambda _sha: _tree(root, commit))
    except Exception:
        return "full"
    finally:
        _git(root, "worktree", "remove", "--force", str(work))
        shutil.rmtree(tmp, ignore_errors=True)


# --- Pflicht-Checks abwarten ---------------------------------------------------

_OK = {"success", "skipped", "neutral"}


def checks_state(runs) -> str:
    """green | red | pending aus einer Liste von Check-Runs."""
    if not isinstance(runs, list) or not runs:
        return "pending"
    if any(r.get("status") == "completed" and r.get("conclusion") not in _OK for r in runs):
        return "red"
    if not any(r.get("name") == "tests" for r in runs):
        return "pending"
    if all(r.get("status") == "completed" for r in runs):
        return "green"
    return "pending"


def wait_checks(sha: str, timeout_s: int, interval_s: int) -> str:
    repo = os.environ.get("GITHUB_REPOSITORY") or "{owner}/{repo}"
    deadline = time.monotonic() + timeout_s
    failures = 0
    while True:
        # Jeder gh-Aufruf endet spaetestens mit der Restzeit der Frist (#1357).
        remaining = max(1, deadline - time.monotonic())
        try:
            res = subprocess.run(["gh", "api", f"repos/{repo}/commits/{sha}/check-runs?per_page=100"],
                                 capture_output=True, text=True, timeout=remaining)
            state = checks_state(json.loads(res.stdout).get("check_runs")) \
                if res.returncode == 0 else "error"
        except Exception:
            state = "error"
        if state in ("green", "red"):
            return state
        # Frist vor dem Fehlerzaehler: abgelaufene Frist bleibt "timeout" (#1357).
        if time.monotonic() >= deadline:
            return "timeout"
        failures = failures + 1 if state == "error" else 0
        if failures >= 5:
            return "unknown"
        time.sleep(max(0, min(interval_s, deadline - time.monotonic())))


# --- Release anlegen (#1806) ----------------------------------------------------

RELEASE_ATTEMPTS = 4


def _gh_release(*args: str) -> "tuple[bool, str]":
    try:
        res = subprocess.run(["gh", "release", *args], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)
    return res.returncode == 0, res.stderr.strip()


def ensure_release(tag: str, notes_file: str) -> bool:
    """Release zum vorhandenen Tag anlegen, falls es fehlt; True = es ist da.

    Vor jedem Versuch wird nachgesehen: ein Aufruf kann trotz Fehlermeldung
    gewirkt haben, und ein erneuter Lauf legt nie ein zweites an.
    """
    pause = float(os.environ.get("RELEASE_RETRY_S", "15"))
    for attempt in range(1, RELEASE_ATTEMPTS + 1):
        if _gh_release("view", tag)[0]:
            return True
        ok, error = _gh_release("create", tag, "--title", tag,
                                "--notes-file", notes_file, "--verify-tag")
        if ok:
            return True
        print(f"Release {tag}: Versuch {attempt} gescheitert: {error[:300]}", file=sys.stderr)
        if attempt < RELEASE_ATTEMPTS:
            time.sleep(pause * attempt)
    return _gh_release("view", tag)[0]


# --- CLI -----------------------------------------------------------------------

def _flag(value: str):
    return {"yes": True, "no": False}.get(value)


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("build", "plan"):
        sub.add_parser(name).add_argument("--root", default=str(REPO_ROOT))
    scope = sub.add_parser("scope")
    scope.add_argument("--root", default=".")
    scope.add_argument("--parent", required=True)
    scope.add_argument("--commit", required=True)
    wait = sub.add_parser("wait-checks")
    wait.add_argument("--sha", required=True)
    wait.add_argument("--timeout", type=int, default=2400)
    wait.add_argument("--interval", type=int, default=30)
    decide = sub.add_parser("decide")
    decide.add_argument("--key-present", default="no")
    decide.add_argument("--checks", default="unknown")
    decide.add_argument("--main-moved", default="unknown")
    ensure = sub.add_parser("ensure-release")
    ensure.add_argument("--tag", required=True)
    ensure.add_argument("--notes-file", required=True)
    args = parser.parse_args(argv)

    if args.cmd == "ensure-release":
        return 0 if ensure_release(args.tag, args.notes_file) else 1
    if args.cmd == "plan":
        print(f"MODE={plan(Path(args.root))}")
        return 0
    if args.cmd == "build":
        try:
            version = build(Path(args.root))
        except Exception as exc:
            print(f"build fehlgeschlagen: {exc}", file=sys.stderr)
            return 1
        print("NOTES=none" if version is None else f"VERSION={version}")
        return 0
    if args.cmd == "scope":
        print(f"SCOPE={scope_for(Path(args.root), args.parent, args.commit)}")
        print("TESTS=" + " ".join(SHORT_TESTS))
        return 0
    if args.cmd == "wait-checks":
        result = wait_checks(args.sha, args.timeout, args.interval)
        if result == "timeout":
            print(f"Pflicht-Checks nach {args.timeout} s nicht fertig, Abbruch", file=sys.stderr)
        elif result == "unknown":
            print("Abfrage der Checks mehrfach fehlgeschlagen", file=sys.stderr)
        print(f"CHECKS={result}")
        return 0
    result = publish_decision(_flag(args.key_present), args.checks, _flag(args.main_moved))
    for key in ("push_main", "tag", "delete_branch", "ok"):
        print(f"{key.upper()}={'yes' if result[key] else 'no'}")
    print("REASON=" + " ".join(result["reason"].split()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
