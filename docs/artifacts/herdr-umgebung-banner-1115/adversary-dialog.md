# Adversary Dialog — herdr-umgebung-banner-1115
Spec: docs/specs/fast/feat-1115-umgebung-im-start-banner.md
Datum: 2026-12-17 18:12

## Checkliste
- [x] **AC-1:** Given eine Sitzung mit `HC_TERMINAL_ID` und ohne `HERDR_ENV` / When sie startet / Then enthält der Claude-Kontext „neue Herdr-App", die eigene Terminal-ID, je einen Befehl zum Starten, Anschreiben und Auflisten sowie `hc --skill` und `herdr-app --skill`, aber nirgends `herdr agent`, `herdr workspace` oder `herdr pane`.
- [x] **AC-2:** Given eine Sitzung mit `HERDR_ENV=1`, mit oder ohne zusätzliche `HC_TERMINAL_ID` / When sie startet / Then nennt der Kontext das alte herdr mit `herdr workspace create`, `herdr agent start`, `herdr agent prompt`, `herdr agent list` und keinen `hc`-Befehl.
- [x] **AC-3:** Given keine der beiden Umgebungen / When die Sitzung startet / Then sagt der Kontext, dass kein herdr läuft, und nennt `ListAgents` und `SendMessage` statt `hc`- oder `herdr`-Befehlen.
- [x] **AC-4:** Given jede der drei Umgebungen, auch mit der längsten erlaubten ID / When der Hinweis entsteht / Then ist er höchstens 600 Zeichen lang.
- [x] **AC-5:** Given die Startanlässe startup, resume, clear und compact / When die Sitzung startet / Then steht der Hinweis jeweils genau einmal im Kontext, und die sichtbare Startzeile bleibt unverändert.
- [x] **AC-6:** Given eine Cloud-Sitzung, `herdr.enabled: false` oder ein Fehler beim Ermitteln / When die Sitzung startet / Then fehlt der Hinweis, das übrige Banner bleibt gleich und der Start endet mit Exit 0.
- [x] **AC-7:** Given eine frische echte Sitzung in der neuen App mit diesem Stand / When sie gefragt wird „Wo läufst du, wie startest du eine zweite Sitzung?" / Then antwortet sie richtig, ohne vorher ein Werkzeug zu benutzen.

## Dialog

### Runde 1
**Adversary:** Echter Hook-Aufruf je Umgebung (neu, alt, beide, keine) und je Startanlass; ungültige IDs (leer, `-rf`, Zeilenumbruch, 129 Zeichen, Leerzeichen), Cloud, defekte Config, fehlendes `hc`, `HERDR_ENV=0` mit `HC_TERMINAL_ID`. Genannte Befehle gegen die echten Hilfen geprüft.
**Implementierer:** Ungültige IDs fallen auf „kein herdr" zurück bzw. der Pane entfällt, nichts Fremdes gelangt in den Kontext. Alle Fehlerfälle enden mit Exit 0 und intakter Startzeile. Längen: neu 437 (562 bei längster ID), alt 282 (407), keine 189 Zeichen. Alle genannten Befehle und Optionen existieren. 61 gezielte Tests grün.
Code reference: core/hooks/herdr_env.py:44
Code reference: core/hooks/session_banner.py:611

### Runde 2
**Adversary:** Entwerten die angepassten Alttests ihre Aussage? Was geschieht bei fehlendem `hc` oder totem Socket? Ist der Satz „Anweisungen mit `herdr …` hier so ausführen" eindeutig?
**Implementierer:** Die Alttests verlangen jetzt genau den Hinweis bzw. genau ein Vorkommen, der Rest wird weiter wörtlich verglichen. Ohne `hc` bleibt die Umgebung richtig benannt, die Spec verlangt kein Unterdrücken. AC-7: echte Sitzung in der App antwortet richtig mit 0 Werkzeugaufrufen, ohne den Stand 6 Aufrufe und falscher Weg (`ac7-echte-sitzung.txt`).
Code reference: core/hooks/session_banner.py:747

### Befunde
- F001 LOW: Satz „Anweisungen mit `herdr …` hier so ausführen" könnte klarer sein.
- F002 LOW: `<Pane>` beim alten herdr meint den Pane aus `workspace create`, nicht den eigenen.
- F003 LOW: Hinweis erscheint auch bei totem Socket (laut Spec zulässig).

## Herkunft der Vorbedingungen

Die Tests rufen den echten Hook als Subprozess mit eigener Umgebung auf; AC-7 nutzt eine von der App gestartete Sitzung.

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:9fb608a5558502a6eaea6e04564bc4c99c3c8d42f9107b1a8ea8adfebf6e600c  core/hooks/herdr_env.py
- sha256:773913ffd5fad9041f16f58ea54c0385d2e7007e348eb6717d708655be0a5c9e  core/hooks/session_banner.py

## Prüfbasis

- base: 4e7ba2fdc967bbc4e5af9978d37d580d1979afc8
- blob:28f095b9d355e5f63c2796b4aab1c49677b0414a  core/hooks/herdr_env.py
- blob:9e477344256e58622a2571269b15e8735ba8ac25  core/hooks/session_banner.py
- fp:0995c80bfa0aae6f3b86d40d919352871ef555da67ba8bb25444223e4aa737b5  core/hooks/herdr_env.py
- fp:b11ead6770e250fd04d52419d1af0d329c4c98bf5a2448b9b2cad2915a124869  core/hooks/session_banner.py
