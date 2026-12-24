# Mini-Spec: sync-main holt einen Hauptordner von einem ausgelieferten Zweig zurück (#1550)

Ursache: `sync-main` zieht nur den Standardzweig nach und meldet auf jedem anderen Zweig nur den Grund
(`default_branch_only`). Ein Hauptordner, der auf einem längst ausgelieferten Zweig mit inhaltsgleichen
Resten steht (iMac, #1034), kommt so nie heraus: im Hauptordner sperrt der Worktree-Zwang jedes Bash.

Lösung: Nur beim getippten `sync-main` (Parameter `leave_branch`, nicht beim automatischen Nachziehen nach
Push) wird ein solcher Hauptordner selbst auf den Standardzweig zurückgeholt:
1. Der aktuelle Zweig ist in `origin/<Standardzweig>` enthalten (Vorfahre), nichts Eigenes darauf.
2. Alle ungesicherten Änderungen an versionierten Dateien sind nachweislich Reste (byteweise gleich einer
   Fassung des Pfads in `HEAD..origin/<Standardzweig>`, Regel aus #1141) oder reine `__pycache__/*.pyc`.
   Unversionierte Dateien am Zielpfad eingehender Dateien: gleich = beiseitelegen (Regel aus #1121).
3. Reste nach `<git-dir>/agentos-reste/<Zeit>/` sichern (nie löschen), auf den Standardzweig wechseln,
   danach der übliche `merge --ff-only`. Meldung nennt den Wechsel und die Sicherung.
4. **Ausdrückliche Option `sync-main --abweichende-sichern` (Leitstand t15h, Nachtrag):** nur damit werden
   auch abweichende versionierte Dateien (Fassung kommt in keiner Version von origin/<Standardzweig> vor) nach
   `agentos-reste` verschoben, nie gelöscht, und zwar nur wenn der Zweig in origin/<Standardzweig> enthalten
   ist. Die Meldung nennt jede verschobene Datei einzeln. Ohne die Option bleibt alles wie in 1. bis 3.
   Geprüft: die abweichenden Fassungen am iMac (CHANGELOG.md, dirigent_stoerung.py) entsprechen keiner
   Fassung in der Geschichte von origin/main, die Rest-Regel wird deshalb nicht erweitert.
Weicht eine Datei ab (ohne Option), ist der Zweig nicht enthalten oder ist der Zustand unklar: nichts anfassen, Grund und
Pfade nennen, wie bisher.

## Scope
- `core/hooks/session_banner.py` (Parameter `leave_branch`, Zweigwechsel), `core/hooks/main_folder_heal.py`
  (Reste mit Ausnahme von `__pycache__`), `core/hooks/session_singleton_guard.py` (reicht den Parameter durch,
  Meldung)
- neue Testdatei, `changes/1550-sync-main-zweig.md` (kein CHANGELOG, keine Versionsnummer)

## Acceptance Criteria
- **AC-1:** Given ein Hauptordner auf einem Zweig, der in origin/main enthalten ist, mit inhaltsgleichen Resten (versioniert und unversioniert, auch `__pycache__`) / When `sync-main` läuft / Then steht der Hauptordner sauber auf main, die Reste liegen in `agentos-reste`, und die Meldung nennt Wechsel und Sicherungspfad.
- **AC-2:** Given derselbe Fall mit einer abweichenden Datei / When `sync-main` läuft / Then bleibt Zweig und Ordner unverändert, nichts liegt in `agentos-reste`, und die Meldung nennt den Pfad der abweichenden Datei.
- **AC-3:** Given ein Zweig mit eigenem Commit, der nicht in origin/main enthalten ist / When `sync-main` läuft / Then bleibt alles unverändert und die Meldung nennt den Grund.
- **AC-6:** Given derselbe Fall wie AC-2 / When `sync-main --abweichende-sichern` läuft / Then steht der Hauptordner sauber auf main, die abweichende Datei liegt mit ihrem Inhalt in `agentos-reste`, und die Meldung nennt sie einzeln.
- **AC-7:** Given ein Zweig mit eigenem Commit / When `sync-main --abweichende-sichern` läuft / Then bleibt alles unverändert (Option wirkt nur bei enthaltenem Zweig).
- **AC-4 (nachgelagert):** Given der echte iMac-Hauptordner aus #1034 / When `sync-main` mit dem veröffentlichten Stand läuft / Then steht er sauber auf main (Echtbeleg, nach Auslieferung).
- **AC-5:** Given das automatische Nachziehen nach Push (ohne `sync-main`) / When der Hauptordner auf einem anderen Zweig steht / Then ändert sich nichts, der Grund wird wie bisher gemeldet (bestehender Test AC-9 aus #1069 bleibt grün).

## Was darf sich nicht ändern
- Nachziehen auf dem Standardzweig, Reste-Regeln aus #1121 und #1141, Sperre bei fremden Änderungen.
- Es wird nie gelöscht, `reset`/`stash`/`rebase` kommen nicht vor.

## Manuelle Test-Schritte
1. Keine; Tests mit Wegwerf-Repos, Echtbeleg (AC-4) per `sync-main` am iMac nach dem Plugin-Update.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `tests/test_sync_main_zweig_1550.py`: AC-1, AC-2, AC-3, AC-5, AC-6, AC-7 mit Wegwerf-Repos

## Test Plan
- Neue Tests zuerst rot, dann grün; danach `test_reste_nachziehen_1141`, `test_hauptordner_reste_1121`, `test_main_folder_sync_1069`, `test_sync_main_169` mit `-n 4`.

## Definition of Done
- AC-1 bis AC-3 und AC-5 bis AC-7 durch Tests belegt, AC-4 am iMac mit `sync-main --abweichende-sichern` belegt (dort weichen zwei Dateien ab), #1550 und #1034 geschlossen.
