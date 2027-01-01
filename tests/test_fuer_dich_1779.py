"""„Für dich“: Ablage je Terminal, die das Leeren des Kontexts übersteht (#1779)."""

import json
import stat
import sys

import pytest

from test_herdr_needs_you_1176 import HOOKS_DIR, REPO_ROOT, hnu  # noqa: F401


@pytest.fixture
def fd(hnu, monkeypatch):  # noqa: F811
    import fuer_dich
    monkeypatch.setattr(fuer_dich, "startauftrag", lambda text: False)
    hnu.fd = fuer_dich
    return hnu


def ein(mod, text):
    mod.handle({"hook_event_name": "UserPromptSubmit", "prompt": text})


def stop(mod, text, nochmal=False):
    mod.handle({"hook_event_name": "Stop", "last_assistant_message": text, "stop_hook_active": nochmal})


def liste(mod, art=None, offen=False):
    pfad = mod.home / ".openspec/fuer-dich/t9.json"
    alle = json.loads(pfad.read_text())["eintraege"] if pfad.exists() else []
    return [e for e in alle if (art is None or e["art"] == art) and not (offen and e["abgehakt"])]


def test_frage_des_po_ergibt_antwort(fd):
    ein(fd, "Warum ist die Seite leer?")
    assert liste(fd) == []
    stop(fd, "Der Speicher war voll.")
    (e,) = liste(fd)
    assert (e["art"], e["du"], e["text"], e["abgehakt"]) == (
        "antwort", "Warum ist die Seite leer?", "Der Speicher war voll.", 0)
    assert e["id"] and e["zeit"] > 0
    pfad = fd.home / ".openspec/fuer-dich/t9.json"
    assert stat.S_IMODE(pfad.stat().st_mode) == 0o600
    assert stat.S_IMODE(pfad.parent.stat().st_mode) == 0o700


def test_auftrag_ohne_frage_ergibt_nichts(fd):
    ein(fd, "Bau das bitte.")
    stop(fd, "Gebaut.")
    assert liste(fd) == []


@pytest.mark.parametrize("text", [
    "#Q Stand der Dinge", "#Q2: Stand", "Geht das? Dann los.",
    '<pasted_content id="1">\nGeht das?\n</pasted_content id="1">'])
def test_zaehlt_als_frage(fd, text):
    ein(fd, text)
    stop(fd, "Ja.")
    assert len(liste(fd, "antwort")) == 1


@pytest.mark.parametrize("text", [
    "/00-intake was?", "[Thema abc] Geht das?", "<hc from=\"t1\">Geht das?</hc>", "Lies `a?b`",
    "> Geht das?\nBitte beheben", "Sieh https://x.example/a?b=1 an", "```\nwas?\n```\nBeheben",
    'Behebe:\n<pasted_content id="1">\nWas nun?\n</pasted_content id="1">',
    "<task-notification>fertig?</task-notification>",
    "Der Kontext dieser Sitzung wurde geleert (#1178). Lies … offen?",
    '<pasted_content id="1">\nEine Entscheidung des PO ist offen: nicht selbst entscheiden. Und?\n</pasted_content id="1">'])
def test_zaehlt_nicht_als_frage(fd, text):
    ein(fd, text)
    stop(fd, "Ja.")
    assert liste(fd, "antwort") == []


def test_startauftrag_zaehlt_nicht(fd, monkeypatch):
    monkeypatch.setattr(fd.fd, "startauftrag", lambda text: True)
    ein(fd, "Prüfe: geht das?")
    stop(fd, "Ja.")
    assert liste(fd) == []


def test_mehrere_fragen_im_zug_zusammen(fd):
    ein(fd, "Geht A?")
    ein(fd, "und auf Deutsch bitte")
    ein(fd, "Geht B?")
    stop(fd, "Beides geht.")
    (e,) = liste(fd)
    assert e["du"] == "Geht A?\nGeht B?"


