"""#1370: Rechnerleiste im Cockpit ein- und ausklappbar (Entwurf B). Eingeklappt eine Zeile mit farbigen Marken in fester
Reihenfolge iMac, MacBook Pro, rennwienix, übrige, dann „Details“; ausgeklappt die Tabelle „Auslastung der Rechner“, Hinweise in
zweiter Zeile; die Wahl steht im Merker `openspec.leitstand` (Schlüssel `rechnerOffen`, Standard eingeklappt). Modell über node
(auslastung.js), Zeichnen über den Harness aus #1334/#1371. Nur erfundene Daten.

Vertrag für die Umsetzung (Ids und Namen, die die Tests lesen):
- auslastung.js: `zeilen()` liefert die feste Reihenfolge; `marke(z, breite)` -> {name, wort, text} mit
  text = "<Name> <belegt>/<Plätze> <Zustand>", unter 760 „MB Pro“ und „weg“.
- main.js: Zeile `lw-rl`, Marke je Rechner `lw-rm-<Name>` (Klick filtert), Knopf `lw-rl-details`; Tabelle `lw-ra`, Kopf `lw-ra-kopf`
  (Klick klappt ein), Zeilen `lw-ra-<Name>` wie bisher.
"""
import re

import pytest

from test_herdr_app_cockpit_1229 import CORE, JETZT, MIN, braucht_node, sitzung
from test_herdr_app_cockpit_1262 import jsa, r  # noqa: F401 (Fixture)
from test_herdr_app_cockpit_1334 import leitstand, zeichnen as zeichnen_1334
from test_herdr_app_cockpit_1371 import GH, STIL_HARNESS, alle, finde, texte

# Harness aus #1371, zusätzlich: geteilter Merker mit Zustand, Aktion {"geteilt": {...}} (andere Ansicht schreibt), Filter im
# Zustand und eingesetzte Felder der Komponente (`d.k`: Messung, letzter Stand, Messzeit).
ERSETZEN = [
    ('const d = globalThis.__d = JSON.parse(fs.readFileSync(0, "utf8"));',
     'const d = globalThis.__d = JSON.parse(fs.readFileSync(0, "utf8"));'
     ' globalThis.__geteilt = { ansicht: "cockpit", ...(d.geteilt ?? {}) };'),
    ('export const shared = () => ({ ansicht: "cockpit" }), setShared = (_k, v) => globalThis.__log.geteilt.push(v),',
     'export const shared = () => globalThis.__geteilt,'
     ' setShared = (_k, v) => { globalThis.__log.geteilt.push(v); globalThis.__geteilt = v; },'),
    ("filter: d.filter ?? null });", "filter: d.filter ?? null, ...(d.k ?? {}) });"),
    ("if (a.taste) k.tastendruck({ key: a.taste, modifiers: {} }, cx);",
     "if (a.taste) k.tastendruck({ key: a.taste, modifiers: {} }, cx);"
     " else if (a.geteilt) Object.assign(globalThis.__geteilt, a.geteilt);"),
    ("zustand: { projekt: k.projekt, zoom: k.zoom }", "zustand: { projekt: k.projekt, zoom: k.zoom, filter: k.filter }"),
    ("console.log(JSON.stringify({ bilder:", "console.log(JSON.stringify({ geteilt: globalThis.__geteilt, bilder:"),
]
HARNESS = STIL_HARNESS
for _alt, _neu in ERSETZEN:
    assert HARNESS.count(_alt) == 1, _alt
    HARNESS = HARNESS.replace(_alt, _neu)

@pytest.fixture(autouse=True)
def als_modul(tmp_path):
    """node vor 22 liest die kopierten .js nur mit "type": "module" als ES-Module (Linux-Rechner: node 18)."""
    (tmp_path / "package.json").write_text('{"type": "module"}', encoding="utf-8")


REIHE = ["iMac", "MacBook Pro", "rennwienix", "wild-server"]


def mb(adresse, status="idle"):
    return {**sitzung(adresse, status=status, ticket=""), "rechner": "MacBook Pro"}


