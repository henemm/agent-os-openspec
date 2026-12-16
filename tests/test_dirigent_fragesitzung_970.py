"""#970: Fragesitzung ohne Ergebnis laeuft weiter, PO-Fall wartet nur bei offener Frage.

Spec: docs/specs/fast/fix-970-fragesitzung-ohne-ergebnis.md (AC-1 bis AC-9).

Vertraege, die diese Tests festlegen:
- Eintrag in `stoerungen.json`: `frage` (offene Frage), `anlauf` (fehlt = 1), `erschoepft`
  (Zeitpunkt der Schlussfrage an den PO).
- Austauschbare I/O-Stelle `dirigent_stoerung.kommentare(repo, n) -> [{"text", "zeit"}]`.
- `dirigent_stoerung.ANLAEUFE == 3`.

Alles ueber Attrappen: kein echtes herdr, kein gh; erfundene Repos und Nummern.
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _protokoll, _umgebung  # noqa: E402
from test_dirigent_po_943 import (_herdr_attrappen, _po_faelle,  # noqa: E402
                                  _starts_mit_pane, _stoerungen)
from test_dirigent_stoerung_897 import _fragen  # noqa: E402

MIN = 60
REPO = "henemm-infra"
PO_KEY = f"{REPO}#888"
ST_KEY = f"po:{REPO}|abnahme_po|888"
FRAGE_TEXT = "\n".join(["arbeit"] * 5 + ["❗ Du: Soll der Release-Schritt entfallen?", "> "])


def _welt(tmp_path, monkeypatch, lesen=("working", ""), kommentar_ok=True):
    import dirigent
    import dirigent_po
    import dirigent_stoerung as ds
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [])
    monkeypatch.setattr(dirigent_po, "_steht", lambda *a, **k: False)
    _po_faelle(monkeypatch, [PO_KEY])
    starts = _starts_mit_pane(monkeypatch)
    herdr, zustand = _herdr_attrappen(monkeypatch, lesen=lesen)
    w = SimpleNamespace(dd=dd, ordner=ordner, starts=starts, herdr=herdr, zustand=zustand,
                        kommentare=[], antworten=[], ok=kommentar_ok)

    def komm(repo, n, text):
        w.kommentare.append((repo, n, text))
        return (True, "ok") if w.ok else (False, "gh kaputt")
    monkeypatch.setattr(dd, "issue_kommentar", komm)
    monkeypatch.setattr(ds, "kommentare", lambda repo, n: list(w.antworten), raising=False)
    w.kette = dd.auftrag_add(REPO, ["#888", "#889"])
    return w


def _po_starts(w) -> list:
    return [a for a in _fragen(w.starts) if "abnahme_po" in a["prompt"]]


def _wartet(w) -> list:
    pfad = w.ordner / "wartet.json"
    return [x.get("issue") for x in json.loads(pfad.read_text())] if pfad.exists() else []


def _stand_po(w) -> list:
    stand = json.loads((w.ordner / "stand.json").read_text())
    return stand[w.kette["schluessel"]]["wartet_auf_po"]


def _ablage(w, eintraege: dict):
    w.ordner.mkdir(parents=True, exist_ok=True)
    (w.ordner / "stoerungen.json").write_text(json.dumps(eintraege))


# --- AC-1 ---------------------------------------------------------------------

def test_ac1_po_fall_ohne_frage_wartet_nicht(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch, lesen=("working", "denke nach"))
    assert w.dd.run(jetzt=JETZT) == 0
    assert w.dd.run(jetzt=JETZT + MIN) == 0
    assert len(_po_starts(w)) == 1
    assert PO_KEY not in _wartet(w)
    assert _stand_po(w) == []


# --- AC-2 ---------------------------------------------------------------------

def test_ac2_blocked_wartet_auf_po(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch, lesen=("blocked", "Rueckfrage"))
    assert w.dd.run(jetzt=JETZT) == 0
    assert w.dd.run(jetzt=JETZT + MIN) == 0
    assert PO_KEY in _wartet(w)
    assert _stand_po(w) == [PO_KEY]
    assert _stoerungen(w.ordner)[ST_KEY].get("frage")


def test_ac2_idle_mit_du_zeile_wartet_auf_po(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch, lesen=("idle", FRAGE_TEXT))
    assert w.dd.run(jetzt=JETZT) == 0
    assert w.dd.run(jetzt=JETZT + MIN) == 0
    assert PO_KEY in _wartet(w)
    assert _stand_po(w) == [PO_KEY]


def test_ac2_du_zeile_zu_alt_zaehlt_nicht(tmp_path, monkeypatch):
    # Nacharbeit #970: ohne FRAGE_ZEILEN zaehlt nur echtes Weitergehen (⏺) als beantwortet
    alt = "\n".join(["❗ Du: alte Frage"] + ["⏺ weiter gearbeitet"] * 20)
    w = _welt(tmp_path, monkeypatch, lesen=("idle", alt))
    assert w.dd.run(jetzt=JETZT) == 0
    assert w.dd.run(jetzt=JETZT + MIN) == 0
    assert PO_KEY not in _wartet(w)


# --- AC-3 ---------------------------------------------------------------------

def test_ac3_offene_frage_nie_wegen_ruhe_geschlossen(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch, lesen=("idle", FRAGE_TEXT))
    for t in (0, 1, 45, 90):
        assert w.dd.run(jetzt=JETZT + t * MIN) == 0
    assert not [h for h in w.herdr if h[0] == "schliessen"]
    assert len(_po_starts(w)) == 1
    assert _stoerungen(w.ordner)[ST_KEY]["pane"] == "p1"
    assert PO_KEY in _wartet(w)


# --- AC-4 ---------------------------------------------------------------------

def test_ac4_ruhe_ohne_frage_genau_eine_folgesitzung(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch, lesen=("idle", "fertig, nichts weiter"))
    assert w.dd.run(jetzt=JETZT) == 0
    assert w.dd.run(jetzt=JETZT + MIN) == 0  # idle_seit
    assert w.dd.run(jetzt=JETZT + 32 * MIN) == 0  # 30 min idle -> zu
    assert w.dd.run(jetzt=JETZT + 33 * MIN) == 0
    assert len([h for h in w.herdr if h[0] == "schliessen"]) == 1
    po = _po_starts(w)
    assert len(po) == 2
    assert "Anlauf 2" in po[1]["prompt"] and "ohne Ergebnis" in po[1]["prompt"]
    assert "Anlauf 2" not in po[0]["prompt"]
    assert _stoerungen(w.ordner)[ST_KEY]["anlauf"] == 2
    assert PO_KEY not in _wartet(w)


def test_ac4_pane_weg_folgesitzung(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    assert w.dd.run(jetzt=JETZT) == 0
    w.zustand["lesen"] = ("weg", "")
    assert w.dd.run(jetzt=JETZT + MIN) == 0
    w.zustand["lesen"] = ("working", "")
    assert w.dd.run(jetzt=JETZT + 2 * MIN) == 0
    po = _po_starts(w)
    assert len(po) == 2 and "Anlauf 2" in po[1]["prompt"]
    assert "ohne Ergebnis" in po[1]["prompt"]


# --- AC-5 / AC-6 ----------------------------------------------------------------

def test_ac5_ac6_hoechstens_drei_dann_eine_frage_an_den_po(tmp_path, monkeypatch):
    import dirigent_stoerung as ds
    assert ds.ANLAEUFE == 3
    w = _welt(tmp_path, monkeypatch)
    assert w.dd.run(jetzt=JETZT) == 0
    w.zustand["lesen"] = ("weg", "")
    for t in range(1, 7):
        assert w.dd.run(jetzt=JETZT + t * MIN) == 0
    po = _po_starts(w)
    assert len(po) == 3
    letzter = po[2]["prompt"]
    assert "Anlauf 3" in letzter and "AskUserQuestion" in letzter
    assert "selbst" in letzter
    assert "AskUserQuestion" not in po[1]["prompt"].split("Anlauf 2")[1]
    # AC-6: genau ein Kommentar mit Frage an den PO, Fall wartet
    assert len(w.kommentare) == 1
    repo, n, text = w.kommentare[0]
    assert (repo, n) == (REPO, 888)
    assert "nochmal" in text and "schlie" in text.lower() and "?" in text
    eintrag = _stoerungen(w.ordner)[ST_KEY]
    assert eintrag.get("erschoepft")
    assert PO_KEY in _wartet(w)
    assert _stand_po(w) == [PO_KEY]


def test_ac6_kommentar_scheitert_kein_erschoepft_erneuter_versuch(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch, kommentar_ok=False)
    _ablage(w, {ST_KEY: {"seit": JETZT - 7200, "geschlossen": JETZT - 600, "anlauf": 3,
                         "rechner": "iMac", "issue": PO_KEY}})
    assert w.dd.run(jetzt=JETZT) == 1
    assert not _stoerungen(w.ordner)[ST_KEY].get("erschoepft")
    assert PO_KEY not in _wartet(w)
    w.ok = True
    assert w.dd.run(jetzt=JETZT + MIN) == 0
    assert len(w.kommentare) == 2
    assert _stoerungen(w.ordner)[ST_KEY]["erschoepft"] == JETZT + MIN
    assert PO_KEY in _wartet(w)
    assert not _po_starts(w)


def test_ac6_ohne_issue_nur_protokoll_nie_erschoepft(tmp_path, monkeypatch):
    import dirigent_stoerung as ds
    w = _welt(tmp_path, monkeypatch)
    auftrag = {"schluessel": "kette:x", "repo": REPO}
    fehler = {"art": "fehler", "text": "Soll/Ist nicht ermittelt"}
    key = ds.stoerung_schluessel(auftrag, fehler)
    _ablage(w, {key: {"seit": JETZT - 7200, "geschlossen": JETZT - 600, "anlauf": 3}})
    ds.behandeln(auftrag, [fehler], JETZT, {})
    ds.behandeln(auftrag, [fehler], JETZT + MIN, {})
    assert not w.kommentare
    assert "erschoepft" not in _stoerungen(w.ordner)[key]
    zeilen = [z for z in _protokoll(w.ordner) if z["aktion"].get("stoerung") == key]
    assert len(zeilen) == 1
    assert not _fragen(w.starts)


# --- AC-7 ---------------------------------------------------------------------

def test_ac7_altbestand_geschlossen_ohne_zaehler_neue_sitzung(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _ablage(w, {ST_KEY: {"seit": JETZT - 7200, "rechner": "iMac", "issue": PO_KEY,
                         "geschlossen": JETZT - 3600}})
    assert w.dd.run(jetzt=JETZT) == 0
    po = _po_starts(w)
    assert len(po) == 1 and "Anlauf 2" in po[0]["prompt"]
    eintrag = _stoerungen(w.ordner)[ST_KEY]
    assert eintrag["pane"] == "p1" and eintrag["anlauf"] == 2


# --- AC-8 ---------------------------------------------------------------------

def _erschoepft(w):
    _ablage(w, {ST_KEY: {"seit": JETZT - 7200, "geschlossen": JETZT - 1200, "anlauf": 3,
                         "erschoepft": JETZT - 600, "rechner": "iMac", "issue": PO_KEY}})


def test_ac8_nochmal_setzt_zurueck_und_startet(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _erschoepft(w)
    assert w.dd.run(jetzt=JETZT) == 0
    assert not _po_starts(w) and PO_KEY in _wartet(w)
    w.antworten.append({"text": "Nochmal bitte, der Release ist jetzt da.", "zeit": JETZT - 30})
    assert w.dd.run(jetzt=JETZT + MIN) == 0
    po = _po_starts(w)
    assert len(po) == 1 and "Anlauf 2" not in po[0]["prompt"]
    eintrag = _stoerungen(w.ordner)[ST_KEY]
    assert "erschoepft" not in eintrag and eintrag.get("anlauf", 1) == 1
    assert eintrag["pane"] == "p1"
    assert PO_KEY not in _wartet(w)
    assert not w.kommentare


def test_ac8_alter_kommentar_vor_der_frage_zaehlt_nicht(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _erschoepft(w)
    w.antworten.append({"text": "nochmal", "zeit": JETZT - 900})
    w.antworten.append({"text": "Ich schaue es mir an", "zeit": JETZT - 60})
    assert w.dd.run(jetzt=JETZT) == 0
    assert not _po_starts(w)
    assert PO_KEY in _wartet(w)


# --- AC-9 ---------------------------------------------------------------------

def test_ac9_auftrag_nennt_rueckweg_in_die_arbeit(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    assert w.dd.run(jetzt=JETZT) == 0
    prompt = _po_starts(w)[0]["prompt"]
    assert f"dirigent.py abnahme neu {PO_KEY}" in prompt
    assert "\n" not in prompt


# --- Gegenpruefung F001: gescheiterter Abnahme-/Epic-Schritt ------------------------

def _po_ablage(w, datei, key):
    (w.ordner / datei).write_text(json.dumps({key: {"status": "po", "versuche": 2}}))


def test_f001_abnahme_schritt_wirft_zaehler_bleibt(tmp_path, monkeypatch):
    import dirigent_abnahme
    w = _welt(tmp_path, monkeypatch)
    _erschoepft(w)
    _po_ablage(w, "abnahmen.json", PO_KEY)

    def kaputt(*a, **k):
        raise RuntimeError("gh weg")
    monkeypatch.setattr(dirigent_abnahme, "lauf", kaputt)
    w.dd.run(jetzt=JETZT)
    w.dd.run(jetzt=JETZT + MIN)
    eintrag = _stoerungen(w.ordner)[ST_KEY]
    assert eintrag.get("erschoepft") == JETZT - 600 and eintrag["anlauf"] == 3
    assert not _po_starts(w) and not w.kommentare
    assert PO_KEY in _wartet(w)


def _epic_auftrag(w, monkeypatch):
    """Epic-Auftrag REPO#431 (F004: der PO-Fall gehoert zu einem Auftrag)."""
    from test_dirigent_dienst_895 import _status
    from test_dirigent_stand_936 import _epic_soll
    monkeypatch.setattr(w.dd, "epic_soll", _epic_soll({432: "open"}))
    monkeypatch.setattr(w.dd, "issue_status", _status({888: "open", 889: "open", 431: "open"}))
    w.dd.auftrag_add(REPO, ["#431"])


