"""Rechte Spalte folgt dem gewaehlten Projekt (#1210): reine Funktionen ueber node, Quelle gegen verbotene Aufrufe.

Spec: docs/specs/fast/rechte-spalte-projekt-1210.md (AC-1 bis AC-8; Bild hell/dunkel ist Handabnahme).

Schnittstellen:
  openspec-projekte/modell.js  auswahlWechsel(aktuell, projekt) -> {projekt, adressen} | null
      projekt wie aus gliedern(): {name, anzahl, eintraege}; adressen = Adressen der Eintraege art "sitzung".
      Gleicher Name wie aktuell -> null (aufheben), sonst neue Auswahl (ersetzen). Ungueltiges aktuell = keine Auswahl.
  openspec-tickets/modell.js   nachAuswahl(gruppen, auswahl) -> gruppen
      Gruppen ausser "du" behalten nur Karten mit address in auswahl.adressen, leere Gruppen entfallen;
      null oder ungueltige Auswahl -> gruppen unveraendert.
"""
import json
import os
import re
import shutil
import subprocess

import pytest

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJEKTE = ROOT / "core" / "herdr-app" / "openspec-projekte"
TICKETS = ROOT / "core" / "herdr-app" / "openspec-tickets"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
SCHLUESSEL = "openspec.auswahl"


def js(ordner, ausdruck, **e):
    """Wertet `ausdruck` mit `m` = modell.js aus `ordner` aus; Eingaben liegen in `e`."""
    code = (f"import * as m from {json.dumps(str(ordner / 'modell.js'))};"
            "import fs from 'node:fs'; const e = JSON.parse(fs.readFileSync(0, 'utf8'));"
            f"console.log(JSON.stringify((() => {{ {ausdruck} }})() ?? null));")
    lauf = subprocess.run([NODE, "--input-type=module", "-e", code], input=json.dumps(e),
                          capture_output=True, text=True, timeout=30, env=dict(os.environ, TZ="UTC"))
    assert lauf.returncode == 0, lauf.stderr
    return json.loads(lauf.stdout)


@pytest.fixture
def projekte_ordner(tmp_path):
    """modell.js der Leiste braucht lagebild.js daneben (wie beim Einrichten)."""
    ziel = tmp_path / "openspec-projekte"
    ziel.mkdir()
    shutil.copy(PROJEKTE / "modell.js", ziel / "modell.js")
    shutil.copy(TICKETS / "lagebild.js", ziel / "lagebild.js")
    return ziel


def projekt(name, *adressen):
    eintraege = [{"art": "sitzung", "address": a, "pane": None, "rechner": "hier", "titel": a, "status": "idle"}
                 for a in adressen]
    return {"name": name, "anzahl": len(adressen), "eintraege": [{"art": "ohne-epic", "text": "Ohne Epic"}] + eintraege}


def wechsel(ordner, aktuell, p):
    return js(ordner, "return m.auswahlWechsel(e.aktuell, e.p);", aktuell=aktuell, p=p)


# --- AC-1 / AC-2 / AC-3: auswahlWechsel ---------------------------------------------------------

@braucht_node
def test_ac1_klick_waehlt_projekt_mit_allen_adressen(projekte_ordner):
    assert wechsel(projekte_ordner, None, projekt("alpha", "t1", "server/t2")) == \
        {"projekt": "alpha", "adressen": ["t1", "server/t2"]}


@braucht_node
def test_ac2_zweiter_klick_hebt_auf_anderes_projekt_ersetzt(projekte_ordner):
    a = {"projekt": "alpha", "adressen": ["t1"]}
    assert wechsel(projekte_ordner, a, projekt("alpha", "t1")) is None
    assert wechsel(projekte_ordner, a, projekt("beta", "t3")) == {"projekt": "beta", "adressen": ["t3"]}


@braucht_node
def test_projekt_ohne_sitzungen_und_ungueltige_aktuelle_auswahl(projekte_ordner):
    assert wechsel(projekte_ordner, None, projekt("leer")) == {"projekt": "leer", "adressen": []}
    for kaputt in ("alpha", 7, [], {"adressen": ["t1"]}, True):
        assert wechsel(projekte_ordner, kaputt, projekt("alpha", "t1")) == {"projekt": "alpha", "adressen": ["t1"]}


def test_ac3_sitzungsklick_holt_nach_vorn_und_waehlt_ohne_abwaehlen():
    main = (PROJEKTE / "main.js").read_text(encoding="utf-8")
    sitzung = main.split("sitzung(t, e")[1].split("\n  }\n")[0]
    assert "pane.focus" in sitzung and "terminal.peek" in sitzung
    assert re.search(r"setShared\(\s*AUSWAHL\s*,\s*auswahlWechsel\(\s*null\s*,", sitzung), "waehlt, ohne zu toggeln"


