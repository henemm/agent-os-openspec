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


@pytest.mark.parametrize("danach, anzahl", [("[Request interrupted by user]", 0), ("Bitte auch in Blau.", 1)])
def test_nach_esc_verfallen_sie(fd, sende, tmp_path, danach, anzahl):  # noqa: F811
    """Esc beendet den Zug ohne Stop: seine Bilder gehören nicht an die nächste, fremde Frage."""
    sende("a.png")
    protokoll = tmp_path / "verlauf.jsonl"
    protokoll.write_text("".join(json.dumps({"type": rolle, "message": {"content": [{"type": "text", "text": text}]}}) + "\n"
                                 for rolle, text in (("assistant", "Hier ist das Bild."), ("user", danach))))
    fd.handle({"hook_event_name": "UserPromptSubmit", "prompt": "Mach etwas anderes.", "transcript_path": str(protokoll)})
    stop(fd, FRAGT)
    assert len(liste(fd)[0].get("bilder", [])) == anzahl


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


def test_beiseite_gelegte_ablage_haelt_ihre_bilder(fd):  # noqa: F811
    """Beim nächsten Lesen wird eine beschädigte Ablage zu *.kaputt; was sie nennt, bleibt, anderes nicht."""
    bild, fremd = alt_bild(fd, "a"), alt_bild(fd, "b")
    (fd.home / ".openspec/fuer-dich/t8.json").write_text('{"eintraege": [{"bilder": [{"datei": "%s"}' % bild)
    with fd.fd.ablage("t8"):
        pass
    ende(fd)
    assert os.listdir(speicher(fd)) == [bild] and fremd != bild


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


# --- Anzeige (main.js über node, Attrappe aus #1652/#1707) ----------------------------

ROT, BLAU = "a" * 24 + ".png", "b" * 24 + ".jpg"
ZWEI = [{"datei": ROT, "titel": "Entwurf rot", "zu": "Zwei Entwürfe"}, {"datei": BLAU, "titel": "Entwurf blau", "zu": "Zwei Entwürfe"}]
MASSE = "  pixelWidth: 800\n  pixelHeight: 400\n"
KACHELN = BEREIT + """const kacheln = () => knoten(k.render().__n).filter(n => String(n.id).startsWith("lw-f-bild-"))
  .map(n => ({ id: n.id, breite: n.breite, texte: texte(n), bilder: knoten(n).filter(x => x.pfad).map(x => [x.pfad, x.breite, x.hoehe]) }));
const geholt = () => log.exec.filter(x => x[0] === "sh").map(x => x.slice(4, 8));
"""


@pytest.fixture
def bilder(app, attrappe, monkeypatch):  # noqa: F811
    """Das Cockpit mit Bildspeicher: `d.sh` ist die Antwort auf das Holen; Kacheln merken sich Breite, Höhe und Pfad."""
    def um(was, *paare):
        text = getattr(verlauf, was)
        for alt, neu in paare:
            text = verlauf.ersetze(text, alt, neu)
        monkeypatch.setattr(verlauf, was, text)
    um("APP", ('if (befehl === "python3"', 'if (befehl === "sh") return { code: g().sh ? 0 : 1, stdout: g().sh ?? "", stderr: "" };\n  if (befehl === "python3"'),
       ("export const checking", "export const openOverlay = o => { (log().overlay ??= []).push(o); };\nexport const checking"))
    um("HARNESS", ('else if (k === "id")', 'else if (k === "w") t.breite = a[0]; else if (k === "h") t.hoehe = a[0]; else if (k === "id")'),
       ("image = () => globalThis.__baum();", "image = p => { const n = globalThis.__baum(); n.__n.pfad = p; return n; };"))

    def lauf(schritte, *eintraege, adresse="D", rechner="", **daten):
        return app(KACHELN + schritte, teil="ticket", dateien=ablage(*eintraege, adresse=adresse, rechner=rechner), **{"sh": MASSE, **daten})
    return lauf


