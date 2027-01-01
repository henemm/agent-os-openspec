"""„Für dich“: Bilder zu einer offenen Frage bleiben an ihrer Karte, auch ohne die Ursprungsdatei (#1784)."""

import hashlib
import json
import os
import re
import stat
import subprocess
import time
from pathlib import Path

import pytest

import test_herdr_app_sitzungsverlauf_1707 as verlauf  # noqa: F401
from test_fuer_dich_1779 import ein, fd, liste, stop  # noqa: F401
from test_fuer_dich_ansicht_1779 import BEREIT, FRAGE, SEK, ablage, app, attrappe, braucht_node  # noqa: F401
from test_fuer_dich_nachfolge_1781 import lege, lies
from test_herdr_app_sitzungsverlauf_1707 import SITZUNGEN
from test_herdr_needs_you_1176 import REPO_ROOT, hnu  # noqa: F401
from test_po_findet_sitzung_1652 import terminal

TAG = 86400
FRAGT = "❗ Du: Rot oder blau?"


def name(inhalt: bytes, endung="png"):
    return f"{hashlib.sha256(inhalt).hexdigest()[:24]}.{endung}"


@pytest.fixture
def sende(fd, tmp_path):  # noqa: F811
    """Legt erfundene Bilder in den Projektordner und meldet sie wie das Werkzeug SendUserFile."""
    ordner = tmp_path / "projekt"
    ordner.mkdir()

    def los(*namen, caption=None, inhalt=None, event="PostToolUse", werkzeug="SendUserFile"):
        for n in namen:
            (ordner / n).write_bytes(inhalt if inhalt is not None else n.encode())
        fd.handle({"hook_event_name": event, "tool_name": werkzeug, "cwd": str(ordner),
                   "tool_input": {"files": list(namen), **({"caption": caption} if caption else {})}})
    los.ordner = ordner
    return los


def speicher(fd):  # noqa: F811
    return fd.home / ".openspec/fuer-dich/bilder"


# --- Ablage ---------------------------------------------------------------------------

def test_bild_haengt_an_der_frage_und_ueberlebt_das_original(fd, sende):  # noqa: F811
    sende("entwurf-rot.png", caption="Entwurf in Rot")
    (sende.ordner / "entwurf-rot.png").unlink()
    stop(fd, FRAGT)
    (e,) = liste(fd)
    datei = name(b"entwurf-rot.png")
    assert e["bilder"] == [{"datei": datei, "titel": "Entwurf in Rot", "zu": ""}]
    kopie = speicher(fd) / datei
    assert kopie.read_bytes() == b"entwurf-rot.png"
    assert stat.S_IMODE(kopie.stat().st_mode) == 0o600 and stat.S_IMODE(kopie.parent.stat().st_mode) == 0o700
    assert "bilder" not in lies(fd.home, "t9")


def test_mehrere_bilder_nach_dateinamen_benannt(fd, sende):  # noqa: F811
    sende("entwurf_a-hell.PNG", "b.jpg", caption="Zwei Entwürfe")
    stop(fd, FRAGT)
    assert liste(fd)[0]["bilder"] == [
        {"datei": name(b"entwurf_a-hell.PNG"), "titel": "entwurf a hell", "zu": "Zwei Entwürfe"},
        {"datei": name(b"b.jpg", "jpg"), "titel": "b", "zu": "Zwei Entwürfe"}]


def test_ein_bild_ohne_unterschrift_heisst_wie_die_datei(fd, sende):  # noqa: F811
    sende("karte-neu.webp")
    stop(fd, FRAGT)
    assert liste(fd)[0]["bilder"][0]["titel"] == "karte neu"


def test_anderes_wird_nicht_abgelegt(fd, sende, monkeypatch):  # noqa: F811
    monkeypatch.setattr(fd.fd, "BILD_HOECHSTENS", 20)
    sende("bericht.pdf", "seite.svg")
    sende("gross.png", inhalt=b"x" * 21)
    sende("leer.png", inhalt=b"")
    sende("vorher.png", event="PreToolUse")
    sende("anders.png", werkzeug="Read")
    fd.handle({"hook_event_name": "PostToolUse", "tool_name": "SendUserFile", "cwd": str(sende.ordner),
               "tool_input": {"files": ["fehlt.png", None, 3]}})
    fd.handle({"hook_event_name": "PostToolUse", "tool_name": "SendUserFile", "tool_input": None})
    stop(fd, FRAGT)
    assert "bilder" not in liste(fd)[0]
    assert not speicher(fd).exists() or list(speicher(fd).iterdir()) == []


def test_dasselbe_bild_nur_einmal(fd, sende):  # noqa: F811
    sende("a.png")
    sende("a.png", caption="Noch einmal")
    stop(fd, FRAGT)
    assert len(liste(fd)[0]["bilder"]) == 1
    sende("a.png")
    sende("b.png")
    stop(fd, FRAGT)  # gleiche offene Frage
    (e,) = liste(fd)
    assert [b["datei"] for b in e["bilder"]] == [name(b"a.png"), name(b"b.png")]


def test_bilder_an_der_auswahlfrage(fd, sende):  # noqa: F811
    sende("a.png")
    fd.handle({"hook_event_name": "PreToolUse", "tool_name": "AskUserQuestion", "tool_use_id": "u1",
               "tool_input": {"questions": [{"question": "Welche?", "options": []}]}})
    stop(fd, FRAGT)
    assert [len(e.get("bilder", [])) for e in liste(fd)] == [1, 0]


