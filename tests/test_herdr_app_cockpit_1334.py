"""Cockpit-Übersicht Variante A (#1334, Baustein 1: modell.js): beauftragte Epics aus Terminal-Labels, Zählungen je Epic,
Kopfzeile der Landkarte, Daten der Leiste „Jetzt gerade“ je Auswahl. Logik über node; nur erfundene Daten."""
from test_herdr_app_cockpit_1229 import braucht_node, sitzung
from test_herdr_app_cockpit_1282 import SHOP, antwort, epic, jsb, nrs, projekt, teil, BEZAHLEN, GUTSCHEINE, SUCHE, HEUTE  # noqa: F401

WETTER = epic(70, "Warnungen", "wetter", [teil(76), teil(78)])
GH = antwort([SUCHE, BEZAHLEN, GUTSCHEINE, WETTER], HEUTE)
BILD = ("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh), {}, m.beauftragt(d.t ?? []));"
        " b.stapel = s.length; return b;")


def leitstand(stand, projekt="shop", adresse="imac/t6s", **kw):
    return {"address": adresse, "state": "live", "labels": {"openspec.rolle": "leitstand", "openspec.stand": stand, "openspec.projekt": projekt}, **kw}


def dirigent(ziel, adresse="t9"):
    """Label des abgebauten Dirigenten (#1618): ergibt keinen Auftrag mehr."""
    return {"address": adresse, "state": "live", "labels": {"openspec.dirigent": ziel}}


def sitzungen():
    return [dict(sitzung("t1", seit=3, ticket="120"), schritt="Spezifikation"),
            dict(sitzung("t2", status="working", seit=12, ticket="118"), schritt="Bau")]


def zeilen(b, name="shop"):
    return {z["nr"]: z for z in projekt(b, name)["epics"]}


@braucht_node
class TestBeauftragt:
    def test_liest_leitstand_nur_lebende_dirigent_ohne_eintrag(self, jsb):  # AC-1, #1618
        t = [leitstand("20"), leitstand("10, 11", adresse="t3"), dirigent("shop#30"),
             dict(leitstand("40", adresse="t4"), state="finished"),
             {"address": "t5", "state": "live", "labels": {"openspec.rolle": "", "openspec.stand": "50", "openspec.projekt": "shop"}},
             leitstand("abc", adresse="t6")]
        erg = jsb("return m.beauftragt(d.t);", t=t)
        nr = sorted(x["nr"] for x in erg)
        assert nr == ["10", "11", "20"]
        assert next(x for x in erg if x["nr"] == "20")["projekt"] == "shop"
        assert jsb("return m.beauftragt(d.t);", t=[dirigent("shop#30")]) == []

    def test_unlesbare_eingabe_ist_leer(self, jsb):  # AC-1
        assert jsb("return m.beauftragt(d.t);", t=None) == []
        assert jsb("return m.beauftragt(d.t);", t=[{"address": "x"}]) == []


