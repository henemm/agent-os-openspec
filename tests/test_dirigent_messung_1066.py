"""#1066: Der Dirigent misst die Auslastung selbst (ohne `lage.py --kapazitaet`).

Spec: docs/specs/fast/dirigent-auslastung-selbst-messen.md (AC-1 bis AC-7).

Vertraege, die diese Tests festlegen (neues Modul `core/hooks/dirigent_messung.py`):
- `messen(cfg: dict, lauf=None) -> dict | None`: misst die Rechner aus `cfg` (Format wie
  `dirigent_rechner.laden()`). `lauf(argv) -> str` liefert die Standardausgabe oder wirft
  (Standard: echter Prozess). Wege je Rechner:
  - eigener (`dirigent_rechner.eigener(cfg)`): `["sh", "-c", <Skript>]`
  - anderer mit `ssh` und Plaetzen > 0:
    `["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "--", <ssh>, <Skript>]`
  - anderer ohne `ssh` oder Rechner ohne Plaetze: kein Aufruf.
  Beide Wege tragen dasselbe Skript. Ergebnis {Rechner: {"erreichbar", "druck", "load",
  "kerne"}} fuer das unveraenderte `dirigent_rechner.sperren`; ein Rechner, dessen Lauf
  wirft oder Unlesbares liefert, wird nicht gesperrt (fehlt oder `erreichbar` ist nicht True);
  gelingt keine einzige Messung -> None. `OPENSPEC_KAPAZITAET=0` ohne `lauf` -> None ohne
  Prozess.
- Das Skript (sh) liest unter Linux `/proc/meminfo` (MemAvailable/MemTotal < 5 % = kritisch)
  und `/proc/loadavg`, Kerne ueber `nproc`, `getconf _NPROCESSORS_ONLN` oder `/proc/cpuinfo`.
  Ist `/proc/meminfo` nicht lesbar: macOS ueber `sysctl` (`kern.memorystatus_vm_pressure_level`
  >= 4 = kritisch, `hw.ncpu`, `vm.loadavg` im Format "{ 1.23 1.10 1.00 }").
- `dirigent_rechner.kapazitaet_holen(lauf=None)` misst ueber `dirigent_messung.messen` die
  Rechner aus `laden()`; kein `lage.py` mehr.

Das Skript laeuft in diesen Tests wirklich unter `sh`, mit echten Ausgabeformaten: der Test
lenkt nur `/proc/` auf einen Fake-Ordner um und stellt Fake-`sysctl`/`nproc`/`getconf`/`uname`
vorne in den PATH (keine Test-Hintertuer im Produktivcode).

Module werden erst im Testkoerper importiert: fehlende Funktionen sind Test-FAIL,
kein Collection-Fehler. Alle Namen und Adressen sind erfunden.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

SSH_PRAEFIX = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "--"]
JETZT = 1_800_000_000.0

MEMINFO = """MemTotal:       16314264 kB
MemFree:          812344 kB
MemAvailable:   {verfuegbar:>8} kB
Buffers:          245676 kB
Cached:          4123456 kB
SwapCached:        12345 kB
Active:          8123456 kB
Inactive:        5123456 kB
SwapTotal:       4194300 kB
SwapFree:        4000000 kB
Dirty:              1234 kB
Shmem:            234567 kB
"""
MEM_TOTAL_KB = 16314264

FAKE_SYSCTL_MAC = """#!/bin/sh
n=0
if [ "$1" = "-n" ]; then n=1; shift; fi
for k in "$@"; do
  case "$k" in
    kern.memorystatus_vm_pressure_level) v="{stufe}" ;;
    hw.ncpu|hw.logicalcpu|hw.logicalcpu_max|hw.activecpu) v="{kerne}" ;;
    vm.loadavg) v="{{ {load} 1.10 1.00 }}" ;;
    *) echo "sysctl: unknown oid '$k'" >&2; exit 1 ;;
  esac
  if [ "$n" = 1 ]; then echo "$v"; else echo "$k: $v"; fi
