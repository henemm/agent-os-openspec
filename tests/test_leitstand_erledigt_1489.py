"""Erledigte Themen verschwinden aus „Mit dir zu klären“ (#1489), AC-1 bis AC-7.

Spec: docs/specs/fast/erledigte-themen-1489.md

Nur erfundene Daten (Ticket beispiel#812, Themen „Beetplan teilen“, „Link gültig“ ...). Ablage, HOME,
`hc` und `gh` wie in test_leitstand_themen_1379.py; die `gh`-Attrappe hier beantwortet zusätzlich
`gh issue view <nr> --repo <repo> --json state`:
- FAKE_GH_STATE: Zustand für alle Tickets (Vorgabe OPEN), FAKE_GH_STATES: JSON {"<nr>": "<Zustand>"},
- Zustand KAPUTT: Ausgabe ist kein JSON, GH_FEHLER: jeder Aufruf scheitert (Exit 1).

Festlegungen: `entscheidung.py pruefen` (Ticketprüfung aller offenen Themen),
`leitstand_warten.themen_erledigen` ruft die Prüfung auf.

#1502: 4-Stunden-Regel, Feld `geprueft` und die Mahnung sind weg (die Karte leitet das Cockpit aus dem
Live-Zustand ab); `entscheidung.py geprueft <schlüssel>` bleibt als Befehl ohne Wirkung. Die Tests zu
AC-2 bis AC-4 prüfen deshalb das neue Verhalten.
"""

import json
import re
import sys
import time

import pytest

from test_leitstand_themen_1379 import (  # noqa: F401
    BEET, LINK, REPO, SATZ, abgelegt, ablage, bindung, frage_beet, frage_link, lauf, lies, ruhig, setze_t9,
    welt,
)

STUNDE = 3600

GH_FAKE = (f"#!{sys.executable}\nimport json, os, sys\n"
           "a = sys.argv[1:]\nbody = None\n"
           "for i, x in enumerate(a[:-1]):\n"
           "    if x in ('--body', '-b'): body = a[i + 1]\n"
           "open(os.environ['FAKE_GH_LOG'], 'a', encoding='utf-8').write(json.dumps({'argv': a, 'body': body}) + '\\n')\n"
           "if os.environ.get('GH_FEHLER'): print('gh kaputt', file=sys.stderr); sys.exit(1)\n"
           "if a[:2] == ['issue', 'view']:\n"
           "    nr = next((x for x in a[2:] if x.isdigit()), '')\n"
           "    zustaende = json.loads(os.environ.get('FAKE_GH_STATES') or '{}')\n"
           "    s = zustaende.get(nr, os.environ.get('FAKE_GH_STATE') or 'OPEN')\n"
           "    print('kein json' if s == 'KAPUTT' else json.dumps({'state': s, **({'closedAt': os.environ['FAKE_GH_CLOSED_AT']} if os.environ.get('FAKE_GH_CLOSED_AT') else {})}))\n"
           "    sys.exit(0)\n"
           "print('https://github.com/henemm/beispiel/issues/812#issuecomment-1')\n")


@pytest.fixture(autouse=True)
def gh_1489(ablage):
    """Eigene gh-Attrappe mit `issue view --json state` (die aus #1379 bleibt unverändert)."""
    ablage.gh.write_text(GH_FAKE, encoding="utf-8")
    return ablage


@pytest.fixture
def takt(ablage, monkeypatch):
    """In-process-Aufruf von leitstand_warten.themen_erledigen mit den Attrappen."""
    monkeypatch.setenv("GH", str(ablage.gh))
    monkeypatch.setenv("FAKE_GH_LOG", str(ablage.gh_log))
    monkeypatch.setenv("HC", str(ablage.hc))
    monkeypatch.setenv("HC_TERMINAL_ID", "t1")
    monkeypatch.delenv("FAKE_GH_STATE", raising=False)
    monkeypatch.delenv("FAKE_GH_STATES", raising=False)
    monkeypatch.delenv("GH_FEHLER", raising=False)
    import leitstand_warten  # noqa: PLC0415

    def runde():
        return leitstand_warten.themen_erledigen({}, {"": {}}, "t1")
    return runde


