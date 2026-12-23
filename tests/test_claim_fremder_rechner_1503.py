"""Keine Uebernahme von Tickets, die eine Sitzung auf einem anderen Rechner haelt (#1503).

Spec: docs/specs/fast/fix-1503-claim-fremder-rechner.md (AC-1 bis AC-5, Test Plan 1-8,
Klarstellungen vom 2026-12-23).

Aufbau
------
- Netzgrenzen sind `gh`, `hc` und `ssh`. Alle drei liegen als Ersatzprogramme in einem
  eigenen PATH-Verzeichnis (kein echtes `ssh`, kein echtes `hc`, kein echtes `gh`):
  `gh` ist das Fake aus tests/test_issue_claim_461.py (`GhWorld`), `hc` und `ssh`
  lesen ihren Zustand aus einer JSON-Datei (`FAKE_NET_STATE`) und protokollieren jeden
  Aufruf (`FAKE_NET_LOG`).
- `ssh -G <alias>` liefert fuer bekannte Aliase einen anderen `hostname`, fuer
  unbekannte den Alias selbst (so verhaelt sich echtes `ssh`). `ssh <alias> … hc ls
  --json` liefert die Terminals dieses Rechners oder scheitert (Exit 255), wenn der
  Rechner als `down` markiert ist.
- `claim_inhaber.terminals()` und `issue_claim.register()` laufen in einem
  Kind-Prozess (frische Config, frischer PATH); `claim_inhaber.lage()` ist eine reine
  Funktion und laeuft im Testprozess.
- Alle Namen, Rechner und Sitzungen sind erfunden.
"""

import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from test_issue_claim_461 import GhWorld, _out, _status, _wf_file  # noqa: E402

REPO_ROOT = TESTS_DIR.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
COMMANDS_DIR = REPO_ROOT / "core" / "commands"
SYNC_SKILLS = REPO_ROOT / "scripts" / "sync_skills.py"
CHANGES_FILE = REPO_ROOT / "changes" / "1503-claim-fremder-rechner.md"

CLOUD_REACH = "Sitzungsliste des Claude-Kontos, Antwort am Issue"
OWN_TERM = "t92"
FOREIGN_TERM = "t162"
FOREIGN_SESSION = "fix-1490-erstsitzung"
OWN_SESSION = "fix-1490-zweitsitzung"
_TS_FMT = "%Y-%m-%dT%H:%M:%SZ"
# Das Angebot aus dem bisherigen Konflikttext (`workflow.py start <name> --uebernehmen`)
_OFFER_RE = re.compile(r"workflow\.py\s+(start|claim nachholen)\s+\S+\s+--uebernehmen")


# --------------------------------------------------------------------------
# Fake-hc und Fake-ssh
# --------------------------------------------------------------------------

_FAKE_HC = r'''#!{python}
"""Ersatz fuer das lokale `hc` (#1503). Zustand: $FAKE_NET_STATE["local"]."""
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_NET_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"prog": "hc", "argv": args}) + "\n")
with open(os.environ["FAKE_NET_STATE"], encoding="utf-8") as fh:
    st = json.load(fh)
loc = st.get("local") or {}
terms = loc.get("terminals") or []
if args[:1] in (["ls"], ["get"]) and loc.get("fail"):
    sys.stderr.write("hc: keine Verbindung zur App (Fake)\n")
    sys.exit(1)
if args[:1] == ["ls"]:
    sys.stdout.write(json.dumps({"terminals": terms}) + "\n")
    sys.exit(0)
if args[:1] == ["get"] and len(args) > 1:
    for t in terms:
        if args[1] in (t.get("address"), t.get("id")):
            sys.stdout.write(json.dumps(t) + "\n")
            sys.exit(0)
    sys.stderr.write(json.dumps({"error": {"kind": "not_found"}}) + "\n")
    sys.exit(3)
if args[:2] == ["machine", "ls"]:
    sys.stdout.write(json.dumps({"machines": []}) + "\n")
    sys.exit(0)
sys.exit(0)
'''