def test_f001_epic_status_still_gescheitert_zaehler_bleibt(tmp_path, monkeypatch):
    import dirigent_epic
    w = _welt(tmp_path, monkeypatch)
    _epic_auftrag(w, monkeypatch)
    ekey, st = f"{REPO}#431", f"po:{REPO}|epic_po|431"
    _ablage(w, {st: {"seit": JETZT - 7200, "geschlossen": JETZT - 1200, "anlauf": 3,
                     "erschoepft": JETZT - 600, "rechner": "iMac", "issue": ekey}})
    _po_ablage(w, "epic_abnahmen.json", ekey)
    # issue_status scheitert in dirigent_epic: Schritt ok, aber kein Wartend-Eintrag
    monkeypatch.setattr(dirigent_epic, "lauf", lambda *a, **k: (True, []))
    assert w.dd.run(jetzt=JETZT) == 0
    eintrag = _stoerungen(w.ordner)[st]
    assert eintrag.get("erschoepft") == JETZT - 600 and eintrag["anlauf"] == 3
    assert not [a for a in _fragen(w.starts) if "epic_po" in a["prompt"]]
    assert not w.kommentare
    assert ekey in _wartet(w)


def test_f001_beendeter_fall_wird_ausgetragen(tmp_path, monkeypatch):
    import dirigent_abnahme
    w = _welt(tmp_path, monkeypatch)
    _erschoepft(w)
    (w.ordner / "abnahmen.json").write_text(json.dumps({PO_KEY: {"status": "erreicht"}}))
    monkeypatch.setattr(dirigent_abnahme, "lauf", lambda *a, **k: (True, [], set()))
    assert w.dd.run(jetzt=JETZT) == 0
    assert ST_KEY not in _stoerungen(w.ordner)
    assert PO_KEY not in _wartet(w)


