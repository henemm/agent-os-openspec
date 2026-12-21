"""Projekte in der Übersicht als eigene, eingeklappt gleich hohe Blöcke (#1371, Entwurf A): je Projekt ein Block mit Kopf,
genau zwei Zeilen fester Höhe und einer Fußzeile. Zeilenwahl und Fußzeilentext über node (modell.js), der Block über den
Zeichenweg mit nachgebildetem gpui (leiste.js). Nur erfundene Daten. AC-7 (ein Rollbalken, nichts abgeschnitten) belegt
nur das Fenster."""
from test_herdr_app_cockpit_1229 import braucht_node, sitzung
from test_herdr_app_cockpit_1282 import BEZAHLEN, GUTSCHEINE, SUCHE, antwort, epic, jsb, nrs, projekt, teil, viele_epics  # noqa: F401
from test_herdr_app_cockpit_1334 import BILD, HARNESS, leitstand, zeichnen as zeichnen_1334

KASSE = epic(90, "Kassenbericht", "kasse", [teil(91, True), teil(92)])
GH = antwort([SUCHE, BEZAHLEN, GUTSCHEINE, KASSE, *viele_epics("garten", 12, start=40)])
ZEILE_H = 40

# Der Harness aus #1334, zusätzlich: Stilaufrufe je Knoten, Hover-Stil, Klickziel und der ganze Baum.
STIL_HARNESS = (HARNESS
                .replace('else if (k === "w") t.breite = a[0];', 'else if (k === "w") { t.breite = a[0]; (t.s ??= {}).w = a[0]; }')
                .replace('else if (["text_color", "bg", "border_color"].includes(k)) benutzt.push(a[0]);',
                         'else { if (["text_color", "bg", "border_color"].includes(k)) benutzt.push(a[0]);'
                         ' (t.s ??= {})[k] = a.length ? (typeof a[0] === "function" ? "fn" : a[0]) : true; }')
                .replace('else if (k === "hover") a[0](baum("hover"));',
                         'else if (k === "hover") { const h = baum("hover"); a[0](h); t.hover = h.__n.s ?? {}; }')
                .replace("return { texte, ids, zustand: { projekt: k.projekt, zoom: k.zoom }, finde: id => finde(wurzel, id) };",
                         "const ser = n => ({ name: n.name, id: n.id ?? null, s: n.s ?? {}, hover: n.hover ?? null, klick: Boolean(n.click),"
                         " kids: n.kids.map(c => (c && c.__n ? ser(c.__n) : c === null || c === undefined || c === false || c === '' ? null : String(c))).filter(x => x !== null) });"
                         " return { texte, ids, zustand: { projekt: k.projekt, zoom: k.zoom }, baum: ser(wurzel), finde: id => finde(wurzel, id) };"))
assert STIL_HARNESS.count("ser(wurzel)") == 1 and "t.hover" in STIL_HARNESS and "(t.s ??= {})[k]" in STIL_HARNESS


def zeichnen(tmp_path, monkeypatch, **kw):
    import test_herdr_app_cockpit_1334 as t1334
    monkeypatch.setattr(t1334, "HARNESS", STIL_HARNESS)
    kw.setdefault("gh", GH)
    kw.setdefault("t", [leitstand("45", projekt="garten")])
    kw.setdefault("s", SITZUNGEN)
    return zeichnen_1334(tmp_path, **kw)


# shop: an Bezahlen (#20) arbeitet eine Sitzung; leer: nur eine ruhende Sitzung, kein Epic.
SITZUNGEN = [sitzung("t2", status="working", seit=12, ticket="118"), sitzung("t5", status="idle", projekt="leer", ticket="")]


def finde(n, id):
    if isinstance(n, str):
        return None
    if n["id"] == id:
        return n
    return next((x for x in (finde(k, id) for k in n["kids"]) if x), None)


def alle(n, pred):
    if isinstance(n, str):
        return []
    return ([n] if pred(n) else []) + [x for k in n["kids"] for x in alle(k, pred)]