@braucht_node
def test_zwei_kacheln_nebeneinander_mit_titel(bilder):
    kacheln, texte = bilder('await auf("D"); fertig([kacheln(), bild().texte]);', {**FRAGE, "bilder": ZWEI})
    assert [x["id"] for x in kacheln] == ["lw-f-bild-f1-0", "lw-f-bild-f1-1"]
    assert [x["texte"] for x in kacheln] == [["Entwurf rot"], ["Entwurf blau"]]
    assert [x["bilder"] for x in kacheln] == [[[f"openspec-bilder/{d}", 133, 66.5]] for d in (ROT, BLAU)]
    assert kacheln[0]["breite"] * 2 + 8 <= 340 - 61
    assert texte.count("Zwei Entwürfe") == 1 and texte.index("Zwei Entwürfe") < texte.index("Entwurf rot")


@braucht_node
@pytest.mark.parametrize("hoehe, mass", [(400, [277, 138.5]), (8000, [32, 320])])
def test_einzelnes_bild_ueber_die_volle_breite_hochformat_begrenzt(bilder, hoehe, mass):
    (kachel,) = bilder('await auf("D"); fertig(kacheln());', {**FRAGE, "bilder": [{**ZWEI[0], "zu": ""}]},
                       sh=f"  pixelWidth: 800\n  pixelHeight: {hoehe}\n")
    assert kachel["breite"] == 279 and kachel["bilder"][0][1:] == mass


@braucht_node
def test_klick_oeffnet_gross_mit_allen_zum_blaettern(bilder):
    (o,) = bilder('await auf("D"); klick("lw-f-bild-f1-1"); fertig(log.overlay);', {**FRAGE, "bilder": ZWEI})
    assert o["mod"] == "openspec-bild"
    assert o["props"] == {"pfad": f"openspec-bilder/{BLAU}", "breite": 800, "hoehe": 400, "index": 1,
                          "liste": [f"/app/openspec-bilder/{ROT}", f"/app/openspec-bilder/{BLAU}"]}


@braucht_node
def test_nicht_ladbares_bild_sagt_es_und_kommt_nach_einer_minute(bilder):
    erst, zu_frueh, dann = bilder("""await auf("D"); const eins = kacheln(); klick("lw-f-bild-f1-0"); d.sh = d.masse;
      await auf("D"); const zwei = [kacheln(), log.overlay ?? null]; d.jetzt += 61000; await auf("D"); fertig([eins, zwei, kacheln()]);""",
                                  {**FRAGE, "bilder": ZWEI[:1]}, sh="", masse=MASSE)
    assert erst[0]["texte"] == ["Entwurf rot", "Bild lässt sich gerade nicht laden."] and not erst[0]["bilder"]
    assert zu_frueh == [erst, None], "ohne Bild öffnet der Klick nichts"
    assert dann[0]["texte"] == ["Entwurf rot"] and dann[0]["bilder"]


@braucht_node
def test_geladenes_bild_wird_nur_taeglich_neu_geholt(bilder):
    """Einmal am Tag, damit der Bildspeicher es nicht nach 14 Tagen leert."""
    assert bilder("""await auf("D"); const a = geholt().length; for (let n = 0; n < 5; n += 1) { d.jetzt += 60000; await auf("D"); }
      const b = geholt().length; d.jetzt += 86400000; await auf("D"); fertig([a, b, geholt().length]);""", {**FRAGE, "bilder": ZWEI}) == [2, 2, 4]


@braucht_node
@pytest.mark.parametrize("rechner", ["", "imac"])
def test_geholt_wird_vom_rechner_der_sitzung(bilder, rechner):
    adresse = f"{rechner}/D" if rechner else "D"
    fern = terminal("imac/D", ticket="", where="Notizen / 1", cwd="/home/po/shop")
    erg = bilder(f'await auf("{adresse}"); fertig([geholt(), kacheln().length]);', {**FRAGE, "bilder": ZWEI[:1]},
                 rechner=rechner, t=[*SITZUNGEN, fern])
    assert erg == [[[rechner, "-", ROT, ROT]], 1]


