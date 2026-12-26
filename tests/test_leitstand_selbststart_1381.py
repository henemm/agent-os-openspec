"""Leitstand startet selbst, wenn eine Sitzung wartet (#1381), AC-1 bis AC-14.

Spec: docs/specs/issue-1381-leitstand-selbststart.md

`core/hooks/leitstand_start.py sicherstellen` laeuft als echter Prozess gegen Attrappen von
`hc`, `ssh` und der Ortsabfrage (OPENSPEC_ORTSKRIPT) im Temp-Ordner; kein echtes Terminal,
kein Netz, nie das echte ~/.openspec. Je Rechner ein Ordner unter FAKE:
  rolle/<adr>.json   ein Terminal mit Rolle Leitstand (Antwort auf `hc ls --label ...rolle...`)
  get-<adr>.json     Antwort auf `hc get <adr> --json`
  start-<sp>.args    Argumente eines `hc run` (NUL-getrennt, ein Eintrag je Argument)
  aufrufe            jede hc-Befehlszeile
Entfernte Rechner bekommen ein eigenes HOME (FAKE/<name>/home) mit eigener hc-Attrappe; die
ssh-Attrappe setzt RECHNER und HOME und fuehrt den Befehl per `sh -c` aus.

AC-14 ist ein Echtlauf (nur mit OPENSPEC_ECHTLAUF=1).
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
TESTS = Path(__file__).resolve().parent
HOOKS = REPO / "core" / "hooks"
MODUL = HOOKS / "leitstand_start.py"
for _p in (HOOKS, TESTS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from test_herdr_needs_you_1176 import hnu  # noqa: E402,F401

PROJEKT = "mein_projekt"
AGENT = {"leitstand": {"description": "Leitstand", "prompt": "Du bist der Leitstand."}}
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")
SSH_NAME = {"iMac": "imac", "MacBook": "mbp", "Server": "rennwienix"}

HC = r"""#!/bin/sh
d="$FAKE/${RECHNER:-lokal}"
mkdir -p "$d/rolle"
echo "$*" >> "$d/aufrufe"
liste() {
  printf '{"terminals":['; k=""
  for f in "$@"; do [ -f "$f" ] || continue; printf '%s' "$k"; cat "$f"; k=","; done
  printf ']}\n'
}
case "$1" in
  ls)
    [ -f "$d/ls-kaputt" ] && exit 1
    sp=""
    for a in "$@"; do case "$a" in herdr.space=*) sp="${a#herdr.space=}";; esac; done
    if [ -n "$sp" ]; then liste "$d/space-$sp.json"; else liste "$d"/rolle/*.json; fi ;;
  get)
    cat "$d/get-$2.json" 2>/dev/null || cat "$d/rolle/$2.json" 2>/dev/null || exit 1 ;;
  run)
    sp=""; cwd=""; proj=""; vor=""
    for a in "$@"; do
      case "$a" in
        herdr.space=*) sp="${a#herdr.space=}" ;;
        openspec.projekt=*) proj="${a#openspec.projekt=}" ;;
      esac
      [ "$vor" = "--cwd" ] && cwd="$a"
      vor="$a"
    done
    for a in "$@"; do printf '%s\0' "$a"; done > "$d/start-$sp.args"
    if [ -n "$FAKE_RUN_WARTEN" ]; then
      touch "$d/run-laeuft"; i=0
      while [ ! -f "$d/run-weiter" ] && [ $i -lt 400 ]; do sleep 0.05; i=$((i+1)); done
    fi
    [ -f "$d/run-scheitert" ] && exit 1
    t="{\"address\":\"neu-$sp\",\"cwd\":\"$cwd\",\"status\":\"working\",\"agent\":\"claude-code\",\"labels\":{\"openspec.rolle\":\"leitstand\",\"openspec.projekt\":\"$proj\",\"herdr.space\":\"$sp\"}}"
    printf '%s' "$t" > "$d/rolle/neu-$sp.json"
    printf '%s' "$t" > "$d/space-$sp.json"
    printf '{"address":"neu-%s"}\n' "$sp" ;;
  *) exit 0 ;;
esac
"""
SSH = r"""#!/bin/sh
while [ "${1#-}" != "$1" ]; do [ "$1" = -o ] && shift; shift; done
[ -d "$FAKE/$1" ] || exit 255
RECHNER="$1"; HOME="$FAKE/$1/home"; export RECHNER HOME; shift
echo "$*" >> "$FAKE/$RECHNER/ssh-befehle"
cd "$HOME" && sh -c "$*"
"""
ORT = r"""#!/bin/sh
echo "$*" >> "$FAKE/ort-aufrufe"
[ -n "$ORT_LEER" ] && exit 1
echo "ZIEL=$ORT_ZIEL"
echo "ORDNER=$ORT_ORDNER"
echo "GRUND=Testort"
"""


class Welt:
    def __init__(self, tmp):
        self.tmp = tmp
        self.home, self.fake = tmp / "home", tmp / "fake"
        self.bin = self.home / ".local" / "bin"
        self.bin.mkdir(parents=True)
        (self.fake / "lokal").mkdir(parents=True)
        self.projekt = tmp / "Developer" / PROJEKT
        self.projekt.mkdir(parents=True)
        for name, text in (("hc", HC), ("ssh", SSH)):
            (self.bin / name).write_text(text)
            (self.bin / name).chmod(0o755)
        self.ortskript = tmp / "sitzung-starten.sh"
        self.ortskript.write_text(ORT)
        self.ortskript.chmod(0o755)
        self.agent_json(self.home)
        self.umgebung = {k: v for k, v in os.environ.items()
                         if not k.startswith(("OPENSPEC_", "HERDR_", "HC_", "CLAUDE", "FAKE",
                                              "ORT_"))}
        self.umgebung.update(
            HOME=str(self.home), FAKE=str(self.fake), PATH=f"{self.bin}:{os.environ['PATH']}",
            OPENSPEC_ORTSKRIPT=str(self.ortskript), OPENSPEC_LEITSTAND_EIGEN="MacBook",
            ORT_ZIEL="MacBook", ORT_ORDNER=str(self.projekt))

    @staticmethod
    def agent_json(home):
        p = home / ".config" / "herdr-core" / "leitstand-agent.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(AGENT))
        return p

    def entfernt(self, name, agent=True):
        """Einen erreichbaren Rechner mit eigenem HOME und eigener hc-Attrappe anlegen."""
        home = self.fake / name / "home"
        (home / ".local" / "bin").mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.bin / "hc", home / ".local" / "bin" / "hc")
        if agent:
            self.agent_json(home)
        return home

    def rechner(self, *namen):
        p = self.home / ".openspec"
        p.mkdir(exist_ok=True)
        (p / "leitstand.json").write_text(json.dumps({"rechner": list(namen)}))

    def leitstand(self, rechner, adr, projekt=None, cwd=None, status="working",
                  label_in_ls=True):
        """Ein Terminal mit `openspec.rolle=leitstand` (optional mit Projektlabel)."""
        d = self.fake / rechner
        (d / "rolle").mkdir(parents=True, exist_ok=True)
        labels = {"openspec.rolle": "leitstand"}
        if projekt is not None:
            labels["openspec.projekt"] = projekt
        cwd = str(cwd or self.projekt)
        eintrag = {"address": adr, "cwd": cwd, "state": "live", "status": status,
                   "agent": "claude-code"}
        if label_in_ls:
            eintrag["labels"] = labels
        (d / "rolle" / f"{adr}.json").write_text(json.dumps(eintrag))
        (d / f"get-{adr}.json").write_text(json.dumps({
            "address": adr, "cwd": cwd, "labels": labels,
            "status": {"state": status, "msg": None}}))

    def sicherstellen(self, *extra, projekt=PROJEKT, umgebung=None):
        env = dict(self.umgebung, **(umgebung or {}))
        r = subprocess.run([sys.executable, str(MODUL), "sicherstellen", "--projekt", projekt,
                            *extra], capture_output=True, text=True, env=env, cwd=self.tmp,
                           stdin=subprocess.DEVNULL, timeout=60)
        return r.returncode, ergebnis(r.stdout), r.stdout + r.stderr

    def popen(self, *extra, umgebung=None):
        env = dict(self.umgebung, **(umgebung or {}))
        return subprocess.Popen([sys.executable, str(MODUL), "sicherstellen", "--projekt",
                                 PROJEKT, *extra], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, env=env, cwd=self.tmp,
                                stdin=subprocess.DEVNULL)

    def starts(self, rechner="lokal"):
        return [p.read_text().split("\0")[:-1]
                for p in sorted((self.fake / rechner).glob("start-*.args"))]

    def alle_starts(self):
        return [s for d in self.fake.iterdir() if d.is_dir() for s in self.starts(d.name)]

    def hc_aufrufe(self, rechner="lokal", wort="ls"):
        try:
            zeilen = (self.fake / rechner / "aufrufe").read_text().splitlines()
        except OSError:
            return 0
        return sum(1 for z in zeilen if z.split(" ", 1)[0] == wort)

    def ort_aufrufe(self):
        try:
            return (self.fake / "ort-aufrufe").read_text().splitlines()
        except OSError:
            return []

    def claim(self, home=None, projekt=PROJEKT):
        return (home or self.home) / ".openspec" / "leitstand-start" / f"{projekt}.lock"

    def log(self):
        p = self.home / ".claude" / "openspec-leitstand" / "selbststart.log"
        try:
            return p.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []


def ergebnis(stdout):
    for zeile in stdout.splitlines():
        if zeile.startswith("ERGEBNIS="):
            return zeile.split("=", 1)[1].strip()
    return None


@pytest.fixture
def welt(tmp_path):
    return Welt(tmp_path)


def _wert_nach(args, schalter):
    return [args[i + 1] for i, a in enumerate(args[:-1]) if a == schalter]


# --- AC-1: Start, wenn keiner laeuft --------------------------------------------------------

@pytest.mark.parametrize("fall", ["lokal", "entfernt", "ohne_ortsabfrage"])
def test_start_bei_fehlendem_leitstand(welt, fall):
    zusatz = "Wartende Sitzung: mbp/t5"
    extra = ["--auftrag-zusatz", zusatz]
    ziel_rechner, ziel_home = "lokal", welt.home
    if fall == "entfernt":
        welt.umgebung["OPENSPEC_LEITSTAND_EIGEN"] = "iMac"
        ziel_home = welt.entfernt("mbp")
        welt.rechner("mbp")
        ziel_rechner = "mbp"
    elif fall == "ohne_ortsabfrage":
        welt.umgebung["ORT_LEER"] = "1"  # eine Ortsabfrage waere hier „kein Ort“
        extra += ["--ordner", str(welt.projekt), "--ziel", "MacBook"]

    code, erg, out = welt.sicherstellen(*extra)

    assert code == 0 and erg == "gestartet", out
    assert len(welt.alle_starts()) == 1, "genau ein Start"
    (args,) = welt.starts(ziel_rechner)
    assert args[0] == "run"
    for schalter in ("--bg", "--no-parent", "--keep"):
        assert schalter in args
    labels = _wert_nach(args, "--label")
    assert "openspec.rolle=leitstand" in labels
    assert f"openspec.projekt={PROJEKT}" in labels
    assert any(re.fullmatch(r"herdr\.space=sp[0-9a-f]{8,}", lab) for lab in labels), labels
    assert _wert_nach(args, "--cwd") == [str(welt.projekt)]
    befehl = args[args.index("--") + 1:]
    assert befehl[0] == "env" and befehl[1].startswith("PATH=/opt/homebrew/bin:")  # #1673
    assert befehl[2] == "claude"
    assert _wert_nach(befehl, "--agent") == ["leitstand"]
    assert json.loads(_wert_nach(befehl, "--agents")[0]) == AGENT
    auftrag = befehl[-1]
    assert PROJEKT in auftrag and "automatisch" in auftrag.lower() and zusatz in auftrag
    assert not any("herdr-app" in a or "space.new" in a for a in args)
    assert not welt.claim(ziel_home).exists(), "Claim nach dem Start freigegeben"
    if fall == "ohne_ortsabfrage":
        assert welt.ort_aufrufe() == []
    else:
        assert welt.ort_aufrufe() == [f"--ort {PROJEKT}"]


# --- AC-2: vorhandener Leitstand, jeder Zustand ---------------------------------------------

@pytest.mark.parametrize("fall", ["label_blocked", "label_idle_anderer_ordner",
                                  "label_andere_schreibweise", "ohne_label_ordner",
                                  "ohne_label_worktree"])
def test_kein_start_bei_vorhandenem_leitstand(welt, fall):
    if fall == "label_blocked":
        welt.leitstand("lokal", "t3", projekt=PROJEKT, status="blocked")
    elif fall == "label_idle_anderer_ordner":
        welt.leitstand("lokal", "t3", projekt=PROJEKT, cwd="/x/irgendwo", status="idle")
    elif fall == "label_andere_schreibweise":
        welt.leitstand("lokal", "t3", projekt="Mein-Projekt", cwd="/x/irgendwo")
    elif fall == "ohne_label_ordner":
        welt.leitstand("lokal", "t3", label_in_ls=False, status=None)
    else:
        welt.leitstand("lokal", "t3", label_in_ls=False,
                       cwd=f"/x/{PROJEKT}/.claude/worktrees/issue-9")

    code, erg, out = welt.sicherstellen()

    assert code == 0 and erg == "vorhanden", out
    assert welt.alle_starts() == []
    assert not welt.claim().exists()


# --- AC-3: Leitstand eines anderen Projekts -------------------------------------------------

def test_leitstand_anderes_projekt_zaehlt_nicht(welt):
    welt.leitstand("lokal", "t3", projekt="anderes", cwd="/x/anderes")
    welt.leitstand("lokal", "t4", projekt="anderes", cwd=str(welt.projekt))  # Label gewinnt
    welt.leitstand("lokal", "t5", label_in_ls=False, cwd=f"/x/{PROJEKT}_2")

    code, erg, out = welt.sicherstellen()

    assert code == 0 and erg == "gestartet", out
    assert len(welt.starts()) == 1


# --- AC-4: Leitstand auf einem anderen Rechner ----------------------------------------------

@pytest.mark.parametrize("mit_label", [True, False])
def test_leitstand_auf_anderem_rechner_verhindert_start(welt, mit_label):
    welt.entfernt("imac")
    welt.rechner("imac")
    if mit_label:
        welt.leitstand("imac", "t7", projekt=PROJEKT, status="blocked")
    else:
        welt.leitstand("imac", "t7", label_in_ls=False, cwd=f"/Users/x/Developer/{PROJEKT}")

    code, erg, out = welt.sicherstellen()

    assert code == 0 and erg == "vorhanden", out
    assert welt.alle_starts() == []
    assert welt.hc_aufrufe("imac") >= 1, "der andere Rechner wurde gefragt"


# --- AC-5: Rechner nicht erreichbar ---------------------------------------------------------

def test_nicht_erreichbarer_rechner_kein_start(welt):
    welt.entfernt("imac")
    welt.rechner("imac", "aus")  # fuer „aus“ gibt es keinen Ordner: ssh endet mit 255

    code, erg, out = welt.sicherstellen()

    assert code == 0 and erg == "nicht-erreichbar", out
    assert welt.alle_starts() == []
    assert not welt.claim().exists()
    zeilen = welt.log()
    assert len(zeilen) == 1
    assert "nicht-erreichbar" in zeilen[0] and "aus" in zeilen[0].split(" ", 3)[3]


# --- AC-6: zwei gleichzeitige Aufrufe -------------------------------------------------------

def test_zwei_gleichzeitige_aufrufe_ein_start(welt):
    welt.umgebung["FAKE_RUN_WARTEN"] = "1"  # `hc run` haelt an, bis run-weiter da ist
    erster = welt.popen()
    try:
        bis = time.monotonic() + 20
        while not (welt.fake / "lokal" / "run-laeuft").exists():
            assert erster.poll() is None, erster.communicate()
            assert time.monotonic() < bis, "erster Aufruf startet nicht"
            time.sleep(0.02)
        assert welt.claim().is_dir(), "Claim liegt waehrend des Starts"

        code, erg, out = welt.sicherstellen()
        assert code == 0 and erg == "anderer-startet", out
    finally:
        (welt.fake / "lokal" / "run-weiter").touch()
        out1, err1 = erster.communicate(timeout=30)

    assert erster.returncode == 0 and ergebnis(out1) == "gestartet", out1 + err1
    assert len(welt.starts()) == 1, "genau ein Start"
    assert not welt.claim().exists()


# --- AC-7: verwaister Claim -----------------------------------------------------------------

def test_verwaister_claim_wird_uebernommen(welt):
    claim = welt.claim()
    claim.mkdir(parents=True)

    code, erg, out = welt.sicherstellen()
    assert code == 0 and erg == "anderer-startet", out  # frischer Claim gilt
    assert welt.starts() == []

    alt = time.time() - 200
    os.utime(claim, (alt, alt))
    code, erg, out = welt.sicherstellen()

    assert code == 0 and erg == "gestartet", out
    assert len(welt.starts()) == 1
    assert not claim.exists(), "uebernommener Claim wird nach dem Start freigegeben"


# --- AC-8: Entprellung ----------------------------------------------------------------------

def test_entprellung_60_sekunden(welt):
    code, erg, out = welt.sicherstellen("--entprellen")
    assert code == 0 and erg == "gestartet", out
    abfragen = welt.hc_aufrufe()
    assert abfragen >= 1

    code, _, out = welt.sicherstellen("--entprellen")
    assert code == 0, out
    assert welt.hc_aufrufe() == abfragen, "innerhalb von 60 s keine zweite Pruefung"
    assert len(welt.starts()) == 1

    code, erg, out = welt.sicherstellen("--entprellen", projekt="anderes_projekt")
    assert code == 0 and erg == "gestartet", out  # Entprellung gilt je Projekt
    abfragen = welt.hc_aufrufe()

    code, erg, out = welt.sicherstellen()  # ohne --entprellen (kein Hook-Aufruf): prueft
    assert code == 0 and erg == "vorhanden", out
    assert welt.hc_aufrufe() > abfragen
    abfragen = welt.hc_aufrufe()

    alt = time.time() - 120
    for p in (welt.home / ".openspec" / "leitstand-start").rglob("*"):
        os.utime(p, (alt, alt))
    code, erg, out = welt.sicherstellen("--entprellen")
    assert code == 0 and erg == "vorhanden", out
    assert welt.hc_aufrufe() > abfragen, "nach 60 s wird wieder geprueft"
    assert len(welt.starts()) == 2


# --- AC-9: Ausloeser im Stop-Hook -----------------------------------------------------------

@pytest.fixture
def popen(monkeypatch):
    """Losgeloeste Aufrufe von leitstand_start.py abfangen; alles andere laeuft echt.
    `popen.kaputt = True` laesst den abgefangenen Aufruf mit OSError scheitern."""
    echt = subprocess.Popen

    class Aufrufe(list):
        kaputt = False

    aufrufe = Aufrufe()

    class Attrappe:
        pid = 4242
        returncode = None

        def poll(self):
            return None

    def fake(args, *a, **kw):
        liste = list(args) if isinstance(args, (list, tuple)) else [args]
        if any("leitstand_start" in str(x) for x in liste):
            if aufrufe.kaputt:
                raise OSError("kaputt")
            aufrufe.append(([str(x) for x in liste], kw))
            return Attrappe()
        return echt(args, *a, **kw)

    monkeypatch.setattr(subprocess, "Popen", fake)
    monkeypatch.delenv("OPENSPEC_LEITSTAND_SELBSTSTART", raising=False)
    return aufrufe


WARTEN = "Spec steht.\n\n❗ Du: approved — Spec freigeben"


def _pruefe_aufruf(aufruf):
    args, kw = aufruf
    assert any(a.endswith("leitstand_start.py") for a in args), args
    assert "sicherstellen" in args and "--entprellen" in args
    assert _wert_nach(args, "--projekt") == [PROJEKT]
    assert kw.get("start_new_session") is True


def test_hook_ausloeser(hnu, popen, monkeypatch, tmp_path, capsys):  # noqa: F811
    arbeitsordner = tmp_path / PROJEKT / ".claude" / "worktrees" / "issue-9"
    arbeitsordner.mkdir(parents=True)
    monkeypatch.chdir(arbeitsordner)
    rolle = {"leitstand": False, "kaputt": False}

    def ist_leitstand(binary, term):
        if rolle["kaputt"]:
            raise OSError("hc kaputt")
        return rolle["leitstand"]

    monkeypatch.setattr(hnu, "ist_leitstand", ist_leitstand)
    cwd = str(arbeitsordner)
    stop = {"hook_event_name": "Stop", "last_assistant_message": WARTEN, "cwd": cwd}

    # selbststart: wartende Sitzung ohne Leitstand-Rolle -> genau ein losgeloester Aufruf
    assert hnu.selbststart("t9", "/stub/hc", "approved — Spec freigeben", cwd) is None
    assert len(popen) == 1
    _pruefe_aufruf(popen[0])
    popen.clear()

    # ohne Wartemeldung, als Leitstand, abgeschaltet: kein Aufruf
    assert hnu.selbststart("t9", "/stub/hc", None, cwd) is None
    rolle["leitstand"] = True
    assert hnu.selbststart("t9", "/stub/hc", "Frage", cwd) is None
    rolle["leitstand"] = False
    monkeypatch.setenv("OPENSPEC_LEITSTAND_SELBSTSTART", "0")
    assert hnu.selbststart("t9", "/stub/hc", "Frage", cwd) is None
    monkeypatch.delenv("OPENSPEC_LEITSTAND_SELBSTSTART")
    assert popen == []

    # wirft nie: weder bei scheiterndem Popen noch bei scheiternder Rollenabfrage
    popen.kaputt = True
    assert hnu.selbststart("t9", "/stub/hc", "Frage", cwd) is None
    popen.kaputt = False
    rolle["kaputt"] = True
    assert hnu.selbststart("t9", "/stub/hc", "Frage", cwd) is None
    rolle["kaputt"] = False
    popen.clear()

    # Hook: Stop mit Wartemeldung -> genau ein Aufruf
    hnu.handle(dict(stop))
    assert len(popen) == 1
    _pruefe_aufruf(popen[0])
    popen.clear()

    # Hook: Stop ohne Wartemeldung, Eingabe, Leitstand-Sitzung, Schalter aus -> nichts
    hnu.handle({"hook_event_name": "Stop", "last_assistant_message": "Fertig.", "cwd": cwd})
    hnu.handle({"hook_event_name": "UserPromptSubmit", "prompt": "weiter", "cwd": cwd})
    rolle["leitstand"] = True
    hnu.handle(dict(stop))
    rolle["leitstand"] = False
    monkeypatch.setenv("OPENSPEC_LEITSTAND_SELBSTSTART", "0")
    hnu.handle(dict(stop))
    monkeypatch.delenv("OPENSPEC_LEITSTAND_SELBSTSTART")
    assert popen == []

    # framework_disabled() und Druckmodus (-p: kein Geraet): nichts
    monkeypatch.setattr(hnu, "framework_disabled", lambda: True)
    hnu.handle(dict(stop))
    monkeypatch.setattr(hnu, "framework_disabled", lambda: False)
    monkeypatch.setattr(hnu, "geraet", lambda: None)
    hnu.handle(dict(stop))
    assert popen == []

    out, err = capsys.readouterr()
    assert out == "" and err == "", "der Hook gibt nichts aus"


# --- AC-10: kein Ort, Agent-JSON fehlt ------------------------------------------------------

@pytest.mark.parametrize("fall, erwartet", [
    ("ort_leer", "kein-ort"),
    ("ziel_keins", "kein-ort"),
    ("agent_json_fehlt", "fehler"),
    ("agent_json_fehlt_entfernt", "fehler"),
])
def test_kein_ort_und_agent_json_fehlt(welt, fall, erwartet):
    if fall == "ort_leer":
        welt.umgebung["ORT_LEER"] = "1"
    elif fall == "ziel_keins":
        welt.umgebung.update(ORT_ZIEL="keins", ORT_ORDNER="")
    elif fall == "agent_json_fehlt":
        (welt.home / ".config" / "herdr-core" / "leitstand-agent.json").unlink()
    else:
        welt.umgebung["OPENSPEC_LEITSTAND_EIGEN"] = "iMac"
        welt.entfernt("mbp", agent=False)  # eigenes HOME hat die Datei, das Ziel nicht

    code, erg, out = welt.sicherstellen()

    assert code == 0 and erg == erwartet, out
    assert welt.alle_starts() == []
    assert not welt.claim().exists()
    if fall == "agent_json_fehlt_entfernt":
        assert not welt.claim(welt.fake / "mbp" / "home").exists()
    zeilen = welt.log()
    assert len(zeilen) == 1 and zeilen[0].split(" ")[2] == erwartet
    assert len(zeilen[0].split(" ", 3)) == 4, "Grund steht in der Zeile"


# --- AC-11: Startbefehl ---------------------------------------------------------------------

def test_startbefehl_labels_ohne_fenster():
    import shlex
    import leitstand_start
    space = "sp" + uuid.uuid4().hex
    auftrag = "Leitstand für mein_projekt, automatisch gestartet; wartet: \"mbp/t5\" $HOME"
    befehl = leitstand_start.startbefehl(PROJEKT, "/Users/x/Developer/mein projekt", auftrag,
                                         space)

    assert isinstance(befehl, str)
    teile = shlex.split(befehl)
    assert "--bg" in teile and "--no-parent" in teile and "--keep" in teile
    labels = _wert_nach(teile, "--label")
    assert "openspec.rolle=leitstand" in labels
    assert f"openspec.projekt={PROJEKT}" in labels
    assert any(lab.startswith("herdr.space=") and space.removeprefix("sp") in lab
               for lab in labels), labels
    assert _wert_nach(teile, "--cwd") == ["/Users/x/Developer/mein projekt"]
    assert "claude" in teile and _wert_nach(teile, "--agent") == ["leitstand"]
    assert "--agents" in teile
    assert teile[-1] == auftrag, "Auftrag bleibt ein einziges, unverändertes Argument"
    assert "herdr-app" not in befehl and "space.new" not in befehl


# --- AC-12: eine Logzeile je Entscheidung ---------------------------------------------------

def test_logzeile_je_entscheidung(welt):
    agent = welt.home / ".config" / "herdr-core" / "leitstand-agent.json"
    schritte = []

    def schritt(erwartet, vorher=None, nachher=None, umgebung=None):
        if vorher:
            vorher()
        n = len(welt.log())
        code, erg, out = welt.sicherstellen(umgebung=umgebung)
        assert code == 0 and erg == erwartet, out
        zeilen = welt.log()
        assert len(zeilen) == n + 1, f"{erwartet}: genau eine neue Zeile"
        teile = zeilen[-1].split(" ")
        assert ISO_RE.match(teile[0]), zeilen[-1]
        assert teile[1] == PROJEKT and teile[2] == erwartet, zeilen[-1]
        schritte.append(erwartet)
        if nachher:
            nachher()

    schritt("kein-ort", umgebung={"ORT_LEER": "1"})
    schritt("fehler", vorher=agent.unlink, nachher=lambda: welt.agent_json(welt.home))
    schritt("nicht-erreichbar", vorher=lambda: welt.rechner("aus"),
            nachher=lambda: welt.rechner())
    schritt("anderer-startet", vorher=lambda: welt.claim().mkdir(parents=True),
            nachher=lambda: welt.claim().rmdir())
    schritt("fehler", vorher=(welt.fake / "lokal" / "run-scheitert").touch,
            nachher=(welt.fake / "lokal" / "run-scheitert").unlink)
    assert not welt.claim().exists(), "gescheiterter Start gibt den Claim frei"
    for f in (welt.fake / "lokal").glob("start-*.args"):
        f.unlink()
    schritt("gestartet")
    schritt("vorhanden")
    assert len(welt.log()) == len(schritte)


# --- AC-13: Doku ----------------------------------------------------------------------------

def test_doku_nennt_selbststart():
    text = (REPO / "docs" / "bedienung.md").read_text(encoding="utf-8")
    beginn = text.index("**Leitstand je Projekt")
    rest = text[beginn:]
    ende = re.search(r"^#", rest, re.M)
    abschnitt = rest[:ende.start()] if ende else rest
    assert "Selbststart" in abschnitt
    assert "OPENSPEC_LEITSTAND_SELBSTSTART" in abschnitt
    agent = (REPO / "core" / "agents" / "leitstand.md").read_text(encoding="utf-8")
    assert "automatisch gestartet" in agent


# --- F001: echter Ordnername geht an die Ortsabfrage, Vergleich normalisiert -----------------

def test_hook_uebergibt_echten_ordnernamen(hnu, popen, monkeypatch):  # noqa: F811
    monkeypatch.setattr(hnu, "ist_leitstand", lambda binary, term: False)
    cwd = "/Users/x/Developer/agent-os-openspec/.claude/worktrees/issue-1"
    assert hnu.selbststart("t9", "/stub/hc", "Frage", cwd) is None
    assert len(popen) == 1
    assert _wert_nach(popen[0][0], "--projekt") == ["agent-os-openspec"]


@pytest.mark.parametrize("label", ["agent_os_openspec", "agent-os-openspec"])
def test_echter_name_ortsabfrage_und_vergleich(welt, label):
    code, erg, out = welt.sicherstellen(projekt="agent-os-openspec")
    assert code == 0 and erg == "gestartet", out
    assert welt.ort_aufrufe() == ["--ort agent-os-openspec"]
    (args,) = welt.starts()
    assert "openspec.projekt=agent-os-openspec" in _wert_nach(args, "--label")
    for f in (welt.fake / "lokal" / "rolle").glob("*.json"):
        f.unlink()
    welt.leitstand("lokal", "t3", projekt=label, cwd="/x/irgendwo")

    code, erg, out = welt.sicherstellen(projekt="agent-os-openspec")
    assert code == 0 and erg == "vorhanden", out


# --- AC-14: Echtlauf auf dem MacBook Pro ----------------------------------------------------

def test_echtlauf_macbook(tmp_path):
    if os.environ.get("OPENSPEC_ECHTLAUF") != "1":
        pytest.skip("Echtlauf nur mit OPENSPEC_ECHTLAUF=1 (MacBook Pro)")
    hc = str(Path.home() / ".local" / "bin" / "hc")
    if not os.access(hc, os.X_OK):
        hc = shutil.which("hc")
    assert hc, "echtes hc fehlt"
    projekt = "wegwerf_selbststart_" + uuid.uuid4().hex[:8]
    ordner = tmp_path / projekt
    ordner.mkdir()
    eigen = os.environ.get("OPENSPEC_LEITSTAND_EIGEN", "MacBook")
    pfad = os.pathsep.join(p for p in os.environ.get("PATH", "").split(os.pathsep)
                           if not os.path.basename(p.rstrip("/")).startswith("ssh-sperre-1170-"))
    env = dict(os.environ, OPENSPEC_LEITSTAND_EIGEN=eigen, PATH=pfad)
    log = Path.home() / ".claude" / "openspec-leitstand" / "selbststart.log"

    def aufruf():
        r = subprocess.run([sys.executable, str(MODUL), "sicherstellen", "--projekt", projekt,
                            "--ordner", str(ordner), "--ziel", eigen,
                            "--auftrag-zusatz", "Echtlauf #1381, bitte nichts tun"],
                           capture_output=True, text=True, env=env, timeout=120,
                           stdin=subprocess.DEVNULL)
        assert r.returncode == 0, r.stdout + r.stderr
        return ergebnis(r.stdout)

    def eigene():
        r = subprocess.run([hc, "ls", "--label", f"openspec.projekt={projekt}", "--json"],
                           capture_output=True, text=True, timeout=20,
                           stdin=subprocess.DEVNULL)
        return [t["address"] for t in json.loads(r.stdout).get("terminals", [])]

    try:
        assert aufruf() == "gestartet"
        adressen = eigene()
        assert len(adressen) == 1, adressen
        zeilen = [z for z in log.read_text(encoding="utf-8").splitlines() if f" {projekt} " in z]
        assert zeilen and zeilen[-1].split(" ")[2] == "gestartet"
        assert aufruf() == "vorhanden"
        assert eigene() == adressen, "kein zweiter Leitstand"
    finally:
        for adr in eigene():  # nur Terminals mit dem eigenen Wegwerf-Projektlabel
            subprocess.run([hc, "kill", adr], capture_output=True, timeout=20,
                           stdin=subprocess.DEVNULL)
