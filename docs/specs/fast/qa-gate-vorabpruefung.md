# qa_gate --run: Vorabprüfung von Protokoll und Screenshot (#1602)

## Problem

`qa_gate.py --run --checklist <protokoll>` prüft Protokoll und Screenshot erst nach dem
Testlauf. Ein formal falsches Protokoll (offener Punkt, Verdict ohne Fettschrift) kostet
so einen vollen, grünen Lauf von 30+ Minuten, obwohl der Fehler vorher erkennbar ist.

## Änderung

In `core/hooks/qa_gate.py` prüft `main()` im `--run`-Modus vor `_run_mode` den Screenshot
und die Checkliste (`validate_dialog_artifact_ex`) und bricht bei Fehlern mit Exit 1 ab,
ohne `qa_gate.test_command` zu starten und ohne das Verdict zu verändern. Die Prüfung nach
dem Lauf (`_finish`) bleibt unverändert. In `core/commands/50-implement.md` Step 8c wird
`adversary_dialog.py validate` nach `stamp` genannt.

## Acceptance Criteria

- **AC-1:** Mit `--run --checklist` und einem Protokoll mit offenem Punkt bricht qa_gate
  mit Exit 1 und `CHECKLIST FAILED` ab, ohne dass der Testbefehl gestartet wird.
- **AC-2:** Mit `--run --checklist` und einem Protokoll ohne erkennbares Verdict bricht
  qa_gate ebenso vor dem Testlauf ab (Exit 1, Testbefehl nicht gestartet).
- **AC-3:** Mit `--run --screenshot` und fehlendem oder zu kleinem Screenshot bricht
  qa_gate vor dem Testlauf ab (Exit 1, Testbefehl nicht gestartet).
- **AC-4:** Ein gültiges Protokoll startet den Testlauf wie bisher; die Prüfung nach dem
  Lauf läuft weiterhin, und das Verdict wird wie bisher gesetzt.
- **AC-5:** Die Vorabprüfung ändert das gespeicherte adversary_verdict nicht; ohne
  `--run` (Dateimodus) bleibt das Verhalten unverändert.

## Scope

`core/hooks/qa_gate.py` (Vorabprüfung, ≈15 Zeilen), `core/commands/50-implement.md`
(ein Satz), Tests in `tests/`. Keine neuen Abhängigkeiten, keine Config-Schlüssel.

## Definition of Done

Neue Tests rot, dann grün; betroffene qa_gate-Tests grün; Notizdatei `changes/1602-…md`.

## Test Plan

Subprozess-Tests wie in den bestehenden qa_gate-`--run`-Tests: Testbefehl schreibt eine
Marker-Datei; bei ungültigem Protokoll/Screenshot darf sie nicht existieren (AC-1 bis 3),
bei gültigem muss sie existieren (AC-4); Verdict unverändert (AC-5).
