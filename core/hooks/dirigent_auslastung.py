#!/usr/bin/env python3
"""Auslastung der Rechner fuer das Cockpit (#1262): Plaetze, Prozessor, Speicher, Sperre.

`auslastung(cfg, messung)` ist rein. Die Sperre kommt aus `dirigent_rechner.sperren`, also aus
derselben Regel wie bei `sitzung-starten.sh --ort`. Als Skript gerufen druckt es
`{"eigener": <Rechner>, "rechner": {...}}` als JSON; es wirft nie (bei Fehler `{}`).
"""
import json
import math
import os
import sys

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
    return out


def main() -> dict:
    try:
        import dirigent_messung
        import dirigent_rechner
        cfg = dirigent_rechner.laden()
        return {"eigener": dirigent_rechner.eigener(cfg), "rechner": auslastung(cfg, dirigent_messung.messen(cfg))}
    except Exception:
        return {}


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False))
