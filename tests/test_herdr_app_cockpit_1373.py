"""Cockpit-Übersicht mit Favoriten (#1373, Entwurf B): Favoriten als volle Blöcke, die übrigen Projekte hinter der Zeile
„N weitere Projekte“ samt Hinweisen und kompakten Einzeilen, Stern zum Setzen und Lösen, Zifferntasten nur für volle Blöcke,
Wahl im Merker `openspec.leitstand` (`favoriten`), archivierte Repos ausgeblendet. Reine Funktionen über node (modell.js),
der Zeichenweg mit nachgebildetem gpui wie in #1371. Nur erfundene Daten. AC-9 (echtes Fenster) belegt nur das Fenster.

Klickziele im Zeichenweg: `lw-weitere` (Zeile „N weitere Projekte“), `lw-e-<Name>` (Einzeile), `lw-stern-<Name>` (Stern im
Blockkopf bzw. in der Einzeile). `favoritenSicht(projekte, favoriten, auf)` liefert `bloecke` (volle Blöcke), `uebrige`,
`zeile` (null oder { text, hinweis }) und `einzeilen` (nur bei `auf`: { name, text })."""
import json

from test_herdr_app_cockpit_1229 import braucht_node, sitzung
from test_herdr_app_cockpit_1282 import BEZAHLEN, GUTSCHEINE, SUCHE, epic, jsb, teil, viele_epics  # noqa: F401
from test_herdr_app_cockpit_1334 import leitstand, zeichnen as zeichnen_1334
from test_herdr_app_cockpit_1371 import GH, KASSE, SITZUNGEN, STIL_HARNESS, alle, block, finde, teile, texte

MERKER = "openspec.leitstand"

# Der Harness aus #1371, zusätzlich: der Merker (shared/setShared) behält, was gesetzt wird, und jedes Bild trägt seinen Stand.
FAV_HARNESS = (STIL_HARNESS
               .replace('export const shared = () => ({ ansicht: "cockpit" }), setShared = (_k, v) => globalThis.__log.geteilt.push(v)',
                        'export const shared = k => globalThis.__d.geteilt?.[k] ?? { ansicht: "cockpit" },'
                        ' setShared = (k, v) => { (globalThis.__d.geteilt ??= {})[k] = v; globalThis.__log.geteilt.push(v); }')
               .replace("return { texte, ids, zustand: { projekt: k.projekt, zoom: k.zoom }, baum: ser(wurzel),",
                        "return { texte, ids, zustand: { projekt: k.projekt, zoom: k.zoom }, geteilt: JSON.parse(JSON.stringify(d.geteilt ?? {})), baum: ser(wurzel),"))
assert FAV_HARNESS.count("globalThis.__d.geteilt?.[k]") == 1 and FAV_HARNESS.count("geteilt: JSON.parse") == 1


def zeichnen(tmp_path, monkeypatch, favoriten=None, geteilt=None, **kw):
    import test_herdr_app_cockpit_1334 as t1334
    monkeypatch.setattr(t1334, "HARNESS", FAV_HARNESS)
    kw.setdefault("gh", GH)
    kw.setdefault("t", [leitstand("45", projekt="garten")])
    kw.setdefault("s", SITZUNGEN)
    if geteilt is None:
        geteilt = {MERKER: {"ansicht": "cockpit", **({} if favoriten is None else {"favoriten": favoriten})}}
    return zeichnen_1334(tmp_path, geteilt=geteilt, **kw)


SICHT = ("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh), {}, m.beauftragt(d.t ?? []));"
         " return { projekte: b.projekte, kopf: m.landkartenKopf(b), zahlen: b.zahlen, sicht: m.favoritenSicht(b.projekte, d.fav, d.auf) };")

# Übersicht ohne Favoriten (wie #1371): garten (beauftragt), shop (läuft), kasse, leer.
REIHE = ["garten", "shop", "kasse", "leer"]
# Fragen in shop (Ticket 120) und leer (ohne Ticket), dazu die arbeitende Sitzung in shop aus SITZUNGEN.
FRAGEN = SITZUNGEN + [sitzung("t1", seit=3, ticket="120"), sitzung("t6", projekt="leer", ticket="")]


