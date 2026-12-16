"""#1026: Abnahme findet das juengste Release unabhaengig von der Versionsnummer.

Spec: docs/specs/fast/abnahme-release-abfrage-1026.md (AC-1 bis AC-4).

`letztes_release` fragt per `gh api graphql` die Releases nach Erstellzeit absteigend ab
(`orderBy: {field: CREATED_AT, direction: DESC}`) und liefert das groesste `publishedAt`
der Nicht-Entwuerfe. gh-Antworten sind Attrappen ueber `dirigent_abnahme._gh`.
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent_abnahme as da  # noqa: E402
from test_dirigent_abnahme_915 import MIN, Welt, _pr  # noqa: E402
from test_dirigent_dienst_895 import JETZT  # noqa: E402

ECHT = da.letztes_release


def _t(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def _antwort(knoten=None, fehler=None, code=0):
    daten = {"data": {"repository": {"releases": {"nodes": list(knoten or [])}}}}
    if fehler:
        daten = {"data": None, "errors": [{"message": fehler}]}
    return subprocess.CompletedProcess([], code, stdout=json.dumps(daten),
                                       stderr="gh kaputt" if code else "")


def _attrappe(monkeypatch, res):
    aufrufe = []

    def gh(args, repo):
        aufrufe.append(list(args))
        return res
    monkeypatch.setattr(da, "_gh", gh)
    return aufrufe


def _rel(zeit, entwurf=False):
    return {"publishedAt": zeit, "isDraft": entwurf}


# --- AC-1: sortierte Abfrage, juengstes Release ---------------------------------

def test_ac1_fragt_sortiert_ab_und_liefert_juengstes(monkeypatch):
    aufrufe = _attrappe(monkeypatch, _antwort([_rel("2026-12-16T16:12:48Z"),
                                               _rel("2026-12-16T10:00:00Z")]))
    assert ECHT("demo-repo") == _t("2026-12-16T16:12:48Z")
    assert len(aufrufe) == 1
    args = " ".join(aufrufe[0])
    assert aufrufe[0][:2] == ["api", "graphql"]
    assert "CREATED_AT" in args and "DESC" in args
    assert "publishedAt" in args and "isDraft" in args
    assert "per_page" not in args


# --- AC-2: Entwuerfe zaehlen nicht, groesstes publishedAt gewinnt ---------------

def test_ac2_entwurf_ignoriert_spaeter_veroeffentlichtes_gewinnt(monkeypatch):
    _attrappe(monkeypatch, _antwort([
        _rel("2026-12-17T09:00:00Z", entwurf=True),
        _rel("2026-12-16T12:00:00Z"),
        _rel("2026-12-16T15:00:00Z"),  # aelter erstellt, spaeter veroeffentlicht
        _rel(None, entwurf=True),
    ]))
    assert ECHT("demo-repo") == _t("2026-12-16T15:00:00Z")


# --- AC-3: kein veroeffentlichtes Release ---------------------------------------

def test_ac3_ohne_release_none(monkeypatch):
    _attrappe(monkeypatch, _antwort([]))
    assert ECHT("demo-repo") is None


def test_ac3_nur_entwuerfe_none(monkeypatch):
    _attrappe(monkeypatch, _antwort([_rel(None, entwurf=True),
                                     _rel("2026-12-16T12:00:00Z", entwurf=True)]))
    assert ECHT("demo-repo") is None


# --- AC-4: Abfrage scheitert ----------------------------------------------------

def test_ac4_graphql_fehler_wird_ausnahme(monkeypatch):
    _attrappe(monkeypatch, _antwort(fehler="Could not resolve to a Repository"))
    try:
        ECHT("demo-repo")
    except RuntimeError as exc:
        assert "Could not resolve" in str(exc)
    else:
        raise AssertionError("GraphQL-Fehler muss als Ausnahme gemeldet werden")


def _vorpruefung_mit(tmp_path, monkeypatch, res):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    monkeypatch.setattr(da, "letztes_release", ECHT)
    _attrappe(monkeypatch, res)
    w.kette(888, 889)
    assert w.lauf(JETZT) == 0
    w.prs[888] = [_pr(um=JETZT - 60 * MIN)]
    w.release_yml = True
    w.status[888] = "closed"
    assert w.lauf(JETZT + 10 * MIN) == 0
    return w


def _nichts_passiert(w):
    assert not w.abnahmen() and not w.oeffnen and not w.gesendet
    e = w.eintrag()
    assert e["status"] == "geschlossen" and not e.get("versuche")
    zeilen = w.zeilen("abnahme_vorpruefung")
    assert zeilen and zeilen[-1]["ergebnis"].startswith("fehler")


def test_ac4_graphql_fehler_vorpruefung_zaehlt_nicht(tmp_path, monkeypatch):
    w = _vorpruefung_mit(tmp_path, monkeypatch, _antwort(fehler="kaputt"))
    _nichts_passiert(w)


def test_ac4_gh_fehler_vorpruefung_zaehlt_nicht(tmp_path, monkeypatch):
    w = _vorpruefung_mit(tmp_path, monkeypatch, _antwort(code=1))
    _nichts_passiert(w)


def test_fehlendes_release_bleibt_befund(tmp_path, monkeypatch):
    """Was sich nicht aendern darf: kein Release 30 Minuten nach dem Merge ist ein Befund."""
    w = _vorpruefung_mit(tmp_path, monkeypatch, _antwort([]))
    assert w.oeffnen  # nicht erreicht: Issue wird wieder geoeffnet
