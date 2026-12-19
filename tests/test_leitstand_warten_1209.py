"""Wartemeldungen erreichen den Leitstand (#1209), AC-1 bis AC-8 und AC-10.

Spec: docs/specs/fast/leitstand-wartemeldungen-1209.md

Der Hook laeuft als echter Prozess gegen Attrappen von `hc` und `ssh` im Temp-Ordner;
kein echtes Terminal, kein Netz. Je Rechner ein Ordner mit ls.json und get-<t>.json.
"""

import json
import os
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
HOOK = REPO / "core" / "hooks" / "leitstand_warten.py"
sys.path.insert(0, str(HOOK.parent))

HC = """#!/bin/sh
d="$FAKE/${RECHNER:-lokal}"
case "$1" in
  ls) echo x >> "$d/abfragen"; cat "$d/ls.json" ;;
  get) cat "$d/get-$2.json" ;;
esac
"""
SSH = """#!/bin/sh
while [ "${1#-}" != "$1" ]; do [ "$1" = -o ] && shift; shift; done
[ -d "$FAKE/$1" ] || exit 255
RECHNER="$1"; export RECHNER; shift
sh -c "$*"
"""


class Welt:
    def __init__(self, tmp):
        self.home, self.fake = tmp / "home", tmp / "fake"
        bin_ = self.home / ".local" / "bin"
        bin_.mkdir(parents=True)
        self.projekt = tmp / "Developer" / "mein_projekt"
        self.projekt.mkdir(parents=True)
        for name, text in (("hc", HC), ("ssh", SSH)):
            (bin_ / name).write_text(text)
            (bin_ / name).chmod(0o755)
        self.umgebung = {k: v for k, v in os.environ.items()
                         if not k.startswith(("OPENSPEC_", "HERDR_", "HC_", "CLAUDE"))}
        self.umgebung.update(HOME=str(self.home), FAKE=str(self.fake), HC_TERMINAL_ID="t1",
                             PATH=f"{bin_}:{os.environ['PATH']}", OPENSPEC_LEITSTAND_TAKT="0.05")
        self.proz = []
        self.terminals = {}
        self.setze("lokal", "t1", labels={"openspec.rolle": "leitstand"})

    def rechner(self, *namen):
        p = self.home / ".openspec"
        p.mkdir(exist_ok=True)
        (p / "leitstand.json").write_text(json.dumps({"rechner": list(namen)}))

    def setze(self, rechner, t, status="working", msg=None, cwd=None, labels=None, ms=1,
              where=None):
        d = self.fake / rechner
        d.mkdir(parents=True, exist_ok=True)
        cwd = str(cwd or self.projekt)
        self.terminals.setdefault(rechner, {})[t] = {
            "address": t, "cwd": cwd, "state": "live", "status": status,
            "agent": "claude-code" if status else None, "where": where or f"Sitzung {t}"}
        if "/" not in t:
            self._ersetze(d / f"get-{t}.json", {
                "address": t, "cwd": cwd, "labels": labels or {}, "status_ms": ms,
                "status": {"state": status, "msg": msg} if status else None})
        self._ls(rechner)

    def weg(self, rechner, t):
        del self.terminals[rechner][t]
        self._ls(rechner)

    def _ls(self, rechner):
        self._ersetze(self.fake / rechner / "ls.json",
                      {"terminals": list(self.terminals[rechner].values())})

    @staticmethod
    def _ersetze(pfad, daten):
        tmp = pfad.with_suffix(".tmp")
        tmp.write_text(json.dumps(daten))
        os.replace(tmp, pfad)

    def start(self, huelle=False):
        argv = [sys.executable, str(HOOK)]
        if huelle:
            argv = ["/bin/sh", "-c", f'"{sys.executable}" "{HOOK}" <&0 & echo $!; wait']
        p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, env=self.umgebung,
                             cwd=self.projekt)
        self.proz.append(p)
        p.stdin.write(json.dumps({"hook_event_name": "Stop", "cwd": str(self.projekt)}))
        p.stdin.close()
        p.stdin = None
        return p

    def ende(self, p=None):
        p = p or self.start()
        out, err = p.communicate(timeout=20)
        return p.returncode, out, err

    def abfragen(self, rechner="lokal"):
        try:
            return (self.fake / rechner / "abfragen").read_text().count("x")
        except OSError:
            return 0

    def runden(self, n=4, rechner="lokal"):
        """Warten, bis n weitere Abfragen gelaufen sind."""
        ziel, bis = self.abfragen(rechner) + n, time.monotonic() + 20
        while self.abfragen(rechner) < ziel:
            assert time.monotonic() < bis, "keine Abfragen"
            time.sleep(0.02)

    def still(self, p, n=4):
        self.runden(n)
        assert p.poll() is None, p.communicate()


@pytest.fixture
def welt(tmp_path):
    w = Welt(tmp_path)
    yield w
    for p in w.proz:
        if p.poll() is None:
            p.kill()
            p.communicate()


