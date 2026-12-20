# Adversary Dialog — fix-1247-selbstschliessen
Spec: docs/specs/fast/fix-1247-selbstschliessen.md
Datum: 2026-12-20

## Checkliste

- [x] AC-1: Prompt `/00-intake #N`, geschlossenes Issue, Workflow fertig → Schließer gestartet (Test + echter Beleg mit Wegwerf-Terminal)
- [x] AC-2: offenes Issue → Terminal bleibt (Test + echter Beleg)
- [x] AC-3: nur Nummer direkt hinter `/00-intake` am Promptanfang; `text /00-intake #3`, `/00-intake#4`, `/00-intakeX #3` ergeben keine Nummer; `/00-intake #1 #2` ergibt 1
- [x] AC-4: neu vergebene Kennung (andere Erzeugungszeit oder `hc get` scheitert) erbt nichts → `[]`
- [x] AC-5: `/clear` ändert die Datei nicht, Nummer bleibt
- [x] AC-6: Datei wird nur nach bestätigtem Entfernen gelöscht (`hc rm` scheitert → bleibt)
- [x] AC-7: Register-Rückfall nur mit eigener `session_id`; ohne sid `[]`

## Dialog

### Runde 1

**Adversary:** (Teilagent implementation-validator, ohne Kenntnis meines Urteils; echte Aufrufe mit HOME auf tmp, kein echtes Terminal)

Angriffe: Regex-Randfälle (Präfix `agent-os-openspec:`, mehrere Nummern, Zeilenumbruch `/00-intake\n#9` ergibt 9, `#12abc` ergibt 12, Volle-Breite-Ziffern ergeben 5), kaputte oder leere `.intake`-Datei (`int`/`partition` im `try`, Ergebnis `[]`), fehlende Erzeugungszeit, Vereinigung Auftrag ∪ gemerkte Nummer ∪ Register (ein offenes Issue blockiert immer), atomares Schreiben unter Sperre, fremdes Register (nie gelesen).

Befunde: F001 LOW: Spec-Text sagte „nur wenn beide leer“, Code vereinigt strenger (sicherer). F002 LOW: alte geschlossene Nummer im selben Terminal bleibt bis zum Entfernen, folgt aus AC-5, durch offenes Auftrags-Issue abgesichert. F003 LOW: getrackte `.pyc` durch Testlauf verändert, nicht committen.

**Entwickler:** F001: Spec-Text an den Code angeglichen (Rückfall bei leerem Auftrag, alle müssen CLOSED sein). F002: gewollt (AC-5). F003: `git checkout -- core/hooks/__pycache__ tests/__pycache__`, nicht im Commit.

Finding:
  ID: F001
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/herdr_selbst_schliessen.py:257
  Description: Auftrag, Register und gemerkte Nummer werden vereinigt; die Spec sagte „nur wenn beide leer“.
  Spec requirement: Register nur als Rückfall.
  Conflict: Code strenger als Spec-Text (offenes Issue blockiert immer), also sicher.
  Remediation: Spec-Text angeglichen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_selbst_schliessen.py:179
  Description: Eine alte geschlossene Nummer im selben Terminal (gleiche Erzeugungszeit) bleibt bis zum Entfernen gespeichert.
  Spec requirement: AC-5 (`/clear` behält die Nummer).
  Conflict: Nur bei neuer Arbeit ohne `/00-intake` und ohne Auftrag; folgt aus AC-5, durch offenes Auftrags-Issue abgesichert.
  Remediation: gewollt, keine Änderung.

Tests: 77 passed (tests/test_selbst_schliessen_register_1247.py, tests/test_herdr_selbst_schliessen_1214.py).

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:55decf6ed968b2618d8e67ab0e3b0b17b1a309cec708cafa3722544644dbbe66  core/hooks/herdr_selbst_schliessen.py

## Prüfbasis

- base: 1edbad8478257607eafb956915e8f8ca99a7b6a8
- blob:661aa883b7fb1baee71181245470dc1932700e93  core/hooks/herdr_selbst_schliessen.py
- fp:27ccd3b1c4233d940795019f5b6760e0984464a2cdf98a366e12a6cc51847f73  core/hooks/herdr_selbst_schliessen.py