def sicht(jsb, fav, auf=False, s=SITZUNGEN, gh=GH):
    return jsb(SICHT, s=list(s), gh=gh, t=[leitstand("45", projekt="garten")], fav=list(fav), auf=auf)


def namen(liste):
    return [p["name"] for p in liste]


def bloecke(bild):
    return [i[len("lw-r-"):] for i in bild["ids"] if i.startswith("lw-r-")]


def favoriten(bild):
    return bild["geteilt"].get(MERKER, {}).get("favoriten", [])


def mit_archiv(epics, heute=(), archiv=None):
    """GitHub-Antwort wie antwort(), dazu die Repos samt isArchived (archiv: {Repo: archiviert}); ohne archiv keine Auskunft."""
    d = {"epics": {"nodes": list(epics)}, "heute": {"nodes": list(heute)}}
    if archiv is not None:
        d["repos"] = {"repositories": {"nodes": [{"name": n, "isArchived": a} for n, a in archiv.items()]}}
    return json.dumps({"data": d})


@braucht_node
class TestOhneFavorit:
    def test_alle_bloecke_keine_zeile(self, jsb):  # AC-1
        for fav in ([], ["altprojekt"]):  # gemerkter Favorit, der nicht (mehr) vorkommt
            x = sicht(jsb, fav)
            assert namen(x["sicht"]["bloecke"]) == REIHE == namen(x["projekte"]), fav
            assert x["sicht"]["uebrige"] == [] and x["sicht"]["zeile"] is None and x["sicht"]["einzeilen"] == []

    def test_gezeichnet_wie_bisher(self, tmp_path, monkeypatch):  # AC-1
        for fav in (None, [], ["altprojekt"]):
            bild = zeichnen(tmp_path, monkeypatch, favoriten=fav)[0]
            assert bloecke(bild) == REIHE, fav
            assert finde(bild["baum"], "lw-weitere") is None
            assert not any("weitere Projekt" in x for x in bild["texte"])
            for name in REIHE:
                assert len(teile(block(bild, name))) == 4  # Kopf, zwei Zeilen, Fußzeile wie #1371


@braucht_node
class TestMitFavorit:
    def test_nur_favoriten_als_bloecke_und_zeile(self, jsb):  # AC-2
        x = sicht(jsb, ["kasse"])
        assert namen(x["sicht"]["bloecke"]) == ["kasse"]
        assert namen(x["sicht"]["uebrige"]) == ["garten", "shop", "leer"]
        assert x["sicht"]["zeile"]["text"] == "3 weitere Projekte"
        x = sicht(jsb, ["shop", "garten"])
        assert namen(x["sicht"]["bloecke"]) == ["garten", "shop"]  # bisherige Reihenfolge, nicht die der Favoriten
        assert x["sicht"]["zeile"]["text"] == "2 weitere Projekte"
        x = sicht(jsb, ["shop", "garten", "kasse"])
        assert x["sicht"]["zeile"]["text"] == "1 weiteres Projekt"

    def test_alle_favoriten_keine_zeile(self, jsb):  # AC-2
        x = sicht(jsb, REIHE)
        assert namen(x["sicht"]["bloecke"]) == REIHE and x["sicht"]["uebrige"] == [] and x["sicht"]["zeile"] is None

    def test_gezeichnet(self, tmp_path, monkeypatch):  # AC-2
        bild = zeichnen(tmp_path, monkeypatch, favoriten=["kasse"])[0]
        assert bloecke(bild) == ["kasse"]
        z = finde(bild["baum"], "lw-weitere")
        assert z and z["klick"] and "3 weitere Projekte" in texte(z)
        assert not [i for i in bild["ids"] if i.startswith("lw-e-")]  # eingeklappt: keine Einzeilen
        assert finde(zeichnen(tmp_path, monkeypatch, favoriten=REIHE)[0]["baum"], "lw-weitere") is None


