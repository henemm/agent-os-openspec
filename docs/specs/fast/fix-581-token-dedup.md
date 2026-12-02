# Mini-Spec: fix-581-token-dedup

Issue #581. `scripts/token_report.py` (eigenständiges Messwerkzeug, kein Hook/Gate) entfernt doppelte Antworten (`message.id`) nur innerhalb einer Protokolldatei. Eine fortgesetzte Sitzung enthält die Antwortzeilen der früheren Sitzung noch einmal; dadurch zählte die Messung zu #361 1721 statt 1280 Nachrichten.

## Was ändert sich
- `load()` dedupliziert über alle eingelesenen Dateien und Projektordner hinweg: je `message.id` genau ein Datensatz, Regel wie bisher die Zeile mit dem höchsten `output_tokens`. Bei Gleichstand gewinnt der zuerst eingelesene (Dateien werden je Ordner sortiert gelesen; deterministisch).
- Zeilen ohne `message.id` bleiben einzeln gezählt (Schlüssel enthält den Dateipfad, damit gleiche Zeilennummern verschiedener Dateien nicht kollidieren).
- Docstring des Moduls nennt die globale Deduplizierung.
- CHANGELOG-Eintrag, Patch-Version.

## Was darf sich nicht ändern
- Kein Hook-, Gate- oder Agentencode (`core/`) wird geändert.
- Deduplizierung innerhalb einer Datei (Streaming-Duplikate) verhält sich wie bisher.
- Phasenzuordnung, Akteur, Zweig-Filter und Ausgabeformat bleiben unverändert; alle bestehenden Tests in `tests/test_token_report.py` bleiben grün.

## Acceptance Criteria
- **AC-1:** Given zwei Hauptsitzungsdateien, die dieselbe `message.id` enthalten / When `collect()` läuft / Then wird die Nachricht einmal gezählt (`msgs` = 1) und ihre Tokens einmal.
- **AC-2:** Given dieselbe ID in zwei Dateien mit unterschiedlichem `output_tokens` / When `collect()` läuft / Then zählen die Werte der Zeile mit dem höchsten `output_tokens`.
- **AC-3:** Given dieselbe ID in zwei verschiedenen Projektordnern / When beide Ordner übergeben werden / Then wird sie einmal gezählt.
- **AC-4:** Given je eine Zeile ohne `message.id` an gleicher Zeilenposition in zwei Dateien / When `collect()` läuft / Then werden beide gezählt.

## Manuelle Test-Schritte
1. Entfällt; `pytest tests/test_token_report.py`.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `test_same_id_in_two_files_counted_once_with_max_output` (AC-1, AC-2)
- [ ] `test_same_id_across_project_dirs_counted_once` (AC-3)
- [ ] `test_rows_without_id_in_two_files_both_counted` (AC-4)

## Architektur-Entscheidung (ADR)
- **ADR-Nr.:** keine
- **Rationale:** Kleinste Änderung an der bestehenden Regel statt Umstieg auf den Lader von `core/tools/token_analyse.py`: dessen Lader liefert keine Zeitstempel, Zweige und Bash-Befehle, die `token_report.py` für Phasen und Zweig-Filter braucht. Die globale Regel entspricht der von `token_analyse` (eine ID zählt einmal über alle Dateien).
