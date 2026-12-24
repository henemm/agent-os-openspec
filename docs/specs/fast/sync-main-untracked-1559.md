# Mini-Spec: sync-main --abweichende-sichern sichert auch abweichende nicht versionierte Dateien (#1559)

Ursache: Die Option aus #1550 wirkt nur in `heal_remnants` (geänderte versionierte Dateien). Eine nicht
versionierte Datei am Zielpfad einer eingehenden Datei (iMac: `docs/artifacts/fix-1028-wiederholung-behoben/adversary-dialog.md`)
geht durch `heal_untracked`; weicht sie von der Fassung in `origin/main` ab, blockiert sie dort
(`_REASON`, "nicht versionierte Dateien, die vom neuen Stand abweichen"). Der Hauptordner bleibt auf dem alten Zweig.

Lösung: Mit `sync-main --abweichende-sichern` werden beim Zweigwechsel auch die abweichenden nicht versionierten
Dateien nach `<git-dir>/agentos-reste/<Zeit>/` verschoben (nie gelöscht), zusammen mit den gleichen. Die Meldung
nennt jede verschobene Datei einzeln. Schlägt der Wechsel danach fehl, werden sie zurückgelegt (bestehender
Mechanismus `_restore`). Ohne die Option bleibt das Verhalten unverändert.

## Scope
- `core/hooks/main_folder_heal.py` (`heal_untracked` mit Parameter `differing_ok`), `core/hooks/session_banner.py`
  (`_heal`, `_leave_branch` reichen den Parameter durch, Dateinamen der verschobenen unversionierten Dateien in die Meldung)
- Tests in `tests/test_sync_main_zweig_1550.py` (erweitert) oder neue Datei, `changes/1559-sync-main-untracked.md`

## Acceptance Criteria
- **AC-1:** Given ein Hauptordner auf einem in origin/main enthaltenen Zweig mit einer nicht versionierten Datei, die am Zielpfad einer eingehenden Datei liegt und in main anders aussieht / When `sync-main --abweichende-sichern` läuft / Then steht der Hauptordner auf main, die Datei liegt mit ihrem alten Inhalt in `agentos-reste`, und die Meldung nennt sie einzeln.
- **AC-2:** Given derselbe Fall / When `sync-main` ohne die Option läuft / Then bleibt Zweig und Datei unverändert, nichts liegt in `agentos-reste`, und die Meldung nennt den Pfad (wie bisher).
- **AC-3:** Given derselbe Fall, aber der Zweig hat einen eigenen Commit, der nicht in origin/main steht / When `sync-main --abweichende-sichern` läuft / Then bleibt alles unverändert.
- **AC-4:** Given abweichende versionierte und abweichende nicht versionierte Dateien zugleich / When `sync-main --abweichende-sichern` läuft / Then werden beide Arten gesichert und einzeln genannt.
- **AC-5 (nachgelagert):** Given der echte iMac-Hauptordner aus #1034 / When `sync-main --abweichende-sichern` mit dem veröffentlichten Stand läuft / Then steht er sauber auf main (Echtbeleg).

## Was darf sich nicht ändern
- Nachziehen auf dem Standardzweig, Reste-Regeln aus #1121, #1141 und #1550 ohne Option, Sperre bei fremden Änderungen.
- Es wird nie gelöscht, `reset`/`stash`/`rebase` kommen nicht vor.

## Manuelle Test-Schritte
1. Keine; Tests mit Wegwerf-Repos, Echtbeleg (AC-5) am iMac nach dem Plugin-Update.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] AC-1 bis AC-4 mit Wegwerf-Repos, zuerst rot

## Test Plan
- Neue Tests rot, dann grün; danach `test_sync_main_zweig_1550`, `test_hauptordner_reste_1121`, `test_reste_nachziehen_1141`, `test_main_folder_sync_1069` mit `-n 4`.

## Definition of Done
- AC-1 bis AC-4 durch Tests belegt, AC-5 am iMac belegt, #1559, #1550 und #1034 geschlossen.
