"""Cockpit lädt nach dem Einrichten neu, Übersicht bleibt brauchbar (#1490, Wiederaufnahme).

AC-1: `einrichten` schreibt zuletzt main.js an Ort und Stelle (Hilfsfunktion `neu_laden`), damit die laufende App neu lädt.
AC-2: Projektliste `lw-zeilen` hat eine Mindesthöhe, Themenblock und Auslastung geben Höhe ab und rollen.
AC-3: Kopfzeile „N Epics beauftragt, noch ohne Sitzung“.
AC-4: „Jetzt gerade“ nimmt den Ticket-Titel, nie Arbeitskopie-Namen; Leitstand-Sitzungen zählen nicht.
AC-5: Fußzeile „Es arbeiten:“ ohne feste Höhe, bricht um.
Logik über node, Layout am Quelltext, Einrichten mit Temp-HERDR_APP_HOME und Attrappe für herdr-app; nur erfundene Daten.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

import pytest

from test_herdr_app_cockpit_1229 import braucht_node, heim, sitzung  # noqa: F401
from test_herdr_app_cockpit_1282 import antwort, epic, jsb, teil, BEZAHLEN, GUTSCHEINE, SUCHE, HEUTE  # noqa: F401
from test_herdr_app_cockpit_1334 import leitstand
from test_herdr_app_projekte_1207 import app, skript  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
COCKPIT = ROOT / "core/herdr-app/openspec-cockpit"
sys.path.insert(0, str(ROOT / "scripts"))

GH = antwort([SUCHE, BEZAHLEN, GUTSCHEINE], HEUTE)
LAUF = ("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh), {}, m.beauftragt(d.t));"
        " return m.jetztGerade(b, d.w);")
KOPF = ("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh), {}, m.beauftragt(d.t));"
        " return m.landkartenKopf(b);")


def quelle(name):
    return (COCKPIT / name).read_text(encoding="utf-8")


def kette(text, kennung):
    """Aufrufkette eines Elements: von `.id("<kennung>")` bis zum ersten `.child(`/`.children(`/`.when(` (eigene Eigenschaften)."""
    i = text.index(f'id("{kennung}")')
    start = text.rfind("_flex()", 0, i)
    rest = text[start:]
    ende = min(j for j in (rest.find(".child("), rest.find(".children("), rest.find(".when("), len(rest)) if j > 0)
    return rest[:ende]


SCHRUMPFT = re.compile(r"\.(flex_initial\(\)|flex_auto\(\)|flex_shrink_1\(\)|flex_shrink\(\s*[1-9][0-9.]*\s*\)|flex_1\(\))")


# Läuft im aufgerufenen Skript mit (sitecustomize) und notiert jedes Schreiben und Umbenennen in seiner Reihenfolge.
# Änderungszeiten taugen dafür nicht: schnell nacheinander geschriebene Dateien bekommen oft denselben Zeitstempel.
MITSCHREIBER = """import json, os, sys
_fd = os.open(os.environ["SCHREIBLOG"], os.O_WRONLY | os.O_APPEND | os.O_CREAT)
def _hook(ereignis, a):
    if ereignis == "open" and isinstance(a[0], (str, os.PathLike)) and a[2] & (os.O_WRONLY | os.O_RDWR):
        os.write(_fd, (json.dumps(["schreiben", os.fspath(a[0])]) + "\\n").encode())
    elif ereignis == "os.rename":
        os.write(_fd, (json.dumps(["ersetzen", os.fspath(a[1])]) + "\\n").encode())
