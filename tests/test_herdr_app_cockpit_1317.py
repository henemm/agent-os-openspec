"""Cockpit, Hineinzoomen (#1317, Schritt 1): Issue-Zeilen je Epic mit Stand, Phase und Wer, Klartext des Stands,
Zoomstufen in main.js. Logik über node; nur erfundene Daten."""
import re

from test_herdr_app_cockpit_1229 import braucht_node, sitzung
from test_herdr_app_cockpit_1282 import BILD, COCKPIT, SHOP, jsb, projekt  # noqa: F401


def lage(jsb):
    s = [dict(sitzung("t1", seit=3, ticket="120"), schritt="Spezifikation"),
         dict(sitzung("t2", status="working", seit=12, ticket="118"), schritt="Bau")]
    p = projekt(jsb(BILD, s=s, gh=SHOP), "shop")
    return {z["nr"]: z for z in p["epics"]}, p


@braucht_node
class TestSchritte:
    def test_stand_phase_wer_je_issue(self, jsb):  # AC-1
        epics, _ = lage(jsb)
        issues = {str(i["nr"]): i for i in epics["20"]["schritte"]}
        assert (issues["120"]["stand"], issues["120"]["phase"]) == ("wartet", "Spezifikation")
        assert (issues["118"]["stand"], issues["118"]["phase"]) == ("laeuft", "Bau")
        assert issues["118"]["wer"]["rechner"] == "iMac" and issues["118"]["wer"]["since"]
        assert (issues["121"]["stand"], issues["121"]["phase"]) == ("offen", "") and not issues["121"]["wer"]
        assert (issues["115"]["stand"], issues["115"]["phase"]) == ("fertig", "") and not issues["115"]["wer"]

    def test_zahlen_stimmen_mit_der_uebersicht(self, jsb):  # AC-1
        epics, _ = lage(jsb)
        z = epics["20"]
        assert sum(1 for i in z["schritte"] if i["stand"] == "fertig") == 3
        assert (z["fertig"], z["gesamt"]) == (4, 10)  # Blätter, wie Übersicht und Backlog

    def test_keine_frage_und_keine_sitzung_geht_verloren(self, jsb):  # AC-4
        _, p = lage(jsb)
        in_epics = sum(len(z["wartet"]) for z in p["epics"]) + len(p["ohneEpic"]["wartet"])
        assert in_epics == len(p["wartet"]) == 1
        assert sum(len(z["laeuft"]) for z in p["epics"]) + len(p["ohneEpic"]["laeuft"]) == len(p["laeuft"]) == 1


@braucht_node
class TestStandText:
    def test_klartext(self, jsb):  # AC-2
        t = lambda i: jsb("return m.standText(d.i);", i=i)  # noqa: E731
        assert t({"stand": "wartet", "phase": "Spezifikation"}) == "wartet auf dich · Spezifikation"
        assert t({"stand": "wartet", "phase": ""}) == "wartet auf dich"
        assert t({"stand": "laeuft", "phase": "Bau"}) == "Bau"
        assert t({"stand": "offen", "phase": ""}) == "offen"
        assert t({"stand": "fertig", "phase": ""}) == "fertig"


class TestQuelle:
    def main(self):
        return (COCKPIT / "main.js").read_text(encoding="utf-8")

    def test_texte_der_stufen(self):  # AC-3
        main = self.main() + (COCKPIT / "leiste.js").read_text(encoding="utf-8")  # #1334: Stufe 2 und Leiste in leiste.js
        for text in ("‹ Zurück · esc", "Alle Projekte", "Ruhen · kein Issue in Arbeit", "Epic / Fortschritt / Sitzungen",
                     "Nr. / Issue / Stand / Wer arbeitet daran", "Antworten", "Heute fertig", "weitere offene Issues",
                     "Klick auf ein Epic zeigt seine Issues", "Zurück zeigt wieder das ganze Projekt", "standText", "von"):
            assert text in main, text

    def test_esc_geht_eine_stufe_zurueck(self):  # AC-3
        assert re.search(r"Escape", self.main()) and re.search(r"zoom", self.main(), re.I)


# Befunde aus dem iMac-Fensterbeleg (Kommentar 7884288914): Schritt in „Läuft gerade“ abgeschnitten, Zoom in ein Unter-Epic.
def _rumpf(main, name):
    """Quelltext einer Methode von `name(` bis zur nächsten Methode auf Klassenebene."""
    m = re.search(r"\n  " + name + r"\(.*?(?=\n  [a-zA-Z]\w*\([^)]*\) \{)", main, re.S)
    assert m, name
    return m.group(0)


class TestLaeuftGerade:
    def main(self):
        return (COCKPIT / "main.js").read_text(encoding="utf-8")

    # Seit #1334 steht „Läuft gerade“ in der Leiste „Jetzt gerade“ (ein Satz je Sitzung), nicht mehr als Spalte der Stufe 2.
    def test_schritt_wird_nicht_abgeschnitten(self):
        lauf = re.search(r"const lauf = \(s, i\) => (.*?);\n", (COCKPIT / "leiste.js").read_text(encoding="utf-8"), re.S).group(1)
        assert "truncate" not in lauf and "sitzungSatz(s)" in lauf and "s.rechner" in lauf

    def test_spalte_breit_genug(self):
        # „#22 Spezifikation“ bzw. „#1317 Gegenprüfung“ in 12.5 pt: rund 130–150 pt Text; die Leiste ist mindestens 300 breit.
        assert re.search(r"Math\.max\(300, Math\.min\(420, Math\.round\(this\.breite \* 0\.28\)\)\)", self.main())


