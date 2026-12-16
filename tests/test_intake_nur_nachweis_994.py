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
import textwrap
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

def test_ac1_nur_nachweis_fehlt_weg_nachweis_ohne_workflow(nw, capsys):
    mod, state, calls, root = nw
    code, out, _ = _run(mod, [N], capsys)
    assert code == 0
    assert "WEG=nachweis" in out
    assert "GRUND=" in out
    assert "Beleg aus dem echten Lauf am Beispielserver" in out
    assert _workflows(root) == []
    assert calls["register"] == []  # Registrierung abgeschaltet: rein lesend
    assert not (root / ".claude" / "nachweis").exists()


def test_ac1_akzeptiert_raute(nw, capsys):
    mod, *_ = nw
    code, out, _ = _run(mod, [f"#{N}"], capsys)
    assert code == 0 and "WEG=nachweis" in out


def test_ac2_registriert_ohne_workflow(nw, capsys):
    mod, state, calls, root = nw
    state["enabled"] = True
    code, out, _ = _run(mod, [N], capsys)
    assert code == 0
    assert "WEG=nachweis" in out
    assert len(calls["register"]) == 1
    assert calls["register"][0]["issue"] == str(N)
    assert calls["register"][0]["take_over"] is False
    assert _workflows(root) == []


def test_ac2_fremder_eintrag_exit_1_und_uebernehmen(nw, capsys):
    mod, state, calls, root = nw
    state["enabled"] = True
    state["result"] = "conflict"
    code, out, err = _run(mod, [N], capsys)
    assert code == 1
    assert "andere-sitzung" in err
    assert f"nachweis {N} --uebernehmen" in err
    state["result"] = "ok"
    code, out, _ = _run(mod, [N, "--uebernehmen"], capsys)
    assert code == 0
    assert calls["register"][-1]["take_over"] is True
    assert _workflows(root) == []


def test_ac3_fertig_gibt_eigenen_eintrag_frei(nw, capsys):
    mod, state, calls, root = nw
    state["enabled"] = True
    assert _run(mod, [N], capsys)[0] == 0
    # spaeterer, eigener Prozessaufruf: der Stand liegt auf der Platte, nicht im Workflow
    gespeichert = [p for p in (root / ".claude").rglob("*.json") if "workflows" not in p.parts]
    assert any("9001" in p.read_text() for p in gespeichert)
    code, out, _ = _run(mod, [N, "--fertig"], capsys)
    assert code == 0
    assert len(calls["release"]) == 1
    assert calls["release"][0]["comment_id"] == 9001
    assert _workflows(root) == []
    code, out, _ = _run(mod, [N, "--fertig"], capsys)
    assert code == 0
    assert len(calls["release"]) == 1  # nichts mehr freizugeben


# --- AC-4 / AC-5: Weg Bau ---------------------------------------------------------

@pytest.mark.parametrize("befund", [BEFUND_CODE, BEFUND_BEIDES])
def test_ac4_code_fehlt_weg_bau_ohne_registrierung(nw, capsys, befund):
    mod, state, calls, _ = nw
    state["enabled"] = True
    state["kommentare"] = [_k(befund)]
    code, out, _ = _run(mod, [N], capsys)
    assert code == 0
    assert "WEG=bau" in out
    assert calls["register"] == []


@pytest.mark.parametrize("fall", ["kein_pr", "keine_abnahme", "erreicht", "geschlossen",
                                  "abnahme_vor_merge"])
def test_ac5_weg_bau(nw, capsys, fall):
    mod, state, calls, _ = nw
    state["enabled"] = True
    if fall == "kein_pr":
        state["merges"] = []
    elif fall == "keine_abnahme":
        state["kommentare"] = [_k("Nur ein Hinweis ohne Ergebniszeile.")]
    elif fall == "erreicht":
        state["kommentare"] = [_k(BEFUND_NACHWEIS, MERGE + 10),
                               _k("Abnahme: erreicht\n\nLaeuft.", MERGE + 20)]
    elif fall == "geschlossen":
        state["offen"] = False
    else:
        state["kommentare"] = [_k(BEFUND_NACHWEIS, MERGE - 10)]
    code, out, _ = _run(mod, [N], capsys)
    assert code == 0
    assert "WEG=bau" in out
    assert "GRUND=" in out
    assert calls["register"] == []


