"""„Für dich“: Übernimmt eine Nachfolgerin, zieht Offenes in ihre Liste um (#1781)."""

import json

import pytest

import test_herdr_app_sitzungsverlauf_1707 as verlauf  # noqa: F401
from test_fix_706_vorgaengerin import ME, PREV, _kills, _log, _runner, _world
from test_fuer_dich_1779 import ein, fd, liste, stop  # noqa: F401
from test_fuer_dich_ansicht_1779 import ANTWORT, BEREIT, FRAGE, ablage, app, attrappe, braucht_node  # noqa: F401
from test_herdr_app_uebergabe_1116 import CLAUDE, ENV_KEY, _close
from test_herdr_needs_you_1176 import hnu  # noqa: F401

HINWEIS = "Aus der vorigen Sitzung"
OFFEN = [{"id": "q1", "art": "frage", "zeit": 10, "du": "", "text": "Rot oder blau?", "ganz": "", "abgehakt": 0},
         {"id": "a1", "art": "antwort", "zeit": 11, "du": "Wann?", "text": "Morgen.", "ganz": "", "abgehakt": 0}]
ZU = {"id": "z1", "art": "frage", "zeit": 5, "du": "", "text": "Alt?", "ganz": "", "abgehakt": 7}


def lege(heim, term, *eintraege, **mehr):
    ordner = heim / ".openspec/fuer-dich"
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / f"{term}.json").write_text(json.dumps({"eintraege": list(eintraege), **mehr}))


def lies(heim, term):
    pfad = heim / f".openspec/fuer-dich/{term}.json"
    return json.loads(pfad.read_text()) if pfad.exists() else None


def ids(heim, term):
    return [e["id"] for e in (lies(heim, term) or {"eintraege": []})["eintraege"]]


# --- Ablage ---------------------------------------------------------------------------

def test_offenes_zieht_um_abgehaktes_bleibt(fd):  # noqa: F811
    eigen = {**OFFEN[0], "id": "n1", "text": "Neu?"}
    lege(fd.home, "t8", ZU, *OFFEN, name="#12 Alt", zug={"fragen": ["x"], "id": "a1", "folgen": 0})
    lege(fd.home, "t9", eigen, name="#12 Neu")
    fd.fd.uebernehmen("t8", "t9", "egal")
    assert lies(fd.home, "t9") == {"eintraege": [eigen, *({**e, "vorig": True} for e in OFFEN)], "name": "#12 Neu"}
    assert ids(fd.home, "t8") == ["z1"]
    fd.fd.uebernehmen("t8", "t9")
    assert ids(fd.home, "t9") == ["n1", "q1", "a1"]


def test_ziel_ohne_ablage_bekommt_den_namen(fd):  # noqa: F811
    lege(fd.home, "t8", *OFFEN)
    fd.fd.uebernehmen("t8", "t9", "#12 Neu")
    assert lies(fd.home, "t9")["name"] == "#12 Neu" and ids(fd.home, "t9") == ["q1", "a1"]


def test_nach_abbruch_dazwischen_nichts_doppelt(fd):  # noqa: F811
    lege(fd.home, "t8", *OFFEN)
    lege(fd.home, "t9", {**OFFEN[0], "vorig": True, "abgehakt": 99})
    fd.fd.uebernehmen("t8", "t9")
    assert ids(fd.home, "t9") == ["q1", "a1"] and ids(fd.home, "t8") == []
    assert lies(fd.home, "t9")["eintraege"][0]["abgehakt"] == 99


def test_schreiben_des_ziels_scheitert_quelle_bleibt(fd, monkeypatch):  # noqa: F811
    lege(fd.home, "t8", *OFFEN)
    echt = fd.fd.os.replace

    def kaputt(a, b):
        if str(b).endswith("t9.json"):
            raise OSError("voll")
        echt(a, b)
    monkeypatch.setattr(fd.fd.os, "replace", kaputt)
    with pytest.raises(OSError):
        fd.fd.uebernehmen("t8", "t9")
    assert ids(fd.home, "t8") == ["q1", "a1"]


def test_nichts_zu_tun_legt_nichts_an(fd):  # noqa: F811
    fd.fd.uebernehmen("t8", "t9")
    assert not (fd.home / ".openspec/fuer-dich").exists() or not list((fd.home / ".openspec/fuer-dich").iterdir())
    lege(fd.home, "t8", ZU)
    fd.fd.uebernehmen("t8", "t9")
    assert lies(fd.home, "t9") is None
    lege(fd.home, "t9", *OFFEN)
    fd.fd.uebernehmen("t9", "t9")
    assert lies(fd.home, "t9")["eintraege"] == OFFEN


def test_startauftrag_hakt_uebernommenes_nicht_ab(fd, monkeypatch):  # noqa: F811
    lege(fd.home, "t9", {**OFFEN[0], "vorig": True})
    monkeypatch.setattr(fd.fd, "startauftrag", lambda text: text.startswith("/") is False and "Arbeite" in text)
    ein(fd, "Arbeite an #12 weiter.")
    assert [e["abgehakt"] for e in liste(fd)] == [0]
    ein(fd, "Blau.")
    assert liste(fd)[0]["abgehakt"] > 0


