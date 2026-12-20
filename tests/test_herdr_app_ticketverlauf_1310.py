"""Ticket-Verlauf der Ticket-Leiste (#1310). Logik über node, Quelltext-Vertrag für Tasten; erfundene Daten.

Festgelegte Schnittstelle in issue.js (rein, ohne Zugriff auf die App, Zustand wird nie verändert, sondern neu geliefert):
- verlaufNeu() -> { liste: [], pos: -1 }
- verlaufErfassen(v, eintrag) -> v'; eintrag { key, repos, nr, projekt }. Hängt nur an, wenn der Schlüssel vom Eintrag an `pos` abweicht;
  steht `pos` nicht am Ende, fällt der Teil dahinter weg; höchstens 50 Einträge (die ältesten fallen zuerst heraus);
  Einträge ohne Schlüssel (kein Ticket) werden nicht erfasst. `pos` zeigt danach auf den neuen letzten Eintrag.
- verlaufSpringen(v, schritt) -> v' mit pos um -1 oder +1, nie über die Enden hinaus.
- verlaufEnde(v) -> v' mit pos am Ende („Zur aktuellen Sitzung“).
- verlaufEintrag(v) -> Eintrag an pos | null.
- verlaufZeigt(v) -> { zurueck, vor, aelter, nr, von }.
main.js: eigene fokussierbare Fläche der Leiste (`this.hv`), Pfeiltasten nur dort; `befehl()` bleibt für `ticket` unverändert.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

CORE = Path(__file__).resolve().parents[1] / "core/herdr-app/openspec-cockpit"
NODE = shutil.which("node")
DATEIEN = {"issue.js": "openspec-cockpit/issue.js", "modell.js": "openspec-cockpit/modell.js", "backlog.js": "openspec-cockpit/backlog.js",
           "balken.js": "openspec-cockpit/balken.js", "entscheidungen.js": "openspec-cockpit/entscheidungen.js",
           "projekte.js": "openspec-projekte/modell.js", "lagebild.js": "openspec-tickets/lagebild.js", "leitstand.js": "openspec-leitstand/leitstand.js"}
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")


@pytest.fixture
def js(tmp_path):
    for name, quelle in DATEIEN.items():
        shutil.copy(CORE.parent / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as i from './issue.js';\nconst d = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
            "const e = n => ({ key: `henemm/shop#${n}`, repos: ['henemm/shop'], nr: String(n), projekt: 'Shop' });\n"
            "const fuell = (v, ...ns) => ns.reduce((a, n) => i.verlaufErfassen(a, e(n)), v);\n"
            f"const erg = (() => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True, timeout=30)
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


@braucht_node
def test_zurueck_vorwaerts_grenzen(js):  # AC-1
    erg = js("""const v = fuell(i.verlaufNeu(), 1, 2, 3), z = [i.verlaufZeigt(v)];
      let w = v; for (let n = 0; n < 5; n++) w = i.verlaufSpringen(w, -1);
      z.push(i.verlaufZeigt(w), i.verlaufEintrag(w).nr);
      w = i.verlaufSpringen(w, 1); z.push(i.verlaufZeigt(w), i.verlaufEintrag(w).nr);
      for (let n = 0; n < 5; n++) w = i.verlaufSpringen(w, 1);
      z.push(i.verlaufZeigt(w)); return z;""")
    assert erg[0] == {"zurueck": True, "vor": False, "aelter": False, "nr": 3, "von": 3}
    assert erg[1] == {"zurueck": False, "vor": True, "aelter": True, "nr": 1, "von": 3} and erg[2] == "1"
    assert erg[3] == {"zurueck": True, "vor": True, "aelter": True, "nr": 2, "von": 3} and erg[4] == "2"
    assert erg[5] == erg[0]


@braucht_node
def test_doppelte_und_leere(js):  # AC-2
    erg = js("""const v = fuell(i.verlaufNeu(), 1, 1, 2, 2, 2);
      const ohne = i.verlaufErfassen(v, null), leer = i.verlaufErfassen(v, { key: '', repos: [], nr: '' }), kein = i.verlaufErfassen(v, { repos: [] });
      return [v.liste.map(x => x.nr), ohne.liste.length, leer.liste.length, kein.liste.length, i.verlaufZeigt(i.verlaufNeu()), i.verlaufEintrag(i.verlaufNeu())];""")
    assert erg[0] == ["1", "2"] and erg[1:4] == [2, 2, 2]
    assert erg[4] == {"zurueck": False, "vor": False, "aelter": False, "nr": 0, "von": 0} and erg[5] is None


@braucht_node
def test_kein_mitfolgen_beim_zurueckblaettern(js):  # AC-3
    erg = js("""const v = i.verlaufSpringen(fuell(i.verlaufNeu(), 1, 2, 3), -1);
      const z = i.verlaufZeigt(v);
      return [z, i.verlaufEintrag(v).nr, i.verlaufEintrag(v).repos, i.verlaufEintrag(v).projekt, v.liste.length];""")
    assert erg[0]["aelter"] is True and (erg[0]["nr"], erg[0]["von"]) == (2, 3)
    assert erg[1:] == ["2", ["henemm/shop"], "Shop", 3]  # die Leiste zeigt den Eintrag an pos, erfasst wird nur, wenn aelter falsch ist (main.js)


@braucht_node
def test_zur_aktuellen_sitzung(js):  # AC-4
    erg = js("""const v = i.verlaufSpringen(i.verlaufSpringen(fuell(i.verlaufNeu(), 1, 2, 3), -1), -1);
      const ende = i.verlaufEnde(v), vorn = i.verlaufSpringen(i.verlaufSpringen(v, 1), 1);
      return [i.verlaufZeigt(ende), i.verlaufEintrag(ende).nr, i.verlaufZeigt(vorn).aelter, i.verlaufEnde(i.verlaufNeu())];""")
    assert erg[0] == {"zurueck": True, "vor": False, "aelter": False, "nr": 3, "von": 3}
    assert erg[1] == "3" and erg[2] is False and erg[3] == {"liste": [], "pos": -1}


@braucht_node
def test_abschneiden_und_grenze(js):  # AC-6
    erg = js("""const v = i.verlaufSpringen(i.verlaufSpringen(fuell(i.verlaufNeu(), 1, 2, 3, 4), -1), -1); // pos auf 2
      const w = i.verlaufErfassen(v, e(9));
      let g = i.verlaufNeu(); for (let n = 1; n <= 60; n++) g = i.verlaufErfassen(g, e(n));
      return [w.liste.map(x => x.nr), i.verlaufZeigt(w), g.liste.length, g.liste[0].nr, g.liste[49].nr, i.verlaufZeigt(g)];""")
    assert erg[0] == ["1", "2", "9"] and erg[1] == {"zurueck": True, "vor": False, "aelter": False, "nr": 3, "von": 3}
    assert erg[2:5] == [50, "11", "60"] and erg[5]["nr"] == 50 and erg[5]["von"] == 50


def quelle(name):
    return (CORE / name).read_text(encoding="utf-8")


def test_tasten_nur_mit_fokus():  # AC-5 (Quelltext-Vertrag)
    main = quelle("main.js")
    assert re.search(r"this\.hv\s*=\s*cx\.focus_handle\(\)", main), "eigener Fokus-Handle der Leiste fehlt"
    kopf = main[main.index("  ticketSeite(t, alle) {"):main.index("  ticketSchalten() {")]
    assert "track_focus(this.hv)" in kopf, "die Leiste nimmt den Fokus nicht an"
    assert re.search(r'on_key_down\([^)]*\)?\s*=>', kopf) and '"left"' in kopf and '"right"' in kopf, "Pfeiltasten fehlen in der Leiste"
    assert "verlaufSpringen" in kopf and "Älteres Ticket" in main and "Zur aktuellen Sitzung" in main
    assert '"Zurück"' in kopf and '"Vorwärts"' in kopf
    # befehl() fasst den Teil „ticket“ nicht an: kein Fokus auf die Leiste von sich aus
    befehl = main[main.index("  befehl("):]
    befehl = befehl[:befehl.index("\n  }\n")]
    assert "hv" not in befehl


def test_band_gelb_hinterlegt_1363():  # #1363: Band wie Entwurf A gelb hinterlegt, nicht neutral
    main = quelle("main.js")
    band = main[main.index("  ticketBand(t, z) {"):main.index("  blaettern(schritt, cx) {")]
    assert re.search(r"\.bg\(`\$\{gelb\}[0-9a-fA-F]{2}`\)", band), "Band hat keine gelbe Fläche"
    assert ".bg(t.raised)" not in band, "Band ist noch neutral hinterlegt"