def test_ac5_fremde_rolle_zaehlt_nicht(nw, capsys):
    mod, state, calls, _ = nw
    state["kommentare"] = [_k(BEFUND_NACHWEIS, rolle="NONE")]
    code, out, _ = _run(mod, [N], capsys)
    assert "WEG=bau" in out


# --- AC-6: aelterer Kommentar ohne Fehlt-Zeile ----------------------------------

def test_ac6_ohne_fehlt_zeile_weg_pruefen(nw, capsys):
    mod, state, calls, _ = nw
    state["enabled"] = True
    state["kommentare"] = [_k(BEFUND_ALT)]
    code, out, _ = _run(mod, [N], capsys)
    assert code == 0
    assert "WEG=pruefen" in out
    assert "Es fehlt der Beleg aus dem echten Lauf." in out
    assert calls["register"] == []


def test_ac6_nur_nachweis_flag_registriert(nw, capsys):
    mod, state, calls, root = nw
    state["enabled"] = True
    state["kommentare"] = [_k(BEFUND_ALT)]
    code, out, _ = _run(mod, [N, "--nur-nachweis"], capsys)
    assert code == 0
    assert "WEG=nachweis" in out
    assert len(calls["register"]) == 1
    assert _workflows(root) == []


def test_ac6_nur_nachweis_flag_hebt_code_nicht_auf(nw, capsys):
    mod, state, calls, _ = nw
    state["enabled"] = True
    state["kommentare"] = [_k(BEFUND_CODE)]
    code, out, _ = _run(mod, [N, "--nur-nachweis"], capsys)
    assert "WEG=bau" in out
    assert calls["register"] == []


# --- AC-7: gh fehlt oder scheitert ------------------------------------------------

def test_ac7_abfrage_scheitert_weg_bau_exit_0(nw, capsys):
    mod, state, calls, _ = nw
    state["enabled"] = True
    state["fehler"] = "gh Exit 1: kaputt"
    code, out, _ = _run(mod, [N], capsys)
    assert code == 0
    assert "WEG=bau" in out
    assert "kaputt" in out
    assert calls["register"] == []


def _env(tmp_path: Path, path: str) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("OPENSPEC_ACTIVE")}
    env.update(CLAUDE_PROJECT_DIR=str(tmp_path), PATH=path, OPENSPEC_ISSUE_CLAIM="0")
    return env


def _projekt(tmp_path: Path) -> Path:
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude").mkdir()
    return proj


def test_ac7_ohne_gh_subprozess(tmp_path):
    proj = _projekt(tmp_path)
    leer = tmp_path / "leer"
    leer.mkdir()
    r = subprocess.run([sys.executable, str(WORKFLOW_PY), "nachweis", str(N)],
                       capture_output=True, text=True, cwd=str(proj),
                       env=_env(proj, str(leer)), timeout=60)
    assert r.returncode == 0, r.stderr
    assert "WEG=bau" in r.stdout
    assert "gh" in r.stdout
    assert _workflows(proj) == []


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


def test_ac1_subprozess_mit_ersatz_gh_rein_lesend(tmp_path):
    proj = _projekt(tmp_path)
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "gh.log"
    gh = bindir / "gh"
    gh.write_text(_FAKE_GH.format(python=sys.executable, log=str(log), befund=BEFUND_NACHWEIS))
    gh.chmod(0o755)
    r = subprocess.run([sys.executable, str(WORKFLOW_PY), "nachweis", str(N)],
                       capture_output=True, text=True, cwd=str(proj),
                       env=_env(proj, f"{bindir}{os.pathsep}/usr/bin:/bin"), timeout=60)
    assert r.returncode == 0, r.stderr
    assert "WEG=nachweis" in r.stdout
    assert "Beispielserver" in r.stdout
    assert _workflows(proj) == []
    aufrufe = [json.loads(z) for z in log.read_text().splitlines()]
    assert aufrufe and all(a[:2] in (["issue", "view"], ["api", "graphql"]) for a in aufrufe)


# --- Bisheriges `nachweis AC-n` bleibt -------------------------------------------

def test_nachweis_ac_form_unveraendert(tmp_path):
    proj = _projekt(tmp_path)
    r = subprocess.run([sys.executable, str(WORKFLOW_PY), "nachweis", "AC-3"],
                       capture_output=True, text=True, cwd=str(proj),
                       env=_env(proj, os.environ.get("PATH", "")), timeout=60)
    assert r.returncode == 1
    assert "AC-<n>" in r.stderr  # Usage der bisherigen Form