STARTZEILE = ["claude", "--model", "opus", "--permission-mode", "auto"]


@pytest.mark.parametrize("argv, prompt, zu", [
    ([*STARTZEILE, "Bitte Issue 5 bauen."], "opus", True), ([*STARTZEILE, "Bitte Issue 5 bauen."], "auto", True),
    ([*STARTZEILE, "Bitte Issue 5 bauen."], "Bitte Issue 5 bauen.", False), (STARTZEILE, "auto", True)])
def test_nur_der_auftrag_zaehlt_als_startauftrag(hnu, monkeypatch, argv, prompt, zu):  # noqa: F811
    """Die Antwort des PO darf wie ein Schalterwert der Startzeile lauten."""
    import herdr_resume
    lege(hnu.home, "t9", OFFEN[0])
    monkeypatch.setattr(herdr_resume, "process_table", dict)
    monkeypatch.setattr(herdr_resume, "find_claude", lambda *a: (1,))
    monkeypatch.setattr(herdr_resume, "process_argv", lambda pid: argv)
    ein(hnu, prompt)
    assert bool(liste(hnu)[0]["abgehakt"]) is zu


# --- Übergabe ---------------------------------------------------------------------------

def _heim(a):
    return a.proj / "_home"


def test_aufraeumer_zieht_nach_dem_schliessen_um(tmp_path):
    a, env = _world(tmp_path, "p", evidence="env")
    lege(_heim(a), PREV, *OFFEN)
    a.welt({PREV: dict(CLAUDE, status={"state": "idle"}, text="x"), ME: dict(CLAUDE, labels={"where": "#12 Neu / 1"})})
    _runner(a, env)
    assert _kills(a) == [PREV], _log(a)
    assert ids(_heim(a), ME) == ["q1", "a1"] and ids(_heim(a), PREV) == []
    assert lies(_heim(a), ME)["name"] == "#12 Neu"
    assert all(e["vorig"] is True for e in lies(_heim(a), ME)["eintraege"])


def test_aufraeumer_zieht_um_wenn_sie_sich_selbst_schloss(tmp_path):
    a, env = _world(tmp_path, "p", evidence="env")
    lege(_heim(a), PREV, *OFFEN)
    a.welt({ME: CLAUDE})
    _runner(a, env)
    assert ids(_heim(a), ME) == ["q1", "a1"], _log(a)


@pytest.mark.parametrize("fall", ["nachfolgerin_weg", "beide_weg", "arbeitet"])
def test_ohne_uebernahme_bleibt_alles_liegen(tmp_path, fall):
    a, env = _world(tmp_path, "p", evidence="env", status="working" if fall == "arbeitet" else "idle",
                    me=fall == "arbeitet")
    lege(_heim(a), PREV, *OFFEN)
    if fall == "beide_weg":
        a.welt({})
    _runner(a, env, timeout_ms="1200")
    assert ids(_heim(a), PREV) == ["q1", "a1"] and lies(_heim(a), ME) is None


@pytest.mark.parametrize("schon_weg", [False, True])
def test_close_prev_zieht_um(tmp_path, schon_weg):
    a, _ = _world(tmp_path, "p")
    lege(_heim(a), PREV, *OFFEN)
    if schon_weg:
        a.welt({ME: CLAUDE})
    res = _close(a, PREV, me=ME, **{ENV_KEY: PREV})
    assert res.stdout.strip() == "CLOSED=yes", res.stdout
    assert ids(_heim(a), ME) == ["q1", "a1"] and ids(_heim(a), PREV) == []


def test_close_prev_ohne_beleg_laesst_alles_liegen(tmp_path):
    a, _ = _world(tmp_path, "p")
    lege(_heim(a), PREV, *OFFEN)
    assert "CLOSED=no" in _close(a, PREV, me=ME).stdout
    assert ids(_heim(a), PREV) == ["q1", "a1"] and lies(_heim(a), ME) is None


def test_close_prev_einer_verschwundenen_ohne_beleg_zieht_nichts_um(tmp_path):
    """Wer nur aufräumt, ist keine Nachfolgerin: weg gilt als Erfolg, das Offene bleibt liegen."""
    a, _ = _world(tmp_path, "p")
    lege(_heim(a), PREV, *OFFEN)
    a.welt({ME: CLAUDE})
    assert _close(a, PREV, me=ME).stdout.strip() == "CLOSED=yes"
    assert ids(_heim(a), PREV) == ["q1", "a1"] and lies(_heim(a), ME) is None


# --- Karte --------------------------------------------------------------------------------

@braucht_node
def test_hinweis_nur_an_uebernommenem(app):  # noqa: F811
    texte = app(BEREIT + 'await auf("D"); fertig(bild().texte);', teil="ticket",
                dateien=ablage({**ANTWORT, "vorig": True}, FRAGE))
    assert texte.count(HINWEIS) == 1
    assert texte.index("Antwort für dich") < texte.index(HINWEIS) < texte.index(f"Du: {ANTWORT['du']}")
