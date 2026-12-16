"""#968: Mehrere Auftraege desselben Repos melden eine Sitzung nur einmal.

Spec: docs/specs/fast/fix-968-dirigent-doppelte-fragen.md (AC-1 bis AC-4).

Vertraege, die diese Tests festlegen:
- `melden_wartet`, `melden_steht`, `melden_haenger` nur fuer eigene Sitzungen (Soll des
  Auftrags); ein Issue in mehreren Auftraegen meldet je Lauf nur der erste der Liste.
- Faellt der Zustaendige aus, uebernimmt der naechste, startet aber keine Fragesitzung, wenn
  ein anderer angemeldeter Auftrag fuer dieselbe Art und dasselbe Issue schon eine offen hat.
- Fremde Sitzungen belegen weiter Plaetze.
- `stoerungen.json`: Format und Schluessel unveraendert; jeder Auftrag traegt nur Eintraege
  mit eigenem Praefix aus.

Laeufe ueber `dirigent_dienst.run`; Hilfen aus den #895-/#897-Tests. Nur erfundene Daten.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _creates, _protokoll, _umgebung  # noqa: E402
from test_dirigent_stoerung_897 import _fragen, _starts  # noqa: E402

REPO = "henemm-infra"
A = f"kette:{REPO}#888>{REPO}#889"
B = f"kette:{REPO}#890>{REPO}#891"


def _sitzung(n, rechner="iMac", pane="pA", repo=REPO, **extra):
    return dict({"issue": n, "rechner": rechner, "phase": "phase6_implement",
                 "zustand": "arbeitet", "seit": JETZT, "pane": pane, "repo": repo}, **extra)


def _haenger(n=888, rechner="iMac", pane="pA"):
    return _sitzung(n, rechner, pane, seit=JETZT - 10 * 3600)


def _zeilen(ordner, art, n, zeit=None) -> list:
    return [z for z in _protokoll(ordner)
            if z["aktion"].get("art") == art and z["aktion"].get("issue") == n
            and (zeit is None or z["zeit"] == zeit)]


def _haenger_fragen(aufrufe) -> list:
    return [f for f in _fragen(aufrufe) if '"art": "melden_haenger"' in f["prompt"]]


def _alle_offen():
    return {n: "open" for n in (887, 888, 889, 890, 891)}


# --- AC-1: zwei Auftraege, Sitzung gehoert einem davon -----------------------

def test_ac1_zwei_auftraege_eine_fragesitzung_vom_zustaendigen(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status=_alle_offen(),
                                 sitzungen=[_haenger()])
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add(REPO, ["#890", "#891"])  # fremder Auftrag zuerst in der Liste
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    fragen = _fragen(aufrufe)
    assert len(fragen) == 1
    assert f"Auftrag {A}" in fragen[0]["prompt"]
    assert B not in fragen[0]["prompt"]
    zeilen = _zeilen(ordner, "melden_haenger", 888)
    assert [z["auftrag"] for z in zeilen] == [A]
    assert list(json.loads((ordner / "stoerungen.json").read_text())) == [
        f"{A}|melden_haenger|888"]


# --- AC-2: Issue in beiden Auftraegen ---------------------------------------

def test_ac2_issue_in_beiden_auftraegen_eine_zeile_je_lauf_eine_frage(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status=_alle_offen(),
                                 sitzungen=[_haenger()])
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add(REPO, ["#888", "#889"])
    dd.auftrag_add(REPO, ["#887", "#888"])
    zweiter = f"kette:{REPO}#887>{REPO}#888"
    for zeit in (JETZT, JETZT + 60):
        dd.run(jetzt=zeit)
        zeilen = _zeilen(ordner, "melden_haenger", 888, zeit)
        assert [z["auftrag"] for z in zeilen] == [A]  # nur der erste der Liste
    assert len(_haenger_fragen(aufrufe)) == 1
    assert f"Auftrag {A}" in _haenger_fragen(aufrufe)[0]["prompt"]

    # Folgelauf: Soll des ersten Auftrags faellt aus, der zweite uebernimmt die Meldung,
    # startet aber keine neue Fragesitzung zu #888.
    gut = dd.issue_status

    def teilweise_kaputt(repo, n):
        if int(n) == 889:
            raise RuntimeError("gh weg")
        return gut(repo, n)
    monkeypatch.setattr(dd, "issue_status", teilweise_kaputt)
    zeit = JETZT + 120
    assert dd.run(jetzt=zeit) == 1
    zeilen = _zeilen(ordner, "melden_haenger", 888, zeit)
    assert [z["auftrag"] for z in zeilen] == [zweiter]
    ausfall = [z for z in _protokoll(ordner)
               if z["zeit"] == zeit and z["auftrag"] == A]
    assert ausfall and all(z["aktion"].get("art") in ("fehler", "fragesitzung")
                           for z in ausfall)
    assert len(_haenger_fragen(aufrufe)) == 1
    ablage = json.loads((ordner / "stoerungen.json").read_text())
    assert f"{zweiter}|melden_haenger|888" not in ablage
    assert f"{A}|melden_haenger|888" in ablage

    # Danach wieder normal: weiterhin nur der erste meldet, keine weitere Frage.
    monkeypatch.setattr(dd, "issue_status", gut)
    zeit = JETZT + 180
    dd.run(jetzt=zeit)
    assert [z["auftrag"] for z in _zeilen(ordner, "melden_haenger", 888, zeit)] == [A]
    assert len(_haenger_fragen(aufrufe)) == 1


# --- Ergaenzung: wartende und stehende Sitzung nur einmal --------------------

def test_wartende_sitzung_bei_zwei_auftraegen_nur_einmal(tmp_path, monkeypatch):
    wartet = _sitzung(888, "Server", "pW", zustand="wartet_auf_dich")
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status=_alle_offen(),
                                 sitzungen=[wartet])
    _starts(monkeypatch)
    dd.auftrag_add(REPO, ["#888", "#889"])
    dd.auftrag_add(REPO, ["#890", "#891"])
    assert dd.run(jetzt=JETZT) == 0
    assert [z["auftrag"] for z in _zeilen(ordner, "melden_wartet", 888)] == [A]
    assert json.loads((ordner / "wartet.json").read_text()) == [
        {"issue": f"{REPO}#888", "rechner": "Server"}]


def test_stehende_sitzung_bei_zwei_auftraegen_nur_einmal(tmp_path, monkeypatch):
    steht = _sitzung(888, "iMac", "pS", seit=JETZT - 45 * 60)  # > 30 min, < 60 min
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status=_alle_offen(),
                                 sitzungen=[steht])
    _starts(monkeypatch)
    dd.auftrag_add(REPO, ["#890", "#891"])
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert [z["auftrag"] for z in _zeilen(ordner, "melden_steht", 888)] == [A]


# --- AC-3: fremde Sitzungen belegen Plaetze, werden aber nicht gemeldet -------

def _volle_rechner(extra=()):
    return ([_sitzung(700 + i, "iMac", f"pi{i}", repo="fremd-repo") for i in range(5)]
            + [_sitzung(710 + i, "MacBook Pro", f"pm{i}", repo="fremd-repo")
               for i in range(4)]
            + [_sitzung(720 + i, "Server", f"ps{i}", repo="fremd-repo") for i in range(2)]
            + list(extra))


def _arbeitend(dd, monkeypatch, sitzungen, arbeitend):
    """#969: nur arbeitende Sitzungen (herdr `working`, alle Projekte) belegen Plaetze."""
    from test_dirigent_dienst_895 import _ist_leer
    liste = [{"rechner": s["rechner"], "pane": s["pane"], "repo": s.get("repo"),
              "issue": s.get("issue")} for s in arbeitend]
    monkeypatch.setattr(dd, "ist_sammeln", lambda auftrag, soll, jetzt: dict(
        _ist_leer(sitzungen)(auftrag, soll, jetzt), arbeitend=liste))


