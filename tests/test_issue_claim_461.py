"""Verpflichtende Registrierung je Issue ueber GitHub-Kommentare (Issue #461).

Spec: docs/specs/feat-461-issue-registrierung.md (AC-1 bis AC-15).

Aufbau
------
- `gh` ist die Netzgrenze. Ein Ersatzprogramm (`_FAKE_GH`, Python) liegt in einem
  eigenen PATH-Verzeichnis, haelt den Zustand von GitHub in einer JSON-Datei
  (Issues offen/geschlossen, Kommentare, offene Pull Requests) und protokolliert
  jeden Aufruf als JSON-Zeile (argv, Methode, Endpunkt, Art, Felder).
- `workflow.py` laeuft als Subprozess in temporaeren Projekten (`.git` als
  Verzeichnis, `.claude/config.yaml` mit Abschnitt `issue_claim:`). Mehrere
  Projekte teilen sich denselben Fake-Zustand: so spielen zwei Projekte zwei
  Sitzungen auf verschiedenen Rechnern, die dasselbe Issue sehen.
- Der Titel-Cache (`.claude/issue_titles.json`, `issue_briefs.json`) ist vorbelegt,
  damit der bestehende abgekoppelte Titelabruf (#490) kein `gh` ruft und das
  Protokoll nur die Registrierung zeigt.
- `tests/conftest.py` setzt (nach Umsetzung) `OPENSPEC_ISSUE_CLAIM=0` per autouse;
  die Tests dieser Datei entfernen die Variable gezielt wieder (monkeypatch),
  ausser AC-14, das genau diese Fixture prueft.

Die Tests legen kein Kommentarformat ueber die Spec hinaus fest: Marker
`openspec-claim v1`, Status-Woerter `aktiv`/`freigegeben`/`zurückgezogen`/
`übernommen` (bevorzugt in einer Zeile `Status: <wort>` o. ae., ersatzweise das
einzige vorkommende Status-Wort), Ort, Sitzungsname, Beginn, Phase.
"""

import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
COMMANDS_DIR = REPO_ROOT / "core" / "commands"
SYNC_SKILLS = REPO_ROOT / "scripts" / "sync_skills.py"
CONFTEST = Path(__file__).resolve().parent / "conftest.py"

MARKER = "openspec-claim v1"
STATUS_WORDS = ("aktiv", "freigegeben", "zurückgezogen", "übernommen")
CLOUD_REACH = "Sitzungsliste des Claude-Kontos, Antwort am Issue"
ALPHA = "feat-461-alpha"
BETA = "feat-461-beta"


# --------------------------------------------------------------------------
# Fake-gh
# --------------------------------------------------------------------------