@braucht_node
class TestHinweise:
    def test_fragen_und_sitzungen_der_uebrigen(self, jsb):  # AC-3
        x = sicht(jsb, ["kasse"], s=FRAGEN)  # Fragen in shop und leer, eine Sitzung arbeitet in shop
        assert x["sicht"]["zeile"]["hinweis"] == "2 Fragen warten · 1 Sitzung arbeitet"
        x = sicht(jsb, ["kasse", "leer"], s=FRAGEN)
        assert x["sicht"]["zeile"]["hinweis"] == "1 Frage wartet · 1 Sitzung arbeitet"
        x = sicht(jsb, ["kasse"])  # keine Frage: nur die arbeitende Sitzung
        assert x["sicht"]["zeile"]["hinweis"] == "1 Sitzung arbeitet"
        s = SITZUNGEN + [sitzung("t3", status="working", seit=4, ticket="121")]
        assert sicht(jsb, ["kasse"], s=s)["sicht"]["zeile"]["hinweis"] == "2 Sitzungen arbeiten"
        x = sicht(jsb, ["shop"])  # Arbeit nur im Favoriten, übrige ruhen
        assert x["sicht"]["zeile"]["hinweis"] == ""

    def test_nur_fragen(self, jsb):  # AC-3
        s = [sitzung("t1", seit=3, ticket="120")]
        assert sicht(jsb, ["kasse"], s=s)["sicht"]["zeile"]["hinweis"] == "1 Frage wartet"

    def test_gezeichnet(self, tmp_path, monkeypatch):  # AC-3
        bild = zeichnen(tmp_path, monkeypatch, favoriten=["kasse"], s=FRAGEN)[0]
        assert bild["geteilt"][MERKER]["favoriten"] == ["kasse"]  # der Harness reicht den Merker durch
        z = finde(bild["baum"], "lw-weitere")
        assert z, "keine Zeile „weitere Projekte“"
        assert any("2 Fragen warten · 1 Sitzung arbeitet" in x for x in texte(z))


@braucht_node
class TestEinzeilen:
    def test_texte(self, jsb):  # AC-4
        x = sicht(jsb, ["garten"], auf=True)
        zustand = {p["name"]: p["zustandText"] for p in x["projekte"]}
        assert namen(x["sicht"]["einzeilen"]) == ["shop", "kasse", "leer"]
        assert [e["text"] for e in x["sicht"]["einzeilen"]] == [
            f"{zustand['shop']} · 2 offene Epics", f"{zustand['kasse']} · 1 offenes Epic", f"{zustand['leer']} · Kein Epic offen"]
        assert sicht(jsb, ["garten"], auf=False)["sicht"]["einzeilen"] == []

    def test_auf_und_zu(self, tmp_path, monkeypatch):  # AC-4
        b = zeichnen(tmp_path, monkeypatch, favoriten=["garten"], aktionen=[{"klick": "lw-weitere"}, {"klick": "lw-weitere"}])
        assert not [i for i in b[0]["ids"] if i.startswith("lw-e-")]
        assert [i for i in b[1]["ids"] if i.startswith("lw-e-")] == ["lw-e-shop", "lw-e-kasse", "lw-e-leer"]
        assert bloecke(b[1]) == ["garten"]  # Einzeilen sind keine Blöcke
        e = finde(b[1]["baum"], "lw-e-kasse")
        assert "☆" in texte(e) and "kasse" in texte(e) and any("1 offenes Epic" in x for x in texte(e))
        assert any("Kein Epic offen" in x for x in texte(finde(b[1]["baum"], "lw-e-leer")))
        assert any("2 offene Epics" in x for x in texte(finde(b[1]["baum"], "lw-e-shop")))
        assert "weniger zeigen" in texte(finde(b[1]["baum"], "lw-weitere"))
        assert "weniger zeigen" not in texte(finde(b[0]["baum"], "lw-weitere"))
        assert not [i for i in b[2]["ids"] if i.startswith("lw-e-")]  # zweiter Klick verbirgt sie
        assert all(x["zustand"]["projekt"] is None for x in b)  # Aufklappen öffnet kein Projekt

    def test_klick_auf_einzeile_oeffnet_projekt(self, tmp_path, monkeypatch):  # AC-4
        b = zeichnen(tmp_path, monkeypatch, favoriten=["garten"], aktionen=[{"klick": "lw-weitere"}, {"klick": "lw-e-shop"}])
        assert b[2]["zustand"]["projekt"] == {"projekt": "shop", "repo": "shop"}


