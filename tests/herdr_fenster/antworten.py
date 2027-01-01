#!/usr/bin/env python3
"""Ersatz für die Messages API im Prüffenster (#1779): feste, erfundene Antworten auf die letzte Eingabe.

Aufruf: antworten.py <port>. Nur auf 127.0.0.1, ohne Anmeldung, ohne Anfrage nach außen.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LANG = ("Der erste Zug nach Basel fährt um 06:12 Uhr ab Gleis 3 und kommt um 08:47 Uhr an. Er hält in Offenburg und "
        "Freiburg. Wer in Freiburg umsteigt, hat elf Minuten Zeit, der Anschluss steht am selben Bahnsteig.\n\n"
        "- **Reservierung:** nur für Gruppen nötig\n- **Fahrrad:** im letzten Wagen erlaubt")
AUSWAHL = {"questions": [{"question": "Welche Farbe soll der Fahrplan bekommen?", "header": "Farbe", "multiSelect": False,
                          "options": [{"label": "Blau", "description": "ruhig"},
                                      {"label": "Grün", "description": "frisch"}]}]}
# SendUserFile gibt es ohne echte Anmeldung nicht („disabled for this session“): zeigen.sh ruft den Hook mit dessen Nutzlast auf.
BILDER = {"command": "sh zeigen.sh", "description": "Zwei Entwürfe zeigen"}
ANTWORTEN = (("welcher zug", LANG),
             ("fahrplan bauen", "Der Fahrplan steht.\n\n❗ Du: Soll der Sonntag einen eigenen Fahrplan bekommen?"),
             ("uebergib", "Übergeben.\n\n⏳ Die Nachfolgerin übernimmt."))


def eingabe(anfrage):
    """Text der letzten Nutzernachricht; "" nach einem Werkzeugergebnis."""
    inhalt = next((m["content"] for m in reversed(anfrage.get("messages", [])) if m.get("role") == "user"), "")
    if isinstance(inhalt, str):
        return inhalt.lower()
    if any(b.get("type") == "tool_result" for b in inhalt):
        return ""
    return "\n".join(b.get("text", "") for b in inhalt if not b.get("text", "").startswith("<system-reminder>")).lower()


def ergebnis(anfrage, kennung):
    """Werkzeugergebnis zu dieser Kennung in der letzten Nutzernachricht, sonst None."""
    inhalt = next((m["content"] for m in reversed(anfrage.get("messages", [])) if m.get("role") == "user"), "")
    return next((b for b in inhalt if isinstance(b, dict) and b.get("tool_use_id") == kennung), None)


def block(anfrage):
    text = eingabe(anfrage)
    gezeigt = ergebnis(anfrage, "toolu_erfunden2")
    if gezeigt:
        print("Bilder gezeigt:", json.dumps(gezeigt, ensure_ascii=False)[:600], flush=True)
        return {"type": "text", "text": "Zwei Entwürfe stehen oben.\n\n❗ Du: Welcher Fahrplan soll es werden, Blau oder Grün?"}
    if "bilder zeigen" in text and anfrage.get("tools"):
        return {"type": "tool_use", "id": "toolu_erfunden2", "name": "Bash", "input": BILDER}
    if "auswahl zeigen" in text and any(w.get("name") == "AskUserQuestion" for w in anfrage.get("tools", [])):
        return {"type": "tool_use", "id": "toolu_erfunden1", "name": "AskUserQuestion", "input": AUSWAHL}
    return {"type": "text", "text": next((a for wort, a in ANTWORTEN if wort in text), "Erledigt.")}


def ereignisse(b, nachricht, grund):
    leer = {**b, "input": {}} if b["type"] == "tool_use" else {**b, "text": ""}
    delta = ({"type": "input_json_delta", "partial_json": json.dumps(b["input"])} if b["type"] == "tool_use"
             else {"type": "text_delta", "text": b["text"]})
    return [{"type": "message_start", "message": {**nachricht, "content": [], "stop_reason": None}},
            {"type": "content_block_start", "index": 0, "content_block": leer},
            {"type": "content_block_delta", "index": 0, "delta": delta},
            {"type": "content_block_stop", "index": 0},
            {"type": "message_delta", "delta": {"stop_reason": grund, "stop_sequence": None}, "usage": {"output_tokens": 9}},
            {"type": "message_stop"}]


class Server(BaseHTTPRequestHandler):
    def antworte(self, art, daten):
        self.send_response(200)
        self.send_header("Content-Type", art)
        self.send_header("Content-Length", str(len(daten)))
        self.end_headers()
        self.wfile.write(daten)

    def do_GET(self):
        self.antworte("application/json", b"{}")

    do_HEAD = do_GET

    def do_POST(self):
        anfrage = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if "count_tokens" in self.path:
            return self.antworte("application/json", b'{"input_tokens": 9}')
        if "/messages" not in self.path:
            return self.do_GET()
        b = block(anfrage)
        print("Eingabe:", eingabe(anfrage)[-200:].replace("\n", " "), "->", b["type"], flush=True)
        grund = "tool_use" if b["type"] == "tool_use" else "end_turn"
        n = {"id": "msg_erfunden", "type": "message", "role": "assistant", "model": anfrage.get("model", ""),
             "content": [b], "stop_reason": grund, "stop_sequence": None, "usage": {"input_tokens": 9, "output_tokens": 9}}
        if not anfrage.get("stream"):
            return self.antworte("application/json", json.dumps(n).encode())
        self.antworte("text/event-stream", "".join(
            f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in ereignisse(b, n, grund)).encode())


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Server).serve_forever()