def test_nur_die_erste_antwort_gehoert_zur_frage(fd):
    ein(fd, "Geht A?")
    stop(fd, "Ja.")
    stop(fd, "Etwas anderes.")
    assert [e["text"] for e in liste(fd)] == ["Ja."]


def test_laeuft_noch_haengt_die_folge_an(fd):
    ein(fd, "Sind die Tests grün?")
    stop(fd, "Ich prüfe.\n\n⏳ Läuft noch: Tests")
    ein(fd, "<task-notification>fertig</task-notification>")
    stop(fd, "Alle grün.")
    (e,) = liste(fd)
    assert e["text"].startswith("Ich prüfe.") and e["text"].endswith("Alle grün.")
    stop(fd, "Später.")
    assert len(liste(fd)) == 1 and "Später" not in liste(fd)[0]["text"]


def test_laeuft_noch_waechst_nicht_endlos(fd):
    ein(fd, "Wie weit?")
    for n in range(9):
        stop(fd, f"Runde {n}\n\n⏳ Läuft noch: Tests")
    assert "Runde 3" in liste(fd)[0]["text"] and "Runde 4" not in liste(fd)[0]["text"]


def test_neuer_auftrag_beendet_offenen_zug(fd):
    ein(fd, "Wie weit?")
    stop(fd, "Halb.\n\n⏳ Läuft noch: Tests")
    ein(fd, "Bau jetzt B.")
    stop(fd, "B gebaut.")
    assert "B gebaut" not in liste(fd)[0]["text"]


def test_zurueckgewiesene_antwort_wird_ersetzt(fd):
    ein(fd, "Ist es fertig?")
    stop(fd, "Der Pull Request ist gemergt.")
    stop(fd, "Ja, es ist fertig.", nochmal=True)
    assert [e["text"] for e in liste(fd)] == ["Ja, es ist fertig."]


def test_nachtrag_nach_anderem_halt_wird_angehaengt(fd):
    ein(fd, "Ist es fertig?")
    stop(fd, "Ja, fertig.")
    stop(fd, "✅ Erledigt", nochmal=True)
    assert [e["text"] for e in liste(fd)] == ["Ja, fertig.\n\n✅ Erledigt"]


# --- Fragen an den PO ---------------------------------------------------------

def test_du_zeile_ist_frage(fd):
    stop(fd, "Es gibt zwei Wege.\n\n❗ Du: A oder B wählen")
    (e,) = liste(fd)
    assert (e["art"], e["text"], e["du"]) == ("frage", "A oder B wählen", "")
    assert e["ganz"].startswith("Es gibt zwei Wege.")


def test_frage_im_letzten_absatz(fd):
    stop(fd, "Fertig.\n\nSoll ich auch die alte Liste löschen?\n\n⚙ v1")
    assert [e["text"] for e in liste(fd, "frage")] == ["Soll ich auch die alte Liste löschen?"]


@pytest.mark.parametrize("text", [
    "Fertig.\n\n❗ Du: nichts, läuft", "Warum? Speicher voll.\n\nBehoben.", "Ende.\n\n```\nwas?\n```", "Fertig."])
def test_keine_frage(fd, text):
    stop(fd, text)
    assert liste(fd) == []


def test_gleiche_frage_nur_einmal(fd):
    stop(fd, "❗ Du: A oder B")
    stop(fd, "Noch da.\n\n❗ Du: A oder B")
    assert len(liste(fd)) == 1


def test_antwort_des_po_hakt_frage_ab_rueckfrage_nicht(fd):
    stop(fd, "❗ Du: A oder B")
    ein(fd, "Was kostet A?")
    assert len(liste(fd, "frage", offen=True)) == 1
    ein(fd, "<hc from=\"t1\">Hallo</hc>")
    ein(fd, "Der Kontext dieser Sitzung wurde geleert (#1178). Lies")
    ein(fd, "/clear")
    assert len(liste(fd, "frage", offen=True)) == 1
    ein(fd, "Nimm A")
    assert liste(fd, "frage", offen=True) == [] and liste(fd, "frage")[0]["abgehakt"] > 0