@braucht_node
class TestStern:
    def test_stern_im_kopf(self, tmp_path, monkeypatch):  # AC-5
        bild = zeichnen(tmp_path, monkeypatch, favoriten=["kasse", "shop"])[0]
        assert "★" in texte(teile(block(bild, "kasse"))[0])
        bild = zeichnen(tmp_path, monkeypatch)[0]
        for name in REIHE:
            kopf = teile(block(bild, name))[0]
            assert "☆" in texte(kopf) and "★" not in texte(kopf), name
            assert finde(kopf, f"lw-stern-{name}")["klick"], name

    def test_setzen_und_loesen(self, tmp_path, monkeypatch):  # AC-5
        b = zeichnen(tmp_path, monkeypatch, aktionen=[
            {"klick": "lw-stern-kasse"},  # 1: Favorit im Block setzen
            {"klick": "lw-weitere"},      # 2: übrige zeigen
            {"klick": "lw-stern-shop"},   # 3: Favorit in der Einzeile setzen
            {"klick": "lw-stern-kasse"},  # 4: lösen
            {"klick": "lw-stern-shop"},   # 5: letzten lösen
        ])
        assert favoriten(b[1]) == ["kasse"] and bloecke(b[1]) == ["kasse"]
        assert len(teile(block(b[1], "kasse"))) == 4  # nichts aufgeklappt
        assert not [i for i in b[1]["ids"] if i.startswith("lw-e-")]  # Zeile nicht umgeschaltet
        assert sorted(favoriten(b[3])) == ["kasse", "shop"] and bloecke(b[3]) == ["shop", "kasse"]
        assert [i for i in b[3]["ids"] if i.startswith("lw-e-")] == ["lw-e-garten", "lw-e-leer"]  # Zeile bleibt offen
        assert "weniger zeigen" in texte(finde(b[3]["baum"], "lw-weitere"))
        assert favoriten(b[4]) == ["shop"]
        assert favoriten(b[5]) == [] and bloecke(b[5]) == REIHE  # ohne Favoriten wie bisher
        assert finde(b[5]["baum"], "lw-weitere") is None
        assert all(x["zustand"]["projekt"] is None for x in b)  # Stern öffnet kein Projekt


@braucht_node
class TestZiffern:
    def test_tasten_nur_volle_bloecke(self, tmp_path, monkeypatch):  # AC-6
        b = zeichnen(tmp_path, monkeypatch, favoriten=["kasse", "leer"], aktionen=[{"taste": "1"}, {"taste": "escape"}, {"taste": "2"},
                                                                                  {"taste": "escape"}, {"taste": "3"}])
        assert b[1]["zustand"]["projekt"]["projekt"] == "kasse"
        assert b[3]["zustand"]["projekt"]["projekt"] == "leer"
        assert b[5]["zustand"]["projekt"] is None  # keine dritte Taste: übrige Projekte haben keine
        for name, n in (("kasse", "1"), ("leer", "2")):
            assert n in texte(teile(block(b[0], name))[0])

    def test_einzeilen_ohne_taste(self, tmp_path, monkeypatch):  # AC-6
        bild = zeichnen(tmp_path, monkeypatch, favoriten=["garten"], aktionen=[{"klick": "lw-weitere"}])[1]
        for name in ("shop", "kasse", "leer"):
            assert not set(texte(finde(bild["baum"], f"lw-e-{name}"))) & set("123456789"), name

    def test_kopfzeile_zaehlt_alle(self, tmp_path, monkeypatch):  # AC-6
        ohne = zeichnen(tmp_path, monkeypatch)[0]["texte"]
        mit = zeichnen(tmp_path, monkeypatch, favoriten=["kasse"])[0]["texte"]
        kopf = "1 Epic beauftragt, an keinem wird gearbeitet · 15 offene Epics · 18 von 37 Issues fertig"
        assert kopf in ohne and kopf in mit