@braucht_node
class TestZeilen:
    def test_epic_und_fuehrendes_teil_gelten_als_beauftragt(self, jsb):  # AC-2
        z = zeilen(jsb(BILD, s=sitzungen(), gh=GH, t=[leitstand("20")]))
        assert z["20"]["beauftragt"] is True and z["10"]["beauftragt"] is False
        assert z["130"]["beauftragt"] is False  # Unter-Epic ist nicht mitbeauftragt
        z = zeilen(jsb(BILD, s=sitzungen(), gh=GH, t=[leitstand("118")]))
        assert z["20"]["beauftragt"] is True  # führendes Issue ist ein offenes Teil des Epics

    def test_beauftragte_epics_zuerst_und_projekte_mit_auftrag_zuerst(self, jsb):  # AC-2
        b = jsb(BILD, s=sitzungen(), gh=GH, t=[leitstand("10")])
        assert nrs(projekt(b, "shop")["epics"])[0] == "10"
        b = jsb(BILD, s=sitzungen(), gh=GH, t=[leitstand("70", projekt="wetter")])
        assert [p["name"] for p in b["projekte"]][0] == "wetter"
        b = jsb(BILD, s=sitzungen(), gh=GH, t=[dirigent("wetter#70")])  # #1618: Dirigent-Label zählt nicht
        assert [p["name"] for p in b["projekte"]][0] == "shop"
        b = jsb(BILD, s=sitzungen(), gh=GH, t=[])
        assert [p["name"] for p in b["projekte"]][0] == "shop"

    def test_zahl_der_sitzungen_und_fragen_je_epic(self, jsb):  # AC-2
        s = sitzungen() + [dict(sitzung("t3", status="working", seit=5, ticket="132"), schritt="Bau")]
        z = zeilen(jsb(BILD, s=s, gh=GH, t=[]))
        assert (z["20"]["sitzungenAnzahl"], z["20"]["fragenAnzahl"]) == (2, 1)  # Unter-Epic zählt beim Epic darüber
        assert (z["130"]["sitzungenAnzahl"], z["130"]["fragenAnzahl"]) == (1, 0)
        assert z["10"]["sitzungenAnzahl"] == 0


@braucht_node
class TestKopf:
    def kopf(self, jsb, t, s=None, projekt=None):
        return jsb("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh), {}, m.beauftragt(d.t));"
                   " return m.landkartenKopf(b, d.p);", s=sitzungen() if s is None else s, gh=GH, t=t, p=projekt)

    def test_worte_je_zahl(self, jsb):  # AC-3
        assert self.kopf(jsb, [leitstand("20")])["auftrag"] == "1 Epic beauftragt, daran wird gearbeitet"
        assert self.kopf(jsb, [leitstand("10")])["auftrag"] == "1 Epic beauftragt, noch ohne Sitzung"
        assert self.kopf(jsb, [leitstand("20"), leitstand("10", adresse="t3")])["auftrag"] == "2 Epics beauftragt, an 1 wird gearbeitet"
        assert self.kopf(jsb, [leitstand("10"), leitstand("70", projekt="wetter", adresse="t3")], s=[])["auftrag"] == "2 Epics beauftragt, noch ohne Sitzung"
        assert self.kopf(jsb, [])["auftrag"] == ""

    def test_offene_epics_und_fertige_issues(self, jsb):  # AC-3
        k = self.kopf(jsb, [], projekt="shop")
        assert (k["offen"], k["fertig"]) == ("2 offene Epics", "5 von 11 Issues fertig")
        assert self.kopf(jsb, [], projekt="wetter")["offen"] == "1 offenes Epic"

    def test_auftrag_ohne_projekt_gilt_nur_in_der_ersten_gruppe(self, jsb):  # AC-2, Befund F001
        gh = antwort([SUCHE, BEZAHLEN, epic(20, "Andere", "wetter", [teil(77)])])
        t = [leitstand("20", projekt="")]
        b = jsb(BILD, s=[], gh=gh, t=t)
        assert [p["beauftragt"] for p in b["projekte"] if p["name"] in ("shop", "wetter")] == [1, 0]
        assert zeilen(b, "wetter")["20"]["beauftragt"] is False
        k = jsb("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh), {}, m.beauftragt(d.t));"
                " return m.landkartenKopf(b);", s=[], gh=gh, t=t)
        assert k["auftrag"] == "1 Epic beauftragt, noch ohne Sitzung"