_FAKE_SSH = r'''#!{python}
"""Ersatz fuer `ssh` (#1503). Zustand: $FAKE_NET_STATE["remote"] = {alias: {...}}."""
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_NET_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"prog": "ssh", "argv": args}) + "\n")
with open(os.environ["FAKE_NET_STATE"], encoding="utf-8") as fh:
    st = json.load(fh)
hosts = st.get("remote") or {}
WITH_VALUE = {"-o", "-i", "-p", "-l", "-F", "-J", "-E", "-c", "-m", "-b", "-D", "-L",
              "-R", "-W", "-S", "-O", "-Q", "-w", "-e", "-B", "-I"}
show_cfg, pos, i = False, [], 0
while i < len(args):
    a = args[i]
    if a == "-G":
        show_cfg = True; i += 1
    elif a in WITH_VALUE:
        i += 2
    elif a.startswith("-"):
        i += 1
    else:
        pos = args[i:]; break
alias = pos[0] if pos else ""
cmd = " ".join(pos[1:])
if show_cfg:
    hostname = (alias + ".rechner.invalid") if alias in hosts else alias
    sys.stdout.write("host %s\nhostname %s\nuser tester\nport 22\n" % (alias, hostname))
    sys.exit(0)
h = hosts.get(alias)
if h is None:
    sys.stderr.write("ssh: Could not resolve hostname %s (Fake)\n" % alias)
    sys.exit(255)
if h.get("down"):
    sys.stderr.write("ssh: connect to host %s port 22: Operation timed out (Fake)\n" % alias)
    sys.exit(255)
terms = h.get("terminals") or []
words = cmd.split()
if "ls" in words:
    sys.stdout.write(json.dumps({"terminals": terms}) + "\n")
    sys.exit(0)
if "get" in words:
    k = words.index("get")
    target = words[k + 1] if k + 1 < len(words) else ""
    for t in terms:
        if target in (t.get("address"), t.get("id")):
            sys.stdout.write(json.dumps(t) + "\n")
            sys.exit(0)
    sys.stderr.write(json.dumps({"error": {"kind": "not_found"}}) + "\n")
    sys.exit(3)
sys.exit(0)
'''


def _term(tid: str, state: str = "live", cwd: str = "~/projekte/beispiel",
          labels: "dict | None" = None) -> dict:
    """Terminal wie in `hc ls --json`; `ended` steht in `state` und `status`."""
    status = "ended" if state == "ended" else "idle"
    return {"address": tid, "id": tid, "name": f"Sitzung {tid}", "agent": "claude",
            "cwd": cwd, "state": state, "status": status, "labels": dict(labels or {})}


class Net:
    """Zustand von lokalem `hc` und `ssh`-Rechnern fuer eine GhWorld."""

    def __init__(self, world: GhWorld):
        self.world = world
        self.state_file = world.root / "net-state.json"
        self.log_file = world.root / "net-calls.jsonl"
        self.log_file.write_text("")
        self.set(local=[], remote={})
        for name, src in (("hc", _FAKE_HC), ("ssh", _FAKE_SSH)):
            exe = world.bin_gh / name
            exe.write_text(src.replace("{python}", sys.executable, 1))
            exe.chmod(0o755)

    def set(self, local=None, remote=None, local_fail: bool = False) -> None:
        """`local`: Terminals des eigenen Rechners; `remote`: {alias: {"down": bool,
        "terminals": [...]}}."""
        self.state_file.write_text(json.dumps(
            {"local": {"fail": local_fail, "terminals": list(local or [])},
             "remote": dict(remote or {})}, ensure_ascii=False, indent=1))

    def calls(self) -> list:
        return [json.loads(l) for l in self.log_file.read_text().splitlines() if l.strip()]

    def env(self) -> dict:
        return {"FAKE_NET_STATE": str(self.state_file), "FAKE_NET_LOG": str(self.log_file)}


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENSPEC_ISSUE_CLAIM", raising=False)
    w = GhWorld(tmp_path)
    data = w.load()
    data["issues"].update({"1490": {"state": "open", "title": "Beispiel A"},
                           "1491": {"state": "open", "title": "Beispiel B"}})
    w.save(data)
    return w


