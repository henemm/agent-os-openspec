#!/usr/bin/env python3
"""Laufenden Leitstaenden den geaenderten Rollentext melden (#1488).

Ereignisse SessionStart und UserPromptSubmit (hooks/hooks.json): Ein Leitstand
traegt seinen Auftrag als Startparameter (`claude --agents '<json>'`) und behaelt
ihn bis zum Ende. Weicht dieser Text von core/agents/leitstand.md ab, gibt der
Hook einmal je Sitzung und Textstand einen Hinweis aus; nach jedem SessionStart
(auch `clear` und `compact`) erneut. Dazu die Antworten des PO auf Fragen des
Leitstands: bei der Eingabe festhalten, beim SessionStart ausgeben (#1763).

Zustand: ~/.claude/openspec-leitstand/auftrag-<Sitzung>.txt mit dem Hash des
gemeldeten Rollentexts. Nur in der neuen Herdr-App und mit eingeschaltetem
Framework. Fail-open: immer Exit 0, im Fehlerfall keine Ausgabe.
"""

import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

_HOOK_DIR = Path(__file__).resolve().parent
if str(_HOOK_DIR) not in sys.path:
    sys.path.insert(0, str(_HOOK_DIR))

ROLLE = _HOOK_DIR.parent / "agents" / "leitstand.md"
EREIGNISSE = ("SessionStart", "UserPromptSubmit")
TIMEOUT_S = 3
MAX_ZEICHEN = 9500  # Claude Code kuerzt Hook-Ausgaben ab 10.000 Zeichen
MAX_ALTER_S = 30 * 86400


def rollentext() -> str:
    """Koerper der Rolle, wie `agent()` in scripts/herdr_app_leitstand.py."""
    return ROLLE.read_text(encoding="utf-8").split("---", 2)[2].strip()


def startauftrag(hc: str, terminal: str) -> "str | None":
    """Prompt aus `--agents` des eigenen Leitstand-Terminals oder None."""
    res = subprocess.run([hc, "get", terminal, "--json"], capture_output=True, text=True,
                         stdin=subprocess.DEVNULL, timeout=TIMEOUT_S, check=True)
    daten = json.loads(res.stdout)
    if daten["labels"].get("openspec.rolle") != "leitstand":
        return None
    argv = daten["argv"]
    prompt = json.loads(argv[argv.index("--agents") + 1])["leitstand"]["prompt"]
    return prompt.strip()


def zustandsdatei(sitzung) -> Path:
    name = re.sub(r"[^A-Za-z0-9_-]", "_", str(sitzung or "unbekannt"))[:100]
    return Path.home() / ".claude" / "openspec-leitstand" / f"auftrag-{name}.txt"


def gemeldet(datei: Path) -> str:
    try:
        return datei.read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return ""


def merken(datei: Path, stand: str) -> None:
    """Stand festhalten und eigene alte Dateien loeschen; Fehler sind egal."""
    try:
        from hook_utils import atomic_write_text

        atomic_write_text(datei, stand)
        grenze = time.time() - MAX_ALTER_S
        for alt in datei.parent.glob("auftrag-*.txt"):
            if alt.stat().st_mtime < grenze:
                alt.unlink()
    except Exception:
        pass


def ausgabe(ereignis: str, text: str) -> str:
    """Hook-Antwort; ein zu langer Abschnitt entfaellt, der Pfad bleibt."""
    hinweis = (
        "Dein Leitstand-Auftrag wurde seit deinem Start geändert (automatischer Hinweis des "
        f"Plugins). Lies jetzt die Datei {ROLLE} ganz. Sie ersetzt deinen Startauftrag; "
        "bei Widerspruch gilt die Datei.")
    treffer = re.search(r"^## Ohne Phasen und Freigabewörter.*?(?=^## |\Z)", text, re.M | re.S)
    lang = f"{hinweis}\n\nDaraus im Wortlaut:\n\n{treffer.group().strip()}" if treffer else hinweis
    for kontext in (lang, hinweis):
        aus = json.dumps({"hookSpecificOutput": {
            "hookEventName": ereignis, "additionalContext": kontext}})
        if len(aus) <= MAX_ZEICHEN:
            break
    return aus


def po_stand(ereignis: str, terminal: str, payload: dict) -> str:
    """#1763: Eingabe des PO beantwortet seine offene Frage (UserPromptSubmit); seine
    festgehaltenen Antworten beim Sitzungsstart als Text, sonst leer. Fail-open."""
    try:
        import leitstand_po
        from leitstand_warte_hinweis import _hc_get, _ist_leitstand
        from leitstand_warten import projektnamen

        if leitstand_po.abgeschaltet():
            return ""
        # beim Komprimieren bleiben die Antworten im Verlauf
        if payload.get("source") == "compact" or not leitstand_po.pfad(terminal).is_file():
            return ""
        ich = _hc_get(terminal)
        if not _ist_leitstand(ich):
            return ""
        leitstand_po.zuordnen(terminal, projektnamen(ich))
        if ereignis == "SessionStart":
            return leitstand_po.antworten_text(terminal)
        stand = leitstand_po.lies(terminal)
        if any(stand.get(k) for k in ("frage", "ziel", "geweckt", "gemeldet")):
            sys.path.insert(0, str(_HOOK_DIR.parents[1] / "scripts"))
            import entscheidung

            leitstand_po.eingabe(terminal, payload.get("prompt"), entscheidung)
    except Exception:
        pass
    return ""


def main() -> None:
    try:
        import herdr_env

        payload = json.loads(sys.stdin.read())
        ereignis = payload.get("hook_event_name")
        terminal, hc = herdr_env.hc_terminal(), herdr_env.hc_binary()
        if ereignis not in EREIGNISSE or not terminal or not hc:
            return
        antworten = po_stand(ereignis, terminal, payload)
        if antworten:  # beides zusammen wäre zu lang: der Rollenhinweis folgt bei der nächsten Eingabe
            merken(zustandsdatei(payload.get("session_id")), "")
            sys.stdout.buffer.write(json.dumps({"hookSpecificOutput": {
                "hookEventName": ereignis, "additionalContext": antworten}}, ensure_ascii=False).encode())
            return
        text = rollentext()
        stand = hashlib.sha256(text.encode("utf-8")).hexdigest()
        datei = zustandsdatei(payload.get("session_id"))
        if ereignis == "UserPromptSubmit" and gemeldet(datei) == stand:
            return
        alt = startauftrag(hc, terminal)
        if alt is None or alt == text:
            return
        merken(datei, stand)
        print(ausgabe(ereignis, text))
    except Exception:
        pass


if __name__ == "__main__":
    main()
    sys.exit(0)