# --- Gegenpruefung F002: Varianten der Du-Zeile -------------------------------------

def test_f002_du_zeile_varianten():
    import dirigent_stoerung as ds
    for zeile in ("❗ Du: Frage?", "❗️ Du: Frage?", "‼️ Du: Frage?", "‼ Du: Frage?",
                  "  ❗ Du: eingerueckt", "⏺ ❗️ Du: mit Aufzaehlungspunkt",
                  "● ‼️ Du: Punkt"):
        assert ds._offene_frage("idle", "arbeit\n" + zeile), zeile
    for zeile in ("Du: ohne Marke", "Hinweis ❗ Du: mitten im Satz", "❗ Dumm"):
        assert not ds._offene_frage("idle", "arbeit\n" + zeile), zeile


def _epic_erschoepft(w):
    ekey, st = f"{REPO}#431", f"po:{REPO}|epic_po|431"
    _ablage(w, {st: {"seit": JETZT - 7200, "geschlossen": JETZT - 1200, "anlauf": 3,
                     "erschoepft": JETZT - 600, "rechner": "iMac", "issue": ekey}})
    _po_ablage(w, "epic_abnahmen.json", ekey)
    return ekey, st


def test_f001_geschlossenes_issue_beendet_fall(tmp_path, monkeypatch):
    import dirigent_abnahme
    w = _welt(tmp_path, monkeypatch)
    _epic_auftrag(w, monkeypatch)
    ekey, st = _epic_erschoepft(w)
    _erschoepft_ohne = {ST_KEY: {"seit": JETZT, "geschlossen": JETZT, "anlauf": 3,
                                 "erschoepft": JETZT - 600, "issue": PO_KEY}}
    ablage = _stoerungen(w.ordner)
    ablage.update(_erschoepft_ohne)
    _ablage(w, ablage)
    (w.ordner / "abnahmen.json").write_text(json.dumps({PO_KEY: {"status": "po"}}))
    monkeypatch.setattr(dirigent_abnahme, "lauf", lambda *a, **k: (True, [], set()))
    monkeypatch.setattr(w.dd, "issue_status", lambda repo, n: {"status": "closed"})
    assert w.dd.run(jetzt=JETZT) == 0
    assert st not in _stoerungen(w.ordner) and ST_KEY not in _stoerungen(w.ordner)
    assert ekey not in _wartet(w) and PO_KEY not in _wartet(w)