@pytest.fixture
def net(world):
    return Net(world)


def _project(world: GhWorld, name: str = "beispiel", rechner=("fern",), label: str = "iMac",
             enabled: bool = True) -> Path:
    """Projekt wie in #461, Config mit `issue_claim.rechner`, Titel-Cache fuer 1490/1491."""
    proj = world.project(name, label=label, enabled=enabled)
    cfg = ["issue_claim:", f"  enabled: {'true' if enabled else 'false'}",
           "  timeout_seconds: 15", f'  location_label: "{label}"', "  rechner:"]
    cfg += [f"    - {r}" for r in rechner]
    (proj / ".claude" / "config.yaml").write_text("\n".join(cfg) + "\n")
    issues = ["1490", "1491"]
    (proj / ".claude" / "issue_titles.json").write_text(
        json.dumps({n: f"Titel {n}" for n in issues}))
    (proj / ".claude" / "issue_briefs.json").write_text(json.dumps(
        {n: {"title": f"Titel {n}", "problem": "p", "goal": "g", "source": "manual",
             "at": "2026-12-23T08:00:00"} for n in issues}))
    return proj


def _ic():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import issue_claim  # noqa: PLC0415
    return issue_claim


def _ci():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import claim_inhaber  # noqa: PLC0415
    return claim_inhaber


def _seed_foreign(world: GhWorld, issue: str = "1490", reach: str = f"Herdr-App {FOREIGN_TERM}",
                  minutes_ago: float = 5, session: str = FOREIGN_SESSION,
                  place: str = "Fernrechner") -> dict:
    """Fremden aktiven Eintrag (OWNER) am Issue anlegen; erstellt und zuletzt
    aktualisiert vor `minutes_ago` Minuten."""
    ic = _ic()
    ts = (datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)).strftime(_TS_FMT)
    body = ic.build_comment({"token": f"fremd{issue}", "status": "aktiv", "session": session,
                             "place": place, "reach": reach,
                             "began": ts.replace("T", " ")[:16] + " UTC",
                             "phase": "phase6_implement"})
    data = world.load()
    cid = data["next_id"]
    data["next_id"] = cid + 1
    c = {"id": cid, "node_id": f"IC_{cid}", "body": body, "created_at": ts, "updated_at": ts,
         "author_association": "OWNER", "user": {"login": "owner"}, "issue": issue}
    data["comments"].setdefault(issue, []).append(c)
    world.save(data)
    return c


def _comment(world: GhWorld, cid, issue: str = "1490") -> dict:
    hits = [c for c in world.comments(issue) if str(c["id"]) == str(cid)]
    assert len(hits) == 1, world.comments(issue)
    return hits[0]


def _taken_edits(world: GhWorld, cid) -> list:
    return [e for e in world.edits() if str(e.get("comment_id")) == str(cid)
            and "übernommen" in (e.get("body") or "")]


def _run_py(world: GhWorld, net: Net, proj: Path, code: str, *args: str) -> subprocess.CompletedProcess:
    env = world.env(proj, HC_TERMINAL_ID=OWN_TERM, **net.env())
    return subprocess.run([sys.executable, "-c", code, str(HOOKS_DIR), *args],
                          capture_output=True, text=True, cwd=str(proj), env=env, timeout=60)


def _run_wf(world: GhWorld, net: Net, proj: Path, *args: str, **extra) -> subprocess.CompletedProcess:
    return world.run(proj, *args, HC_TERMINAL_ID=OWN_TERM, **net.env(), **extra)