def ansichten(ablage):
    """argv der `gh issue view`-Aufrufe."""
    return [c["argv"] for c in ablage.gh_aufrufe() if c["argv"][:2] == ["issue", "view"]]


def altern(ablage, thema=BEET, stunden=5.0, feld_weg=False):
    """Prüfstand (`geprueft`, ohne Feld: `abgelegt`) des Themas um `stunden` zurücksetzen."""
    ordner = ablage.ordner_von(thema)
    t = lies(ordner)
    stand = time.time() - stunden * STUNDE
    t["abgelegt"] = stand
    if feld_weg:
        t.pop("geprueft", None)
    else:
        t["geprueft"] = stand
    (ordner / "thema.json").write_text(json.dumps(t, ensure_ascii=False, indent=2), encoding="utf-8")
    return stand


# =================================================================================================
# AC-1: geschlossenes Ticket → Thema erledigt
# =================================================================================================

class TestAC1Ticketpruefung:
    def test_geschlossenes_ticket_erledigt_das_thema_labels_weg(self, ablage):
        abgelegt(ablage, frage_beet())
        vor = time.time()
        r = ablage.befehl("pruefen", FAKE_GH_STATE="CLOSED")
        assert r.returncode == 0, r.stderr
        [argv] = ansichten(ablage)
        assert "812" in argv and "--json" in argv and "state" in " ".join(argv)
        assert argv[argv.index("--repo") + 1] == "henemm/beispiel"  # ohne Eigentümer: henemm/<repo>
        t = ablage.thema(BEET)
        assert t["zustand"] == "erledigt"
        assert t["erledigt"]["wo"] == "Ticket geschlossen"
        assert re.search(r"\d", str(t["erledigt"]["zeit"])), t
        assert time.time() - vor < 60
        assert ablage.geleert("openspec.frage.g1") and ablage.geleert("openspec.grundlage.g1")

    def test_frisch_geschlossenes_ticket_laesst_thema_offen_1592(self, ablage):
        abgelegt(ablage, frage_beet())
        jetzt = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 17))
        ablage.befehl("pruefen", FAKE_GH_STATE="CLOSED", FAKE_GH_CLOSED_AT=jetzt)
        assert ablage.thema(BEET)["zustand"] == "offen"
        alt = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 700))
        ablage.befehl("pruefen", FAKE_GH_STATE="CLOSED", FAKE_GH_CLOSED_AT=alt)
        assert ablage.thema(BEET)["zustand"] == "erledigt"

    def test_ticket_mit_eigentuemer_wird_so_abgefragt(self, ablage):
        abgelegt(ablage, frage_beet(**{"--ticket": "anderer/beispiel#812"}))
        r = ablage.befehl("pruefen", FAKE_GH_STATE="CLOSED")
        assert r.returncode == 0, r.stderr
        [argv] = ansichten(ablage)
        assert argv[argv.index("--repo") + 1] == "anderer/beispiel"
        assert ablage.thema(BEET)["zustand"] == "erledigt"

    @pytest.mark.parametrize("extra", [{"FAKE_GH_STATE": "OPEN"}, {"GH_FEHLER": "1"}, {"FAKE_GH_STATE": "KAPUTT"}])
    def test_offenes_oder_unlesbares_ticket_laesst_thema_unveraendert(self, ablage, extra):
        abgelegt(ablage, frage_beet())
        vorher = (ablage.ordner_von(BEET) / "thema.json").read_bytes()
        hc_vorher = ablage.hc_aufrufe()
        r = ablage.befehl("pruefen", **extra)
        assert "Traceback" not in r.stderr, r.stderr
        assert ansichten(ablage), "Ticketzustand wurde nicht abgefragt"
        assert (ablage.ordner_von(BEET) / "thema.json").read_bytes() == vorher
        assert ablage.thema(BEET)["zustand"] == "offen"
        assert ablage.hc_aufrufe() == hc_vorher

    def test_nur_das_thema_mit_geschlossenem_ticket(self, ablage):
        abgelegt(ablage, frage_beet())
        abgelegt(ablage, frage_link(ticket="beispiel#813"))
        r = ablage.befehl("pruefen", FAKE_GH_STATES=json.dumps({"812": "CLOSED", "813": "OPEN"}))
        assert r.returncode == 0, r.stderr
        assert ablage.thema(BEET)["zustand"] == "erledigt"
        assert ablage.thema(LINK)["zustand"] == "offen"
        assert not ablage.geleert("openspec.frage.g2")

    def test_entschiedenes_thema_bleibt_entschieden(self, ablage):
        abgelegt(ablage, frage_beet())
        assert ablage.schliessen(SATZ).returncode == 0
        r = ablage.befehl("pruefen", FAKE_GH_STATE="CLOSED")
        assert r.returncode == 0, r.stderr
        assert ablage.thema(BEET)["zustand"] == "entschieden"

    def test_takt_des_leitstands_prueft_die_tickets(self, ablage, takt, monkeypatch):
        abgelegt(ablage, frage_beet())
        monkeypatch.setenv("FAKE_GH_STATE", "CLOSED")
        takt()
        assert ansichten(ablage), "der Takt fragt den Ticketzustand nicht ab"
        t = ablage.thema(BEET)
        assert t["zustand"] == "erledigt"
        assert t["erledigt"]["wo"] == "Ticket geschlossen"

    def test_takt_gh_fehler_thema_bleibt_offen(self, ablage, takt, monkeypatch):
        abgelegt(ablage, frage_beet())
        monkeypatch.setenv("GH_FEHLER", "1")
        takt()
        assert ansichten(ablage), "der Takt fragt den Ticketzustand nicht ab"
        assert ablage.thema(BEET)["zustand"] == "offen"