def texte(n):
    return [n] if isinstance(n, str) else [x for k in n["kids"] for x in texte(k)]


def block(bild, name):
    b = finde(bild["baum"], f"lw-r-{name}")
    assert b, name
    return b


def teile(b):
    return [k for k in b["kids"] if not isinstance(k, str)]


def text_knoten(n, text):
    return next(k for k in alle(n, lambda x: any(c == text for c in x["kids"] if isinstance(c, str))))


PROJEKTE = ("garten", "kasse", "shop", "leer")  # 12 Epics, 1 Epic, 3 Epics samt Unter-Epic, kein Epic (ruht)


@braucht_node
class TestFesteHoehe:
    def test_jeder_block_kopf_zwei_zeilen_fuss_gleiche_hoehe(self, tmp_path, monkeypatch):  # AC-1
        for breite in (1400, 900):
            bild = zeichnen(tmp_path, monkeypatch, breite=breite)[0]
            hoehen = {}
            for name in PROJEKTE:
                k = teile(block(bild, name))
                assert len(k) == 4, (name, breite)  # Kopf, zwei Zeilen, Fußzeile
                assert all("h" in x["s"] and "min_h" not in x["s"] for x in k), (name, [x["s"] for x in k])
                assert k[1]["s"]["h"] == k[2]["s"]["h"] == ZEILE_H
                hoehen[name] = tuple(x["s"]["h"] for x in k)
            assert len(set(hoehen.values())) == 1, hoehen

    def test_ruhende_projekte_zeigen_ihre_epics(self, tmp_path, monkeypatch):  # AC-1
        bild = zeichnen(tmp_path, monkeypatch)[0]
        assert "Kassenbericht" in texte(block(bild, "kasse"))  # ruht, trotzdem zwei Zeilen statt einer Kopfzeile
        assert "ruht · 1 Epic, nicht in Arbeit" in texte(teile(block(bild, "kasse"))[0])


