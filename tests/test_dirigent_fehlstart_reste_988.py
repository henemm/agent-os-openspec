"""#988: Reste aus der Gegenpruefung zu #981 (Fehlstart).

Spec: docs/specs/fast/fix-988-dirigent-fehlstart-reste.md (AC-1 bis AC-5).

AC-1/AC-2 laufen ueber den ganzen Dienstlauf mit der Test-Welt aus #966/#981 (Test-gh,
Test-herdr): zwei Fehlstarts sperren das Issue. AC-3/AC-4 pruefen den Eintrag in `stand.json`.
AC-5 prueft die Befehlsbeschreibung `core/commands/dirigent.md` und den daraus erzeugten Skill.

Vertraege, die diese Tests festlegen:
- Solange ein Issue des Auftrags nach dem zweiten Fehlstart gesperrt ist, laeuft die
  Stillstands-Uhr nicht; sie beginnt nach `dirigent.py fehlstart frei` neu.
- Gesperrte Issues (`dirigent_fehlstart.gesperrt(repo, n)`) fehlen in `als_naechstes`;
  die Sperre gilt je Repo.
- Ablage `fehlstart.json` (#981): `<repo>#<n>` -> {repo, n, rechner, pane, ts, fehl, gesperrt,
  auszug}.

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT as JETZT_895, _umgebung  # noqa: E402
from test_dirigent_fehlstart_981 import (NR, _rechner, _stoerungen, _welt,  # noqa: E402
                                         _zweimal)
from test_dirigent_registrierung_966 import JETZT, MIN, REPO, Welt  # noqa: E402


# --- Hilfen ------------------------------------------------------------------------------

def _fragen(w: Welt) -> list:
    """Alle Fragesitzungen (herdr `pane run` mit dem Fragetext) als Text."""
    aufrufe = [json.loads(z) for z in w.herdr_log.read_text().splitlines() if z.strip()]
    return [t for t in (" ".join(a) for a in aufrufe if "pane" in a and "run" in a)
            if "Frage des Dirigenten" in t]


def _stillstand(w: Welt) -> list:
    return [f for f in _fragen(w) if "stillstand" in f]


def _kein_start(monkeypatch) -> None:
    """Planung ohne Aktion: der Auftrag steht (z. B. kein Platz), wie in #943."""
    import dirigent
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [])


def _stand(ordner: Path) -> dict:
    pfad = ordner / "stand.json"
    assert pfad.is_file(), "stand.json fehlt"
    return json.loads(pfad.read_text())


def _schluessel(dd, repo: str) -> str:
    return next(a["schluessel"] for a in dd.auftrag_list() if a.get("repo") == repo)


# --- AC-1: gesperrtes Issue -> nur start_gescheitert, kein Stillstand --------------------