# --- AC-8: Auftragstext des Dirigenten --------------------------------------------

def test_ac8_auftrag_verlangt_fehlt_zeile():
    import dirigent_abnahme
    for kein_pr in (False, True):
        text = dirigent_abnahme.auftrag_text("beispiel-repo", 7, kein_pr)
        assert "Fehlt: Nachweis" in text
        assert "Fehlt: Code" in text
        assert "'Abnahme: erreicht'" in text and "'Abnahme: nicht erreicht'" in text


def test_ac8_ergebnis_erste_zeile_unveraendert():
    import dirigent_abnahme
    res = dirigent_abnahme.ergebnis([_k(BEFUND_NACHWEIS)], MERGE)
    assert res is not None and res[0] == "nicht_erreicht"


# --- AC-9 / AC-10: Befehlstext und generierter Skill ------------------------------

@pytest.mark.parametrize("pfad", ["core/commands/00-intake.md", "skills/00-intake/SKILL.md"])
def test_ac9_ac10_intake_text(pfad):
    text = (REPO_ROOT / pfad).read_text(encoding="utf-8")
    assert "workflow.py nachweis <N>" in text
    assert "WEG=nachweis" in text
    assert "WEG=pruefen" in text
    assert "--nur-nachweis" in text
    assert "WEG=bau" in text
    assert "--fertig" in text
    assert "gh issue close" in text
    # bisherige Wege bleiben
    assert "--type feature-fast" in text and "--type direct" in text


def test_ac9_skill_ist_aktuell():
    r = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"), "--check"],
                       capture_output=True, text=True, cwd=str(REPO_ROOT), timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr


def test_ac2_zweiter_lauf_derselben_sitzung_kein_zweiter_kommentar(nw, capsys):
    mod, state, calls, root = nw
    state["enabled"] = True
    assert _run(mod, [N], capsys)[0] == 0
    code, out, err = _run(mod, [N], capsys)
    assert code == 0, err
    assert state["kommentare_neu"] == 1
    assert calls["register"][1]["existing"].get("comment_id") == 9001


def test_ac2_kaputte_ablage_wird_toleriert(nw, capsys):
    mod, state, calls, root = nw
    state["enabled"] = True
    ablage = mod._ablage(N)
    ablage.parent.mkdir(parents=True)
    ablage.write_text("{kaputt", encoding="utf-8")
    code, out, err = _run(mod, [N], capsys)
    assert code == 0, err
    assert "WEG=nachweis" in out


def test_ac2_konflikt_verwirft_eigenen_zurueckgezogenen_stand(nw, capsys):
    mod, state, calls, root = nw
    state["enabled"] = True
    assert _run(mod, [N], capsys)[0] == 0
    state["result"] = "conflict"
    assert _run(mod, [N], capsys)[0] == 1
    assert not mod._ablage(N).exists()


# --- Befunde der Gegenpruefung (F001-F007) ----------------------------------------

def test_f003_uebernommener_eintrag_wird_nicht_reaktiviert(nw, capsys):
    mod, state, calls, root = nw
    state["enabled"] = True
    assert _run(mod, [N], capsys)[0] == 0
    state["remote"] = "übernommen"
    _run(mod, [N], capsys)
    assert calls["register"][1]["existing"] == {}


@pytest.mark.parametrize("zeile", ["Fehlt: Nachweis und Code", "Fehlt: Nachweis, Code",
                                   "Fehlt: Nachweis\n- Fehlt: Code", "**Fehlt**: Code",
                                   "Fehlt: Nachweis\n* **Fehlt:** Code"])
def test_f004_fehlt_zeilen_robust(nw, capsys, zeile):
    mod, state, calls, _ = nw
    state["enabled"] = True
    state["kommentare"] = [_k("Abnahme: nicht erreicht\n\nBefund.\n\n" + zeile)]
    code, out, _ = _run(mod, [N], capsys)
    assert "WEG=bau" in out
    assert calls["register"] == []


@pytest.mark.parametrize("zeile", ["- Fehlt: Nachweis", "**Fehlt:** Nachweis"])
def test_f004_nachweis_mit_listenzeichen_und_fettdruck(nw, capsys, zeile):
    mod, state, *_ = nw
    state["kommentare"] = [_k("Abnahme: nicht erreicht\n\nBefund.\n\n" + zeile)]
    assert "WEG=nachweis" in _run(mod, [N], capsys)[1]


