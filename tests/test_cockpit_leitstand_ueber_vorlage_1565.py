"""Cockpit erkennt einen Leitstand auf einem anderen Rechner auch dann, wenn er aus der Vorlage über `sh -c` startete (#1565).

Felder wie bei rennwienix/t58 (Server), erfunden nur der Projektname-Zusatz: argv ["sh","-c","claude --agents …"], App-Meldung "openspec",
Status blocked, leerer Titel. Logik über node.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

CORE = Path(__file__).resolve().parents[1] / "core/herdr-app"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node fehlt")


@pytest.fixture
def js(tmp_path):
    for name, quelle in {"gespraech.js": "openspec-cockpit/gespraech.js", "leitstand.js": "openspec-leitstand/leitstand.js",
                         "projekte.js": "openspec-projekte/modell.js", "lagebild.js": "openspec-tickets/lagebild.js",
                         "modell.js": "openspec-cockpit/modell.js", "backlog.js": "openspec-cockpit/backlog.js",
                         "balken.js": "openspec-cockpit/balken.js", "entscheidungen.js": "openspec-cockpit/entscheidungen.js",
                         "themen.js": "openspec-cockpit/themen.js"}.items():
        shutil.copy(CORE / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as m from './modell.js'; import * as g from './gespraech.js'; import * as p from './projekte.js';\n"
            "import * as th from './themen.js';\nconst d = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True, timeout=30)
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


RECHNER = json.dumps({"Server": {"ssh": "rennwienix", "ordner": {}}})
MASCHINEN = [{"name": None, "layout": "ready"}, {"name": "rennwienix", "layout": "ready"}]
T58 = {"address": "rennwienix/t58", "state": "live", "cwd": "/home/hem/unified-inbox-app", "parent": None, "title": "",
       "argv": ["sh", "-c", "claude --agents '{\"leitstand\":{}}' --model opus"],
       "labels": {"herdr.space": "sp1", "openspec.projekt": "unified-inbox-app", "openspec.rolle": "leitstand", "where": "Leitstand unified-inbox-app / 1"}}
AGENT = {"address": "rennwienix/t58", "app": "openspec", "status": "blocked", "space_name": "Leitstand unified-inbox-app", "pane": None}
LAUF = ("const s = m.sitzungen(d.a, d.t, [], d.r, '/Users/hem', () => null); const l = g.empfaenger(s, d.r, d.m, {}).filter(e => e.sitzung);"
        " const ziel = { projekt: 'unified-inbox-app', repo: null, adresse: 'rennwienix/t58' }; const e = g.empfaengerVon(l, ziel, d.m);")


def test_ac1_ac2_leitstand_ueber_vorlage_ist_empfaenger_und_laeuft(js):
    erg = js(LAUF + " return [l.map(x => x.adresse), e.adresse, g.lage(e).art];", a=[AGENT], t=[T58], r=RECHNER, m=MASCHINEN)
    assert erg == [["rennwienix/t58"], "rennwienix/t58", "rueckfrage"]


def test_ac1_wahl_im_thema_geht_an_ihn(js):
    erg = js(LAUF + " return th.leitstandFuer(l, { ticket: 'unified-inbox-app#5', leitstand: 't58' }, p.gleicheGruppe)?.adresse;",
             a=[AGENT], t=[T58], r=RECHNER, m=MASCHINEN)
    assert erg == "rennwienix/t58"


def test_ac3_auch_ohne_rolle_label_erkennt_die_befehlszeile_claude(js):
    t = {**T58, "labels": {k: v for k, v in T58["labels"].items() if k != "openspec.rolle"}}
    erg = js(LAUF + " return s.map(x => x.address);", a=[AGENT], t=[t], r=RECHNER, m=MASCHINEN)
    assert erg == ["rennwienix/t58"]


def test_fremde_shell_ist_keine_sitzung(js):
    t = {**T58, "labels": {"herdr.space": "sp1"}, "argv": ["sh", "-c", "tail -f /var/log/syslog"]}
    erg = js(LAUF + " return s.map(x => x.address);", a=[{**AGENT, "app": "shell"}], t=[t], r=RECHNER, m=MASCHINEN)
    assert erg == []
