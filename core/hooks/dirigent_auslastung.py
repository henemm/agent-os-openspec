#!/usr/bin/env python3
"""Auslastung der Rechner fuer das Cockpit (#1262): Plaetze, Prozessor, Speicher, Sperre.

`auslastung(cfg, messung)` ist rein. Die Sperre kommt aus `dirigent_rechner.sperren`, also aus
derselben Regel wie bei `sitzung-starten.sh --ort`. Als Skript gerufen druckt es
`{"eigener": <Rechner>, "rechner": {...}}` als JSON; es wirft nie (bei Fehler `{}`).

#1370: Zusaetzlich nur fuer die Anzeige die Rechner aus `hc machine ls --json`, die nicht in der Liste
des Dirigenten stehen (Name, `ssh`-Alias und `hc`-Name verglichen). Jeder wird per `hc exec` gemessen, die Plaetze
kommen aus seiner eigenen `rechner.json`; ohne Datei oder Plaetze entfaellt er. `dirigent_rechner.laden()`
und `dirigent_messung.messen()` bleiben unveraendert, der Dirigent startet dort also nichts.
"""
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _zahl(x):
    ok = isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    return x if ok else None  # NaN/inf aus der Messung: dieser Rechner ohne Zahlen (#1262 F001)


def auslastung(cfg, messung) -> dict:
    """{Rechner: {plaetze, prozent, load, kerne, druck, erreichbar, sperre}} fuer Rechner mit Plaetzen."""
    import dirigent_rechner
    messung = messung if isinstance(messung, dict) else {}
    gesperrt = dirigent_rechner.sperren(messung)
    out = {}
    for name, werte in (cfg.items() if isinstance(cfg, dict) else ()):
        plaetze = (werte or {}).get("plaetze") if isinstance(werte, dict) else None
        if not isinstance(plaetze, int) or isinstance(plaetze, bool) or plaetze <= 0:
            continue
        m = messung.get(name) if isinstance(messung.get(name), dict) else {}
        erreichbar = bool(m.get("erreichbar"))
        load, kerne = _zahl(m.get("load")), _zahl(m.get("kerne"))
        if load is None or kerne is None or kerne <= 0:
            load = kerne = None
        prozent = round(load / kerne * 100) if erreichbar and load is not None and kerne and kerne > 0 else None
        out[name] = {"plaetze": plaetze, "prozent": prozent, "load": load if erreichbar else None,
                     "kerne": kerne if erreichbar else None, "druck": m.get("druck") if erreichbar else None,
                     "erreichbar": erreichbar, "sperre": name in gesperrt}
        if erreichbar:  # #1521: gemessene Zaehlung (arbeitend/gesamt/wartet) nur durchreichen, wenn gemessen
            out[name].update({k: m[k] for k in ("arbeitend", "gesamt", "wartet") if isinstance(m.get(k), int)})
            if m.get("system") in ("linux", "macos"):  # #1599: Rechnerart fürs Symbol im Cockpit
                out[name]["system"] = m["system"]
    return out


ZUSATZ_TIMEOUT_S = 20  # je Zusatzrechner (#1370)
TRENNER = "@@@"


def _hc() -> "str | None":
    lokal = Path.home() / ".local" / "bin" / "hc"
    return str(lokal) if lokal.exists() else shutil.which("hc")


def _hc_lauf(hc: str, args: list, frist: float) -> "str | None":
    try:
        r = subprocess.run([hc, *args], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           errors="replace", timeout=frist, close_fds=True)
    except Exception:
        return None
    return r.stdout if r.returncode == 0 else None


def _plaetze(eintraege) -> "int | None":
    """Plaetze des eigenen Eintrags: `zugang: lokal`, sonst einziger ohne ssh/zugang, sonst einziger mit Plaetzen."""
    if not isinstance(eintraege, dict):
        return None
    werte = [w for w in eintraege.values() if isinstance(w, dict)]
    ok = lambda p: isinstance(p, int) and not isinstance(p, bool) and p > 0  # noqa: E731
    for auswahl in ([w for w in werte if w.get("zugang") == "lokal"],
                    [w for w in werte if not w.get("ssh") and not w.get("zugang")],
                    [w for w in werte if ok(w.get("plaetze"))]):
        if len(auswahl) == 1:
            return auswahl[0].get("plaetze") if ok(auswahl[0].get("plaetze")) else None
        if auswahl:
            return None
    return None


def zusatz(cfg) -> "tuple[dict, dict]":
    """({Name: {plaetze}}, {Name: Messung}) der Rechner aus `hc machine ls`, die `cfg` nicht kennt. Wirft nie."""
    import dirigent_messung
    hc = _hc()
    if not hc:
        return {}, {}
    try:
        maschinen = json.loads(_hc_lauf(hc, ["machine", "ls", "--json"], ZUSATZ_TIMEOUT_S) or "{}").get("machines") or []
    except Exception:
        return {}, {}
    cfg = cfg if isinstance(cfg, dict) else {}
    bekannt = {str(n).lower() for n in cfg} | {str(w[f]).lower() for w in cfg.values() if isinstance(w, dict) for f in ("ssh", "hc") if w.get(f)}
    if "Server" in cfg:  # #1532: ohne `ssh` misst der Dirigent ihn ueber diesen Alias
        bekannt.add(dirigent_messung.SERVER_ALIAS.lower())
    befehl = f"{dirigent_messung.SKRIPT}\necho {TRENNER}\ncat ~/.openspec/dirigent/rechner.json 2>/dev/null"
    plaetze, messung = {}, {}
    for m in maschinen if isinstance(maschinen, list) else ():
        name = m.get("name") if isinstance(m, dict) else None
        if not isinstance(name, str) or not name.strip() or name.lower() in bekannt or name in plaetze:
            continue
        aus = _hc_lauf(hc, ["exec", "--on", name, "--timeout", str(ZUSATZ_TIMEOUT_S), "--", "sh", "-c", befehl],
                       ZUSATZ_TIMEOUT_S)
        if not aus or TRENNER not in aus:
            continue
        text, _, datei = aus.partition(TRENNER)
        try:
            p = _plaetze(json.loads(datei))
        except Exception:
            p = None
        werte = dirigent_messung.auswerten(text)
        if p is None or werte is None:
            continue
        plaetze[name], messung[name] = {"plaetze": p}, {"erreichbar": True, **werte}
    return plaetze, messung


def main() -> dict:
    try:
        import dirigent_messung
        import dirigent_rechner
        cfg = dirigent_rechner.laden()
        # #1532: „Server“ ist nur der interne Schluessel, angezeigt wird der Name des Rechners
        anzeige = lambda n: dirigent_messung.SERVER_ALIAS if n == "Server" else n  # noqa: E731
        out = {"eigener": anzeige(dirigent_rechner.eigener(cfg)),
               "rechner": {anzeige(n): w for n, w in auslastung(cfg, dirigent_messung.messen(cfg)).items()}}
    except Exception:
        return {}
    try:  # #1370: nur Anzeige; scheitert es, bleibt die bisherige Ausgabe
        plaetze, messung = zusatz(cfg)
        for name, werte in auslastung(plaetze, messung).items():
            out["rechner"].setdefault(name, werte)
    except Exception:
        pass
    return out


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False))
