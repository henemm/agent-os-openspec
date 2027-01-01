#!/usr/bin/env python3
"""Ausliefern in EINEM Aufruf: pushen, PR anlegen (oder den offenen nutzen), CI abwarten,
optional mergen. Eigenstaendiges Werkzeug, KEIN Hook/Gate (Kontext-Haushalt).

Jeder Einzelschritt (Branch pruefen, `git push`, `gh pr create`, `gh pr checks`, ...)
kostet als eigener Tool-Aufruf das Wiederlesen des ganzen Kontexts. Dieses Skript
buendelt die Kette und gibt nur wenige Zeilen `KEY=value` zurueck. Nur
Standardbibliothek plus `git` und `gh` auf dem PATH. `setup.py` kopiert es in
Konsumenten-Projekte nach `.claude/scripts/ship.py`.

    python3 .claude/scripts/ship.py [--title T] [--body-file F] [--base BRANCH] [--draft]
                                    [--merge squash|merge|rebase] [--branch NAME]
                                    [--timeout S] [--interval S] [--no-wait] [--dry-run]

Ausgabe: `BRANCH=`, `PR=<url>`, `CI=green|red|none|pending|timeout|skipped`,
`FAILED_CHECKS=a,b` (nur bei rot), `UPDATED=<Runden>` (nur wenn --merge den Zweig vorher
auf den Stand der Basis brachte und die CI erneut abwartete, #1426),
`MERGED=yes|no|skipped`, bei PR mit Notizdatei
`RELEASE=yes|pending|none` (#1326, Exit-Code haengt nur am Merge), dazu Hinweise auf stderr.
`yes` heisst im Plugin-Repo: Version auf dem Hauptstand, Release und Auslieferungszweig
plugin-dist stehen (#1806); erst dann werden die Plugin-Staende aktualisiert.
Exit 0 = gepusht, PR vorhanden, CI gruen oder ohne Checks und, falls verlangt, gemergt.
Exit 1 = CI rot/Timeout, Merge nicht moeglich. Exit 2 = Vorbedingung verletzt (Default-
Branch ohne --branch, detached HEAD, gh fehlt oder nicht angemeldet). Exit 3 = Push
fehlgeschlagen. Nie `--force`, nie den Default-Branch pushen, nie Schutzregeln umgehen:
blockt eine Schutzregel den Merge, meldet das Skript MERGED=no und endet mit Exit 1.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_TIMEOUT_S = 1800
DEFAULT_INTERVAL_S = 30
CHECKS_GRACE_S = 90          # so lange duerfen sich Checks nach dem Push noch registrieren
PUSH_BACKOFF_S = (2, 4, 8)
RELEASE_WAIT_S = 2400        # so lange wartet --merge, bis eine Notiz veroeffentlicht ist (#1326)
RELEASE_INTERVAL_S = 30
UPDATE_ROUNDS = 3            # so oft holt --merge den Stand der Basis nach (#1426)
HEAD_WAIT_S = 60             # so lange darf der neue PR-Kopf nach update-branch ausbleiben
_OK_CONCLUSIONS = {"SUCCESS", "NEUTRAL", "SKIPPED"}
_PENDING_STATES = {"PENDING", "EXPECTED"}


def _run(args: list[str], timeout: "int | None" = 120,
         env: "dict | None" = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return subprocess.CompletedProcess(args, 124, "", str(exc))


def _git(*args: str) -> subprocess.CompletedProcess:
    return _run(["git", *args])


_GITHUB_REMOTE = re.compile(
    r"^(?:(?:https|ssh)://(?:[^@/]+@)?(?:ssh\.)?github\.com(?::\d+)?/"
    r"|(?:[^@/:]+@)?(?:ssh\.)?github\.com:/?)([^/]+)/([^/]+?)(?:\.git)?/?$", re.IGNORECASE)


def _origin_repo() -> "str | None":
    """`<owner>/<repo>` aus der Push-Adresse von origin, nur fuer GitHub (#1392)."""
    res = _git("remote", "get-url", "--push", "origin")
    if res.returncode != 0:
        return None
    m = _GITHUB_REMOTE.match(res.stdout.strip())
    return f"{m.group(1)}/{m.group(2)}" if m else None


def _gh(*args: str) -> subprocess.CompletedProcess:
    """gh mit ausdruecklichem Zielprojekt: GH_REPO aus origin, sonst wie bisher (#1392)."""
    repo = _origin_repo()
    env = {**os.environ, "GH_REPO": repo} if repo else None
    return _run(["gh", *args], timeout=300, env=env)


def _note(text: str) -> None:
    print(text, file=sys.stderr)


def _strip_origin(name: "str | None") -> "str | None":
    """`origin/<zweig>` -> `<zweig>` (#876); sonst unveraendert."""
    return name[len("origin/"):] if name and name.startswith("origin/") else name


def current_branch() -> str:
    res = _git("rev-parse", "--abbrev-ref", "HEAD")
    return res.stdout.strip() if res.returncode == 0 else ""


def default_branch() -> "str | None":
    """Default-Branch des Remotes: `origin/HEAD`, sonst `ls-remote --symref` (#530)."""
    res = _git("symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if res.returncode == 0 and res.stdout.strip():
        return res.stdout.strip().split("/", 1)[-1]
    res = _git("ls-remote", "--symref", "origin", "HEAD")
    if res.returncode == 0:
        for line in res.stdout.splitlines():
            if line.startswith("ref: refs/heads/"):
                return line[len("ref: refs/heads/"):].split()[0]
    return None


def branch_exists(name: str) -> bool:
    if _git("rev-parse", "--verify", "--quiet", f"refs/heads/{name}").returncode == 0:
        return True
    res = _git("ls-remote", "--heads", "origin", name)
    return res.returncode == 0 and bool(res.stdout.strip())


def unique_branch(name: str) -> str:
    """Name, bei Konflikt lokal oder remote mit Suffix -2, -3 ... (#528)."""
    candidate, n = name, 2
    while branch_exists(candidate):
        candidate = f"{name}-{n}"
        n += 1
    return candidate


def push(branch: str, local: "str | None" = None) -> bool:
    """`local` (#1605): lokaler Zweig, der unter dem Remote-Namen `branch` gepusht wird."""
    refspec = f"{local}:refs/heads/{branch}" if local else branch
    for attempt, delay in enumerate((0,) + PUSH_BACKOFF_S):
        if delay:
            time.sleep(delay)
        res = _git("push", "-u", "origin", refspec)
        if res.returncode == 0:
            return True
        _note(f"push fehlgeschlagen (Versuch {attempt + 1}): {res.stderr.strip()[:300]}")
        if "rejected" in res.stderr or "protected" in res.stderr:
            return False  # kein Netzfehler: Wiederholen hilft nicht
    return False


def find_pr(branch: str) -> "dict | None":
    res = _gh("pr", "list", "--head", branch, "--state", "open",
              "--json", "number,url,isDraft,baseRefName", "--limit", "1")
    if res.returncode != 0:
        return None
    try:
        rows = json.loads(res.stdout or "[]")
    except json.JSONDecodeError:
        return None
    return rows[0] if rows and isinstance(rows[0], dict) else None


_UNCOMMITTED_WARNING = re.compile(r"^Warning: \d+ uncommitted changes?$")


def create_pr(branch: str, base: "str | None", title: "str | None",
              body_file: "str | None", draft: bool) -> "dict | None":
    args = ["pr", "create", "--head", branch]
    if base:
        args += ["--base", base]
    if title:
        args += ["--title", title]
    if body_file:
        args += ["--body-file", body_file]
    elif title:
        args += ["--body", ""]
    if not title and not body_file:
        args.append("--fill")
    if draft:
        args.append("--draft")
    res = _gh(*args)
    if res.returncode != 0:
        detail = "\n".join(line for line in res.stderr.splitlines()  # #1392
                           if not _UNCOMMITTED_WARNING.match(line.strip()))
        _note(f"gh pr create fehlgeschlagen: {detail.strip()[:300]}")
        return None
    return find_pr(branch)


def _pr_body(number: int) -> "str | None":
    res = _gh("pr", "view", str(number), "--json", "body")
    if res.returncode != 0:
        return None
    try:
        data = json.loads(res.stdout or "{}")
    except json.JSONDecodeError:
        return None
    return str(data.get("body") or "") if isinstance(data, dict) else None


def _has_closes(body: str) -> bool:
    """Ausdruecklicher Schließ-Vermerk (`Closes/Fixes/Resolves #N`) im PR-Text (#1304)."""
    return bool(re.search(r"\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\s+#[1-9]\d*(?!\d)",
                          body, re.IGNORECASE))


def closes_hindernis(number: int) -> "str | None":
    """Grund, warum der Schließ-Vermerk den Merge verhindert; None = Vermerk steht (#1304)."""
    body = _pr_body(number)
    if body is None:
        return "PR-Text nicht lesbar"
    if _has_closes(body):
        return None
    if re.search(r"\bRefs\s+#[1-9]\d*(?!\d)", body, re.IGNORECASE):
        return None  # Teil-Auslieferung, Issue bleibt offen
    return "im PR-Text steht weder `Closes #<N>` noch `Refs #<N>`"


def _has_tests_lokal(body: str) -> bool:
    """Zeile `Tests lokal: <Befehl und Ergebnis>` im PR-Text (#1741)."""
    return bool(re.search(r"^[ \t>*-]*Tests lokal:[ \t]*\S", body, re.IGNORECASE | re.MULTILINE))


def ohne_ci_hindernis(number: int, state: str) -> "str | None":
    """#1741: Ohne jede CI (`none`) nur mit `Tests lokal:`-Zeile mergen; mit CI nie ein Gate."""
    if state != "none":
        return None
    body = _pr_body(number)
    if body is not None and _has_tests_lokal(body):
        _note("Repo ohne CI: Merge auf Basis der Zeile `Tests lokal:` im PR-Text")
        return None
    return ("Repo ohne CI-Workflow und im PR-Text fehlt die Zeile "
            "`Tests lokal: <Befehl> -> <Ergebnis>`")


def abschluss_hindernis(number: int) -> "str | None":
    """#1767: `Rot vorher:`/`Benutzt:` im PR-Text, Regel in `core/hooks/abschluss_zeilen.py`."""
    guard = _guard_script()  # derselbe Hooks-Ordner, auch in Konsumenten-Projekten
    if guard is None:
        return None
    if str(guard.parent) not in sys.path:
        sys.path.insert(0, str(guard.parent))
    try:
        from abschluss_zeilen import hindernis
    except ImportError:
        return None
    return hindernis(str(number), _gh)


def classify(rollup: list) -> "tuple[str, list[str]]":
    """('none'|'pending'|'red'|'green', rote Check-Namen) aus `statusCheckRollup`."""
    if not rollup:
        return "none", []
    pending, failed = False, []
    for item in rollup:
        if not isinstance(item, dict):
            continue
        name = item.get("name") or item.get("context") or "?"
        if item.get("__typename") == "StatusContext" or ("state" in item and "status" not in item):
            state = str(item.get("state", "")).upper()
            if state in _PENDING_STATES:
                pending = True
            elif state != "SUCCESS":
                failed.append(name)
            continue
        status = str(item.get("status", "")).upper()
        if status != "COMPLETED":
            pending = True
            continue
        if str(item.get("conclusion", "")).upper() not in _OK_CONCLUSIONS:
            failed.append(name)
    if failed:
        return "red", failed
    return ("pending", []) if pending else ("green", [])


def pr_view(number: int) -> "dict | None":
    res = _gh("pr", "view", str(number), "--json",
              "statusCheckRollup,mergeStateStatus,mergeable,url,isDraft,headRefName,"
              "headRefOid,baseRefName")
    if res.returncode != 0:
        return None
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _branch_has_runs(branch: "str | None") -> bool:
    """#791: Gibt es fuer den Branch einen Workflow-Lauf? Im Zweifel True (sicher statt ungeprueft)."""
    if not branch:
        return True
    res = _gh("run", "list", "--branch", branch, "--limit", "1", "--json", "status")
    if res.returncode != 0:
        return True
    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError:
        return True
    return not (isinstance(data, list) and len(data) == 0)


def wait_ci(number: int, timeout_s: int, interval_s: int) -> "tuple[str, list[str], dict]":
    start = time.monotonic()
    view: dict = {}
    while True:
        view = pr_view(number) or view
        state, failed = classify(view.get("statusCheckRollup") or [])
        elapsed = time.monotonic() - start
        if state in {"red", "green"}:
            return state, failed, view
        if (state == "none" and elapsed >= CHECKS_GRACE_S
                and not _branch_has_runs(view.get("headRefName"))):
            return "none", [], view
        if elapsed >= timeout_s:
            return "timeout", [], view
        time.sleep(max(5, interval_s))


def behind_by(number: int, view: "dict | None" = None) -> "int | None":
    """#1426: Um wie viele Commits liegt der PR-Zweig hinter seiner Basis? None = unbekannt."""
    view = view or pr_view(number) or {}
    head, base = view.get("headRefOid"), _strip_origin(view.get("baseRefName"))
    if not head or not base:
        return None
    repo = _origin_repo() or "{owner}/{repo}"
    res = _gh("api", f"repos/{repo}/compare/{base}...{head}", "--jq", ".behind_by")
    if res.returncode != 0:
        return None
    try:
        return int(res.stdout.strip())
    except ValueError:
        return None


def _wait_new_head(number: int, old: "str | None", interval_s: int) -> bool:
    """#1426: Erst wenn der PR-Kopf nach dem Update neu ist, gehoert die CI zum neuen Stand."""
    start = time.monotonic()
    while True:
        head = (pr_view(number) or {}).get("headRefOid")
        if head and head != old:
            return True
        if time.monotonic() - start >= HEAD_WAIT_S:
            return False
        time.sleep(max(1, min(interval_s, 10)))


def _update_branch(number: int) -> subprocess.CompletedProcess:
    """#1495: `gh pr update-branch`; fehlt der Befehl (aelteres gh), dieselbe Funktion ueber die API."""
    res = _gh("pr", "update-branch", str(number))
    if res.returncode != 0 and "unknown command" in (res.stderr or ""):
        repo = _origin_repo()
        if repo:
            return _gh("api", "-X", "PUT", f"repos/{repo}/pulls/{number}/update-branch")
    return res


def bring_up_to_date(number: int, timeout_s: int,
                     interval_s: int) -> "tuple[str, int, list[str]]":
    """#1426: Zweig auf den Stand der Basis bringen und CI erneut abwarten, hoechstens
    UPDATE_ROUNDS Runden. Liefert (Ergebnis, Runden, rote Checks); Ergebnis `ok` = mergen,
    `behind` = Basis zieht weiter, `update-failed`, sonst der CI-Zustand nach dem Update."""
    rounds = 0
    while True:
        view = pr_view(number) or {}
        if not behind_by(number, view):  # 0 oder unbekannt: nie allein wegen Abfragefehler blocken
            return "ok", rounds, []
        if rounds >= UPDATE_ROUNDS:
            return "behind", rounds, []
        res = _update_branch(number)
        if res.returncode != 0:
            _note(f"gh pr update-branch fehlgeschlagen: {res.stderr.strip()[:300]}")
            return "update-failed", rounds, []
        rounds += 1
        if not _wait_new_head(number, view.get("headRefOid"), interval_s):
            _note(f"nach gh pr update-branch kein neuer Stand binnen {HEAD_WAIT_S} s")
            return "update-failed", rounds, []
        state, failed, _view = wait_ci(number, timeout_s, interval_s)
        if state not in {"green", "none"}:
            return state, rounds, failed


def update_gate(number: int, timeout_s: int, interval_s: int) -> "int | None":
    """#1426: None = weiter zum Merge, sonst Exit-Code (MERGED=no ist dann ausgegeben)."""
    result, rounds, failed = bring_up_to_date(number, timeout_s, interval_s)
    if rounds:
        print(f"UPDATED={rounds}")
    if result == "ok":
        return None
    if result == "behind":
        _note(f"Zweig liegt nach {UPDATE_ROUNDS} Aktualisierungen noch hinter der Basis "
              "(andere Auslieferungen laufen gleichzeitig): nicht gemergt, später erneut")
    elif result != "update-failed":
        print(f"CI={result}")
        if failed:
            print("FAILED_CHECKS=" + ",".join(failed))
    print("MERGED=no")
    return 1


def merge_pr(number: int, method: str, is_draft: bool) -> bool:
    if is_draft:
        res = _gh("pr", "ready", str(number))
        if res.returncode != 0:
            _note(f"gh pr ready fehlgeschlagen: {res.stderr.strip()[:300]}")
            return False
    res = _gh("pr", "merge", str(number), f"--{method}")
    if res.returncode != 0:
        _note(f"gh pr merge fehlgeschlagen: {res.stderr.strip()[:300]}")
        return False
    return True


def pr_note_files(base: str) -> "list[str]":
    """Notizdateien `changes/*.md` (ohne README.md), die HEAD gegenueber `base` hinzufuegt."""
    res = _git("diff", "--name-only", "--diff-filter=A", f"{base}...HEAD", "--", "changes/")
    if res.returncode != 0:
        return []
    return [line.strip() for line in res.stdout.splitlines()
            if line.strip().endswith(".md") and Path(line.strip()).name != "README.md"]


def _shown_json(ref_path: str) -> dict:
    """JSON-Datei `<ref>:<pfad>` lesen; {} wenn sie fehlt oder unlesbar ist."""
    try:
        data = json.loads(_git("show", ref_path).stdout or "{}")
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _version_key(version: str) -> "tuple[int, ...]":
    return tuple(int(part) for part in re.findall(r"\d+", version))


def is_delivered(version: str) -> bool:
    """#1806: Liefert plugin-dist `version` (oder neuer) aus und steht das Release dazu?"""
    ref = "refs/remotes/origin/plugin-dist"
    if _git("fetch", "--quiet", "origin", f"+refs/heads/plugin-dist:{ref}").returncode != 0:
        return False
    manifest = _shown_json(f"{ref}:.claude-plugin/plugin.json")
    delivered = str(manifest.get("version") or "")
    if not delivered or _version_key(delivered) < _version_key(version):
        return False
    res = _gh("release", "view", f"{manifest.get('name')}--v{delivered}", "--json", "isDraft")
    return res.returncode == 0 and '"isDraft":false' in res.stdout.replace(" ", "")


def wait_for_release(notes: "list[str]", timeout_s: int = RELEASE_WAIT_S,
                     interval_s: int = RELEASE_INTERVAL_S, branch: str = "main") -> bool:
    """True, sobald die Notizen veroeffentlicht sind (#1326). False bei Ablauf.

    `release.yml` fuehrt Notizen zu einer Version zusammen und loescht sie vom
    Hauptstand. Liefert das Projekt ueber plugin-dist aus, muss diese Version
    zusaetzlich als Release und auf plugin-dist stehen (#1806).
    """
    deadline = time.monotonic() + max(0, timeout_s)
    ref = f"refs/remotes/origin/{branch}"
    version = None  # Version, in der die Notizen aufgegangen sind
    while True:
        if version is None and _git("fetch", "--quiet", "origin", branch).returncode == 0:
            if _git("rev-parse", "-q", "--verify", ref).returncode == 0 and not any(
                    _git("cat-file", "-e", f"{ref}:{note}").returncode == 0 for note in notes):
                market = _git("show", f"{ref}:.claude-plugin/marketplace.json").stdout
                if '"plugin-dist"' not in market:
                    return True
                version = _shown_json(f"{ref}:.claude-plugin/plugin.json").get("version")
        if version and is_delivered(str(version)):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(max(0, interval_s))


def has_release_workflow(branch: str = "main") -> bool:
    """True, wenn origin/<branch> `.github/workflows/release.yml` enthaelt (#1685).

    Ohne diese Datei verschwinden Notizen nie; Warten waere zwecklos. Bei
    Fetch-/Lesefehler True (altes Verhalten, sicher).
    """
    if _git("fetch", "--quiet", "origin", branch).returncode != 0:
        return True
    res = _git("cat-file", "-e", f"refs/remotes/origin/{branch}:.github/workflows/release.yml")
    return res.returncode == 0


def _guard_script() -> "Path | None":
    """`session_singleton_guard.py` neben diesem Skript (`../core/hooks/`, ersatzweise
    `../hooks/` fuer `.claude/scripts/` in Konsumenten-Projekten)."""
    here = Path(__file__).resolve().parent
    for cand in (here.parent / "core" / "hooks" / "session_singleton_guard.py",
                 here.parent / "hooks" / "session_singleton_guard.py"):
        if cand.is_file():
            return cand
    return None


def _auto_sync_enabled(hooks: Path) -> bool:
    try:
        if str(hooks) not in sys.path:
            sys.path.insert(0, str(hooks))
        from config_loader import load_config
        return (load_config().get("main_folder") or {}).get("auto_sync", True) is not False
    except Exception:
        return True


def sync_main_folder() -> None:
    """Nach erfolgreichem Merge den Hauptordner nachziehen (#1069), fail-open.

    Ein Hintergrundlauf meldet sein Ende nicht an post_bash, also zieht ship.py
    selbst per `sync-main` nach. Schalter `main_folder.auto_sync`; Hinweis auf
    stderr nur bei einem Ausschlussgrund, offline bleibt es stumm.
    """
    try:
        guard = _guard_script()
        if guard is None or not _auto_sync_enabled(guard.parent):
            return
        top = _git("rev-parse", "--show-toplevel").stdout.strip() or None  # Wurzel
        res = subprocess.run([sys.executable or "python3", str(guard), "sync-main"], cwd=top,
                             capture_output=True, text=True, timeout=20,
                             stdin=subprocess.DEVNULL)
        out = (res.stdout or "").strip()
        if res.returncode != 0 and out and "offline" not in out:
            _note("Hinweis: Der Hauptordner des Projekts wurde nicht auf den neuen Stand "
                  f"gebracht. {out.removeprefix('sync-main: ')}")
    except Exception:
        pass


def start_plugin_refresh(merged: bool, repo_root=None) -> bool:
    """Nach erfolgreichem Merge im Plugin-Repo alle Sitzungen aktualisieren (#746).

    Startet `core/hooks/plugin_refresh.py run` losgeloest (eigene Session, cwd = HOME,
    Streams DEVNULL) und wartet nicht. Nur bei `merged` und vorhandener
    `<repo_root>/.claude-plugin/plugin.json`; Fehler werden geschluckt (False).
    """
    if not merged:
        return False
    try:
        if repo_root is None:
            top = _git("rev-parse", "--show-toplevel").stdout.strip()
            if not top:
                return False
            repo_root = top
        if not (Path(repo_root) / ".claude-plugin" / "plugin.json").is_file():
            return False
        module = Path(__file__).resolve().parent.parent / "core" / "hooks" / "plugin_refresh.py"
        if not module.is_file():
            return False
        subprocess.Popen([sys.executable or "python3", str(module), "run"],
                         cwd=str(Path.home()), stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        return True
    except Exception:
        return False


def parse_args(argv: "list[str] | None" = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--title")
    ap.add_argument("--body-file")
    ap.add_argument("--base", help="Ziel-Branch (Default: Default-Branch des Remotes)")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--merge", choices=("squash", "merge", "rebase"),
                    help="bei gruener CI (oder ohne Checks) mergen")
    ap.add_argument("--branch", help="Feature-Branch anlegen, wenn HEAD auf dem Default-Branch steht")
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_S)
    ap.add_argument("--interval", type=int, default=DEFAULT_INTERVAL_S)
    ap.add_argument("--no-wait", action="store_true", help="CI nicht abwarten")
    ap.add_argument("--dry-run", action="store_true", help="nur zeigen, nichts pushen")
    return ap.parse_args(argv)


def main(argv: "list[str] | None" = None) -> int:
    args = parse_args(argv)
    if _git("rev-parse", "--git-dir").returncode != 0:
        _note("kein Git-Repository")
        return 2
    branch = current_branch()
    default = default_branch()
    base = _strip_origin(args.base) or default
    on_default = (branch in {"HEAD", "", "main", "master"}
                  or bool(branch and branch in (base, default)))
    if on_default:
        if branch == "HEAD" or not branch:
            _note("detached HEAD: erst einen Branch auschecken")
            return 2
        if not args.branch:
            _note(f"HEAD steht auf {branch!r} (Default-Branch): nicht pushen; "
                  "--branch <name> legt den Feature-Branch an")
            return 2
        target = unique_branch(args.branch)
        if args.dry_run:
            _note(f"dry-run: git switch -c {target}")
        elif _git("switch", "-c", target).returncode != 0:
            _note(f"git switch -c {target} fehlgeschlagen")
            return 2
        branch = target
    local_branch = None
    if not on_default and args.branch and args.branch != branch:
        # #1605: --branch gilt auch auf einem Feature-Branch (z. B. worktree-<name>):
        # der Remote-Zweig heisst wie angegeben, ein vorhandener PR wird gefunden.
        _note(f"--branch {args.branch!r} gilt: lokaler Zweig {branch!r} wird dorthin gepusht")
        local_branch, branch = branch, args.branch
    if _git("status", "--porcelain").stdout.strip():
        _note("Hinweis: uncommittete Aenderungen bleiben lokal (nicht Teil des PR)")
    print(f"BRANCH={branch}")
    if args.dry_run:
        _note(f"dry-run: git push -u origin {branch}; gh pr create --base {base or '?'}; CI abwarten"
              + (f"; gh pr merge --{args.merge}" if args.merge else ""))
        return 0
    if not (push(branch, local_branch) if local_branch else push(branch)):
        print("PR=none")
        return 3
    if not shutil.which("gh"):
        print("PR=none")
        _note("gh fehlt: gepusht, PR und CI bleiben offen")
        return 2
    if _gh("auth", "status").returncode != 0:
        print("PR=none")
        _note("gh nicht angemeldet: gepusht, PR und CI bleiben offen")
        return 2
    pr = find_pr(branch) or create_pr(branch, base, args.title, args.body_file, args.draft)
    if not pr:
        print("PR=none")
        return 1
    number = int(pr["number"])
    base = _strip_origin(pr.get("baseRefName")) or base  # #876: echte Basis des PR
    print(f"PR={pr.get('url', '')}")
    if args.no_wait:
        print("CI=skipped")
        print("MERGED=skipped")
        return 0
    state, failed, view = wait_ci(number, args.timeout, args.interval)
    print(f"CI={state}")
    if failed:
        print("FAILED_CHECKS=" + ",".join(failed))
    if state not in {"green", "none"}:
        print("MERGED=no")
        return 1
    if not args.merge:
        print("MERGED=skipped")
        return 0
    if str(view.get("mergeable", "")).upper() == "CONFLICTING":
        _note("Merge-Konflikt mit dem Default-Branch: erst aufloesen")
        print("MERGED=no")
        return 1
    hindernis = closes_hindernis(number)
    if hindernis:
        _note(f"Schließ-Vermerk `Closes #<N>` nicht belegt ({hindernis}): nicht gemergt")
        print("MERGED=no")
        return 1
    hindernis = ohne_ci_hindernis(number, state)
    if hindernis:
        _note(f"Keine automatische Prüfung vorhanden ({hindernis}): nicht gemergt. "
              "Tests lokal ausführen, Zeile `Tests lokal: ...` in den PR-Text, erneut ausliefern")
        print("MERGED=no")
        return 1
    hindernis = abschluss_hindernis(number)
    if hindernis:
        _note(hindernis)
        print("MERGED=no")
        return 1
    gate = update_gate(number, args.timeout, args.interval)  # #1426: nacheinander ausliefern
    if gate is not None:
        return gate
    try:
        notes = pr_note_files(f"origin/{base}") if base else []
    except Exception:
        notes = []
    is_draft = bool(pr.get("isDraft") or view.get("isDraft"))
    merged = merge_pr(number, args.merge, is_draft)
    if not merged and (behind_by(number) or 0) > 0:  # Basis zog waehrend des Wartens weiter
        _note("Merge abgelehnt, Zweig liegt hinter der Basis: einmal aktualisieren")
        gate = update_gate(number, args.timeout, args.interval)
        if gate is not None:
            return gate
        merged = merge_pr(number, args.merge, is_draft)
    print(f"MERGED={'yes' if merged else 'no'}")
    if merged:
        released = True
        if base and default and base != default:  # #876: Release laeuft nur auf dem Hauptzweig
            _note(f"Basis {base} ist nicht der Default-Branch {default}: "
                  "kein Warten auf eine Veroeffentlichung")
        elif notes and not has_release_workflow(base or "main"):  # #1685
            _note("Hauptstand hat keine .github/workflows/release.yml: kein Warten")
            print("RELEASE=none")
        elif notes:  # #1326: erst veroeffentlichen lassen, dann Hauptordner/Plugin-Staende
            _note(f"warte auf Veroeffentlichung ({', '.join(notes)}), hoechstens "
                  f"{RELEASE_WAIT_S // 60} min")
            try:
                released = wait_for_release(notes, RELEASE_WAIT_S, RELEASE_INTERVAL_S,
                                            base or "main")
            except Exception:
                released = False
            print(f"RELEASE={'yes' if released else 'pending'}")
        sync_main_folder()  # #1069: vor start_plugin_refresh
        if released:
            start_plugin_refresh(True)
        else:  # #1806: sonst verteilt der Lauf die alte Version
            _note("Noch nicht ausgeliefert, Plugin-Staende bleiben. Der naechste oder ein erneuter "
                  "Lauf von release.yml traegt Fehlendes nach; im Plugin-Repo danach "
                  "`python3 core/hooks/plugin_refresh.py run` starten")
    return 0 if merged else 1


if __name__ == "__main__":
    sys.exit(main())
