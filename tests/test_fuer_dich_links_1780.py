"""„Noch offen“ links unter der Sitzungsliste (#1780): je Sitzung eine Zeile mit Zahl, auch für geschlossene und andere Rechner.

Der Kopf liest und schaltet, der Block „offen“ zeichnet; beide laufen hier samt rechter Spalte über node mit der Attrappe
aus #1652/#1707. Alle Daten erfunden. Der Python-Teil zum Lesen läuft echt.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_herdr_app_cockpit_1229 import braucht_node, heim  # noqa: E402,F401
import test_herdr_app_sitzungsverlauf_1707 as verlauf  # noqa: E402
from test_herdr_app_sitzungsverlauf_1707 import SITZUNGEN, app, ersetze  # noqa: E402,F401
from test_fuer_dich_1779 import fd, hnu, stop  # noqa: E402,F401
from test_fuer_dich_ansicht_1779 import ANTWORT, FRAGE, SEK, ablage  # noqa: E402
from test_po_findet_sitzung_1652 import kopiere_mods, node, terminal  # noqa: E402

# Der eigene Rechner steht in `machines()` mit Namen null.
IMAC = [{"name": None, "layout": "ready"}, {"name": "imac", "layout": "ready"}]
VOR = """const teilView = teil => { d.teil = teil; const x = Object.create(C.prototype); x.init({}, cx); x.breite = 268; return x; };
const o = teilView("offen"), sicht = x => { const alle = knoten(x.render().__n);
  return { alle, texte: alle.flatMap(n => n.kids.filter(c => typeof c === "string")), ids: alle.map(n => n.id).filter(Boolean) }; };