@braucht_node
class TestJetzt:
    def lauf(self, jsb, wahl, s=None, t=None):
        return jsb("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh), {}, m.beauftragt(d.t));"
                   " return m.jetztGerade(b, d.w);", s=sitzungen() if s is None else s, gh=GH, t=t or [], w=wahl)

    def test_alle_projekte(self, jsb):  # AC-4
        j = self.lauf(jsb, {}, t=[leitstand("20")])
        assert (len(j["braucht"]), len(j["laeuft"]), len(j["heute"])) == (1, 1, 2)
        assert j["anderswo"] == {"fragen": 0, "sitzungen": 0}
        assert [x["nr"] for x in j["naechstes"]] == ["121"]  # nur beauftragte Epics
        assert j["rechner"] == [{"name": "iMac", "n": 1}]

    def test_projekt_und_epic_schneiden_aus_und_zaehlen_den_rest_als_anderswo(self, jsb):  # AC-4
        j = self.lauf(jsb, {"projekt": "wetter"})
        assert (len(j["braucht"]), len(j["laeuft"])) == (0, 0) and j["anderswo"] == {"fragen": 1, "sitzungen": 1}
        j = self.lauf(jsb, {"projekt": "shop", "epic": "130"})
        assert (len(j["braucht"]), len(j["laeuft"])) == (0, 0) and j["anderswo"] == {"fragen": 1, "sitzungen": 1}
        j = self.lauf(jsb, {"projekt": "shop", "epic": "20"})
        assert (len(j["braucht"]), len(j["laeuft"]), len(j["heute"])) == (1, 1, 1)
        assert [x["nr"] for x in j["naechstes"]] == ["121"]

    def test_nichts_geht_verloren_auch_ohne_epic(self, jsb):  # AC-4
        s = sitzungen() + [dict(sitzung("t4", status="working", seit=2, ticket="999"), schritt="Bau")]
        gesamt = (1, 2)
        for wahl in ({}, {"projekt": "shop"}, {"projekt": "shop", "epic": "20"}, {"projekt": "wetter"}):
            j = self.lauf(jsb, wahl, s=s)
            assert len(j["braucht"]) + j["anderswo"]["fragen"] == gesamt[0], wahl
            assert len(j["laeuft"]) + j["anderswo"]["sitzungen"] == gesamt[1], wahl
        assert len(self.lauf(jsb, {"projekt": "shop"}, s=s)["laeuft"]) == 2  # „Ohne Epic“ gehört zum Projekt

    def test_leer_texte(self, jsb):  # AC-4
        j = self.lauf(jsb, {}, s=[], t=[leitstand("20"), leitstand("10", adresse="t3")])
        assert j["leer"]["braucht"] == "Nichts. Keine Frage ist offen."
        assert j["leer"]["laeuft"] == "Keine Sitzung arbeitet, obwohl 2 Epics beauftragt sind."
        assert self.lauf(jsb, {}, s=[])["leer"]["laeuft"] == ""
        assert self.lauf(jsb, {})["leer"] == {"braucht": "", "laeuft": ""}


# --- Baustein 2 (main.js, leiste.js): Zeichenweg wirklich ausführen, nachgebildetes cx und gpui/herdr, erfundene Daten (AC-5, AC-6) ---
import importlib.util  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402

from test_herdr_app_cockpit_1229 import JETZT, NODE  # noqa: E402
from test_herdr_app_cockpit_1282 import COCKPIT, viele_epics  # noqa: E402

