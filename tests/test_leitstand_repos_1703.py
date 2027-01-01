"""Startbare Teile aller Repos aus `openspec.projekt` (#1703): ein Leitstand mit drei Repos.

Hook-Laeufe als echter Prozess gegen `hc`- und `gh`-Attrappen (Aufbau aus #1560); die
`gh`-Attrappe antwortet je abgefragtem Repo und bricht fuer unbekannte Repos ab (404).
"""

import json

from test_leitstand_auslasten_1560 import CLAUDE, EPIC, FREIGEGEBEN, AuslastWelt, lw, welt  # noqa: F401

LEITSTAND = {"openspec.rolle": "leitstand", "openspec.projekt": "mein-projekt,repo-b,repo-c"}
GH = """#!/bin/sh
echo "$2" >> "$FAKE/gh-args"
repo=${2#repos/\\{owner\\}/}
repo=${repo%%/issues*}
cat "$FAKE/gh-$repo.json"
"""


def _repos(welt, **repos):
    """Je Repo (Schluessel mit `_` statt `-`, `eigen` = Arbeitsordner) die offenen Issues."""
    gh = welt.home / ".local" / "bin" / "gh"
    gh.write_text(GH)
    welt.fake.mkdir(parents=True, exist_ok=True)
    for schluessel, issues in repos.items():
        datei = "{repo}" if schluessel == "eigen" else schluessel.replace("_", "-")
        repo = "mein-projekt" if schluessel == "eigen" else datei
        url = f"https://api.github.com/repos/demo/{repo}/issues/{{}}".format
        (welt.fake / f"gh-{datei}.json").write_text("".join(json.dumps({
            "number": n, "labels": labels, "url": url(n),
            "parent_issue_url": url(parent) if parent else None,
        }) + "\n" for n, labels, parent in issues))


def _epic(*teile, frei=True):
    labels = [EPIC, FREIGEGEBEN] if frei else [EPIC]
    return [(4, labels, None)] + [(n, [], 4) for n in teile]


def _leitstand(welt):
    welt.setze("lokal", "t1", labels=LEITSTAND)
    welt.setze("lokal", "t5", labels=CLAUDE)


def test_startbare_teile_aller_drei_repos_mit_repo_name(welt):
    _leitstand(welt)
    _repos(welt, eigen=_epic(frei=False), repo_b=_epic(7), repo_c=_epic(7, 9))
    code, _, err = welt.ende(welt.start(event="SessionStart"))
    assert code == 2 and "Auslastungsprüfung" in err
    assert "startbar: repo-b#7, repo-c#7, repo-c#9" in err
    aufrufe = (welt.fake / "gh-args").read_text().split()
    assert len(aufrufe) == 3  # das eigene Repo steht in der Liste und wird nicht doppelt gefragt


def test_sitzung_belegt_die_nummer_nur_in_ihrem_repo(welt, lw, monkeypatch, tmp_path):  # noqa: F811
    _repos(welt, eigen=_epic(7), repo_b=_epic(7), repo_c=_epic(7))
    monkeypatch.setenv("PATH", welt.umgebung["PATH"])
    monkeypatch.setenv("FAKE", str(welt.fake))
    monkeypatch.chdir(welt.projekt)
    sitzungen = {"": {"t5": {"name": "#7 Bau", "cwd": str(tmp_path / "repo-b" / ".claude/worktrees/x")}}}
    sig = lw.startbar_signatur(sitzungen, ["repo-b", "repo-c"])
    assert lw.startbar_zeile(sig) == "startbar: mein_projekt#7, repo-c#7"  # Ordner mein_projekt


def test_drei_repos_ohne_startbares_teil_wecken_nicht(welt):
    welt.umgebung["OPENSPEC_LEITSTAND_AUSLASTUNG"] = "1"
    _leitstand(welt)
    _repos(welt, eigen=_epic(frei=False), repo_b=_epic(7, frei=False), repo_c=_epic())
    p = welt.start(event="SessionStart")
    welt.still(p, 30)
    gefragt = (welt.fake / "gh-args").read_text()
    assert "repo-b/issues" in gefragt and "repo-c/issues" in gefragt


def test_unlesbares_repo_verdeckt_die_anderen_nicht(welt):
    _leitstand(welt)
    _repos(welt, eigen=_epic(frei=False), repo_c=_epic(9))  # repo-b: 404
    code, _, err = welt.ende(welt.start(event="SessionStart"))
    assert code == 2
    assert "startbar: repo-c#9" in err and "nicht lesbar: repo-b" in err


def test_fremde_zeichen_im_label_werden_nicht_abgefragt(lw):  # noqa: F811
    ich = {"labels": {"openspec.projekt": "repo-b, ../x, a b, repo-c?per_page=1,.."}}
    assert lw.repo_namen(ich) == ["repo-b"]