# iMac 2/4 frei (eine arbeitet, eine ruht), MacBook Pro 2/2 voll (zwei ruhen zusätzlich, #1521), rennwienix ausgelastet, wild-server nicht erreichbar.
SITZUNGEN = [sitzung("t2", status="working", seit=12, ticket="118"), sitzung("t5", status="idle", projekt="leer", ticket=""), mb("t7"), mb("t8")]
MESSUNG = {"eigener": "iMac", "rechner": {"rennwienix": r(4, load=5, kerne=4, sperre=True), "wild-server": r(3, erreichbar=False),
                                          "iMac": {**r(4), "arbeitend": 2, "gesamt": 3, "wartet": 0},
                                          "MacBook Pro": {**r(2), "arbeitend": 2, "gesamt": 4, "wartet": 0}}}  # absichtlich durcheinander; gemessene Zählung (#1521)
LETZTER = {"wild-server": {"zeit": JETZT - 14 * MIN, "stand": r(3, load=2, kerne=4)}}
K = {"auslastung": MESSUNG, "auslastungLetzter": LETZTER, "auslastungZeit": JETZT - 5000}
FARBE = {"frei": "ansi2", "voll": "working", "ausgelastet": "blocked", "aus": "dim"}
ZUSTAND = {"iMac": "frei", "MacBook Pro": "voll", "rennwienix": "ausgelastet", "wild-server": "aus"}


def farbe(thema, schluessel):  # wie das Theme im Harness: Hash je „Thema:Schlüssel“
    h = 7
    for c in f"{thema}:{schluessel}":
        h = (h * 31 + ord(c)) & 0xFFFFFFFF
    return "#%06x" % (h & 0xFFFFFF)


def zeichnen(tmp_path, monkeypatch, k=K, **kw):
    import test_herdr_app_cockpit_1334 as t1334
    monkeypatch.setattr(t1334, "HARNESS", HARNESS)
    kw.setdefault("gh", GH)
    kw.setdefault("t", [leitstand("45", projekt="garten")])
    kw.setdefault("s", SITZUNGEN)
    return zeichnen_1334(tmp_path, k=k, **kw)


def stile(n):  # alle Farbwerte im Teilbaum
    if isinstance(n, str):
        return []
    eigen = [v for key, v in n["s"].items() if key in ("text_color", "bg", "border_color") and isinstance(v, str)]
    return eigen + [x for c in n["kids"] for x in stile(c)]


def leiste_von(bild):
    n = finde(bild["baum"], "lw-rl")
    assert n, "eingeklappte Zeile lw-rl fehlt"
    return n


def ids_mit(n, praefix):
    return [x["id"] for x in alle(n, lambda x: bool(x["id"]) and x["id"].startswith(praefix))]


def zeilen_ids(bild):
    return [i for i in ids_mit(bild["baum"], "lw-ra-") if i != "lw-ra-kopf"]


def text_von(n):
    return " ".join(texte(n))


def eltern(n, ziel, pfad=()):
    if isinstance(n, str):
        return None
    if n is ziel:
        return list(pfad)
    for c in n["kids"]:
        p = eltern(c, ziel, (*pfad, n))
        if p is not None:
            return p
    return None


# --- Modell (node) ---------------------------------------------------------------------------------------------------------
ZEILEN = "return a.zeilen(d.m, d.s, jetzt, d.l ?? {}).map(z => z.name);"


