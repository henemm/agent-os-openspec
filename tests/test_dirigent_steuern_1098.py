"""#1098: Leitstand-Sitzung steuert Vorhaben ueber den Dienst.

Spec: docs/specs/fast/feat-1098-dienst-steuern.md (AC-1 bis AC-12).

Vertraege, die diese Tests festlegen:
- `dirigent.py auftrag anhalten|weiter <Vorhaben>`, `auftrag reihenfolge <Vorhaben> ...`;
  `<Vorhaben>` = voller Schluessel oder `<Repo>#<N>` (Epic, sonst die einzige Kette mit diesem
  Glied), auch fuer `remove`. Fehler: Exit 1, JSON-Zeile `{"art": "fehler", ...}`.
- `auftraege.json`: Feld `angehalten` je Eintrag; Reihenfolge = Reihenfolge der Liste.
- Sperre `auftraege.lock` (flock) um jede Aenderung der Auftragsliste und des Lagebilds.
- Nach jeder Aenderung zieht der Befehl `lagebild.json` nach (Felder `angehalten`, `neu` je
  Vorhaben; `zeitpunkt` bleibt) und verteilt die Kopien; ohne lesbares Lagebild nennt er den
  naechsten Lauf und schreibt keins.

Befehle laufen als Prozess; gh, herdr und ssh sind Attrappen, die jeden Aufruf vermerken.
Nur erfundene Repos, Nummern und Titel.
"""