def test_f001_statusabfrage_scheitert_fall_bleibt(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    _epic_auftrag(w, monkeypatch)
    ekey, st = _epic_erschoepft(w)

    echt = w.dd.issue_status

    def kaputt(repo, n):  # nur die Abfrage des Epics scheitert (kein Soll/Ist-Ausfall)
        if int(n) == 431:
            raise RuntimeError("gh weg")
        return echt(repo, n)
    monkeypatch.setattr(w.dd, "issue_status", kaputt)
    w.dd.run(jetzt=JETZT)
    assert _stoerungen(w.ordner)[st]["anlauf"] == 3
    assert ekey in _wartet(w)


# --- Gegenpruefung F004: Fall gehoert zu keinem Auftrag mehr --------------------------

def test_f004_fall_ohne_auftrag_wird_ausgetragen(tmp_path, monkeypatch):
    import dirigent_epic
    w = _welt(tmp_path, monkeypatch)  # nur die Kette #888 > #889, kein Epic-Auftrag
    ekey, st = _epic_erschoepft(w)
    monkeypatch.setattr(dirigent_epic, "lauf", lambda *a, **k: (True, []))
    assert w.dd.run(jetzt=JETZT) == 0
    assert w.dd.run(jetzt=JETZT + MIN) == 0
    assert st not in _stoerungen(w.ordner)
    assert ekey not in _wartet(w)
    assert not [a for a in _fragen(w.starts) if "epic_po" in a["prompt"]]
    assert not w.kommentare


def test_f004_soll_ist_ausfall_haelt_fall(tmp_path, monkeypatch):
    import dirigent_epic
    w = _welt(tmp_path, monkeypatch)
    ekey, st = _epic_erschoepft(w)
    monkeypatch.setattr(dirigent_epic, "lauf", lambda *a, **k: (True, []))

    def kaputt(*a, **k):
        raise RuntimeError("Soll/Ist weg")
    monkeypatch.setattr(w.dd, "ist_sammeln", kaputt)
    w.dd.run(jetzt=JETZT)
    assert _stoerungen(w.ordner)[st]["anlauf"] == 3
    assert not w.kommentare


# === Nacharbeit #970 (16.12.): Frage trotz nachtraeglicher Einblendungen ==============
# Spec: docs/specs/fast/fix-970-offene-frage-erkennen.md (AC-1 bis AC-6).
# Bildschirmaufbau wie im Terminal: Verlauf, Trennlinie, Eingabefeld, Trennlinie,
# Statusleiste, Agentenliste. Inhalte erfunden.

LINIE = "─" * 72
DU = "  ❗ Du: Soll der Release-Schritt im Ablauf entfallen?"
ANTWORT_VORHER = [
    "⏺ Die Pruefung ist durch, zwei Punkte sind offen.",
    "  - Punkt eins: Versionsnummer passt.",
    "  - Punkt zwei: Release-Schritt fraglich.",
    "",
]
RECAP = [
    "",
    "※ recap: Abnahme laeuft, offen ist nur die Entscheidung zum Release-Schritt.",
    "  Naechster Schritt: Antwort abwarten, dann Abnahme abschliessen.",
    "",
]


def _nachladen(befehl="/reload-plugins") -> list:
    return [
        f"❯ {befehl}",
        "  ⎿  Neu geladen: 7 Plugins · 31 Skills · 4 Agenten",
        "  ⎿  Hinweis: 1 Plugin wurde aktualisiert",
        "",
    ]


def _fuss(eingabe="") -> list:
    return [
        LINIE,
        f"❯ {eingabe}".rstrip(),
        LINIE,
        "  ⏵⏵ auto mode on (shift+tab to cycle) · 2 Agenten · Kontext 41%",
        "  ● helfer-pruefung   laeuft",
        "  › helfer-doku       wartet",
    ]


def _schirm(*bloecke, eingabe="") -> str:
    zeilen = []
    for b in bloecke:
        zeilen.extend(b)
    return "\n".join(zeilen + _fuss(eingabe))


# Frage, danach recap und zweimal Nachladen: mehr als 15 Zeilen nach der Du-Zeile
SCHIRM_RUHEND = _schirm(ANTWORT_VORHER, [DU], RECAP, _nachladen(), _nachladen())
# Du-Zeile aus dem gelesenen Ausschnitt gerutscht: nur noch Einblendungen
SCHIRM_GERUTSCHT = _schirm(RECAP, _nachladen(), _nachladen("/reload-skills"),
                           _nachladen(), RECAP, _nachladen())


def _ruhe_bis_zu(w, minuten=(0, 1, 32, 45)):
    for t in minuten:
        assert w.dd.run(jetzt=JETZT + t * MIN) == 0


def _geschlossen(w) -> int:
    return len([h for h in w.herdr if h[0] == "schliessen"])


# --- Nacharbeit AC-1 ----------------------------------------------------------------

def test_n_ac1_du_zeile_mit_recap_und_nachladen_ist_offen():
    import dirigent_stoerung as ds
    nach_du = SCHIRM_RUHEND.split(DU, 1)[1].splitlines()
    assert len(nach_du) > 15  # Vorbedingung: alte Zeilengrenze greift nicht mehr
    assert ds._offene_frage("idle", SCHIRM_RUHEND)
    assert ds._offene_frage("done", SCHIRM_RUHEND)


def test_n_ac1_ruhende_sitzung_mit_frage_bleibt_ueber_30_min_offen(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch, lesen=("idle", SCHIRM_RUHEND))
    _ruhe_bis_zu(w, (0, 1, 32, 45, 90))
    assert _geschlossen(w) == 0
    assert _stoerungen(w.ordner)[ST_KEY].get("frage")
    assert len(_po_starts(w)) == 1
    assert PO_KEY in _wartet(w)


# --- Nacharbeit AC-2 ----------------------------------------------------------------

def test_n_ac2_neue_antwort_oder_nachricht_beantwortet_die_frage():
    import dirigent_stoerung as ds
    for weiter in (["⏺ Release-Schritt entfaellt, ich passe den Ablauf an."],
                   ["● Release-Schritt entfaellt, Ablauf angepasst."],
                   ["› Nachricht vom Dirigenten: bitte fortfahren"]):
        schirm = _schirm(ANTWORT_VORHER, [DU, ""], weiter, _nachladen())
        assert not ds._offene_frage("idle", schirm), weiter[0]


def test_n_ac2_beantwortete_frage_sitzung_wird_geschlossen(tmp_path, monkeypatch):
    schirm = _schirm(ANTWORT_VORHER, [DU, "", "⏺ Erledigt, Abnahme abgeschlossen."], RECAP)
    w = _welt(tmp_path, monkeypatch, lesen=("idle", schirm))
    _ruhe_bis_zu(w, (0, 1, 32))
    assert _geschlossen(w) == 1
    assert PO_KEY not in _wartet(w)


# --- Nacharbeit AC-3 ----------------------------------------------------------------

def test_n_ac3_getippte_eingabe_beantwortet_die_frage():
    import dirigent_stoerung as ds
    schirm = _schirm(ANTWORT_VORHER, [DU, "", "❯ Ja, der Schritt entfaellt.", ""], RECAP)
    assert not ds._offene_frage("idle", schirm)


def test_n_ac3_nachladen_ist_keine_antwort():
    import dirigent_stoerung as ds
    for befehl in ("/reload-plugins", "/reload-skills"):
        schirm = _schirm(ANTWORT_VORHER, [DU], _nachladen(befehl))
        assert ds._offene_frage("idle", schirm), befehl


# --- Nacharbeit AC-4 ----------------------------------------------------------------

def test_n_ac4_erkannte_frage_bleibt_wenn_du_zeile_weggerutscht(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch, lesen=("idle", SCHIRM_RUHEND))
    _ruhe_bis_zu(w, (0, 1))
    assert _stoerungen(w.ordner)[ST_KEY].get("frage")
    w.zustand["lesen"] = ("idle", SCHIRM_GERUTSCHT)
    _ruhe_bis_zu(w, (2, 32, 45, 90))
    assert _geschlossen(w) == 0
    assert _stoerungen(w.ordner)[ST_KEY].get("frage")
    assert PO_KEY in _wartet(w)


# --- Nacharbeit AC-5 ----------------------------------------------------------------

def test_n_ac5_working_loescht_gemerkte_frage(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch, lesen=("idle", SCHIRM_RUHEND))
    _ruhe_bis_zu(w, (0, 1))
    assert _stoerungen(w.ordner)[ST_KEY].get("frage")
    w.zustand["lesen"] = ("working", SCHIRM_GERUTSCHT)
    _ruhe_bis_zu(w, (2,))
    assert not _stoerungen(w.ordner)[ST_KEY].get("frage")
    w.zustand["lesen"] = ("idle", SCHIRM_GERUTSCHT)
    _ruhe_bis_zu(w, (3, 34))
    assert _geschlossen(w) == 1


# --- Nacharbeit AC-6 ----------------------------------------------------------------

def test_n_ac6_fussbereich_zaehlt_nicht_als_weitergehen():
    import dirigent_stoerung as ds
    # leeres Eingabefeld, Statusleiste, Agentenliste mit ● und ›
    assert ds._offene_frage("idle", _schirm(ANTWORT_VORHER, [DU]))
    # getippt, aber nicht abgeschickt: steht im Eingabefeld, zaehlt nicht
    assert ds._offene_frage("idle", _schirm(ANTWORT_VORHER, [DU], eingabe="ja, entfaellt"))
    # langer Verlauf mit Nachladen, danach der volle Fussbereich
    assert ds._offene_frage("idle", _schirm([DU], RECAP, _nachladen(), _nachladen(),
                                            _nachladen("/reload-skills")))


# --- Gegenpruefung Nacharbeit F001: Oberflaechen-Hinweise ueber dem Eingabefeld ------

def test_n_f001_hinweise_ueber_eingabefeld_sind_kein_weitergehen():
    import dirigent_stoerung as ds
    hinweise = ["", "                                                  ● high · /effort",
                "● How is Claude doing this session? (optional)",
                "  1: Bad    2: Fine   3: Good   0: Dismiss"]
    assert ds._offene_frage("idle", _schirm(ANTWORT_VORHER, [DU], RECAP, hinweise))
    # eingerueckte Punkte zaehlen nicht, nicht eingerueckte schon
    assert ds._offene_frage("idle", _schirm([DU, "    ⏺ eingerueckt"]))
    assert not ds._offene_frage("idle", _schirm([DU, "⏺ neue Antwort"]))


# --- Gegenpruefung Nacharbeit F002: unbekannter Status ------------------------------

def test_n_f002_unbekannter_status_loescht_frage_nicht(tmp_path, monkeypatch):
    import dirigent_stoerung as ds
    assert ds._offene_frage("unknown", SCHIRM_GERUTSCHT) is None
    assert ds._offene_frage("working", SCHIRM_RUHEND) is False
    w = _welt(tmp_path, monkeypatch, lesen=("idle", SCHIRM_RUHEND))
    _ruhe_bis_zu(w, (0, 1))
    w.zustand["lesen"] = ("unknown", SCHIRM_GERUTSCHT)
    _ruhe_bis_zu(w, (2, 3))
    assert _stoerungen(w.ordner)[ST_KEY].get("frage")


def test_n_f002_unbekannter_status_macht_keine_frage(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch, lesen=("unknown", SCHIRM_RUHEND))
    _ruhe_bis_zu(w, (0, 1, 2))
    assert not _stoerungen(w.ordner)[ST_KEY].get("frage")
    assert PO_KEY not in _wartet(w)


# --- Zweite Nacharbeit: PO nur per Auswahlfrage (Spec fix-970-frage-nur-als-auswahl) ---

AUSWAHL_SATZ = "nur per AskUserQuestion"


def _auftrag_texte(monkeypatch, anlauf=1):
    import dirigent_stoerung as ds
    monkeypatch.setattr(ds, "_letzte_zeilen", lambda auftrag: ["start: ok"])
    auftrag = {"schluessel": "beispiel-auftrag", "repo": "beispiel-repo"}
    arten = list(ds.ENTSCHEIDUNG) + ["voellig_unbekannt"]
    return {art: ds.auftrag_text(auftrag, {"art": art, "issue": 4711}, {}, anlauf)
            for art in arten}


def test_auswahl_ac1_jede_art_fragt_nur_per_auswahl(monkeypatch):
    for art, text in _auftrag_texte(monkeypatch).items():
        assert AUSWAHL_SATZ in text, art
        assert "nie als Freitext" in text, art


def test_auswahl_ac2_freigabe_wort_als_auswahlfrage(monkeypatch):
    for art, text in _auftrag_texte(monkeypatch).items():
        assert "approved" in text and "override" in text, art


def test_auswahl_ac3_vor_dem_anlauf_text_und_in_folgeauftraegen(monkeypatch):
    import dirigent_stoerung as ds
    for anlauf in (2, ds.ANLAEUFE):
        for art, text in _auftrag_texte(monkeypatch, anlauf).items():
            marke = f" Anlauf {anlauf} von {ds.ANLAEUFE}: der vorige Anlauf endete ohne Ergebnis"
            assert marke in text, art
            assert text.index(AUSWAHL_SATZ) < text.index(marke), art


def test_auswahl_ac4_eine_zeile_mit_issue_beleg_entscheidung(monkeypatch):
    import dirigent_stoerung as ds
    for art, text in _auftrag_texte(monkeypatch).items():
        assert "\n" not in text, art
        assert "beispiel-repo#4711" in text, art
        assert f'"art": "{art}"' in text, art
        erwartet = ds.ENTSCHEIDUNG.get(art, "Wie soll der Dirigent mit dieser Aktion umgehen?")
        assert " ".join(erwartet.split()) in text, art
