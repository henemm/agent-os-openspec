"""Cockpit schickt die Wahl eines Themas nie an einen Leitstand eines fremden Projekts (#1561), AC-1 bis AC-4.

Nur erfundene Daten. `leitstandFuer` (themen.js) wird mit Node ausgeführt; `gleich` ist hier der einfache Repo-Vergleich.
"""
import pytest

from test_herdr_app_uebersicht_1380 import MAIN, braucht_node, datei, js, offen, zeilen  # noqa: F401

GLEICH = "const gleich = (a, b) => a.repo === b.repo;"


def e(adresse, repo, projekt=None):
    return {"adresse": adresse, "repo": repo, "projekt": projekt or repo.split("/")[-1]}


def wahl(js, hier, ticket, leitstand=""):
    adr = js(f"{GLEICH} return th.leitstandFuer(d.hier, {{ ticket: d.ticket, leitstand: d.l }}, gleich)?.adresse ?? null;",
             hier=hier, ticket=ticket, l=leitstand)
    return adr


@braucht_node
class TestLeitstandFuer:
    def test_ac1_projekt_b_auch_wenn_a_zuerst_steht(self, js):
        hier = [e("t1a", "henemm/aaa"), e("t2b", "henemm/bbb")]
        assert wahl(js, hier, "bbb#5") == "t2b"
        assert wahl(js, hier, "bbb#5", "t2b") == "t2b"

    def test_ac2_neu_gestartet_neue_adresse(self, js):
        hier = [e("t1a", "henemm/aaa"), e("t9z", "henemm/bbb")]
        assert wahl(js, hier, "bbb#5", "t2b") == "t9z"

    def test_ac3_kein_leitstand_des_projekts_nichts_wird_gesendet(self, js):
        assert wahl(js, [e("t1a", "henemm/aaa")], "bbb#5") is None
        assert wahl(js, [e("t1a", "henemm/aaa")], "bbb#5", "t1a") is None  # lebende Adresse, aber fremdes Projekt

    def test_ac4_echter_fall_buha(self, js):
        hier = [e("t15h", "henemm/agent-os-openspec"), e("t17h", "henemm/buha")]
        assert wahl(js, hier, "buha#5", "t17h") == "t17h"
        assert wahl(js, [e("t15h", "henemm/agent-os-openspec"), {"adresse": "t18x", "repo": None, "projekt": "buha"}], "buha#5", "t17h") == "t18x"

    def test_abgelegter_leitstand_kommt_in_die_zeile(self, js):
        r = zeilen(js, {"imac": [datei("beispiel-812-x-aaaaaa", {**offen(), "leitstand": "t17h"})]})
        assert r["offen"][0]["leitstand"] == "t17h"


def test_main_nutzt_leitstandFuer_ohne_rueckgriff_auf_irgendeinen():
    q = MAIN.read_text(encoding="utf-8")
    assert "leitstandFuer(" in q and "?? hier[0]" not in q
