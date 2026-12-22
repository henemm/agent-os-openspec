# Adversary Dialog — herdr-bild-zoom-1448
Spec: docs/specs/fast/herdr-bild-zoom-1448.md
Datum: 2026-12-22 08:49

## Checkliste
- [x] **AC-1:** Given Pfade wie `docs/a/entwurf.png`, `/x/y.JPG`, `bild.webp` und Nicht-Bilder (`a.md`, `b.pngx`) / When `istBildPfad` und die Datei-Regel in `mod.json` prüfen / Then treffen nur Bilddateien (ohne Groß-/Kleinschreibung), und JS-Regel und `mod.json`-Regel sind buchstabengleich.
- [x] **AC-2:** Given Zoomstand, Schritt und Bildmaße / When `zoomen` rechnet / Then bleibt der Stand zwischen „passend“ (1,0) und 8,0, `0` setzt auf passend zurück; ungültige Werte ergeben einen sicheren Stand.
- [x] **AC-3:** Given Zoomstand, Verschiebung, Bild- und Flächenmaße / When `verschieben` rechnet / Then bleibt das Bild im Sichtfeld (nie leere Fläche an einer Seite, wenn das Bild größer ist; bei passend zentriert, Versatz 0).
- [x] **AC-4:** Given eine Bildliste und ein Index / When `blaettern` rechnet / Then wandert der Index mit ←/→ und bleibt an den Enden stehen (kein Umlauf); leere oder einelementige Liste bleibt bei 0.
- [x] **AC-5:** Given Terminalzeilen mit Pfaden, Duplikaten und Nicht-Bildern / When `bildpfade` sucht / Then kommt jede lesbare Bilddatei einmal, in Reihenfolge des ersten Auftretens, mit relativen Pfaden zu `cwd` aufgelöst; der geklickte Pfad ist immer enthalten (an seiner Stelle, sonst hinten).
- [x] **AC-6:** Given `link.js` mit Attrappen / When ein Datei-Link auf ein Bild kommt / Then wird die Datei kopiert, die Ansicht mit Pfad, Maßen und Liste geöffnet und `"handled"` gegeben; bei `path` null, Nicht-Bild oder Fehler `"pass"` (bei Fehler mit Meldung wie #1311). GitHub-URL-Links verhalten sich wie bisher.
- [x] **AC-7:** Given `main.js` / When `herdr-app check` und die Textprüfung laufen / Then bindet die Ansicht Pinch, Scrollen (mit Strg/Cmd = Zoom), `+`/`−`/`0`, Ziehen, ←/→ und Esc; Klick ohne Ziehen schließt nicht mehr beim Zoom > passend, bei passend schließt ein Klick wie bisher. Die Leiste zeigt Zoomstand und Zähler.
- [x] **AC-8:** Given Bilder aus #1311/#1343 (GitHub-Links) / When geöffnet / Then gelten Zoom und Verschieben ebenfalls (Liste mit nur diesem Bild).

## Dialog

### Runde 1
**Adversary:** AC-1..AC-8 gegen die Umsetzung geprüft (113 Tests grün, eigene node-Proben). Beweise je Punkt:
- AC-1 Regelgleichheit PROVEN.
  Code reference: core/herdr-app/openspec-bild/bild.js:111
  Code reference: core/herdr-app/openspec-bild/mod.json:6
- AC-2..AC-5 Grenzwerte (NaN, leer, Enden, Duplikate) PROVEN.
  Code reference: core/herdr-app/openspec-bild/bild.js:118
  Code reference: core/herdr-app/openspec-bild/bild.js:125
  Code reference: core/herdr-app/openspec-bild/bild.js:134
  Code reference: core/herdr-app/openspec-bild/bild.js:155
- AC-6 behandleDatei, Sonderzeichen nur als Positionsargumente, pass-Fälle PROVEN.
  Code reference: core/herdr-app/openspec-bild/bild.js:168
  Code reference: core/herdr-app/openspec-bild/bild.js:181
  Code reference: core/herdr-app/openspec-bild/link.js:30
- AC-8 und Token-Schutz unverändert PROVEN.
  Code reference: core/herdr-app/openspec-bild/bild.js:31
  Code reference: core/herdr-app/openspec-bild/bild.js:90
- AC-7 Bedienung in main.js (durch Lesen) PROVEN.
  Code reference: core/herdr-app/openspec-bild/main.js:98
  Code reference: core/herdr-app/openspec-bild/main.js:106
  Code reference: core/herdr-app/openspec-bild/main.js:126
- F001 (LOW): a.png.txt liefert a.png, wenn lesbar; unkritisch.
  Code reference: core/herdr-app/openspec-bild/bild.js:112
- F002 (LOW): schnelles → springt nur um 1; gültiger Stand.
  Code reference: core/herdr-app/openspec-bild/main.js:46
**Implementierer:** F001/F002 zur Kenntnis, kein Fix nötig (nur lesbare Dateien; Ergebnis bleibt gültig).

### Runde 2
**Adversary:** Unabhängige Zweitprüfung (frischer Kontext): 113 Tests grün (0 übersprungen); AC-1..AC-8 mit eigenen Proben PROVEN, u. a. NaN/Infinity-Zoom, Klemmung der Verschiebung, Index-Grenzen, Pfad `-x.png` (cp -- und bereinigter Zielname), Klick-vs-Ziehen (3-px-Schwelle).
  Code reference: core/herdr-app/openspec-bild/bild.js:109
  Code reference: core/herdr-app/openspec-bild/bild.js:167
  Code reference: core/herdr-app/openspec-bild/main.js:88
- F001 (LOW): `z.png.bak` liefert `z.png`, nur wenn lesbar; bestätigt, kein Fix.
- F002 (LOW): zwei schnelle Pfeiltasten, letzte Kopie gewinnt, Stand bleibt konsistent.
- F003 (LOW): Vorzeichen delta.y unter node nicht prüfbar; bleibt Handabnahme am Fenster.
**Implementierer:** Alle drei LOW, kein Fix nötig.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:fa96e8839b3cc1f3ed8a63d47cc3f9c24f47fbd7d834bfe0944ede9bfd82106b  core/herdr-app/openspec-bild/bild.js
- sha256:a7ff064a4cccc083231b3cf69fa2bd1f067694f8a176695752ceeb7753f792d7  core/herdr-app/openspec-bild/link.js
- sha256:7ebe176a603bd9f26a41149cd764a08c1c4a13a01c70be79a62176e9f887dd9b  core/herdr-app/openspec-bild/main.js
- sha256:f5bb5b4db09051e3e0862cd50f4f395dcf0639476e6519230361a85f4cc50aee  core/herdr-app/openspec-bild/mod.json

## Prüfbasis

- base: d676f49c69000eabeb38cb49e98d575c8345bd12
- blob:d53aa7408e306eae2add5e829d72d200b56ada68  core/herdr-app/openspec-bild/bild.js
- blob:7faa6889dfe9b6ef5fddabf7b4ffe7e3ee3ac25c  core/herdr-app/openspec-bild/link.js
- blob:0bedfd7e398e81cfe6f774c67897ce0bb4042afa  core/herdr-app/openspec-bild/main.js
- blob:2979df4759c3f84181de7020399cb37ca1c31c97  core/herdr-app/openspec-bild/mod.json
- fp:28ba2314a13cf01c96380767079aa7772fc2b70ce8d5cdb828ca90e2a93d46cc  core/herdr-app/openspec-bild/bild.js
- fp:25172722dccdda56d444c82efccaf96dfca749091dfa5b1ae364eac7246c4c90  core/herdr-app/openspec-bild/link.js
- fp:b891bc55d5f42f1e3655668accb1cbe61741c97a321f355ee2296f5b2e0820a5  core/herdr-app/openspec-bild/main.js
- fp:409c408e2579784a203b3a8a2c14157918adf19eb45bd0b702a4e6cbc776c951  core/herdr-app/openspec-bild/mod.json

## Geprüfte Dateien

- sha256:fa96e8839b3cc1f3ed8a63d47cc3f9c24f47fbd7d834bfe0944ede9bfd82106b  core/herdr-app/openspec-bild/bild.js
- sha256:a7ff064a4cccc083231b3cf69fa2bd1f067694f8a176695752ceeb7753f792d7  core/herdr-app/openspec-bild/link.js
- sha256:7ebe176a603bd9f26a41149cd764a08c1c4a13a01c70be79a62176e9f887dd9b  core/herdr-app/openspec-bild/main.js
- sha256:f5bb5b4db09051e3e0862cd50f4f395dcf0639476e6519230361a85f4cc50aee  core/herdr-app/openspec-bild/mod.json

## Prüfbasis

- base: d676f49c69000eabeb38cb49e98d575c8345bd12
- blob:d53aa7408e306eae2add5e829d72d200b56ada68  core/herdr-app/openspec-bild/bild.js
- blob:7faa6889dfe9b6ef5fddabf7b4ffe7e3ee3ac25c  core/herdr-app/openspec-bild/link.js
- blob:0bedfd7e398e81cfe6f774c67897ce0bb4042afa  core/herdr-app/openspec-bild/main.js
- blob:2979df4759c3f84181de7020399cb37ca1c31c97  core/herdr-app/openspec-bild/mod.json
- fp:28ba2314a13cf01c96380767079aa7772fc2b70ce8d5cdb828ca90e2a93d46cc  core/herdr-app/openspec-bild/bild.js
- fp:25172722dccdda56d444c82efccaf96dfca749091dfa5b1ae364eac7246c4c90  core/herdr-app/openspec-bild/link.js
- fp:b891bc55d5f42f1e3655668accb1cbe61741c97a321f355ee2296f5b2e0820a5  core/herdr-app/openspec-bild/main.js
- fp:409c408e2579784a203b3a8a2c14157918adf19eb45bd0b702a4e6cbc776c951  core/herdr-app/openspec-bild/mod.json
