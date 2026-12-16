"""#993: Epic-Teile aus fremden Repos werden nach Repo und Nummer unterschieden.

Drei Stellen: `dirigent._soll` (Nummer wie das Epic, „wartet auf #N“ im fremden Teil) und
`next_suggestion._fetch_session` (Unter-Issues eines fremden Kindes). Nachgebildet wird nur
die gh-Antwort; `_fetch_session` und `_soll` laufen echt zusammen.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS))

import dirigent  # noqa: E402
import next_suggestion as ns  # noqa: E402

API = "https://api.github.com/repos"
EIGEN = f"{API}/henemm/agent-os-openspec"
INFRA = f"{API}/henemm/henemm-infra"
EPIC = 900
PLAETZE = {"iMac": 5, "Server": 2}
JETZT = 1_800_000_000.0


def _teil(n, state="open", repo=EIGEN, body="", eltern=EPIC, offene_kinder=0):
    return {"number": n, "state": state, "labels": [], "body": body, "repository_url": repo,
            "parent_issue_url": f"{EIGEN}/issues/{eltern}",
            "sub_issues_summary": {"total": offene_kinder, "completed": 0}}


@pytest.fixture
def lauf(monkeypatch, tmp_path):
    """`lauf(antworten)` -> (soll, abgefragte Pfade); antworten: Pfadanfang -> gh-Liste."""
    def _lauf(antworten):
        pfade = []

        def gh_json(gh, path, root, deadline):
            pfade.append(path)
            return next((v for k, v in antworten.items() if path.startswith(k)), [])

        def run(argv, **kw):  # _extern_offen: jedes einzeln abgefragte Issue ist offen
            pfade.append(argv[-1])
            return subprocess.CompletedProcess(argv, 0, '{"state": "open"}', "")

        monkeypatch.setattr(shutil, "which", lambda name: "gh")
        monkeypatch.setattr(ns, "_gh_json", gh_json)
        monkeypatch.setattr(subprocess, "run", run)
        return dirigent._soll(tmp_path / "agent-os-openspec", EPIC), pfade
    return _lauf


def test_fremder_teil_mit_nummer_des_epics_zaehlt(lauf):
    soll, _ = lauf({f"issues/{EPIC}/": [_teil(20, "closed"), _teil(EPIC, repo=INFRA)]})
    assert [(s["n"], s["status"], s.get("repo")) for s in soll] == [
        (20, "closed", None), (EPIC, "open", "henemm-infra")]
    assert not all(dirigent._erledigt(s) for s in soll)  # Epic gilt nicht als fertig


def test_das_epic_selbst_zaehlt_weiter_nicht_als_teil(lauf):
    soll, _ = lauf({f"issues/{EPIC}/": [_teil(EPIC), _teil(20)]})
    assert [s["n"] for s in soll] == [20]


def test_wartet_auf_im_fremden_teil_wird_nicht_im_epic_repo_aufgeloest(lauf):
    soll, pfade = lauf({f"issues/{EPIC}/": [
        _teil(3), _teil(7, repo=INFRA, body="wartet auf #3, wartet auf #55")]})
    fremd = next(s for s in soll if s["n"] == 7)
    assert fremd["vorgaenger"] == [] and "vorgaenger_extern_offen" not in fremd
    assert not any(p.endswith(("/issues/3", "/issues/55")) for p in pfade)
    starts = [a["issue"] for a in dirigent.plan(soll, {}, PLAETZE, JETZT)
              if a["art"] == "starten"]
    assert starts == [3]  # fremder Teil startet nie, eigener bleibt startbar


def test_wartet_auf_im_eigenen_teil_wirkt_weiter(lauf):
    soll, pfade = lauf({f"issues/{EPIC}/": [_teil(7, body="wartet auf #55")]})
    assert soll[0]["vorgaenger_extern_offen"] is True
    assert "repos/{owner}/{repo}/issues/55" in pfade


def test_unterissues_des_fremden_kindes_nicht_aus_dem_epic_repo(lauf):
    soll, pfade = lauf({
        f"issues/{EPIC}/": [_teil(5, repo=INFRA, offene_kinder=2), _teil(6, offene_kinder=1)],
        "issues/5/": [_teil(51, eltern=5)],  # gehoert zum eigenen #5, nicht zum Epic
        "issues/6/": [_teil(61, eltern=6)]})
    assert not any(p.startswith("issues/5/") for p in pfade)
    assert sorted((s.get("repo") or "", s["n"]) for s in soll) == [
        ("", 6), ("", 61), ("henemm-infra", 5)]