def test_ac3_fremde_sitzungen_belegen_plaetze(tmp_path, monkeypatch):
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status=_alle_offen(),
                                sitzungen=_volle_rechner())
    _arbeitend(dd, monkeypatch, _volle_rechner(), _volle_rechner())
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert _creates(log) == []
    assert not [z for z in _protokoll(ordner) if z["aktion"].get("art") == "starten"]


def test_ac3_sitzung_ausserhalb_aller_auftraege_ohne_meldung(tmp_path, monkeypatch):
    voll = _volle_rechner()
    voll[0] = dict(voll[0], seit=JETZT - 10 * 3600)            # Haenger
    voll[1] = dict(voll[1], seit=JETZT - 45 * 60)              # steht
    voll[5] = dict(voll[5], zustand="wartet_auf_dich")         # wartet
    dd, ordner, log = _umgebung(tmp_path, monkeypatch, status=_alle_offen(), sitzungen=voll)
    ohne_issue = {"rechner": "MacBook Pro", "pane": "px", "repo": "fremd-repo", "issue": None}
    _arbeitend(dd, monkeypatch, voll, voll[:5] + voll[6:] + [ohne_issue])  # #969: voll
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    arten = [z["aktion"].get("art") for z in _protokoll(ordner)]
    assert not {"melden_haenger", "melden_steht", "melden_wartet"} & set(arten)
    assert _fragen(aufrufe) == []
    assert json.loads((ordner / "wartet.json").read_text()) == []
    assert [a for a in aufrufe if not str(a["label"]).startswith("Frage")] == []  # voll