import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
DIRIGENT_PY = HOOKS_DIR / "dirigent.py"
sys.path.insert(0, str(HOOKS_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT  # noqa: E402
from test_dirigent_lagebild_1095 import _welt  # noqa: E402
from test_dirigent_sitzung_1097 import (BEREICH, K_EIGEN, Welt,  # noqa: E402
                                        _eigen_bild)

REPO = "repo-alpha"
KA = "kette:repo-alpha#11>repo-alpha#12"
KB = "kette:repo-alpha#21>repo-alpha#22"
KC = "kette:repo-alpha#31>repo-alpha#32"
NEU_TEXT = "neu aufgenommen, Aufgaben folgen beim nächsten Lauf"


# --- Hilfen ------------------------------------------------------------------

class Ort:
    """Ordner des Dienstes im tmp, Attrappen fuer gh/herdr/ssh (vermerken jeden Aufruf)."""

    def __init__(self, tmp_path: Path, ordner: "Path | None" = None):
        from conftest import bisherige_rechner
        self.tmp = tmp_path
        self.ordner = ordner or tmp_path / "dienst"
        bisherige_rechner(self.ordner)
        self.bin, self.marker = tmp_path / "bin", tmp_path / "aufrufe.txt"
        self.kopien = tmp_path / "kopien"
        self.kopien.mkdir()
        self.bin.mkdir()
        for name in ("gh", "herdr"):
            p = self.bin / name
            p.write_text(f"#!/bin/sh\necho {name} >> {self.marker}\nexit 1\n")
            p.chmod(0o755)
        ssh = self.bin / "ssh"  # Ziel-Alias steht nach `--`; Eingabe wird als Kopie abgelegt
        ssh.write_text("#!/bin/sh\nwhile [ \"$1\" != \"--\" ]; do shift; done\n"
                       f"cat > {self.kopien}/\"$2\".json\nexit 0\n")
        ssh.chmod(0o755)

    def env(self, **extra):
        env = {k: v for k, v in os.environ.items()
               if k not in ("HERDR_WORKSPACE_ID", "HERDR_PANE_ID")}
        env.update({"OPENSPEC_DIRIGENT_DIR": str(self.ordner),
                    "PATH": f"{self.bin}:{os.environ.get('PATH', '')}",
                    "HERDR_BIN_PATH": str(self.bin / "herdr"),
                    "HERDR_BIN": str(self.bin / "herdr")})
        env.update(extra)
        return env

    def cli(self, *args, **extra):
        return subprocess.run([sys.executable, str(DIRIGENT_PY), *args], capture_output=True,
                              text=True, env=self.env(**extra), timeout=60, cwd=str(self.tmp))

    def popen(self, *args, **extra):
        return subprocess.Popen([sys.executable, str(DIRIGENT_PY), *args],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                env=self.env(**extra), cwd=str(self.tmp))

    def auftraege(self, liste=None):
        pfad = self.ordner / "auftraege.json"
        if liste is not None:
            pfad.write_text(json.dumps(liste))
        return json.loads(pfad.read_text())

    def bild(self, daten=None):
        pfad = self.ordner / "lagebild.json"
        if daten is not None:
            pfad.write_text(json.dumps(daten, ensure_ascii=False))
        return json.loads(pfad.read_text())

    def keine_abfrage(self):
        assert not self.marker.exists(), "Befehl hat gh oder herdr aufgerufen"


def _kette(n1, n2, **extra):
    return {"schluessel": f"kette:{REPO}#{n1}>{REPO}#{n2}", "art": "kette", "repo": REPO,
            "glieder": [{"repo": REPO, "n": n1}, {"repo": REPO, "n": n2}], **extra}


def _z(kennung, n, zustand, grund=""):
    return {"kennung": kennung, "repo": REPO, "n": n, "titel": f"Testaufgabe {n}",
            "zustand": zustand, "phase": None, "modell": None, "rechner": None, "pane": None,
            "seit": time.time() - 300, "wartet_auf": [], "grund": grund}


def _v(schluessel, zeilen, zeit):
    titel = "Kette " + " > ".join(g.replace("#", " #") for g in schluessel[6:].split(">"))
    return {"schluessel": schluessel, "art": "kette", "titel": titel,
            "bereich": None, "zeitpunkt": zeit, "ausfall": False, "zeilen": zeilen}


def _standard(ort, zeit=None):
    """Zwei Ketten A (11, 12) und B (21, 22), Lagebild mit je einer `als_naechstes`-Zeile."""
    zeit = time.time() - 120 if zeit is None else zeit
    ort.auftraege([_kette(11, 12), _kette(21, 22)])
    ort.bild({"version": 1, "zeitpunkt": zeit,
              "rechner": [{"name": "iMac", "erreichbar": True, "plaetze": 5, "frei": 5},
                          {"name": "MacBook Pro", "erreichbar": True, "plaetze": 4, "frei": 4},
                          {"name": "MacBook Air", "erreichbar": False, "plaetze": 0,
                           "frei": 0}],
              "ereignisse": [],
              "vorhaben": [_v(KA, [_z("A1", 11, "als_naechstes"), _z("A2", 12, "wartet")], zeit),
                           _v(KB, [_z("A3", 21, "als_naechstes"), _z("A4", 22, "wartet")],
                              zeit)]})
    return zeit


def _vorhaben(bild, schluessel):
    treffer = [v for v in bild["vorhaben"] if v["schluessel"] == schluessel]
    assert len(treffer) == 1, bild["vorhaben"]
    return treffer[0]


def _zeile(v, n):
    return next(z for z in v["zeilen"] if z["n"] == n)


def _schluessel(liste):
    return [a["schluessel"] for a in liste]


def _ok(res):
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "Traceback" not in res.stderr
    return res


def _fehler(res):
    assert res.returncode == 1, (res.stdout, res.stderr)
    assert "Traceback" not in res.stderr
    zeilen = [json.loads(z) for z in res.stdout.splitlines() if z.strip().startswith("{")]
    assert any(z.get("art") == "fehler" and z.get("text") for z in zeilen), res.stdout
    return res


def _lage(ort):
    return _ok(ort.cli("lage")).stdout


def _kopfzeile(text, schluessel_titel):
    return next(z for z in text.splitlines() if z.startswith(schluessel_titel))


# --- AC-1 --------------------------------------------------------------------

def test_ac1_add_steht_sofort_als_neu_im_lagebild(tmp_path):
    ort = Ort(tmp_path)
    zeit = _standard(ort)
    _ok(ort.cli("auftrag", "add", REPO, "#31", "#32"))
    bild = ort.bild()
    assert bild["zeitpunkt"] == zeit
    assert _schluessel(bild["vorhaben"]) == [KA, KB, KC]
    v = _vorhaben(bild, KC)
    assert v["neu"] is True and v["ausfall"] is False and v["zeilen"] == []
    assert v["angehalten"] is False
    assert _vorhaben(bild, KA)["neu"] is False
    kopf = _kopfzeile(_lage(ort), "Kette repo-alpha #31")
    assert NEU_TEXT in kopf and "Ausfall" not in kopf
    ort.keine_abfrage()


def test_ac1_add_bestehender_auftrag_hebt_anhalten_nicht_auf(tmp_path):
    ort = Ort(tmp_path)
    _standard(ort)
    _ok(ort.cli("auftrag", "anhalten", KA))
    _ok(ort.cli("auftrag", "add", REPO, "#11", "#12"))
    assert ort.auftraege()[0].get("angehalten") is True
    assert _vorhaben(ort.bild(), KA)["angehalten"] is True


# --- AC-2 --------------------------------------------------------------------

def _waehrend_des_laufs(monkeypatch, dd, tun):
    """`tun()` beim ersten Soll/Ist eines Laufs (Lauf ist unterwegs)."""
    alt, erledigt = dd.ist_sammeln, []

    def ist_sammeln(auftrag, soll, jetzt, **k):
        if not erledigt and soll:
            erledigt.append(True)
            tun()
        return alt(auftrag, soll, jetzt)
    monkeypatch.setattr(dd, "ist_sammeln", ist_sammeln)


def test_ac2_aenderungen_waehrend_des_laufs_im_lagebild_am_laufende(tmp_path, monkeypatch):
    tabelle = {n: "open" for n in (11, 12, 21, 22, 31, 32, 41, 42)}
    dd, ordner, _lage_ist, _starts = _welt(tmp_path, monkeypatch, tabelle)
    dd.auftrag_add(REPO, ["#11", "#12"])
    dd.auftrag_add(REPO, ["#21", "#22"])
    dd.auftrag_add(REPO, ["#41", "#42"])

    def aendern():
        dd.auftrag_add(REPO, ["#31", "#32"])
        dd.auftrag_anhalten(KB)
        dd.auftrag_remove(f"kette:{REPO}#41>{REPO}#42")
        dd.auftrag_reihenfolge([KC, KB])
    _waehrend_des_laufs(monkeypatch, dd, aendern)
    dd.run(jetzt=JETZT)
    bild = json.loads((ordner / "lagebild.json").read_text())
    assert _schluessel(bild["vorhaben"]) == [KC, KB, KA]
    c = _vorhaben(bild, KC)
    assert c["neu"] is True and c["ausfall"] is False
    assert _vorhaben(bild, KB)["angehalten"] is True
    assert _vorhaben(bild, KA)["angehalten"] is False


def test_ac2_bekanntes_vorhaben_mit_gescheiterter_abfrage_bleibt_ausfall(tmp_path, monkeypatch):
    dd, ordner, _lage_ist, _starts = _welt(tmp_path, monkeypatch, {11: "open", 12: "open"})
    dd.auftrag_add(REPO, ["#11", "#12"])

    def kaputt(auftrag, soll, jetzt, **k):
        raise RuntimeError("Abfrage gescheitert (Test)")
    monkeypatch.setattr(dd, "ist_sammeln", kaputt)
    dd.run(jetzt=JETZT)
    v = _vorhaben(json.loads((ordner / "lagebild.json").read_text()), KA)
    assert v["ausfall"] is True and not v.get("neu")


# --- AC-3 --------------------------------------------------------------------

def test_ac3_angehaltenes_vorhaben_startet_nicht_andere_schon(tmp_path, monkeypatch):
    tabelle = {n: "open" for n in (11, 12, 21, 22)}
    dd, ordner, _lage_ist, starts = _welt(tmp_path, monkeypatch, tabelle)
    dd.auftrag_add(REPO, ["#11", "#12"])
    dd.auftrag_add(REPO, ["#21", "#22"])
    dd.auftrag_anhalten(KA)
    dd.run(jetzt=JETZT)
    assert [s[0] for s in starts] == ["#21"]
    z = _zeile(_vorhaben(json.loads((ordner / "lagebild.json").read_text()), KA), 11)
    assert (z["zustand"], z["grund"]) == ("wartet", "angehalten")


def test_ac3_anhalten_nach_laufbeginn_vor_dem_start(tmp_path, monkeypatch):
    tabelle = {n: "open" for n in (11, 12, 21, 22)}
    dd, ordner, _lage_ist, starts = _welt(tmp_path, monkeypatch, tabelle)
    dd.auftrag_add(REPO, ["#11", "#12"])
    dd.auftrag_add(REPO, ["#21", "#22"])
    alt, erledigt = dd._limit_ist, []

    def limit_ist(*a, **k):  # zwischen Soll/Ist und Plan des ersten Vorhabens
        if not erledigt:
            erledigt.append(True)
            dd.auftrag_anhalten(KA)
        return alt(*a, **k)
    monkeypatch.setattr(dd, "_limit_ist", limit_ist)
    dd.run(jetzt=JETZT)
    assert [s[0] for s in starts] == ["#21"]


def test_ac3_ohne_angehaltenes_vorhaben_wie_bisher(tmp_path, monkeypatch):
    tabelle = {n: "open" for n in (11, 12, 21, 22)}
    dd, _ordner, _lage_ist, starts = _welt(tmp_path, monkeypatch, tabelle)
    dd.auftrag_add(REPO, ["#11", "#12"])
    dd.auftrag_add(REPO, ["#21", "#22"])
    dd.run(jetzt=JETZT)
    assert sorted(s[0] for s in starts) == ["#11", "#21"]


# --- AC-4 --------------------------------------------------------------------

def _sitzung(n, pane, status="working"):
    return {"issue": n, "rechner": "iMac", "phase": "phase6_implement", "zustand": "arbeitet",
            "agent_status": status, "seit": JETZT, "pane": pane, "repo": REPO,
            "next": "", "wartet": "", "hintergrund": False}


def test_ac4_laufende_sitzung_wird_weiter_begleitet(tmp_path, monkeypatch):
    from test_dirigent_dienst_895 import _protokoll
    dd, ordner, _lage_ist, starts = _welt(
        tmp_path, monkeypatch, {11: "open", 12: "open", 21: "closed", 22: "open"},
        ist={"sitzungen": [_sitzung(11, "p11"), _sitzung(21, "p21")]})
    dd.auftrag_add(REPO, ["#11", "#12"])
    dd.auftrag_add(REPO, ["#21", "#22"])
    dd.auftrag_anhalten(KA)
    dd.auftrag_anhalten(KB)
    dd.run(jetzt=JETZT)
    assert starts == []
    schliessen = [z for z in _protokoll(ordner) if z["aktion"].get("art") == "schliessen"]
    assert [(z["aktion"].get("pane"), z["ergebnis"]) for z in schliessen] == [("p21", "ok")]
    bild = json.loads((ordner / "lagebild.json").read_text())
    assert _zeile(_vorhaben(bild, KA), 11)["zustand"] == "arbeitet"


# --- AC-5 --------------------------------------------------------------------

def test_ac5_angehalten_kein_stillstand_frist_beginnt_nach_weiter_neu(tmp_path, monkeypatch):
    from test_dirigent_dienst_895 import _protokoll
    dd, ordner, _lage_ist, starts = _welt(tmp_path, monkeypatch, {11: "open", 12: "open"})
    dd.auftrag_add(REPO, ["#11", "#12"])
    dd.auftrag_anhalten(KA)
    for minuten in (0, 16, 40):
        dd.run(jetzt=JETZT + minuten * 60)
    assert starts == []
    assert not [z for z in _protokoll(ordner) if z["aktion"].get("art") == "stillstand"]
    po = dd._lesen("po.json", {})
    assert KA not in (po.get("stillstand") or {})
    dd.auftrag_anhalten(KA, False)
    dd.run(jetzt=JETZT + 41 * 60)
    assert [s[0] for s in starts] == ["#11"]
    assert KA not in (dd._lesen("po.json", {}).get("stillstand") or {})


# --- AC-6 --------------------------------------------------------------------

def test_ac6_weiter_zeigt_sofort_als_naechstes_und_startet(tmp_path, monkeypatch):
    dd, ordner, _lage_ist, starts = _welt(tmp_path, monkeypatch,
                                          {n: "open" for n in (11, 12, 21, 22)})
    ort = Ort(tmp_path, ordner)
    _standard(ort)
    _ok(ort.cli("auftrag", "anhalten", "repo-alpha#11"))
    z = _zeile(_vorhaben(ort.bild(), KA), 11)
    assert (z["zustand"], z["grund"]) == ("wartet", "angehalten")
    assert "angehalten" in _lage(ort)
    _ok(ort.cli("auftrag", "weiter", "repo-alpha#12"))
    v = _vorhaben(ort.bild(), KA)
    assert v["angehalten"] is False and "angehalten" not in ort.auftraege()[0]
    assert _zeile(v, 11)["zustand"] == "als_naechstes"
    assert "angehalten" not in _lage(ort)
    ort.keine_abfrage()
    dd.run(jetzt=JETZT)
    assert "#11" in [s[0] for s in starts]


# --- AC-7 --------------------------------------------------------------------

def test_ac7_reihenfolge_sofort_vorn_nichts_verloren(tmp_path):
    ort = Ort(tmp_path)
    _standard(ort)
    _ok(ort.cli("auftrag", "add", REPO, "#31", "#32"))
    _ok(ort.cli("auftrag", "reihenfolge", "repo-alpha#32", KB))
    assert _schluessel(ort.auftraege()) == [KC, KB, KA]
    assert _schluessel(ort.bild()["vorhaben"]) == [KC, KB, KA]
    lage = _lage(ort)
    assert lage.index("Kette repo-alpha #31") < lage.index("Kette repo-alpha #21") \
        < lage.index("Kette repo-alpha #11")
    ort.keine_abfrage()


def test_ac7_ein_freier_platz_startet_aus_dem_ersten_vorhaben(tmp_path, monkeypatch):
    tabelle = {n: "open" for n in (11, 12, 21, 22)}
    dd, _ordner, _lage_ist, starts = _welt(tmp_path, monkeypatch, tabelle,
                                           ist={"plaetze": {"iMac": 1}})
    dd.auftrag_add(REPO, ["#11", "#12"])
    dd.auftrag_add(REPO, ["#21", "#22"])
    dd.auftrag_reihenfolge(["repo-alpha#21"])
    dd.run(jetzt=JETZT)
    assert [s[0] for s in starts] == ["#21"]


# --- AC-8 --------------------------------------------------------------------

def _dateien(ort):
    return [(ort.ordner / n).read_bytes() for n in ("auftraege.json", "lagebild.json")]


def test_ac8_unbekannt_mehrdeutig_doppelt_aendert_nichts(tmp_path):
    ort = Ort(tmp_path)
    _standard(ort)
    _ok(ort.cli("auftrag", "add", REPO, "#11", "#41"))  # zweite Kette mit Glied 11
    vorher = _dateien(ort)
    for befehl in (("anhalten", "repo-alpha#99"), ("weiter", "kette:gibt-es-nicht"),
                   ("anhalten", "repo-alpha#11"), ("remove", "repo-alpha#11"),
                   ("reihenfolge", KB, "repo-alpha#22"), ("reihenfolge", KB, "repo-alpha#77"),
                   ("anhalten",), ("reihenfolge",)):
        res = ort.cli("auftrag", *befehl)
        assert res.returncode == 1, (befehl, res.stdout, res.stderr)
        assert "Traceback" not in res.stderr
        assert _dateien(ort) == vorher, befehl
    _fehler(ort.cli("auftrag", "anhalten", "repo-alpha#11"))
    assert "mehrdeutig" in ort.cli("auftrag", "anhalten", "repo-alpha#11").stdout
    assert "doppelt" in ort.cli("auftrag", "reihenfolge", KB, "repo-alpha#22").stdout


def test_ac8_anhalten_und_weiter_zweimal_wirkungslos(tmp_path):
    ort = Ort(tmp_path)
    _standard(ort)
    _ok(ort.cli("auftrag", "anhalten", KA))
    nach_erstem = _dateien(ort)
    _ok(ort.cli("auftrag", "anhalten", KA))
    assert _dateien(ort) == nach_erstem
    _ok(ort.cli("auftrag", "weiter", KA))
    _ok(ort.cli("auftrag", "weiter", KA))
    assert "angehalten" not in ort.auftraege()[0]


def test_ac8_remove_kurzform_und_voller_schluessel(tmp_path):
    ort = Ort(tmp_path)
    _standard(ort)
    _ok(ort.cli("auftrag", "remove", "repo-alpha#22"))
    assert _schluessel(ort.auftraege()) == [KA]
    assert _schluessel(ort.bild()["vorhaben"]) == [KA]
    _ok(ort.cli("auftrag", "remove", KA))
    assert ort.auftraege() == []
    res = ort.cli("auftrag", "remove", KA)
    assert res.returncode == 1 and "kein Auftrag" in res.stdout


def test_ac8_epic_kurzform(tmp_path):
    ort = Ort(tmp_path)
    _standard(ort)
    _ok(ort.cli("auftrag", "add", REPO, "#50"))
    _ok(ort.cli("auftrag", "anhalten", "repo-alpha#50"))
    assert [a.get("angehalten") for a in ort.auftraege()] == [None, None, True]


# --- AC-9 --------------------------------------------------------------------

def test_ac9_gleichzeitige_befehle_verlieren_nichts(tmp_path):
    ort = Ort(tmp_path)
    _standard(ort)
    prozesse = [ort.popen("auftrag", "add", REPO, f"#{100 + i}", f"#{200 + i}")
                for i in range(6)]
    prozesse += [ort.popen("auftrag", "anhalten", KA), ort.popen("auftrag", "reihenfolge", KB)]
    for p in prozesse:
        _out, err = p.communicate(timeout=120)
        assert p.returncode == 0 and "Traceback" not in err, err
    liste = ort.auftraege()
    assert len(liste) == 8 and len(set(_schluessel(liste))) == 8
    assert next(a for a in liste if a["schluessel"] == KA).get("angehalten") is True
    bild = ort.bild()
    assert sorted(_schluessel(bild["vorhaben"])) == sorted(_schluessel(liste))
    assert _vorhaben(bild, KA)["angehalten"] is True


def test_ac9_befehl_wartet_auf_auftraege_lock_nicht_auf_dirigent_lock(tmp_path):
    ort = Ort(tmp_path)
    _standard(ort)
    with open(ort.ordner / "dirigent.lock", "a") as lauf:  # ein langer Lauf haelt diese
        fcntl.flock(lauf, fcntl.LOCK_EX)
        _ok(ort.cli("auftrag", "anhalten", KA))
    with open(ort.ordner / "auftraege.lock", "a") as fd:
        fcntl.flock(fd, fcntl.LOCK_EX)
        p = ort.popen("auftrag", "weiter", KA)
        time.sleep(1.5)
        assert p.poll() is None, "Befehl wartet nicht auf auftraege.lock"
        assert ort.auftraege()[0].get("angehalten") is True
        fcntl.flock(fd, fcntl.LOCK_UN)
    p.communicate(timeout=60)
    assert p.returncode == 0
    assert "angehalten" not in ort.auftraege()[0]


def test_ac9_abmelden_des_dienstes_unter_sperre(tmp_path, monkeypatch):
    """Der Dienst nimmt erledigte Vorhaben unter derselben Sperre aus der Liste."""
    ort = Ort(tmp_path)
    _standard(ort)
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(ort.ordner))
    import dirigent_dienst as dd
    with open(ort.ordner / "auftraege.lock", "a") as fd:
        fcntl.flock(fd, fcntl.LOCK_EX)
        import threading
        t = threading.Thread(target=dd.auftrag_remove, args=(KA,))
        t.start()
        t.join(1.5)
        assert t.is_alive(), "auftrag_remove wartet nicht auf auftraege.lock"
        fcntl.flock(fd, fcntl.LOCK_UN)
    t.join(30)
    assert _schluessel(ort.auftraege()) == [KB]


# --- AC-10 -------------------------------------------------------------------

def test_ac10_ohne_lagebild_aenderung_mit_hinweis(tmp_path):
    ort = Ort(tmp_path)
    ort.auftraege([_kette(11, 12)])
    res = _ok(ort.cli("auftrag", "anhalten", KA))
    assert "nächsten Lauf" in res.stdout
    assert ort.auftraege()[0]["angehalten"] is True
    assert not (ort.ordner / "lagebild.json").exists()
    res = _ok(ort.cli("auftrag", "add", REPO, "#21", "#22"))
    assert "nächsten Lauf" in res.stdout
    assert not (ort.ordner / "lagebild.json").exists()


def test_ac10_unlesbares_lagebild_bleibt_unberuehrt(tmp_path):
    ort = Ort(tmp_path)
    ort.auftraege([_kette(11, 12)])
    (ort.ordner / "lagebild.json").write_text("{kaputt")
    res = _ok(ort.cli("auftrag", "reihenfolge", KA))
    assert "nächsten Lauf" in res.stdout
    assert (ort.ordner / "lagebild.json").read_text() == "{kaputt"


# --- AC-11 -------------------------------------------------------------------

def test_ac11_uhrzeit_des_laufs_angehalten_in_lage_und_kopien(tmp_path):
    ort = Ort(tmp_path)
    zeit = _standard(ort, zeit=time.time() - 8 * 60)
    _ok(ort.cli("auftrag", "anhalten", KA, OPENSPEC_LAGEBILD_VERTEILEN="1",
                OPENSPEC_DIRIGENT_RECHNER="Server"))
    bild = ort.bild()
    assert bild["zeitpunkt"] == zeit
    lage = _lage(ort)
    assert "VERALTET" in lage
    assert "angehalten" in _kopfzeile(lage, "Kette repo-alpha #11")
    assert "angehalten" not in _kopfzeile(lage, "Kette repo-alpha #21")
    kopien = sorted(p.stem for p in ort.kopien.iterdir())
    assert kopien == ["imac", "mbp"]  # erreichbar mit ssh, ohne den eigenen Rechner
    kopie = json.loads((ort.kopien / "imac.json").read_text())
    assert _vorhaben(kopie, KA)["angehalten"] is True and kopie["zeitpunkt"] == zeit
    ort.keine_abfrage()


# --- AC-12 -------------------------------------------------------------------

def _befehl(welt, *args):
    return _ok(subprocess.run([sys.executable, str(DIRIGENT_PY), "auftrag", *args],
                              capture_output=True, text=True, env=welt.env(), timeout=60,
                              cwd=str(welt.tmp)))


def test_ac12_sitzungshook_nennt_anhalten_weiter_aufnehmen_einmal(tmp_path):
    welt = Welt(tmp_path)
    welt.anmelden()
    welt.bild(_eigen_bild())
    welt.nachricht()  # erste Nachricht: voller Stand
    _befehl(welt, "anhalten", K_EIGEN)
    text = welt.nachricht()
    assert "angehalten" in text and "Vorhaben" in text
    assert "angehalten" not in welt.nachricht()
    _befehl(welt, "weiter", K_EIGEN)
    assert "fortgesetzt" in welt.nachricht()
    assert "fortgesetzt" not in welt.nachricht()
    _befehl(welt, "add", REPO, "#93", "#94")
    text = welt.nachricht()
    assert "neu aufgenommen" in text and "#93" in text
    assert "neu aufgenommen" not in welt.nachricht()
    assert json.loads((welt.ordner / "auftraege.json").read_text())[-1]["bereich"] == BEREICH


# --- Nachpruefung (adversary-dialog.md) ----------------------------------------

def test_f002_probelauf_startet_kein_angehaltenes_vorhaben(tmp_path, monkeypatch, capsys):
    import test_dirigent_probe_1062 as tp
    allein = {"alpha": {"plaetze": 3, "zugang": "lokal"}}
    w = tp.Welt(tmp_path, monkeypatch, [tp._teil(86), tp._teil(87)], rechner=allein)
    w.dd.auftrag_add(tp.REPO, [f"#{tp.EPIC}"])
    w.dd.auftrag_anhalten(f"{tp.REPO}#{tp.EPIC}")
    code, out, _err = tp._probe(capsys)
    assert code == 0, out
    assert tp._starts(out) == [], out
    assert "angehalten" in out


def test_f003_weiter_beginnt_stillstandsfrist_ohne_lauf_neu(tmp_path):
    ort = Ort(tmp_path)
    _standard(ort)
    (ort.ordner / "po.json").write_text(json.dumps({"stillstand": {KA: time.time() - 1200,
                                                                   KB: time.time() - 1200}}))
    _ok(ort.cli("auftrag", "anhalten", KA))
    _ok(ort.cli("auftrag", "weiter", KA))
    uhr = json.loads((ort.ordner / "po.json").read_text())["stillstand"]
    assert KA not in uhr and KB in uhr


def test_f005_doppelter_schluessel_wird_wie_frueher_ganz_entfernt(tmp_path, monkeypatch):
    ort = Ort(tmp_path)
    ort.auftraege([_kette(11, 12), _kette(21, 22), _kette(11, 12)])
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(ort.ordner))
    import dirigent_dienst as dd
    assert dd.auftrag_anhalten(KA) == KA
    assert dd.auftrag_remove(KA) is True
    assert _schluessel(ort.auftraege()) == [KB]


