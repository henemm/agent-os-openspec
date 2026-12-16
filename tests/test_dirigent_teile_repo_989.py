"""#989: Epic-Teile tragen ihr eigenes Repo (Epic-Abnahme merkt sich `repo#n`).

Spec: docs/specs/fast/epic-teile-repo-nummer-989.md (AC-1 bis AC-5).

Vertraege, die diese Tests festlegen:
- `dirigent._soll(root, epic)` markiert ein Sub-Issue aus einem anderen Repo als das Epic
  (`repository_url` gegen `parent_issue_url`, #982) mit `repo` (letztes Pfadstueck); eigene
  Teile tragen kein `repo`, auch wenn der GitHub-Name vom Ordnernamen abweicht.
- `dirigent_dienst._soll_von` und `dirigent_abschluss.anfordern` setzen das Epic-Repo nur ein,
  wenn das Teil kein `repo` hat.
- `teile` in `epic_abnahmen.json` ist eine Liste `repo#n` (Start der Epic-Abnahme und Start der
  Abschluss-Sitzung); alte Ablage mit reinen Zahlen gilt als `<Epic-Repo>#n`.

Alles ueber Attrappen: `next_suggestion._fetch_session` / `_gh_json` statt gh, herdr aus der
Welt von tests/test_dirigent_epic_916.py. Nur erfundene Repos und Nummern.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_abschluss_919 import AWelt  # noqa: E402
from test_dirigent_dienst_895 import JETZT  # noqa: E402
from test_dirigent_epic_916 import (EKEY, EPIC, MIN, NICHT_ERREICHT,  # noqa: E402
                                    REPO, _epic_laeuft)

ANDERES = "anderes-repo"


def _url(repo):
    return f"https://api.github.com/repos/beispiel-besitzer/{repo}"


def _sub(n, repo=None, state="closed"):
    i = {"number": n, "state": state, "labels": [], "body": "", "state_reason": None}
    if repo is not None:
        i["repository_url"] = _url(repo)
    return i


def _gh_attrappe(monkeypatch, subs_je_epic, epic_repo=REPO):
    """`next_suggestion` ohne gh: Sub-Issues aus `subs_je_epic`, keine offenen PRs. Wie bei
    echtem GitHub traegt jedes Sub-Issue mit `repository_url` die `parent_issue_url` des Epics
    (GitHub-Name `epic_repo`)."""
    import next_suggestion as ns

    def holen(gh, root, deadline, scope):
        eltern = f"{_url(epic_repo)}/issues/{scope['epic']}"
        return {"sub_issues": [dict(i, parent_issue_url=eltern) if "repository_url" in i
                               else dict(i) for i in subs_je_epic.get(scope["epic"], [])]}
    monkeypatch.setattr(ns, "_fetch_session", holen)
    monkeypatch.setattr(ns, "_gh_json", lambda gh, path, root, deadline: [])


class TWelt(AWelt):
    """Welt aus #916/#919, das Soll des Epics laeuft aber durch das echte `dirigent._soll`
    (gh-Attrappe mit `repository_url` je Teil)."""

    def __init__(self, tmp_path, monkeypatch, teile, epic_status="open", gh_name=REPO):
        # teile: Liste (repo, n); alle geschlossen. `gh_name`: Name des Epic-Repos auf GitHub
        # (kann vom Ordnernamen REPO abweichen); Teile mit repo == REPO tragen diesen Namen.
        status = {EPIC: epic_status}
        status.update({n: "closed" for _r, n in teile})
        self.subs = {EPIC: [_sub(n, gh_name if r == REPO else r) for r, n in teile]}
        super().__init__(tmp_path, monkeypatch, status=status, teile=())
        _gh_attrappe(monkeypatch, self.subs, gh_name)

    def _epic_soll(self, repo, epic):
        import dirigent
        return dirigent._soll(self.dd.repo_ordner(repo), int(epic))

    def teil_dazu(self, repo, n, state="closed"):
        self.subs[EPIC].append(_sub(n, repo, state))
        self.status[n] = state


# --- AC-1: Teil traegt sein Repo ------------------------------------------------------------

def test_ac1_soll_traegt_repo_aus_repository_url(monkeypatch):
    """GIVEN ein Epic mit Sub-Issues aus dem Epic-Repo, aus einem anderen Repo und eins ohne
    `repository_url`
    WHEN `dirigent._soll` das Soll ermittelt
    THEN traegt das fremde Teil das andere Repo; das eigene und das ohne Angabe tragen kein
    Feld `repo` (der Aufrufer setzt den Ordnernamen ein)."""
    import dirigent
    _gh_attrappe(monkeypatch, {EPIC: [_sub(5, REPO), _sub(6, ANDERES), _sub(7)]})
    soll = {s["n"]: s for s in dirigent._soll(f"~/{REPO}", EPIC)}
    assert set(soll) == {5, 6, 7}
    assert soll[6].get("repo") == ANDERES
    assert "repo" not in soll[5]
    assert "repo" not in soll[7]


@pytest.mark.parametrize("gh_name", ["beispiel_repo", "Beispiel-Repo"])
def test_ac1_f001_eigenes_teil_ohne_repo_bei_abweichendem_github_namen(monkeypatch, gh_name):
    """GIVEN Ordner `beispiel-repo`, das Repo heisst auf GitHub anders (`gh_name`), ein Teil
    aus dem Epic-Repo und eins aus einem anderen Repo
    WHEN `dirigent._soll` und `_soll_von` das Soll ermitteln
    THEN traegt das eigene Teil kein `repo` aus GitHub, im Auftrag den Ordnernamen; das fremde
    Teil sein Repo."""
    import dirigent
    import dirigent_dienst as dd
    _gh_attrappe(monkeypatch, {EPIC: [_sub(5, gh_name), _sub(6, ANDERES)]}, gh_name)
    soll = {s["n"]: s for s in dirigent._soll(f"~/{REPO}", EPIC)}
    assert "repo" not in soll[5]
    assert soll[6]["repo"] == ANDERES
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: f"~/{repo}")
    soll = {s["n"]: s for s in dd._soll_von({"art": "epic", "repo": REPO, "epic": EPIC})}
    assert soll[5]["repo"] == REPO and soll[6]["repo"] == ANDERES


def test_ac1_soll_von_behaelt_fremdes_repo(monkeypatch):
    """GIVEN das Soll eines Epic-Auftrags mit einem Teil aus einem anderen Repo
    WHEN der Dienst das Soll des Auftrags bildet (`_soll_von`)
    THEN behaelt das Teil sein Repo; nur das Teil ohne `repo` bekommt das Epic-Repo."""
    import dirigent_dienst as dd
    _gh_attrappe(monkeypatch, {EPIC: [_sub(5, ANDERES), _sub(6)]})
    monkeypatch.setattr(dd, "repo_ordner", lambda repo: f"~/{repo}")
    soll = {s["n"]: s for s in dd._soll_von({"art": "epic", "repo": REPO, "epic": EPIC})}
    assert soll[5]["repo"] == ANDERES
    assert soll[6]["repo"] == REPO


# --- AC-2: gleiche Nummer aus anderem Repo loest neue Runde aus ------------------------------

def test_ac2_neues_teil_gleiche_nummer_anderes_repo_neue_epic_abnahme(tmp_path, monkeypatch):
    """GIVEN Runde `nicht_erreicht` mit gemerktem Teil `<epic-repo>#5`, alle Teile fertig
    WHEN ein Teil `<anderes-repo>#5` (geschlossen) dazukommt
    THEN startet eine neue Epic-Abnahme."""
    w = TWelt(tmp_path, monkeypatch, teile=[(REPO, 5), (REPO, 6)])
    t, pane = _epic_laeuft(w)
    w.ergebnis(EPIC, NICHT_ERREICHT, t + MIN)
    w.panes[pane] = "done"
    assert w.lauf(t + 10 * MIN) == 0
    assert w.epic_ablage()[EKEY]["status"] == "nicht_erreicht"
    assert len(w.epic_starts()) == 1
    w.teil_dazu(ANDERES, 5)
    assert w.lauf(t + 15 * MIN) == 0
    assert w.lauf(t + 20 * MIN) == 0
    assert len(w.epic_starts()) == 2
    assert not w.fragen()


# --- AC-3: alte Ablage mit reinen Zahlen ---------------------------------------------------

def test_ac3_alte_ablage_reine_zahlen_keine_neue_runde(tmp_path, monkeypatch):
    """GIVEN eine alte Ablage `nicht_erreicht` mit `teile` als reine Zahlen und unveraenderte
    Teile des Epic-Repos
    WHEN der Dienst laeuft
    THEN startet keine neue Epic-Abnahme."""
    w = TWelt(tmp_path, monkeypatch, teile=[(REPO, 5), (REPO, 6)])
    w.ordner.mkdir(parents=True, exist_ok=True)
    (w.ordner / "epic_abnahmen.json").write_text(json.dumps(
        {EKEY: {"status": "nicht_erreicht", "gestartet": JETZT - 20 * MIN,
                "ergebnis_um": JETZT - 10 * MIN, "teile": [5, 6]}}))
    w.epic()
    for i in range(0, 3):
        assert w.lauf(JETZT + i * 5 * MIN) == 0
    assert not w.epic_starts()
    assert w.epic_ablage()[EKEY]["status"] == "nicht_erreicht"


@pytest.mark.parametrize("gh_name", ["beispiel_repo", "Beispiel-Repo"])
def test_ac3_f001_alte_ablage_abweichender_github_name_keine_neue_runde(tmp_path, monkeypatch,
                                                                         gh_name):
    """GIVEN Ordner `beispiel-repo` mit anderem GitHub-Namen, alte Ablage `nicht_erreicht` mit
    reinen Zahlen, unveraenderte Teile des Epic-Repos
    WHEN der Dienst laeuft
    THEN startet keine neue Epic-Abnahme."""
    w = TWelt(tmp_path, monkeypatch, teile=[(REPO, 5), (REPO, 6)], gh_name=gh_name)
    w.ordner.mkdir(parents=True, exist_ok=True)
    (w.ordner / "epic_abnahmen.json").write_text(json.dumps(
        {EKEY: {"status": "nicht_erreicht", "gestartet": JETZT - 20 * MIN,
                "ergebnis_um": JETZT - 10 * MIN, "teile": [5, 6]}}))
    w.epic()
    for i in range(0, 3):
        assert w.lauf(JETZT + i * 5 * MIN) == 0
    assert not w.epic_starts()
    assert w.epic_ablage()[EKEY]["status"] == "nicht_erreicht"


# --- AC-4: Ablage als Liste repo#n ---------------------------------------------------------

def test_ac4_epic_abnahme_schreibt_teile_als_repo_nummer(tmp_path, monkeypatch):
    """GIVEN ein Epic mit Teilen aus zwei Repos (alle fertig)
    WHEN die Epic-Abnahme startet
    THEN steht `teile` als Liste `repo#n` in der Ablage."""
    w = TWelt(tmp_path, monkeypatch, teile=[(REPO, 951), (ANDERES, 952)])
    _epic_laeuft(w)
    teile = w.epic_ablage()[EKEY]["teile"]
    assert sorted(teile) == sorted([f"{REPO}#951", f"{ANDERES}#952"])


def test_ac4_abschluss_sitzung_schreibt_teile_als_repo_nummer(tmp_path, monkeypatch):
    """GIVEN ein geschlossenes Epic mit Teilen aus zwei Repos ohne bisherige Epic-Abnahme
    WHEN die Abschluss-Sitzung (per Befehl angefordert) startet
    THEN steht `teile` als Liste `repo#n` in der Ablage."""
    import dirigent
    w = TWelt(tmp_path, monkeypatch, teile=[(REPO, 951), (ANDERES, 952)],
              epic_status="closed")
    w.epic()
    assert dirigent.main(["dirigent.py", "abschluss", EKEY]) == 0
    for i in (0, 1, 2):
        assert w.lauf(JETZT + i * 10 * MIN) == 0
    assert len(w.abschluss_starts()) == 1
    teile = w.epic_ablage()[EKEY]["teile"]
    assert sorted(teile) == sorted([f"{REPO}#951", f"{ANDERES}#952"])


# --- AC-5: fremdes Teil mit offener Abnahme --------------------------------------------------

def test_ac5_fremdes_teil_abnahme_offen_anfordern_abgelehnt(tmp_path, monkeypatch):
    """GIVEN ein Epic mit fremdem Teil `<anderes-repo>#952`, dessen Abnahme unter seinem Repo
    noch laeuft
    WHEN die Abschluss-Sitzung angefordert wird
    THEN wird die Anforderung mit „Teile nicht fertig“ abgelehnt."""
    w = TWelt(tmp_path, monkeypatch, teile=[(REPO, 951), (ANDERES, 952)],
              epic_status="closed")
    w.epic()
    pfad = w.da.ablage_pfad()
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(
        {f"{ANDERES}#952": {"status": "laeuft", "versuche": 1, "seit": JETZT - MIN,
                            "gestartet": JETZT - MIN}}))
    ok, grund = w.dab.anfordern(EKEY, JETZT)
    assert ok is False
    assert grund.startswith("Teile nicht fertig"), grund
    assert "abschluss" not in (w.epic_ablage().get(EKEY) or {})
