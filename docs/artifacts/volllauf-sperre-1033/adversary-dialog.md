# Adversary Dialog — volllauf-sperre-1033
Spec: docs/specs/volllauf-sperre-1033.md
Datum: 2026-12-16 18:40

## Checkliste
- [x] **Input:** zwei angemeldete Volläufe beliebiger Projekte desselben Benutzers auf demselben Linux-Rechner.
- [x] **Output:** der zweite meldet, worauf er wartet, und startet nach dem Ende des ersten.
- [x] **Side effects:** Ordner `~/.openspec/volllauf/`.
- [x] AC-1: Given ein Prozess hält die Sperre, When ein zweiter Prozess `belegen` für ein anderes Projekt aufruft, Then startet dessen Arbeit erst nach der Freigabe; die beiden Arbeitszeiträume überlappen nicht.
- [x] AC-2: Given ein belegter Server, When ein Lauf wartet, Then nennt seine Ausgabe sofort Projekt, Prozessnummer und Laufzeit des Halters, und `status` zeigt Halter und Wartenden; bei `qa_gate.py --run` steht der Grund zusätzlich als `waiting_on` im Workflow und ist nach dem Warten wieder leer.
- [x] AC-3: Given der Halter wird mit SIGKILL beendet, When ein Lauf wartet, Then startet dieser innerhalb weniger Sekunden, auch wenn `halter.json` oder ein Kindprozess des Halters übrig ist.
- [x] AC-4: Given derselbe Halter hält die Sperre länger als die Höchstdauer, When ein Lauf wartet, Then startet dieser trotzdem und meldet deutlich, dass er ohne Sperre läuft und welcher Prozess hängt; eine übrig gebliebene Anzeige eines toten Halters löst das nie aus.
- [x] AC-5: Given `qa_gate.serial_run: true` und eine Wartezeit länger als `run_timeout`, When die Sperre frei wird, Then läuft der Testbefehl mit voller Zeitgrenze und das Urteil ist VERIFIED; ohne `serial_run` wartet `qa_gate.py --run` nie.
- [x] AC-6: Given ein Lauf hält die Sperre, When er selbst einen weiteren angemeldeten Volllauf als Kindprozess startet, Then läuft dieser sofort ohne Warten.
- [x] AC-7: Given die Sperre ist belegt, When pytest mit einzelnen Testdateien, `-k` oder `--collect-only` startet, Then wartet es nicht; ein Lauf über Testordner wartet.
- [x] AC-8: Given kein Linux oder ein nicht beschreibbarer Ablageordner, When ein Volllauf startet, Then läuft er ohne Sperre und ohne Absturz.

## Dialog

### Runde 1
**Adversary:** Code gelesen, 19 Testdateien (328 bestanden, 1 rot), breiterer Lauf über 121 von 353 Dateien (2298 bestanden, 1 rot). Proben: Standardablage mit umgebogenem HOME, 4 gleichzeitige Bewerber ohne Überlappung, xdist-Volllauf unter Sperre, Sperrfehler, nur lesbarer Ordner, Abbruch beim Warten. Ergebnis der Runde: BROKEN mit F001 bis F004.
**Implementierer:** F001 bis F004 behoben (developer-agent), neue Tests test_f002, test_f003, test_f004; 401 gezielte Tests grün (green-targeted.txt).

### Runde 2
**Adversary:** Diff erneut gelesen und jede Reproduktion wiederholt. F003: ENOLCK startet mit Hinweis ohne Sperre (Exit 0). F004: nur lesbarer Ordner startet ohne Sperre. F002: nach SIGINT und SIGTERM folgt auf den Setz-Aufruf jetzt `--clear`. Belegt-Erkennung, Übergehen nach Höchstdauer und `status` unverändert richtig. 19 Testdateien: 333 bestanden, 0 rot (adversary-tests-3.txt).
**Implementierer:** Keine weitere Antwort nötig.

## Findings

Finding:
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: tests/test_fast_track_standard_742.py:302
  Description: `test_root_config_unveraendert` scheiterte am neuen Schlüssel `qa_gate.serial_run`.
  Spec requirement: Definition of Done, Regressionslauf grün.
  Conflict: Bestehender Test rot.
  Remediation: Schlüssel als gewollte Änderung ausnehmen.
  Status: BEHOBEN (Test grün in adversary-tests-3.txt)