def _last_json(res: subprocess.CompletedProcess):
    lines = [l for l in (res.stdout or "").splitlines() if l.strip()]
    assert res.returncode == 0 and lines, f"Exit {res.returncode}\n{_out(res)}"
    return json.loads(lines[-1])


def _ids(terms) -> set:
    out = set()
    for t in terms or []:
        if isinstance(t, dict):
            for key in ("address", "id"):
                if t.get(key):
                    out.add(str(t[key]).rsplit("/", 1)[-1])
    return out


def _entry(reach: str = f"Herdr-App {FOREIGN_TERM}", minutes_ago: float = 5) -> dict:
    """Fremder aktiver Eintrag wie aus `issue_claim.read_claims`."""
    ts = (datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)).strftime(_TS_FMT)
    return {"id": 7001, "created_at": ts, "updated_at": ts, "association": "OWNER",
            "fields": {"token": "fremd", "status": "aktiv", "session": FOREIGN_SESSION,
                       "place": "Fernrechner", "reach": reach, "began": "2026-12-23 08:15 UTC",
                       "phase": "phase6_implement"}}


def _remote_term(tid: str, state: str = "live") -> dict:
    t = _term(tid, state)
    t["rechner"] = "fern"
    return t


# --------------------------------------------------------------------------
# Test Plan 1: lage()
# --------------------------------------------------------------------------

def test_lage_lebt_unklar_tot_ungeprueft_eigen(monkeypatch):
    """AC-2: Beurteilung eines fremden aktiven Eintrags."""
    ci = _ci()
    monkeypatch.setenv("HC_TERMINAL_ID", OWN_TERM)
    local = [_term(OWN_TERM)]
    e = _entry()

    assert ci.lage(e, local + [_remote_term(FOREIGN_TERM)], []) == "lebt", \
        "t162 laeuft nur auf dem entfernten Rechner -> lebt"
    assert ci.lage(e, local, ["fern"]) == "unklar", \
        "entfernter Rechner unerreichbar, t162 lokal nicht da -> unklar"
    assert ci.lage(e, local, []) == "tot", "alle erreichbar, t162 nirgends -> tot"
    assert ci.lage(e, local + [_remote_term(FOREIGN_TERM, state="ended")], []) == "tot", \
        "Status ended -> tot"
    assert ci.lage(e, local + [_remote_term(FOREIGN_TERM)], ["anderer"]) == "lebt", \
        "laeuft irgendwo -> lebt, auch wenn ein anderer Rechner fehlt"

    for reach in (CLOUD_REACH, "Terminal", "herdr", "", None):
        cloud = _entry(reach=reach)
        assert ci.lage(cloud, local, []) == "ungeprueft", f"Erreichbar {reach!r} -> ungeprueft"

    monkeypatch.setenv("HC_TERMINAL_ID", FOREIGN_TERM)
    assert ci.lage(e, [_term(FOREIGN_TERM)], []) == "eigen", "eigene ID -> eigen"


# --------------------------------------------------------------------------
# Test Plan 2: terminals()
# --------------------------------------------------------------------------

_TERMINALS_CODE = (
    "import json, sys; sys.path.insert(0, sys.argv[1]); import claim_inhaber; "
    "liste, weg = claim_inhaber.terminals(); "
    "print(json.dumps({'liste': list(liste), 'weg': sorted(weg)}, default=str))")


