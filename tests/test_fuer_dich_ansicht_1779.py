"""Liste „Für dich“ rechts in „Klassisch“ (#1779): zeigen, kürzen, abhaken, zurückholen, auch für andere Rechner.

main.js läuft über node mit der Attrappe aus #1652/#1707; alle Daten erfunden. Der Python-Teil zum Abhaken läuft echt.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_herdr_app_cockpit_1229 import JETZT, braucht_node  # noqa: E402,F401
import test_herdr_app_sitzungsverlauf_1707 as verlauf  # noqa: E402
from test_herdr_app_sitzungsverlauf_1707 import SITZUNGEN, app, ersetze  # noqa: E402,F401
from test_po_findet_sitzung_1652 import kopiere_mods, node, terminal  # noqa: E402

SEK = JETZT // 1000
LANG = "Abgelaufene **Gutscheine** werden abgelehnt.\n\n" + "Der Warenkorb bleibt dabei unverändert. " * 12 + "SCHLUSS"
ANTWORT = {"id": "a1", "art": "antwort", "zeit": SEK - 900, "du": "Was passiert mit abgelaufenen Gutscheinen?", "text": LANG,
           "ganz": "", "abgehakt": 0}
FRAGE = {"id": "f1", "art": "frage", "zeit": SEK - 1800, "du": "", "text": "Gilt der Gutschein auch für den Versand?",
         "ganz": "Empfehlung: nein.\n\nGilt der Gutschein auch für den Versand?", "abgehakt": 0}
KONFIG = {f"{r}:/home/po/shop/.git/config": '[remote "origin"]\n\turl = git@github.com:henemm/shop.git\n' for r in ("", "imac")}
# „D“ hat kein Ticket, „A“ hat #118.
BEREIT = """k.github = { repos: ["shop"] }; k.ghFehler = false;
k.issues["henemm/shop#118"] = { art: "da", um: d.jetzt + 1e6, repo: "henemm/shop", issue: { nr: "118", titel: "Versandkosten", url: "https://example.org",
  kurz: null, epic: null, stand: null, bilder: [] } };
