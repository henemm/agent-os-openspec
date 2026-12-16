# Adversary Dialog — abschluss-bericht-arbeitsbereich-919
Spec: docs/specs/fast/abschluss-bericht-arbeitsbereich-919.md
Datum: 2026-12-16 02:25

## Checkliste
- [x] **AC-1:** Given der Dirigent startet eine Abschluss-Sitzung / When der Auftragstext gebaut wird / Then verlangt er Bericht und Vorführung vollständig als normalen Textblock in der Sitzung, nicht nur als Kurzfassung oder Verweis auf den Epic-Kommentar.
- [x] **AC-2:** Given der Auftragstext / When die Reihenfolge der Schritte geprüft wird / Then steht der Textblock vor der Auswahlfrage an den PO (AskUserQuestion) und nach dem Kommentar im Epic.
- [x] **AC-3:** Given die bisherigen Vorgaben (Kommentarzeilen, Gerätegrenze, erfundene Daten) / When der Auftragstext geändert wird / Then bleiben sie unverändert erhalten.

## Dialog

### Runde 1
**Adversary:** Suite 36 passed (pytest in Scratch-venv, da System-Python ohne pytest). Grep nach altem Wortlaut 'zeige dasselbe hier': nur Treffer in unrelated Dateien (Kurzfassung kommt nur im neuen Satz 'eine Kurzfassung ... genuegt nicht' und in CLAUDE.md-Ueberschriften vor); kein Code/Test haengt am alten Wortlaut. Randfall: Test prueft Reihenfolge nur ueber find() der ersten Fundstelle; 'textblock' kommt erstmals in Schritt 4, 'askuserquestion' erstmals ebenfalls in Schritt 4 nach 'Textblock' -> Ordnung real korrekt.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_abschluss.py:167
  Evidence: Schritt 4 verlangt 'bericht und vorfuehrung vollstaendig als normalen Textblock' inkl. Live-Lauf/Protokollauszug/Bild und verneint Kurzfassung bzw. Verweis auf den Kommentar. Test tests/test_dirigent_abschluss_919.py:154 prueft 'textblock' und 'verweis auf den kommentar'.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_abschluss.py:164
  Evidence: Reihenfolge im Text: 3) Kommentar 'Epic-Abschluss: vorgestellt' (Z.164-166), dann 4) Textblock, 'Erst dieser Textblock, dann die Auswahlfrage per AskUserQuestion'. Test :154 asserts vorgestellt < Frage und Textblock < Frage.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: tests/test_dirigent_abschluss_919.py:178
  Evidence: Diff zeigt nur Ersatz des alten Schritt-4-Satzes; Zeilen 'vorgestellt', 'Für den PO', 'bestätigt', 'Einwände', Gerätegrenze 'jetzt ist ein Test möglich', 'erfundene Daten', 'Schliesse oder oeffne das Epic nie selbst' unveraendert; Test :178 prueft alle.
  Status: CONFIRMED

Hinweis (kein Finding): Der Test belegt die Reihenfolge nur schwach (erste Fundstelle von 'textblock'); inhaltlich aber durch Lesen des Textes bestaetigt.

### Runde 2
**Adversary:** entfaellt (niedriges Risiko, alles belegt).
**Implementierer:**

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Code reference: core/hooks/dirigent_abschluss.py:151
Code reference: tests/test_dirigent_abschluss_919.py:154

## Geprüfte Dateien

- sha256:37e18e1e343d6e9f6882e2205d98f7e9b63e23df4d13766b1c3c6bfe03682d20  core/hooks/dirigent_abschluss.py
- sha256:4b45957b80f308d845c91663ab2ba9b8fa003a1def98d3178fa21fbbc387d7bd  tests/test_dirigent_abschluss_919.py

## Prüfbasis

- base: 7d76d530e9c5cf5703619589623a0b92b981a3f2
- blob:e8dabe348df3fdb0ed3ab36f8f1d08cc06fa90a4  core/hooks/dirigent_abschluss.py
- blob:40d6cbb57a0197a168c7ee177ff783a60f8cfc58  tests/test_dirigent_abschluss_919.py
- fp:7a307e492281ed2b9d3a16eb4f31fff42b89b307861d1f2377ab6befc2d9d28a  core/hooks/dirigent_abschluss.py
- fp:e794f81dbf8470c7cca0c51b0ea08bc3668deeb99e135ccd284b37eb2b853df8  tests/test_dirigent_abschluss_919.py

## Geprüfte Dateien

- sha256:37e18e1e343d6e9f6882e2205d98f7e9b63e23df4d13766b1c3c6bfe03682d20  core/hooks/dirigent_abschluss.py
- sha256:4b45957b80f308d845c91663ab2ba9b8fa003a1def98d3178fa21fbbc387d7bd  tests/test_dirigent_abschluss_919.py

## Prüfbasis

- base: 7d76d530e9c5cf5703619589623a0b92b981a3f2
- blob:e8dabe348df3fdb0ed3ab36f8f1d08cc06fa90a4  core/hooks/dirigent_abschluss.py
- blob:40d6cbb57a0197a168c7ee177ff783a60f8cfc58  tests/test_dirigent_abschluss_919.py
- fp:7a307e492281ed2b9d3a16eb4f31fff42b89b307861d1f2377ab6befc2d9d28a  core/hooks/dirigent_abschluss.py
- fp:e794f81dbf8470c7cca0c51b0ea08bc3668deeb99e135ccd284b37eb2b853df8  tests/test_dirigent_abschluss_919.py

## Geprüfte Dateien

- sha256:37e18e1e343d6e9f6882e2205d98f7e9b63e23df4d13766b1c3c6bfe03682d20  core/hooks/dirigent_abschluss.py
- sha256:4b45957b80f308d845c91663ab2ba9b8fa003a1def98d3178fa21fbbc387d7bd  tests/test_dirigent_abschluss_919.py

## Prüfbasis

- base: 7d76d530e9c5cf5703619589623a0b92b981a3f2
- blob:e8dabe348df3fdb0ed3ab36f8f1d08cc06fa90a4  core/hooks/dirigent_abschluss.py
- blob:40d6cbb57a0197a168c7ee177ff783a60f8cfc58  tests/test_dirigent_abschluss_919.py
- fp:7a307e492281ed2b9d3a16eb4f31fff42b89b307861d1f2377ab6befc2d9d28a  core/hooks/dirigent_abschluss.py
- fp:e794f81dbf8470c7cca0c51b0ea08bc3668deeb99e135ccd284b37eb2b853df8  tests/test_dirigent_abschluss_919.py
