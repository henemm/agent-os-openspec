# Mini-Spec: Testsuite-Tempo (#605)

## Ausgangslage (gemessen 2026-12-08)

- CI (`ci.yml`) und Release-Rückfall (`release_check.py`) laufen seit #640 schon parallel (`-n auto`), CI-Läufe 3–6 min.
- Lokal (Sitzungen, Developer-Agent, Gegenprüfung) steht in `docs/arbeitsweise.md` noch der serielle Lauf ohne `pytest-xdist`.
- Parallel-Lauf lokal (10 Kerne, Rechner mit Last 9–11 durch andere Sitzungen): 601 s, 4798 grün, 1 rot.
- Die rote Stelle ist `test_gate_event_log_worktree_280.py::test_previously_leaky_suites_do_not_touch_the_real_log`:
  Sie zählt 59 s lang die Zeilen im echten Gate-Log des Haupt-Repos; in diesem Fenster schrieb eine andere
  Sitzung (#804) eine echte Blockade hinein (Zeile 46, 10:42:34Z). Kein Fehler der Parallelisierung, sondern
  ein Test, der eine von allen Sitzungen geteilte Datei beobachtet.
- Die langsamsten Einzeltests starten andere Testdateien als Unterprozess noch einmal („bestehende Tests
  bleiben grün“): 107 s, 63 s, 54 s, 50 s, 21 s, dazu kleinere. Diese Dateien laufen im Gesamtlauf ohnehin.

## Messung lokal vorher (MacBook Pro, 10 Kerne, Last 8–16 durch andere Sitzungen und Simulatoren)

| Lauf | Prozesse | Zeit | Ergebnis |
|---|---|---|---|
| 1 | auto (10) | 10:02 | 1 rot (#280, fremde Log-Zeile) |
| 2 | auto (10) | 13:05 | 12 rot, alle Zeitgrenzen (u. a. 1-s-Grenze für `gh` in #461) |
| 3 | auto (10) | 10:28 | 1 rot (Zeitgrenze `test_mention_guard_617`) |
| 4 | 4 | 17:38 | 3 rot (Zeitgrenzen `test_plan_pane_lifecycle_496`) |

PO-Entscheidung (2026-12-08): Server unter 4 Minuten verbindlich; lokal parallel mit gebremster Prozesszahl,
Zeit gemessen, nicht zugesagt; lastempfindliche Zeitgrenzen-Tests in eigenem Ticket (#816).
Ticketpunkt 3 (Wortlaut-/Versions-Tests umstellen) ist nicht Teil dieses Tickets: Der Auftrag der steuernden
Sitzung (Epic #734) begrenzt ihn auf „nur nebenbei“; er ist vollständig nach #817 ausgelagert. Die Freigabe dieser
Spec durch den PO bestätigt diese Auslagerung.

## Was ändert sich

1. **Doppelläufe entfernen** (reine Wiederholung anderer Dateien, Aussage bleibt durch die Dateien selbst im Gesamtlauf gedeckt):
   - `test_config_edit_schutz_473.py`: `test_existing_edit_gate_suites_still_green`, `test_existing_bash_config_lock_suites_still_green`
   - `test_phase_listener_followlines_311.py`: `test_bestehende_freigabe_tests_bleiben_gruen`
   - `test_bash_gate_erkennung_299.py`: `test_bestehende_bash_gate_und_git_erkennungs_tests_bleiben_gruen`
   - `test_allowlist_haertung_437.py`: `test_bestehende_409_tests_bleiben_gruen`
   - `test_release_tested_proof_633.py`: nur der Unterprozess-Block „Regression des Wächters aus #93“
   **Ersatz:** neuer Test `tests/test_suite_tempo_605.py` prüft, dass jede früher doppelt gestartete Datei
   existiert und von pytest eingesammelt wird (`--collect-only`, ein Lauf, wenige Sekunden). Damit kann keine
   dieser Dateien unbemerkt aus dem Gesamtlauf verschwinden.
2. **Leck-Test #280 abschirmen:** Die beiden früher leckenden Dateien laufen in einem lokalen Klon des Repos
   (`git clone --local`), geprüft wird das Gate-Log dieses Klons. Andere Sitzungen können dort nicht schreiben;
   die Aussage („diese Tests schreiben nicht ins Log des Repos, in dem sie laufen“) bleibt.
3. **Lokaler Lauf parallel, gebremst:** `docs/arbeitsweise.md` und die Kurzfassung in `CLAUDE.md`: venv mit
   `pytest pyyaml pytest-xdist`, Lauf mit `-n 4` (wie CI-Runner; `-n auto` belegt auf geteilten Rechnern alle Kerne
   und machte in der Messung 12 Tests mit knappen Zeitgrenzen rot).
4. CHANGELOG, Version 4.48.4.

## Was darf sich nicht ändern

- CI-, Release- und Gate-Code (`ci.yml`, `release.yml`, `qa_gate.py`, Befehlstexte) bleiben unverändert.
- Kein Test verliert seine Aussage ohne Ersatz; alle übrigen Tests der sechs Dateien bleiben.
- Serieller Lauf (`pytest tests/` ohne `-n`) bleibt grün.

## Nachweis

- Vorher: drei Parallel-Läufe lokal (Zeit, Ergebnis), `--durations=40`.
- Nachher: drei Parallel-Läufe lokal mit `-n 4`, Laufzeit und Last protokolliert; rot nur Zeitgrenzen-Tests aus #816 (siehe AC-5); Laufzeit < 4 min im CI-Lauf des PRs.
- Messbericht (Zeiten vorher/nachher, zehn langsamste Dateien) als Kommentar an #605.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `test_suite_tempo_605.py`: früher doppelt gestartete Dateien existieren und werden eingesammelt (RED: Datei fehlt noch → Test sammelt nichts; zusätzlich RED-Fall: Test erkennt eine fehlende Datei).
- [ ] #280-Test grün, obwohl während des Laufs eine Zeile ins echte Log geschrieben wird (Nachstellung: Hintergrund-Schreiber).

## Scope

Nur Tests und Doku: sechs Testdateien, ein neuer Test, `docs/arbeitsweise.md`, `CLAUDE.md`, `CHANGELOG.md`,
`.claude-plugin/plugin.json`. Kein Hook-, Gate-, CI- oder Befehlscode.

## Acceptance Criteria

- **AC-1:** Die fünf Doppellauf-Tests und der #93-Unterprozessblock sind entfernt; die übrigen Tests der Dateien bleiben unverändert.
- **AC-2:** `tests/test_suite_tempo_605.py` schlägt fehl, wenn eine der früher doppelt gestarteten Dateien fehlt oder von pytest nicht eingesammelt wird, und ist sonst grün.
- **AC-3:** Der #280-Leck-Test bleibt grün, wenn während seines Laufs eine fremde Zeile ins echte Gate-Log des Repos geschrieben wird, und wird weiterhin rot, wenn die geprüften Dateien in das Log des Repos schreiben, in dem sie laufen.
- **AC-4:** `docs/arbeitsweise.md` und `CLAUDE.md` nennen `pytest-xdist` und `-n 4` für den lokalen Lauf.
- **AC-5:** Der CI-Lauf des PRs dauert unter 4 Minuten (verbindlich). Lokal: drei aufeinanderfolgende Läufe mit `-n 4` werden mit Laufzeit und Rechnerlast protokolliert; Zeit ohne Zusage (PO-Entscheidung 2026-12-08). Rote Tests lokal sind nur zulässig, wenn sie an einer Zeitgrenze unter Last scheitern und in #816 (lastfeste Zeitgrenzen) stehen; jeder andere rote Test ist ein Befund dieses Tickets.
- **AC-6:** Messbericht (vorher/nachher, zehn langsamste Dateien) als Kommentar an #605.

## Test Plan

- RED: `test_suite_tempo_605.py` vor Anlage der Prüfliste bzw. mit absichtlich falschem Dateinamen rot.
- RED #280: Nachstellung mit Hintergrund-Schreiber ins echte Log macht den alten Test rot, den neuen nicht.
- Gesamtlauf lokal dreimal mit `-n 4` (AC-5), CI mit `-n auto` auf dem 4-Kern-Runner.

## Definition of Done

- AC-1 bis AC-6 erfüllt, CI grün, Version 4.48.4 veröffentlicht, #605 geschlossen (Ticketpunkt 3 in #817, lastempfindliche
  Zeitgrenzen in #816).
