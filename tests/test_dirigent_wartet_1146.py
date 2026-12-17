"""#1146: Wartende Sitzung ist kein Fehlstart.

Spec: docs/specs/fast/fix-1146-wartende-sitzung.md (AC-1 bis AC-7).

Vertraege, die diese Tests festlegen:
- `dirigent.vorgaenger_refs(text)` liest die Verweise auf Vorgaenger (Liste von (Repo, Nummer))
  fuer Epic und Kette: „wartet auf #N“, „blocked by #N“ und „Voraussetzung(en): #N ...“.
- Laeuft in der gestarteten Sitzung ein Hintergrundbefehl, beginnt die Fehlstart-Frist neu
  (Vermerk `ts` = jetzt), auch vor Ablauf der Frist; Dienst und Probelauf urteilen gleich.

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_dirigent_doppelstart_938 as t938  # noqa: E402
import test_dirigent_fehlstart_981 as t981  # noqa: E402
import test_dirigent_probe_1062 as t1062  # noqa: E402

from test_dirigent_registrierung_966 import JETZT, MIN  # noqa: E402

TRENNER = "─" * 30
SCHIRM_HINTERGRUND = ("Verlauf\n" + TRENNER + "\n❯ \n" + TRENNER
                      + "\n  ⏵⏵ auto mode on · 1 shell · ↓ to manage\n")


# --- AC-1: Epic-Teil mit „Voraussetzung: #N“ -------------------------------------------

def test_ac1_epic_voraussetzung_im_epic(tmp_path, monkeypatch):
    t938._Gh(monkeypatch, "Voraussetzung: #21", {}, epic_kinder=[(21, "open")])
    assert t938._plan_soll(tmp_path) == [21]


def test_ac1_epic_voraussetzung_im_epic_geschlossen(tmp_path, monkeypatch):
    t938._Gh(monkeypatch, "Voraussetzung: #21", {}, epic_kinder=[(21, "closed")])
    assert t938._plan_soll(tmp_path) == [20]


def test_ac1_epic_voraussetzung_ausserhalb(tmp_path, monkeypatch):
    gh = t938._Gh(monkeypatch, "Voraussetzung: #30", {"repos/{owner}/{repo}/issues/30": "open"})
    assert t938._plan_soll(tmp_path) == []
    gh.zustaende["repos/{owner}/{repo}/issues/30"] = "closed"
    assert t938._plan_soll(tmp_path) == [20]


# --- AC-2: Kettenglied mit „**Voraussetzung:** #N“ --------------------------------------

def test_ac2_kette_voraussetzung_fett(monkeypatch):
    soll, starts, aufrufe = t938._kette(monkeypatch, "Text\n**Voraussetzung:** #30\n", True)
    assert aufrufe == [("", 30)]
    assert soll[0].get("vorgaenger_extern_offen") is True
    assert soll[0].get("vorgaenger_extern") == [f"{t938.REPO}#30"]
    assert starts == []


def test_ac2_kette_voraussetzung_mit_repo(monkeypatch):
    soll, starts, aufrufe = t938._kette(monkeypatch, "Voraussetzung: anderes-repo#7", True)
    assert aufrufe == [("anderes-repo", 7)]
    assert soll[0].get("vorgaenger_extern") == ["anderes-repo#7"]
    assert starts == []


def test_ac2_kette_voraussetzung_geschlossen_startet(monkeypatch):
    soll, starts, _ = t938._kette(monkeypatch, "**Voraussetzung:** #30", False)
    assert not soll[0].get("vorgaenger_extern_offen")
    assert starts == [20]


# --- AC-3 / AC-4: welche Verweise zaehlen ---------------------------------------------

def test_ac3_mehrere_voraussetzungen():
    import dirigent
    text = ("Voraussetzungen: #69 (Datenmodell) + #70 (Schnittstelle)\n\n"
            "Spaeter im Text: siehe auch #71 und #72.")
    assert dirigent.vorgaenger_refs(text) == [("", 69), ("", 70)]
    assert dirigent.vorgaenger_refs("Voraussetzungen: #5, #6 und andere#7") == \
        [("", 5), ("", 6), ("andere", 7)]
    assert dirigent.vorgaenger_refs("**Voraussetzungen:** #8 und #9. Danach #10.") == \
        [("", 8), ("", 9)]


def test_ac3_bisherige_formen_unveraendert():
    import dirigent
    assert dirigent.vorgaenger_refs("wartet auf #30, blocked by owner/repo#4") == \
        [("", 30), ("owner/repo", 4)]


def test_ac4_keine_voraussetzung():
    import dirigent
    for text in ("Keine Voraussetzung. Teil von #1060",
                 "Keine offene Voraussetzung (#1066 ist fertig)",
                 "Die frühere Voraussetzung #1085 entfällt"):
        assert dirigent.vorgaenger_refs(text) == [], text


# --- AC-5 / AC-6: Dienst schont Sitzung mit Hintergrundbefehl --------------------------

def _vermerk(w):
    daten = json.loads((w.ordner / "fehlstart.json").read_text())
    return daten[f"{t981.REPO}#{t981.NR}"]


def test_ac5_hintergrund_haelt_sitzung_offen(tmp_path, monkeypatch):
    w = t981._welt(tmp_path, monkeypatch)
    t981._gestartet(w, JETZT)
    t981._sitzung(w, status="idle")
    monkeypatch.setenv("FAKE_BILDSCHIRM", SCHIRM_HINTERGRUND)
    w.lauf(JETZT + 6 * MIN)
    assert t981._offen(w), "Sitzung mit Hintergrundbefehl bleibt offen"
    assert t981._fehlstarts(w) == []
    assert len(w.starts(f"#{t981.NR}")) == 1
    assert float(_vermerk(w)["ts"]) == JETZT + 6 * MIN, "die Frist beginnt neu"
    assert int(_vermerk(w).get("fehl") or 0) == 0


def test_ac5_ohne_hintergrund_wie_bisher(tmp_path, monkeypatch):
    w = t981._welt(tmp_path, monkeypatch)
    t981._gestartet(w, JETZT)
    t981._sitzung(w, status="idle")
    w.lauf(JETZT + 6 * MIN)
    assert len(t981._fehlstarts(w)) == 1
    assert not t981._offen(w)


def test_ac6_nach_hintergrund_volle_neue_frist(tmp_path, monkeypatch):
    w = t981._welt(tmp_path, monkeypatch)
    t981._gestartet(w, JETZT)
    t981._sitzung(w, status="idle")
    monkeypatch.setenv("FAKE_BILDSCHIRM", SCHIRM_HINTERGRUND)
    w.lauf(JETZT + 4 * MIN)  # Frist noch nicht abgelaufen, Hintergrund laeuft
    assert float(_vermerk(w)["ts"]) == JETZT + 4 * MIN
    monkeypatch.setenv("FAKE_BILDSCHIRM", t981.BILDSCHIRM)
    w.lauf(JETZT + 6 * MIN)
    w.lauf(JETZT + 8 * MIN)
    assert t981._offen(w), "erst nach einer vollen neuen Frist"
    assert t981._fehlstarts(w) == []
    w.lauf(JETZT + 10 * MIN)
    assert len(t981._fehlstarts(w)) == 1
    assert not t981._offen(w)


# --- AC-7: Probelauf urteilt gleich ---------------------------------------------------

def test_ac7_probelauf_nennt_keinen_fehlstart(tmp_path, monkeypatch, capsys):
    import dirigent_fehlstart
    import herdr_bridge
    import lage_uebersicht as lu
    w = t1062.Welt(tmp_path, monkeypatch, [t1062._teil(86)])
    t1062._sperre_86(w, fehl=1, gesperrt=False)
    w.sitzung("alpha", t1062._agent("pf", None, "idle", label="#86"))
    monkeypatch.setattr(herdr_bridge, "pane_lesen", lambda *a, **k: ("idle", "> "))
    monkeypatch.setattr(lu, "bildschirm", lambda *a, **k: SCHIRM_HINTERGRUND)
    monkeypatch.setattr(dirigent_fehlstart, "_registriert", lambda *a: False)
    t1062._altern(w.ordner)
    vorher = t1062._abbild(w.ordner)
    code, out, _err = t1062._probe(capsys)
    assert code == 0, out
    assert t1062._abbild(w.ordner) == vorher
    assert "Start nicht angenommen" not in out, out
    assert "zwei Fehlstarts" not in out, out
    assert "#86  gesperrt" not in out, out


def test_ac7_probelauf_ohne_hintergrund_wie_bisher(tmp_path, monkeypatch, capsys):
    import dirigent_fehlstart
    import herdr_bridge
    w = t1062.Welt(tmp_path, monkeypatch, [t1062._teil(86)])
    t1062._sperre_86(w, fehl=1, gesperrt=False)
    w.sitzung("alpha", t1062._agent("pf", None, "idle", label="#86"))
    monkeypatch.setattr(herdr_bridge, "pane_lesen", lambda *a, **k: ("idle", "> "))
    monkeypatch.setattr(dirigent_fehlstart, "_registriert", lambda *a: False)
    code, out, _err = t1062._probe(capsys)
    assert code == 0, out
    assert "Start nicht angenommen" in out, out

