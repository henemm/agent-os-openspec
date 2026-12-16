# Adversary Dialog — dirigent-frage-nur-als-auswahl-970
Spec: docs/specs/fast/fix-970-frage-nur-als-auswahl.md
Datum: 2026-12-16 11:21

## Checkliste
- [x] **AC-1:** Im ersten Anlauf verlangt der Auftrag jeder Störungsart, auch einer unbekannten, den PO nur per AskUserQuestion und nie als Freitext zu fragen.
- [x] **AC-2:** Der Auftrag sagt ausdrücklich, dass auch die Bitte um ein Freigabe-Wort (approved, override) als Auswahlfrage gestellt wird.
- [x] **AC-3:** Die Vorgabe steht vor dem Anlauf-Text, sodass Folgeaufträge ab Anlauf 2 sie ebenfalls enthalten und der Anlauf-Text unverändert bleibt.
- [x] **AC-4:** Der Auftrag bleibt eine einzige Zeile und nennt weiterhin Issue, Beleg und erwartete Entscheidung der jeweiligen Störungsart.

## Dialog

### Runde 1
**Adversary:** Fehlt der Satz bei einer Art (auch unbekannt, ohne `art`, ohne Issue, Anlauf 0/1)? Kann er doppelt oder hinter dem Anlauf-Text stehen? Bricht ein Zeilenumbruch aus Protokoll oder Aktion die Einzeiligkeit?
**Implementierer:** (kein Implementierer im Dialog, Antwort aus eigener Probe) 165 Kombinationen aus allen Arten aus `ENTSCHEIDUNG`, unbekannt und None, mit Issue, ohne Issue, mit kaputtem Issue, Anlauf 0 bis 4: Satz genau einmal, keine Umbrueche, Reihenfolge stimmt, Issue/Beleg/Entscheidung vorhanden. Laengster Text 964 Zeichen.

### Runde 2
**Adversary:** Erreicht der Text die Sitzung, und fuehrt die Auswahlfrage zum Offenbleiben? Widerspricht der neue Satz PO_ARTEN-Zusatz oder Schlussanlauf? Sind Tests ohne Aenderung rot?
**Implementierer:** (Antwort aus Code und Laeufen) `_fragen` gibt `auftrag_text(...)` direkt an `start_session_remote` (Zeile 148-150); `_offene_frage` liefert bei `blocked` True (378-379), `_pruefen` schliesst dann nicht (407-409). Die Zusaetze nennen ebenfalls AskUserQuestion, kein Widerspruch. `red.txt`: AC-1 bis AC-3 rot vor der Aenderung. Gezielter Lauf: 491 bestanden, 0 fehlgeschlagen, 6 uebersprungen (flock fehlt auf macOS). Ob ein Modell die Vorgabe befolgt, zeigt erst der Nachweis nach Auslieferung der Spec.

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_stoerung.py:112
  Description: Der Code erfuellt AC-2; der zugehoerige Test prueft aber nur, dass die Woerter approved und override vorkommen, nicht dass sie als Auswahlfrage gestellt werden sollen.
  Spec requirement: AC-2
  Conflict: Eine spaetere Umformulierung mit verdrehtem Sinn bliebe gruen.
  Remediation: Im Test zusaetzlich "stellst du als Auswahlfrage" pruefen.

Finding:
  ID: F002
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/dirigent_stoerung.py:111
  Description: Im Arbeitsbaum sind drei versionierte .pyc-Dateien unter core/hooks/__pycache__ als geaendert markiert (Nebenprodukt von Testlaeufen).
  Spec requirement: Scope
  Conflict: Gehoeren nicht zum Umfang der Aenderung.
  Remediation: Vor dem Commit nicht mit aufnehmen.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_stoerung.py:111
  Evidence: Satz steht unbedingt im gemeinsamen Text; Probe ueber alle Arten inkl. unbekannt; test_auswahl_ac1 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_stoerung.py:112
  Evidence: "auch die Bitte um ein Freigabe-Wort (approved, override) stellst du als Auswahlfrage"; test_auswahl_ac2 gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_stoerung.py:117
  Evidence: Anlauf-Text wird danach angehaengt und ist laut Diff unveraendert; test_auswahl_ac3 gruen (Anlauf 2 und 3).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_stoerung.py:123
  Evidence: Whitespace-Zusammenfassung zu einer Zeile; Issue, Beleg und Entscheidung in Zeilen 108-110; test_auswahl_ac4 und Probe gruen.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 491 passed, 0 failed, 6 uebersprungen (tests/test_dirigent*.py und zwei Versionstests)
Checklist: 4/4 bewiesen; F001 und F002 (LOW) blockieren nicht.

## Geprüfte Dateien

- sha256:43470b25b3cadc8579421f91b4d45911373a7e8ea765c0776012f05a4e248263  core/hooks/dirigent_stoerung.py

## Prüfbasis

- base: cc99564090900ac427dcd16844a878b15f627323
- blob:bd027360183c609457ef59d6ef271c41d26a2677  core/hooks/dirigent_stoerung.py
- fp:c1c4b923157fcfcb4ef6620f6ef475d9c98bb8b33176b9bec576cf771b45a3a2  core/hooks/dirigent_stoerung.py

## Geprüfte Dateien

- sha256:43470b25b3cadc8579421f91b4d45911373a7e8ea765c0776012f05a4e248263  core/hooks/dirigent_stoerung.py

## Prüfbasis

- base: cc99564090900ac427dcd16844a878b15f627323
- blob:bd027360183c609457ef59d6ef271c41d26a2677  core/hooks/dirigent_stoerung.py
- fp:c1c4b923157fcfcb4ef6620f6ef475d9c98bb8b33176b9bec576cf771b45a3a2  core/hooks/dirigent_stoerung.py
