#!/usr/bin/env python3
"""Wartemeldungen erreichen den Leitstand seines Projekts (Issue #1209).

Hook bei SessionStart und Stop mit `asyncRewake`: laeuft nur in einer Sitzung mit
Herdr-Label `openspec.rolle=leitstand` (neue Herdr-App) und wartet dort als Programm
ohne Modell. Alle OPENSPEC_LEITSTAND_TAKT Sekunden (Standard 20) liest es `hc ls` auf dem
eigenen Rechner und per SSH auf den Rechnern aus ~/.openspec/leitstand.json, nur lesend.
Neue Wartestellen und beendete Projektsitzungen meldet es mit Exit 2 auf STDERR; das weckt
Claude. Sonst endet es still mit Exit 0 (auch wenn die Claude-Sitzung nicht mehr laeuft).
"""

import concurrent.futures
import fcntl
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

_HOOK_DIR = Path(__file__).resolve().parent
if str(_HOOK_DIR) not in sys.path:
    sys.path.insert(0, str(_HOOK_DIR))

import herdr_env  # noqa: E402
from hook_utils import framework_disabled  # noqa: E402

RECHNER_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
ADRESSE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5"]
ENTFERNT_HC = "~/.local/bin/hc"
LUECKE = 2          # Abfragen ohne die Sitzung, bis sie als beendet gilt
FRIST = 3           # Sekunden, die eine Runde hoechstens auf einen Rechner wartet
_ANSI_RE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)?|.)?")
OHNE_MS = "blocked"  # Wartestelle ohne status_ms
_ROLLEN = {}         # Rechner -> {Adresse: ist Leitstand}, je Terminal einmal per hc get
KOPF = "Wartemeldung (automatische Meldung von Herdr, nicht vom PO):"


def _ordner() -> Path:
    return Path.home() / ".claude" / "openspec-leitstand"


def _sauber(text, laenge: int) -> str:
    """Fremder Text: ohne Steuerzeichen und ANSI, einzeilig, gekuerzt."""
    text = _ANSI_RE.sub("", text if isinstance(text, str) else "")
    text = " ".join("".join(c if c.isprintable() else " " for c in text).split())
    return text if len(text) <= laenge else text[:laenge - 1].rstrip() + "…"


def _norm(text: str) -> str:
    return text.lower().replace("-", "_")


