#!/usr/bin/env python3
"""Ausliefern in EINEM Aufruf: pushen, PR anlegen (oder den offenen nutzen), CI abwarten,
optional mergen. Eigenstaendiges Werkzeug, KEIN Hook/Gate (Kontext-Haushalt).

Jeder Einzelschritt (Branch pruefen, `git push`, `gh pr create`, `gh pr checks`, ...)
kostet als eigener Tool-Aufruf das Wiederlesen des ganzen Kontexts. Dieses Skript
buendelt die Kette und gibt nur wenige Zeilen `KEY=value` zurueck. Nur
Standardbibliothek plus `git` und `gh` auf dem PATH. `setup.py` kopiert es in
Konsumenten-Projekte nach `.claude/scripts/ship.py` (neben `ci_spec_gate.py`).

    python3 .claude/scripts/ship.py [--title T] [--body-file F] [--base BRANCH] [--draft]
                                    [--merge squash|merge|rebase] [--branch NAME]
                                    [--timeout S] [--interval S] [--no-wait] [--dry-run]

Ausgabe: `BRANCH=`, `PR=<url>`, `CI=green|red|none|pending|timeout|skipped`,
`FAILED_CHECKS=a,b` (nur bei rot), `UPDATED=<Runden>` (nur wenn --merge den Zweig vorher
auf den Stand der Basis brachte und die CI erneut abwartete, #1426),
`MERGED=yes|no|skipped`, bei PR mit Notizdatei
`RELEASE=yes|pending|none` (#1326, Exit-Code haengt nur am Merge), dazu Hinweise auf stderr.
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


def _workflow_py() -> "str | None":
    """`workflow.py` neben diesem Skript (4.13.0): Konsument `.claude/scripts/` ->
    `.claude/hooks/`, Plugin-/Repo-Fassung `scripts/` -> `core/hooks/`."""
    from pathlib import Path
    here = Path(__file__).resolve().parent
    for cand in (here.parent / "hooks" / "workflow.py",
                 here.parent / "core" / "hooks" / "workflow.py"):
        if cand.is_file():
            return str(cand)
    return None


def ship_status(value: str, note: "str | None" = None) -> None:
    """Auslieferungsstand im Workflow-State vermerken (4.13.0), fail-open.

    `workflow.py ship-status <value> [--note ..]` findet den aktiven oder den
    eigenen archivierten Workflow (Git-Zweig oder Besitzer-Vermerk, #1133). Plan,
    Fusszeile und Seitenleiste zeigen danach ⏳/❗/✅ passend zum echten Stand.
    Ohne `workflow.py` (z. B. Aufruf ausserhalb eines Projekts) passiert nichts.
    """
    wf = _workflow_py()
    if not wf:
        return
    cmd = [sys.executable, wf, "ship-status", value]
    if note:
        cmd += ["--note", note]
    try:
        subprocess.run(cmd, capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
    except Exception:
        pass


def _active_dialog() -> "str | None":
    """Dialog-Artefakt des aktiven Workflows (registriert oder Standardpfad), fail-open.

    Gleiche Aufloesung wie Commit-Gate 5c (`adversary_dialog.find_dialog_artifact`);
    ohne Hooks, aktiven Workflow oder lesbaren State: None.
    """
    wf_py = _workflow_py()
    if not wf_py:
        return None
    from pathlib import Path
    hooks = str(Path(wf_py).parent)
    if hooks not in sys.path:
        sys.path.insert(0, hooks)
    try:
        from adversary_dialog import find_dialog_artifact
        from hook_utils import find_project_root, read_state_json, resolve_active_workflow
        name = resolve_active_workflow()[0]
        if not name:
            return None
        root = find_project_root()
        wf = read_state_json(root / ".claude" / "workflows" / f"{name}.json", root)
        if not isinstance(wf, dict):
            return None
        path = find_dialog_artifact({**wf, "name": wf.get("name") or name})
    except Exception:
        return None
    return str(path) if path is not None and path.is_file() else None


def _state_issue(wf: dict) -> "int | None":
    """Issue-Nummer aus dem State: `issue_number`, sonst `issue`, sonst `issue_claim.issue`
    (#912). Nie aus dem Namen geraten: `Closes #N` schlösse sonst ein fremdes Issue."""
    claim = wf.get("issue_claim")
    for raw in (wf.get("issue_number"), wf.get("issue"),
                claim.get("issue") if isinstance(claim, dict) else None):
        digits = str(raw or "").strip().lstrip("#")
        if re.fullmatch(r"[0-9]+", digits) and int(digits) > 0:
            return int(digits)
    return None


def _branch_match(wf: dict, branch: str) -> int:
    """Wie fest gehoert der Workflow zum Branch (#789 F002)? 2 = Name, 1 = Issue, 0 = nicht.

    Konvention: Worktree-Branch `worktree-<name>`; der State fuehrt kein Branch-Feld.
    """
    name = str(wf.get("name") or "")
    if name and (branch in (name, f"worktree-{name}") or branch.endswith(f"/{name}")):
        return 2
    issue = _state_issue(wf)
    if issue and re.search(rf"(?<![0-9]){issue}(?![0-9])", branch):
        return 1
    return 0


def _shipping_workflow(quiet: bool = False) -> "dict | None":
    """State des ausgelieferten Workflows (#789), fail-open.

    Kandidaten wie `workflow.py ship-status`: der aktive Workflow und archivierte mit
    offener Auslieferung (`complete` archiviert vor dem Push). Verwendet wird nur einer,
    der eindeutig zum aktuellen Branch passt (F002: nie ein fremder aus einer anderen
    Sitzung); sonst None. Wurzel ist das Haupt-Repo des Git-Repos im cwd.
    `quiet=True` (#876): ohne Hinweise auf stderr.
    """
    note = (lambda msg: None) if quiet else _note
    wf_py = _workflow_py()
    branch = current_branch()
    if not wf_py or not branch or branch == "HEAD":
        return None
    hooks = str(Path(wf_py).parent)
    if hooks not in sys.path:
        sys.path.insert(0, hooks)
    try:
        from hook_utils import read_state_json, resolve_active_workflow
        common = _git("rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip()
        root = Path(common).resolve().parent
        folder = root / ".claude" / "workflows"
        name = resolve_active_workflow()[0]
        files = [folder / f"{name}.json"] if name else []
        files += sorted((folder / "_archive").glob("*.json"))
        hits = []
        for f in files:
            data = read_state_json(f, root) if f.is_file() else None
            if not isinstance(data, dict):
                continue
            if f.parent.name == "_archive" and data.get("ship_status") not in (
                    "open", "running", "failed"):
                continue
            data = {**data, "name": data.get("name") or f.stem}
            score = _branch_match(data, branch)
            if name and f.parent.name != "_archive" and f.stem == name:
                score = max(score, 3)  # #810: aktiver Workflow der eigenen Sitzung
            if score:
                hits.append((score, data))
    except Exception as exc:
        note(f"Hinweis: Spec-Gate-Vermerk: Workflow-State nicht lesbar ({exc})")
        return None
    best = [d for sc, d in hits if sc == max((h[0] for h in hits), default=0)]
    if len({d["name"] for d in best}) == 1:
        return best[0]
    if best:
        note(f"Hinweis: mehrere Workflows passen zu Branch {branch!r}, kein Spec-Gate-Vermerk")
    else:
        note(f"Hinweis: kein Workflow passt zu Branch {branch!r}, kein Spec-Gate-Vermerk")
    return None


def ensure_direct_trailer(base: str, dry_run: bool = False) -> None:
    """Direkt-Weg (#781) ohne Spec: Trailer `Spec-Gate: skip` fuer das CI-Spec-Gate (#789).

    Nur bei `workflow_type: direct`; steht der Trailer schon in `origin/<base>..HEAD`,
    passiert nichts. Sonst ein leerer Commit mit dem Vermerk. Fail-open.
    """
    wf = _shipping_workflow()
    if not isinstance(wf, dict) or wf.get("workflow_type") != "direct":
        return
    ref = f"origin/{base}"
    if not base or _git("rev-parse", "--verify", "--quiet", ref).returncode != 0:
        _note(f"Hinweis: {ref} fehlt, Spec-Gate-Vermerk fuer den Direkt-Weg nicht gesetzt")
        return
    if _git("rev-list", "--count", f"{ref}..HEAD").stdout.strip() in ("", "0"):
        _note(f"Hinweis: keine eigenen Commits gegenueber {ref}, kein Spec-Gate-Vermerk")
        return
    log = _git("log", "--format=%B", f"{ref}..HEAD")
    if log.returncode != 0:
        _note("Hinweis: git log fehlgeschlagen, Spec-Gate-Vermerk nicht gesetzt")
        return
    if re.search(r"^\s*Spec-Gate:\s*skip\b", log.stdout, re.IGNORECASE | re.MULTILINE):
        return
    issue = _state_issue(wf)
    label = f"#{issue}" if issue else str(wf.get("name") or "ohne Namen")
    subject = f"chore: Spec-Gate-Vermerk Direkt-Weg ({label})"
    trailer = f"Spec-Gate: skip Direkt-Weg {label}"
    if dry_run:
        _note(f"dry-run: leerer Vermerk-Commit {subject!r} mit {trailer!r}")
        return
    # Ohne Index (commit-tree statt commit): vorgemerkte Aenderungen bleiben lokal und vorgemerkt.
    old = _git("rev-parse", "--verify", "HEAD").stdout.strip()
    new = _git("commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", subject, "-m", trailer)
    if (not old or new.returncode != 0 or _git(
            "update-ref", "-m", "ship.py: Spec-Gate-Vermerk (#789)", "HEAD",
            new.stdout.strip(), old).returncode != 0):
        _note("Hinweis: Spec-Gate-Vermerk-Commit fehlgeschlagen; CI-Spec-Gate kann rot werden")


def stage_dialog() -> None:
    """Adversary-Dialog des aktiven Workflows mitcommitten (#325), nur diese Datei.

    Das CI-Gate sieht nur committete Dateien; `-f`, weil Altprojekte
    `docs/artifacts/*` noch ohne Dreierregel ignorieren. Andere lose Dateien
    bleiben unangetastet (`git commit -- <pfad>`).
    """
    path = _active_dialog()
    if not path:
        return
    if not _git("status", "--porcelain", "--ignored", "--", path).stdout.strip():
        return  # versioniert und unveraendert
    if _git("add", "-f", "--", path).returncode != 0:
        _note(f"Adversary-Dialog nicht gestagt: {path}")
        return
    res = _git("commit", "-q", "-m", "docs: Adversary-Nachweis (ship.py, #325)", "--", path)
    if res.returncode == 0:
        _note(f"Adversary-Dialog mitcommittet: {path}")
    else:
        _note(f"Adversary-Dialog nicht committet: {res.stderr.strip()[:300]}")


def _workflow_base() -> "str | None":
    """Basiszweig (`base_branch`, ohne `origin/`) des zum Branch passenden Workflows (#876).

    Still: Hinweise zum Workflow-State meldet der spaetere Aufruf (Trailer, Issue-Nummer)."""
    try:
        wf = _shipping_workflow(quiet=True)
    except TypeError:  # Ersatz ohne Parameter (Tests)
        wf = _shipping_workflow()
    value = wf.get("base_branch") if isinstance(wf, dict) else None
    return _strip_origin(value.strip()) if isinstance(value, str) and value.strip() else None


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


def _issue_number() -> "int | None":
    """Issue-Nummer des ausgelieferten Workflows (#906), sonst None."""
    return _state_issue(_shipping_workflow() or {})


def _pr_body(number: int) -> "str | None":
    res = _gh("pr", "view", str(number), "--json", "body")
    if res.returncode != 0:
        return None
    try:
        data = json.loads(res.stdout or "{}")
    except json.JSONDecodeError:
        return None
    return str(data.get("body") or "") if isinstance(data, dict) else None


def _has_closes(body: str, issue: "int | None") -> bool:
    """Schließ-Vermerk für `issue`; ohne Nummer zählt jeder ausdrückliche Vermerk (#1304)."""
    nummer = issue or r"[1-9]\d*"
    return bool(re.search(rf"\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\s+#{nummer}(?!\d)",
                          body, re.IGNORECASE))


def closes_hindernis(number: int, issue: "int | None", ensured: bool) -> "str | None":
    """Grund, warum der Schließ-Vermerk den Merge verhindert; None = Vermerk steht (#1304)."""
    if issue:
        return None if ensured else f"Ergänzung von `Closes #{issue}` im PR-Text fehlgeschlagen"
    body = _pr_body(number)
    if body is None:
        return "PR-Text nicht lesbar"
    if _has_closes(body, None):
        return None
    return "kein Workflow mit Issue-Nummer bekannt und im PR-Text steht keiner"


def _wf_quiet() -> "dict | None":
    """Workflow-State ohne Hinweise auf stderr (#1570); Ersatz ohne `quiet` toleriert."""
    try:
        return _shipping_workflow(quiet=True)
    except TypeError:
        return _shipping_workflow()


def _deferred_open(wf: "dict | None") -> "list[str]":
    """Nachgelagerte ACs der Spec ohne Beleg (#1570), fail-open: unlesbar -> leer."""
    spec_file = (wf or {}).get("spec_file")
    wf_py = _workflow_py()
    if not spec_file or not wf_py:
        return []
    hooks = str(Path(wf_py).parent)
    if hooks not in sys.path:
        sys.path.insert(0, hooks)
    try:
        from adversary_dialog import deferred_labels
        top = _git("rev-parse", "--show-toplevel").stdout.strip() or "."
        path = Path(spec_file)
        deferred = deferred_labels(str(path if path.is_absolute() else Path(top) / path))
    except Exception:
        return []
    evidence = wf.get("post_merge_evidence")
    evidence = evidence if isinstance(evidence, dict) else {}
    return sorted(ac for ac in deferred if not evidence.get(ac))


def ensure_closes(number: int, issue: int, schliessen: bool = True) -> bool:
    """Schließ-Vermerk `Closes #<issue>` im PR-Text sicherstellen (#906).

    `schliessen=False` (#1570, nachgelagertes AC offen): `Refs #<issue>` statt `Closes`;
    ein vorhandener Schließ-Vermerk für das Issue wird zu `Refs`."""
    body = _pr_body(number)
    if body is None:
        return False
    if not schliessen:
        refs = re.compile(rf"\bRefs\s+#{issue}(?!\d)", re.IGNORECASE)
        if _has_closes(body, issue):
            new = re.sub(rf"\b(close[sd]?|fix(e[sd])?|resolve[sd]?)(\s+)#{issue}(?!\d)",
                         f"Refs #{issue}", body, flags=re.IGNORECASE)
        elif refs.search(body):
            return True
        else:
            new = (body.rstrip() + "\n\n" if body.strip() else "") + f"Refs #{issue}"
        if new == body:
            return True
    elif _has_closes(body, issue):
        return True
    else:
        new = (body.rstrip() + "\n\n" if body.strip() else "") + f"Closes #{issue}"
    # REST statt `gh pr edit`: das fragt in gh 2.45 das abgeschaffte `projectCards` ab (#912)
    res = _gh("api", "-X", "PATCH", f"repos/{{owner}}/{{repo}}/pulls/{number}", "-f", f"body={new}")
    if res.returncode != 0:
        _note(f"PR-Text ergänzen fehlgeschlagen: {res.stderr.strip()[:300]}")
        return False
    body = _pr_body(number)
    return body is not None and (_has_closes(body, issue) == schliessen)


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
        reason = "Zweig hinter der Basis"
    elif result == "update-failed":
        reason = "Zweig nicht auf den Stand der Basis zu bringen"
    else:
        print(f"CI={result}")
        if failed:
            print("FAILED_CHECKS=" + ",".join(failed))
        reason = f"CI {result} nach Aktualisierung"
    print("MERGED=no")
    ship_status("failed", f"PR {number}: {reason}")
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


def wait_for_release(notes: "list[str]", timeout_s: int = RELEASE_WAIT_S,
                     interval_s: int = RELEASE_INTERVAL_S, branch: str = "main") -> bool:
    """True, sobald keine der Notizen mehr auf origin/<branch> liegt (#1326).

    `release.yml` fuehrt Notizen zu einer Version zusammen und loescht sie; ihr
    Verschwinden auf dem Hauptstand heisst: veroeffentlicht. False bei Ablauf.
    """
    deadline = time.monotonic() + max(0, timeout_s)
    while True:
        if _git("fetch", "--quiet", "origin", branch).returncode == 0:
            ref = f"refs/remotes/origin/{branch}"
            if _git("rev-parse", "-q", "--verify", ref).returncode == 0 and not any(
                    _git("cat-file", "-e", f"{ref}:{note}").returncode == 0 for note in notes):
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
    ap.add_argument("--base", help="Ziel-Branch (Default: base_branch des Workflows, sonst Default-Branch des Remotes)")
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
    base = _strip_origin(args.base) or _workflow_base() or default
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
    if not args.dry_run:
        stage_dialog()
    ensure_direct_trailer(base or "", dry_run=args.dry_run)  # #789: CI-Spec-Gate im Direkt-Weg
    if _git("status", "--porcelain").stdout.strip():
        _note("Hinweis: uncommittete Aenderungen bleiben lokal (nicht Teil des PR)")
    print(f"BRANCH={branch}")
    if args.dry_run:
        _note(f"dry-run: git push -u origin {branch}; gh pr create --base {base or '?'}; CI abwarten"
              + (f"; gh pr merge --{args.merge}" if args.merge else ""))
        return 0
    ship_status("running", f"Branch {branch} wird gepusht")  # Plan-Schritt Ausliefern
    if not (push(branch, local_branch) if local_branch else push(branch)):
        print("PR=none")
        ship_status("failed", "Push fehlgeschlagen")
        return 3
    if not shutil.which("gh"):
        print("PR=none")
        _note("gh fehlt: gepusht, PR und CI bleiben offen")
        ship_status("running", "gepusht, PR und CI stehen noch aus")
        return 2
    if _gh("auth", "status").returncode != 0:
        print("PR=none")
        _note("gh nicht angemeldet: gepusht, PR und CI bleiben offen")
        ship_status("running", "gepusht, PR und CI stehen noch aus")
        return 2
    pr = find_pr(branch) or create_pr(branch, base, args.title, args.body_file, args.draft)
    if not pr:
        print("PR=none")
        ship_status("failed", "PR konnte nicht angelegt werden")
        return 1
    number = int(pr["number"])
    base = _strip_origin(pr.get("baseRefName")) or base  # #876: echte Basis des PR
    print(f"PR={pr.get('url', '')}")
    issue = _issue_number()  # #906: Schließ-Vermerk sicherstellen, auch ohne --merge
    offen = _deferred_open(_wf_quiet()) if issue else []
    if offen:
        _note(f"{', '.join(offen)} nachgelagert ohne Nachweis: `Refs #{issue}` statt `Closes`")
    closes_ok = bool(issue) and (ensure_closes(number, issue, False) if offen
                                   else ensure_closes(number, issue))
    if args.no_wait:
        print("CI=skipped")
        print("MERGED=skipped")
        ship_status("running", f"PR {number}: CI läuft")
        return 0
    ship_status("running", f"PR {number}: CI läuft")
    state, failed, view = wait_ci(number, args.timeout, args.interval)
    print(f"CI={state}")
    if failed:
        print("FAILED_CHECKS=" + ",".join(failed))
    if state not in {"green", "none"}:
        print("MERGED=no")
        if state == "red":
            ship_status("failed", f"PR {number}: CI rot ({', '.join(failed) or 'Checks'})")
        else:
            ship_status("running", f"PR {number}: CI {state}")
        return 1
    if not args.merge:
        print("MERGED=skipped")
        ship_status("running", f"PR {number} offen, CI grün, noch nicht gemergt")
        return 0
    if str(view.get("mergeable", "")).upper() == "CONFLICTING":
        _note("Merge-Konflikt mit dem Default-Branch: erst aufloesen")
        print("MERGED=no")
        ship_status("failed", f"PR {number}: Merge-Konflikt mit dem Default-Branch")
        return 1
    hindernis = closes_hindernis(number, issue, closes_ok)
    if hindernis:
        _note(f"Schließ-Vermerk `Closes #<N>` nicht belegt ({hindernis}): nicht gemergt")
        print("MERGED=no")
        ship_status("failed", f"PR {number}: Schließ-Vermerk fehlt")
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
        ship_status("done", f"PR {number} gemergt")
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
        start_plugin_refresh(True)
    else:
        ship_status("failed", f"PR {number}: Merge nicht möglich (Schutzregel oder Fehler)")
    return 0 if merged else 1


if __name__ == "__main__":
    sys.exit(main())
