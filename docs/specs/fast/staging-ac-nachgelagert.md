# Staging-AC ohne Umweg durch Phase 6 (#1610)

## Problem
Ein AC, der erst nach dem Deploy belegbar ist (Staging), blockiert Phase 6b, weil alle
Punkte abgehakt sein müssen. Das Abhaken ohne Beleg sperrt der Auto-Modus-Wächter zu Recht.
Der vorgesehene Weg existiert seit #444 (Label `(nachgelagert)` + `workflow.py nachweis`),
wird aber weder beim Spec-Schreiben noch in der Sperrmeldung genannt.

## Lösung
Den vorhandenen Weg auffindbar machen, keine neue Gate-Logik, kein Umgehen.

## Acceptance Criteria
- **AC-1:** Given ein offener Dialog-Punkt ohne Nachgelagert-Markierung / When der Validator prüft / Then nennt die Sperrmeldung den Weg `(nachgelagert)` und `workflow.py nachweis`.
- **AC-2:** Given eine Spec mit `- **AC-3 (nachgelagert):**` und mindestens einem bewiesenen Punkt / When der Validator prüft / Then bleibt die Meldung „nachgelagert offen“ ohne Fehler (unverändert, Regression).
- **AC-3:** Given /30-write-spec und der spec-writer-Agent / When ein AC erst nach Deploy belegbar ist / Then weisen beide an, das Label `(nachgelagert)` zu setzen und den AC nie ohne Beleg abzuhaken.
- **AC-4:** Given Phase 8 / When ein nachgelagerter AC ohne Nachweis offen ist / Then blockt der Abschluss weiter (unverändert, Regression).

## Test Plan
- AC-1: `tests/test_staging_ac_nachgelagert_1610.py::test_sperrmeldung_nennt_nachgelagert_weg` (rot, dann grün).
- AC-3: `tests/test_staging_ac_nachgelagert_1610.py::test_spec_anleitung_nennt_nachgelagert` prüft Label und Stichwort „Deploy“ in Befehl und Agent.
- AC-2 und AC-4 (unverändertes Verhalten): bestehende Tests `tests/test_ci_nachweis_444.py::test_validator_nachgelagert_offen_ist_gueltig` und die Phase-8-Sperrtests dort laufen weiter grün.

## Betroffen
`core/hooks/adversary_dialog.py` (nur Meldungstext), `core/commands/30-write-spec.md`, `core/agents/spec-writer.md`, `docs/arbeitsweise.md`, ein Test, Notizdatei.
