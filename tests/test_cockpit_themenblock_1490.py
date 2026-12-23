"""Themenblock verdrängt die Projektliste (#1490), AC-1 bis AC-4.

Spec: docs/specs/fast/cockpit-themenblock-1490.md
Nur erfundene Daten; Ablage, `gh` und `hc` wie in test_leitstand_themen_1379.py.
"""

import json
import re
from datetime import timedelta
from pathlib import Path

import pytest

from test_herdr_app_uebersicht_1380 import (  # noqa: F401
    JETZT_DT, TICKET, braucht_node, datei, entschieden as _entschieden, js, zeilen,
)
from test_leitstand_themen_1379 import (  # noqa: F401
    BEET, abgelegt, ablage, frage_beet, hnu, lies, wf,
)

REPO = Path(__file__).resolve().parent.parent
MAIN_JS = REPO / "core" / "herdr-app" / "openspec-cockpit" / "main.js"


def von(wer, **kw):
    return {**_entschieden(**kw), "entschieden_von": wer}


def test_ac1_themenblock_ist_schlichter_scrollbereich():
    quelltext = MAIN_JS.read_text(encoding="utf-8")
    zeile = next(z for z in quelltext.splitlines() if 'id("lw-themen")' in z)
    assert "max_h(440)" in zeile
    assert "overflow_y_scroll()" in zeile
    assert "overflow_y_scrollbar" not in zeile


class TestAc2Schliessen:
    def test_ohne_von_ist_po(self, ablage):
        abgelegt(ablage, frage_beet())
        assert ablage.schliessen("Der Beetplan wird per Link geteilt.").returncode == 0
        assert ablage.thema(BEET)["entschieden_von"] == "PO"

    def test_von_po_ist_po(self, ablage):
        abgelegt(ablage, frage_beet())
        r = ablage.befehl("schliessen", "--ticket", TICKET, "--thema", BEET,
                          "--satz", "Der Beetplan wird per Link geteilt.", "--von", "po")
        assert r.returncode == 0, r.stderr
        assert ablage.thema(BEET)["entschieden_von"] == "PO"

    def test_von_leitstand(self, ablage):
        abgelegt(ablage, frage_beet())
        r = ablage.befehl("schliessen", "--ticket", TICKET, "--thema", BEET,
                          "--satz", "Der Beetplan wird per Link geteilt.", "--von", "leitstand")
        assert r.returncode == 0, r.stderr
        assert ablage.thema(BEET)["entschieden_von"] == "Leitstand"

    def test_anderer_wert_ist_fehler_ohne_wirkung(self, ablage):
        abgelegt(ablage, frage_beet())
        r = ablage.befehl("schliessen", "--ticket", TICKET, "--thema", BEET,
                          "--satz", "Der Beetplan wird per Link geteilt.", "--von", "chef")
        assert r.returncode != 0
        assert ablage.thema(BEET)["zustand"] == "offen"
        assert not ablage.gh_aufrufe()


@braucht_node
class TestAc3Uebersicht:
    def test_nur_leitstand_und_24_stunden(self, js):
        roh = {"imac": [
            datei("beispiel-812-a-000000", von("Leitstand", thema="A", vor=timedelta(hours=2))),
            datei("beispiel-812-b-000000", von("PO", thema="B", vor=timedelta(hours=2))),
            datei("beispiel-812-c-000000", _entschieden(thema="C", vor=timedelta(hours=2))),
            datei("beispiel-812-d-000000", von("Leitstand", thema="D", vor=timedelta(hours=25))),
        ]}
        assert [x["thema"] for x in zeilen(js, roh)["entschieden"]] == ["A"]

    def test_hoechstens_fuenf_neueste_zuerst(self, js):
        roh = {"imac": [datei(f"beispiel-812-t{n}-000000", von("Leitstand", thema=f"T{n}", vor=timedelta(hours=n)))
                        for n in range(7, 0, -1)]}
        assert [x["thema"] for x in zeilen(js, roh)["entschieden"]] == ["T1", "T2", "T3", "T4", "T5"]


def test_ac4_anleitung_nennt_von_leitstand():
    for pfad in ("core/agents/leitstand.md", ".claude/agents/leitstand.md"):
        t = (REPO / pfad).read_text(encoding="utf-8")
        assert "--von leitstand" in t, pfad
    b = (REPO / "docs" / "bedienung.md").read_text(encoding="utf-8")
    assert "letzten 24 Stunden" in b and "nur Entscheidungen des Leitstands" in b