# --- AC-4: Altbestand in stoerungen.json --------------------------------------

def test_ac4_fremder_stoerungseintrag_bleibt_stehen(tmp_path, monkeypatch):
    import herdr_bridge
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status=_alle_offen())
    aufrufe = _starts(monkeypatch)
    gelesen = []
    monkeypatch.setattr(herdr_bridge, "pane_lesen",
                        lambda pane, machine=None: gelesen.append(pane) or ("weg", ""))
    ordner.mkdir(parents=True, exist_ok=True)
    fremd = {f"{B}|melden_haenger|890": {"seit": JETZT - 600},
             f"{B}|melden_steht|891": {"seit": JETZT - 600, "pane": "pFremd",
                                      "workspace": "wFremd", "rechner": "iMac",
                                      "issue": f"{REPO}#891"}}
    (ordner / "stoerungen.json").write_text(json.dumps(fremd))
    dd.auftrag_add(REPO, ["#888", "#889"])
    assert dd.run(jetzt=JETZT) == 0
    assert json.loads((ordner / "stoerungen.json").read_text()) == fremd
    assert "pFremd" not in gelesen
    assert _fragen(aufrufe) == []


def test_ac4_vorhandener_eigener_eintrag_ohne_umstellung_lesbar(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status=_alle_offen(),
                                 sitzungen=[_haenger()])
    aufrufe = _starts(monkeypatch)
    ordner.mkdir(parents=True, exist_ok=True)
    alt = {f"{A}|melden_haenger|888": {"seit": JETZT - 600}}
    (ordner / "stoerungen.json").write_text(json.dumps(alt))
    dd.auftrag_add(REPO, ["#888", "#889"])
    dd.auftrag_add(REPO, ["#890", "#891"])
    dd.run(jetzt=JETZT)
    assert _fragen(aufrufe) == []
    assert json.loads((ordner / "stoerungen.json").read_text()) == alt


def test_ac4_alter_doppeleintrag_ohne_pane_faellt_weg(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status=_alle_offen(),
                                 sitzungen=[_haenger()])
    aufrufe = _starts(monkeypatch)
    ordner.mkdir(parents=True, exist_ok=True)
    alt = {f"{A}|melden_haenger|888": {"seit": JETZT - 600},
           f"{B}|melden_haenger|888": {"seit": JETZT - 600}}
    (ordner / "stoerungen.json").write_text(json.dumps(alt))
    dd.auftrag_add(REPO, ["#888", "#889"])
    dd.auftrag_add(REPO, ["#890", "#891"])
    dd.run(jetzt=JETZT)
    assert _fragen(aufrufe) == []
    assert json.loads((ordner / "stoerungen.json").read_text()) == {
        f"{A}|melden_haenger|888": {"seit": JETZT - 600}}