ROOT = COCKPIT.parent.parent.parent
EIGENE = {"terminals", "theme", "shared", "setShared", "settings", "props", "checking", "focused", "home", "machines", "run", "agents", "panes"}
HARNESS = r'''
import fs from "node:fs";
const d = globalThis.__d = JSON.parse(fs.readFileSync(0, "utf8"));
Date.now = () => d.jetzt;
const farben = new Set(), benutzt = [], log = globalThis.__log = { run: [], geteilt: [] };
const T = new Proxy({}, { get(_, k) { if (typeof k !== "string") return undefined;
  let h = 7; for (const c of d.thema + ":" + k) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  const f = "#" + (h & 0xffffff).toString(16).padStart(6, "0"); farben.add(f); return f; } });
const baum = name => { const n = { name, kids: [] };
  const p = new Proxy(n, { get(t, k) { if (k === "__n") return t; if (typeof k === "symbol" || k === "then") return undefined;
    return (...a) => { if (k === "child") t.kids.push(a[0]); else if (k === "children") t.kids.push(...a[0]);
      else if (k === "when") { if (a[0]) a[1](p); } else if (k === "hover") a[0](baum("hover"));
      else if (k === "on_click") t.click = a[0]; else if (k === "id") t.id = a[0]; else if (k === "w") t.breite = a[0];
      else if (["text_color", "bg", "border_color"].includes(k)) benutzt.push(a[0]);
      return p; }; } });
  return p; };
globalThis.__baum = baum; globalThis.__T = T;
fs.writeFileSync("gpui-kit.mjs", `export class View {}
export const div = () => globalThis.__baum("div"), svg = () => globalThis.__baum("svg"), image = () => globalThis.__baum("image");`);
fs.writeFileSync("gpui-base.mjs", `export const h_flex = () => globalThis.__baum("h"), v_flex = () => globalThis.__baum("v");
export const InputState = { new: () => ({ on() {}, value: () => "", focus() {}, blur() {} }) }, Input = { new: () => globalThis.__baum("input") }, TextView = { markdown: () => globalThis.__baum("md") };`);
fs.writeFileSync("herdr.mjs", [...new Set([...%(namen)s, "notify"])].map(n => `export const ${n} = () => undefined;`).join("\n") + `
export const terminals = () => globalThis.__d.t, agents = () => [], panes = () => [], theme = () => globalThis.__T, settings = () => ({});
export const shared = () => ({ ansicht: "cockpit" }), setShared = (_k, v) => globalThis.__log.geteilt.push(v), props = () => ({ teil: "buehne" });
export const checking = () => true, focused = () => null, home = () => "/h", machines = () => [], run = (...a) => globalThis.__log.run.push(a);`);
for (const f of ["main.js", "leiste.js", "link.js"]) if (fs.existsSync(f)) fs.writeFileSync(f.replace(".js", "2.mjs"), fs.readFileSync(f, "utf8")
  .replace('"gpui-kit"', '"./gpui-kit.mjs"').replace('"gpui-base"', '"./gpui-base.mjs"').replace('"herdr"', '"./herdr.mjs"').replace('"./leiste.js"', '"./leiste2.mjs"')
  .replace('"./link.js"', '"./link2.mjs"'));
const { default: C } = await import("./main2.mjs");
const m = await import("./modell.js");
const cx = { notify() {}, stop_propagation() {}, focus_handle: () => ({ focus() {} }) };
const k = Object.create(C.prototype);
k.init({}, cx);
Object.assign(k, { breite: d.breite, github: m.ausGithub(d.gh), projekt: d.projekt ?? null, zoom: d.zoom ?? null, filter: d.filter ?? null });
k.alle = () => d.s;
const bild = () => {
  const texte = [], ids = {};
  const lauf = (n, eltern) => { if (n.id) ids[n.id] = { breite: n.breite ?? null, eltern }; for (const c of n.kids) {
    if (c && c.__n) lauf(c.__n, n.name); else if (c !== null && c !== undefined && c !== false && c !== "") texte.push(String(c)); } };
  const wurzel = k.render().__n; lauf(wurzel, null);
  const finde = (n, id) => (n.id === id ? n : n.kids.map(c => c && c.__n && finde(c.__n, id)).find(Boolean));
  return { texte, ids, zustand: { projekt: k.projekt, zoom: k.zoom }, finde: id => finde(wurzel, id) };
};
const bilder = [];
let b = bild(); bilder.push(b);
for (const a of d.aktionen ?? []) {
  if (a.taste) k.tastendruck({ key: a.taste, modifiers: {} }, cx);
  else { const n = b.finde(a.klick); if (!n || !n.click) throw new Error("kein Klickziel " + a.klick); n.click({}, cx); }
  b = bild(); bilder.push(b);
}
console.log(JSON.stringify({ bilder: bilder.map(({ finde, ...x }) => x), fremd: benutzt.filter(c => typeof c !== "string" || !farben.has(c.slice(0, 7))) }));
'''