_FAKE_GH = r'''#!{python}
"""Ersatz fuer `gh` (Tests zu #461). Zustand: $FAKE_GH_STATE, Protokoll: $FAKE_GH_LOG.

Unterstuetzte Aufrufformen
--------------------------
gh api <endpunkt> [Optionen]
    Endpunkt mit oder ohne fuehrenden `/`, `{owner}/{repo}` oder beliebiger
    Besitzer/Repo-Name, Query-String wird ignoriert bzw. fuer `state=` gelesen:
      repos/O/R/issues/N/comments        GET listet, POST legt an
      repos/O/R/issues/comments/ID       GET, PATCH (auch POST) bearbeitet, DELETE
      repos/O/R/issues/N                 GET (Status open/closed, Titel)
      repos/O/R/pulls                    GET offene Pull Requests
      search/issues?q=...                GET (items = offene Pull Requests)
    Methode: -X/--method M (auch --method=M); ohne Angabe GET, mit Feldern
    oder --input POST (wie echtes gh).
    Felder: -f/--raw-field k=v, -F/--field k=v (v=@datei liest Datei, @- stdin),
    --input DATEI|- (JSON-Objekt).
    --jq/-q EXPR wird ueber das echte jq ($FAKE_GH_JQ) mit `jq -r` angewandt.
    Ignoriert: --paginate, --slurp, --silent, -i/--include, --verbose,
    -H/--header V, --hostname V, --cache V, -p/--preview V.
gh issue view N [--json felder] [--jq EXPR]   Status OPEN/CLOSED, comments[]
gh issue comment N --body T | --body-file DATEI|-   legt Kommentar an
gh pr list [--state open] [--search S] [--json felder] [--limit N] [--jq EXPR]
gh repo view [--json ...]                      nameWithOwner
gh auth status | gh auth token                 Exit 0

Kommentare tragen REST- und GraphQL-Feldnamen zugleich (id, body, created_at/
createdAt, updated_at/updatedAt, author_association/authorAssociation,
user.login/author.login).

Fehlermodi (Zustandsdatei, Schluessel "mode"; ersatzweise $FAKE_GH_MODE):
  "exit1"  -> stderr + Exit 1
  "sleep"  -> schlaeft "sleep_seconds" (Standard 3) und arbeitet dann normal
  "block"  -> blockiert, bis die Freigabedatei $FAKE_GH_STATE.release existiert
              (Obergrenze 60 s), und arbeitet dann normal (#816)
  "only_kinds": [...] beschraenkt den Fehlermodus auf Aufrufarten
  (z. B. ["edit_comment"]). Jeder Aufruf wird VOR dem Fehlermodus protokolliert.
"""
import fcntl, json, os, re, subprocess, sys, time
from datetime import datetime, timezone

STATE = os.environ["FAKE_GH_STATE"]
LOG = os.environ["FAKE_GH_LOG"]
LOCK = STATE + ".lock"


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def locked(fn):
    with open(LOCK, "a+") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            with open(STATE, encoding="utf-8") as fh:
                st = json.load(fh)
            result, changed = fn(st)
            if changed:
                tmp = STATE + ".tmp"
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(st, fh, ensure_ascii=False, indent=1)
                os.replace(tmp, STATE)
            return result
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)


def log(entry):
    with open(LOCK, "a+") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            with open(LOG, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)


_STDIN = None


def stdin_text():
    global _STDIN
    if _STDIN is None:
        _STDIN = sys.stdin.read()
    return _STDIN


def issue_obj(st, n, upper=False):
    iss = st["issues"].get(str(n), {"state": "open", "title": "Issue %s" % n})
    state = iss.get("state", "open")
    return {"number": int(n), "state": state.upper() if upper else state,
            "title": iss.get("title", ""), "body": iss.get("body", "")}


def comment_out(c):
    out = dict(c)
    out["createdAt"] = c["created_at"]
    out["updatedAt"] = c["updated_at"]
    out["authorAssociation"] = c["author_association"]
    out["author"] = {"login": c["user"]["login"]}
    return out


def pull_out(p, upper=False):
    return {"number": p["number"], "title": p.get("title", ""), "body": p.get("body", ""),
            "state": "OPEN" if upper else "open", "head": {"ref": p.get("headRefName", "")},
            "headRefName": p.get("headRefName", ""), "isDraft": False,
            "pull_request": {}}


def create_comment(st, n, body):
    cid = st["next_id"]
    st["next_id"] = cid + 1
    ts = now()
    c = {"id": cid, "node_id": "IC_%d" % cid, "body": body, "created_at": ts,
         "updated_at": ts, "author_association": st.get("new_author_association", "OWNER"),
         "user": {"login": "owner"}, "issue": str(n)}
    st["comments"].setdefault(str(n), []).append(c)
    return c


def find_comment(st, cid):
    for lst in st["comments"].values():
        for c in lst:
            if str(c["id"]) == str(cid) or c.get("node_id") == str(cid):
                return lst, c
    return None, None


def emit(obj, jq):
    text = json.dumps(obj, ensure_ascii=False)
    if jq:
        jqbin = os.environ.get("FAKE_GH_JQ")
        if not jqbin:
            sys.stderr.write("fake gh: --jq ohne jq\n")
            sys.exit(1)
        res = subprocess.run([jqbin, "-r", jq], input=text, capture_output=True, text=True)
        if res.returncode != 0:
            sys.stderr.write(res.stderr)
            sys.exit(1)
        sys.stdout.write(res.stdout)
    else:
        sys.stdout.write(text + "\n")


VALUE_OPTS = {"-H", "--header", "--hostname", "--cache", "-p", "--preview", "-t",
              "--template", "--repo", "-R", "--limit", "-L", "--state", "-s",
              "--search", "-S", "--base", "-B", "--head", "--label", "-l",
              "--author", "-A", "--assignee", "-a"}


def split_eq(argv):
    out = []
    for a in argv:
        if a.startswith("--") and "=" in a and a.split("=", 1)[0] in (
                "--method", "--jq", "--input", "--raw-field", "--field", "--json",
                "--body", "--body-file", "--repo", "--state", "--search", "--limit",
                "--header", "--hostname", "--cache", "--template", "--preview"):
            k, v = a.split("=", 1)
            out += [k, v]
        else:
            out.append(a)
    return out


def parse(argv):
    o = {"pos": [], "fields": {}, "method": None, "jq": None, "input": None,
         "json": None, "body": None, "body_file": None, "opts": {}}
    i = 0
    while i < len(argv):
        a = argv[i]
        nxt = argv[i + 1] if i + 1 < len(argv) else None
        if a in ("-X", "--method"):
            o["method"] = (nxt or "").upper(); i += 2
        elif a in ("--jq", "-q"):
            o["jq"] = nxt; i += 2
        elif a == "--input":
            o["input"] = nxt; i += 2
        elif a in ("-f", "--raw-field", "-F", "--field"):
            k, _, v = (nxt or "").partition("=")
            if a in ("-F", "--field") and v.startswith("@"):
                src = v[1:]
                v = stdin_text() if src == "-" else open(src, encoding="utf-8").read()
            o["fields"][k] = v; i += 2
        elif a == "--json":
            o["json"] = nxt; i += 2
        elif a in ("--body", "-b"):
            o["body"] = nxt; i += 2
        elif a == "--body-file":
            o["body_file"] = nxt; i += 2
        elif a in VALUE_OPTS:
            o["opts"][a] = nxt; i += 2
        elif a.startswith("-"):
            i += 1
        else:
            o["pos"].append(a); i += 1
    return o


def body_from(o):
    if "body" in o["fields"]:
        return o["fields"]["body"]
    if o["input"] is not None:
        raw = stdin_text() if o["input"] == "-" else open(o["input"], encoding="utf-8").read()
        try:
            data = json.loads(raw)
            return data.get("body") if isinstance(data, dict) else None
        except ValueError:
            return None
    if o["body"] is not None:
        return o["body"]
    if o["body_file"] is not None:
        return stdin_text() if o["body_file"] == "-" else open(o["body_file"], encoding="utf-8").read()
    return None


def classify(argv, o):
    """(kind, details) eines Aufrufs bestimmen, ohne Zustand zu aendern."""
    if not argv:
        return "unknown", {}
    if argv[0] == "api":
        ep = (o["pos"][1] if len(o["pos"]) > 1 else "").lstrip("/")
        path, _, query = ep.partition("?")
        has_payload = bool(o["fields"]) or o["input"] is not None
        method = o["method"] or ("POST" if has_payload else "GET")
        m = re.fullmatch(r"repos/[^/]+/[^/]+/issues/(\d+)/comments", path)
        if m:
            kind = "create_comment" if method == "POST" else "list_comments"
            return kind, {"issue": m.group(1), "method": method}
        m = re.fullmatch(r"repos/[^/]+/[^/]+/issues/comments/(\d+)", path)
        if m:
            kind = {"PATCH": "edit_comment", "POST": "edit_comment",
                    "DELETE": "delete_comment"}.get(method, "get_comment")
            return kind, {"comment_id": m.group(1), "method": method}
        m = re.fullmatch(r"repos/[^/]+/[^/]+/issues/(\d+)", path)
        if m:
            return "get_issue", {"issue": m.group(1), "method": method}
        if re.fullmatch(r"repos/[^/]+/[^/]+/pulls", path):
            return "list_pulls", {"method": method, "query": query}
        if path == "search/issues":
            return "search", {"method": method, "query": query}
        return "unknown", {"endpoint": ep, "method": method}
    if argv[0] == "issue" and len(o["pos"]) > 1 and o["pos"][1] == "view":
        return "issue_view", {"issue": o["pos"][2] if len(o["pos"]) > 2 else ""}
    if argv[0] == "issue" and len(o["pos"]) > 1 and o["pos"][1] == "comment":
        return "create_comment", {"issue": o["pos"][2] if len(o["pos"]) > 2 else "",
                                  "method": "POST"}
    if argv[0] == "pr" and len(o["pos"]) > 1 and o["pos"][1] == "list":
        return "pr_list", {}
    if argv[0] == "repo" and len(o["pos"]) > 1 and o["pos"][1] == "view":
        return "repo_view", {}
    if argv[0] == "auth":
        return "auth", {}
    return "unknown", {}


def main():
    argv = split_eq(sys.argv[1:])
    o = parse(argv)
    kind, det = classify(argv, o)
    body = body_from(o) if kind in ("create_comment", "edit_comment") else None
    entry = {"t": time.time(), "argv": sys.argv[1:], "kind": kind, "body": body}
    entry.update(det)
    log(entry)

    st0 = locked(lambda st: (st, False))
    mode = st0.get("mode") or os.environ.get("FAKE_GH_MODE")
    only = st0.get("only_kinds")
    if mode and (not only or kind in only):
        if mode == "exit1":
            sys.stderr.write("gh: HTTP 502 Bad Gateway (Fake)\n")
            sys.exit(1)
        if mode == "sleep":
            time.sleep(float(st0.get("sleep_seconds", 3)))
        if mode == "block":
            end = time.monotonic() + 60
            while not os.path.exists(STATE + ".release") and time.monotonic() < end:
                time.sleep(0.05)

    jq = o["jq"]
    if kind == "list_comments":
        cs = locked(lambda st: ([comment_out(c) for c in st["comments"].get(det["issue"], [])], False))
        return emit(cs, jq)
    if kind == "create_comment":
        if not body:
            sys.stderr.write("gh: body fehlt (Fake)\n"); sys.exit(1)
        c = locked(lambda st: (create_comment(st, det["issue"], body), True))
        if argv[0] == "issue":
            sys.stdout.write("https://github.invalid/issue#comment-%s\n" % c["id"])
            return
        return emit(comment_out(c), jq)
    if kind in ("edit_comment", "get_comment", "delete_comment"):
        def op(st):
            lst, c = find_comment(st, det["comment_id"])
            if c is None:
                return None, False
            if kind == "edit_comment":
                if body is not None:
                    c["body"] = body
                c["updated_at"] = now()
                return comment_out(c), True
            if kind == "delete_comment":
                lst.remove(c)
                return {}, True
            return comment_out(c), False
        res = locked(op)
        if res is None:
            sys.stderr.write("gh: HTTP 404 Not Found (Fake)\n"); sys.exit(1)
        return emit(res, jq)
    if kind == "get_issue":
        return emit(locked(lambda st: (issue_obj(st, det["issue"]), False)), jq)
    if kind == "list_pulls":
        return emit(locked(lambda st: ([pull_out(p) for p in st["pulls"]], False)), jq)
    if kind == "search":
        items = locked(lambda st: ([pull_out(p) for p in st["pulls"]], False))
        return emit({"total_count": len(items), "items": items}, jq)
    if kind == "issue_view":
        def op(st):
            obj = issue_obj(st, det["issue"], upper=True)
            obj["comments"] = [comment_out(c) for c in st["comments"].get(det["issue"], [])]
            return obj, False
        obj = locked(op)
        if o["json"] is None and not jq:
            sys.stdout.write("%s\t%s\n" % (obj["title"], obj["state"]))
            return
        return emit(obj, jq)
    if kind == "pr_list":
        items = locked(lambda st: ([pull_out(p, upper=True) for p in st["pulls"]], False))
        if o["json"] is None and not jq:
            for p in items:
                sys.stdout.write("%d\t%s\t%s\tOPEN\n" % (p["number"], p["title"], p["headRefName"]))
            return
        return emit(items, jq)
    if kind == "repo_view":
        return emit({"nameWithOwner": "owner/repo", "name": "repo",
                     "owner": {"login": "owner"}}, jq)
    if kind == "auth":
        if len(argv) > 1 and argv[1] == "token":
            sys.stdout.write("gho_fake_token_nicht_echt\n")
        return
    sys.stderr.write("fake gh: unbekannter Aufruf: %r\n" % (sys.argv[1:],))
    sys.exit(1)


main()
'''


