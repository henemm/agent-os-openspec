"""#1244: Leiste „Projekte“ ordnet Sitzungen außerhalb bekannter Ordner über ihr GitHub-Ziel zu (repoVon als 6. Argument)."""
import json, os, shutil, subprocess, tempfile
from pathlib import Path
import pytest
from test_herdr_app_projekte_1207 import MOD, LAGEBILD_JS, NODE, HOME, JETZT, sitzung, braucht_node


def lauf(sitzungen, repo):
    with tempfile.TemporaryDirectory() as tmp:
        o = Path(tmp)
        shutil.copy(MOD / "modell.js", o / "modell.js")
        shutil.copy(LAGEBILD_JS, o / "lagebild.js")
        (o / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import { gliedern } from './modell.js';\n"
            "const e = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
            "const r = (v, c) => e.repo[c] ?? null;\n"
            "console.log(JSON.stringify(gliedern(e.s, null, null, e.home, e.jetzt, r)));\n", encoding="utf-8")
        p = subprocess.run([NODE, str(o / "lauf.mjs")], input=json.dumps({"s": sitzungen, "repo": repo, "home": HOME, "jetzt": JETZT}),
                           capture_output=True, text=True, timeout=30, env=dict(os.environ, TZ="UTC"))
    assert p.returncode == 0, p.stderr
    return {x["name"]: x["anzahl"] for x in json.loads(p.stdout)}


@braucht_node
def test_unbekannter_ordner_wird_ueber_github_ziel_zugeordnet():
    s = sitzung("ha/t1", cwd="/opt/homeassistant")
    assert lauf([s], {"/opt/homeassistant": "home-assistant-config"}) == {"home-assistant-config": 1}


@braucht_node
def test_ohne_ziel_bleibt_ohne_projekt_und_ordnername_geht_vor():
    a, b = sitzung("x/t1", cwd="/opt/x"), sitzung("x/t2", cwd=HOME + "/Developer/foo")
    assert lauf([a, b], {"/opt/x": None, HOME + "/Developer/foo": "anderer"}) == {"foo": 1, "Ohne Projekt": 1}