def test_f006_kaputte_vorhaben_liste_wie_unlesbares_lagebild(tmp_path):
    ort = Ort(tmp_path)
    ort.auftraege([_kette(11, 12)])
    roh = json.dumps({"version": 1, "zeitpunkt": time.time() - 60, "vorhaben": "kaputt"})
    (ort.ordner / "lagebild.json").write_text(roh)
    res = _ok(ort.cli("auftrag", "add", REPO, "#21", "#22"))
    assert "nächsten Lauf" in res.stdout
    assert (ort.ordner / "lagebild.json").read_text() == roh


def test_f007_umgeschaltete_zeile_ohne_alte_dauer(tmp_path):
    ort = Ort(tmp_path)
    _standard(ort)
    seit12 = _zeile(_vorhaben(ort.bild(), KA), 12)["seit"]
    _ok(ort.cli("auftrag", "anhalten", KA))
    v = _vorhaben(ort.bild(), KA)
    assert _zeile(v, 11)["seit"] is None and _zeile(v, 12)["seit"] == seit12
    assert "seit" not in next(z for z in _lage(ort).splitlines() if "#11 " in z)
    _ok(ort.cli("auftrag", "weiter", KA))
    assert _zeile(_vorhaben(ort.bild(), KA), 11)["seit"] is None