class GhWorld:
    """Gemeinsamer Fake-GitHub-Zustand plus Hilfen fuer Temp-Projekte."""

    def __init__(self, root: Path):
        self.root = root
        self.state_file = root / "gh-state.json"
        self.log_file = root / "gh-calls.jsonl"
        self.save({"issues": {"461": {"state": "open", "title": "Registrierung"}},
                   "comments": {}, "pulls": [], "next_id": 5001, "mode": None,
                   "only_kinds": None, "sleep_seconds": 3})
        self.log_file.write_text("")
        self.bin_gh = self._bin_dir(with_gh=True)
        self.bin_nogh = self._bin_dir(with_gh=False)

    # --- Zustand -----------------------------------------------------------
    def load(self) -> dict:
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    def save(self, data: dict) -> None:
        self.state_file.write_text(json.dumps(data, ensure_ascii=False, indent=1),
                                   encoding="utf-8")

    def update(self, **fields) -> None:
        data = self.load()
        data.update(fields)
        self.save(data)

    def comments(self, issue="461") -> list:
        return self.load()["comments"].get(str(issue), [])

    def claims(self, issue="461") -> list:
        return [c for c in self.comments(issue) if MARKER in (c.get("body") or "")]

    def claim_of(self, name: str, issue="461") -> "dict | None":
        pat = re.compile(rf"(?<![\w-]){re.escape(name)}(?![\w-])")
        hits = [c for c in self.claims(issue) if pat.search(c["body"])]
        assert len(hits) <= 1, f"mehr als ein Eintrag fuer {name}: {hits}"
        return hits[0] if hits else None

    def calls(self) -> list:
        out = []
        for line in self.log_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line))
        return out

    def creates(self, issue="461") -> list:
        return [c for c in self.calls()
                if c["kind"] == "create_comment" and str(c.get("issue")) == str(issue)]

    def edits(self) -> list:
        return [c for c in self.calls() if c["kind"] == "edit_comment"]

    # --- Umgebung ----------------------------------------------------------
    def _bin_dir(self, with_gh: bool) -> Path:
        bindir = self.root / ("bin-gh" if with_gh else "bin-nogh")
        bindir.mkdir()
        for tool, target in (("python3", sys.executable), ("git", shutil.which("git"))):
            if target:
                (bindir / tool).symlink_to(target)
        if with_gh:
            gh = bindir / "gh"
            gh.write_text(_FAKE_GH.replace("{python}", sys.executable, 1))
            gh.chmod(0o755)
        return bindir

    def project(self, name: str, label: "str | None" = "iMac", enabled: bool = True,
                timeout: float = 15) -> Path:
        proj = self.root / name
        (proj / ".git").mkdir(parents=True)
        wf = proj / ".claude" / "workflows"
        (wf / "_log").mkdir(parents=True)
        (wf / "_archive").mkdir()
        (proj / "_home").mkdir()
        cfg = ["issue_claim:", f"  enabled: {'true' if enabled else 'false'}",
               f"  timeout_seconds: {timeout}"]
        if label is not None:
            cfg.append(f'  location_label: "{label}"')
        (proj / ".claude" / "config.yaml").write_text("\n".join(cfg) + "\n")
        issues = [str(n) for n in range(461, 470)]
        (proj / ".claude" / "issue_titles.json").write_text(
            json.dumps({n: f"Titel {n}" for n in issues}))
        (proj / ".claude" / "issue_briefs.json").write_text(json.dumps(
            {n: {"title": f"Titel {n}", "problem": "p", "goal": "g", "source": "manual",
                 "at": "2026-11-24T08:00:00"} for n in issues}))
        return proj

    def env(self, proj: Path, with_gh: bool = True, **extra) -> dict:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("OPENSPEC_", "HERDR_", "STUB_", "FAKE_GH_"))
               and k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID",
                             "CLAUDE_PLUGIN_ROOT", "CLAUDE_CODE_REMOTE",
                             "GH_TOKEN", "GITHUB_TOKEN")}
        env["CLAUDE_PROJECT_DIR"] = str(proj)
        env["HOME"] = str(proj / "_home")
        env["PATH"] = str(self.bin_gh if with_gh else self.bin_nogh)
        env["FAKE_GH_STATE"] = str(self.state_file)
        env["FAKE_GH_LOG"] = str(self.log_file)
        jq = shutil.which("jq")
        if jq:
            env["FAKE_GH_JQ"] = jq
        env.update({k: str(v) for k, v in extra.items()})
        return env

    def run(self, proj: Path, *args, with_gh: bool = True, timeout: float = 60,
            **extra) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(WORKFLOW_PY), *args],
                              capture_output=True, text=True, cwd=str(proj),
                              env=self.env(proj, with_gh=with_gh, **extra),
                              timeout=timeout)