@braucht_node
class TestMerker:
    def test_wahl_nach_neustart(self, tmp_path, monkeypatch):  # AC-7
        b = zeichnen(tmp_path, monkeypatch, aktionen=[{"klick": "lw-stern-garten"}])
        assert b[1]["geteilt"][MERKER]["favoriten"] == ["garten"]
        assert b[1]["geteilt"][MERKER].get("ansicht") == "cockpit"  # der übrige Stand bleibt
        neu = zeichnen(tmp_path, monkeypatch, geteilt=b[1]["geteilt"])[0]  # Neustart: Stand neu geladen
        assert bloecke(neu) == ["garten"] and finde(neu["baum"], "lw-weitere")

    def test_schluessel_ist_die_gruppe(self, tmp_path, monkeypatch):  # AC-7
        s = SITZUNGEN + [sitzung("t7", status="idle", projekt="Obst-Garten", ticket="")]
        b = zeichnen(tmp_path, monkeypatch, s=s, aktionen=[{"klick": "lw-stern-Obst-Garten"}])
        assert b[1]["geteilt"][MERKER]["favoriten"] == ["obstgarten"]  # gruppe(), nicht der Anzeigename
        assert bloecke(b[1]) == ["Obst-Garten"]

    def test_ordner_und_rechner_teilen_die_wahl(self, jsb):  # AC-7
        s = SITZUNGEN + [dict(sitzung("t7", status="working", projekt="Obst-Garten", ticket=""), rechner="iMac"),
                         dict(sitzung("t8", status="working", projekt="obst_garten", ticket=""), rechner="MacBook")]
        x = sicht(jsb, ["obstgarten"], s=s)
        assert len(x["sicht"]["bloecke"]) == 1 and x["sicht"]["bloecke"][0]["name"].lower().replace("_", "-") == "obst-garten"
        assert len(x["sicht"]["bloecke"][0]["laeuft"]) == 2  # beide Sitzungen im einen Block
        assert x["sicht"]["zeile"]["text"] == "4 weitere Projekte"


ALT = epic(80, "Altlast", "alt", [teil(81), teil(82, True)])
ALT_HEUTE = [{"number": 83, "title": "Abgeschlossen", "closedAt": "2026-12-18T18:00:00Z", "repository": {"name": "alt"}}]
ALT_SITZUNGEN = [sitzung("t9", status="working", projekt="alt", ticket="81"), sitzung("t10", projekt="alt", ticket="81")]
GH_EPICS = [SUCHE, BEZAHLEN, GUTSCHEINE, KASSE, *viele_epics("garten", 12, start=40)]