const zeilen = () => sicht(o).ids.filter(i => i.startsWith("lw-o-"));
const druecke = (x, id) => { const n = sicht(x).alle.find(n => n.id === id); if (!n?.click) throw new Error("kein Klick: " + id); n.click({}, cx); };
const layout = () => log.run.filter(r => r[0].startsWith("layout.") && r[1].id === "leitstand-offen" && r[0] !== "layout.resize").map(r => r[0]);
const lesen = async () => { takt(5000); await still(); takt(); await still(); };
const geteilt = () => Object.assign({}, ...log.geteilt);
"""


@pytest.fixture(autouse=True)
def attrappe(monkeypatch):
    """python3 ohne weitere Angaben liest alle Ablagen (`d.offen` je Rechner, fehlt er: Fehler), mit Angaben hakt es ab (`d.python`)."""
    monkeypatch.setattr(verlauf, "APP", ersetze(
        verlauf.APP, "exec = async (befehl, args) => { log().exec.push([befehl, ...(args ?? [])]);",
        """exec = async (befehl, args, o) => { log().exec.push([befehl, ...(args ?? [])]);
  if (befehl === "python3" && args[1].includes("fuer-dich")) { const x = args.length > 2 ? g().python : g().offen?.[o?.on ?? ""] && JSON.stringify(g().offen[o?.on ?? ""]);
    return { code: x ? 0 : 1, stdout: x ?? "", stderr: "" }; }"""))


def eintrag(terminal="A", n=1, name="", zeit=SEK - 600):
    return {"terminal": terminal, "name": name, "n": n, "zeit": zeit}


@braucht_node
def test_ohne_offenes_bleibt_der_block_weg(app):  # noqa: F811
    assert app(VOR + "await lesen(); fertig([layout(), zeilen()]);", offen={"": []}) == [["layout.hide"], []]


@braucht_node
def test_zeile_je_sitzung_mit_zahl_neuestes_zuerst(app):  # noqa: F811
    lay, ids, texte = app(VOR + "await lesen(); fertig([layout(), zeilen(), sicht(o).texte]);",
                          offen={"": [eintrag("A", 2, zeit=SEK - 900), eintrag("B", 1)]})
    assert lay[-1] == "layout.show" and ids == ["lw-o-B", "lw-o-A"]
    assert texte[0].lower() == "noch offen" and "2" in texte and "1" in texte
    assert any("Versandkosten" in x for x in texte)
    assert not any(x.lower().startswith("geschlossen") for x in texte)


@braucht_node
def test_geschlossene_stehen_darunter_mit_gemerktem_namen(app):  # noqa: F811
    ids, texte = app(VOR + "await lesen(); fertig([zeilen(), sicht(o).texte]);",
                     offen={"": [eintrag("weg1", 3, "Gutscheine", SEK), eintrag("weg2", 1, "", SEK - 60), eintrag("A", 1, zeit=SEK - 900)]})
    assert ids == ["lw-o-A", "lw-o-weg1", "lw-o-weg2"]
    titel = next(i for i, x in enumerate(texte) if x.lower() == "geschlossen, noch offen")
    assert titel < texte.index("Gutscheine") and any(x.startswith("Sitzung vom ") for x in texte)
    assert "weg2" not in texte, "keine technische Kennung"


@braucht_node
def test_eigener_rechner_zaehlt_nur_einmal_und_ohne_leere_ueberschrift(app):  # noqa: F811
    ids, texte = app(VOR + "await lesen(); fertig([zeilen(), sicht(o).texte]);",
                     offen={"": [eintrag("Z", 2, "Gutscheine")], "imac": []}, rechner=IMAC)
    assert ids == ["lw-o-Z"]
    assert [x.lower() for x in texte if "offen" in x.lower()] == ["geschlossen, noch offen"]


@braucht_node
def test_anderer_rechner_und_nicht_erreichbar_ist_nicht_geschlossen(app):  # noqa: F811
    vorher, weg = app(VOR + """await lesen(); const vorher = sicht(o).texte; d.rechner = [{ name: "imac", layout: "offline" }]; d.t = []; await lesen();
      fertig([[zeilen(), vorher], sicht(o).texte]);""", offen={"": [], "imac": [eintrag("D", 1, "Notizen")]}, rechner=IMAC,
                  t=[terminal("imac/D", ticket="", where="Notizen / 1")])
    assert vorher[0] == ["lw-o-imac/D"] and "Notizen" in vorher[1]
    assert "Notizen" in weg and not any(x.lower().startswith("geschlossen") for x in weg)


@braucht_node
def test_lesefehler_behaelt_den_letzten_stand(app):  # noqa: F811
    assert app(VOR + "await lesen(); d.offen = {}; await lesen(); fertig([zeilen(), layout().at(-1)]);",
               offen={"": [eintrag()]}) == [["lw-o-A"], "layout.show"]


@braucht_node
def test_klick_auf_laufende_oeffnet_sie(app):  # noqa: F811
    assert app(VOR + 'await lesen(); druecke(o, "lw-o-B"); fertig(spruenge());', offen={"": [eintrag("B")]}) == ["pB"]


GESCHLOSSEN = """const r = teilView("ticket"); r.github = { repos: ["shop"] }; r.ghFehler = false; r.breite = 340; waehle("D"); await lesen();
druecke(o, "lw-o-weg"); await lesen(); const rechts = () => sicht(r).texte;
"""


@braucht_node
def test_klick_auf_geschlossene_zeigt_ihr_offenes_rechts(app):  # noqa: F811
    texte, ruf, art = app(VOR + GESCHLOSSEN + f"""const t = rechts(); d.python = {json.dumps(json.dumps({"eintraege": [{**ANTWORT, "abgehakt": SEK}, FRAGE]}))};
      druecke(r, "lw-f-ab-a1"); await still(); fertig([t, log.exec.filter(x => x[0] === "python3" && x.length > 3).at(-1).slice(3), geteilt().ticketArt]);""",
                          offen={"": [eintrag("weg", 2, "Gutscheine")]}, dateien=ablage(ANTWORT, FRAGE, adresse="weg"))
    assert "Gutscheine" in texte and "Diese Sitzung ist geschlossen." in texte
    assert "Frage an dich" in texte and "Antwort für dich" in texte and "Ticket dieser Sitzung" not in texte
    assert ruf == ["weg", "a1", "1"] and art == "da"


@braucht_node
@pytest.mark.parametrize("schritt", ['druecke(r, "lw-f-zurueck");', 'waehle("A");'])
def test_zurueck_oder_andere_sitzung_beendet_die_geschlossene(app, schritt):  # noqa: F811
    texte = app(VOR + GESCHLOSSEN + "if (!rechts().includes('Gutscheine')) throw new Error('nicht gezeigt');" + schritt + " await lesen(); fertig(rechts());",
                offen={"": [eintrag("weg", 1, "Gutscheine")]}, dateien=ablage(ANTWORT, adresse="weg"))
    assert "Diese Sitzung ist geschlossen." not in texte and "Antwort für dich" not in texte


@braucht_node
def test_nach_dem_letzten_haken_verschwindet_die_zeile_sofort(app):  # noqa: F811
    erg = app(VOR + GESCHLOSSEN + f"""const vor = zeilen(); d.python = {json.dumps(json.dumps({"eintraege": [{**ANTWORT, "abgehakt": SEK}]}))}; d.offen = {{ "": [] }};
      druecke(r, "lw-f-ab-a1"); await still(); takt(); await still(); takt(); fertig([vor, zeilen(), layout().at(-1)]);""",
              offen={"": [eintrag("weg", 1, "Gutscheine")]}, dateien=ablage(ANTWORT, adresse="weg"))
    assert erg == [["lw-o-weg"], [], "layout.hide"]


@braucht_node
def test_schmale_leiste_zeigt_nur_die_zahl(app):  # noqa: F811
    texte, tips = app(VOR + "await lesen(); o.breite = 44; fertig([sicht(o).texte, sicht(o).alle.map(n => n.tip).filter(Boolean)]);",
                      offen={"": [eintrag("A", 2)]})
    assert texte == ["2"] and any("Versandkosten" in x for x in tips)


@braucht_node
def test_ablagen_echt_lesen_ohne_inhalte(tmp_path):
    kopiere_mods(tmp_path)
    code = node(tmp_path, "import * as f from './fuerdich.js'; console.log(JSON.stringify(f.OFFENE ?? null));", {})
    assert code, "OFFENE fehlt in fuerdich.js"
    ordner = tmp_path / ".openspec/fuer-dich"

    def lauf():
        r = subprocess.run([sys.executable, "-c", code], env=dict(os.environ, HOME=str(tmp_path)), capture_output=True, text=True, timeout=20)
        assert r.returncode == 0, r.stderr
        return r.stdout
    assert json.loads(lauf()) == [], "auch ohne Ordner"
    ordner.mkdir(parents=True)
    (ordner / "t1.json").write_text(json.dumps({"name": "Gutscheine", "eintraege": [ANTWORT, FRAGE, {**ANTWORT, "id": "x", "abgehakt": 5}]}))
    (ordner / "t2.json").write_text(json.dumps({"eintraege": [{**ANTWORT, "abgehakt": 5}]}))
    (ordner / "t3.json").write_text("{kaputt")
    roh = lauf()
    assert json.loads(roh) == [{"terminal": "t1", "name": "Gutscheine", "n": 2, "zeit": SEK - 900}]
    assert "Versand" not in roh


@pytest.mark.parametrize("kinder, erwartet", [
    ([], ["leitstand-offen"]),
    ([{"id": "sidebar-lists", "type": "column"}, {"id": "sidebar-footer", "type": "block"}], ["sidebar-lists", "leitstand-offen", "sidebar-footer"])])
def test_layout_block_unter_der_sitzungsliste(heim, kinder, erwartet):  # noqa: F811
    haupt = heim.ordner / "layouts/main.json"
    daten = json.loads(haupt.read_text())
    daten["children"][0]["children"] = kinder
    haupt.write_text(json.dumps(daten))
    r = heim("einrichten")
    assert r.returncode == 0, r.stderr
    leiste = json.loads((heim.ordner / "layouts/leitstand.json").read_text())["children"][1]["children"][1]["children"][0]
    assert [k["id"] for k in leiste["children"]] == erwartet
    block = next(k for k in leiste["children"] if k["id"] == "leitstand-offen")
    assert block["hidden"] is True and block["content"] == {"mod": "openspec-cockpit", "props": {"teil": "offen"}}
    assert json.loads(haupt.read_text())["children"][0]["children"] == kinder, "das Ausgangslayout bleibt"


@pytest.mark.parametrize("labels, name", [({"where": "Gutscheine / 1"}, "Gutscheine"), ({"where": "Ein / Aus / 12"}, "Ein / Aus"), ({}, "")])
def test_hook_merkt_den_namen_der_sitzung(fd, monkeypatch, labels, name):  # noqa: F811
    monkeypatch.setattr(fd, "terminal_labels", lambda binary, term: labels, raising=False)
    stop(fd, "Fertig.\n\n❗ Du: Soll der Rabatt bleiben?")
    stand = json.loads((fd.home / ".openspec/fuer-dich/t9.json").read_text())
    assert len(stand["eintraege"]) == 1 and stand.get("name") == name


def test_hook_legt_auch_ohne_namen_ab(fd, monkeypatch):  # noqa: F811
    def kaputt(binary, term):
        raise OSError("hc fehlt")
    monkeypatch.setattr(fd, "terminal_labels", kaputt, raising=False)
    stop(fd, "Fertig.\n\n❗ Du: Soll der Rabatt bleiben?")
    assert len(json.loads((fd.home / ".openspec/fuer-dich/t9.json").read_text())["eintraege"]) == 1