# --- AC-4 / AC-5 / AC-6: nachAuswahl ------------------------------------------------------------

def gruppen():
    k = lambda a: {"address": a, "titel": a}  # noqa: E731
    return [{"id": "du", "label": "Du bist dran", "karten": [k("t1"), k("t9")]},
            {"id": "claude", "label": "Claude arbeitet", "karten": [k("t2"), k("t3")]},
            {"id": "wartet", "label": "Wartet, nicht auf dich", "karten": [k("t4")]},
            {"id": "ohne", "label": "Ohne Ticket", "karten": [k("t5"), k("t2b")]}]


def nach(auswahl):
    return js(TICKETS, "return m.nachAuswahl(e.g, e.a);", g=gruppen(), a=auswahl)


def adressen(erg):
    return {g["id"]: [k["address"] for k in g["karten"]] for g in erg}


@braucht_node
def test_ac4_ac5_filtert_ausser_du_und_leere_gruppen_entfallen():
    erg = nach({"projekt": "alpha", "adressen": ["t3", "t5"]})
    assert adressen(erg) == {"du": ["t1", "t9"], "claude": ["t3"], "ohne": ["t5"]}
    assert [g["id"] for g in erg] == ["du", "claude", "ohne"], "Du bist dran bleibt oben"


@braucht_node
def test_ac5_du_bleibt_auch_bei_leerer_auswahl():
    assert adressen(nach({"projekt": "leer", "adressen": []})) == {"du": ["t1", "t9"]}


@braucht_node
def test_ac6_ohne_oder_ungueltige_auswahl_alles():
    alle = adressen(gruppen())
    for kaputt in (None, "alpha", 3, [], {}, {"projekt": "x"}, {"projekt": "x", "adressen": "t3"},
                   {"projekt": 5, "adressen": ["t3"]}):
        assert adressen(nach(kaputt)) == alle, kaputt


# --- AC-6 / AC-7 / AC-8: Mods -------------------------------------------------------------------

def test_ac6_ac7_ticketspalte_liest_wert_im_zeichnen_vor_teile():
    main = (TICKETS / "main.js").read_text(encoding="utf-8")
    render = main.split("render()")[1]
    assert re.search(r'nachAuswahl\([^;]*shared\("openspec\.auswahl"\)', render), "liest im Zeichnen (AC-7)"
    assert render.index("nachAuswahl(") < render.index("teile("), "Epic-Kuerzung wirkt auf das Ergebnis"
    assert not re.search(r"\bsetShared\b", main + (TICKETS / "modell.js").read_text(encoding="utf-8"))


def test_ac8_leiste_schreibt_nur_den_einen_wert_und_markiert():
    main = (PROJEKTE / "main.js").read_text(encoding="utf-8")
    assert f'const AUSWAHL = "{SCHLUESSEL}"' in main
    assert set(re.findall(r"\bsetShared\(\s*([^,\s]+)", main)) == {"AUSWAHL"}
    assert set(re.findall(r"\bshared\(\s*([^)\s]+)", main)) == {"AUSWAHL"}
    assert re.search(r"auswahlWechsel\(\s*shared\(AUSWAHL\)", main), "Kopf-Klick toggelt"
    assert "t.selected" in main.split("projekt(t, p")[1].split("\n  }\n")[0], "gewaehlter Kopf markiert"
    modell = (PROJEKTE / "modell.js").read_text(encoding="utf-8")
    assert not re.search(r"\b(setShared|shared)\b", modell), "modell.js ohne App-Zugriff"
    for quelle in (main, modell, (TICKETS / "main.js").read_text(encoding="utf-8")):
        assert not re.search(r"#[0-9a-fA-F]{6}\b", quelle), "Farben nur aus theme()"


@pytest.mark.parametrize("name", ["openspec-projekte", "openspec-tickets"])
def test_ac8_herdr_app_check_gruen(tmp_path, name):
    if shutil.which("herdr-app") is None:
        pytest.skip("herdr-app fehlt")
    kopie = shutil.copytree(ROOT / "core" / "herdr-app" / name, tmp_path / name)
    if name == "openspec-projekte":
        shutil.copy(TICKETS / "lagebild.js", kopie / "lagebild.js")
    lauf = subprocess.run(["herdr-app", "check", str(kopie)], capture_output=True, text=True, timeout=60)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
