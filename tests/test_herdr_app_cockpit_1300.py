"""Entscheidungskarte (#1300): genanntes Ticket erkennen, Antworterklärungen vollständig. Nur erfundene Daten."""
from test_herdr_app_cockpit_1229 import GELESEN, STAPEL, braucht_node, js, sitzung  # noqa: F401

FRAGE_NR = {"app": "claude-code", "kind": "question", "msg": "answer: Dürfen die fertigen Teile aus #12 in den Betrieb? (Ja / Nein)"}
UMBROCHEN = """Sollen Gutscheine gelten?
❯ 1. Nein, nur volle Preise (Recommended)
     schützt den Gewinn und ist
     für Kunden leichter zu verstehen
  2. Ja, auf alles
     einfacher
────────────────────
  3. Type something.
  4. Chat about this

Enter to select · ↑/↓ to navigate · Esc to cancel
"""


def gelesen(text):
    return {"t1": dict(GELESEN["t1"], text=text, msg=FRAGE_NR["msg"])}


@braucht_node
class TestGenanntesTicket:
    def test_leitstand_ohne_ticket_nimmt_nummer_aus_der_frage(self, js):  # noqa: F811
        [x] = js(STAPEL, s=[sitzung(ticket="", report=FRAGE_NR)], lesen={})
        assert (x["ticket"], x["tickets"]) == ("12", ["12"])

    def test_mehrere_nummern_alle_einmal_erste_fuehrt(self, js):  # noqa: F811
        r = dict(FRAGE_NR, msg="answer: #14 oder #12 zuerst, danach #14? (A / B)")
        [x] = js(STAPEL, s=[sitzung(ticket="", report=r)], lesen={})
        assert (x["ticket"], x["tickets"]) == ("14", ["14", "12"])

    def test_eigenes_ticket_bleibt(self, js):  # noqa: F811
        [x] = js(STAPEL, s=[sitzung(ticket="120", report=FRAGE_NR)], lesen={})
        assert (x["ticket"], x["tickets"]) == ("120", ["120"])

    def test_ohne_nummer_kein_geratenes_ticket(self, js):  # noqa: F811
        r = dict(FRAGE_NR, msg="answer: Sollen Gutscheine gelten? (Ja / Nein)")
        [x] = js(STAPEL, s=[sitzung(ticket="", report=r)], lesen={})
        assert (x["ticket"], x["tickets"]) == ("", [])

    def test_abgelegte_entscheidung_nennt_ticket(self, js):  # noqa: F811
        s = sitzung(ticket="", status="idle", report=None)
        s["terminal"]["labels"]["openspec.frage.1000"] = "Teil aus #33 freigeben?"
        [x] = js(STAPEL, s=[s], lesen={})
        assert (x["ticket"], x["tickets"]) == ("33", ["33"])


@braucht_node
class TestErklaerungVollstaendig:
    def test_umbrochene_erklaerung_komplett_ohne_trennlinie_und_hinweis(self, js):  # noqa: F811
        [x] = js(STAPEL, s=[sitzung(report=FRAGE_NR)], lesen=gelesen(UMBROCHEN))
        assert [a["beschreibung"] for a in x["antworten"]] == [
            "schützt den Gewinn und ist für Kunden leichter zu verstehen", "einfacher"]


def test_weitere_genannte_tickets_stehen_vor_dem_issue_text():
    """Fensterbeleg Fall 2: die zweite Nummer stand unten und war ohne Scrollen nicht zu sehen."""
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "core/herdr-app/openspec-cockpit/main.js").read_text()
    i = src.index('block("Weitere genannte Tickets"')
    assert src.count(".children(d ? teile() : [])") == 1
    assert i < src.index(".children(d ? teile() : [])"), "Weitere Tickets müssen vor teile() stehen"