@pytest.fixture
def world(tmp_path, monkeypatch):
    # Nach Umsetzung setzt conftest OPENSPEC_ISSUE_CLAIM=0; hier gezielt zurueck.
    monkeypatch.delenv("OPENSPEC_ISSUE_CLAIM", raising=False)
    return GhWorld(tmp_path)


# --------------------------------------------------------------------------
# Hilfen
# --------------------------------------------------------------------------

def _out(res: subprocess.CompletedProcess) -> str:
    return (res.stdout or "") + "\n" + (res.stderr or "")


def _ok(res: subprocess.CompletedProcess, what: str) -> None:
    assert res.returncode == 0, f"{what}: Exit {res.returncode}\n{_out(res)}"


def _wf_file(proj: Path, name: str) -> Path:
    return proj / ".claude" / "workflows" / f"{name}.json"


def _wf_state(proj: Path, name: str) -> dict:
    return json.loads(_wf_file(proj, name).read_text())


def _claim_state(proj: Path, name: str) -> dict:
    claim = _wf_state(proj, name).get("issue_claim")
    assert isinstance(claim, dict), f"issue_claim fehlt im Workflow-State von {name}: {claim!r}"
    return claim


def _claim_id(claim: dict):
    for key in ("comment_id", "id"):
        if claim.get(key) not in (None, ""):
            return str(claim[key])
    return None