def test_terminals_ueberspringt_unbekannten_alias_und_meldet_unerreichbare(world, net):
    """AC-1: lokal + je ssh-Alias; unbekannter Alias uebersprungen (nicht unerreichbar),
    ssh-Fehler -> Rechner in `unerreichbar`."""
    proj = _project(world, rechner=("fern", "unbekannt", "kaputt"))
    net.set(local=[_term(OWN_TERM), _term("t5")],
            remote={"fern": {"terminals": [_term(FOREIGN_TERM)]},
                    "kaputt": {"down": True, "terminals": [_term("t777")]}})
    data = _last_json(_run_py(world, net, proj, _TERMINALS_CODE))

    ids = _ids(data["liste"])
    assert {OWN_TERM, "t5", FOREIGN_TERM} <= ids, f"Terminals fehlen: {data}"
    assert "t777" not in ids, data
    weg = [str(w) for w in data["weg"]]
    assert "kaputt" in weg, f"ssh-Fehler muss als unerreichbar zaehlen: {data}"
    assert "unbekannt" not in weg, f"unbekannter Alias zaehlt nicht als unerreichbar: {data}"
    assert "fern" not in weg, data

    ls_unbekannt = [c for c in net.calls() if c["prog"] == "ssh" and "unbekannt" in c["argv"]
                    and "-G" not in c["argv"]]
    assert ls_unbekannt == [], f"unbekannter Alias darf nicht abgefragt werden: {ls_unbekannt}"
    fern_ls = [c for c in net.calls() if c["prog"] == "ssh" and "fern" in c["argv"]
               and any("hc ls --json" in a for a in c["argv"])]
    assert fern_ls, f"`ssh fern ~/.local/bin/hc ls --json` fehlt: {net.calls()}"


# --------------------------------------------------------------------------
# Test Plan 3: register(take_over=True)
# --------------------------------------------------------------------------

_REGISTER_CODE = (
    "import json, sys; sys.path.insert(0, sys.argv[1]); import issue_claim; "
    "r = issue_claim.register(sys.argv[2], sys.argv[3], 'phase1_context', take_over=True); "
    "print(json.dumps({'result': r.get('result'), 'error': r.get('error')}, default=str))")


@pytest.mark.parametrize("fall", ["lebt", "unklar"])
def test_register_uebernimmt_lebenden_oder_unklaren_inhaber_nicht(world, net, fall):
    """AC-3: Inhaber lebt auf entferntem Rechner bzw. Rechner unerreichbar ->
    `conflict`, kein PATCH auf `übernommen`, fremder Eintrag bleibt aktiv."""
    proj = _project(world)
    foreign = _seed_foreign(world)
    remote = ({"fern": {"terminals": [_term(FOREIGN_TERM)]}} if fall == "lebt"
              else {"fern": {"down": True}})
    net.set(local=[_term(OWN_TERM)], remote=remote)

    data = _last_json(_run_py(world, net, proj, _REGISTER_CODE, "1490", OWN_SESSION))
    assert data["result"] == "conflict", f"{fall}: Ergebnis {data}"
    assert _taken_edits(world, foreign["id"]) == [], f"{fall}: PATCH auf übernommen: {world.edits()}"
    assert _status(_comment(world, foreign["id"])["body"]) == "aktiv"
    own = world.claim_of(OWN_SESSION, "1490")
    assert own is not None and _status(own["body"]) == "zurückgezogen", world.comments("1490")


def test_register_uebernimmt_toten_inhaber_wie_bisher(world, net):
    """AC-3: Inhaber `tot` (alle Rechner erreichbar, t162 nirgends) -> Uebernahme."""
    proj = _project(world)
    foreign = _seed_foreign(world)
    net.set(local=[_term(OWN_TERM)], remote={"fern": {"terminals": [_term("t300")]}})

    data = _last_json(_run_py(world, net, proj, _REGISTER_CODE, "1490", OWN_SESSION))
    assert data["result"] == "ok", data
    assert _status(_comment(world, foreign["id"])["body"]) == "übernommen"
    own = world.claim_of(OWN_SESSION, "1490")
    assert own is not None and _status(own["body"]) == "aktiv"


# --------------------------------------------------------------------------
# Test Plan 4: workflow.py start --uebernehmen
# --------------------------------------------------------------------------

