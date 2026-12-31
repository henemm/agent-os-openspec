#!/usr/bin/env python3
"""Erfundene Ablage einer geschlossenen Sitzung mit zwei offenen Einträgen (#1780). Nur in der Wegwerf-Umgebung."""
import json
import os
import sys
import time
from pathlib import Path

if os.environ.get("GITHUB_ACTIONS") != "true":
    sys.exit("Nur auf dem GitHub-Rechner.")
zeit = int(time.time()) - 7200
eintraege = [
    {"id": "a1", "art": "antwort", "zeit": zeit, "du": "Wie lange gelten Gutscheine?",
     "text": "Drei Jahre ab dem Kauf.", "ganz": "", "abgehakt": 0},
    {"id": "a2", "art": "frage", "zeit": zeit + 60, "du": "", "text": "Soll der Betrag frei wählbar sein?",
     "ganz": "", "abgehakt": 0},
]
ordner = Path.home() / ".openspec" / "fuer-dich"
ordner.mkdir(parents=True, exist_ok=True)
(ordner / "t9x.json").write_text(json.dumps({"name": "Gutscheine", "eintraege": eintraege}), encoding="utf-8")