def test_f005_gitignore_runtime_eintrag():
    text = (REPO_ROOT / "setup.py").read_text(encoding="utf-8")
    block = text[text.index("GITIGNORE_RUNTIME_ENTRIES = ["):]
    block = block[:block.index("]")]
    assert '".claude/nachweis/"' in block


def test_f006_unbekannter_schalter_abgelehnt(nw, capsys):
    mod, state, calls, _ = nw
    state["enabled"] = True
    code, out, err = _run(mod, [N, "--fertg"], capsys)
    assert code == 1
    assert "--fertg" in err
    assert calls["register"] == [] and "WEG=" not in out


def test_f006_fertig_vor_nummer_ist_neue_form(tmp_path):
    proj = _projekt(tmp_path)
    r = subprocess.run([sys.executable, str(WORKFLOW_PY), "nachweis", "--fertig", str(N)],
                       capture_output=True, text=True, cwd=str(proj),
                       env=_env(proj, os.environ.get("PATH", "")), timeout=60)
    assert r.returncode == 0, r.stderr
    assert "Beleg" not in r.stderr
    assert f"#{N}" in r.stdout


def test_f007_stand_ohne_kommentar_id_wird_bei_fertig_geloescht(nw, capsys):
    mod, state, calls, root = nw
    state["enabled"] = True
    pfad = mod._ablage(N)
    pfad.parent.mkdir(parents=True)
    pfad.write_text(json.dumps({"issue": str(N), "status": "pending"}), encoding="utf-8")
    code, out, _ = _run(mod, [N, "--fertig"], capsys)
    assert code == 0
    assert not pfad.exists()
    assert calls["release"] == []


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


def test_f001_zwei_sitzungen_echtes_register(echt, capsys):
    world, proj, mod, mp = echt
    mp.setenv("CLAUDE_CODE_SESSION_ID", SID_A)
    assert _run(mod, [461], capsys)[0] == 0
    erster = _aktive(world)
    assert len(erster) == 1
    mp.setenv("CLAUDE_CODE_SESSION_ID", SID_B)
    code, out, err = _run(mod, [461], capsys)
    assert code == 1, out + err
    assert [c["id"] for c in _aktive(world)] == [erster[0]["id"]]
    code, out, _ = _run(mod, [461, "--fertig"], capsys)
    assert code == 0
    assert "--uebernehmen" in out
    assert [c["id"] for c in _aktive(world)] == [erster[0]["id"]]  # fremder bleibt aktiv
    mp.setenv("CLAUDE_CODE_SESSION_ID", SID_A)
    assert _run(mod, [461], capsys)[0] == 0  # zweiter Lauf: kein zweiter Kommentar
    assert len(world.creates("461")) == 2  # A einmal, B einmal (zurueckgezogen)
    assert _run(mod, [461, "--fertig"], capsys)[0] == 0
    assert _aktive(world) == []


def test_f002_start_uebernimmt_eigenen_nachweis_eintrag(echt, capsys):
    world, proj, mod, mp = echt
    mp.setenv("CLAUDE_CODE_SESSION_ID", SID_A)
    assert _run(mod, [461], capsys)[0] == 0
    pfad = mod._ablage(461)
    assert pfad.exists()
    res = world.run(proj, "start", "fix-461-weiter", CLAUDE_CODE_SESSION_ID=SID_A)
    assert res.returncode == 0, res.stdout + res.stderr
    assert len(world.creates("461")) == 1  # Kommentar weiterverwendet
    assert len(_aktive(world)) == 1
    assert "fix-461-weiter" in _aktive(world)[0]["body"]
    assert not pfad.exists()


def test_f002_start_fremder_sitzung_bleibt_blockiert(echt, capsys):
    world, proj, mod, mp = echt
    mp.setenv("CLAUDE_CODE_SESSION_ID", SID_A)
    assert _run(mod, [461], capsys)[0] == 0
    res = world.run(proj, "start", "fix-461-fremd", CLAUDE_CODE_SESSION_ID=SID_B)
    assert res.returncode == 1
    assert "ABGEBROCHEN" in res.stderr
    assert mod._ablage(461).exists()


def test_f002_intake_nennt_fertig_bei_abbruch():
    text = (REPO_ROOT / "core/commands/00-intake.md").read_text(encoding="utf-8")
    abschnitt = text[text.index("### 1d."):text.index("### 1a.")]
    assert abschnitt.count("--fertig") >= 2
