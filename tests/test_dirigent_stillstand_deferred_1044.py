"""#1044: Kein Stillstand, wenn alles Offene zurueckgestellt ist.

Spec: docs/specs/fast/fix-1044-stillstand-deferred.md (AC-1, AC-2).

`_bereit` startet Issues mit Label `status:deferred` nicht; `_steht` darf sie daher nicht
als offene Aufgabe zaehlen. Ganzer Dienstlauf mit der Test-Welt aus #943 (kein Start,
Test-herdr). Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _umgebung  # noqa: E402
from test_dirigent_po_943 import (  # noqa: E402
    MIN, _herdr_attrappen, _starts_mit_pane, _stillstand_fragen, _stoerungen)

REPO = "beispiel-repo"
DEFERRED = "status:deferred"


def _welt(tmp_path, monkeypatch, tabelle: dict):
    """tabelle: {n: (status, [labels])}; kein Start (Plan leer), Auftrag mit allen Nummern."""
    import dirigent
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch,
                                 status={n: st for n, (st, _l) in tabelle.items()})
    monkeypatch.setattr(dd, "issue_status", lambda repo, n: {
        "status": tabelle[int(n)][0], "pr_offen": False, "labels": list(tabelle[int(n)][1])})
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [])
    dd.auftrag_add(REPO, [f"#{n}" for n in tabelle])
    aufrufe = _starts_mit_pane(monkeypatch)
    _herdr_attrappen(monkeypatch)
    return dd, ordner, aufrufe


def _laeufe(dd):
    for minuten in (0, 15, 20, 40):
        assert dd.run(jetzt=JETZT + minuten * MIN) == 0


def test_ac1_nur_zurueckgestelltes_offen_kein_stillstand(tmp_path, monkeypatch):
    dd, ordner, aufrufe = _welt(tmp_path, monkeypatch, {
        7101: ("closed", []), 7102: ("open", [DEFERRED]), 7103: ("open", [DEFERRED])})
    _laeufe(dd)
    assert _stillstand_fragen(aufrufe) == [], "nur Zurueckgestelltes offen: kein Stillstand"
    assert not any("stillstand" in k for k in _stoerungen(ordner))


def test_ac2_weiteres_offenes_teil_genau_ein_stillstand(tmp_path, monkeypatch):
    dd, ordner, aufrufe = _welt(tmp_path, monkeypatch, {
        7101: ("closed", []), 7102: ("open", [DEFERRED]), 7104: ("open", [])})
    _laeufe(dd)
    assert len(_stillstand_fragen(aufrufe)) == 1, "offenes Teil daneben: genau ein Stillstand"
