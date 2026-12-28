"""Verlauf (#1310), seit #1707 für die gezeigten Sitzungen in „Klassisch“. Logik über node; erfundene Daten.

Festgelegte Schnittstelle in issue.js (rein, ohne Zugriff auf die App, Zustand wird nie verändert, sondern neu geliefert):
- verlaufNeu() -> { liste: [], pos: -1 }
- verlaufErfassen(v, eintrag) -> v'; eintrag { key, repos, nr, projekt }. Hängt nur an, wenn der Schlüssel vom Eintrag an `pos` abweicht;
  steht `pos` nicht am Ende, fällt der Teil dahinter weg; höchstens 50 Einträge (die ältesten fallen zuerst heraus);
  Einträge ohne Schlüssel (kein Ticket) werden nicht erfasst. `pos` zeigt danach auf den neuen letzten Eintrag.
verlaufZiel prüft tests/test_herdr_app_sitzungsverlauf_1707.py.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

CORE = Path(__file__).resolve().parents[1] / "core/herdr-app/openspec-cockpit"
NODE = shutil.which("node")
DATEIEN = {"issue.js": "openspec-cockpit/issue.js", "modell.js": "openspec-cockpit/modell.js", "backlog.js": "openspec-cockpit/backlog.js",
           "balken.js": "openspec-cockpit/balken.js", "entscheidungen.js": "openspec-cockpit/entscheidungen.js",
           "projekte.js": "openspec-projekte/modell.js", "leitstand.js": "openspec-leitstand/leitstand.js"}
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
def test_doppelte_und_leere(js):  # AC-2
    erg = js("""const v = fuell(i.verlaufNeu(), 1, 1, 2, 2, 2);
      const ohne = i.verlaufErfassen(v, null), leer = i.verlaufErfassen(v, { key: '', repos: [], nr: '' }), kein = i.verlaufErfassen(v, { repos: [] });
      return [v.liste.map(x => x.nr), ohne.liste.length, leer.liste.length, kein.liste.length, i.verlaufNeu()];""")
    assert erg == [["1", "2"], 2, 2, 2, {"liste": [], "pos": -1}]


@braucht_node
def test_abschneiden_und_grenze(js):  # AC-6
    erg = js("""const v = { ...fuell(i.verlaufNeu(), 1, 2, 3, 4), pos: 1 }, w = i.verlaufErfassen(v, e(9));
      let g = i.verlaufNeu(); for (let n = 1; n <= 60; n++) g = i.verlaufErfassen(g, e(n));
      return [w.liste.map(x => x.nr), w.pos, v.liste.length, g.liste.length, g.liste[0].nr, g.liste[49].nr, g.pos];""")
    assert erg == [["1", "2", "9"], 2, 4, 50, "11", "60", 49]


# Seit #1707 blättert die Kopfzeile durch Sitzungen; Pfeile, Pfeiltasten und Band der Leiste sind weg.
# Das Verhalten prüft tests/test_herdr_app_sitzungsverlauf_1707.py (AC-7).
def test_leiste_ohne_eigene_tastatur_und_band():
    main = (CORE / "main.js").read_text(encoding="utf-8")
    for rest in ("this.hv", "ticketBand", "blaettern(", "lw-t-zurueck", "lw-t-vor", "Älteres Ticket", "Zur aktuellen Sitzung"):
        assert rest not in main, rest
