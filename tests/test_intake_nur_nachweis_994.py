"""Intake-Weg „nur der Nachweis fehlt“ (#994).

Spec: docs/specs/fast/intake-nur-nachweis-994.md (AC-1 bis AC-10).

Aufbau: `nachweis.py` wird im Prozess geprueft; die `gh`-Abfragen
(`issue_daten`, `merge_zeiten`) und die Registrierung (`issue_claim.register`,
`release`, `settings`) sind ersetzt. Zwei Faelle laufen zusaetzlich als Subprozess
ueber `workflow.py nachweis` (Ersatz-`gh` im PATH bzw. kein `gh`).
Alle Testdaten sind erfunden.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
sys.path.insert(0, str(HOOKS_DIR))

N = 4711
MERGE = 1_800_000_000.0
BEFUND_NACHWEIS = ("Abnahme: nicht erreicht\n\nDer Code ist ausgeliefert, es fehlt der Beleg "
                   "aus dem echten Lauf am Beispielserver.\n\nFehlt: Nachweis")
BEFUND_CODE = ("Abnahme: nicht erreicht\n\nDie Funktion fehlt noch.\n\nFehlt: Code")
BEFUND_BEIDES = ("Abnahme: nicht erreicht\n\nBeides offen.\n\nFehlt: Nachweis\nFehlt: Code")
BEFUND_ALT = "Abnahme: nicht erreicht\n\nEs fehlt der Beleg aus dem echten Lauf."


def _k(text, zeit=MERGE + 100, rolle="OWNER"):
    return {"rolle": rolle, "text": text, "zeit": zeit}


@pytest.fixture
def nw(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".claude").mkdir()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "aaaa1111-2222-3333-4444-555566667777")
    import nachweis
    import issue_claim
    calls = {"register": [], "release": []}
    state = {"offen": True, "kommentare": [_k(BEFUND_NACHWEIS)], "merges": [MERGE],
             "fehler": None, "enabled": False, "result": "ok"}

    def issue_daten(n):
        if state["fehler"]:
            raise RuntimeError(state["fehler"])
        return state["offen"], state["kommentare"]

    def merge_zeiten(n):
        return state["merges"]

    def settings():
        return {"enabled": state["enabled"], "timeout": 1.0, "label": None}

    def register(issue, name, phase, take_over=False, existing=None, cfg=None):
        calls["register"].append({"issue": str(issue), "name": name, "take_over": take_over,
                                  "existing": dict(existing or {})})
        cid = (existing or {}).get("comment_id")
        if not cid:  # wie issue_claim: ohne bekannte ID ein neuer Kommentar
            state["kommentare_neu"] = state.get("kommentare_neu", 0) + 1
            cid = 9000 + state["kommentare_neu"]
        claim = {"issue": str(issue), "comment_id": cid, "status": "aktiv", "token": "abc"}
        frueher = state.get("kommentare_neu", 0) > 1 and not take_over
        if state["result"] == "conflict" or frueher:
            return {"result": "conflict", "claim": {**claim, "status": "zurückgezogen"},
                    "winner": {"fields": {"session": "andere-sitzung", "place": "Mac",
                                          "reach": "Terminal", "began": "x"}}}
        return {"result": "ok", "claim": claim, "winner": None}

    def release(claim, name, phase, cfg=None):
        calls["release"].append(dict(claim))
        return {**claim, "status": "freigegeben"}, None

    monkeypatch.setattr(nachweis, "issue_daten", issue_daten)
    monkeypatch.setattr(nachweis, "merge_zeiten", merge_zeiten)
    monkeypatch.setattr(issue_claim, "settings", settings)
    monkeypatch.setattr(issue_claim, "register", register)
    monkeypatch.setattr(issue_claim, "release", release)
    monkeypatch.setattr(issue_claim, "remote_status",
                        lambda claim, cfg=None: state.get("remote", "aktiv"))
    return nachweis, state, calls, tmp_path


def _run(mod, args, capsys):
    code = mod.main([str(a) for a in args])
    out = capsys.readouterr()
    return code, out.out, out.err


def _workflows(root: Path) -> list:
    d = root / ".claude" / "workflows"
    return sorted(p.name for p in d.iterdir()) if d.is_dir() else []


# --- AC-1 / AC-2 / AC-3: nur der Nachweis fehlt -----------------------------------


# --- AC-4 / AC-5: Weg Bau ---------------------------------------------------------


# --- AC-6: aelterer Kommentar ohne Fehlt-Zeile ----------------------------------


# --- AC-7: gh fehlt oder scheitert ------------------------------------------------


def _env(tmp_path: Path, path: str) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("OPENSPEC_ACTIVE")}
    env.update(CLAUDE_PROJECT_DIR=str(tmp_path), PATH=path, OPENSPEC_ISSUE_CLAIM="0")
    return env


def _projekt(tmp_path: Path) -> Path:
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude").mkdir()
    return proj


_FAKE_GH = r'''#!{python}
import json, sys
args = sys.argv[1:]
with open({log!r}, "a") as fh:
    fh.write(json.dumps(args) + "\n")
if args[:2] == ["issue", "view"]:
    print(json.dumps({{"state": "OPEN", "comments": [
        {{"authorAssociation": "OWNER", "createdAt": "2027-01-15T10:00:00Z",
          "body": {befund!r}}}]}}))
elif args[:2] == ["api", "graphql"]:
    print(json.dumps({{"data": {{"repository": {{"issue": {{"closedByPullRequestsReferences":
        {{"nodes": [{{"number": 12, "merged": True, "mergedAt": "2027-01-15T09:00:00Z"}}]}}}}}}}}}}))
else:
    sys.exit(3)
'''


# --- Bisheriges `nachweis AC-n` bleibt -------------------------------------------


# --- AC-8: Auftragstext des Dirigenten --------------------------------------------


# --- AC-9 / AC-10: Befehlstext und generierter Skill ------------------------------

def test_ac9_skill_ist_aktuell():
    r = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"), "--check"],
                       capture_output=True, text=True, cwd=str(REPO_ROOT), timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr


# --- Befunde der Gegenpruefung (F001-F007) ----------------------------------------


def test_f005_gitignore_runtime_eintrag():
    text = (REPO_ROOT / "setup.py").read_text(encoding="utf-8")
    block = text[text.index("GITIGNORE_RUNTIME_ENTRIES = ["):]
    block = block[:block.index("]")]
    assert '".claude/nachweis/"' in block


# --- Zwei Sitzungen mit echtem issue_claim.register (nur gh ersetzt) --------------

from test_issue_claim_461 import GhWorld, _status  # noqa: E402

SID_A = "aaaa1111-0000-0000-0000-000000000001"
SID_B = "bbbb2222-0000-0000-0000-000000000002"


@pytest.fixture
def echt(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENSPEC_ISSUE_CLAIM", raising=False)
    world = GhWorld(tmp_path)
    proj = world.project("proj")
    umgebung = getattr(world, "env")(proj)
    for k, v in umgebung.items():
        monkeypatch.setenv(k, v)
    import nachweis
    monkeypatch.setattr(nachweis, "issue_daten", lambda n: (True, [_k(BEFUND_NACHWEIS)]))
    monkeypatch.setattr(nachweis, "merge_zeiten", lambda n: [MERGE])
    return world, proj, nachweis, monkeypatch


def _aktive(world):
    return [c for c in world.claims("461") if _status(c["body"]) == "aktiv"]


