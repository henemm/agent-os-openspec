"""Erledigte Themen verschwinden aus „Mit dir zu klären“ (#1489), AC-1 bis AC-7.

Spec: docs/specs/fast/erledigte-themen-1489.md

Nur erfundene Daten (Ticket beispiel#812, Themen „Beetplan teilen“, „Link gültig“ ...). Ablage, HOME,
`hc` und `gh` wie in test_leitstand_themen_1379.py; die `gh`-Attrappe hier beantwortet zusätzlich
`gh issue view <nr> --repo <repo> --json state`:
- FAKE_GH_STATE: Zustand für alle Tickets (Vorgabe OPEN), FAKE_GH_STATES: JSON {"<nr>": "<Zustand>"},
- Zustand KAPUTT: Ausgabe ist kein JSON, GH_FEHLER: jeder Aufruf scheitert (Exit 1).

Festlegungen: `entscheidung.py pruefen` (Ticketprüfung aller offenen Themen), `entscheidung.py geprueft
<schlüssel>`, Feld `geprueft` (Epoch-Sekunden), 4-Stunden-Regel in `themen.js zeilen`,
`leitstand_warten.themen_erledigen` ruft die Prüfung auf und meldet ungeprüfte Themen einmal je Prüfstand.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time

import pytest

from test_leitstand_themen_1379 import (  # noqa: F401
    BEET, LINK, REPO, SATZ, abgelegt, ablage, bindung, frage_beet, frage_link, lauf, lies, ruhig, setze_t9,
    welt,
)

COCKPIT = REPO / "core" / "herdr-app" / "openspec-cockpit"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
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
           "    print('kein json' if s == 'KAPUTT' else json.dumps({'state': s}))\n"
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


def roh_von(ablage, rechner="mbp"):
    return {rechner: [{"schluessel": d.name, "text": (d / "thema.json").read_text(encoding="utf-8")}
                      for d in ablage.ordner()]}


def zeilen_js(tmp_path, roh, jetzt_ms):
    """themen.js `zeilen(roh, jetzt)` per node."""
    shutil.copy(COCKPIT / "themen.js", tmp_path / "themen.js")
    (tmp_path / "lauf.mjs").write_text(
        "import fs from 'node:fs'; import * as th from './themen.js';\n"
        "const d = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
        "console.log(JSON.stringify(th.zeilen(d.roh, d.jetzt)));\n", encoding="utf-8")
    r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps({"roh": roh, "jetzt": jetzt_ms}),
                       capture_output=True, text=True, timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def thema_roh(schluessel, zustand="offen", **zeit):
    d = {"ticket": "beispiel#812", "thema": f"Thema {schluessel}", "zustand": zustand,
         "moeglichkeiten": [{"id": "link", "titel": "Teilen per Link", "folge": "Jeder mit dem Link sieht ihn."}],
         "empfehlung": {"id": "link", "grund": "Familie hat selten ein Konto."}, "verlauf": []}
    d.update(zeit)
    return {"schluessel": schluessel, "text": json.dumps(d, ensure_ascii=False)}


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
# AC-2: 4-Stunden-Regel in „Mit dir zu klären“
# =================================================================================================

@braucht_node
class TestAC2Anzeige:
    def test_nur_kuerzlich_gepruefte_themen_sind_offen(self, tmp_path):
        jetzt = 1_800_000_000_000
        s = jetzt / 1000
        roh = {"mbp": [
            thema_roh("frisch", geprueft=s - 1 * STUNDE, abgelegt=s - 10 * STUNDE),
            thema_roh("grenze", geprueft=s - 4 * STUNDE, abgelegt=s - 10 * STUNDE),
            thema_roh("alt-geprueft", geprueft=s - 5 * STUNDE, abgelegt=s - 1 * STUNDE),
            thema_roh("alt-abgelegt", abgelegt=s - 5 * STUNDE),
            thema_roh("jung-abgelegt", abgelegt=s - 1 * STUNDE),
            thema_roh("erledigt", zustand="erledigt", geprueft=s - 60, abgelegt=s - 60),
        ]}
        offen = {z["schluessel"] for z in zeilen_js(tmp_path, roh, jetzt)["offen"]}
        assert offen == {"frisch", "grenze", "jung-abgelegt"}

    def test_alte_themen_bleiben_auf_der_platte_offen(self, ablage, tmp_path):
        abgelegt(ablage, frage_beet())
        altern(ablage, stunden=6)
        assert zeilen_js(tmp_path, roh_von(ablage), time.time() * 1000)["offen"] == []
        ablage.befehl("pruefen", FAKE_GH_STATE="OPEN")
        assert ablage.thema(BEET)["zustand"] == "offen"
        r = ablage.befehl("themen")
        assert ablage.schluessel(BEET) in r.stdout


# =================================================================================================
# AC-3: ablegen und geprueft setzen den Prüfstand
# =================================================================================================

class TestAC3Geprueft:
    def test_ablegen_setzt_geprueft(self, ablage):
        vor = time.time()
        abgelegt(ablage, frage_beet())
        g = ablage.thema(BEET).get("geprueft")
        assert isinstance(g, (int, float)) and vor - 1 <= g <= time.time() + 1

    def test_ersetzte_frage_setzt_geprueft_neu(self, ablage):
        abgelegt(ablage, frage_beet())
        altern(ablage, stunden=6)
        vor = time.time()
        abgelegt(ablage, frage_beet("g2"))
        g = ablage.thema(BEET).get("geprueft")
        assert isinstance(g, (int, float)) and g >= vor - 1

    def test_geprueft_befehl_setzt_den_pruefstand(self, ablage):
        abgelegt(ablage, frage_beet())
        altern(ablage, stunden=6)
        vor = time.time()
        r = ablage.befehl("geprueft", ablage.schluessel(BEET))
        assert r.returncode == 0, r.stderr
        t = ablage.thema(BEET)
        assert t["geprueft"] >= vor - 1 and t["zustand"] == "offen"

    def test_geprueft_unbekannt_exit_1_nichts_geschrieben(self, ablage):
        abgelegt(ablage, frage_beet())
        vorher = (ablage.ordner_von(BEET) / "thema.json").read_bytes()
        r = ablage.befehl("geprueft", "beispiel-812-gibt-es-nicht")
        assert r.returncode == 1
        assert "invalid choice" not in r.stderr, r.stderr  # Befehl gibt es
        assert not (ablage.themen / "beispiel-812-gibt-es-nicht").exists()
        assert (ablage.ordner_von(BEET) / "thema.json").read_bytes() == vorher

    def test_geprueft_nicht_offen_exit_1_nichts_geschrieben(self, ablage):
        abgelegt(ablage, frage_beet())
        assert ablage.schliessen(SATZ).returncode == 0
        vorher = (ablage.ordner_von(BEET) / "thema.json").read_bytes()
        r = ablage.befehl("geprueft", ablage.schluessel(BEET))
        assert r.returncode == 1
        assert "invalid choice" not in r.stderr, r.stderr
        assert (ablage.ordner_von(BEET) / "thema.json").read_bytes() == vorher


# =================================================================================================
# AC-4: Wartemeldung nennt ungeprüfte Themen einmal je Prüfstand
# =================================================================================================

def zeilen_zu(zeilen, name=BEET):
    return [z for z in zeilen if name in z]


class TestAC4Meldung:
    def test_ungeprueftes_thema_einmal_je_pruefstand(self, ablage, takt):
        abgelegt(ablage, frage_beet())
        abgelegt(ablage, frage_link())
        altern(ablage, BEET, stunden=5)
        erste = takt()
        [zeile] = zeilen_zu(erste)
        assert re.search(r"4 Stunden", zeile) and "nicht geprüft" in zeile, zeile
        assert "schliessen" in zeile and "geprueft" in zeile, zeile
        assert zeilen_zu(erste, LINK) == []  # frisch geprüftes Thema nicht genannt
        assert zeilen_zu(takt()) == []  # derselbe Prüfstand nicht erneut
        assert ablage.thema(BEET)["zustand"] == "offen"
        altern(ablage, BEET, stunden=7)  # neuer Prüfstand, wieder zu alt
        assert len(zeilen_zu(takt())) == 1

    def test_frisches_und_wieder_geprueftes_thema_ohne_meldung(self, ablage, takt):
        abgelegt(ablage, frage_beet())
        assert zeilen_zu(takt()) == []
        altern(ablage, stunden=5)
        assert ablage.befehl("geprueft", ablage.schluessel(BEET)).returncode == 0
        assert zeilen_zu(takt()) == []

    def test_ohne_feld_gilt_abgelegt(self, ablage, takt):
        abgelegt(ablage, frage_beet())
        altern(ablage, stunden=5, feld_weg=True)
        assert len(zeilen_zu(takt())) == 1

    def test_wartemeldung_im_echten_takt(self, bindung, tmp_path):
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
        t["geprueft"] = t["abgelegt"] = time.time() - 5 * STUNDE
        (ordner / "thema.json").write_text(json.dumps(t, ensure_ascii=False), encoding="utf-8")
        code, _, err = lauf(w)
        assert code == 2, err
        assert len([z for z in err.splitlines() if BEET in z and "nicht geprüft" in z]) == 1, err
        _, _, err = lauf(w, sekunden=3)
        assert BEET not in err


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
def test_ac6_anleitung_pruefen_und_geprueft(datei):
    text = (REPO / datei).read_text(encoding="utf-8")
    assert "entscheidung.py pruefen" in text
    assert "entscheidung.py geprueft" in text
    start = text.split("## Beim Start", 1)[1].split("\n## ", 1)[0]
    assert "entscheidung.py pruefen" in start and "/clear" in start, "bei Start und nach /clear prüfen"
    warten = text.split("## Wartemeldungen", 1)[1].split("\n## ", 1)[0]
    assert "entscheidung.py pruefen" in warten, "nach jeder Wartemeldung prüfen"
    assert re.search(r"pruefen.{0,300}?\bablegen\b|\bablegen\b.{0,300}?pruefen", text, re.S), "vor jedem ablegen"
    assert re.search(r"[Ee]rledigt.{0,300}?schliessen|schliessen.{0,300}?[Ee]rledigt", text, re.S)


# =================================================================================================
# AC-7: der echte Fall, drei Themen zum selben geschlossenen Ticket
# =================================================================================================

def test_ac7_drei_themen_gleiches_ticket_alle_erledigt(ablage, tmp_path):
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
    if NODE:
        assert zeilen_js(tmp_path, roh_von(ablage), time.time() * 1000)["offen"] == []