def test_ac1_gesperrt_kein_stillstand(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _zweimal(w)  # zweiter Fehlstart bei Minute 12: Sperre und Stoerung
    for minute in (14, 20, 28, 30, 40, 60, 90):
        w.lauf(JETZT + minute * MIN)
    stoerungen = _stoerungen(w)
    assert any("start_gescheitert" in k for k in stoerungen), stoerungen
    assert not any("stillstand" in k for k in stoerungen), \
        f"keine Stoerung stillstand, solange das Issue gesperrt ist: {list(stoerungen)}"
    assert _stillstand(w) == [], "keine Fragesitzung zum Stillstand"
    assert len(_fragen(w)) == 1, f"genau eine Fragesitzung (start_gescheitert): {_fragen(w)}"
    assert len(w.starts(f"#{NR}")) == 2, "gesperrt: kein dritter Start"


# --- AC-2: nach dem Aufheben beginnt die 15-Minuten-Uhr neu -----------------------------

def test_ac2_uhr_beginnt_nach_freigabe_neu(tmp_path, monkeypatch):
    import dirigent
    w = _welt(tmp_path, monkeypatch)
    _zweimal(w)
    for minute in (14, 20, 30, 45):  # Sperre: die Uhr laeuft nicht
        w.lauf(JETZT + minute * MIN)
    assert _stillstand(w) == [], "waehrend der Sperre kein Stillstand"
    assert dirigent.main(["dirigent.py", "fehlstart", "frei", f"{REPO}#{NR}"]) == 0
    _kein_start(monkeypatch)  # der Auftrag steht weiter
    t0 = JETZT + 47 * MIN  # erster Lauf ohne Sperre
    for t in (t0, t0 + 5 * MIN, t0 + 10 * MIN, t0 + 14 * MIN):
        w.lauf(t)
        assert _stillstand(w) == [], \
            f"Minute {(t - t0) / MIN:.0f} nach dem ersten Lauf ohne Sperre: noch kein Stillstand"
    assert not any("stillstand" in k for k in _stoerungen(w))
    w.lauf(t0 + 15 * MIN)
    assert len(_stillstand(w)) == 1, "15 Minuten nach dem ersten Lauf ohne Sperre: Stillstand"
    assert any("stillstand" in k for k in _stoerungen(w))


# --- AC-3: gesperrtes Issue fehlt in als_naechstes, das bereite bleibt -------------------

def test_ac3_gesperrt_fehlt_in_als_naechstes(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _zweimal(w)
    # Epic mit #NR (gesperrt) und #NR+1 (bereit, ohne Sitzung)
    w.dd.auftrag_remove(w.dd.auftrag_list()[0]["schluessel"])
    w.issue(4700)
    w.issue(NR + 1)
    teile = [{"n": n, "status": "open", "labels": [], "vorgaenger": [], "pr_offen": False}
             for n in (NR, NR + 1)]
    monkeypatch.setattr(w.dd, "epic_soll", lambda repo, epic: [dict(t) for t in teile])
    w.dd.auftrag_add(REPO, ["#4700"])
    _kein_start(monkeypatch)
    w.agents(_rechner(w), [])
    w.lauf(JETZT + 20 * MIN)
    stand = _stand(w.ordner)
    eintrag = stand[_schluessel(w.dd, REPO)]
    naechste = [str(x) for x in eintrag["als_naechstes"]]
    assert f"{REPO}#{NR + 1}" in naechste, f"das bereite Issue bleibt: {naechste}"
    assert f"{REPO}#{NR}" not in naechste, f"das gesperrte Issue fehlt: {naechste}"


# --- AC-4: Sperre gilt je Repo --------------------------------------------------------

@pytest.fixture
def _kein_gh_kommentar(monkeypatch):
    import dirigent_dienst
    monkeypatch.setattr(dirigent_dienst, "issue_kommentar", lambda repo, n, text: (True, "ok"))


def test_ac4_gleiche_nummer_anderes_repo_bleibt(tmp_path, monkeypatch, _kein_gh_kommentar):
    import herdr_bridge
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={5: "open", 6: "open"})
    monkeypatch.setattr(herdr_bridge, "start_session_remote", lambda *a, **k: (True, "ok"))
    _kein_start(monkeypatch)
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "fehlstart.json").write_text(json.dumps({"repo-alpha#5": {
        "repo": "repo-alpha", "n": 5, "rechner": "iMac", "pane": None, "ts": JETZT_895 - 600,
        "fehl": 2, "gesperrt": True, "auszug": "Beispielmeldung"}}))
    dd.auftrag_add("repo-alpha", ["#5", "#6"])
    dd.auftrag_add("repo-beta", ["#5", "#6"])
    dd.run(jetzt=JETZT_895)
    stand = _stand(ordner)
    alpha = [str(x) for x in stand[_schluessel(dd, "repo-alpha")]["als_naechstes"]]
    beta = [str(x) for x in stand[_schluessel(dd, "repo-beta")]["als_naechstes"]]
    assert "repo-beta#5" in beta, f"im anderen Repo nicht gesperrt: {beta}"
    assert "repo-alpha#5" not in alpha, f"im gesperrten Repo fehlt es: {alpha}"


# --- AC-5: Doku nennt enabledPlugins: false beim Fehlstart --------------------------------

def _fehlstart_zeilen(text: str) -> list:
    return [z for z in text.splitlines() if "fehlstart" in z.lower()]


def test_ac5_doku_nennt_enabled_plugins_false():
    import sync_skills
    befehl = (REPO_ROOT / "core" / "commands" / "dirigent.md").read_text()
    zeilen = _fehlstart_zeilen(befehl)
    assert zeilen, "dirigent.md hat einen Abschnitt zum Fehlstart"
    treffer = [z for z in zeilen if "enabledPlugins: false" in z]
    assert treffer, f"der Fehlstart-Abschnitt nennt `enabledPlugins: false`: {zeilen}"
    skill = (REPO_ROOT / "skills" / "dirigent" / "SKILL.md").read_text()
    for z in treffer:
        assert z in skill, "der erzeugte Skill enthaelt denselben Hinweis"
    assert "dirigent" not in sync_skills.check(), "Skill ist aus dirigent.md neu erzeugt"