@braucht_node
class TestModell:
    def test_feste_reihenfolge(self, jsa):  # AC-1, AC-2
        assert jsa(ZEILEN, m=MESSUNG, s=SITZUNGEN, l=LETZTER) == REIHE

    def test_uebrige_nach_server_auch_ohne_bekannte(self, jsa):  # AC-1
        m = {"eigener": "iMac", "rechner": {"zeta": r(2), "rennwienix": r(4), "alpha": r(2), "iMac": r(4)}}
        namen = jsa(ZEILEN, m=m, s=[])
        assert namen[:2] == ["iMac", "rennwienix"] and set(namen[2:]) == {"zeta", "alpha"}

    def test_server_symbol_aus_der_messung(self):  # #1532, seit #1599 aus `system` statt aus dem Namen
        main = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
        rumpf = main.split("  rechner(t, name) {", 1)[1].split("\n  }", 1)[0]
        assert '"linux"' in rumpf and '"rennwienix"' not in rumpf and '"Server"' not in rumpf

    def test_marke_text_und_wort(self, jsa):  # AC-1, AC-6
        m = jsa("return a.zeilen(d.m, d.s, jetzt, d.l).map(z => a.marke(z, 1400));", m=MESSUNG, s=SITZUNGEN, l=LETZTER)
        assert [x["text"] for x in m] == ["iMac 2/4 frei", "MacBook Pro 2/2 voll", "rennwienix 0/4 ausgelastet", "wild-server 0/3 nicht erreichbar"]
        assert [x["wort"] for x in m] == ["frei", "voll", "ausgelastet", "nicht erreichbar"]

    def test_schmal_kurznamen(self, jsa):  # AC-5
        m = jsa("return a.zeilen(d.m, d.s, jetzt, d.l).map(z => a.marke(z, 700));", m=MESSUNG, s=SITZUNGEN, l=LETZTER)
        assert [x["text"] for x in m] == ["iMac 2/4 frei", "MB Pro 2/2 voll", "rennwienix 0/4 ausgelastet", "wild-server 0/3 weg"]
        assert jsa("return a.marke(a.zeilen(d.m, [], jetzt, {})[0], 759.5).name;",
                   m={"eigener": "iMac", "rechner": {"MacBook Pro": r(2)}}) == "MB Pro"
        assert jsa("return a.marke(a.zeilen(d.m, [], jetzt, {})[0], 760).name;",
                   m={"eigener": "iMac", "rechner": {"MacBook Pro": r(2)}}) == "MacBook Pro"

    def test_zustandsregeln_unveraendert(self, jsa):  # „darf sich nicht ändern“ (#1262)
        z = {x["name"]: x for x in jsa("return a.zeilen(d.m, d.s, jetzt, d.l);", m=MESSUNG, s=SITZUNGEN, l=LETZTER)}
        assert {n: x["zustand"] for n, x in z.items()} == ZUSTAND
        assert z["wild-server"]["hinweis"] == "nicht erreichbar, letzter Stand vor 14 Min." and z["wild-server"]["prozent"] == 50


# --- Zeichnen (Harness) ----------------------------------------------------------------------------------------------------
@braucht_node
class TestEingeklappt:
    def test_standard_eine_zeile_mit_marken_und_details(self, tmp_path, monkeypatch):  # AC-1
        bild = zeichnen(tmp_path, monkeypatch)[0]
        leiste = finde(bild["baum"], "lw-rl")
        assert leiste and leiste["name"] == "h", "eingeklappte Zeile lw-rl fehlt"
        assert not finde(bild["baum"], "lw-ra-kopf") and zeilen_ids(bild) == []  # Tabelle zu
        assert ids_mit(leiste, "lw-rm-") == [f"lw-rm-{n}" for n in REIHE]
        assert [text_von(finde(leiste, f"lw-rm-{n}")) for n in REIHE] == [
            "iMac 2/4 frei", "MacBook Pro 2/2 voll", "rennwienix 0/4 ausgelastet", "wild-server 0/3 nicht erreichbar"]
        d = finde(leiste, "lw-rl-details")
        assert d and d["klick"] and texte(d) == ["Details"]
        assert ids_mit(leiste, "lw-r")[-1] == "lw-rl-details"  # „Details“ am Ende

    def test_unter_den_projekten(self, tmp_path, monkeypatch):  # AC-1
        bild = zeichnen(tmp_path, monkeypatch)[0]
        ids = [x["id"] for x in alle(bild["baum"], lambda x: bool(x["id"]))]
        assert ids.index("lw-zeilen") < ids.index("lw-rl")

    def test_farben_je_zustand(self, tmp_path, monkeypatch):  # AC-1, AC-6
        for thema in ("dunkel", "hell"):
            leiste = leiste_von(zeichnen(tmp_path, monkeypatch, thema=thema)[0])
            for name, zustand in ZUSTAND.items():
                f = stile(finde(leiste, f"lw-rm-{name}"))
                assert any(x.startswith(farbe(thema, FARBE[zustand])) for x in f), (thema, name)
                fremd = {farbe(thema, FARBE[z]) for z in ("frei", "voll", "ausgelastet") if z != zustand}
                assert not any(x[:7] in fremd for x in f), (thema, name, f)

    def test_klick_auf_marke_filtert(self, tmp_path, monkeypatch):  # „darf sich nicht ändern“
        b = zeichnen(tmp_path, monkeypatch, aktionen=[{"klick": "lw-rm-MacBook Pro"}])
        assert b[1]["zustand"]["filter"] == "rechner:MacBook Pro"
        assert any("Nur Sitzungen auf MacBook Pro." in x for x in b[1]["texte"])

    def test_ohne_messung_weder_zeile_noch_tabelle(self, tmp_path, monkeypatch):  # „darf sich nicht ändern“
        for geteilt in ({}, {"rechnerOffen": True}):
            bild = zeichnen(tmp_path, monkeypatch, k={}, geteilt=geteilt)[0]
            assert not finde(bild["baum"], "lw-rl") and not finde(bild["baum"], "lw-ra") and zeilen_ids(bild) == []
            assert not any("AUSLASTUNG DER RECHNER" in x for x in bild["texte"])