def test_start_uebernehmen_gegen_lebenden_entfernten_inhaber(world, net):
    """AC-3: Exit 1, Meldung nennt t162, kein Workflow-File, kein erneutes Angebot."""
    proj = _project(world)
    foreign = _seed_foreign(world)
    net.set(local=[_term(OWN_TERM)], remote={"fern": {"terminals": [_term(FOREIGN_TERM)]}})

    res = _run_wf(world, net, proj, "start", OWN_SESSION, "--uebernehmen")
    out = _out(res)
    assert res.returncode == 1, f"Exit 1 erwartet:\n{out}"
    assert not _wf_file(proj, OWN_SESSION).exists(), "kein Workflow bei lebendem Inhaber"
    assert FOREIGN_TERM in out, f"Meldung nennt die laufende Sitzung nicht:\n{out}"
    assert not _OFFER_RE.search(out), f"--uebernehmen darf nicht erneut angeboten werden:\n{out}"
    assert _status(_comment(world, foreign["id"])["body"]) == "aktiv"
    assert _taken_edits(world, foreign["id"]) == []
    own = world.claim_of(OWN_SESSION, "1490")
    assert own is not None and _status(own["body"]) == "zurückgezogen"


def test_start_uebernehmen_bei_unerreichbarem_rechner_nennt_ihn(world, net):
    """AC-3: `unklar` -> Abbruch, Meldung nennt den nicht erreichbaren Rechner."""
    proj = _project(world)
    foreign = _seed_foreign(world)
    net.set(local=[_term(OWN_TERM)], remote={"fern": {"down": True}})

    res = _run_wf(world, net, proj, "start", OWN_SESSION, "--uebernehmen")
    out = _out(res)
    assert res.returncode == 1, out
    assert not _wf_file(proj, OWN_SESSION).exists()
    assert "fern" in out, f"Meldung nennt den unerreichbaren Rechner nicht:\n{out}"
    assert not _OFFER_RE.search(out), out
    assert _status(_comment(world, foreign["id"])["body"]) == "aktiv"


# --------------------------------------------------------------------------
# Test Plan 7: ungeprueft (Cloud-Eintrag), 12-Stunden-Grenze
# --------------------------------------------------------------------------

def test_start_uebernehmen_ungeprueft_aelter_12h_uebernimmt(world, net):
    """Klarstellung: Cloud-Eintrag, 13 h nicht aktualisiert -> Uebernahme."""
    proj = _project(world)
    foreign = _seed_foreign(world, reach=CLOUD_REACH, place="Cloud", minutes_ago=13 * 60)
    net.set(local=[_term(OWN_TERM)], remote={"fern": {"terminals": []}})

    res = _run_wf(world, net, proj, "start", OWN_SESSION, "--uebernehmen")
    assert res.returncode == 0, _out(res)
    assert _wf_file(proj, OWN_SESSION).exists()
    assert _status(_comment(world, foreign["id"])["body"]) == "übernommen"


def test_start_uebernehmen_ungeprueft_juenger_12h_lehnt_ab_und_nennt_alter(world, net):
    """Klarstellung: Cloud-Eintrag, vor 1 h aktualisiert -> `conflict`, Meldung nennt
    das Alter, kein erneutes Angebot von --uebernehmen."""
    proj = _project(world)
    foreign = _seed_foreign(world, reach=CLOUD_REACH, place="Cloud", minutes_ago=65)
    net.set(local=[_term(OWN_TERM)], remote={"fern": {"terminals": []}})

    res = _run_wf(world, net, proj, "start", OWN_SESSION, "--uebernehmen")
    out = _out(res)
    assert res.returncode == 1, out
    assert not _wf_file(proj, OWN_SESSION).exists()
    assert "vor 1 Stunde aktualisiert" in out, f"Alter des Eintrags fehlt:\n{out}"
    assert not _OFFER_RE.search(out), out
    assert _status(_comment(world, foreign["id"])["body"]) == "aktiv"
    assert _taken_edits(world, foreign["id"]) == []


