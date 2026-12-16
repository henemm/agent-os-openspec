# Mini-Spec: Abschluss-Sitzung zeigt den vollen Bericht im Arbeitsbereich (#919)

## Acceptance Criteria
- **AC-1:** Given der Dirigent startet eine Abschluss-Sitzung / When der Auftragstext gebaut wird / Then verlangt er Bericht und Vorführung vollständig als normalen Textblock in der Sitzung, nicht nur als Kurzfassung oder Verweis auf den Epic-Kommentar.
- **AC-2:** Given der Auftragstext / When die Reihenfolge der Schritte geprüft wird / Then steht der Textblock vor der Auswahlfrage an den PO (AskUserQuestion) und nach dem Kommentar im Epic.
- **AC-3:** Given die bisherigen Vorgaben (Kommentarzeilen, Gerätegrenze, erfundene Daten) / When der Auftragstext geändert wird / Then bleiben sie unverändert erhalten.

## Was darf sich nicht ändern
- Ablauf des Dirigenten, Erkennung der Kommentare, Schließen des Epics.

## Manuelle Test-Schritte
1. Keine; automatisierter Test `tests/test_dirigent_abschluss_919.py`.

## Inline-Test (wird während Implementierung geschrieben)
- [x] Test für Textblock-Vorgabe vor der Auswahlfrage in test_ac2_auftragstext_bericht_vorfuehrung_reihenfolge_geraete

## Scope
- `core/hooks/dirigent_abschluss.py` (`auftrag_text`), `tests/test_dirigent_abschluss_919.py`; rund 10 Zeilen.

## Definition of Done
- [x] Test grün, CI grün, Version erhöht, CHANGELOG ergänzt.

## Test Plan
- `pytest tests/test_dirigent_abschluss_919.py` prüft Textblock-Vorgabe und Reihenfolge vor der Frage (AC-1, AC-2: `test_ac2_auftragstext_bericht_vorfuehrung_reihenfolge_geraete`) und die erhaltenen bisherigen Vorgaben (AC-3: `test_ac2b_auftragstext_behaelt_bisherige_vorgaben`).
