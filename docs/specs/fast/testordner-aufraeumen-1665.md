# Fast Track: Testordner abgebrochener Läufe zeitnah löschen (#1665)

**Workflow:** testordner-aufraeumen-1665 · **Issue:** #1665 · **Anlass:** henemm/henemm-infra#967

## Problem

pytest legt je Lauf einen Ordner `pytest-<N>` unter `$TMPDIR/pytest-of-<user>` an und schreibt eine
Sperrdatei `.lock` mit der PID des Laufs hinein. Die Sperre wird nur beim normalen Prozessende
entfernt. Ordner mit Sperre löscht pytest erst nach drei Tagen (`LOCK_TIMEOUT`). Hart beendete Läufe
(SIGKILL durch `qa_gate.py`, Zeitlimit, Fenster zu) lassen ihre Ordner deshalb drei Tage liegen;
auf dem iMac waren es über 100 Ordner (rechnerisch rund 47 GB). Der größte Einzeltest legt je Lauf
einen Klon des Repos (rund 190 MB) an und räumt ihn nie selbst weg.

## Lösung

1. **Aufräumen beim Laufstart** (`tests/conftest.py`, Hook `pytest_sessionstart`, nur im Hauptprozess,
   nicht in xdist-Workern): Für jeden Ordner `pytest-<N>` unter der Wurzel `pytest-of-<user>` gilt:
   - kein `.lock` → nicht anfassen (regelt pytest selbst, „letzte drei behalten“);
   - `.lock` unlesbar oder ohne gültige PID → nicht anfassen;
   - PID lebt (auch `PermissionError` beim Signal 0 zählt als lebend) und der Prozess ist älter als die
     Sperre → nicht anfassen (laufender Lauf);
   - PID lebt nicht → Ordner löschen;
   - PID lebt, aber der Prozess ist jünger als die Sperre (PID wiederverwendet) → Ordner löschen;
   - der eigene Basisordner wird nie gelöscht; Symlinks werden nie verfolgt.
   Das Alter der Sperre kommt aus der mtime der `.lock`-Datei (die Tests nicht verändern), nicht aus
   mtime/ctime des Ordnerinhalts (künstliche Zukunftsdaten, Hardlinks; siehe Issue).
   Fehler beim Löschen werden ignoriert, der Lauf startet trotzdem.
   Die Logik liegt als reine Funktion in einem kleinen Modul `tests/_testordner_1665.py`, damit sie
   ohne echten pytest-Lauf prüfbar ist; `conftest.py` ruft sie nur auf.
2. **Größter Einzeltest räumt selbst auf:**
   `tests/test_gate_event_log_worktree_280.py::test_previously_leaky_suites_do_not_touch_the_real_log`
   löscht seinen Klon in einem `finally`-Block.

## PO-Entscheidung (26.12.2026)

Aufräumen beim nächsten Teststart genügt; kein stündlicher Aufräumdienst in diesem Ticket (bestätigt vom Leitstand). Der stündliche Aufräumlauf auf den Macs als Netz folgt als eigenes Issue in henemm/henemm-infra (Erweiterung von `scripts/cleanup-tmp.py`). Die 2-Stunden-Grenze aus dem Issue gilt damit für Rechner, auf denen getestet wird; ohne Testläufe bleibt ein Rest liegen, wächst aber nicht.

## Nicht dabei

- Lokale Time-Machine-Zwischenstände (henemm/henemm-infra#967).
- Stündlicher Aufräumlauf auf den Macs: eigenes Issue in henemm/henemm-infra.
- Beenden verwaister Kindprozesse abgebrochener Läufe.

## Scope

Nur Test-Infrastruktur dieses Repos; kein App- oder Hook-Code (`core/` bleibt unberührt). Wirkt auf alle pytest-Ordner des Nutzers auf dem Rechner, auch aus anderen Repos, aber nur auf solche, deren Lauf nachweislich beendet ist.

## Betroffene Dateien

- `tests/_testordner_1665.py` (neu, Test-Infrastruktur)
- `tests/conftest.py` (Aufruf in `pytest_sessionstart`)
- `tests/test_gate_event_log_worktree_280.py` (`finally`)
- `tests/test_testordner_aufraeumen_1665.py` (neu, Tests)
- `changes/1665-testordner-aufraeumen.md`

## Acceptance Criteria

- **AC-1:** Ein per SIGKILL hart beendeter pytest-Lauf hinterlässt einen Ordner mit Sperre; dieser Rest verschwindet beim nächsten Testlauf auf demselben Rechner, weil der nächste pytest-Start mit derselben Wurzel ihn löscht (Test mit echtem Unterprozess und eigener Wurzel).
- **AC-2:** Ein noch laufender pytest-Lauf behält seinen Ordner, wenn parallel ein weiterer Lauf startet und aufräumt (Test mit echtem laufendem Unterprozess).
- **AC-3:** Ordner ohne Sperre, mit unlesbarer oder ungültiger Sperre, Symlinks und der eigene Basisordner werden nie gelöscht (Unit-Test der Funktion).
- **AC-4:** Eine Sperre, deren PID zwar lebt, deren Prozess aber jünger als die Sperre ist (wiederverwendete PID), gilt als tot und ihr Ordner wird gelöscht (Unit-Test mit künstlich alter Sperre).
- **AC-5:** In xdist-Workern (`PYTEST_XDIST_WORKER` gesetzt) räumt der Start nichts auf; nur der Hauptprozess räumt.
- **AC-6:** `test_previously_leaky_suites_do_not_touch_the_real_log` hinterlässt nach dem Lauf keinen Klon in seinem `tmp_path` (Test prüft den Ordner nach dem Lauf).
- **AC-7 (nachgelagert):** Messung auf dem iMac nach zwei Arbeitstagen: unter `pytest-of-<user>` liegen keine Ordner beendeter Läufe mit toter Sperre, die älter sind als der letzte Testlauf auf dem Rechner; ohne Sperre höchstens die letzten drei.

## Test Plan

- `tests/test_testordner_aufraeumen_1665.py`: Unit-Tests der Funktion (AC-3, AC-4, AC-5) mit eigener Wurzel in `tmp_path`; Integrationstests mit echtem pytest-Unterprozess für SIGKILL (AC-1) und laufenden Lauf (AC-2); Unterprozess-Lauf des Klon-Tests mit eigenem `--basetemp` (AC-6).
- Zuerst rot (Modul fehlt, Klon bleibt liegen), dann grün; dazu Lauf der betroffenen Testdateien.

## Definition of Done

- AC-1 bis AC-6 durch Tests belegt, betroffene Tests grün, Notizdatei vorhanden, ausgeliefert und veröffentlicht.
- AC-7 nachgelagert als Nachweis am Issue (Messung auf dem iMac nach zwei Arbeitstagen).