# --------------------------------------------------------------------------
# Test Plan 5 und 8: handoff
# --------------------------------------------------------------------------

def _auftrag(proj: Path, issues=(1490, 1491)) -> None:
    data = {"issues": [{"n": n, "status": "open"} for n in issues], "autark": True,
            "note": "", "created": "2026-12-23T08:00:00Z", "updated": "2026-12-23T08:00:00Z"}
    (proj / ".claude" / "auftrag.json").write_text(json.dumps(data))


def _handoff(world: GhWorld, net: Net, proj: Path) -> "tuple[list, subprocess.CompletedProcess]":
    res = _run_wf(world, net, proj, "handoff", OPENSPEC_AUTONOMY="auto")
    assert res.returncode == 0, _out(res)
    stdout = res.stdout or ""
    head = stdout.split("PROMPT_BEGIN")[0]
    return [l for l in head.splitlines() if l.strip()], res


def _kv(lines: list, key: str) -> "str | None":
    for line in lines:
        if line.startswith(key + "="):
            return line[len(key) + 1:]
    return None


def _belegt_direkt_nach_next(lines: list) -> str:
    idx = [i for i, l in enumerate(lines) if l.startswith("NEXT=")]
    assert len(idx) == 1, lines
    i = idx[0]
    assert i + 1 < len(lines) and lines[i + 1].startswith("BELEGT="), \
        f"`BELEGT=` muss direkt nach `NEXT=` stehen: {lines}"
    return lines[i + 1][len("BELEGT="):]


def _nums(value: str) -> list:
    return [int(x) for x in value.split(",") if x.strip()]


def test_handoff_ueberspringt_von_lebendem_entferntem_inhaber_gehaltenes_issue(world, net):
    """AC-4 / Test Plan 5: #1490 gehalten -> NEXT=1491, BELEGT=1490."""
    proj = _project(world)
    _auftrag(proj)
    _seed_foreign(world, "1490")
    net.set(local=[_term(OWN_TERM)], remote={"fern": {"terminals": [_term(FOREIGN_TERM)]}})

    lines, res = _handoff(world, net, proj)
    assert _kv(lines, "NEXT") == "1491", _out(res)
    assert _nums(_belegt_direkt_nach_next(lines)) == [1490], lines


def test_handoff_alle_belegt_ergibt_next_none_und_handoff_none(world, net):
    """AC-4 / Test Plan 5: beide gehalten -> NEXT=none, HANDOFF=none, BELEGT=1490,1491."""
    proj = _project(world)
    _auftrag(proj)
    _seed_foreign(world, "1490")
    _seed_foreign(world, "1491", reach="Herdr-App t163", session="fix-1491-erstsitzung")
    net.set(local=[_term(OWN_TERM)],
            remote={"fern": {"terminals": [_term(FOREIGN_TERM), _term("t163")]}})

    lines, res = _handoff(world, net, proj)
    assert _kv(lines, "NEXT") == "none", _out(res)
    assert _kv(lines, "HANDOFF") == "none", _out(res)
    assert sorted(_nums(_belegt_direkt_nach_next(lines))) == [1490, 1491], lines


def test_handoff_toter_inhaber_blockiert_nicht_ungeprueft_schon(world, net):
    """AC-4 + Klarstellung: toter Inhaber haelt nicht; `ungeprueft` (Cloud, auch alt)
    wird bei der Folgeticket-Wahl uebersprungen."""
    proj = _project(world)
    _auftrag(proj)
    _seed_foreign(world, "1490", reach=CLOUD_REACH, place="Cloud", minutes_ago=20 * 60)
    _seed_foreign(world, "1491", reach="Herdr-App t163", session="fix-1491-erstsitzung")
    net.set(local=[_term(OWN_TERM)], remote={"fern": {"terminals": [_term("t300")]}})

    lines, res = _handoff(world, net, proj)
    assert _kv(lines, "NEXT") == "1491", f"toter Inhaber darf #1491 nicht sperren:\n{_out(res)}"
    assert _nums(_belegt_direkt_nach_next(lines)) == [1490], lines