const auf = async a => { for (let n = 0; n < 6; n += 1) { zeige(a); await still(); } };
const art = () => log.geteilt.filter(x => x.ticketArt).at(-1)?.ticketArt;
const md = () => knoten(k.render().__n).map(n => n.md).filter(Boolean);
"""


@pytest.fixture(autouse=True)
def attrappe(monkeypatch):
    """`exec` merkt sich zusätzlich den Rechner (`log.wo`) und antwortet auf python3 mit `d.python`."""
    monkeypatch.setattr(verlauf, "APP", ersetze(
        verlauf.APP, "exec = async (befehl, args) => { log().exec.push([befehl, ...(args ?? [])]);",
        """exec = async (befehl, args, o) => { log().exec.push([befehl, ...(args ?? [])]);
  if (befehl === "python3" && args[1].includes("fuer-dich")) { (log().wo ??= []).push(o?.on ?? null); return { code: g().python ? 0 : 1, stdout: g().python ?? "", stderr: "" }; }"""))


def ablage(*eintraege, adresse="D", rechner=""):
    ort = "/home/po/" if not rechner else ""
    return {**KONFIG, f"{rechner}:{ort}.openspec/fuer-dich/{adresse}.json": json.dumps({"eintraege": list(eintraege), "zug": None})}


@braucht_node
def test_ohne_eintraege_bleibt_alles_wie_heute(app):  # noqa: F811
    erg = app(BEREIT + 'await auf("A"); const mit = bild(); const a = art(); await auf("D"); fertig([a, mit.texte, art()]);',
              teil="ticket", dateien=KONFIG)
    assert erg[0] == "da" and "Ticket dieser Sitzung" in erg[1] and "Für dich" not in erg[1]
    assert erg[2] == "leer"


@braucht_node
def test_offenes_klappt_die_spalte_auch_ohne_ticket_auf(app):  # noqa: F811
    erg = app(BEREIT + 'await auf("D"); fertig([art(), bild().texte]);', teil="ticket", dateien=ablage(ANTWORT, FRAGE))
    art, texte = erg
    assert art == "da"
    assert texte[:2] == ["Für dich", "2"] and texte.count("Ausblenden") == 1
    assert texte.index("Frage an dich") < texte.index("Antwort für dich"), "Fragen stehen zuerst"
    assert "Ticket dieser Sitzung" not in texte
    assert "✓ Abhaken" == texte[-1], "kein Projektname ohne Ticket darunter"
    assert "Du: Was passiert mit abgelaufenen Gutscheinen?" in texte
    assert texte.count("✓ Abhaken") == 2


@braucht_node
def test_ticket_steht_darunter(app):  # noqa: F811
    texte = app(BEREIT + 'await auf("A"); fertig(bild().texte);', teil="ticket", dateien=ablage(ANTWORT, adresse="A"))
    assert texte.index("Antwort für dich") < texte.index("Ticket dieser Sitzung") < texte.index("Versandkosten")
    assert texte.count("Ausblenden") == 1


@braucht_node
def test_gekuerzt_und_ganz_zeigen(app):  # noqa: F811
    kurz, ganz, wieder = app(BEREIT + """await auf("D"); const raus = [[bild().texte, md()]]; klick("lw-f-mehr-a1"); raus.push([bild().texte, md()]);
      klick("lw-f-mehr-a1"); raus.push([bild().texte, md()]); fertig(raus);""", teil="ticket", dateien=ablage(ANTWORT))
    assert "Ganz zeigen" in kurz[0] and not kurz[1]
    zeile = next(x for x in kurz[0] if x.startswith("Abgelaufene Gutscheine werden"))
    assert len(zeile) <= 161 and zeile.endswith("…")
    assert "Weniger zeigen" in ganz[0] and len(ganz[1]) == 1 and ganz[1][0].endswith("SCHLUSS") and "**Gutscheine**" in ganz[1][0]
    assert wieder == kurz


@braucht_node
@pytest.mark.parametrize("zeichen", [".", ",", ":", " –", "…"])
def test_kein_satzzeichen_vor_der_auslassung(app, zeichen):  # noqa: F811
    lang = {**ANTWORT, "text": "Der Laden hat drei Filialen, die größte steht in Freiburg" + zeichen + " " + "x" * 100}
    texte = app(BEREIT + 'await auf("D"); fertig(bild().texte);', teil="ticket", dateien=ablage(lang))
    assert "Der Laden hat drei Filialen, die größte steht in Freiburg…" in texte


@braucht_node
def test_kurze_antwort_ohne_ganz_zeigen_frage_mit_vorlauf(app):  # noqa: F811
    ids = app(BEREIT + 'await auf("D"); fertig(bild().ids);', teil="ticket",
              dateien=ablage({**ANTWORT, "text": "Ja, bis **Mitternacht**."}, FRAGE))
    assert "lw-f-mehr-a1" not in ids and "lw-f-mehr-f1" in ids


@braucht_node
def test_abhaken_ruft_die_ablage_und_zeigt_alles_abgehakt(app):  # noqa: F811
    fertig_ = {"eintraege": [{**ANTWORT, "abgehakt": SEK}]}
    erg = app(BEREIT + f"""await auf("D"); d.python = {json.dumps(json.dumps(fertig_))}; klick("lw-f-ab-a1"); await still();
      const ruf = log.exec.filter(x => x[0] === "python3").at(-1).slice(3); const zu = bild().texte; klick("lw-f-alte"); const offen = bild();
      klick("lw-f-ab-a1"); await still(); fertig([ruf, zu, offen.texte, log.exec.filter(x => x[0] === "python3").at(-1).slice(3)]);""",
              teil="ticket", dateien=ablage(ANTWORT))
    assert erg[0] == ["D", "a1", "1"]
    assert "Alles abgehakt" in erg[1] and "Abgehaktes zeigen (1)" in erg[1] and "Antwort für dich" not in erg[1]
    assert "Antwort für dich" in erg[2] and "✓ Abhaken" not in erg[2]
    assert erg[3] == ["D", "a1", "0"], "der zweite Klick holt zurück"


@braucht_node
def test_scheitert_das_abhaken_bleibt_die_karte_mit_hinweis(app):  # noqa: F811
    texte = app(BEREIT + 'await auf("D"); klick("lw-f-ab-a1"); await still(); fertig(bild().texte);', teil="ticket", dateien=ablage(ANTWORT))
    assert "Antwort für dich" in texte and "Abhaken hat gerade nicht geklappt." in texte


@braucht_node
@pytest.mark.parametrize("vor, erwartet", [(60, "da"), (700, "leer")])
def test_nach_dem_letzten_haken_bleibt_die_spalte_zehn_minuten(app, vor, erwartet):  # noqa: F811
    assert app(BEREIT + 'await auf("D"); fertig(art());', teil="ticket",
               dateien=ablage({**ANTWORT, "abgehakt": SEK - vor})) == erwartet


@braucht_node
def test_sitzung_auf_anderem_rechner(app):  # noqa: F811
    fern = terminal("imac/D", ticket="", where="Notizen / 1", cwd="/home/po/shop")
    erg = app(BEREIT + """await auf("imac/D"); const t = bild().texte; klick("lw-f-ab-a1"); await still();
      fertig([t, log.exec.filter(x => x[0] === "python3").at(-1).slice(3), log.wo.at(-1)]);""",
              teil="ticket", t=[*SITZUNGEN, fern], dateien=ablage(ANTWORT, rechner="imac"))
    assert "Antwort für dich" in erg[0]
    assert erg[1] == ["D", "a1", "1"] and erg[2] == "imac"


@braucht_node
def test_lesefehler_behaelt_den_letzten_stand(app):  # noqa: F811
    texte = app(BEREIT + """await auf("D"); d.dateien[":/home/po/.openspec/fuer-dich/D.json"] = "{kaputt"; await auf("D"); await auf("D");
      fertig(bild().texte);""", teil="ticket", dateien=ablage(ANTWORT))
    assert "Antwort für dich" in texte


@pytest.fixture
def haken(tmp_path):
    """Der echte Python-Teil aus fuerdich.js gegen eine echte Ablage."""
    kopiere_mods(tmp_path)
    code = node(tmp_path, "import { HAKEN } from './fuerdich.js'; console.log(JSON.stringify(HAKEN));", {})
    datei = tmp_path / ".openspec/fuer-dich/t7.json"
    datei.parent.mkdir(parents=True)

    def lauf(stand, *args):
        datei.write_text(json.dumps(stand), encoding="utf-8")
        r = subprocess.run([sys.executable, "-c", code, *args], env=dict(os.environ, HOME=str(tmp_path)), capture_output=True, text=True, timeout=20)
        return r, json.loads(datei.read_text(encoding="utf-8")), datei
    return lauf


@braucht_node
def test_haken_echt_setzen_und_zurueckholen(haken):
    stand = {"eintraege": [ANTWORT, {**FRAGE, "auswahl": "x"}], "zug": {"id": "a1"}, "letzter": {"frage": "f1"}}
    r, neu, datei = haken(stand, "t7", "a1", "1")
    assert r.returncode == 0, r.stderr
    assert neu["eintraege"][0]["abgehakt"] > 0 and neu["eintraege"][1] == stand["eintraege"][1]
    assert neu["zug"] == stand["zug"] and neu["letzter"] == stand["letzter"], "übrige Angaben bleiben"
    assert json.loads(r.stdout) == neu and datei.stat().st_mode & 0o777 == 0o600
    assert haken(neu, "t7", "a1", "0")[1]["eintraege"][0]["abgehakt"] == 0
    assert haken(stand, "t7", "gibtsnicht", "1")[0].returncode != 0


@braucht_node
def test_haken_nutzt_dieselbe_sperre_wie_der_hook(haken, monkeypatch, tmp_path):
    import fcntl
    haken({"eintraege": [ANTWORT]}, "t7", "a1", "1")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core/hooks"))
    import fuer_dich
    monkeypatch.setenv("HOME", str(tmp_path))
    sperre = fuer_dich.pfad("t7").with_suffix(".lock")
    assert sperre.exists()
    with open(sperre, "a") as s:
        fcntl.flock(s, fcntl.LOCK_EX)
        with pytest.raises(subprocess.TimeoutExpired):
            code = node(tmp_path, "import { HAKEN } from './fuerdich.js'; console.log(JSON.stringify(HAKEN));", {})
            subprocess.run([sys.executable, "-c", code, "t7", "a1", "0"], env=dict(os.environ, HOME=str(tmp_path)), timeout=2)


def test_neue_datei_wird_installiert():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import herdr_app_cockpit
    assert herdr_app_cockpit.DATEIEN["fuerdich.js"].exists()
