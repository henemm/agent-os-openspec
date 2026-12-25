# Mini-Spec: sync-main sichert versionierte Setup-Reste unter .claude/ als Patch (#1627)

Ursache: Ein Hauptordner, dessen versionierte Dateien unter `.claude/` lokal vom Stand abweichen (Reste des alten
Setups, gregor_zwanzig#3987), gilt für `sync-main` als „ungespeicherte Änderung, kein Rest“ (#1141 kennt nur
Fassungen, die in `HEAD..origin/<Standardzweig>` vorkommen). Im Hauptordner sperrt der Worktree-Zwang jedes
Bash, ein stash/reset von Hand ist nicht erlaubt: der Ordner bleibt dauerhaft stehen.

Lösung: Nur beim getippten `sync-main` (Parameter `save_setup`, nicht beim automatischen Nachziehen):
1. Sind alle ungesicherten Änderungen an versionierten Dateien (inkl. gelöschte, gestagte) Pfade unter `.claude/`,
   wird `git diff --binary HEAD -- <Pfade>` als Patch nach `<git-dir>/agentos-reste/<Zeit>/setup-reste.patch`
   geschrieben (nie gelöscht), nur diese Pfade per `checkout HEAD` zurückgesetzt, danach der übliche `merge --ff-only`.
2. Liegt auch nur eine geänderte versionierte Datei außerhalb von `.claude/`: nichts anfassen, Grund wie bisher.
3. Scheitert der Merge endgültig, wird der Patch zurückgespielt (`git apply`), der Patch selbst bleibt liegen.
4. Die Meldung nennt den Patch-Pfad und jede gesicherte Datei.

## Scope
- `core/hooks/main_folder_heal.py` (`heal_setup_remnants`, `restore_setup`), `core/hooks/session_banner.py`
  (Parameter `save_setup` bis `_pull_forward`), `core/hooks/session_singleton_guard.py` (reicht durch, Meldung)
- neue Testdatei, `changes/1627-sync-main-setup-reste.md`

## Acceptance Criteria
- **AC-1:** Given versionierte Änderungen und eine gelöschte Datei nur unter `.claude/`, Hauptordner hinter origin/main / When `sync-main` läuft / Then steht er auf origin/main, der Patch mit allen Änderungen liegt in `agentos-reste`, die Meldung nennt Pfad und Dateien.
- **AC-2:** Given zusätzlich eine geänderte versionierte Datei außerhalb `.claude/` / When `sync-main` läuft / Then bleibt alles unverändert, kein Patch, Meldung nennt den Grund.
- **AC-3:** Given Setup-Reste und ein scheiternder Merge / When `sync-main` läuft / Then sind die Änderungen im Arbeitsordner wiederhergestellt.
- **AC-4:** Given das automatische Nachziehen (ohne `sync-main`) mit Setup-Resten / When es läuft / Then ändert sich nichts.
- **AC-5:** Bestehende Tests zu #169, #1069, #1121, #1141, #1550 bleiben grün.

## Was darf sich nicht ändern
- Reste-Regeln #1121/#1141/#1550, Sperre bei fremden Änderungen; nie löschen, kein reset/stash/rebase.

## Manuelle Test-Schritte
1. Keine; Wegwerf-Repos. Die betroffene Arbeitskopie (gregor_zwanzig, MacBook) wird nicht angefasst.

## Inline-Test
- [ ] `tests/test_sync_main_setup_reste_1627.py`: AC-1 bis AC-4

## Test Plan
- Neue Tests zuerst rot, dann grün; danach `test_reste_nachziehen_1141`, `test_sync_main_zweig_1550`, `test_main_folder_sync_1069`, `test_sync_main_169` mit `-n 4`.

## Definition of Done
- AC-1 bis AC-5 belegt, Version veröffentlicht, #1627 geschlossen.
