"""Erfundener Claude-Verlauf für das Prüffenster (#1693): verlauf.py <Ordner> <Sitzung> <PNG>...
Schreibt ihn nach ~/.claude/projects, so dass `claude --resume <Sitzung>` ihn ohne Anmeldung zeigt."""
import base64
import json
import re
import sys
import uuid
from pathlib import Path

ordner, sitzung, *bilder = sys.argv[1:]
zeilen = []


def zeile(rolle, inhalt, **mehr):
    zeilen.append({"parentUuid": zeilen[-1]["uuid"] if zeilen else None, "isSidechain": False, "userType": "external",
                   "cwd": ordner, "sessionId": sitzung, "version": "2.1.0", "type": rolle, "uuid": str(uuid.uuid4()),
                   "timestamp": f"2026-01-01T10:00:{len(zeilen):02d}.000Z",
                   "message": {"role": rolle, "content": inhalt}, **mehr})
    if rolle == "assistant":
        zeilen[-1]["message"] |= {"id": f"msg_{len(zeilen)}", "type": "message", "model": "claude-opus-5-6",
                                  "usage": {"input_tokens": 1, "output_tokens": 1}}


zeile("user", "Zeig mir die Bilder.")
for n, bild in enumerate(bilder, 1):
    daten = base64.b64encode(Path(bild).read_bytes()).decode()
    zeile("assistant", [{"type": "tool_use", "id": f"toolu_{n}", "name": "Read", "input": {"file_path": bild}}])
    zeile("user", [{"type": "tool_result", "tool_use_id": f"toolu_{n}", "content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": daten}}]}],
        toolUseResult={"type": "image", "file": {"base64": daten, "type": "image/png", "originalSize": len(daten)}})
    zeile("assistant", [{"type": "text", "text": f"Das war {Path(bild).name}."}])

ziel = Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", ordner)
ziel.mkdir(parents=True, exist_ok=True)
(ziel / f"{sitzung}.jsonl").write_text("".join(json.dumps(z) + "\n" for z in zeilen), encoding="utf-8")
