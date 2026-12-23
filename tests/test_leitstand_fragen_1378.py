"""Fragen der Arbeitssitzungen gehen an den Leitstand (#1378), AC-1 bis AC-8, AC-10, AC-11.

Spec: docs/specs/fast/leitstand-fragen-1378.md (AC-9 ist ein echter Lauf, nicht hier).

Nur erfundene Daten, eigenes HOME im Temp-Ordner: kein echtes Terminal, kein echtes `hc`,
kein Netz und nie das echte ~/.openspec.
"""

import json
import stat
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
HOOKS = REPO / "core" / "hooks"
for _p in (HOOKS, TESTS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import leitstand_warten as lw  # noqa: E402
import workflow  # noqa: E402
from test_entscheidungskarte_1297 import ablegen, voll  # noqa: E402,F401
from test_herdr_app_cockpit_1229 import JETZT, MIN, STAPEL, braucht_node, js, sitzung  # noqa: E402,F401
from test_herdr_needs_you_1176 import _send, _stop, hnu  # noqa: E402,F401
from test_herdr_needs_you_1205 import SPEC_LINE, SPEC_WAIT, _msgs, wf  # noqa: E402,F401
from test_leitstand_warten_1209 import welt  # noqa: E402,F401

LANG = "\n\n".join([
    "Ich habe drei Entwürfe gebaut. " + "Erklärung mit vielen Einzelheiten. " * 40,
    "```python\ndef beispiel():\n    return '❗ Du: steht im Code'\n```",
    "![Entwurf A](/Users/beispiel/bilder/a.png)\n![Entwurf B](/Users/beispiel/bilder/b.png)",
    "![Entwurf C](/Users/beispiel/bilder/c.png)\n![Heute](https://example.org/heute.png)",
    "Weiter geht es mit #77 und danach #12.",
    "❗ Du: Welcher Entwurf soll es werden — A, B oder C",
])


@pytest.fixture
def titel(monkeypatch):
    """Zwischengespeicherte Ticket-Titel ohne Netz (statt .claude/issue_titles.json)."""
    cache = {"77": "Gutscheine im Sale", "1205": "PO-Warten melden"}
    monkeypatch.setattr(workflow, "cached_issue_title", lambda n: cache.get(str(n)))
    return cache


def antwortdatei(hnu, term="t9"):  # noqa: F811
    return hnu.home / ".openspec" / "antworten" / f"{term}.json"


def gelesen(hnu):  # noqa: F811
    return json.loads(antwortdatei(hnu).read_text(encoding="utf-8"))


# --- AC-1, AC-10: ganze Antwort mit Ticket und Thema ---------------------------------------

class TestAntwortAblegen:
    def test_fusszeile_legt_ganze_antwort_mit_ticket_und_thema_ab(self, hnu, wf, titel):  # noqa: F811
        _stop(hnu, LANG)
        d = gelesen(hnu)
        assert d["antwort"] == LANG  # AC-10: zeichengleich, Codeblock und vier Bildverweise
        assert (d["ticket"], d["thema"]) == ("77", "Gutscheine im Sale")  # erstes #N, Titel aus dem Cache

    def test_nur_eigener_benutzer_liest(self, hnu, wf, titel):  # noqa: F811
        _stop(hnu, LANG)
        datei = antwortdatei(hnu)
        assert stat.S_IMODE(datei.stat().st_mode) == 0o600
        assert stat.S_IMODE(datei.parent.stat().st_mode) == 0o700

    def test_workflow_wartet_ohne_fusszeile_legt_trotzdem_ab(self, hnu, wf, titel):  # noqa: F811
        wf.data = dict(SPEC_WAIT)
        text = "Die Spec steht unter docs/specs/fast/demo-1205.md, siehe auch #77."
        _stop(hnu, text)
        d = gelesen(hnu)
        assert (d["antwort"], d["ticket"], d["thema"]) == (text, "1205", "PO-Warten melden")  # Ticket aus dem Workflow

    def test_thema_ersatzweise_workflow_name(self, hnu, wf, titel):  # noqa: F811
        wf.data = dict(SPEC_WAIT, name="demo-4711")
        _stop(hnu, "Spec steht.")
        assert (gelesen(hnu)["ticket"], gelesen(hnu)["thema"]) == ("4711", "demo-4711")

    def test_ohne_ticket_und_thema_bleiben_felder_leer(self, hnu, wf, titel):  # noqa: F811
        _stop(hnu, "Fertig gebaut.\n\n❗ Du: Soll ich weitermachen")
        d = gelesen(hnu)
        assert (d["ticket"], d["thema"]) == ("", "")

    def test_statusmeldung_bleibt_kurztext_und_fusszeile_geht_vor(self, hnu, wf, titel):  # noqa: F811
        wf.data = dict(SPEC_WAIT)
        _stop(hnu, "Spec steht.\n\n❗ Du: approved — anders formuliert")
        hnu.states[:] = ["done"]
        assert _send(hnu, hnu.started[0]) is True
        assert _msgs(hnu.dev) == [("blocked", "approved — anders formuliert")]

    def test_standardsatz_ohne_fusszeile(self, hnu, wf, titel):  # noqa: F811
        wf.data = dict(SPEC_WAIT)
        _stop(hnu, "Spec steht.")
        hnu.states[:] = ["done"]
        assert _send(hnu, hnu.started[0]) is True
        assert _msgs(hnu.dev) == [("blocked", SPEC_LINE)]

    def test_lange_fusszeile_bleibt_gekuerzt(self, hnu, wf, titel):  # noqa: F811
        _stop(hnu, "❗ Du: " + "sehr lange Frage " * 20)
        hnu.states[:] = ["done"]
        assert _send(hnu, hnu.started[0]) is True
        [(_, kurz)] = _msgs(hnu.dev)
        assert len(kurz) <= hnu.MAX_TEXT and kurz.endswith("…")
        assert gelesen(hnu)["antwort"] == "❗ Du: " + "sehr lange Frage " * 20

    def test_fail_open_ohne_ablage_wird_trotzdem_gemeldet(self, hnu, wf, titel):  # noqa: F811
        (hnu.home / ".openspec").mkdir()
        (hnu.home / ".openspec" / "antworten").write_text("kein Ordner")
        _stop(hnu, LANG)
        assert len(hnu.started) == 1


# --- AC-11: Datei weg bei neuer Eingabe, Ende, Anhalten ohne Warten ----------------------------

class TestAntwortWeg:
    @pytest.mark.parametrize("ereignis", [
        {"hook_event_name": "UserPromptSubmit", "prompt": "weiter"},
        {"hook_event_name": "SessionEnd", "reason": "clear"},
        {"hook_event_name": "Stop", "last_assistant_message": "✅ Erledigt: alles gebaut"},
    ])
    def test_datei_ist_weg(self, hnu, wf, titel, ereignis):  # noqa: F811
        _stop(hnu, LANG)
        assert antwortdatei(hnu).exists()
        hnu.handle(ereignis)
        assert not antwortdatei(hnu).exists()


# --- AC-7: Weckmeldung nennt Rechner und Pfad der Antwortdatei ------------------------------------

def test_weckmeldung_nennt_rechner_und_antwortdatei():
    stand, zeilen = lw.abgleich({}, {"mbp": {"t9": {"name": "Sitzung", "wartet": 5, "grund": "Welcher Entwurf?",
                                                    "antwort": "~/.openspec/antworten/t9.json"}}})
    assert len(zeilen) == 1
    assert "Welcher Entwurf?" in zeilen[0] and "mbp" in zeilen[0] and "~/.openspec/antworten/t9.json" in zeilen[0]


def test_weckmeldung_ohne_antwortdatei_unveraendert():
    _, zeilen = lw.abgleich({}, {"": {"t5": {"name": "Sitzung", "wartet": 5, "grund": "Frage"}}})
    assert zeilen == ["- t5: Sitzung: Frage"]


def test_eigener_rechner_nennt_vorhandene_antwortdatei(welt):  # noqa: F811
    ordner = welt.home / ".openspec" / "antworten"
    ordner.mkdir(parents=True)
    (ordner / "t5.json").write_text("{}")
    welt.setze("lokal", "t5", "blocked", "Welcher Entwurf?")
    code, _, err = welt.ende()
    assert code == 2 and "Welcher Entwurf?" in err and "~/.openspec/antworten/t5.json" in err


def test_eigener_rechner_ohne_antwortdatei_nennt_keine(welt):  # noqa: F811
    welt.setze("lokal", "t5", "blocked", "Frage")
    code, _, err = welt.ende()
    assert code == 2 and "antworten" not in err


# --- Gegenprüfung F002: Projekt wie im Cockpit (Label, sonst Haupt-Repo-Ordner) --------------------

def test_f002_leitstand_im_fremd_benannten_worktree_mit_projektlabel(welt):  # noqa: F811
    wt = welt.projekt.parent / "anders" / ".claude" / "worktrees" / "issue-1310-verlauf"
    welt.setze("lokal", "t1", labels={"openspec.rolle": "leitstand", "openspec.projekt": "Mein-Projekt"}, cwd=wt)
    welt.setze("lokal", "t5", "blocked", "Frage aus dem Projekt")
    code, _, err = welt.ende()
    assert code == 2 and "Frage aus dem Projekt" in err


def test_f002_leitstand_im_worktree_ohne_label_nimmt_haupt_repo(welt):  # noqa: F811
    wt = welt.projekt / ".claude" / "worktrees" / "issue-1310-verlauf"
    welt.setze("lokal", "t1", labels={"openspec.rolle": "leitstand"}, cwd=wt)
    welt.setze("lokal", "t5", "blocked", "Frage aus dem Projekt")
    code, _, err = welt.ende()
    assert code == 2 and "Frage aus dem Projekt" in err


def test_f002_sitzung_mit_fremdem_projektlabel_wird_nicht_gemeldet(welt):  # noqa: F811
    welt.setze("lokal", "t5", "blocked", "Fremde Frage", labels={"openspec.projekt": "kasse"})
    p = welt.start()
    welt.still(p)


def test_f008_projektlabel_weicht_vom_ordner_ab(welt):  # noqa: F811  Ordner mein_projekt, Repo fotokalender-2027
    welt.setze("lokal", "t1", labels={"openspec.rolle": "leitstand", "openspec.projekt": "fotokalender-2027"})
    welt.setze("lokal", "t5", "blocked", "Frage aus dem Ordner")
    code, _, err = welt.ende()
    assert code == 2 and "Frage aus dem Ordner" in err


def test_f011_sitzung_mit_passendem_label_in_fremdem_ordner(welt):  # noqa: F811  Label aus `hc ls`, kein SSH mehr
    welt.setze("lokal", "t1", labels={"openspec.rolle": "leitstand", "openspec.projekt": "fotokalender-2027"})
    welt.setze("lokal", "t6", "blocked", "Frage aus fremdem Ordner", cwd="/x/irgendwo",
               labels={"openspec.projekt": "Fotokalender-2027"})
    welt.terminals["lokal"]["t6"]["labels"] = {"openspec.projekt": "Fotokalender-2027"}
    welt._ls("lokal")
    code, _, err = welt.ende()
    assert code == 2 and "Frage aus fremdem Ordner" in err


@pytest.mark.parametrize("labels, cwd, projekt", [
    ({"openspec.projekt": "Agent-OS-OpenSpec"}, "/x/y/.claude/worktrees/issue-1310-verlauf", "agent_os_openspec"),
    ({}, "/Users/b/Developer/agent-os-openspec/.claude/worktrees/issue-1310-verlauf", "agent_os_openspec"),
    ({}, "/Users/b/Developer/shop", "shop"),
])
def test_f002_projekt_von(labels, cwd, projekt):
    assert lw.projekt_von(labels, cwd) == projekt


# --- Gegenprüfung F007: scheitert das Schreiben, bleibt keine alte Datei -----------------------------

@pytest.fixture
def signal(hnu, monkeypatch):  # noqa: F811
    """Aufrufe `hc label <t> openspec.nurpo=<wert>` des Hooks, ohne echtes hc."""
    aufrufe = []
    monkeypatch.setattr(hnu, "_label", lambda binary, term, wert: aufrufe.append((term, wert)))
    return aufrufe


LANGE_ZEILE = "❗ Du: Welcher der drei Entwürfe soll es werden, mit allen Folgen für Startseite, Kalender, Versand und Druck"


class TestSignalNurPO:  # F009: der Hook kennt die ungekürzte Zeile
    def test_lange_zeile_ohne_override_setzt_kein_signal(self, hnu, wf, titel, signal):  # noqa: F811
        _stop(hnu, LANGE_ZEILE + " samt allen Einzelheiten?")
        assert len(LANGE_ZEILE) > hnu.MAX_TEXT and signal == [] and len(hnu.started) == 1

    def test_lange_zeile_mit_override_am_ende_setzt_signal(self, hnu, wf, titel, signal):  # noqa: F811
        _stop(hnu, LANGE_ZEILE + ", sonst tippe override")
        assert signal == [("t9", "1")]
        hnu.states[:] = ["done"]
        assert _send(hnu, hnu.started[0]) is True
        [(_, kurz)] = _msgs(hnu.dev)
        assert len(kurz) <= hnu.MAX_TEXT and "override" not in kurz  # Statusmeldung unverändert gekürzt

    @pytest.mark.parametrize("ereignis", [
        {"hook_event_name": "UserPromptSubmit", "prompt": "weiter"},
        {"hook_event_name": "SessionEnd", "reason": "clear"},
        {"hook_event_name": "Stop", "last_assistant_message": "✅ Erledigt: fertig"},
    ])
    def test_signal_weg_nach_neuer_eingabe_ende_oder_ohne_warten(self, hnu, wf, titel, signal, ereignis):  # noqa: F811
        _stop(hnu, LANGE_ZEILE + ", sonst tippe override")
        hnu.handle(ereignis)
        assert signal == [("t9", "1"), ("t9", "")]

    def test_ohne_signal_kein_raeumen(self, hnu, wf, titel, signal):  # noqa: F811
        _stop(hnu, LANGE_ZEILE)
        hnu.handle({"hook_event_name": "UserPromptSubmit", "prompt": "weiter"})
        assert signal == []

    def test_fail_open_wenn_hc_fehlt(self, hnu, wf, titel):  # noqa: F811
        _stop(hnu, LANGE_ZEILE + ", sonst tippe override")  # /stub/hc gibt es nicht
        assert len(hnu.started) == 1


def test_f007_unschreibbare_antwort_raeumt_alte_datei_und_tmp(hnu, wf, titel):  # noqa: F811
    _stop(hnu, LANG)
    _stop(hnu, "Kaputt \ud800 Zeichen.\n\n❗ Du: Weiter")
    ordner = antwortdatei(hnu).parent
    assert not list(ordner.glob("*.tmp"))
    assert not antwortdatei(hnu).exists() or gelesen(hnu)["antwort"] != LANG
    assert len(hnu.started) == 2  # Statusmeldung trotzdem


def test_anderer_rechner_nennt_pfad_dort(welt):  # noqa: F811
    welt.rechner("mbp")
    welt.setze("mbp", "t9", "blocked", "Frage vom MacBook")
    code, _, err = welt.ende()
    assert code == 2 and "mbp" in err and "~/.openspec/antworten/t9.json" in err


# --- AC-2, AC-3, AC-4, AC-8: Cockpit-Stapel ------------------------------------------------------

FRAGE = {"app": "claude-code", "kind": "question", "msg": "answer: Sollen Gutscheine gelten? (Ja / Nein)"}
ERLAUBNIS = {"app": "claude-code", "kind": "permission", "msg": "approve Bash: rm -r build"}


def leitstand(projekt="shop", adresse="t0"):
    return sitzung(adresse=adresse, status="working", projekt=projekt, ticket="", rolle="leitstand")


def openspec(wort, adresse="t1", seit=3, projekt="shop"):
    return sitzung(adresse=adresse, seit=seit, projekt=projekt, report={"app": "openspec", "kind": "question", "msg": wort})


@braucht_node
class TestStapel:
    @pytest.mark.parametrize("s", [
        sitzung(report=FRAGE), sitzung(report=ERLAUBNIS), openspec("approved — Spec freigeben"),
        openspec("go — Ergebnis freigeben"), openspec("/50-implement — nächster Schritt"),
    ])
    def test_mit_leitstand_keine_karte_in_den_ersten_15_minuten(self, js, s):  # noqa: F811  AC-2
        assert js(STAPEL, s=[leitstand(), s]) == []

    @pytest.mark.parametrize("wort", ["override — am Prüfschritt vorbei", "Test möglich — Gerät bereit"])
    def test_nur_po_woerter_bleiben_beim_po(self, js, wort):  # noqa: F811  AC-3
        assert len(js(STAPEL, s=[leitstand(), openspec(wort)])) == 1

    def test_ohne_leitstand_bleibt_die_karte(self, js):  # noqa: F811  AC-4
        assert len(js(STAPEL, s=[sitzung(report=FRAGE)])) == 1

    def test_leitstand_anderes_projekts_blendet_nichts_aus(self, js):  # noqa: F811  AC-4
        assert len(js(STAPEL, s=[leitstand(projekt="kasse"), sitzung(report=FRAGE)])) == 1

    def test_karte_des_leitstands_selbst_bleibt(self, js):  # noqa: F811  AC-4
        selbst = sitzung(adresse="t0", report=FRAGE, rolle="leitstand")
        assert len(js(STAPEL, s=[selbst])) == 1

    def test_abgelegte_frage_bleibt(self, js):  # noqa: F811  AC-4
        s = sitzung(status="idle", report=None)
        s["terminal"]["labels"]["openspec.frage.1000"] = "Soll die Spalte entfallen?"
        assert [x["art"] for x in js(STAPEL, s=[leitstand(), s])] == ["Entscheidung"]

    @pytest.mark.parametrize("seit", [15, 40])
    def test_nach_15_minuten_wieder_beim_po(self, js, seit):  # noqa: F811  AC-8
        assert len(js(STAPEL, s=[leitstand(), sitzung(report=FRAGE, seit=seit)])) == 1

    def test_kurz_vor_15_minuten_noch_ausgeblendet(self, js):  # noqa: F811  AC-8
        assert js(STAPEL, s=[leitstand(), sitzung(report=FRAGE, seit=14)]) == []

    def test_unbekannter_wartebeginn_zeigt_die_karte(self, js):  # noqa: F811  AC-8
        s = sitzung(report=FRAGE)
        s["since"] = None
        assert len(js(STAPEL, s=[leitstand(), s])) == 1

    @pytest.mark.parametrize("msg", [  # F001: Nur-PO-Wörter in jeder Form, im Zweifel sichtbar
        "override: am Prüfschritt vorbei", "override (Gate hängt)", "override - bitte", "Override — vorbei",
        "Tippe override — sonst geht nichts", "override tippen", "Schreib mir, wann ein Test am iPhone möglich ist",
    ])
    def test_f001_nur_po_woerter_in_jeder_form(self, js, msg):  # noqa: F811
        assert len(js(STAPEL, s=[leitstand(), openspec(msg)])) == 1
        frage = {"app": "claude-code", "kind": "question", "msg": f"answer: {msg}? (Ja / Nein)"}
        assert len(js(STAPEL, s=[leitstand(), sitzung(report=frage)])) == 1

    def test_f008_leitstand_mit_repo_label_und_anders_benanntem_ordner(self, js):  # noqa: F811
        ls = leitstand(projekt="fotokalender-2027")
        s = sitzung(report=FRAGE, projekt="Fotokalender")
        s["repo"] = "fotokalender-2027"
        assert js(STAPEL, s=[ls, s]) == []

    def test_f009_gekuerzte_meldung_ohne_signal_geht_an_den_leitstand(self, js):  # noqa: F811
        gekuerzt = "approved — " + "sehr lange Begründung " * 4 + "…"
        assert js(STAPEL, s=[leitstand(), openspec(gekuerzt)]) == []

    def test_f009_signal_nur_po_haelt_die_karte_beim_po(self, js):  # noqa: F811
        gekuerzt = "approved — " + "sehr lange Begründung " * 4 + "…"
        s = openspec(gekuerzt)
        s["terminal"]["labels"]["openspec.nurpo"] = "1"
        assert len(js(STAPEL, s=[leitstand(), s])) == 1

    def test_f003_ersatzeintrag_ohne_status_ist_kein_leitstand(self, js):  # noqa: F811
        ersatz = leitstand()
        ersatz["status"] = ""
        assert len(js(STAPEL, s=[ersatz, sitzung(report=FRAGE)])) == 1

    def test_f005_ohne_projekt_blendet_nichts_aus(self, js):  # noqa: F811
        assert len(js(STAPEL, s=[leitstand(projekt="Ohne Projekt"), sitzung(report=FRAGE, projekt="Ohne Projekt")])) == 1

    def test_f004_ausgeblendete_sitzung_bleibt_in_arbeit(self, js):  # noqa: F811
        erg = js("const a = new Set(), st = e.stapel(d.s, {}, { jetzt, amLeitstand: a, lebend: new Set(d.s.flatMap(s => Object.keys(s.terminal?.labels ?? {}).map(k => k.split('.').pop()))) });"
                 "const b = m.cockpit(d.s, st, null, {}, [], a);"
                 "return [st.length, b.projekte.find(p => p.name === 'shop').laeuft.map(s => s.address)];",
                 s=[leitstand(), sitzung(report=FRAGE)])
        assert erg[0] == 0 and "t1" in erg[1]


# --- AC-6: entscheidung.py verlangt Ticket und Thema --------------------------------------------

class TestAblegenPflicht:
    def test_mit_ticket_und_thema_wird_abgelegt(self, ablegen):  # noqa: F811
        r, aufrufe, [datei] = ablegen(*voll())
        assert r.returncode == 0, r.stderr
        assert json.loads(datei.read_text(encoding="utf-8"))["thema"] == "Gutscheine im Sale"

    @pytest.mark.parametrize("weg, wort", [("ticket", "ticket"), ("thema", "thema"), ("grund", "grund"),
                                           ("empfehlung", "empfehlung"), ("moeglichkeit", "glichkeit")])
    def test_fehlender_teil_geht_an_den_leitstand_zurueck(self, ablegen, weg, wort):  # noqa: F811
        r, aufrufe, dateien = ablegen(*voll(**{weg: []}))
        meldung = (r.stdout + r.stderr).lower()
        assert r.returncode == 1 and aufrufe == [] and dateien == []
        assert "leitstand" in meldung and "zurück" in meldung and wort in meldung, meldung

    def test_ohne_ticket_wird_abgewiesen(self, ablegen):  # noqa: F811
        r, aufrufe, dateien = ablegen(*voll(ticket=[]), "--ohne-ticket")
        meldung = (r.stdout + r.stderr).lower()
        assert r.returncode == 1 and aufrufe == [] and dateien == []
        assert "--ohne-ticket" in meldung and "issue" in meldung and "leitstand" in meldung, meldung


# --- AC-5: Anleitung des Leitstands ---------------------------------------------------------------

def test_anleitung_des_leitstands():
    text = (REPO / "core/agents/leitstand.md").read_text(encoding="utf-8")
    for teil in ("Antwortdatei", "ssh", "ganz", "Technisches", "Produktfrage", "Richtung", "Umfang", "Entwurf",
                 "Geräte", "Kosten", "Unumkehrbar", "entscheidung.py ablegen", "--ticket", "--thema",
                 "ein Thema", "Absender", "nie `AskUserQuestion`"):
        assert teil in text, teil
    assert 'openspec.frage.$(date +%s)=' not in text  # nie ein nacktes Label
    assert "ssh <rechner> 'cat <pfad>'" in text  # F006: Tilde erst auf dem Zielrechner
    kopie = (REPO / ".claude/agents/leitstand.md").read_text(encoding="utf-8")
    assert kopie.split("---", 2)[2].strip().endswith(text.split("---", 2)[2].strip()[-200:])


# --- Gegenprüfung F010: Backlog führt beim Leitstand wartende Tickets als laufend ------------------

@braucht_node
def test_f010_backlog_ticket_beim_leitstand_laeuft(tmp_path):
    import shutil  # noqa: PLC0415
    import subprocess  # noqa: PLC0415
    from test_backlog_ansicht_1265 import JETZT as BJETZT, NODE, github, issue  # noqa: PLC0415
    app = REPO / "core/herdr-app"
    for name, quelle in {"backlog.js": "openspec-cockpit/backlog.js", "projekte.js": "openspec-projekte/modell.js",
                         "lagebild.js": "openspec-tickets/lagebild.js"}.items():
        shutil.copy(app / quelle, tmp_path / name)
    (tmp_path / "lauf.mjs").write_text(
        "import fs from 'node:fs'; import * as b from './backlog.js';\n"
        f"const d = JSON.parse(fs.readFileSync(0, 'utf8')), jetzt = {BJETZT};\n"
        "console.log(JSON.stringify(b.gliedern(d.gh, d.s, [], jetzt, {}, new Set(['t10'])).flatMap(p => p.ohneEpic).map(i => i.stand)));\n",
        encoding="utf-8")
    s = [{"address": "t10", "status": "blocked", "repo": "shop", "projekt": "shop", "ticket": "10"}]
    r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps({"gh": github(("shop", [issue("shop", 10)])), "s": s}),
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == ["läuft"]
    main = (REPO / "core/herdr-app/openspec-cockpit/main.js").read_text(encoding="utf-8")
    assert "gliedern(b.github, alle, liste, Date.now(), stand().namen ?? {}, this.amLeitstand)" in main