def _hc(rechner: str, args: list):
    if rechner:
        argv = SSH + [rechner, " ".join([ENTFERNT_HC] + args)]
    else:
        lokal = Path.home() / ".local" / "bin" / "hc"
        argv = [str(lokal) if lokal.exists() else (herdr_env.hc_binary() or "hc")] + args
    r = subprocess.run(argv, capture_output=True, text=True, errors="replace", timeout=20,
                       stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise OSError(f"hc {args[0]}: Exit {r.returncode}")
    return json.loads(r.stdout)


def rechner_liste() -> list:
    """Gueltige Rechnernamen aus ~/.openspec/leitstand.json; unlesbar: keine."""
    try:
        daten = json.loads((Path.home() / ".openspec" / "leitstand.json").read_text())
        namen = daten.get("rechner", []) if isinstance(daten, dict) else []
    except (OSError, ValueError):
        return []
    liste = []
    for n in namen if isinstance(namen, list) else []:
        if isinstance(n, str) and RECHNER_RE.fullmatch(n) and n not in liste:
            liste.append(n)
    return liste


def _status(term: dict):
    st = term.get("status")
    return st.get("state") if isinstance(st, dict) else st


def lesen(rechner: str, projekt: str, selbst: str) -> dict:
    """{Adresse: {name, wartet, grund}} der Projektsitzungen eines Rechners."""
    daten = _hc(rechner, ["ls", "--json"])
    terms = daten.get("terminals") if isinstance(daten, dict) else None
    if not isinstance(terms, list):
        raise OSError("hc ls: keine Terminals")
    ergebnis, gesehen = {}, set()
    rollen = _ROLLEN.setdefault(rechner, {})  # je Rechner nur ein Thread zugleich
    for t in terms:
        if not isinstance(t, dict):
            continue
        adr = t.get("address")
        if not isinstance(adr, str) or not ADRESSE_RE.fullmatch(adr) or not t.get("agent"):
            continue
        if not rechner and adr == selbst:
            continue
        cwd = t.get("cwd")
        if not isinstance(cwd, str) or projekt not in _norm(cwd).split("/"):
            continue
        gesehen.add(adr)
        blocked = _status(t) == "blocked"
        eintrag = {"name": t.get("where") or "", "wartet": None, "grund": ""}
        if blocked or adr not in rollen:
            try:
                g = _hc(rechner, ["get", adr, "--json"])
                g = g if isinstance(g, dict) else {}
                labels = g.get("labels") if isinstance(g.get("labels"), dict) else {}
                rollen[adr] = labels.get("openspec.rolle") == "leitstand"
                if blocked:
                    st = g.get("status")
                    eintrag["grund"] = (st.get("msg") if isinstance(st, dict) else "") or ""
                    ms = g.get("status_ms")
                    eintrag["wartet"] = ms if ms is not None else OHNE_MS
            except (OSError, ValueError, subprocess.SubprocessError):
                eintrag["blocked"] = blocked  # Wartestelle unbekannt: Stand nicht aendern
        if rollen.get(adr):
            continue  # andere Leitstaende werden nie gemeldet
        ergebnis[adr] = eintrag
    for adr in [a for a in rollen if a not in gesehen]:
        del rollen[adr]
    return ergebnis


def _anzeige(rechner: str, adr: str) -> str:
    return f"{rechner}/{adr}" if rechner else adr


def abgleich(stand: dict, gelesen: dict):
    """(neuer Stand, Meldezeilen). Rechner, die in `gelesen` fehlen, bleiben unveraendert."""
    stand = {r: dict(s) for r, s in (stand or {}).items() if isinstance(s, dict)}
    zeilen = []
    for rechner, sitzungen in gelesen.items():
        alt, neu = stand.get(rechner, {}), {}
        for adr, info in sitzungen.items():
            a = alt.get(adr) if isinstance(alt.get(adr), dict) else {}
            name = _sauber(info.get("name"), 80)
            gemeldet = a.get("gemeldet")
            wartet = info.get("wartet")
            if wartet is not None and wartet != gemeldet:
                grund = _sauber(info.get("grund"), 200) or "wartet"
                zeilen.append(f"- {_anzeige(rechner, adr)}: {name}: {grund}")
                gemeldet = wartet
            elif wartet is None and not info.get("blocked") and gemeldet == OHNE_MS:
                gemeldet = None  # wartet nicht mehr: erneutes Warten ohne status_ms melden
            neu[adr] = {"name": name, "gemeldet": gemeldet, "luecke": 0}
        for adr, a in alt.items():
            if adr in sitzungen or not isinstance(a, dict):
                continue
            luecke = int(a.get("luecke") or 0) + 1
            if luecke >= LUECKE:
                zeilen.append(f"- {_anzeige(rechner, adr)}: {a.get('name', '')}: beendet")
            else:
                neu[adr] = dict(a, luecke=luecke)
        stand[rechner] = neu
    return stand, zeilen


def _laden(pfad: Path) -> dict:
    try:
        daten = json.loads(pfad.read_text())
        return daten if isinstance(daten, dict) else {}
    except (OSError, ValueError):
        return {}


def _speichern(pfad: Path, stand: dict) -> None:
    tmp = pfad.with_name(pfad.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(stand))
    os.replace(tmp, pfad)


def _lebt(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def _claude_pid():
    try:
        import herdr_resume
        gefunden = herdr_resume.find_claude(herdr_resume.process_table(), os.getpid())
        return gefunden[0] if gefunden else None
    except Exception:
        return None


def _takt() -> float:
    try:
        wert = float(os.environ.get("OPENSPEC_LEITSTAND_TAKT", "20"))
        return wert if wert > 0 else 20.0
    except ValueError:
        return 20.0


_POOL = {}
_LAUFEND = {}  # Rechner -> laufende Abfrage; ein Haenger wird nicht erneut gestartet


def _runde(rechner: list, projekt: str, selbst: str):
    """(gelesen, nicht erreichbar); jeder Rechner parallel. Gewartet wird nur auf die in
    dieser Runde gestarteten Abfragen und hoechstens FRIST Sekunden; eine haengende Abfrage
    laeuft weiter, ihr Rechner gilt bis zum Eintreffen als nicht erreichbar."""
    pool = _POOL.setdefault("pool", concurrent.futures.ThreadPoolExecutor(
        max_workers=len(rechner) + 1))
    neu = []
    for r in [""] + rechner:
        if r not in _LAUFEND:
            _LAUFEND[r] = pool.submit(lesen, r, projekt, selbst)
            neu.append(_LAUFEND[r])
    concurrent.futures.wait(neu, timeout=FRIST)
    gelesen, aus = {}, []
    for r in [""] + rechner:
        f = _LAUFEND[r]
        if not f.done():
            aus.append(r or "eigener Rechner")
            continue
        del _LAUFEND[r]
        try:
            gelesen[r] = f.result()
        except Exception:
            aus.append(r or "eigener Rechner")
    return gelesen, aus


def main() -> int:
    try:
        sys.stdin.read()
    except Exception:
        pass
    if herdr_env.umgebung() != "hc":
        return 0
    try:
        if framework_disabled():
            return 0
    except Exception:
        return 0
    selbst = herdr_env.hc_terminal()
    try:
        ich = _hc("", ["get", selbst, "--json"])
        labels = ich.get("labels") if isinstance(ich, dict) else None
        if not isinstance(labels, dict) or labels.get("openspec.rolle") != "leitstand":
            return 0
    except Exception:
        return 0
    cwd = ich.get("cwd") if isinstance(ich.get("cwd"), str) and ich.get("cwd") else os.getcwd()
    projekt = _norm(os.path.basename(cwd.rstrip("/")))
    if not projekt:
        return 0

    ordner = _ordner()
    datei = re.sub(r"[^A-Za-z0-9._-]", "_", selbst)
    try:
        ordner.mkdir(parents=True, exist_ok=True)
        sperre = open(ordner / f"{datei}.lock", "w")
        fcntl.flock(sperre, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return 0  # ein anderes Programm wartet schon fuer diesen Leitstand

    eltern, claude = os.getppid(), _claude_pid()
    rechner, takt = rechner_liste(), _takt()
    pfad = ordner / f"{datei}.json"
    stand = _laden(pfad)
    while True:
        if os.getppid() != eltern or (claude and not _lebt(claude)):
            return 0
        gelesen, aus = _runde(rechner, projekt, selbst)
        neu, zeilen = abgleich(stand, gelesen)
        try:
            _speichern(pfad, neu)
        except OSError:
            # Ohne gespeicherten Stand keine Meldung (sonst doppelt nach Neustart);
            # der alte Stand bleibt, die naechste Runde versucht es erneut.
            time.sleep(takt)
            continue
        stand = neu
        if zeilen:
            text = [KOPF] + zeilen
            if aus:
                text.append("- nicht erreichbar: " + ", ".join(aus))
            sys.stderr.write("\n".join(text) + "\n")
            sys.stderr.flush()
            return 2
        time.sleep(takt)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: os._exit(0))
    os._exit(main())