def test_po_antwort_hakt_antworten_nicht_ab(fd):
    ein(fd, "Geht das?")
    stop(fd, "Ja.")
    ein(fd, "Dann los.")
    assert len(liste(fd, "antwort", offen=True)) == 1


def test_auswahlfrage_erscheint_und_verschwindet(fd):
    p = {"tool_name": "AskUserQuestion", "tool_use_id": "u1", "tool_input": {"questions": [
        {"question": "Welche Farbe?", "options": [{"label": "Rot", "description": "warm"}, {"label": "Blau"}]}]}}
    fd.handle({"hook_event_name": "PreToolUse", **p})
    (e,) = liste(fd, "frage", offen=True)
    assert e["text"] == "Welche Farbe?" and "Rot: warm" in e["ganz"] and "Blau" in e["ganz"]
    assert fd.dev.read_bytes() == b"" and fd.started == []
    fd.handle({"hook_event_name": "PostToolUse", **p})
    assert liste(fd, "frage", offen=True) == []


# --- Haltbarkeit --------------------------------------------------------------

def test_sitzungsende_laesst_alles_stehen(fd):
    ein(fd, "Geht das?")
    stop(fd, "Ja.\n\n❗ Du: A oder B")
    fd.handle({"hook_event_name": "SessionEnd", "reason": "clear"})
    fd.handle({"hook_event_name": "SessionEnd", "reason": "other"})
    assert len(liste(fd, offen=True)) == 2


def test_offenes_bleibt_abgehaktes_nur_die_letzten_50(fd):
    pfad = fd.home / ".openspec/fuer-dich/t9.json"
    pfad.parent.mkdir(parents=True)
    alt = [{"id": f"o{n}", "art": "antwort", "zeit": n, "du": "", "text": "x", "ganz": "", "abgehakt": 0}
           for n in range(60)]
    zu = [{**e, "id": f"z{n}", "abgehakt": n + 1} for n, e in enumerate(alt)]
    pfad.write_text(json.dumps({"eintraege": alt + zu}))
    stop(fd, "❗ Du: A oder B")
    assert len(liste(fd, offen=True)) == 61
    ids = {e["id"] for e in liste(fd) if e["abgehakt"]}
    assert len(ids) == 50 and "z59" in ids and "z9" not in ids


def test_kaputte_ablage_wird_nicht_ueberschrieben_aber_gesichert(fd):
    pfad = fd.home / ".openspec/fuer-dich/t9.json"
    pfad.parent.mkdir(parents=True)
    pfad.write_text("{kaputt")
    stop(fd, "❗ Du: A oder B")
    assert len(liste(fd)) == 1
    assert (pfad.parent / "t9.json.kaputt").read_text() == "{kaputt"


def test_fehler_haelt_die_meldung_nicht_auf(fd, monkeypatch):
    monkeypatch.setattr(fd.fd, "zug", lambda *a: 1 / 0)
    stop(fd, "❗ Du: A oder B")
    assert len(fd.started) == 1


def test_registriert():
    h = json.loads((REPO_ROOT / "hooks/hooks.json").read_text())["hooks"]
    for ereignis in ("PreToolUse", "PostToolUse"):
        (g,) = [g for g in h[ereignis] if "AskUserQuestion" in (g.get("matcher") or "").split("|")]
        assert g["hooks"][0]["command"].endswith("core/hooks/herdr_needs_you.py")


def test_startauftrag_steht_im_aufruf(monkeypatch):
    sys.path.insert(0, str(HOOKS_DIR))
    import fuer_dich
    import herdr_resume
    monkeypatch.setattr(herdr_resume, "process_table", dict)
    monkeypatch.setattr(herdr_resume, "find_claude", lambda t, p: (5, "ttys1"))
    monkeypatch.setattr(herdr_resume, "process_argv", lambda pid: ["claude", "--model", "x", "Geht das?"])
    assert fuer_dich.startauftrag("Geht das?\n") is True
    assert fuer_dich.startauftrag("Geht was anderes?") is False