def test_ohne_frage_verfallen_sie_mit_der_naechsten_eingabe(fd, sende):  # noqa: F811
    sende("a.png")
    stop(fd, "Hier ist das Bild.")
    assert liste(fd) == []
    ein(fd, "<task-notification>fertig</task-notification>")
    stop(fd, FRAGT)
    assert "bilder" not in liste(fd)[0]


def test_laeuft_noch_haelt_sie_bis_zur_frage(fd, sende):  # noqa: F811
    sende("a.png")
    stop(fd, "Ich prüfe noch.\n\n⏳ Läuft noch: Tests")
    ein(fd, "<task-notification>fertig</task-notification>")
    stop(fd, FRAGT)
    assert len(liste(fd)[0]["bilder"]) == 1


def test_eingabe_mitten_im_zug_laesst_sie_stehen(fd, sende):  # noqa: F811
    sende("a.png")
    ein(fd, "Bitte auch in Blau.")
    stop(fd, FRAGT)
    assert len(liste(fd)[0]["bilder"]) == 1


def test_zurueckgewiesene_fassung_gibt_ihre_bilder_weiter(fd, sende):  # noqa: F811
    sende("a.png")
    stop(fd, "Der Pull Request ist gemergt.\n\n❗ Du: Rot?")
    sende("b.png")
    stop(fd, "Es ist fertig.\n\n❗ Du: Rot oder blau?", nochmal=True)
    (e,) = liste(fd)
    assert e["text"] == "Rot oder blau?" and [b["datei"] for b in e["bilder"]] == [name(b"a.png"), name(b"b.png")]
    assert all(set(b) == {"datei", "titel", "zu"} for b in e["bilder"])


def test_nachgereichte_frage_nach_dem_halt_bekommt_sie(fd, sende):  # noqa: F811
    sende("a.png")
    stop(fd, "Hier ist das Bild.")
    stop(fd, FRAGT, nochmal=True)
    assert liste(fd)[0]["bilder"] == [{"datei": name(b"a.png"), "titel": "a", "zu": ""}]


def test_bilder_ziehen_mit_um(fd, sende):  # noqa: F811
    sende("a.png")
    stop(fd, FRAGT)
    fd.fd.uebernehmen("t9", "t10")
    assert lies(fd.home, "t10")["eintraege"][0]["bilder"][0]["datei"] == name(b"a.png")


# --- Aufräumen ------------------------------------------------------------------------

def alt_bild(fd, buchstabe, alter=2 * TAG):  # noqa: F811
    speicher(fd).mkdir(parents=True, exist_ok=True)
    p = speicher(fd) / f"{buchstabe * 24}.png"
    p.write_bytes(b"x")
    os.utime(p, (time.time() - alter,) * 2)
    return p.name


def ende(fd):  # noqa: F811
    fd.handle({"hook_event_name": "SessionEnd"})


def test_aufraeumen_nur_was_niemand_mehr_braucht(fd):  # noqa: F811
    offen, frisch_zu, lange_zu, vorgemerkt, fremd, neu = (
        alt_bild(fd, "a"), alt_bild(fd, "b"), alt_bild(fd, "c"), alt_bild(fd, "d"), alt_bild(fd, "e"), alt_bild(fd, "f", 60))
    jetzt = int(time.time())

    def e(kennung, datei, zu):
        return {"id": kennung, "art": "frage", "zeit": 1, "text": "x", "abgehakt": zu, "bilder": [{"datei": datei}]}
    lege(fd.home, "t8", e("1", offen, 0), e("2", frisch_zu, jetzt - 3600), e("3", lange_zu, jetzt - 2 * TAG))
    lege(fd.home, "t7", bilder=[{"datei": vorgemerkt}])
    vorher = lies(fd.home, "t8")
    ende(fd)
    assert {p.name for p in speicher(fd).iterdir()} == {offen, frisch_zu, vorgemerkt, neu}
    assert fremd not in os.listdir(speicher(fd)) and lies(fd.home, "t8") == vorher


def test_unlesbare_ablage_haelt_alles(fd):  # noqa: F811
    bild = alt_bild(fd, "a")
    (fd.home / ".openspec/fuer-dich/t8.json").write_text("{kaputt")
    ende(fd)
    assert os.listdir(speicher(fd)) == [bild]


def test_umzug_waehrend_des_aufraeumens(fd, monkeypatch):  # noqa: F811
    """Erster Blick: Ziel noch ohne, Quelle schon ohne den Eintrag. Der zweite Blick findet ihn."""
    bild = alt_bild(fd, "a")
    blicke = iter([set(), {bild}])
    monkeypatch.setattr(fd.fd, "_genannte", lambda: next(blicke))
    ende(fd)
    assert os.listdir(speicher(fd)) == [bild]


def test_erneut_geschicktes_altes_bild_bleibt(fd, sende):  # noqa: F811
    sende("a.png")
    datei = speicher(fd) / name(b"a.png")
    os.utime(datei, (1, 1))
    sende("a.png")
    assert time.time() - datei.stat().st_mtime < 60


def test_hook_hoert_auf_gesendete_bilder():
    bloecke = json.loads((REPO_ROOT / "hooks/hooks.json").read_text())["hooks"]["PostToolUse"]
    assert any(re.fullmatch(b.get("matcher", ""), "SendUserFile") and "herdr_needs_you.py" in h["command"]
               for b in bloecke for h in b["hooks"])
