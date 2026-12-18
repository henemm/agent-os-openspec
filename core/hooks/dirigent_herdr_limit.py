"""Nutzungslimit im neuen Dirigenten (#1153): Limit-Meldung je eigener ruhender Sitzung aus
`info["screen"]` lesen, den Rechner bis zur Ruecksetzzeit sperren und die Sitzung danach einmal
mit `dirigent_limit.FORTSETZEN` anstossen (`hc send`, die einzige Eingabe in eine Sitzung)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dirigent_herdr_plaetze as dhp  # noqa: E402
import dirigent_limit as dl  # noqa: E402

GRUND_S = 15 * 60  # so lange nach `bis` haelt die Sperre eine Aufgabe ohne Grund fest


def _fortsetzen(dh, adr: str, fort: dict, jetzt: float, out: list) -> bool:
    """Einmal `FORTSETZEN` senden, danach RUHE_S lang nicht; True, wenn gesendet."""
    if jetzt - fort.get(adr, float("-inf")) < dl.RUHE_S:
        return True
    res = dh._hc(["send", adr, dl.FORTSETZEN])
    if res is None or res[0] != 0:
        out.append(f"Nutzungslimit: Fortsetzen an {adr} gescheitert")
        return False
    fort[adr] = jetzt
    out.append(f"Nutzungslimit vorbei: Sitzung {adr} fortgesetzt")
    return True


def beobachten(dh, eigen: list, soll: list, cfg: dict, zustand: dict, jetzt: float,
               out: list) -> None:
    """`zustand["limit"]` = {Rechner: bis} neu bestimmen; faellige Sitzungen fortsetzen."""
    offen = {s["n"] for s in soll if s.get("status") == "open"
             and not s.get("fremd")}  # #1090: nie der Eintrag eines fremden Repos
    merk, fort, limit = zustand.setdefault("bis", {}), zustand.setdefault("fort", {}), {}
    for info, n in eigen:
        adr, r = info.get("address"), dhp.rechner_von(info.get("address"), cfg)
        st = info.get("status") if isinstance(info.get("status"), dict) else {}
        bis, zeile = dl.auswerten(info.get("screen"), jetzt)
        if n not in offen or st.get("state") not in dl.RUHEND or not zeile or r is None:
            merk.pop(adr, None)
            continue
        bis = merk[adr] = bis or merk.get(adr)  # nach `bis` liest auswerten keine Zeit mehr
        if bis is None:  # alte Meldung (#1020): nicht sperren, nur fortsetzen
            _fortsetzen(dh, adr, fort, jetzt, out)
        elif jetzt < bis + dl.NACHLAUF_S or not _fortsetzen(dh, adr, fort, jetzt, out):
            limit[r] = max(limit.get(r, bis), bis)
    for r, bis in limit.items():
        out.append(f"Rechner {r} am Nutzungslimit bis {time.strftime('%H:%M', time.localtime(bis))}"
                   ": dort startet nichts Neues")
    zustand["limit"] = limit


def gruende(zustand: dict, jetzt: float) -> list:
    """Grund je Aufgabe, die diese Runde nicht startete, solange ein Rechner mehr als
    GRUND_S nach `bis` noch am Limit gesperrt ist."""
    lange = sorted(r for r, bis in (zustand.get("limit") or {}).items() if jetzt - bis > GRUND_S)
    if not lange:
        return []
    return [f"#{n} wartet: Rechner {', '.join(lange)} ist über 15 Minuten nach der "
            "Rücksetzzeit noch am Nutzungslimit (Fortsetzen gelang nicht)"
            for n in zustand.get("wartend") or []]
