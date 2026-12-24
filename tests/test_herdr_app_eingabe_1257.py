"""Festes Eingabefeld im Leitstand der Herdr-App (#1257): Empfänger, Lage, Zustellung, Antwort. Logik über node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

CORE = Path(__file__).resolve().parents[1] / "core/herdr-app"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node fehlt")

RAHMEN = "─" * 60
BILD = f"""❯ Was ist offen?

⏺ Nichts ist offen.

✻ Worked for 3s

❯ Was läuft gerade, und was kommt
  danach?

⏺ Ich sehe nach.

  Ran 2 shell commands

⏺ Zwei Aufgaben laufen, beide sind heute Abend voraussichtlich
  fertig.

  - Suche: im Bau
  - Kasse: in der Abnahme

✻ Worked for 12s · done 8:18

{RAHMEN} leitstand ─
❯ Vorschlag der Eingabezeile
{RAHMEN}
  ⏵⏵ auto mode on"""


@pytest.fixture
def js(tmp_path):
    for name, quelle in {"gespraech.js": "openspec-cockpit/gespraech.js", "leitstand.js": "openspec-leitstand/leitstand.js",
                         "projekte.js": "openspec-projekte/modell.js", "lagebild.js": "openspec-tickets/lagebild.js",
                         "modell.js": "openspec-cockpit/modell.js", "backlog.js": "openspec-cockpit/backlog.js",  # Rechnername (#1532)
                         "balken.js": "openspec-cockpit/balken.js", "entscheidungen.js": "openspec-cockpit/entscheidungen.js"}.items():
        shutil.copy(CORE / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as g from './gespraech.js';\nconst d = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True, timeout=30)
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


def leitstand(adresse="imac/t1", projekt="shop", status="idle", turn=4, labels=True, titel="Leitstand shop"):
    return {"address": adresse, "projekt": projekt, "rechner": "iMac", "status": status, "titel": titel,
            "terminal": {"turn": turn, "state": "live", "labels": {"openspec.rolle": "leitstand"} if labels else {}}}


RECHNER = json.dumps({"iMac": {"ssh": "imac", "ordner": {"shop": "/w/shop", "foto-buch": "/w/foto"}},
                      "Laptop": {"mobil": True, "ordner": {"unterwegs": "/w/u"}}})
AN = [{"name": None, "layout": "ready"}, {"name": "imac", "layout": "ready"}]
AUS = [{"name": None, "layout": "ready"}, {"name": "imac", "layout": "unavailable"}]
WAHL = "const e = g.empfaengerVon(g.empfaenger(d.s, d.r, d.m), d.ziel, d.m); return e && [e.projekt, e.adresse, g.lage(e).art, g.lage(e).knopf];"


class TestEmpfaenger:
    def wahl(self, js, s, ziel=None, m=AN):
        return js(WAHL, s=s, r=RECHNER, m=m, ziel=ziel)

    def test_ohne_wahl_der_laufende_leitstand(self, js):
        andere = dict(leitstand("t9", "blog", labels=False, titel="Text"))
        assert self.wahl(js, [andere, leitstand()]) == ["shop", "imac/t1", "bereit", "Senden"]
        assert self.wahl(js, [leitstand(labels=False)])[1] == "imac/t1"  # Bereichsname genügt

    def test_gewaehltes_projekt_ohne_leitstand_wird_startbar_nie_ersetzt(self, js):
        assert self.wahl(js, [leitstand()], {"projekt": "Foto_Buch"}) == ["foto-buch", None, "startbar", "Starten und senden"]
        assert self.wahl(js, [leitstand()], {"projekt": "ohne-ordner"}) == ["ohne-ordner", None, "unmoeglich", ""]

    def test_getrennter_rechner_sendet_und_startet_nicht(self, js):
        ziel = {"projekt": "shop", "adresse": "imac/t1"}
        assert self.wahl(js, [], ziel, AUS) == ["shop", None, "getrennt", ""]
        assert self.wahl(js, [leitstand()], ziel, AUS) == ["shop", "imac/t1", "getrennt", ""]
        assert self.wahl(js, [], {"projekt": "fremd", "adresse": "imac/t7"}, AUS)[2] == "getrennt"

    def test_zwei_leitstaende_gewaehlte_adresse_gilt(self, js):
        s = [leitstand(), leitstand("imac/t2")]
        assert self.wahl(js, s, {"projekt": "shop", "adresse": "imac/t2"})[1] == "imac/t2"

    def test_lage_bei_arbeit_und_rueckfrage(self, js):
        assert self.wahl(js, [leitstand(status="working")])[2:] == ["arbeitet", "Senden"]
        assert self.wahl(js, [leitstand(status="blocked")])[2:] == ["rueckfrage", ""]

    def test_maschinen_zuordnung_aus_der_einrichtung_gilt(self, js):  # F002
        m = [{"name": "studio", "layout": "ready"}]
        ausdruck = "return g.empfaenger([], d.r, d.m, d.z).map(e => [e.projekt, e.erreichbar, e.ort.maschine]);"
        assert js(ausdruck, r=RECHNER, m=m, z={"iMac": "studio"}) == [["foto-buch", True, "studio"], ["shop", True, "studio"]]
        assert js(ausdruck, r=RECHNER, m=m)[0][1] is False

    def test_kaputte_rechnerliste_laesst_laufende_stehen(self, js):
        assert js(WAHL, s=[leitstand()], r="kaputt", m=AN)[2] == "bereit"
        assert js(WAHL, s=[], r=None, m=AN) is None


class TestAntwort:
    def test_letzte_antwort_auf_diese_nachricht_ohne_umbruch(self, js):
        erg = js("return g.antwortVom(d.b, d.t);", b=BILD, t="Was läuft gerade, und was kommt danach?")
        assert erg == {"gelesen": True, "antwort": "Zwei Aufgaben laufen, beide sind heute Abend voraussichtlich fertig.\n\n- Suche: im Bau\n- Kasse: in der Abnahme"}

    def test_aeltere_nachricht_bekommt_nur_ihre_antwort(self, js):
        assert js("return g.antwortVom(d.b, 'Was ist offen?').antwort;", b=BILD) == "Nichts ist offen."

    def test_ungelesene_nachricht_zeigt_keine_alte_antwort(self, js):
        assert js("return g.antwortVom(d.b, 'Neue Frage');", b=BILD) == {"gelesen": False, "antwort": ""}
        assert js("return g.antwortVom(d.b, 'Vorschlag der Eingabezeile').gelesen;", b=BILD) is False

    def test_werkzeugzeilen_sind_keine_antwort(self, js):
        b = "❯ Los\n\n⏺ Bash(ls)\n  ⎿  a.txt\n"
        assert js("return g.antwortVom(d.b, 'Los');", b=b) == {"gelesen": True, "antwort": ""}


class TestGehoert:  # F001: eine alte Antwort auf denselben Text ist keine neue
    def gehoert(self, js, status, zug, **n):
        return js("return g.gehoert(d.n, d.s);", n={"turn": 4, "arbeitete": False, **n}, s=leitstand(status=status, turn=zug))

    def test_ruhender_leitstand_erst_ab_dem_neuen_zug(self, js):
        assert [self.gehoert(js, "idle", t) for t in (4, 5)] == [False, True]
        assert self.gehoert(js, "working", 5) is True
        assert self.gehoert(js, "idle", None) is False and self.gehoert(js, "working", 1, turn=None) is True

    def test_arbeitender_leitstand(self, js):
        assert self.gehoert(js, "working", 4, arbeitete=True) is True
        assert self.gehoert(js, "working", 4, arbeitete=True, doppelt=True) is False
        assert self.gehoert(js, "working", 5, arbeitete=True, doppelt=True) is True
        assert self.gehoert(js, "done", 4, arbeitete=True, doppelt=True) is True

    def test_doppelt_gleicher_text_an_dieselbe_adresse(self, js):
        vor = {"adresse": "imac/t1", "text": "Was  ist offen?"}
        erg = js("return [g.doppelt(d.v, 'imac/t1', 'Was ist offen?'), g.doppelt(d.v, 'imac/t2', 'Was ist offen?'), g.doppelt(d.v, 'imac/t1', 'Anders'), g.doppelt(null, 'imac/t1', 'x')];", v=vor)
        assert erg == [True, False, False, False]


class TestStand:
    def stand(self, js, s, gelesen=None, **n):
        n = {"text": "x", "adresse": "imac/t1", "phase": "da", "turn": 4, "arbeitete": False, **n}
        return js("return g.standVon(d.n, d.s, d.g).art;", n=n, s=s, g=gelesen or {"gelesen": False, "antwort": ""})

    def test_verlauf(self, js):
        da = {"gelesen": True, "antwort": "Fertig."}
        assert self.stand(js, leitstand(), phase="zustellung") == "zustellung"
        assert self.stand(js, leitstand()) == "angekommen"
        assert self.stand(js, leitstand(status="working", turn=5)) == "arbeitet"
        assert self.stand(js, leitstand(status="working"), arbeitete=True) == "wartet"
        assert self.stand(js, leitstand(status="working"), da, arbeitete=True) == "arbeitet"
        assert self.stand(js, leitstand(status="blocked"), da) == "rueckfrage"
        assert self.stand(js, leitstand(turn=5), da) == "antwort"
        assert self.stand(js, None) == "weg"

    def test_fertig_aber_nachricht_nicht_auf_dem_bildschirm(self, js):
        assert self.stand(js, leitstand(status="done", turn=5)) == "ohne"


SENDEN = """const rufe = []; const hc = async a => { rufe.push(a); if (d.wurf) throw new Error('x'); return d.r; };
return [await g.senden('imac/t1', d.t, hc), rufe];"""


class TestSenden:
    def test_wortlaut_geht_genau_einmal_und_ohne_force(self, js):
        erg, rufe = js(SENDEN, t="--force ist nur Text", r={"code": 0, "stdout": "", "stderr": ""})
        assert erg is None and rufe == [["send", "--json", "--", "imac/t1", "--force ist nur Text"]]

    def test_fehler_liefern_einen_grund(self, js):
        blockiert = {"code": 9, "stdout": "", "stderr": '{"error":{"kind":"blocked"}}'}
        assert "Rückfrage" in js(SENDEN, t="x", r=blockiert)[0]
        assert "nicht bestätigt" in js(SENDEN, t="x", r={"code": 1, "stdout": "", "stderr": ""})[0]
        assert "nicht bestätigt" in js(SENDEN, t="x", wurf=True)[0]

    def test_start_nimmt_den_auftrag_woertlich_mit(self, js):
        b = js("const e = g.empfaengerVon(g.empfaenger([], d.r, d.m), { projekt: 'shop' }, d.m); return [g.start(e, d.rolle, 'Was ist offen?'), g.start(e, null, 'x')];",
               r=RECHNER, m=AN, rolle='{"leitstand": {}}')
        args = b[0]["args"]
        assert (b[0]["command"], args["name"], args["machine"], args["folder"], args["focus"]) == ("space.new", "Leitstand shop", "imac", "/w/shop", False)
        assert args["task"].endswith("Was ist offen?") and b[1] is None