sys.addaudithook(_hook)
"""


@pytest.fixture
def schreibfolge(tmp_path, monkeypatch):
    """Funktion: [(Art, Dateiname)] der Schreibvorgänge direkt im Ordner, in der Reihenfolge des Skripts."""
    haken, log = tmp_path / "haken", tmp_path / "schreiblog"
    haken.mkdir()
    (haken / "sitecustomize.py").write_text(MITSCHREIBER, encoding="utf-8")
    monkeypatch.setenv("PYTHONPATH", str(haken))
    monkeypatch.setenv("SCHREIBLOG", str(log))

    def folge(ordner):
        eintraege = [json.loads(z) for z in log.read_text(encoding="utf-8").splitlines()]
        return [(art, Path(p).name) for art, p in eintraege if Path(p).parent == ordner]
    return folge


# --- AC-1: Neuladen nach dem Einrichten ---

class TestAc1NeuLaden:
    def test_neu_laden_schreibt_an_ort_und_stelle(self, tmp_path):
        """AC-1: gleiche inode, gleicher Inhalt, neue Änderungszeit: die App sieht eine Änderung an derselben Datei."""
        import herdr_app_leiste
        assert hasattr(herdr_app_leiste, "neu_laden"), "herdr_app_leiste.neu_laden fehlt"
        datei = tmp_path / "main.js"
        datei.write_bytes(b"export default 1;\n// \xc3\xa4\n")
        alt = time.time() - 3600
        os.utime(datei, (alt, alt))
        vorher = datei.stat()
        herdr_app_leiste.neu_laden(datei)
        nachher = datei.stat()
        assert nachher.st_ino == vorher.st_ino, "Datei wurde ersetzt statt an Ort und Stelle geschrieben"
        assert datei.read_bytes() == b"export default 1;\n// \xc3\xa4\n"
        assert nachher.st_mtime_ns > vorher.st_mtime_ns
        assert [p.name for p in tmp_path.iterdir()] == ["main.js"], "keine Temp-Dateien daneben"

    def test_cockpit_einrichten_schreibt_main_js_zuletzt(self, heim, schreibfolge):
        """AC-1: nach `herdr_app_cockpit.py einrichten` ist main.js die zuletzt geschriebene Datei des Mod-Ordners."""
        ordner, bisher = heim.ordner / "mods/openspec-cockpit", 0
        for _ in range(2):  # auch beim Update (zweites Einrichten)
            r = heim("einrichten")
            assert r.returncode == 0, r.stderr
            folge = schreibfolge(ordner)[bisher:]  # nur dieser Durchgang
            bisher += len(folge)
            assert {n for _, n in folge} == {p.name for p in ordner.iterdir() if p.is_file()}, folge  # jede Datei beobachtet
            assert folge[-1] == ("schreiben", "main.js"), folge  # zuletzt und an Ort und Stelle, nicht ersetzt
            assert (ordner / "main.js").read_bytes() == (COCKPIT / "main.js").read_bytes()

    def test_projekte_einrichten_schreibt_main_js_zuletzt(self, app, schreibfolge):
        """AC-1: ebenso `herdr_app_projekte.py einrichten` für den Mod openspec-projekte."""
        lauf = skript("einrichten")
        assert lauf.returncode == 0, lauf.stdout + lauf.stderr
        ordner = app / "mods/openspec-projekte"
        folge = schreibfolge(ordner)
        assert {n for _, n in folge} == {p.name for p in ordner.iterdir() if p.is_file()}, folge  # jede Datei beobachtet
        assert folge[-1] == ("schreiben", "main.js"), folge  # zuletzt und an Ort und Stelle, nicht ersetzt
        assert (ordner / "main.js").read_bytes() == (ROOT / "core/herdr-app/openspec-projekte/main.js").read_bytes()


# --- AC-2: Mindesthöhe der Projektliste ---

class TestAc2Layout:
    def test_projektliste_hat_mindesthoehe_180(self):
        k = kette(quelle("leiste.js"), "lw-zeilen")
        assert "min_h(180)" in k, k
        assert "min_h(0)" not in k, k
        assert "overflow_y_scroll" in k, k  # rollt weiter in sich

    def test_themenblock_gibt_hoehe_ab_und_rollt(self):
        k = kette(quelle("main.js"), "lw-themen")
        assert "flex_none()" not in k, k
        assert SCHRUMPFT.search(k), k
        assert "min_h(0)" in k and "max_h(440)" in k and "overflow_y_scroll()" in k, k

    def test_auslastung_gibt_hoehe_ab_und_rollt(self):
        k = kette(quelle("main.js"), "lw-ra")
        assert "flex_none()" not in k, k
        assert SCHRUMPFT.search(k), k
        assert "min_h(0)" in k and "overflow_y_scroll" in k, k


# --- AC-3: Kopfzeile ---

@braucht_node
class TestAc3Kopf:
    def kopf(self, jsb, t, s=None):
        s = [dict(sitzung("t2", status="working", seit=12, ticket="118"), schritt="Bau")] if s is None else s
        return jsb(KOPF, s=s, gh=GH, t=t)["auftrag"]

    def test_ohne_sitzung(self, jsb):
        assert self.kopf(jsb, [leitstand("10")]) == "1 Epic beauftragt, noch ohne Sitzung"
        assert self.kopf(jsb, [leitstand("10"), leitstand("20", adresse="t3")], s=[]) == "2 Epics beauftragt, noch ohne Sitzung"

    def test_mit_sitzung_unveraendert(self, jsb):
        assert self.kopf(jsb, [leitstand("20")]) == "1 Epic beauftragt, daran wird gearbeitet"
        assert self.kopf(jsb, [leitstand("20"), leitstand("10", adresse="t3")]) == "2 Epics beauftragt, an 1 wird gearbeitet"

    def test_alter_satz_kommt_nicht_mehr_vor(self):
        assert "an keinem wird gearbeitet" not in quelle("modell.js")


# --- AC-4: Jetzt gerade ---

def arbeit(adresse, ticket, name, schritt="Bau", rechner="iMac", **labels):
    s = dict(sitzung(adresse, status="working", seit=4, ticket=ticket, **labels), schritt=schritt, rechner=rechner)
    return dict(s, titel=name, name=name)


@braucht_node
class TestAc4Jetzt:
    def lauf(self, jsb, s, wahl=None):
        return jsb(LAUF, s=s, gh=GH, t=[leitstand("20")], w=wahl or {})

    def titel(self, j):
        return {x["address"]: x["titel"] for x in j["laeuft"]}

    def test_ticket_titel_statt_sitzungsname(self, jsb):
        j = self.lauf(jsb, [arbeit("t1", "118", "Grüne Ampe"), arbeit("t2", "132", "drifting-questing-bumblebee")])
        assert self.titel(j) == {"t1": "Teil 118", "t2": "Teil 132"}

    def test_arbeitskopie_name_ohne_bekannten_titel(self, jsb):
        s = [arbeit("t3", "3936", "feat-1491-go-abschaffen", schritt="Gegenprüfung"), arbeit("t4", "", "drifting-questing-bumblebee"),
             arbeit("t5", "", "wild_serv-2")]
        j = self.lauf(jsb, s)
        assert self.titel(j) == {"t3": "#3936", "t4": "einer Sitzung", "t5": "einer Sitzung"}
        lauf = next(x for x in j["laeuft"] if x["address"] == "t3")
        assert jsb("return m.sitzungSatz(d.x);", x=lauf) == "Lässt „#3936“ gegenprüfen"

    def test_normaler_name_ohne_titel_bleibt(self, jsb):
        s = [arbeit("t6", "3937", "Grüne Ampel bauen"), arbeit("t7", "", "Einkauf"), arbeit("t8", "", "Neu-Bau")]
        assert self.titel(self.lauf(jsb, s)) == {"t6": "Grüne Ampel bauen", "t7": "Einkauf", "t8": "Neu-Bau"}

    def test_leitstand_zaehlt_nicht(self, jsb):
        s = [arbeit("t1", "118", "Bezahlen bauen"), arbeit("t9", "20", "Leitstand", rechner="MacBook Pro", rolle="leitstand"),
             arbeit("t10", "", "leitstand-shop", rechner="MacBook Pro", rolle="leitstand")]
        j = self.lauf(jsb, s)
        assert [x["address"] for x in j["laeuft"]] == ["t1"]
        assert j["rechner"] == [{"name": "iMac", "n": 1}]  # „Es arbeiten:“ ohne Leitstand
        for wahl in ({"projekt": "shop"}, {"projekt": "shop", "epic": "20"}):
            assert [x["address"] for x in self.lauf(jsb, s, wahl)["laeuft"]] == ["t1"], wahl


# --- AC-5: Fußzeile „Es arbeiten:“ ---

def test_ac5_fusszeile_bricht_um():
    text = quelle("leiste.js")
    i = text.index('"Es arbeiten:"')
    start = text.rfind("h_flex()", 0, i)
    k = text[start:i]
    assert "h(34)" not in k and not re.search(r"\.h\(\d", k), k
    assert "flex_wrap()" in k and "py(6)" in k, k
