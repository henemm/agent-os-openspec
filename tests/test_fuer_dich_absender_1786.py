"""Meldung einer anderen Sitzung ohne Umschlag hakt keine Frage an den PO ab (#1786)."""

import pytest

from test_fuer_dich_1779 import ein, fd, liste, stop  # noqa: F401
from test_herdr_needs_you_1176 import hnu  # noqa: F401

# So kamen sie an: `ssh <rechner> hc send …` kennt keinen Absender, der Umschlag `<hc from=…>` fehlt.
MELDUNGEN = [
    "Von imac/t1kz: #1780 ist fertig, 4.147.0 ist auf iMac, MacBook und Server eingeschaltet.",
    "Von t1kc (#1772): Ursache belegt und behoben.",
    "#1772 (imac/t1kc): Weg gewählt: Linux-Fassung mit virtuellem Bildschirm.",
    "#1693 (t1k9, iMac): Entwurf liegt als Bild im Issue.",
    "henemm-infra#1118 (rennwienix/t13z) erledigt.",
    "imacm4/t1k8: Entwurf liegt im Issue.",
    '\n\n<pasted_content id="13da">\n#1693 (t1k9): Klick auf die Bildfläche gemessen.\n</pasted_content id="13da">',
]
OHNE_KENNUNG = ["#1779 (Für dich, Teil 1) fertig: ausgeliefert.", "#1693 Lupe: ausgeliefert (4.144.1)."]


@pytest.mark.parametrize("text", MELDUNGEN + OHNE_KENNUNG)
def test_meldung_laesst_offene_frage_stehen(fd, text):  # noqa: F811
    stop(fd, "Stand.\n\n❗ Du: Soll ich A bauen?")
    ein(fd, text)
    assert len(liste(fd, "frage", offen=True)) == 1


@pytest.mark.parametrize("text", MELDUNGEN)
def test_meldung_mit_fragezeichen_legt_nichts_an(fd, text):  # noqa: F811
    ein(fd, text.replace(".", ". Soll ich weitermachen?", 1))
    stop(fd, "Ja, mach weiter.")
    assert liste(fd) == []


@pytest.mark.parametrize("text", [
    "ja", "Ja, so bauen.", "Von mir aus.", "Von Teil 1 bitte nur die Liste.", "Nimm Nummer 2 (t1k9 wartet).",
    "[Thema abc] Ich wähle: A", "Variante #2"])
def test_antwort_des_po_hakt_weiter_ab(fd, text):  # noqa: F811
    stop(fd, "Stand.\n\n❗ Du: Soll ich A bauen?")
    ein(fd, text)
    assert liste(fd, "frage", offen=True) == []


@pytest.mark.parametrize("text", ["#1693 ist das fertig?", "Was macht t1kc gerade?", "Von wem kam das?"])
def test_frage_des_po_zaehlt_weiter(fd, text):  # noqa: F811
    ein(fd, text)
    stop(fd, "Antwort.")
    assert len(liste(fd, "antwort")) == 1


def test_meldung_beendet_laufende_antwort_nicht(fd):  # noqa: F811
    ein(fd, "Sind die Tests grün?")
    stop(fd, "Ich prüfe.\n\n⏳ Läuft noch: Tests")
    ein(fd, MELDUNGEN[0])
    stop(fd, "Alle grün.")
    assert liste(fd)[0]["text"].endswith("Alle grün.")


def test_start_hinweis_nennt_den_weg_mit_absender(monkeypatch):
    import herdr_env
    monkeypatch.setenv("HC_TERMINAL_ID", "t9")
    monkeypatch.delenv("HERDR_ENV", raising=False)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", "/Users/x/Developer/agent-os-openspec")
    text = herdr_env.start_hinweis()
    assert "Anderer Rechner: `workflow.py melden <Rechner>/<t> …`" in text
    assert "/Users/x/Developer/agent-os-openspec" in text and len(text) <= 800