@braucht_node
class TestArchiv:
    def test_abfrage_und_ausgithub(self, jsb):  # AC-8
        assert "isArchived" in jsb("return m.ABFRAGE('2026-12-19T00:00:00Z');")
        g = jsb("return m.ausGithub(d.gh);", gh=mit_archiv(GH_EPICS, archiv={"alt": True, "shop": False, "kasse": False}))
        assert g["archiviert"] == ["alt"]
        assert jsb("return m.ausGithub(d.gh);", gh=mit_archiv(GH_EPICS))["archiviert"] == []  # ohne Auskunft keines archiviert

    def test_archiviertes_repo_fehlt_ueberall(self, jsb):  # AC-8
        s = SITZUNGEN + ALT_SITZUNGEN
        mit = sicht(jsb, ["kasse"], auf=True, s=s, gh=mit_archiv([*GH_EPICS, ALT], ALT_HEUTE, {"alt": True, "shop": False}))
        ohne = sicht(jsb, ["kasse"], auf=True, s=SITZUNGEN, gh=mit_archiv(GH_EPICS, archiv={"shop": False}))
        assert "alt" not in namen(mit["projekte"])
        assert mit["sicht"]["zeile"] == ohne["sicht"]["zeile"]  # Zählung und Hinweise ohne Sitzungen/Fragen aus „alt“
        assert namen(mit["sicht"]["einzeilen"]) == namen(ohne["sicht"]["einzeilen"])
        assert mit["kopf"] == ohne["kopf"] and mit["zahlen"] == ohne["zahlen"]  # Kopfzeile samt „heute fertig“
        shop = [p for p in mit["projekte"] if p["name"] == "shop"]
        assert shop == [p for p in ohne["projekte"] if p["name"] == "shop"]  # nicht archiviert: unverändert

    def test_ohne_auskunft_bleibt_alles(self, jsb):  # AC-8
        x = sicht(jsb, [], s=SITZUNGEN + ALT_SITZUNGEN, gh=mit_archiv([*GH_EPICS, ALT], ALT_HEUTE))
        assert "alt" in namen(x["projekte"]) and "alt" in namen(x["sicht"]["bloecke"])

    def test_gezeichnet(self, tmp_path, monkeypatch):  # AC-8
        gh = mit_archiv([*GH_EPICS, ALT], ALT_HEUTE, {"alt": True})
        assert bloecke(zeichnen(tmp_path, monkeypatch, gh=gh, s=SITZUNGEN + ALT_SITZUNGEN)[0]) == REIHE  # ohne Favoriten: kein Block „alt“
        b = zeichnen(tmp_path, monkeypatch, favoriten=["kasse"], gh=gh, s=SITZUNGEN + ALT_SITZUNGEN, aktionen=[{"klick": "lw-weitere"}])
        assert bloecke(b[0]) == ["kasse"] and "lw-e-alt" not in b[1]["ids"]
        assert "3 weitere Projekte" in texte(finde(b[0]["baum"], "lw-weitere"))
        assert "Altlast" not in b[0]["texte"]
        assert "1 Epic beauftragt, an keinem wird gearbeitet · 15 offene Epics · 18 von 37 Issues fertig" in b[0]["texte"]


NEU = epic(85, "Neuanfang", "neu", [teil(86), teil(87, True)])
NEU_HEUTE = [{"number": 88, "title": "Erledigt", "closedAt": "2026-12-18T17:00:00Z", "repository": {"name": "neu"}}]
GRUPPE = ("const pj = await import('./projekte.js'); pj.anzeigeSetzen(JSON.stringify({ imac: { anzeige: { Gruppe: ['alt', 'neu'] } } }));"
          " const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh), {}, []);"
          " return b.projekte.map(p => ({ name: p.name, epics: p.epics.map(z => z.nr), heute: p.heute.map(h => h.nr),"
          " sitzungen: p.sitzungen.map(x => x.address), wartet: p.wartet.length })).concat([b.zahlen]);")


@braucht_node
class TestArchivJeRepo:
    def test_gruppe_mit_archiviertem_und_aktivem_repo(self, jsb):  # AC-8: Archiv gilt je Repo, nicht je Gruppe (F001)
        s = [sitzung("t9", status="working", projekt="alt", ticket="81"), sitzung("t10", projekt="alt", ticket="81"),
             sitzung("t11", status="working", projekt="neu", ticket="86")]
        gh = mit_archiv([ALT, NEU], ALT_HEUTE + NEU_HEUTE, {"alt": True, "neu": False})
        *projekte, zahlen = jsb(GRUPPE, s=s, gh=gh)
        assert [p["name"] for p in projekte] == ["Gruppe"]
        p = projekte[0]
        assert p["epics"] == ["85"] and p["heute"] == ["88"] and p["sitzungen"] == ["t11"] and p["wartet"] == 0
        z = {x["id"]: x["n"] for x in zahlen}
        assert z["heute"] == 1 and z["wartet"] == 0 and z["laeuft"] == 1
        *nur_alt, _ = jsb(GRUPPE, s=s[:2], gh=mit_archiv([ALT], ALT_HEUTE, {"alt": True}))
        assert nur_alt == []  # nichts mehr in der Gruppe: sie verschwindet

    def test_kaputter_merker_wirft_nicht(self, tmp_path, monkeypatch):  # AC-7 (F002): favoriten kein Array
        b = zeichnen(tmp_path, monkeypatch, favoriten="kaputt", aktionen=[{"klick": "lw-stern-kasse"}])
        assert bloecke(b[0]) == REIHE and favoriten(b[1]) == ["kasse"]