# =================================================================================================
# AC-2 bis AC-4 (seit #1502): keine 4-Stunden-Regel, `geprueft` ohne Wirkung, keine Mahnung
# =================================================================================================

def zeilen_zu(zeilen, name=BEET):
    return [z for z in zeilen if name in z]


class TestOhnePruefstand1502:
    def test_alte_themen_bleiben_auf_der_platte_offen(self, ablage):
        abgelegt(ablage, frage_beet())
        altern(ablage, stunden=6)
        ablage.befehl("pruefen", FAKE_GH_STATE="OPEN")
        assert ablage.thema(BEET)["zustand"] == "offen"
        r = ablage.befehl("themen")
        assert ablage.schluessel(BEET) in r.stdout

    def test_ablegen_setzt_kein_geprueft(self, ablage):
        abgelegt(ablage, frage_beet())
        abgelegt(ablage, frage_beet("g2"))
        assert "geprueft" not in ablage.thema(BEET)

    @pytest.mark.parametrize("schluessel", [None, "beispiel-812-gibt-es-nicht"], ids=["offen", "unbekannt"])
    def test_geprueft_befehl_ohne_wirkung(self, ablage, schluessel):
        abgelegt(ablage, frage_beet())
        k = schluessel or ablage.schluessel(BEET)
        vorher = (ablage.ordner_von(BEET) / "thema.json").read_bytes()
        r = ablage.befehl("geprueft", k)
        assert r.returncode == 0 and f"GEPRUEFT={k}" in r.stdout, r.stderr
        assert not (ablage.themen / "beispiel-812-gibt-es-nicht").exists()
        assert (ablage.ordner_von(BEET) / "thema.json").read_bytes() == vorher

    @pytest.mark.parametrize("feld_weg", [False, True])
    def test_altes_thema_ohne_mahnung(self, ablage, takt, feld_weg):
        abgelegt(ablage, frage_beet())
        altern(ablage, stunden=5, feld_weg=feld_weg)
        assert zeilen_zu(takt() + takt()) == []
        t = ablage.thema(BEET)
        assert t["zustand"] == "offen" and "gemahnt" not in t

    def test_keine_mahnung_im_echten_takt(self, bindung, tmp_path):
        w = bindung
        gh = tmp_path / "fake-gh-1489"
        gh.write_text(GH_FAKE, encoding="utf-8")
        gh.chmod(0o755)
        w.umgebung.update(GH=str(gh), FAKE_GH_LOG=str(tmp_path / "gh-1489.log"), FAKE_GH_STATE="OPEN")
        setze_t9(w, "blocked", "Darf der Beetplan geteilt werden?", ms=5)
        code, _, err = lauf(w)
        assert code == 2, err
        w.ablegen(frage_beet())
        ruhig(w)
        [ordner] = [d for d in w.themen.iterdir() if (d / "thema.json").is_file()]
        t = json.loads((ordner / "thema.json").read_text(encoding="utf-8"))
        t["abgelegt"] = time.time() - 5 * STUNDE
        (ordner / "thema.json").write_text(json.dumps(t, ensure_ascii=False), encoding="utf-8")
        _, _, err = lauf(w, sekunden=3)
        assert BEET not in err and "4 Stunden" not in err, err