def test_knopf_antwort_der_app_hakt_ab_und_ist_keine_frage(fd):
    stop(fd, "❗ Du: Soll ich die alte Liste entfernen?")
    ein(fd, "Antwort auf deine Frage „Soll ich die alte Liste entfernen?“: Ja")
    stop(fd, "Entfernt.")
    assert liste(fd, "frage", offen=True) == [] and liste(fd, "antwort") == []


def test_rueckfrage_im_freitext_der_karte_ist_frage(fd):
    stop(fd, "❗ Du: Soll ich die alte Liste entfernen?")
    ein(fd, "Antwort auf deine Frage „Soll ich die alte Liste entfernen?“: Was steht darin?")
    stop(fd, "Drei Einträge.")
    assert len(liste(fd, "frage", offen=True)) == 1 and len(liste(fd, "antwort")) == 1


@pytest.mark.parametrize("text", [
    "Zu deiner Frage „Soll die Liste weg?“ fehlt die Grundlage: Folgen. Lege sie mit scripts/entscheidung.py ablegen ab.",
    "Hinweis aus Terminal t9 (#1178): Der PO arbeitet dort in der alten Sitzung weiter.",
    "Übernahme aus Terminal t9 (#1178): dort steht angefangener Text des PO in der Zeile."])
def test_automatischer_text_aendert_nichts(fd, text):
    stop(fd, "❗ Du: Soll die Liste weg?")
    ein(fd, text)
    stop(fd, "Abgelegt.")
    assert len(liste(fd, "frage", offen=True)) == 1 and liste(fd, "antwort") == []


def test_nach_abbruch_gehoert_die_naechste_antwort_nicht_zur_alten_frage(fd, tmp_path):
    protokoll = tmp_path / "p.jsonl"
    protokoll.write_text(json.dumps({"type": "user", "message": {"content": [
        {"type": "text", "text": "[Request interrupted by user]"}]}}) + "\n")

    def nach_abbruch(text):
        fd.handle({"hook_event_name": "UserPromptSubmit", "prompt": text, "transcript_path": str(protokoll)})
    ein(fd, "Warum ist die Seite so langsam?")
    nach_abbruch("Stopp, baue lieber den Export.")
    stop(fd, "Export ist gebaut.")
    assert liste(fd) == []
    ein(fd, "Geht A?")
    nach_abbruch("Geht B?")
    nach_abbruch("auf Deutsch bitte")  # noch vor dem ersten Wort von Claude nachgeschoben
    stop(fd, "B geht.")
    assert [e["du"] for e in liste(fd)] == ["Geht B?"]


def test_eingabe_mit_dateipfad_vorn_ist_kein_befehl(fd):
    ein(fd, "/Users/a/Bild.png warum ist das abgeschnitten?")
    stop(fd, "Zu hoch.")
    assert len(liste(fd, "antwort")) == 1


def test_ablage_mit_falscher_kodierung_wird_gesichert(fd):
    ordner = fd.home / ".openspec/fuer-dich"
    ordner.mkdir(parents=True)
    (ordner / "t9.json").write_bytes(b"\xff\xfe{")
    ein(fd, "Geht A?")
    stop(fd, "Ja.")
    assert len(liste(fd)) == 1 and (ordner / "t9.json.kaputt").read_bytes() == b"\xff\xfe{"


def test_andere_frage_nach_fremdem_halt_loescht_die_erste_nicht(fd):
    stop(fd, "❗ Du: Sollen alte Daten weg?")
    stop(fd, "❗ Du: Welche Farbe?", nochmal=True)
    assert [(e["text"], bool(e["abgehakt"])) for e in liste(fd, "frage")] == [
        ("Sollen alte Daten weg?", False), ("Welche Farbe?", False)]