@braucht_node
class TestAusgeklappt:
    def test_details_klappt_auf_kopf_klappt_zu(self, tmp_path, monkeypatch):  # AC-2
        b = zeichnen(tmp_path, monkeypatch, aktionen=[{"klick": "lw-rl-details"}, {"klick": "lw-ra-kopf"}])
        kopf = finde(b[1]["baum"], "lw-ra-kopf")
        assert kopf and kopf["klick"] and "AUSLASTUNG DER RECHNER" in text_von(kopf)
        assert zeilen_ids(b[1]) == [f"lw-ra-{n}" for n in REIHE]
        assert not finde(b[2]["baum"], "lw-ra-kopf") and zeilen_ids(b[2]) == [] and finde(b[2]["baum"], "lw-rl")

    def test_tabellenzeile_filtert_weiter(self, tmp_path, monkeypatch):  # „darf sich nicht ändern“
        b = zeichnen(tmp_path, monkeypatch, geteilt={"rechnerOffen": True}, aktionen=[{"klick": "lw-ra-rennwienix"}])
        assert b[1]["zustand"]["filter"] == "rechner:rennwienix"
        assert any("GEMESSEN VOR 5 S" in x for x in b[0]["texte"])  # „gemessen vor … s“ bleibt

    def test_hinweis_vollstaendig_in_zweiter_zeile(self, tmp_path, monkeypatch):  # AC-3
        bild = zeichnen(tmp_path, monkeypatch, geteilt={"rechnerOffen": True})[0]
        for name, wort, hinweis in (("MacBook Pro", "voll", "2 ruhen zusätzlich"), ("rennwienix", "ausgelastet", "Prozessor über Grenze"),
                                    ("wild-server", "nicht erreichbar", "letzter Stand vor 14 Min.")):
            zeile = finde(bild["baum"], f"lw-ra-{name}")
            assert zeile, name
            assert "h" not in zeile["s"] or zeile["s"]["h"] >= 36, (name, zeile["s"])  # Platz für zwei Zeilen
            h = next((n for n in alle(zeile, lambda x: hinweis in x["kids"])), None)
            w = next((n for n in alle(zeile, lambda x: wort in x["kids"])), None)
            assert h and w and h is not w, name
            kette = eltern(zeile, h)
            assert kette[-1]["name"] == "v" and w in kette[-1]["kids"], name  # untereinander, Zustandswort zuerst
            assert kette[-1]["kids"].index(w) < kette[-1]["kids"].index(h), name
            for n in (*kette, h):
                assert "truncate" not in n["s"] and "overflow_hidden" not in n["s"] and "whitespace_nowrap" not in n["s"], (name, n["s"])

    def test_nicht_erreichbar_letzter_stand(self, tmp_path, monkeypatch):  # AC-6
        bild = zeichnen(tmp_path, monkeypatch, geteilt={"rechnerOffen": True})[0]
        z = text_von(finde(bild["baum"], "lw-ra-wild-server"))
        assert "nicht erreichbar" in z and "letzter Stand vor 14 Min." in z and "50 %" in z
        assert "frei" in text_von(finde(bild["baum"], "lw-ra-iMac")) and "letzter Stand" not in text_von(finde(bild["baum"], "lw-ra-iMac"))