# =================================================================================================
# AC-5: ablegen prüft vorher die Tickets
# =================================================================================================

class TestAC5AbgleichVorAblegen:
    def test_ablegen_erledigt_vorher_geschlossene_themen(self, ablage):
        abgelegt(ablage, frage_beet())
        r = ablage.ablegen(*frage_link(ticket="beispiel#813"),
                           FAKE_GH_STATES=json.dumps({"812": "CLOSED", "813": "OPEN"}))
        assert r.returncode == 0, r.stderr
        assert any("812" in a for a in ansichten(ablage)), ablage.gh_aufrufe()
        assert ablage.thema(BEET)["zustand"] == "erledigt"
        assert ablage.thema(LINK)["zustand"] == "offen"

    @pytest.mark.parametrize("extra", [{"GH_FEHLER": "1"}, {"FAKE_GH_STATE": "KAPUTT"}])
    def test_fehler_der_pruefung_verhindert_das_ablegen_nie(self, ablage, extra):
        abgelegt(ablage, frage_beet())
        r = ablage.ablegen(*frage_link(ticket="beispiel#813"), **extra)
        assert r.returncode == 0, r.stderr
        assert ansichten(ablage), "vor dem Ablegen wurde nicht geprüft"
        assert "GRUNDLAGE=" in r.stdout
        assert ablage.thema(LINK)["zustand"] == "offen"
        assert ablage.thema(BEET)["zustand"] == "offen"


# =================================================================================================
# AC-6: Anleitung des Leitstands
# =================================================================================================

@pytest.mark.parametrize("datei", ["core/agents/leitstand.md", ".claude/agents/leitstand.md"])
def test_ac6_anleitung_pruefen(datei):
    text = (REPO / datei).read_text(encoding="utf-8")
    assert "entscheidung.py pruefen" in text  # #1502: `geprueft` gehört nicht mehr in den Auftrag
    start = text.split("## Beim Start", 1)[1].split("\n## ", 1)[0]
    assert "entscheidung.py pruefen" in start and "/clear" in start, "bei Start und nach /clear prüfen"
    warten = text.split("## Wartemeldungen", 1)[1].split("\n## ", 1)[0]
    assert "entscheidung.py pruefen" in warten, "nach jeder Wartemeldung prüfen"
    assert re.search(r"pruefen.{0,300}?\bablegen\b|\bablegen\b.{0,300}?pruefen", text, re.S), "vor jedem ablegen"
    assert re.search(r"[Ee]rledigt.{0,300}?schliessen|schliessen.{0,300}?[Ee]rledigt", text, re.S)


# =================================================================================================
# AC-7: der echte Fall, drei Themen zum selben geschlossenen Ticket
# =================================================================================================

def test_ac7_drei_themen_gleiches_ticket_alle_erledigt(ablage):
    abgelegt(ablage, frage_beet())
    abgelegt(ablage, frage_link())
    abgelegt(ablage, frage_link("g3", thema="Vorschau im Link", **{"--frage": "Soll der Link eine Vorschau zeigen?"}))
    assert len(ablage.ordner()) == 3
    assert all(lies(d).get("fuer") is None for d in ablage.ordner())
    r = ablage.befehl("pruefen", FAKE_GH_STATE="CLOSED")
    assert r.returncode == 0, r.stderr
    for d in ablage.ordner():
        t = lies(d)
        assert t["zustand"] == "erledigt", t["thema"]
        assert t["erledigt"]["wo"] == "Ticket geschlossen"