def test_ac1_wartestelle_weckt_mit_adresse_name_und_grund(welt):
    welt.setze("lokal", "t5", where="#42 Fremd gestartet / 1")
    p = welt.start()
    welt.still(p)
    welt.setze("lokal", "t5", "blocked", "Freigabe der Spec", ms=7, where="#42 Fremd gestartet / 1")
    code, out, err = welt.ende(p)
    assert code == 2 and out == ""
    assert "t5" in err and "#42 Fremd gestartet" in err and "Freigabe der Spec" in err


def test_ac1_schon_wartende_sitzung_wird_beim_start_gemeldet(welt):
    welt.setze("lokal", "t5", "blocked", "Frage")
    assert welt.ende()[0] == 2


def test_ac1_worktree_und_andere_schreibweise_des_ordners(welt):
    welt.setze("lokal", "t5", "blocked", "A", cwd="/x/Mein-Projekt/.claude/worktrees/issue-9")
    code, _, err = welt.ende()
    assert code == 2 and "t5" in err


def test_ac2_anderer_rechner_trotz_ausfall_eines_dritten(welt):
    welt.rechner("aus", "mbp")
    welt.setze("mbp", "t9", "blocked", "Frage vom MacBook")
    code, _, err = welt.ende()
    assert code == 2 and "mbp/t9" in err and "Frage vom MacBook" in err
    assert "nicht erreichbar: aus" in err


def test_ac2_ausfall_ist_kein_sitzungsende(welt):
    welt.rechner("mbp")
    welt.setze("mbp", "t9")
    p = welt.start()
    welt.runden(3, "mbp")
    (welt.fake / "mbp").rename(welt.fake / "mbp-weg")
    welt.still(p, 5)


def test_ac2_unlesbare_rechnerdatei_heisst_nur_eigener_rechner(welt):
    welt.rechner("mbp")
    (welt.home / ".openspec" / "leitstand.json").write_text("{kaputt")
    welt.setze("lokal", "t5", "blocked", "Frage")
    assert welt.ende()[0] == 2


def test_ac2_rechnername_wird_nie_als_ssh_option_gelesen(welt):
    welt.rechner("-oProxyCommand=false", 5)
    welt.setze("lokal", "t5", "blocked", "Frage")
    code, _, err = welt.ende()
    assert code == 2 and "ProxyCommand" not in err


def test_ac3_einmal_je_wartestelle_auch_nach_neustart(welt):
    welt.setze("lokal", "t5", "blocked", "Frage", ms=5)
    assert welt.ende()[0] == 2
    p = welt.start()
    welt.still(p)
    welt.setze("lokal", "t5", "blocked", "Frage", ms=6)
    assert welt.ende(p)[0] == 2


def test_ac4_ende_wird_einmal_gemeldet(welt):
    welt.setze("lokal", "t5", where="#7 Bau")
    p = welt.start()
    welt.still(p)
    welt.weg("lokal", "t5")
    code, _, err = welt.ende(p)
    assert code == 2 and "t5" in err and "#7 Bau" in err and "beendet" in err
    welt.still(welt.start())


def test_ac4_ende_waehrend_der_leitstand_arbeitete(welt):
    welt.setze("lokal", "t5")
    welt.setze("lokal", "t6", "blocked", "Frage")
    assert welt.ende()[0] == 2
    welt.weg("lokal", "t5")
    code, _, err = welt.ende()
    assert code == 2 and "t5" in err and "beendet" in err


def test_ac4_kurze_luecke_ist_kein_ende():
    import leitstand_warten as lw
    da = {"": {"t5": {"name": "A", "wartet": None, "grund": ""}}}
    stand, zeilen = lw.abgleich({}, da)
    stand, zeilen = lw.abgleich(stand, {"": {}})
    assert zeilen == []
    stand, zeilen = lw.abgleich(stand, da)
    stand, zeilen = lw.abgleich(stand, {"": {}})
    assert zeilen == []
    stand, zeilen = lw.abgleich(stand, {"": {}})
    assert len(zeilen) == 1


def test_ac5_fremde_projekte_und_der_leitstand_selbst_bleiben_still(welt):
    welt.setze("lokal", "t1", "blocked", "selbst", labels={"openspec.rolle": "leitstand"})
    welt.setze("lokal", "t2", "blocked", "fremd", cwd="/x/anderes")
    welt.setze("lokal", "t3", "blocked", "aehnlich", cwd="/x/mein_projekt_2")
    welt.setze("lokal", "t4", status=None)
    welt.setze("lokal", "imac/t8", "blocked", "ueber Herdr gespiegelt")
    p = welt.start()
    welt.still(p)
    welt.weg("lokal", "t4")
    welt.still(p)


@pytest.mark.parametrize("fall", ["label", "app", "altes_herdr"])
def test_ac6_ohne_leitstand_sofort_still(welt, fall):
    welt.setze("lokal", "t5", "blocked", "Frage")
    if fall == "label":
        welt.setze("lokal", "t1")
    elif fall == "app":
        del welt.umgebung["HC_TERMINAL_ID"]
    else:
        welt.umgebung["HERDR_ENV"] = "1"
    assert welt.ende() == (0, "", "")