@braucht_node
@pytest.mark.parametrize("vor, anzahl", [(3600, 1), (TAG + 60, 0)])
def test_abgehaktes_zeigt_bilder_noch_einen_tag(bilder, vor, anzahl):
    erg = bilder('await auf("D"); klick("lw-f-alte"); fertig([bild().ids.includes("lw-f-f1"), kacheln().length, geholt().length]);',
                 {**FRAGE, "id": "f2"}, {**FRAGE, "bilder": ZWEI[:1], "abgehakt": SEK - vor})
    assert erg == [True, anzahl, anzahl]


@braucht_node
@pytest.mark.parametrize("kaputt", [None, "x", [{"datei": "../../geheim.png"}, {"datei": "a.png"}, {"datei": "a" * 24 + ".svg"}, None, {}]])
def test_karte_ohne_gueltige_bilder_bleibt_wie_bisher(bilder, kaputt):
    schritte = 'await auf("D"); fertig([bild().texte, geholt(), kacheln()]);'
    erg = bilder(schritte, {**FRAGE, "bilder": kaputt})
    assert erg == bilder(schritte, FRAGE) and erg[1:] == [[], []] and "Frage an dich" in erg[0]


# --- Holen: der Befehl aus main.js läuft echt in sh, mit Ersatz für sips und hc -------

@pytest.fixture
def holen(tmp_path):
    js = (REPO_ROOT / "core/herdr-app/openspec-cockpit/main.js").read_text(encoding="utf-8")
    teil = js[js.index("const BILD_FERN"):js.index("const maschineVon")]
    (tmp_path / "b.mjs").write_text(teil + "console.log(JSON.stringify([BILD_FERN, BILD_HOLEN]));", encoding="utf-8")
    fern, befehl = json.loads(subprocess.run(["node", "b.mjs"], cwd=tmp_path, capture_output=True, text=True, check=True).stdout)
    hier, dort, ziel = tmp_path / "hier", tmp_path / "dort", tmp_path / "speicher"
    programme = hier / ".local/bin"
    programme.mkdir(parents=True)
    (programme / "sips").write_text("#!/bin/sh\necho '  pixelWidth: 8'; echo '  pixelHeight: 4'\n")
    (programme / "hc").write_text(f'#!/bin/sh\n[ "$1 $2 $3 $4" = "exec --on imac --" ] || exit 9\nshift 4; HOME="{dort}" exec "$@"\n')
    for p in programme.iterdir():
        p.chmod(0o755)

    def lauf(rechner, inhalt=b"bild"):
        quelle = (dort if rechner else hier) / ".openspec/fuer-dich/bilder" / ROT
        quelle.parent.mkdir(parents=True, exist_ok=True)
        quelle.unlink(missing_ok=True)
        if inhalt is not None:
            quelle.write_bytes(inhalt)
        umgebung = {k: v for k, v in os.environ.items() if k != "OPENSPEC_THEMEN_DIR"}
        return subprocess.run(["sh", "-c", befehl, "sh", rechner, "-", ROT, ROT, str(ziel), "100", fern], capture_output=True, text=True,
                              timeout=20, env={**umgebung, "HOME": str(hier), "PATH": f"{programme}:{os.environ['PATH']}"})
    lauf.bild = ziel / ROT
    return lauf


@braucht_node
@pytest.mark.parametrize("rechner", ["", "imac"])
def test_holen_echt_und_danach_ohne_quelle(holen, rechner):
    r = holen(rechner)
    assert r.returncode == 0 and "pixelWidth: 8" in r.stdout, r.stderr
    assert holen.bild.read_bytes() == b"bild"
    os.utime(holen.bild, (time.time() - 13 * TAG,) * 2)
    assert holen(rechner, inhalt=None).returncode == 0
    assert time.time() - holen.bild.stat().st_mtime < 60, "Gezeigtes fällt nicht unter das Aufräumen"


@braucht_node
@pytest.mark.parametrize("rechner", ["", "imac"])
@pytest.mark.parametrize("inhalt", [None, b"x" * 101])
def test_holen_scheitert_sauber(holen, rechner, inhalt):
    assert holen(rechner, inhalt=inhalt).returncode != 0
    assert not holen.bild.exists() and not list(holen.bild.parent.glob("*.tmp"))