def test_handoff_ueberspringt_issue_mit_ticket_label_eines_anderen_terminals(world, net):
    """AC-4 / Test Plan 8: kein Eintrag, aber `openspec.ticket=1490` an einem anderen
    Terminal dieses Repos -> uebersprungen und in BELEGT."""
    proj = _project(world)
    _auftrag(proj)
    other = _term("t40", cwd=str(proj), labels={"openspec.ticket": "1490"})
    net.set(local=[_term(OWN_TERM, cwd=str(proj)), other],
            remote={"fern": {"terminals": []}})

    lines, res = _handoff(world, net, proj)
    assert _kv(lines, "NEXT") == "1491", _out(res)
    assert _nums(_belegt_direkt_nach_next(lines)) == [1490], lines


def test_handoff_gh_lesefehler_laesst_issue_waehlbar(world, net):
    """AC-4 / Test Plan 8: `gh`-Lesefehler beim Eintrag -> Issue bleibt waehlbar."""
    proj = _project(world)
    _auftrag(proj)
    _seed_foreign(world, "1490")
    net.set(local=[_term(OWN_TERM)], remote={"fern": {"terminals": [_term(FOREIGN_TERM)]}})
    world.update(mode="exit1", only_kinds=["list_comments", "issue_view", "get_issue"])

    lines, res = _handoff(world, net, proj)
    assert _kv(lines, "NEXT") == "1490", _out(res)
    belegt = _kv(lines, "BELEGT") or ""  # ohne Uebersprungene darf die Zeile fehlen
    assert 1490 not in _nums(belegt.replace("none", "")), lines
    reads = [c for c in world.calls() if c["kind"] in ("list_comments", "issue_view")]
    assert reads, f"handoff muss die Eintraege per gh lesen: {world.calls()}"


# --------------------------------------------------------------------------
# Test Plan 6: Texte (AC-5)
# --------------------------------------------------------------------------

def test_intake_nennt_ablehnung_laufender_sitzung_auf_jedem_rechner():
    """AC-5: 00-intake.md sagt, dass --uebernehmen eine laufende Sitzung auf jedem
    Rechner ablehnt; skills/ ohne Drift."""
    text = (COMMANDS_DIR / "00-intake.md").read_text(encoding="utf-8")
    paras = [p for p in re.split(r"\n\s*\n", text) if "--uebernehmen" in p]
    assert paras, "00-intake.md nennt --uebernehmen nicht"
    hit = [p for p in paras
           if re.search(r"(?i)(jede[mnr]?|alle[mn]?|anderen?)\s+Rechner", p)
           and re.search(r"(?i)lauf|läuft", p)
           and re.search(r"(?i)ablehn|lehnt|nicht\s+übernomm|verweiger|abgelehnt", p)]
    assert hit, f"keine Aussage zur Ablehnung laufender Sitzungen auf jedem Rechner:\n{paras}"
    res = subprocess.run([sys.executable, str(SYNC_SKILLS), "--check"], capture_output=True,
                         text=True, cwd=str(REPO_ROOT), timeout=60)
    assert res.returncode == 0, f"Skills-Drift:\n{res.stdout}\n{res.stderr}"


def test_notizdatei_liegt_bei():
    """AC-5: changes/1503-claim-fremder-rechner.md vorhanden und nicht leer."""
    if not CHANGES_FILE.is_file():
        # release.yml verbraucht die Notiz (#1326): dann steht der Eintrag im CHANGELOG.
        assert "(#1503)" in (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), \
            f"{CHANGES_FILE.relative_to(REPO_ROOT)} fehlt und kein CHANGELOG-Eintrag"
        return
    assert CHANGES_FILE.read_text(encoding="utf-8").strip(), "Notizdatei ist leer"
