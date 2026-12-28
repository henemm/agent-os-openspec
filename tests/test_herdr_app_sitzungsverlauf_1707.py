"""Zurück und Vorwärts zwischen Sitzungen in „Klassisch“ (#1707). Spec: docs/specs/fast/feat-1707-klassisch-zurueck-vorwaerts.md

main.js läuft über node mit der Attrappe der App aus #1652; Fokus, Uhr und Takt sind steuerbar, alle Daten erfunden.

Festgelegte Schnittstellen:
- issue.js: `verlaufZiel(v, schritt, { lebt, aktuell })` -> { pos, eintrag } | null; v wie bei verlaufErfassen ({ liste, pos }, `key` = Adresse
  der Sitzung), schritt -1 oder 1, `lebt(adresse)` -> bool, `aktuell` die gerade gezeigte Adresse. Verändert v nie.
- main.js, Teil „kopf“: `befehl("zurueck")`, `befehl("vor")`; Knöpfe `lw-zurueck` (`<`) und `lw-vor` (`>`); Erfassen im 500-ms-Takt.
- herdr_app_cockpit.py: `cmd-ö` -> openspec-cockpit.zurueck, `cmd-ä` -> openspec-cockpit.vor.
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_herdr_app_cockpit_1229 import JETZT, braucht_node, heim  # noqa: E402,F401
from test_po_findet_sitzung_1652 import COCKPIT_APP, COCKPIT_HARNESS, LOG, herdr_stub, kopiere_mods, node, terminal  # noqa: E402


def ersetze(text, alt, neu):
    assert alt in text, f"Attrappe aus #1652 geändert: {alt}"
    return text.replace(alt, neu)


# Die Attrappe merkt sich zusätzlich Tooltip, Deckkraft und Tastengriff, jeder Takt seinen Abstand; der Fokus ist einstellbar.
HARNESS = ersetze(COCKPIT_HARNESS, 'else if (k === "id")',
                  'else if (k === "tooltip") t.tip = a[0]; else if (k === "opacity") t.deckkraft = a[0]; else if (k === "on_key_down") t.taste = a[0]; else if (k === "id")')
HARNESS = ersetze(HARNESS, "every: (_ms, f) => takte.push(f)", "every: (ms, f) => takte.push({ ms, f })")
APP = ersetze(COCKPIT_APP, "export const focused = () => null;", "export const focused = () => g().fokus ?? null;")
# Wie die App: pane.focus wechselt den Fokus, bei `traege` erst, wenn der Test `ankommen()` ruft.
APP = ersetze(APP, "log().run.push([name, args ?? {}]); return null;",
              """log().run.push([name, args ?? {}]);
  if (name === "pane.focus") { const p = g().panes.find(x => x.pane === args.pane); g().kommt = p && { terminal: p.terminal, pane: p.pane };
    if (!g().traege && p) g().fokus = g().kommt; }
  return null;""")

HELFER = r'''
const takt = (ms = 500) => { d.jetzt += ms; for (const x of takte) if (x.ms === 500) x.f(cx); };
const waehle = a => { d.fokus = a && { terminal: a, pane: d.panes.find(p => p.terminal === a)?.pane ?? null }; };
const zeige = (...adressen) => { for (const a of adressen) { waehle(a); takt(); takt(); } };
const ankommen = () => { d.fokus = d.kommt; };
const da = () => d.fokus?.terminal ?? null;
const taste = name => { k.befehl(name); return da(); };
const texte = n => n.kids.flatMap(c => c && c.__n ? texte(c.__n) : typeof c === "string" ? [c] : []);
const knoten = (n, raus = []) => { raus.push(n); for (const c of n.kids) if (c && c.__n) knoten(c.__n, raus); return raus; };
const bild = () => { const w = k.render().__n, alle = knoten(w);
  return { w, texte: texte(w), ids: alle.map(n => n.id).filter(Boolean), nach: id => alle.find(n => n.id === id) ?? null }; };
const knopf = id => { const n = bild().nach(id); return n && { text: texte(n).join(""), tip: n.tip ?? null, blass: n.deckkraft ?? null }; };
const klick = id => { bild().nach(id)?.click?.({}, cx); return da(); };
const beende = a => { d.t = d.t.map(x => x.address === a ? { ...x, state: "finished" } : x); };
const spruenge = () => log.run.filter(r => r[0] === "pane.focus").map(r => r[1].pane);
k.breite = 1400;
await still();
const fertig = x => { console.log(JSON.stringify(x ?? null)); process.exit(0); };
'''

SITZUNGEN = [terminal("A", ticket="118", where="#118 Versandkosten / 1", cwd="/home/po/shop"),
             terminal("B", ticket="120", where="#120 Gutscheine / 1", cwd="/home/po/shop"),
             terminal("C", ticket="131", where="#131 Zollangaben / 1", cwd="/home/po/shop"),
             terminal("D", ticket="", where="Notizen / 1", cwd="/home/po/shop")]


@pytest.fixture
def app(tmp_path):
    """Führt `schritte` gegen den Teil „kopf“ (oder `teil`) aus; Beginn in „Klassisch“, noch ohne gezeigte Sitzung."""
    def lauf(schritte, teil="kopf", t=SITZUNGEN, ansicht="klassisch", **daten):
        kopiere_mods(tmp_path)
        (tmp_path / "herdr.mjs").write_text(herdr_stub((tmp_path / "main.js").read_text(encoding="utf-8"), APP), encoding="utf-8")
        skript = "import fs from 'node:fs';\n" + LOG + HARNESS + HELFER + f"log.geteilt.push({{ ansicht: {json.dumps(ansicht)} }});\n" + schritte
        return node(tmp_path, skript, {
            "jetzt": JETZT, "teil": teil, "t": t, "panes": [{"pane": "p" + x["address"], "terminal": x["address"]} for x in t],
            "agenten": [{"address": x["address"], "pane": "p" + x["address"], "app": "claude-code", "status": x["status"],
                         "space_name": x["labels"].get("where", "").removesuffix(" / 1")} for x in t], **daten})
    return lauf


@pytest.fixture
def rein(tmp_path):
    def lauf(ausdruck):
        kopiere_mods(tmp_path)
        return node(tmp_path, "import * as i from './issue.js';\n"
                    "const v = (pos, ...keys) => ({ liste: keys.map(key => ({ key })), pos }), alle = () => true;\n"
                    "const ziel = (...a) => { const z = i.verlaufZiel(...a); return z && [z.pos, z.eintrag.key]; };\n"
                    f"const erg = (() => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", {})
    return lauf


# --- AC-1 und AC-2: Kopfzeile ------------------------------------------------------------------------------------------

@braucht_node
def test_ac1_suchfeld_nur_ausserhalb_von_klassisch(app):
    erg = app("""const raus = {};
      for (const a of ["cockpit", "klassisch", "backlog"]) { log.geteilt.push({ ansicht: a }); const b = bild();
        log.run.length = 0; b.nach("lw-suche")?.click({}, cx);
        raus[a] = [b.ids.includes("lw-suche"), b.texte.includes("Suchen oder starten"), log.run.map(r => r[0])]; }
      fertig(raus);""")
    assert erg["klassisch"] == [False, False, []]
    assert erg["cockpit"] == erg["backlog"] == [True, True, ["app.palette"]]


@braucht_node
@pytest.mark.parametrize("ansicht", ["cockpit", "klassisch", "backlog"])
def test_ac2_hinweistext_nirgends(app, ansicht):
    erg = app("fertig(bild().texte);", ansicht=ansicht)
    assert "Klassisch" in erg and not [x for x in erg if "Ein Klick" in x or "führt zurück" in x], erg


@braucht_node
def test_knoepfe_neben_dem_umschalter_nur_in_klassisch(app):
    erg = app("""zeige("A", "B"); const raus = {};
      for (const a of ["klassisch", "cockpit", "backlog"]) { log.geteilt.push({ ansicht: a });
        raus[a] = [bild().ids.filter(x => /^lw-(k-|zurueck|vor)/.test(x)), knopf("lw-zurueck")?.text ?? null, knopf("lw-vor")?.text ?? null]; }
      fertig(raus);""")
    umschalter = ["lw-k-cockpit", "lw-k-klassisch", "lw-k-backlog"]
    assert erg["klassisch"] == [[*umschalter, "lw-zurueck", "lw-vor"], "<", ">"]
    assert erg["cockpit"] == erg["backlog"] == [umschalter, None, None]


# --- AC-3: zurück und vor ----------------------------------------------------------------------------------------------

@braucht_node
@pytest.mark.parametrize("zurueck, vor", [('klick("lw-zurueck")', 'klick("lw-vor")'), ('taste("zurueck")', 'taste("vor")')])
def test_ac3_zurueck_und_wieder_vor(app, zurueck, vor):
    erg = app(f"""zeige("A", "B", "C"); const raus = [];
      for (const f of [() => {zurueck}, () => {zurueck}, () => {vor}, () => {vor}]) {{ raus.push(f()); takt(); takt(); }}
      fertig(raus);""")
    assert erg == ["B", "A", "B", "C"]


@braucht_node
def test_ac3_schnelles_doppeldruecken(app):
    """Auch wenn die App den Fokus erst später meldet, verfälscht der Takt dazwischen den Verlauf nicht."""
    erg = app("""zeige("A", "B", "C"); log.run.length = 0; d.traege = true;
      k.befehl("zurueck"); takt(100); k.befehl("zurueck"); takt(100);
      const zwei = spruenge(); ankommen(); takt(); takt();
      k.befehl("vor"); const vor = spruenge().slice(2); ankommen(); takt(); takt(); k.befehl("vor");
      fertig([zwei, vor, spruenge().slice(3)]);""")
    assert erg == [["pB", "pA"], ["pB"], ["pC"]]


@braucht_node
def test_ac3_sofort_wieder_vor_bei_traegem_fokus(app):
    erg = app('zeige("A", "B"); log.run.length = 0; d.traege = true; k.befehl("zurueck"); takt(100); k.befehl("vor"); fertig(spruenge());')
    assert erg == ["pA", "pB"]


@braucht_node
def test_ac3_zurueck_gleich_nach_dem_wechsel(app):
    """⌘Ö vor dem nächsten Takt führt zur Sitzung unmittelbar davor, nicht eine zu weit."""
    erg = app('zeige("A", "B"); waehle("C"); const z = taste("zurueck"); takt(); takt(); fertig([z, taste("vor")]);')
    assert erg == ["B", "C"]


@braucht_node
@pytest.mark.parametrize("von", ["cockpit", "backlog"])
def test_ac3_sprung_aus_cockpit_oder_backlog_zaehlt(app, von):
    """Der Fokus wechselt schon, während noch das Cockpit steht; gezeigt und erfasst wird B erst in „Klassisch“."""
    erg = app(f"""zeige("A"); k.befehl("{von}"); takt(); waehle("B"); takt(); takt();
      k.befehl("klassisch"); takt(); fertig([da(), taste("zurueck")]);""")
    assert erg == ["B", "A"]


@braucht_node
def test_ac3_nur_in_klassisch_gezeigte_sitzungen_zaehlen(app):
    erg = app("""zeige("A"); k.befehl("cockpit"); zeige("C"); waehle("B"); k.befehl("klassisch"); takt(); fertig([da(), taste("zurueck")]);""")
    assert erg == ["B", "A"]


@braucht_node
def test_eingabefeld_unterbricht_den_verlauf_nicht(app):
    """Ohne Fokus (Cursor im Eingabefeld) bleibt der Verlauf, wie er ist; dieselbe Sitzung zählt danach nicht erneut."""
    erg = app('zeige("A", "B", null, "B"); fertig([taste("zurueck"), knopf("lw-zurueck")?.blass]);')
    assert erg == ["A", 0.4]


# --- AC-4: neuer Weg nach dem Zurückgehen ------------------------------------------------------------------------------

@braucht_node
def test_ac4_neue_wahl_verwirft_den_vorwaerts_teil(app):
    erg = app("""zeige("A", "B"); const raus = [taste("zurueck")]; takt(); takt(); zeige("C", "C");
      raus.push(knopf("lw-vor")?.blass, taste("vor"), taste("zurueck")); takt(); takt();
      raus.push(knopf("lw-zurueck")?.blass, taste("vor")); fertig(raus);""")
    assert erg == ["A", 0.4, "C", "A", 0.4, "C"]


@braucht_node
def test_ac4_wahl_kurz_nach_dem_sprung_geht_nicht_verloren(app):
    erg = app("""zeige("A", "B"); taste("zurueck"); takt(100); waehle("C"); takt(100); takt(); takt();
      fertig([taste("vor"), taste("zurueck")]);""")
    assert erg == ["C", "A"]


@braucht_node
def test_hoechstens_50_sitzungen(app):
    t = [terminal(f"s{n}", ticket=str(n), where=f"#{n} Aufgabe / 1") for n in range(1, 61)]
    erg = app("""zeige(...d.t.map(x => x.address)); let n = 0;
      while (n < 100) { const vorher = da(); if (taste("zurueck") === vorher) break; n += 1; takt(); takt(); }
      fertig([n, da()]);""", t=t)
    assert erg == [49, "s11"]


# --- AC-5: geschlossene Sitzungen --------------------------------------------------------------------------------------

@braucht_node
@pytest.mark.parametrize("weg", ['beende("B")', 'd.t = d.t.filter(x => x.address !== "B")', 'd.panes = d.panes.filter(p => p.terminal !== "B")'])
def test_ac5_geschlossene_wird_uebersprungen(app, weg):
    erg = app(f"""zeige("A", "B", "C"); {weg}; const raus = [knopf("lw-zurueck")?.tip, taste("zurueck")]; takt(); takt();
      raus.push(knopf("lw-vor")?.tip, taste("vor")); fertig(raus);""")
    assert erg == ["Zurück zu #118 Versandkosten (⌘Ö)", "A", "Vor zu #131 Zollangaben (⌘Ä)", "C"]


@braucht_node
def test_ac5_knoepfe_werden_neu_gezeichnet_wenn_das_ziel_wegfaellt(app):
    erg = app("""zeige("A", "B"); takt(); let n = 0; cx.notify = () => { n += 1; }; takt(); const ruhe = n;
      beende("A"); takt(); fertig([ruhe, n > ruhe, knopf("lw-zurueck")?.blass]);""")
    assert erg == [0, True, 0.4]


@braucht_node
def test_ac5_zielsuche(rein):
    erg = rein("""const ohne = (...tot) => ({ lebt: a => !tot.includes(a), aktuell: 'C' });
      const x = v(2, 'A', 'B', 'C', 'D', 'E'), vorher = JSON.stringify(x);
      return [ziel(x, -1, ohne()), ziel(x, -1, ohne('B')), ziel(x, -1, ohne('A', 'B')), ziel(x, 1, ohne('D')), ziel(x, 1, ohne('D', 'E')),
        ziel(v(2, 'A', 'B', 'A'), -1, { lebt: a => a !== 'B', aktuell: 'A' }), ziel(v(-1), -1, { lebt: alle, aktuell: null }),
        ziel(v(-1), 1, { lebt: alle, aktuell: null }), JSON.stringify(x) === vorher];""")
    assert erg == [[1, "B"], [0, "A"], None, [4, "E"], None, None, None, None, True]


@braucht_node
def test_nur_vorschau_kommt_nicht_in_den_verlauf(app):
    """Eine Sitzung ohne eigenes Fenster verwirft auch den Vorwärts-Teil nicht."""
    erg = app("""d.panes = d.panes.filter(p => p.terminal !== "D"); zeige("A", "B"); taste("zurueck"); takt(); takt();
      zeige("D", "A"); fertig(taste("vor"));""")
    assert erg == "B"


# --- AC-6: ausgegraut, Tooltip -----------------------------------------------------------------------------------------

@braucht_node
def test_ac6_ohne_ziel_ausgegraut_und_wirkungslos(app):
    erg = app("""const leer = [knopf("lw-zurueck"), knopf("lw-vor")]; zeige("A"); log.run.length = 0;
      const eine = [knopf("lw-zurueck"), knopf("lw-vor")];
      klick("lw-zurueck"); klick("lw-vor"); taste("zurueck"); taste("vor"); fertig([leer, eine, spruenge(), da()]);""")
    aus = [{"text": "<", "tip": "Zurück", "blass": 0.4}, {"text": ">", "tip": "Vorwärts", "blass": 0.4}]
    assert erg == [aus, aus, [], "A"]


@braucht_node
def test_ac6_tooltip_nennt_ziel_und_kuerzel(app):
    erg = app("""zeige("A", "B"); const raus = [knopf("lw-zurueck"), knopf("lw-vor")]; klick("lw-zurueck"); takt(); takt();
      raus.push(knopf("lw-zurueck"), knopf("lw-vor")); fertig(raus);""")
    assert erg == [{"text": "<", "tip": "Zurück zu #118 Versandkosten (⌘Ö)", "blass": None}, {"text": ">", "tip": "Vorwärts", "blass": 0.4},
                   {"text": "<", "tip": "Zurück", "blass": 0.4}, {"text": ">", "tip": "Vor zu #120 Gutscheine (⌘Ä)", "blass": None}]


@braucht_node
def test_ac6_tooltip_ohne_ticket_oder_nummer_im_namen(app):
    t = [SITZUNGEN[3], terminal("E", ticket="140", where="Rabatte / 1"), SITZUNGEN[0]]
    erg = app('zeige("D", "E"); const raus = [knopf("lw-zurueck")?.tip]; zeige("A"); raus.push(knopf("lw-zurueck")?.tip); fertig(raus);', t=t)
    assert erg == ["Zurück zu Notizen (⌘Ö)", "Zurück zu #140 Rabatte (⌘Ö)"]


@braucht_node
@pytest.mark.parametrize("ansicht", ["cockpit", "backlog"])
def test_tasten_wirken_nur_in_klassisch(app, ansicht):
    """In Cockpit und Backlog bewirken ⌘Ö und ⌘Ä nichts; zurück in „Klassisch“ gilt der Verlauf unverändert."""
    erg = app(f"""zeige("A", "B", "C"); const erst = taste("zurueck"); takt(); takt(); k.befehl("{ansicht}"); takt();
      log.run.length = 0; const vorher = log.geteilt.length; taste("zurueck"); taste("vor"); takt();
      const still_ = [[...log.run], log.geteilt.slice(vorher).filter(x => x.ansicht !== "{ansicht}"), da()];
      k.befehl("klassisch"); takt(); fertig([erst, still_, taste("zurueck")]);""")
    assert erg == ["B", [[], [], "B"], "A"]


@braucht_node
@pytest.mark.parametrize("teil", ["buehne", "leiste", "ticket"])
def test_andere_teile_reagieren_nicht_auf_die_tasten(app, teil):
    erg = app("""let geholt = 0; k.h = { focus: () => { geholt += 1; } }; if (k.eingabe) k.eingabe.focus = k.h.focus;
      waehle("A"); log.run.length = 0; k.befehl("zurueck"); k.befehl("vor"); fertig([geholt, log.run]);""", teil=teil)
    assert erg == [0, []]


# --- AC-7: rechte Leiste folgt der gezeigten Sitzung -------------------------------------------------------------------

@braucht_node
def test_ac7_leiste_ohne_pfeile_folgt_immer_der_sitzung(app):
    erg = app("""k.github = { repos: ["shop"] }; k.ghFehler = false;
      for (const [nr, titel] of [["118", "Versandkosten"], ["120", "Gutscheine"]]) k.issues[`henemm/shop#${nr}`] = { art: "da", um: d.jetzt + 1e6,
        repo: "henemm/shop", issue: { nr, titel, url: "https://example.org", kurz: null, epic: null, stand: null, bilder: [] } };
      takt(); await still(); await still();
      const lies = () => { const b = bild(); return { nr: b.texte.filter(x => /^Issue #/.test(x)), ids: b.ids.filter(x => /^lw-t-(zurueck|vor|band|aktuell)$/.test(x)),
        worte: b.texte.filter(x => /^[←→<>]$|Älteres Ticket|Zur aktuellen Sitzung/.test(x)), kopf: b.texte.includes("Ticket dieser Sitzung") && b.texte.includes("Ausblenden") }; };
      const druecke = key => knoten(k.render().__n).forEach(n => n.taste?.({ key }, cx));
      zeige("A"); await still(); zeige("A"); const raus = [lies()];
      zeige("B"); await still(); zeige("B"); raus.push(lies()); druecke("left"); raus.push(lies()); druecke("right"); raus.push(lies());
      druecke("left"); zeige("A"); raus.push(lies()); fertig(raus);""", teil="ticket",
              dateien={":/home/po/shop/.git/config": '[remote "origin"]\n\turl = git@github.com:henemm/shop.git\n'})
    assert [x["nr"] for x in erg] == [[f"Issue #{n} · henemm/shop"] for n in ("118", "120", "120", "120", "118")], erg
    assert all(x["kopf"] and not x["ids"] and not x["worte"] for x in erg), erg


# --- AC-8: einrichten und entfernen ------------------------------------------------------------------------------------
MOD = "openspec-cockpit"
NEU = {"cmd-ö": f"{MOD}.zurueck", "cmd-ä": f"{MOD}.vor"}
BISHER = {"cmd-1": f"{MOD}.cockpit", "cmd-2": f"{MOD}.klassisch", "cmd-3": f"{MOD}.backlog", "cmd-l": f"{MOD}.fragen"}
ABSCHNITT = "layout:leitstand"


def durchlauf(heim, vorher):  # noqa: F811
    """(keys.json nach zweimal einrichten, nach entfernen)."""
    pfad = heim.ordner / "keys.json"
    pfad.write_text(json.dumps(vorher), encoding="utf-8")
    for _ in range(2):
        r = heim("einrichten")
        assert r.returncode == 0, r.stderr
    nachher = json.loads(pfad.read_text(encoding="utf-8"))
    r = heim("entfernen")
    assert r.returncode == 0, r.stderr
    return nachher, json.loads(pfad.read_text(encoding="utf-8"))


GLOBAL = {"cmd-1": "tab.select:1", "cmd-[": "session.prev", "cmd-]": "session.next"}


@pytest.mark.parametrize("abschnitt", [None, BISHER])
def test_ac8_neu_und_bisherige_belegung(heim, abschnitt):  # noqa: F811
    vorher = {"global": GLOBAL, **({ABSCHNITT: abschnitt} if abschnitt else {})}
    assert durchlauf(heim, vorher) == ({"global": GLOBAL, ABSCHNITT: {**BISHER, **NEU}}, {"global": GLOBAL})


@pytest.mark.parametrize("eigen", [{"cmd-3": f"{MOD}.backlog"}, {"cmd-1": "app.help", "cmd-[": "app.settings"}])
def test_ac8_eigene_belegung_bleibt_und_wird_ergaenzt(heim, eigen):  # noqa: F811
    vorher = {"global": GLOBAL, ABSCHNITT: eigen}
    assert durchlauf(heim, vorher) == ({"global": GLOBAL, ABSCHNITT: {**eigen, **NEU}}, vorher)


def test_ac8_belegte_taste_bleibt(heim):  # noqa: F811
    for eigen in ({"cmd-ö": "app.help"}, {**BISHER, "cmd-ö": "app.help"}):
        vorher = {"global": GLOBAL, ABSCHNITT: eigen}
        assert durchlauf(heim, vorher) == ({"global": GLOBAL, ABSCHNITT: {**eigen, "cmd-ä": NEU["cmd-ä"]}}, vorher)


def test_ac8_ueberall_belegte_taste_ist_nicht_frei(heim):  # noqa: F811
    """Eine eigene Belegung im Abschnitt `global` würde der Abschnitt des Leitstands verdecken; unsere übrigen Tasten gehen trotzdem wieder."""
    belegt = {**GLOBAL, "cmd-ä": "app.help"}
    for abschnitt in ({}, {ABSCHNITT: BISHER}):
        assert durchlauf(heim, {"global": belegt, **abschnitt}) == (
            {"global": belegt, ABSCHNITT: {**BISHER, "cmd-ö": NEU["cmd-ö"]}}, {"global": belegt})