def _status(body: str) -> "str | None":
    """Status aus dem maschinenlesbaren Block, ersatzweise einziges Status-Wort."""
    words = "|".join(STATUS_WORDS)
    m = re.search(rf"(?i)status\W{{0,6}}?[:=|]\s*[*`\"']*\s*({words})", body)
    if m:
        return m.group(1).lower()
    found = [w for w in STATUS_WORDS if re.search(rf"(?i)(?<!\w){w}(?!\w)", body)]
    return found[0] if len(found) == 1 else None


def _wait(pred, timeout: float = 6.0, step: float = 0.1):
    end = time.monotonic() + timeout
    value = pred()
    while not value and time.monotonic() < end:
        time.sleep(step)
        value = pred()
    return value


def _start_registered(world: GhWorld, proj: Path, name: str, issue="461") -> dict:
    """`start` und Vorbedingung: genau ein aktiver Eintrag dieser Sitzung am Issue."""
    res = world.run(proj, "start", name)
    _ok(res, f"start {name}")
    claim = world.claim_of(name, issue)
    assert claim is not None, (
        f"start {name} hat keinen Eintrag am Issue #{issue} angelegt.\n"
        f"gh-Aufrufe: {world.calls()}\nAusgabe:\n{_out(res)}")
    assert _status(claim["body"]) == "aktiv", f"Eintrag nicht aktiv: {claim['body']!r}"
    return claim


