"""Ansichten des Leitstands (#1261): Kontext aus dem Issue, klassische Ansicht, Übergaben. Logik über node, erfundene Daten."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_herdr_app_cockpit_1229 as basis  # noqa: E402

CORE = Path(__file__).resolve().parents[1] / "core/herdr-app"
heim = basis.heim
js_cockpit = basis.js
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")

TEXT = """Teil von #20. Kunden brechen beim Bezahlen ab.

<!-- intern -->
## Beobachtung
Der Knopf ist zu klein.

**Fertig, wenn**
- [x] Knopf ist größer
- [ ] Abbrüche gemessen

## Nicht hier
Neue Zahlarten.
"""
BILD = "https://github.com/henemm/shop/blob/abc123/docs/hell.png?raw=true"


@pytest.fixture
def js(tmp_path):
    shutil.copy(CORE / "openspec-cockpit/issue.js", tmp_path / "issue.js")
    shutil.copy(CORE / "openspec-projekte/modell.js", tmp_path / "projekte.js")  # issue.js nutzt die Projektgruppe (#1264)
    shutil.copy(CORE / "openspec-cockpit/modell.js", tmp_path / "modell.js")  # und uhr() für die Lagetexte (#1278)
    for name in ("backlog.js", "balken.js", "entscheidungen.js"):  # modell.js nutzt beide (#1282)
        shutil.copy(CORE / "openspec-cockpit" / name, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as i from './issue.js';\nconst d = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
            f"const erg = (() => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


def antwort(body=TEXT, kommentare=(), parent=True):
    return json.dumps({"data": {"repository": {"issue": {
        "number": 120, "title": "Bezahlen vereinfachen", "url": "https://github.com/henemm/shop/issues/120", "state": "OPEN", "body": body,
        "parent": {"number": 20, "title": "Epic: Kasse", "subIssuesSummary": {"total": 4, "completed": 1}} if parent else None,
        "comments": {"nodes": [{"createdAt": f"2026-12-1{n}T10:00:00Z", "body": b} for n, b in enumerate(kommentare)]}}}}})


@braucht_node
class TestIssue:
    def lies(self, js, **k):
        return js("return i.ausIssue(d.a);", a=antwort(**k))

    def test_kopf_worum_ziel_und_epic(self, js):
        x = self.lies(js)
        assert (x["nr"], x["titel"], x["url"]) == ("120", "Bezahlen vereinfachen", "https://github.com/henemm/shop/issues/120")
        assert x["epic"] == {"nr": "20", "titel": "Kasse", "fertig": 1, "gesamt": 4}
        assert "Kunden brechen" in x["worum"] and "Der Knopf ist zu klein." in x["worum"] and "intern" not in x["worum"]
        assert "Fertig, wenn" not in x["worum"]
        assert "☑ Knopf ist größer" in x["ziel"] and "☐ Abbrüche gemessen" in x["ziel"] and "Neue Zahlarten" not in x["ziel"]

    def test_ohne_epic_ohne_ziel_ohne_text(self, js):
        x = self.lies(js, body="Nur ein Satz.", parent=False)
        assert (x["epic"], x["worum"], x["ziel"], x["stand"], x["bilder"]) == (None, "Nur ein Satz.", "", None, [])
        assert self.lies(js, body="")["worum"] == ""

    def test_langer_text_wird_gekuerzt(self, js):
        x = self.lies(js, body="\n".join(f"Zeile {n} mit etwas Text" for n in range(200)))
        assert len(x["worum"]) < 1000 and x["worum"].endswith("…")

    def test_langes_soll_verdraengt_fertig_wenn_nicht(self, js):
        soll = "\n".join(f"{n}. Punkt {n} mit einer recht langen Beschreibung dazu" for n in range(60))
        x = self.lies(js, body=f"Worum.\n\n**Soll: drei Teile**\n{soll}\n\n**Nicht hier:** Altes.\n\n**Fertig, wenn** alles gemessen ist.")
        assert "Punkt 1 " in x["ziel"] and "alles gemessen ist." in x["ziel"] and "Altes" not in x["ziel"]

    def test_fetter_satzanfang_ist_keine_ueberschrift(self, js):
        assert self.lies(js, body="**Zwei** Wege gibt es.")["worum"] == "**Zwei** Wege gibt es."

    def test_letzter_stand_ohne_automatische_eintraege(self, js):
        x = self.lies(js, kommentare=["Alter Stand", "Entwurf B gewählt.\n\n| a | b |\n|---|---|",
                                      "Registrierung einer Claude-Sitzung: aktiv", "<!-- einordnung ohne-regeln -->\nKeine Regeln"])
        assert x["stand"]["text"].startswith("Entwurf B gewählt.") and x["stand"]["um"] > 0

    def test_bilder_aus_text_und_kommentaren_juengste_zuerst(self, js):
        x = self.lies(js, body=f'<img src="{BILD}" width="49%">', kommentare=[
            f"![neu]({BILD.replace('hell', 'neu')}) ![hell]({BILD})", "![fremd](https://example.org/a.png)"])
        assert [b["pfad"] for b in x["bilder"]] == ["repos/henemm/shop/contents/docs/neu.png?ref=abc123",
                                                    "repos/henemm/shop/contents/docs/hell.png?ref=abc123"]
        namen = [b["datei"] for b in x["bilder"]]
        assert len(set(namen)) == 2 and all(n.endswith(".png") and "/" not in n for n in namen)
        assert "img" not in x["worum"] and "![" not in (x["stand"] or {"text": ""})["text"]

    def test_bildadresse_mit_sonderzeichen_bleibt_harmlos(self, js):
        boese = "https://github.com/henemm/shop/blob/abc/../../x;rm.png"
        assert js("return i.ausIssue(d.a).bilder;", a=antwort(body=f"![x]({boese})")) == []

    def test_unlesbar_und_nicht_gefunden(self, js):
        assert js("return [i.ausIssue('kaputt'), i.ausIssue('{\"data\":null}')];") == [None, None]
        fehlt = '{"data":{"repository":{"issue":null}},"errors":[{"type":"NOT_FOUND"}]}'
        assert js("return [i.ergebnis({code:1,stdout:d.f}).art, i.ergebnis({code:1,stdout:''}).art, i.ergebnis(null).art, i.ergebnis({code:0,stdout:d.a}).art];",
                  f=fehlt, a=antwort()) == ["unbekannt", "getrennt", "getrennt", "da"]

    def test_repo_nach_ordnername(self, js):
        assert js("return [i.repoVon('loose-ends', ['shop','Loose_Ends']), i.repoVon('neu', ['shop']), i.repoVon('neu', undefined)];") == [
            "Loose_Ends", "neu", "neu"]


@braucht_node
class TestCockpitZahlen:
    def test_uebergabe_steht_und_zaehlt_einmal(self, js_cockpit):
        s = [basis.sitzung("t1", status="working", ticket="118"), basis.sitzung("t2", status="working", ticket="118"),
             basis.sitzung("t3", status="working", ticket=""), basis.sitzung("t4", status="working", ticket=""),
             basis.sitzung("t5", status="working", ticket="118", projekt="foto")]
        for n, x in enumerate(s):
            x["terminal"]["created_ms"] = n
        b = js_cockpit("return m.cockpit(d.s, [], null);", s=s)
        shop = next(p for p in b["projekte"] if p["name"] == "shop")
        assert sorted(x["address"] for x in shop["laeuft"]) == ["t2", "t3", "t4"] and len(shop["sitzungen"]) == 4
        assert next(z["n"] for z in b["zahlen"] if z["id"] == "laeuft") == 4 and sum(r["n"] for r in b["rechner"]) == 4

    def test_kachel_nennt_was_gezaehlt_wird(self, js_cockpit):
        z = js_cockpit("return m.cockpit([], [], m.ausGithub(d.gh));", gh=basis.github())["zahlen"][-1]
        assert (z["n"], z["text"], z["zusatz"]) == (2, "von 5 fertig", "in 2 offenen Epics")


class TestEinrichten:
    def test_layout_klassisch_mit_seitenleiste_und_einem_eingabefeld(self, heim):
        assert heim("einrichten").returncode == 0
        kopf, stapel, leiste = json.loads((heim.ordner / "layouts/leitstand.json").read_text())["children"]
        assert (stapel["active"], leiste["content"]["props"]) == ("buehne", {"teil": "leiste"})
        arbeit = stapel["children"][1]
        assert (arbeit["id"], arbeit["type"], [k["id"] for k in arbeit["children"]]) == ("arbeit", "row", ["sidebar", "work", "leitstand-ticket"])  # #1278
        assert (heim.ordner / "mods/openspec-cockpit/issue.js").exists()

    def test_tasten_der_vorversionen_werden_umgestellt(self, heim):
        pfad = heim.ordner / "keys.json"
        alt = {"cmd-1": "openspec-cockpit.entscheidungen", "cmd-2": "openspec-cockpit.cockpit", "cmd-3": "openspec-cockpit.beide"}
        bis_4_110 = {"cmd-1": "openspec-cockpit.entscheidungen", "cmd-2": "openspec-cockpit.cockpit", "cmd-3": "openspec-cockpit.klassisch",
                     "cmd-4": "openspec-cockpit.backlog", "cmd-l": "openspec-cockpit.fragen"}
        for vorher in (alt, {**alt, "cmd-l": "openspec-cockpit.fragen"}, bis_4_110):
            pfad.write_text(json.dumps({"global": {}, "layout:leitstand": vorher}))
            assert heim("einrichten").returncode == 0
            # seit #1380 ohne „Entscheidungen“: ⌘2 ist „Klassisch“, ⌘3 der Backlog, ⌘4 entfällt
            neu = json.loads(pfad.read_text())["layout:leitstand"]
            assert (neu["cmd-2"], neu["cmd-3"], "cmd-4" in neu) == ("openspec-cockpit.klassisch", "openspec-cockpit.backlog", False)
            assert (neu.get("cmd-ö"), neu.get("cmd-ä")) == ("openspec-cockpit.zurueck", "openspec-cockpit.vor")  # #1707

    def test_entfernen_raeumt_bilder_auf(self, heim):
        heim("einrichten")
        (heim.ordner / "openspec-bilder").mkdir()
        (heim.ordner / "openspec-bilder/a.png").write_bytes(b"x")
        assert heim("entfernen").returncode == 0 and not (heim.ordner / "openspec-bilder").exists()