done
"""
FAKE_SYSCTL_LINUX = """#!/bin/sh
for k in "$@"; do
  case "$k" in -*) continue ;; esac
  echo "sysctl: cannot stat /proc/sys/$(echo "$k" | tr . /): No such file or directory" >&2
done
exit 255
"""


def _m():
    import dirigent_messung
    return dirigent_messung


def _r():
    import dirigent_rechner
    return dirigent_rechner


def _ausfuehrbar(pfad: Path, text: str) -> None:
    pfad.write_text(text)
    pfad.chmod(0o755)


def _linux(ordner: Path, verfuegbar_prozent: float, load: float, kerne: int) -> Path:
    """Fake-Linux: /proc mit meminfo, loadavg, cpuinfo; nproc, getconf, uname im PATH."""
    proc, bin_ = ordner / "proc", ordner / "bin"
    proc.mkdir(parents=True)
    bin_.mkdir()
    verfuegbar = int(MEM_TOTAL_KB * verfuegbar_prozent / 100)
    (proc / "meminfo").write_text(MEMINFO.format(verfuegbar=verfuegbar))
    (proc / "loadavg").write_text(f"{load:.2f} 0.58 0.59 1/467 12345\n")
    (proc / "cpuinfo").write_text("".join(
        f"processor\t: {i}\nvendor_id\t: GenuineIntel\nmodel name\t: Fake CPU\n\n"
        for i in range(kerne)))
    _ausfuehrbar(bin_ / "nproc", f"#!/bin/sh\necho {kerne}\n")
    _ausfuehrbar(bin_ / "getconf", "#!/bin/sh\ncase \"$1\" in _NPROCESSORS_*) "
                                   f"echo {kerne} ;; *) exit 1 ;; esac\n")
    _ausfuehrbar(bin_ / "uname", "#!/bin/sh\necho Linux\n")
    _ausfuehrbar(bin_ / "sysctl", FAKE_SYSCTL_LINUX)
    return ordner


def _mac(ordner: Path, stufe: int, load: float, kerne: int) -> Path:
    """Fake-macOS: kein /proc, Fake-sysctl mit echten Ausgabeformaten."""
    bin_ = ordner / "bin"
    bin_.mkdir(parents=True)
    _ausfuehrbar(bin_ / "sysctl", FAKE_SYSCTL_MAC.format(stufe=stufe, kerne=kerne,
                                                         load=f"{load:.2f}"))
    _ausfuehrbar(bin_ / "getconf", "#!/bin/sh\ncase \"$1\" in _NPROCESSORS_*) "
                                   f"echo {kerne} ;; *) exit 1 ;; esac\n")
    _ausfuehrbar(bin_ / "uname", "#!/bin/sh\necho Darwin\n")
    return ordner


def _skript_ausfuehren(skript: str, ordner: Path) -> str:
    """Das Messskript echt unter sh: /proc/ zeigt auf den Fake-Ordner, Fakes vorn im PATH."""
    umgelenkt = skript.replace("/proc/", f"{ordner}/proc/")
    env = dict(os.environ, PATH=f"{ordner / 'bin'}:{os.environ.get('PATH', '/usr/bin:/bin')}")
    res = subprocess.run(["sh", "-c", umgelenkt], env=env, capture_output=True, text=True,
                         timeout=30, check=True, stdin=subprocess.DEVNULL)
    return res.stdout


class Lauf:
    """Eingesetztes `lauf(argv)`: merkt die Aufrufe, waehlt je Ziel ein Szenario.

    Ziel ist "lokal" fuer `sh -c` und der `ssh`-Name sonst. Szenario: Fake-Ordner (Skript
    laeuft echt), Exception (wird geworfen) oder str (rohe Ausgabe)."""

    def __init__(self, szenarien: dict):
        self.szenarien = szenarien
        self.aufrufe: list = []

    def __call__(self, argv):
        argv = list(argv)
        self.aufrufe.append(argv)
        if argv[:2] == ["sh", "-c"] and len(argv) == 3:
            ziel, skript = "lokal", argv[2]
        elif argv[:6] == SSH_PRAEFIX and len(argv) == 8:
            ziel, skript = argv[6], argv[7]
        else:
            raise AssertionError(f"unerwarteter Aufruf: {argv[:4]}")
        szenario = self.szenarien[ziel]
        if isinstance(szenario, BaseException):
            raise szenario
        if isinstance(szenario, str):
            return szenario
        assert "/proc/meminfo" in skript
        return _skript_ausfuehren(skript, szenario)


def _gesperrt(kapazitaet) -> set:
    return _r().sperren(kapazitaet)


def _erreichbar(kapazitaet, rechner) -> bool:
    return bool(((kapazitaet or {}).get(rechner) or {}).get("erreichbar"))


# --- AC-1 -------------------------------------------------------------------------------

def test_ac1_eigener_linux_kritisch(tmp_path, monkeypatch):
    # Eigener Linux-Rechner, 3 % verfuegbar: gesperrt, ohne ssh und ohne henemm-infra.
    monkeypatch.setenv("HOME", str(tmp_path / "home"))  # kein henemm-infra / lage.py
    (tmp_path / "home").mkdir()
    dirigent = tmp_path / "dirigent"
    dirigent.mkdir()
    (dirigent / "rechner.json").write_text(json.dumps({"Linuxkiste": {"plaetze": 2}}))
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(dirigent))
    lauf = Lauf({"lokal": _linux(tmp_path / "kiste", 3.0, 0.40, 8)})

    got = _r().kapazitaet_holen(lauf=lauf)

    assert _gesperrt(got) == {"Linuxkiste"}
    assert got["Linuxkiste"]["druck"] == "kritisch"
    assert lauf.aufrufe and all(a[0] != "ssh" for a in lauf.aufrufe)
    assert not any("lage.py" in str(x) or "--kapazitaet" in str(x)
                   for a in lauf.aufrufe for x in a)


def test_ac1_linux_genug_speicher_ungesperrt(tmp_path):
    # Gegenprobe: 40 % verfuegbar, Load unter den Kernen -> erreichbar, nicht gesperrt.
    cfg = {"Linuxkiste": {"plaetze": 2, "zugang": "lokal"}}
    lauf = Lauf({"lokal": _linux(tmp_path / "kiste", 40.0, 0.52, 8)})

    got = _m().messen(cfg, lauf=lauf)

    assert _erreichbar(got, "Linuxkiste")
    assert got["Linuxkiste"]["kerne"] == 8
    assert got["Linuxkiste"]["load"] == pytest.approx(0.52)
    assert got["Linuxkiste"]["druck"] != "kritisch"
    assert _gesperrt(got) == set()


@pytest.mark.skipif(not Path("/proc/meminfo").is_file(), reason="nur auf Linux")
def test_ac1_skript_auf_diesem_linux_unveraendert():
    # Das unveraenderte Skript liefert auf dem echten Linux lesbare Werte.
    def echt(argv):
        assert list(argv[:2]) == ["sh", "-c"]
        return subprocess.run(list(argv), capture_output=True, text=True, timeout=30,
                              check=True, stdin=subprocess.DEVNULL).stdout

    got = _m().messen({"Hier": {"plaetze": 1, "zugang": "lokal"}}, lauf=echt)

    werte = got["Hier"]
    assert werte["erreichbar"] is True
    assert isinstance(werte["kerne"], int) and werte["kerne"] >= 1
    assert isinstance(werte["load"], (int, float)) and werte["load"] >= 0


# --- AC-2 -------------------------------------------------------------------------------

@pytest.mark.parametrize("stufe,gesperrt", [(1, False), (2, False), (4, True)])
def test_ac2_mac_druckstufen(tmp_path, stufe, gesperrt):
    # macOS lokal und per ssh: Stufe >= 4 sperrt, 1 und 2 nicht (Load weit unter den Kernen).
    cfg = {"Mac hier": {"plaetze": 2, "zugang": "lokal"},
           "Mac dort": {"plaetze": 3, "ssh": "mac-dort"}}
    lauf = Lauf({"lokal": _mac(tmp_path / "hier", stufe, 1.23, 8),
                 "mac-dort": _mac(tmp_path / "dort", stufe, 1.23, 8)})

    got = _m().messen(cfg, lauf=lauf)

    assert _erreichbar(got, "Mac hier") and _erreichbar(got, "Mac dort")
    assert got["Mac dort"]["kerne"] == 8
    assert got["Mac dort"]["load"] == pytest.approx(1.23)
    erwartet = {"Mac hier", "Mac dort"} if gesperrt else set()
    assert _gesperrt(got) == erwartet


# --- AC-3 -------------------------------------------------------------------------------

def test_ac3_load_gegen_kerne(tmp_path):
    # Load == Kerne sperrt, knapp darunter nicht; Linux (/proc/loadavg) und macOS (vm.loadavg).
    cfg = {"Linux voll": {"plaetze": 2, "zugang": "lokal"},
           "Linux frei": {"plaetze": 2, "ssh": "linux-frei"},
           "Mac voll": {"plaetze": 2, "ssh": "mac-voll"},
           "Mac frei": {"plaetze": 2, "ssh": "mac-frei"}}
    lauf = Lauf({"lokal": _linux(tmp_path / "lv", 40.0, 8.00, 8),
                 "linux-frei": _linux(tmp_path / "lf", 40.0, 7.99, 8),
                 "mac-voll": _mac(tmp_path / "mv", 1, 4.00, 4),
                 "mac-frei": _mac(tmp_path / "mf", 1, 3.50, 4)})

    got = _m().messen(cfg, lauf=lauf)

    assert all(_erreichbar(got, r) for r in cfg)
    assert got["Linux voll"]["load"] == pytest.approx(8.0)
    assert got["Mac voll"]["kerne"] == 4
    assert _gesperrt(got) == {"Linux voll", "Mac voll"}


# --- AC-4 -------------------------------------------------------------------------------

def test_ac4_wege_je_rechner(tmp_path):
    # ssh nur an Rechner mit `ssh` und Plaetzen; der eigene direkt per `sh -c`, einmal je Lauf.
    cfg = {"Eigener": {"plaetze": 2, "zugang": "lokal"},
           "Mit ssh": {"plaetze": 3, "ssh": "host-a"},
           "Ohne Plaetze": {"plaetze": 0, "ssh": "host-b"},
           "Ohne ssh": {"plaetze": 2},
           "Auch mit ssh": {"plaetze": 1, "ssh": "host-c"}}
    lauf = Lauf({"lokal": _linux(tmp_path / "e", 40.0, 0.5, 8),
                 "host-a": _mac(tmp_path / "a", 1, 1.0, 8),
                 "host-c": _linux(tmp_path / "c", 40.0, 0.5, 4)})

    got = _m().messen(cfg, lauf=lauf)

    lokal = [a for a in lauf.aufrufe if a[0] == "sh"]
    ssh = [a for a in lauf.aufrufe if a[0] == "ssh"]
    assert len(lokal) == 1 and lokal[0][:2] == ["sh", "-c"]
    assert sorted(a[6] for a in ssh) == ["host-a", "host-c"]
    assert all(a[:6] == SSH_PRAEFIX and len(a) == 8 for a in ssh)
    assert all(a[7] == lokal[0][2] for a in ssh)  # ein Skript fuer beide Wege
    assert len(lauf.aufrufe) == 3
    assert _erreichbar(got, "Eigener") and _erreichbar(got, "Mit ssh")
    assert _erreichbar(got, "Auch mit ssh")
    assert not _erreichbar(got, "Ohne Plaetze") and not _erreichbar(got, "Ohne ssh")


# --- AC-5 -------------------------------------------------------------------------------

def test_ac5_ausfall_einzeln(tmp_path):
    # Ein Rechner antwortet nicht, einer liefert Unlesbares: beide ungesperrt, der Rest gemessen.
    cfg = {"Weg": {"plaetze": 2, "ssh": "host-weg"},
           "Kaputt": {"plaetze": 2, "ssh": "host-kaputt"},
           "Eigener": {"plaetze": 2, "zugang": "lokal"},
           "Gesund": {"plaetze": 2, "ssh": "host-gesund"}}
    weg = subprocess.CalledProcessError(255, ["ssh"], output="",
                                        stderr="ssh: connect to host host-weg: timed out")
    lauf = Lauf({"host-weg": weg,
                 "host-kaputt": "Permission denied (publickey).\nirgendwas\n",
                 "lokal": _linux(tmp_path / "e", 3.0, 0.5, 8),
                 "host-gesund": _mac(tmp_path / "g", 1, 1.0, 8)})

    got = _m().messen(cfg, lauf=lauf)

    assert len(lauf.aufrufe) == 4
    assert _erreichbar(got, "Eigener") and _erreichbar(got, "Gesund")
    assert not _erreichbar(got, "Weg") and not _erreichbar(got, "Kaputt")
    assert _gesperrt(got) == {"Eigener"}


# --- AC-6 -------------------------------------------------------------------------------

def test_ac6_alles_gescheitert(tmp_path, monkeypatch):
    # Keine Messung gelingt: messen -> None; Dienst schreibt `kapazitaet` ohne lage.py,
    # nichts gesperrt.
    def wirft(argv):
        raise subprocess.TimeoutExpired(list(argv), 5)

    cfg = {"Eigener": {"plaetze": 2, "zugang": "lokal"},
           "Anderer": {"plaetze": 2, "ssh": "host-a"}}
    assert _m().messen(cfg, lauf=wirft) is None
    assert _m().messen(cfg, lauf=lambda argv: "unlesbar\n") is None

    import dirigent_dienst
    r = _r()
    echt = r.kapazitaet_holen
    holen = []

    def holen_mit_ausfall(*a, **k):
        holen.append(1)
        return echt(lauf=wirft)

    monkeypatch.setattr(r, "kapazitaet_holen", holen_mit_ausfall)
    ordner = tmp_path / "dirigent"
    ordner.mkdir()
    (ordner / "rechner.json").write_text(json.dumps(cfg))
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(ordner))

    assert dirigent_dienst._gesperrt(JETZT) == set()

    assert holen == [1]
    zeilen = [json.loads(z) for z in (ordner / "dirigent.log").read_text().splitlines()
              if z.strip()]
    kap = [z for z in zeilen if z["aktion"].get("art") == "kapazitaet"]
    assert len(kap) == 1
    assert kap[0]["auftrag"] == "kapazitaet"
    assert "lage.py" not in kap[0]["ergebnis"]
    assert "--kapazitaet" not in kap[0]["ergebnis"]


# --- AC-7 -------------------------------------------------------------------------------

def test_ac7_schalter_und_kein_lage(monkeypatch):
    # OPENSPEC_KAPAZITAET=0 ohne `lauf`: kein Prozess; im Plugin-Code kein Aufruf von lage.py.
    assert os.environ.get("OPENSPEC_KAPAZITAET") == "0"  # conftest

    def verboten(*a, **k):
        raise AssertionError(f"Prozess gestartet: {a[:1]}")

    m, r = _m(), _r()
    monkeypatch.setattr(subprocess, "run", verboten)
    monkeypatch.setattr(subprocess, "Popen", verboten)
    monkeypatch.setattr(subprocess, "check_output", verboten)
    cfg = {"Eigener": {"plaetze": 2, "zugang": "lokal"},
           "Anderer": {"plaetze": 2, "ssh": "host-a"}}
    assert m.messen(cfg) is None
    assert r.kapazitaet_holen() is None

    treffer = []
    for pfad in sorted((REPO_ROOT / "core").rglob("*")):
        if pfad.suffix not in (".py", ".sh") or not pfad.is_file():
            continue
        for nr, zeile in enumerate(pfad.read_text(encoding="utf-8").splitlines(), 1):
            if "--kapazitaet" in zeile or '"lage.py"' in zeile or "'lage.py'" in zeile:
                treffer.append(f"{pfad.relative_to(REPO_ROOT)}:{nr}")
    assert treffer == []
    doku = (REPO_ROOT / "core" / "commands" / "dirigent.md").read_text(encoding="utf-8")
    assert "lage.py --kapazitaet" not in doku