def zeichnen(tmp_path, s=None, t=None, gh=GH, breite=1400, thema="dunkel", **mehr):
    main = (COCKPIT / "main.js").read_text(encoding="utf-8")
    herdr = re.search(r"import \{([^}]*)\} from \"herdr\"", main, re.S)
    namen = sorted({n.split(" as ")[0].strip() for n in herdr.group(1).split(",") if n.strip()} - EIGENE)
    for f in COCKPIT.glob("*.js"):
        shutil.copy(f, tmp_path / f.name)
    for name, quelle in {"projekte.js": "openspec-projekte/modell.js",
                         "leitstand.js": "openspec-leitstand/leitstand.js"}.items():
        shutil.copy(COCKPIT.parent / quelle, tmp_path / name)
    (tmp_path / "h.mjs").write_text(HARNESS % {"namen": json.dumps(namen)}, encoding="utf-8")
    daten = dict(s=sitzungen() if s is None else s, t=[leitstand("20")] if t is None else t, gh=gh, breite=breite, thema=thema, jetzt=JETZT, **mehr)
    r = subprocess.run([NODE, "h.mjs"], cwd=tmp_path, input=json.dumps(daten), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    erg = json.loads(r.stdout)
    assert erg["fremd"] == [], erg["fremd"]  # jede Farbe kommt aus dem Theme (Hell und Dunkel)
    return erg["bilder"]


def enthaelt(texte, *gesucht):
    for g in gesucht:
        assert any(g in x for x in texte), g


def vor(texte, a, b):
    i, j = next(i for i, x in enumerate(texte) if a in x), next(i for i, x in enumerate(texte) if b in x)
    assert i < j, (a, b)


SHOP_ZIEL = {"projekt": "shop", "repo": "shop"}


@braucht_node
class TestZeichnen:
    def test_alle_projekte(self, tmp_path, jsb):  # AC-5, AC-6
        b = zeichnen(tmp_path)[0]
        x = b["texte"]
        kopf = jsb("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh), {}, m.beauftragt(d.t)); return m.landkartenKopf(b);",
                   s=sitzungen(), gh=GH, t=[leitstand("20")])
        z = zeilen(jsb(BILD, s=sitzungen(), gh=GH, t=[leitstand("20")]))["20"]
        enthaelt(x, "Übersicht", "Alle Projekte", kopf["auftrag"], kopf["offen"], kopf["fertig"], "PROJEKT UND EPICS", "FORTSCHRITT", "SITZUNGEN")
        enthaelt(x, "beauftragt", "1 Frage", "#20", "#130", "1 Sitzung arbeitet", "keine Sitzung arbeitet",
                 f"{z['fertig']} fertig · {z['inArbeit']} in Arbeit · {z['gesamt'] - z['fertig'] - z['inArbeit']} offen")
        enthaelt(x, "ruht · 1 Epic, nicht in Arbeit", "Klick auf ein Projekt zeigt alle seine Epics")
        assert "Warnungen" in x  # ruhendes Projekt zeigt seit #1371 seine zwei Zeilen
        vor(x, "shop", "wetter")
        vor(x, "Bezahlen", "Gutscheine")  # beauftragtes Epic oben
        assert "Suche" not in x  # zwei Zeilen je Projekt (#1371), Suche steht in „+ 1 weiteres Epic“
        enthaelt(x, "Jetzt gerade", "in allen Projekten", "Braucht dich", "Läuft gerade", "Als Nächstes", "Heute fertig", "Antworten",
                 "wartet 3 Minuten", "Baut gerade „Teil 118“", "seit 12 Minuten", "öffnen ›", "Es arbeiten:", "iMac 1")
        vor(x, "Braucht dich", "Läuft gerade")
        vor(x, "Läuft gerade", "Als Nächstes")
        vor(x, "Als Nächstes", "Heute fertig")
        assert not any("Anderswo" in t for t in x)
        for weg in ("brauchen dich", "davon steht", "Alle anzeigen", "Schließen · esc", "Filter aufheben"):
            assert not any(weg in t for t in x), weg  # Zahlenkacheln, Kennzahlen-Filter und Schublade entfallen
        assert not {"lw-z-wartet", "lw-schublade"} & set(b["ids"])
        assert b["ids"]["lw-jetzt"] == {"breite": 392, "eltern": "h"}  # max(300, min(420, 0,28 · 1400)), daneben

    def test_weitere_epics(self, tmp_path, jsb):  # AC-5
        gh = antwort([SUCHE, BEZAHLEN, GUTSCHEINE, WETTER, *viele_epics("shop", 3)], HEUTE)
        p = projekt(jsb(BILD, s=sitzungen(), gh=gh, t=[leitstand("20")]), "shop")
        assert p["fussText"] == "+ 4 weitere Epics"  # zwei Zeilen seit #1371
        enthaelt(zeichnen(tmp_path, gh=gh)[0]["texte"], "+ 4 weitere Epics")

    def test_projekt_gewaehlt(self, tmp_path):  # AC-5
        b = zeichnen(tmp_path, projekt={"projekt": "wetter", "repo": "wetter"}, aktionen=[{"klick": "lw-alle-zeigen"}, {"taste": "escape"}])
        x = b[0]["texte"]
        enthaelt(x, "‹ Zurück · esc", "Alle Projekte", "wetter", "EPIC", "Warnungen", "Klick auf ein Epic zeigt seine Issues",
                 "Jetzt gerade", "in wetter", "Nichts. Keine Frage ist offen.", "Anderswo: 1 Frage, 1 Sitzung arbeitet", "alle zeigen ›")
        assert "Bezahlen" not in x and b[0]["ids"]["lw-jetzt"]["breite"] == 392
        enthaelt(b[1]["texte"], "in allen Projekten", "Antworten")  # „alle zeigen ›“ hebt die Einschränkung rechts auf
        assert b[1]["zustand"]["projekt"] == {"projekt": "wetter", "repo": "wetter"}  # links bleibt das Projekt
        assert b[2]["zustand"] == {"projekt": None, "zoom": None}  # Esc: eine Stufe zurück

    def test_projekt_ruhen_und_klick(self, tmp_path):  # AC-5
        b = zeichnen(tmp_path, projekt=SHOP_ZIEL, aktionen=[{"klick": "lw-le-shop-20"}])
        enthaelt(b[0]["texte"], "Ruhen · kein Issue in Arbeit", "in shop", "Bezahlen", "Suche")
        vor(b[0]["texte"], "Bezahlen", "Ruhen · kein Issue in Arbeit")
        assert b[1]["zustand"] == {"projekt": SHOP_ZIEL, "zoom": {"epic": "20"}}

    def test_epic_gewaehlt_und_zurueck(self, tmp_path):  # AC-5
        b = zeichnen(tmp_path, projekt=SHOP_ZIEL, zoom={"epic": "20"}, aktionen=[{"taste": "escape"}, {"taste": "escape"}])
        enthaelt(b[0]["texte"], "‹ Zurück · esc", "Bezahlen", "NR.", "WER ARBEITET DARAN", "Jetzt gerade", "in shop › Bezahlen", "Braucht dich", "Antworten")
        assert "lw-jetzt" in b[0]["ids"]
        assert b[1]["zustand"] == {"projekt": SHOP_ZIEL, "zoom": None} and b[2]["zustand"] == {"projekt": None, "zoom": None}
        b = zeichnen(tmp_path, projekt=SHOP_ZIEL, zoom={"epic": "20"}, aktionen=[{"klick": "lw-zz"}])
        assert b[1]["zustand"] == {"projekt": SHOP_ZIEL, "zoom": None}

    def test_klick_auf_projekt(self, tmp_path):  # AC-5
        assert zeichnen(tmp_path, aktionen=[{"klick": "lw-r-shop"}])[1]["zustand"]["projekt"] == SHOP_ZIEL

    def test_schmal_und_gestapelt(self, tmp_path):  # AC-5
        b = zeichnen(tmp_path, breite=900)[0]
        enthaelt(b["texte"], "1 arbeitet", "keine", "Jetzt gerade")
        assert not any("1 Sitzung arbeitet" == t for t in b["texte"]) and b["ids"]["lw-jetzt"] == {"breite": 300, "eltern": "h"}
        for wahl in ({}, {"projekt": SHOP_ZIEL}, {"projekt": SHOP_ZIEL, "zoom": {"epic": "20"}}):
            b = zeichnen(tmp_path, breite=700, **wahl)[0]
            assert b["ids"]["lw-jetzt"]["eltern"] == "v", wahl  # unter 760 gestapelt, die Leiste bleibt
            enthaelt(b["texte"], "Jetzt gerade", "Braucht dich")

    def test_leer(self, tmp_path):  # AC-5
        x = zeichnen(tmp_path, s=[], t=[leitstand("20"), leitstand("10", adresse="t3")])[0]["texte"]
        enthaelt(x, "2 Epics beauftragt, noch ohne Sitzung", "Nichts. Keine Frage ist offen.",
                 "Keine Sitzung arbeitet, obwohl 2 Epics beauftragt sind.")

    def test_hell_und_dunkel_gleich(self, tmp_path):  # AC-6: Farben nur aus dem Theme (zeichnen() prüft), Texte gleich
        for wahl in ({}, {"projekt": SHOP_ZIEL}, {"projekt": SHOP_ZIEL, "zoom": {"epic": "20"}}, {"breite": 700}, {"s": []}):
            assert zeichnen(tmp_path, thema="hell", **wahl)[0]["texte"] == zeichnen(tmp_path, thema="dunkel", **wahl)[0]["texte"], wahl


class TestQuelleBaustein2:
    def quelle(self):
        return (COCKPIT / "main.js").read_text(encoding="utf-8"), (COCKPIT / "leiste.js").read_text(encoding="utf-8")

    def test_beauftragt_aus_den_terminals(self):  # AC-5
        main, _ = self.quelle()
        assert main.count("beauftragt(terminals())") == 2  # bild() und render()
        assert 'from "./leiste.js"' in main

    def test_kacheln_und_schublade_entfallen(self):  # AC-5
        main, leiste = self.quelle()
        for weg in ("schublade(", "details(", "epicKarte", "this.zahl(", "bild.zahlen", "waehlbar"):
            assert weg not in main + leiste, weg

    def test_woertliche_texte(self):  # AC-5
        main, leiste = self.quelle()
        for text in ("Übersicht", "Alle Projekte", "Projekt und Epics", "Fortschritt", "Sitzungen", "beauftragt", "1 Frage", "\"Unter-Epic\" : \"Epic\"} #",
                     "noch keine Issues", "1 Sitzung arbeitet", "Sitzungen arbeiten", "keine Sitzung arbeitet", "1 arbeitet", "arbeiten", '"keine"',
                     "Ruhen · kein Issue in Arbeit", "Klick auf ein Projekt zeigt alle seine Epics", "Klick auf ein Epic zeigt seine Issues",
                     "Jetzt gerade", "in allen Projekten", "Braucht dich", "Läuft gerade", "Als Nächstes", "Heute fertig", "Minuten", "Antworten",
                     "öffnen ›", "Anderswo: ", "alle zeigen ›", "Es arbeiten:", "‹ Zurück · esc"):
            assert text in main + leiste, text

    def test_leiste_in_der_einrichtungsliste(self):  # AC-6: neue Datei wird beim Einrichten mitkopiert
        spec = importlib.util.spec_from_file_location("herdr_app_cockpit", ROOT / "scripts/herdr_app_cockpit.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        assert "leiste.js" in mod.DATEIEN
