# Notizdateien (#1326)

Jede Änderung bringt hier eine eigene Notiz mit, statt Versionsnummer und
`CHANGELOG.md` selbst anzufassen. So geraten zwei Auslieferungen dort nie in
Konflikt. Version und Änderungsliste entstehen erst bei der Veröffentlichung:
`release.yml` führt alle Notizen per `python3 scripts/release_notes.py build`
zu genau einer neuen Version zusammen und löscht sie danach.

## Format

Dateiname: `changes/<Issue>-<kurzname>.md`, zum Beispiel `changes/1326-versionen-bei-release.md`.

Inhalt:

1. Erste Zeile: Stufe der Versionserhöhung, genau eine von
   `patch`, `minor` oder `major`, in der Form `bump: <stufe>`.
2. Danach ein CHANGELOG-Block, der mit einer Überschrift `### ` beginnt und die
   Issue-Nummer `#<Issue>` nennt (Überschrift wie bisher im CHANGELOG, etwa
   `### Fixed — Kurzer Titel (#<Issue>)`, darunter die Listenpunkte).

## Regeln

- Die höchste Stufe aller Notizen bestimmt die neue Version; die Blöcke stehen
  nach Issue-Nummer sortiert im neuen Abschnitt.
- Ein PR mit Notiz erhöht die Version nicht selbst (die PR-Prüfung
  `release-readiness` wird sonst rot); er trägt auch nichts in `CHANGELOG.md` ein.
- Diese Datei (`README.md`) zählt nie als Notiz.
