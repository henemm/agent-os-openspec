"""#982: „Teil von Epic #N“ und Epics in anderen Repos.

Spec: docs/specs/fast/epic-verknuepfung-982.md (AC-1 bis AC-5, „Was darf sich nicht aendern“).
Alles mit nachgebildeten gh-Antworten; kein echtes gh.
"""
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

HOOKS = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS))
_spec = importlib.util.spec_from_file_location("post_bash_982", HOOKS / "post_bash.py")
pb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pb)

import next_suggestion as ns  # noqa: E402

URL = "https://github.com/henemm/agent-os-openspec/issues/896\n"
API = "https://api.github.com/repos"
EIGEN = f"{API}/henemm/agent-os-openspec"
INFRA = f"{API}/henemm/henemm-infra"


class FakeGh:
    def __init__(self, fail_post=False):
        self.calls = []
        self.fail_post = fail_post

    def __call__(self, args, **kw):
        self.calls.append(list(args))
        if "POST" in args:
            return SimpleNamespace(returncode=1 if self.fail_post else 0, stdout="",
                                   stderr="HTTP 422 boom")
        return SimpleNamespace(returncode=0, stdout="123456\n", stderr="")

    def post(self):
        return [" ".join(c) for c in self.calls if "POST" in c]


# --- AC-1: Schreibweisen im selben Repo ---------------------------------------------------

FORMEN = ["Teil von #894", "Teil von Epic #894", "Teil von epic #894",
          "Part of #894", "Part of Epic #894", "part of epic #894"]


@pytest.mark.parametrize("form", FORMEN)
def test_ac1_body(form):
    gh = FakeGh()
    msg = pb.link_sub_issue(f'gh issue create --title t --body "{form}\\n\\nText"', URL, run=gh)
    assert len(gh.post()) == 1
    assert "repos/henemm/agent-os-openspec/issues/894/sub_issues" in gh.post()[0]
    assert "#896" in msg and "#894" in msg


@pytest.mark.parametrize("form", FORMEN)
def test_ac1_titel(form):
    gh = FakeGh()
    pb.link_sub_issue(f'gh issue create --title "Schritt ({form})" --body x', URL, run=gh)
    assert gh.post() and "repos/henemm/agent-os-openspec/issues/894/sub_issues" in gh.post()[0]


@pytest.mark.parametrize("form", FORMEN)
def test_ac1_body_file(tmp_path, form):
    f = tmp_path / "b.md"
    f.write_text(f"Beschreibung\n{form}\n")
    gh = FakeGh()
    pb.link_sub_issue(f"gh issue create --title t --body-file {f}", URL, run=gh)
    assert gh.post() and "repos/henemm/agent-os-openspec/issues/894/sub_issues" in gh.post()[0]


# --- AC-2: Epic in einem anderen Repo -----------------------------------------------------

@pytest.mark.parametrize("form,ziel", [
    ("Teil von henemm-infra#7", "henemm/henemm-infra"),
    ("Part of Epic henemm-infra#7", "henemm/henemm-infra"),
    ("Teil von andere-org/projekt#7", "andere-org/projekt"),
    ("Teil von Epic andere-org/projekt#7", "andere-org/projekt"),
])
def test_ac2_anderes_repo(form, ziel):
    gh = FakeGh()
    msg = pb.link_sub_issue(f'gh issue create --title t --body "{form}"', URL, run=gh)
    assert len(gh.post()) == 1
    assert f"repos/{ziel}/issues/7/sub_issues" in gh.post()[0]
    ids = [" ".join(c) for c in gh.calls if "POST" not in c]
    assert ids and "repos/henemm/agent-os-openspec/issues/896" in ids[0]
    assert f"{ziel}#7" in msg


def test_ac2_fehlschlag_nennt_ziel_repo():
    gh = FakeGh(fail_post=True)
    msg = pb.link_sub_issue('gh issue create --body "Teil von henemm-infra#7"', URL, run=gh)
    assert "FEHLGESCHLAGEN" in msg and "henemm/henemm-infra#7" in msg and "#896" in msg


def test_ac2_eigenes_repo_meldung_nennt_repo():
    gh = FakeGh()
    msg = pb.link_sub_issue('gh issue create --body "Teil von Epic #894"', URL, run=gh)
    assert "henemm/agent-os-openspec#894" in msg


# --- AC-3: Vorschlag „naechste Aufgabe“ ueber den Issue-Text ------------------------------

def _vorschlag(body, repo_url=EIGEN):
    issue = {"number": 50, "title": "Teil", "state": "open", "body": body, "labels": []}
    if repo_url:
        issue["repository_url"] = repo_url
    raw = {"issues": [issue], "session": {"epic": 894, "busy": [], "sub_issues": []}}
    return ns.choose(raw, 1, [])["n"]


@pytest.mark.parametrize("body", [
    "Teil von Epic #894", "part of epic #894", "Teil von agent-os-openspec#894",
    "Teil von henemm/agent-os-openspec#894", "Teil von Epic henemm/agent-os-openspec#894",
    "Teil von #894"])