# --- Gegenpruefung F001 / F002 ----------------------------------------------

def _mit_pane(monkeypatch, dd) -> "tuple[list, list]":
    """Fragesitzungen mit Pane (idle); Rueckgabe: (Starts, geschlossene Panes)."""
    import herdr_bridge
    aufrufe, zu = [], []

    def start(prompt, cwd, label, machine, model=None, info=None, track=True):
        aufrufe.append({"prompt": prompt, "label": label})
        if info is not None:
            info.update(pane=f"pF{len(aufrufe)}", workspace=f"wF{len(aufrufe)}")
        return True, "gestartet"
    monkeypatch.setattr(herdr_bridge, "start_session_remote", start)
    monkeypatch.setattr(herdr_bridge, "pane_lesen", lambda pane, machine=None: ("idle", "x"))
    monkeypatch.setattr(herdr_bridge, "close_pane_workspace",
                        lambda pane, machine=None: (zu.append(pane) or (True, "zu")))
    monkeypatch.setattr(dd, "issue_kommentar", lambda repo, n, text: (True, "ok"))
    return aufrufe, zu


def test_f001_erster_faellt_aus_und_kehrt_zurueck_keine_zweite_frage(tmp_path, monkeypatch):
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status=_alle_offen(),
                                 sitzungen=[_haenger()])
    import dirigent_po
    aufrufe, zu = _mit_pane(monkeypatch, dd)
    # Die herdr-Attrappe kennt keine Agenten; verwaiste Bereiche sind nicht Thema hier.
    monkeypatch.setattr(dirigent_po, "verwaiste", lambda jetzt: True)
    dd.auftrag_add(REPO, ["#888", "#889"])
    dd.auftrag_add(REPO, ["#887", "#888"])
    zweiter = f"kette:{REPO}#887>{REPO}#888"
    gut = dd.issue_status

    def teilweise_kaputt(repo, n):
        if int(n) == 889:
            raise RuntimeError("gh weg")
        return gut(repo, n)
    monkeypatch.setattr(dd, "issue_status", teilweise_kaputt)
    dd.run(jetzt=JETZT)  # A faellt aus, B fragt
    assert len(_haenger_fragen(aufrufe)) == 1
    frage_pane = f"pF{aufrufe.index(_haenger_fragen(aufrufe)[0]) + 1}"
    monkeypatch.setattr(dd, "issue_status", gut)
    for i in (1, 2, 3):
        dd.run(jetzt=JETZT + 60 * i)
        assert len(_haenger_fragen(aufrufe)) == 1
        assert frage_pane not in zu
        assert not [z for z in _protokoll(ordner)
                    if z["aktion"].get("art") == "fragesitzung_schliessen"
                    and "melden_haenger" in str(z["aktion"].get("stoerung"))]
        ablage = json.loads((ordner / "stoerungen.json").read_text())
        assert f"{zweiter}|melden_haenger|888" in ablage
        assert f"{A}|melden_haenger|888" not in ablage


def test_f002_nicht_zustaendiger_auftrag_steht_nicht_still(tmp_path, monkeypatch):
    wartet = _sitzung(888, "iMac", "pA", phase="phase3_spec", zustand="wartet_auf_dich")
    status = dict(_alle_offen())
    status[887] = "closed"
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status=status, sitzungen=[wartet])
    aufrufe = _starts(monkeypatch)
    dd.auftrag_add(REPO, ["#888", "#889"])
    dd.auftrag_add(REPO, ["#887", "#888"])
    for minuten in (0, 16, 17, 40):
        dd.run(jetzt=JETZT + 60 * minuten)
    assert not [f for f in _fragen(aufrufe) if '"art": "stillstand"' in f["prompt"]]
    assert not [z for z in _protokoll(ordner) if z["aktion"].get("art") == "stillstand"]