@braucht_node
class TestMerken:
    def test_wahl_im_merker(self, tmp_path, monkeypatch):  # AC-4
        erg = zeichnen(tmp_path, monkeypatch, aktionen=[{"klick": "lw-rl-details"}])
        import test_herdr_app_cockpit_1334 as t1334  # noqa: F401
        assert finde(erg[1]["baum"], "lw-ra-kopf")
        # Neustart: neue Komponente, gemerkte Wahl gilt ohne Klick.
        neu = zeichnen(tmp_path, monkeypatch, geteilt={"rechnerOffen": True})[0]
        assert finde(neu["baum"], "lw-ra-kopf") and not finde(neu["baum"], "lw-rl")
        zu = zeichnen(tmp_path, monkeypatch, geteilt={"rechnerOffen": False})[0]
        assert finde(zu["baum"], "lw-rl") and not finde(zu["baum"], "lw-ra-kopf")

    def test_klick_schreibt_den_schluessel(self, tmp_path, monkeypatch):  # AC-4
        geteilt = merker_nach(tmp_path, monkeypatch, [{"klick": "lw-rl-details"}])
        assert geteilt.get("rechnerOffen") is True and geteilt.get("ansicht") == "cockpit"  # übrige Werte bleiben
        geteilt = merker_nach(tmp_path, monkeypatch, [{"klick": "lw-rl-details"}, {"klick": "lw-ra-kopf"}])
        assert geteilt.get("rechnerOffen") is False

    def test_andere_ansicht_schreibt_wahl(self, tmp_path, monkeypatch):  # AC-4: nach Ansichtswechsel gilt der Merker
        b = zeichnen(tmp_path, monkeypatch, aktionen=[{"geteilt": {"rechnerOffen": True}}, {"geteilt": {"rechnerOffen": False}}])
        assert finde(b[1]["baum"], "lw-ra-kopf") and not finde(b[2]["baum"], "lw-ra-kopf")


def merker_nach(tmp_path, monkeypatch, aktionen):
    """Merker nach den Aktionen: der Harness gibt `geteilt` mit aus; zeichnen() liefert nur die Bilder, daher eigener Lauf."""
    import json
    import subprocess

    from test_herdr_app_cockpit_1229 import NODE
    zeichnen(tmp_path, monkeypatch, aktionen=aktionen)  # legt h.mjs und die Dateien an
    daten = dict(s=SITZUNGEN, t=[leitstand("45", projekt="garten")], gh=GH, breite=1400, thema="dunkel", jetzt=JETZT, k=K, aktionen=aktionen)
    p = subprocess.run([NODE, "h.mjs"], cwd=tmp_path, input=json.dumps(daten), capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)["geteilt"]


@braucht_node
class TestSchmal:
    def test_kurznamen_eine_zeile(self, tmp_path, monkeypatch):  # AC-5
        leiste = leiste_von(zeichnen(tmp_path, monkeypatch, breite=700)[0])
        assert leiste and leiste["name"] == "h" and "flex_wrap" not in leiste["s"]
        assert [text_von(finde(leiste, f"lw-rm-{n}")) for n in REIHE] == [
            "iMac 2/4 frei", "MB Pro 2/2 voll", "rennwienix 0/4 ausgelastet", "wild-server 0/3 weg"]
        for n in REIHE:
            m = finde(leiste, f"lw-rm-{n}")
            assert m["s"].get("flex_none") and "truncate" not in m["s"], (n, m["s"])  # Marke bricht nicht um, wird nicht gekürzt
        assert finde(leiste, "lw-rl-details")

    def test_breit_volle_namen(self, tmp_path, monkeypatch):  # AC-5
        leiste = leiste_von(zeichnen(tmp_path, monkeypatch, breite=900)[0])
        assert text_von(finde(leiste, "lw-rm-MacBook Pro")) == "MacBook Pro 2/2 voll"
        assert text_von(finde(leiste, "lw-rm-wild-server")) == "wild-server 0/3 nicht erreichbar"

    def test_hell_und_dunkel_gleich(self, tmp_path, monkeypatch):  # Farben nur aus dem Theme (zeichnen() prüft)
        for breite in (1400, 700):
            assert (zeichnen(tmp_path, monkeypatch, breite=breite, thema="hell")[0]["texte"]
                    == zeichnen(tmp_path, monkeypatch, breite=breite, thema="dunkel")[0]["texte"])


def test_messung_darf_60_s_dauern():  # Zusatzrechner (AC-9): bis 20 s je Rechner, die App wartet 60 s
    main = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
    teil = main[main.index("auslastungMessen(cx) {"):]
    teil = teil[:teil.index("\n  }\n")]
    assert re.search(r'exec\("python3", \[pfad\], \{ timeout: 60000 \}\)', teil), teil