def test_ac3_zaehlt_zum_epic(body):
    assert _vorschlag(body) == 50


@pytest.mark.parametrize("body", [
    "Teil von henemm-infra#894", "Teil von henemm/henemm-infra#894",
    "Teil von Epic andere-org/agent-os-openspec#894", "Teil von Epic #8940"])
def test_ac3_fremdes_repo_zaehlt_nicht(body):
    assert _vorschlag(body) is None


# --- AC-4 / AC-5: Dienst (Soll und Plan) ---------------------------------------------------

def _sub(n, state="open", repo_url=EIGEN, parent=f"{EIGEN}/issues/900", body="", **extra):
    i = {"number": n, "state": state, "labels": [], "body": body, **extra}
    if repo_url:
        i["repository_url"] = repo_url
    if parent:
        i["parent_issue_url"] = parent
    return i


def test_ac5_unterissues_fremder_teile_nicht_im_eigenen_repo(monkeypatch):
    pfade = []
    kind = _sub(3, repo_url=INFRA, parent=f"{EIGEN}/issues/900",
                sub_issues_summary={"total": 2, "completed": 0})

    def gh_json(gh, path, root, deadline):
        pfade.append(path)
        return [kind] if path.startswith("issues/900/") else []
    monkeypatch.setattr(ns, "_gh_json", gh_json)
    session = ns._fetch_session("gh", "/x", 0, {"epic": 900, "busy": []})
    assert [s["number"] for s in session["sub_issues"]] == [3]
    assert not any(p.startswith("issues/3/") for p in pfade)


# --- Was darf sich nicht aendern ---------------------------------------------------------

def test_ohne_teil_von_kein_aufruf():
    gh = FakeGh()
    assert pb.link_sub_issue('gh issue create --title t --body "Epic #3"', URL, run=gh) is None
    assert pb.link_sub_issue('gh issue list --search "Teil von Epic #3"', URL, run=gh) is None
    assert pb.link_sub_issue('gh issue create --body "Teil von Epic #3"', "keine url",
                             run=gh) is None
    assert gh.calls == []


# --- Folgen aus AC-4/AC-5: Abnahme und Vorschlag ------------------------------------------


def _session_raw(subs, issues=()):
    return {"issues": list(issues),
            "session": {"epic": 900, "busy": [], "sub_issues": subs}}


def test_ac5_vorschlag_ohne_fremde_unterissues():
    subs = [_sub(7, repo_url=INFRA, title="Infra"), _sub(8, title="Eigen")]
    assert ns.choose(_session_raw(subs), 1, [])["n"] == 8


def test_ac5_epic_leer_nennt_offene_fremde_teile():
    subs = [_sub(7, repo_url=INFRA), _sub(9, "closed", repo_url=INFRA)]
    out = ns.choose(_session_raw(subs), 1, [])
    assert out["n"] is None and out["source"] == "epic-leer"
    assert "henemm-infra#7" in out["reason"] and "henemm-infra#9" not in out["reason"]
    assert "Abschlusskriterium" not in out["reason"]


def test_epic_leer_ohne_fremde_teile_wie_bisher():
    out = ns.choose(_session_raw([_sub(9, "closed")]), 1, [])
    assert out["source"] == "epic-leer" and "Abschlusskriterium" in out["reason"]


# --- Gegenpruefung F001-F005 ------------------------------------------------------------


def test_f004_stufe_epic_ohne_fremde_unterissues():
    raw = {"done": {"number": 1}, "parent": {"number": 900}, "issues": [], "milestones": [],
           "sub_issues": [_sub(7, repo_url=INFRA), _sub(8)]}
    assert ns.choose(raw, 1, [])["n"] == 8


def test_f004_fetch_fragt_fremdes_eltern_issue_nicht_im_eigenen_repo_ab(monkeypatch):
    import shutil
    pfade = []

    def gh_json(gh, path, root, deadline):
        pfade.append(path)
        if path == "issues/1":
            return {"number": 1, "repository_url": EIGEN}
        if path == "issues/1/parent":
            return {"number": 900, "repository_url": INFRA}
        return []
    monkeypatch.setattr(shutil, "which", lambda name: "gh")
    monkeypatch.setattr(ns, "_gh_json", gh_json)
    raw = ns.fetch("/x", 1)
    assert raw is not None and raw["sub_issues"] == []
    assert not any(p.startswith("issues/900/") for p in pfade)


def test_f005_epic_ohne_leerzeichen_ist_eigenes_repo():
    gh = FakeGh()
    pb.link_sub_issue('gh issue create --body "Teil von Epic#894"', URL, run=gh)
    assert gh.post() and "repos/henemm/agent-os-openspec/issues/894/sub_issues" in gh.post()[0]
    assert _vorschlag("Teil von Epic#894") == 50
    gh = FakeGh()
    pb.link_sub_issue('gh issue create --body "Teil von epicrepo#5"', URL, run=gh)
    assert "repos/henemm/epicrepo/issues/5/sub_issues" in gh.post()[0]