@braucht_node
class TestZeilenwahl:
    def wahl(self, jsb, gh, s=(), t=(), name="shop"):
        return projekt(jsb(BILD, s=list(s), gh=gh, t=list(t)), name)

    def test_beauftragt_vor_frage_vor_arbeit_sonst_reihenfolge(self, jsb):  # AC-2
        e = viele_epics("shop", 4)  # 40 41 42 43
        offen = [str(x["subIssues"]["nodes"][1]["number"]) for x in e]
        s = [sitzung("t1", seit=3, ticket=offen[2]), sitzung("t2", status="working", ticket=offen[1])]
        p = self.wahl(jsb, antwort(e), s=s, t=[leitstand("43")])
        assert nrs(p["sichtbar"]) == ["43", "42"]
        p = self.wahl(jsb, antwort(e), s=s)
        assert nrs(p["sichtbar"]) == ["42", "41"]
        p = self.wahl(jsb, antwort(e))
        assert nrs(p["sichtbar"]) == ["40", "41"]  # nichts los: bisherige Reihenfolge
        assert [z.get("nr") for z in p["zwei"]] == ["40", "41"]

    def test_ohne_epic_belegt_die_zweite_zeile_ohne_epics_die_erste(self, jsb):  # AC-2
        s = [sitzung("t2", status="working", ticket="118"), sitzung("t3", status="working", seit=4, ticket="")]
        p = self.wahl(jsb, antwort([SUCHE, BEZAHLEN, GUTSCHEINE]), s=s)
        assert nrs(p["sichtbar"]) == ["20"] and len(p["zwei"]) == 2
        assert "nr" not in p["zwei"][1] and [x["address"] for x in p["zwei"][1]["laeuft"]] == ["t3"]
        p = self.wahl(jsb, antwort([]), s=[sitzung("t3", status="working", ticket="")])
        assert p["sichtbar"] == [] and len(p["zwei"]) == 1 and "nr" not in p["zwei"][0]

    def test_unter_epic_mit_eigener_frage_kann_zeile_sein(self, jsb):  # AC-2
        p = self.wahl(jsb, antwort([SUCHE, BEZAHLEN, GUTSCHEINE]), s=[sitzung("t1", seit=3, ticket="132")])
        assert nrs(p["sichtbar"]) == ["20", "130"]  # Frage im Unter-Epic: Epic darüber zählt sie mit, beide vorn

    def test_zeichnet_die_gewaehlten_zeilen_flach(self, tmp_path, monkeypatch):  # AC-2
        bild = zeichnen(tmp_path, monkeypatch)[0]
        g = teile(block(bild, "garten"))
        assert "Thema 5" in texte(g[1]) and "#45" in texte(g[1]) and "beauftragt" in texte(g[1])
        assert not any(x.startswith("Epic #") for x in texte(block(bild, "garten")))  # „Titel #N Marken“ auf einer Zeile
        s = teile(block(bild, "shop"))
        assert "Bezahlen" in texte(s[1]) and "#20" in texte(s[1])
        k = teile(block(bild, "kasse"))
        assert texte(k[2]) == [] and k[2]["s"]["h"] == ZEILE_H  # leere zweite Zeile bleibt als Platz

    def test_unter_epic_eingerueckt(self, tmp_path, monkeypatch):  # AC-2
        bild = zeichnen(tmp_path, monkeypatch, s=[sitzung("t1", seit=3, ticket="132")])[0]
        s = teile(block(bild, "shop"))
        assert "Gutscheine" in texte(s[2]) and "#130" in texte(s[2])
        assert s[2]["s"]["pl"] > s[1]["s"]["pl"]

    def test_ohne_epic_gezeichnet(self, tmp_path, monkeypatch):  # AC-2
        s = SITZUNGEN + [sitzung("t3", status="working", seit=4, ticket="")]
        z = teile(block(zeichnen(tmp_path, monkeypatch, s=s)[0], "shop"))
        assert "Bezahlen" in texte(z[1]) and "Ohne Epic" in texte(z[2])


@braucht_node
class TestFusszeile:
    def test_texte_je_zahl(self, tmp_path, monkeypatch, jsb):  # AC-3
        b = jsb(BILD, s=SITZUNGEN, gh=GH, t=[leitstand("45", projekt="garten")])
        assert [projekt(b, n)["fussText"] for n in PROJEKTE] == ["+ 10 weitere Epics", "Alle Epics sichtbar", "+ 1 weiteres Epic", "Alle Epics sichtbar"]
        assert [projekt(b, n)["weitere"] for n in PROJEKTE] == [10, 0, 1, 0]  # Unter-Epics zählen mit
        bild = zeichnen(tmp_path, monkeypatch)[0]
        for n, text in zip(PROJEKTE, ("+ 10 weitere Epics", "Alle Epics sichtbar", "+ 1 weiteres Epic", "Alle Epics sichtbar")):
            assert texte(teile(block(bild, n))[3]) == [text], n

    def test_verdeckte_fragen(self, jsb):  # AC-3
        gh = antwort([*viele_epics("shop", 3), BEZAHLEN, GUTSCHEINE])
        t = [leitstand("40"), leitstand("41", adresse="t3"), leitstand("42", adresse="t4")]
        p = projekt(jsb(BILD, s=[sitzung("t1", seit=3, ticket="132")], gh=gh, t=t), "shop")
        assert p["fussText"] == "+ 3 weitere Epics · davon 1 mit Frage"  # Gutscheine hat die Frage, Bezahlen darüber ist auch verdeckt
        p = projekt(jsb(BILD, s=[sitzung("t1", seit=3, ticket="132")], gh=gh, t=t[:1]), "shop")
        assert nrs(p["sichtbar"]) == ["40", "20"]
        assert p["fussText"] == "+ 3 weitere Epics"  # die Frage steht schon am gezeigten Epic darüber
        p = projekt(jsb(BILD, s=[sitzung("t1", seit=3, ticket="405")], gh=gh, t=t[:2]), "shop")
        assert p["fussText"] == "+ 3 weitere Epics · davon 1 mit Frage"  # Epic #42 mit Frage, hinter zwei beauftragten