def _age_updates(world: GhWorld, issue="461", hours: float = 13) -> None:
    """#1503: ungepruefte Inhaber (Erreichbar: Terminal) gelten erst nach 12 h ohne
    Aktualisierung als uebernehmbar; Eintraege entsprechend zurueckdatieren."""
    data = world.load()
    for c in data["comments"].get(str(issue), []):
        c["updated_at"] = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime(
            "%Y-%m-%dT%H:%M:%SZ")
    world.save(data)


def _date_forms(iso_ts: str) -> list:
    ts = datetime.strptime(iso_ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    local = ts.astimezone()
    forms = {ts.strftime("%Y-%m-%d"), ts.strftime("%d.%m.%Y"), ts.strftime("%d.%m."),
             ts.strftime("%H:%M"), local.strftime("%H:%M"), local.strftime("%d.%m.")}
    forms.add(f"{ts.day}.{ts.month}.")
    return sorted(forms)


# --------------------------------------------------------------------------
# AC-1
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# AC-2
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# AC-3
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# AC-4
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# AC-5
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# AC-6
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# AC-7
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# AC-8
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# AC-9
# --------------------------------------------------------------------------

def _make_completable(proj: Path, name: str) -> None:
    """Workflow-State so setzen, dass `complete` durchlaeuft (Muster test_auftrag_551)."""
    spec = proj / "docs" / "specs" / "x.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text("## Architektur-Entscheidung (ADR)\n\n- **ADR-Nr.:** keine\n")
    data = _wf_state(proj, name)
    data.update({"workflow_type": "feature-fast", "spec_file": "docs/specs/x.md",
                 "spec_approved": True, "current_phase": "phase8_complete",
                 "context_file": "docs/context/x.md", "affected_files": [],
                 "test_artifacts": [], "adversary_verdict": None})
    _wf_file(proj, name).write_text(json.dumps(data))
    (proj / ".claude" / "workflows" / "_log" / f"20261124100000_{name}.yaml").write_text(
        "outcome: success\n")


# --------------------------------------------------------------------------
# AC-10
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# AC-11
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# AC-12
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# AC-13
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# AC-14
# --------------------------------------------------------------------------

def test_conftest_setzt_kill_switch_automatisch():
    """AC-14: die conftest-Autouse-Fixture setzt OPENSPEC_ISSUE_CLAIM=0.

    Bewusst ohne `world`-Fixture: hier darf nichts die Variable zuruecksetzen.
    """
    assert os.environ.get("OPENSPEC_ISSUE_CLAIM") == "0", \
        "tests/conftest.py setzt OPENSPEC_ISSUE_CLAIM=0 nicht per autouse"
    assert "OPENSPEC_ISSUE_CLAIM" in CONFTEST.read_text(encoding="utf-8")


# --------------------------------------------------------------------------
# AC-15
# --------------------------------------------------------------------------

def test_befehlstexte_nennen_uebernehmen_skills_ohne_drift():
    """AC-15: 00-intake, 80-workflow nennen das Flag `--uebernehmen`;
    `sync_skills.py --check` ohne Drift (Schnittstelle statt Prosa, #827)."""
    for fname in ("00-intake.md", "80-workflow.md"):
        text = (COMMANDS_DIR / fname).read_text(encoding="utf-8")
        assert "--uebernehmen" in text, f"{fname} nennt --uebernehmen nicht"
    res = subprocess.run([sys.executable, str(SYNC_SKILLS), "--check"], capture_output=True,
                         text=True, cwd=str(REPO_ROOT), timeout=60)
    assert res.returncode == 0, f"Skills-Drift:\n{res.stdout}\n{res.stderr}"


# --------------------------------------------------------------------------
# Regressionen aus dem Adversary-Lauf (F001-F004)
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# #1184: Abschluss ohne Auslieferung gibt die Belegung frei
# --------------------------------------------------------------------------

