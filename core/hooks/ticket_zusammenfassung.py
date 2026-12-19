#!/usr/bin/env python3
"""Ticket-Zusammenfassung in Alltagssprache (Issue #1283).

Ein fester Block im Issue-Text mit vier Teilen (Ziel, Warum, Was sich ändert,
Nicht dabei), begrenzt durch zwei HTML-Kommentare. Form und Lese-Regel:
docs/ticket-zusammenfassung.md.

CLI (fail-open, GitHub nicht erreichbar -> ZUSAMMENFASSUNG=offline, Exit 0):
    ticket_zusammenfassung.py read <N>
    ticket_zusammenfassung.py write <N> --ziel T --warum T --aendert T [--aendert T ...] --nicht-dabei T
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

START = "<!-- openspec-zusammenfassung v1 -->"
END = "<!-- /openspec-zusammenfassung -->"
MAX_CHARS = 400
MAX_POINTS = 3
GH_TIMEOUT = 20

_BLOCK_RE = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
_ZIEL_RE = re.compile(r"^\*\*Ziel:\*\*[ \t]*(.*)$", re.MULTILINE)
_WARUM_RE = re.compile(r"^\*\*Warum:\*\*[ \t]*(.*)$", re.MULTILINE)
_AENDERT_RE = re.compile(r"^\*\*Was sich ändert:\*\*[ \t]*\n((?:- .*(?:\n|$))*)", re.MULTILINE)
_NICHT_RE = re.compile(r"^\*\*Nicht dabei:\*\*[ \t]*(.*)$", re.MULTILINE)


def _norm(text) -> str:
    """Zeilenumbrüche (und mehrfache Leerräume) werden zu einem Leerzeichen."""
    return " ".join(str(text or "").split())


def _normalized(parts: dict) -> dict:
    return {
        "ziel": _norm(parts.get("ziel")),
        "warum": _norm(parts.get("warum")),
        "aendert": [_norm(p) for p in (parts.get("aendert") or [])],
        "nicht_dabei": _norm(parts.get("nicht_dabei")),
    }


def validate(parts: dict) -> list:
    """Liste deutscher Mängel; leer = gültig."""
    p = _normalized(parts)
    errors = []
    for key, label in (("ziel", "Ziel"), ("warum", "Warum"), ("nicht_dabei", "Nicht dabei")):
        if not p[key]:
            errors.append(f"{label} fehlt (darf nicht leer sein).")
        elif len(p[key]) > MAX_CHARS:
            errors.append(f"{label} ist zu lang ({len(p[key])} Zeichen, höchstens {MAX_CHARS}).")
    points = p["aendert"]
    if not 1 <= len(points) <= MAX_POINTS:
        errors.append(f"Was sich ändert: 1 bis {MAX_POINTS} Punkte nötig, angegeben {len(points)}.")
    for i, point in enumerate(points, 1):
        if not point:
            errors.append(f"Was sich ändert: Punkt {i} ist leer.")
        elif len(point) > MAX_CHARS:
            errors.append(f"Was sich ändert: Punkt {i} ist zu lang "
                          f"({len(point)} Zeichen, höchstens {MAX_CHARS}).")
    return errors


def build(parts: dict) -> str:
    """Baut den Block (ohne abschließenden Zeilenumbruch)."""
    p = _normalized(parts)
    lines = [START, "## Zusammenfassung", "", f"**Ziel:** {p['ziel']}", "",
             f"**Warum:** {p['warum']}", "", "**Was sich ändert:**"]
    lines += [f"- {point}" for point in p["aendert"]]
    lines += ["", f"**Nicht dabei:** {p['nicht_dabei']}", END]
    return "\n".join(lines)


def parse(body: str):
    """Liest den ersten Block; None, wenn keiner (vollständig) vorhanden ist."""
    match = _BLOCK_RE.search((body or "").replace("\r\n", "\n"))
    if not match:
        return None
    block = match.group(0)
    ziel, warum, nicht = _ZIEL_RE.search(block), _WARUM_RE.search(block), _NICHT_RE.search(block)
    aendert = _AENDERT_RE.search(block)
    if not (ziel and warum and nicht and aendert):
        return None
    points = [_norm(line[2:]) for line in aendert.group(1).splitlines() if line.startswith("- ")]
    return {
        "ziel": _norm(ziel.group(1)),
        "warum": _norm(warum.group(1)),
        "aendert": points,
        "nicht_dabei": _norm(nicht.group(1)),
    }


def apply(body: str, parts: dict) -> str:
    """Setzt genau einen Block: ersetzt den ersten vorhandenen, entfernt weitere,
    sonst Einfügen am Anfang mit Leerzeile. Übriger Text bleibt unverändert."""
    body = body or ""
    block = build(parts)
    matches = list(_BLOCK_RE.finditer(body))
    if not matches:
        return block + "\n\n" + body
    out = [body[:matches[0].start()], block]
    pos = matches[0].end()
    for m in matches[1:]:
        out.append(body[pos:m.start()])
        pos = m.end()
        # zusätzlicher Block samt folgender Leerzeilen weg
        while pos < len(body) and body[pos] in "\r\n":
            pos += 1
    out.append(body[pos:])
    return "".join(out)


# --------------------------------------------------------------------------
# GitHub (fail-open)
# --------------------------------------------------------------------------

class Offline(Exception):
    pass


def _gh(args: list) -> str:
    try:
        res = subprocess.run(["gh", *args], capture_output=True, text=True,
                             timeout=GH_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as exc:
        raise Offline(str(exc)) from exc
    if res.returncode != 0:
        raise Offline((res.stderr or "").strip())
    return res.stdout or ""


def _read_body(number: str) -> str:
    out = _gh(["issue", "view", number, "--json", "body"])
    try:
        return json.loads(out).get("body") or ""
    except (ValueError, AttributeError) as exc:
        raise Offline(str(exc)) from exc


def _write_body(number: str, body: str) -> None:
    fd, path = tempfile.mkstemp(prefix="openspec-zusammenfassung-", suffix=".md")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(body)
        _gh(["issue", "edit", number, "--body-file", path])
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def _cmd_read(number: str) -> int:
    try:
        body = _read_body(number)
    except Offline:
        print("ZUSAMMENFASSUNG=offline")
        return 0
    parts = parse(body)
    if parts is None:
        print("ZUSAMMENFASSUNG=fehlt")
        return 0
    print("ZUSAMMENFASSUNG=vorhanden")
    print(f"ZIEL={parts['ziel']}")
    print(f"WARUM={parts['warum']}")
    for point in parts["aendert"]:
        print(f"AENDERT={point}")
    print(f"NICHT_DABEI={parts['nicht_dabei']}")
    return 0


def _cmd_write(number: str, parts: dict) -> int:
    errors = validate(parts)
    if errors:
        for err in errors:
            print(f"FEHLER={err}")
        print("Zusammenfassung ungültig, am Issue wurde nichts geändert.", file=sys.stderr)
        return 1
    try:
        body = _read_body(number)
        new_body = apply(body, parts)
        if new_body == body:
            print("ZUSAMMENFASSUNG=unveraendert")
            return 0
        had_block = bool(_BLOCK_RE.search(body))
        _write_body(number, new_body)
    except Offline:
        print("ZUSAMMENFASSUNG=offline")
        return 0
    print("ZUSAMMENFASSUNG=ersetzt" if had_block else "ZUSAMMENFASSUNG=geschrieben")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="ticket_zusammenfassung.py",
                                     description="Ticket-Zusammenfassung lesen/schreiben (#1283)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_read = sub.add_parser("read")
    p_read.add_argument("number")
    p_write = sub.add_parser("write")
    p_write.add_argument("number")
    p_write.add_argument("--ziel", default="")
    p_write.add_argument("--warum", default="")
    p_write.add_argument("--aendert", action="append", default=[])
    p_write.add_argument("--nicht-dabei", dest="nicht_dabei", default="")
    args = parser.parse_args(argv)
    number = str(args.number).lstrip("#")
    if args.cmd == "read":
        return _cmd_read(number)
    return _cmd_write(number, {"ziel": args.ziel, "warum": args.warum,
                               "aendert": args.aendert, "nicht_dabei": args.nicht_dabei})


if __name__ == "__main__":
    sys.exit(main())