@braucht_node
class TestUnterEpicDaten:
    def test_unter_epic_hat_eigene_zeile(self, jsb):
        s = [dict(sitzung("t1", seit=3, ticket="133"), schritt="Analyse"),
             dict(sitzung("t2", status="working", seit=12, ticket="132"), schritt="Bau")]
        p = projekt(jsb(BILD, s=s, gh=SHOP), "shop")
        u = {z["nr"]: z for z in p["epics"]}["130"]
        assert u["tiefe"] == 1 and (u["fertig"], u["gesamt"]) == (1, 3)
        stand = {str(i["nr"]): i["stand"] for i in u["schritte"]}
        assert stand == {"131": "fertig", "132": "laeuft", "133": "wartet"}
        assert len(u["wartet"]) == 1 and len(u["laeuft"]) == 1


class TestUnterEpicZoom:
    def main(self):
        return (COCKPIT / "main.js").read_text(encoding="utf-8")

    def test_unter_epic_zeile_klickbar(self):
        rumpf = _rumpf(self.main(), "epicZoom")
        zeile = rumpf[rumpf.rindex("direkt.map"):]  # die gezeichneten Unter-Epic-Zeilen
        assert "on_click" in zeile and "von:" in zeile

    def test_zoomseite_findet_unter_epic(self):
        assert re.search(r"epicGruppen\(p, true\)", _rumpf(self.main(), "zoomSeite"))



# Leitstand-Bescheid zu AC-5: Maus und Esc sind im Fensterbild nicht belegt, deshalb hier. Zahl und Liste der Epics passen zusammen.
@braucht_node
class TestZahlUndListe:
    def test_unter_epic_zaehlt_nicht_extra(self, jsb):
        _, p = lage(jsb)
        assert any(z["tiefe"] for z in p["epics"])  # Daten enthalten ein Unter-Epic
        haupt = [z for z in p["epics"] if not z["tiefe"]]
        assert jsb("return m.epicAnzahl(d.p);", p=p) == len(haupt) < len(p["epics"])
        assert jsb("return m.rechtsKopf(d.p);", p=p).startswith(f"{len(haupt)} offene Epics")


@braucht_node
class TestZoomZurueck:
    def schritt(self, jsb, projekt, zoom):
        return jsb("return m.zoomZurueck(d.s);", s={"projekt": projekt, "zoom": zoom})

    def test_esc_und_zurueck_gehen_stufe_fuer_stufe(self, jsb):  # AC-3
        unter = {"epic": "130", "von": {"epic": "100"}}
        assert self.schritt(jsb, "shop", unter) == {"projekt": "shop", "zoom": {"epic": "100"}}  # Unter-Epic -> Epic
        assert self.schritt(jsb, "shop", {"epic": "100"}) == {"projekt": "shop", "zoom": None}  # Epic -> Projekt
        assert self.schritt(jsb, "shop", None) == {"projekt": None, "zoom": None}  # Projekt -> Übersicht


class TestMausUndEsc:
    def main(self):
        return (COCKPIT / "main.js").read_text(encoding="utf-8")

    def test_escape_ruft_zurueck_im_cockpit(self):
        zeile = next(z for z in self.main().splitlines() if z.lstrip().startswith('if (druck') and 'ansicht === "cockpit"' in z)
        assert "this.projekt" in zeile and "this.zurueck(cx)" in zeile
        assert "zoomZurueck(this)" in _rumpf(self.main(), "zurueck")

    def test_klicks_der_zoomstufen(self):
        main = self.main()
        assert '"lw-zz", "‹ Zurück · esc", (_e, cx) => this.zurueck(cx)' in main  # Knopf Zurück
        assert 'teil("lw-zk-1", "Alle Projekte", this.zuStufe(1))' in main and 'teil("lw-zk-2", p.name, this.zuStufe(2))' in main  # Brotkrume
        leiste = (COCKPIT / "leiste.js").read_text(encoding="utf-8")
        assert "this.zoom = zoomAuf(p, e)" in leiste and "von: zoomAuf(p, o)" in leiste  # Klick auf ein Epic: Stufe 3, Unter-Epic merkt das Epic darüber (#1334)
        assert "this.zoom = { epic: u.nr, von: this.zoom }" in main  # Klick auf ein Unter-Epic

    def test_keine_methode_doppelt(self):  # die zweite Definition überschriebe die erste (Epic-Karte gegen Entscheidungs-Karte)
        namen = re.findall(r"^  ([a-zA-Z]\w*)\([^)]*\) \{", self.main(), re.M)
        assert len(namen) == len(set(namen)), sorted({n for n in namen if namen.count(n) > 1})