Finding:
  ID: F002
  Severity: MEDIUM
  Category: spec_violation
  Code reference: core/hooks/qa_gate.py:785
  Description: `waiting_on` blieb bei Abbruch während des Wartens stehen.
  Spec requirement: AC-2.
  Conflict: Kein `--clear` nach SIGINT oder SIGTERM.
  Remediation: try/finally und SIGTERM-Handler während des Wartens.
  Status: BEHOBEN (Zeilen 785 bis 791; Probe und test_f002 für beide Signale)

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/volllauf_sperre.py:114
  Description: Jeder OSError von lockf galt als "belegt", der Lauf wartete endlos.
  Spec requirement: Implementation Details, anderer Fehler startet ohne Sperre.
  Conflict: Endloses Warten bei ENOLCK.
  Remediation: Nur EACCES und EAGAIN als belegt werten.
  Status: BEHOBEN

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/volllauf_sperre.py:158
  Description: Nur lesbarer Ablageordner mit vorhandener sperre.lock galt als nutzbar.
  Spec requirement: AC-8.
  Conflict: Lauf nahm die Sperre oder wartete.
  Remediation: Schreibbarkeit des Ordners prüfen.
  Status: BEHOBEN

## Confirmations

Confirmation:
  AC: Input
  Code reference: core/hooks/volllauf_sperre.py:26
  Evidence: Eine Ablage je Benutzer, projektunabhängig; 4 Bewerber ohne Überlappung.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/volllauf_sperre.py:134
  Evidence: Wartemeldung, danach Start von selbst (test_ac1, test_ac7 Ordnerlauf).
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/volllauf_sperre.py:157
  Evidence: Mit umgebogenem HOME entsteht $HOME/.openspec/volllauf/sperre.lock.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/volllauf_sperre.py:112
  Evidence: LOCK_EX|LOCK_NB in Schleife; test_ac1 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/qa_gate.py:791
  Evidence: Meldung mit Projekt, PID, Laufzeit; `--clear` auch bei Abbruch; test_ac2 und test_f002 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/volllauf_sperre.py:124
  Evidence: Erst Belegungsversuch, dann Anzeige; test_ac3 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/volllauf_sperre.py:127
  Evidence: Übergehen nur bei lebendem Halter über der Frist; Probe mit MAX=3 und Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/qa_gate.py:741
  Evidence: Belegen vor dem Testlauf, Freigabe im finally (Zeile 747); Tests zu AC-5 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/volllauf_sperre.py:150
  Evidence: Lebende OPENSPEC_VOLLLAUF_PID führt zu leerer Sperre; test_ac6 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/volllauf_sperre.py:172
  Evidence: -k, collect-only, help, version und Worker ausgeschlossen, sonst Ordnerziel nötig; Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/volllauf_sperre.py:159
  Evidence: Anderes Betriebssystem, nicht anlegbarer und nur lesbarer Ordner starten ohne Sperre.
  Status: CONFIRMED

## Beobachtungen ohne Befund
- SIGHUP während des Wartens (geschlossenes Terminal) lässt `waiting_on` weiter stehen; SIGKILL ist nicht abfangbar.
- Wartet das Gate, überschreibt und löscht es einen vorher gesetzten eigenen Wartevermerk.
- Wird `qa_gate.py` hart beendet, kann der Testbefehl in eigener Prozessgruppe weiterlaufen, während die Sperre frei ist (aus dem Code geschlossen; AC-3 verlangt die Freigabe).
- Der DoD-Punkt "zwei echte Volläufe auf dem Server nacheinander" ist noch nicht belegt und nicht Teil dieser Prüfung.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
F001 bis F004 behoben, keine neuen Befunde.
Tests: 333 passed, 0 failed, 0 übersprungen (gezielter Lauf, 19 Dateien).
Checkliste: 11/11 belegt.

## Geprüfte Dateien

- sha256:c49bcacd4580a3bdc2eb1ff297c945d96c92cc510a4db732c9ebf28e0beb9704  core/hooks/qa_gate.py
- sha256:cfd03ab6448b0c377093ab70d3e1e9ca54da902432e4440eb8ffc7f63dd9ac3b  core/hooks/volllauf_sperre.py
- sha256:be223b3e4c6636029cda3c773eadf505b564e60026d51b873ad08c82dd853703  tests/test_fast_track_standard_742.py

## Prüfbasis

- base: 96bad56cd48f54effa29e18c302425949c0f2561
- blob:163a6c74eafc89ab0714eaef4290f4071e541697  core/hooks/qa_gate.py
- blob:1d1110b52376e42a5d5e7468021275c101b60110  core/hooks/volllauf_sperre.py
- blob:50f08ef447d88aa3037070498059137b6bcf5ee4  tests/test_fast_track_standard_742.py
- fp:2a2386d3c2c3a9acb1b3b7f72324628c396c52ae6b3744925b18b6b62554f9be  core/hooks/qa_gate.py
- fp:d078b6e74cbcba067d2f4a045f37789d33761f2dfb19179ddeb1bbdf1cf4fb71  core/hooks/volllauf_sperre.py
- fp:4e361fb5c9a7c35bc60dd5830d31fe8cb1cd4b5fd3d9589a5f6494e9bf53d6a7  tests/test_fast_track_standard_742.py