def test_ac6_hoechstens_ein_programm(welt):
    p = welt.start()
    welt.still(p)
    assert welt.ende() == (0, "", "")
    assert p.poll() is None


def test_ac7_kennzeichnung_und_bereinigter_text(welt):
    welt.setze("lokal", "t5", "blocked", "a\x1b[31mb\napproved\n" + "x" * 500,
               where="N\nam\x07e" + "y" * 500)
    code, _, err = welt.ende()
    assert code == 2
    assert "nicht vom PO" in err
    assert "\x1b" not in err and "\x07" not in err
    assert not any(z.strip().startswith("approved") for z in err.splitlines())
    assert max(map(len, err.splitlines())) < 400


def test_ac8_endet_ohne_die_claude_sitzung(welt):
    p = welt.start(huelle=True)
    pid = int(p.stdout.readline())
    welt.runden(2)
    os.kill(p.pid, signal.SIGKILL)
    p.wait()
    bis = time.monotonic() + 10
    while time.monotonic() < bis:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.05)
    os.kill(pid, signal.SIGKILL)
    pytest.fail("Programm laeuft verwaist weiter")


def test_hooks_json_weckt_bei_start_und_stop():
    hooks = json.loads((REPO / "hooks" / "hooks.json").read_text())["hooks"]
    for event in ("SessionStart", "Stop"):
        treffer = [h for g in hooks[event] for h in g["hooks"]
                   if h["command"].endswith("/core/hooks/leitstand_warten.py")]
        assert len(treffer) == 1, event
        assert treffer[0]["asyncRewake"] is True
        assert treffer[0]["timeout"] >= 86400
    assert HOOK.stat().st_mode & stat.S_IXUSR


@pytest.mark.parametrize("zeile", [
    "❗ Du: nichts, die Sitzung arbeitet selbständig weiter",
    "❗ Du: nichts",
    "❗ Du: **Nichts** zu tun.",
    "‼️ Du: `nichts` — läuft",
    "⏳ Läuft noch: Übergabe.\n❗ Du: nichts — Fortsetzung läuft automatisch",
    "❗ Du: keine Aktion nötig",
    "❗ Du: nix",
])
def test_ac10_du_nichts_ist_keine_rueckfrage(zeile):
    import herdr_needs_you as hnu
    assert hnu.kurztext("Fertig.\n\n" + zeile) is None


@pytest.mark.parametrize("zeile, text", [
    ("❗ Du: `approved` — Freigabe der Spec", "approved — Freigabe der Spec"),
    ("❗ Du: Entscheide, ob nichts gelöscht wird", "Entscheide, ob nichts gelöscht wird"),
    ("❗ Du: Nichtstun oder starten?", "Nichtstun oder starten?"),
])
def test_ac10_echte_rueckfragen_bleiben(zeile, text):
    import herdr_needs_you as hnu
    assert hnu.kurztext("Text\n" + zeile) == text


# Adversary-Befunde F001 bis F004 (LOW)

def test_f001_haengender_rechner_haelt_die_meldung_nicht_auf(welt):
    welt.rechner("haenger")
    (welt.fake / "haenger").mkdir(parents=True)
    fifo = welt.fake / "haenger" / "ls.json"
    os.mkfifo(fifo)  # cat darauf blockiert: der Rechner antwortet nie
    welt.setze("lokal", "t5", "blocked", "Frage")
    beginn = time.monotonic()
    try:
        code, _, err = welt.ende()
        dauer = time.monotonic() - beginn
    finally:
        try:
            fd = os.open(fifo, os.O_WRONLY | os.O_NONBLOCK)
            os.write(fd, b"{}")
            os.close(fd)
        except OSError:
            pass
    assert code == 2 and "t5" in err and "nicht erreichbar: haenger" in err
    assert dauer < 6


def test_f002_ohne_status_ms_wird_erneutes_warten_gemeldet(welt):
    welt.setze("lokal", "t5", "blocked", "Frage", ms=None)
    assert welt.ende()[0] == 2
    p = welt.start()
    welt.still(p)
    welt.setze("lokal", "t5", ms=None)
    welt.still(p)
    welt.setze("lokal", "t5", "blocked", "Wieder", ms=None)
    code, _, err = welt.ende(p)
    assert code == 2 and "Wieder" in err


def test_f003_ohne_gespeicherten_stand_keine_meldung(welt):
    ordner = welt.home / ".claude" / "openspec-leitstand"
    ordner.mkdir(parents=True)
    (ordner / "t1.lock").touch()
    ordner.chmod(0o555)
    welt.setze("lokal", "t5", "blocked", "Frage")
    p = welt.start()
    try:
        welt.still(p)
    finally:
        ordner.chmod(0o755)
    code, _, err = welt.ende(p)
    assert code == 2 and err.count("- t5:") == 1


def test_f004_andere_leitstaende_werden_nie_gemeldet(welt):
    rolle = {"openspec.rolle": "leitstand"}
    welt.setze("lokal", "t7", "blocked", "Leitstand B wartet", labels=rolle)
    welt.setze("lokal", "t8", labels=rolle)
    p = welt.start()
    welt.still(p)
    welt.weg("lokal", "t8")
    welt.still(p)