@braucht_node
class TestAufZu:
    def test_fusszeile_klappt_auf_und_zu(self, tmp_path, monkeypatch):  # AC-4
        b = zeichnen(tmp_path, monkeypatch, aktionen=[{"klick": "lw-rw-garten"}, {"klick": "lw-rw-garten"}])
        auf = teile(block(b[1], "garten"))
        assert len(auf) == 1 + 12 + 1 and texte(auf[-1]) == ["weniger zeigen"]
        assert all(x["s"].get("h") == ZEILE_H for x in auf[1:-1])
        assert len(teile(block(b[2], "garten"))) == 4 and texte(teile(block(b[2], "garten"))[3]) == ["+ 10 weitere Epics"]
        assert b[1]["zustand"]["projekt"] is None  # Aufklappen schlägt das Projekt nicht auf

    def test_kein_pfeil_und_alle_sichtbar_ist_kein_knopf(self, tmp_path, monkeypatch):  # AC-4
        bild = zeichnen(tmp_path, monkeypatch)[0]
        assert not [i for i in bild["ids"] if i.startswith("lw-rp-")]
        assert not {"▶", "▼"} & set(texte(finde(bild["baum"], "lw-zeilen")))
        assert finde(bild["baum"], "lw-rw-garten")["klick"] and not finde(bild["baum"], "lw-rw-kasse")["klick"]


@braucht_node
class TestKeinEpicOffen:
    def test_nur_einmal_ruhend(self, tmp_path, monkeypatch):  # AC-5
        b = block(zeichnen(tmp_path, monkeypatch)[0], "leer")
        assert sum("kein epic offen" in x.lower() for x in texte(b)) == 1
        k = teile(b)
        assert "Kein Epic offen" in texte(k[1]) and texte(k[2]) == []
        assert "ruht" in texte(k[0])

    def test_nur_einmal_mit_ohne_epic(self, tmp_path, monkeypatch):  # AC-5
        s = [sitzung("t2", status="working", ticket="118"), sitzung("t5", status="working", projekt="leer", ticket="")]
        b = block(zeichnen(tmp_path, monkeypatch, s=s)[0], "leer")
        assert sum("kein epic offen" in x.lower() for x in texte(b)) == 1
        k = teile(b)
        assert "Ohne Epic" in texte(k[1]) and "Kein Epic offen" in texte(k[2]) and "läuft" in texte(k[0])


@braucht_node
class TestRahmen:
    def test_rahmen_abstand_groesse_und_hervorhebung(self, tmp_path, monkeypatch):  # AC-6
        bild = zeichnen(tmp_path, monkeypatch)[0]
        for name in PROJEKTE:
            b = block(bild, name)
            assert b["s"].get("border") and b["s"].get("rounded") and b["s"].get("mb", 0) >= 8, b["s"]
            assert b["hover"] and b["klick"], name  # Hervorhebung und Klick am ganzen Block
            assert "border_t" not in b["s"]
        g = block(bild, "garten")
        assert text_knoten(teile(g)[0], "garten")["s"]["text_size"] >= text_knoten(teile(g)[1], "Thema 5")["s"]["text_size"] + 2
        assert not alle(g, lambda n: n is not g and n["hover"] and n["id"] and n["id"].startswith("lw-r-"))

    def test_hell_und_dunkel_gleich(self, tmp_path, monkeypatch):  # AC-6: Farben nur aus dem Theme
        h = zeichnen(tmp_path, monkeypatch, thema="hell")[0]["texte"]
        assert h == zeichnen(tmp_path, monkeypatch, thema="dunkel")[0]["texte"]

