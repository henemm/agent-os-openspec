# Kontext: fix-1121-hauptordner-reste (Issue #1121, Epic #1060)

## Anfrage

Das Nachziehen des Haupt-Ordners bleibt hängen. Zwei belegte Fälle:

1. Unversionierte Dateien, byteweise gleich mit dem eingehenden Stand, lassen `git merge --ff-only` scheitern (flash-u_ontologie, 13 Commits Rückstand).
2. Ein abgebrochenes Nachziehen hinterlässt geänderte Dateien (eine davon auf genau 524288 Bytes abgeschnitten) und sperrt jedes weitere Nachziehen (Server, 4.48.12, 126 Commits Rückstand).

Dazu: Eine Worktree-Sitzung darf nicht per absolutem Pfad in den Haupt-Ordner schreiben.

Track: voller Prozess (Risiko Datenverlust). PO-Vorgabe 2026-12-17: Vorrang vor den übrigen Schritten im Epic.

## Akzeptanz (aus dem Issue)

- Inhaltsgleiche unversionierte Dateien blockieren nicht mehr (Test); abweichende bleiben, die Meldung nennt sie.
- Kein Schreiben aus dem Worktree in den Haupt-Ordner per absolutem Pfad (Test).
- Reste eines Abbruchs erkennen: jede geänderte Datei ist byteweise gleich mit einer Fassung aus `HEAD..origin/main` oder deren abgeschnittener Anfang → zurücksetzen und nachziehen (Test mit echtem Git). Weicht eine Datei ab, bleibt alles unverändert, die Meldung nennt die Dateien.
- Abbruch-Ursache untersucht; kein halber Stand bleibt liegen.
- Betriebsnachweis: Haupt-Ordner auf dem Server und auf dem iMac (#1034) auf origin/main, unversionierte Dateien noch da.

## Betroffene Stellen

| Datei | Stelle | Rolle |
|---|---|---|
| `core/hooks/session_banner.py` | `_MERGE_TIMEOUT_S = 4.0` (:341) | Zeitlimit je Merge |
| | `_ff_merge` (:362) | Merge in eigener Prozessgruppe, bei Timeout SIGTERM |
| | `_blocker` (:473) | Ausschlussgründe; `--untracked-files=no` (:482) |
| | `_retry_after_failed_merge` (:500), `_pull_forward` (:519), `sync_folder` (:566) | gemeinsamer Kern seit #1069 |
| `core/hooks/session_singleton_guard.py` | `_do_sync_main` (:967) | `sync-main`; laut Doku kein reset/checkout/stash/rebase |
| `core/hooks/post_bash.py` | :340-370 | Automatik nach Push / `gh pr merge` |
| `scripts/ship.py` | `sync_main_folder` (:481) | ruft `sync-main`, Timeout 20 s |
| `core/hooks/worktree_write_guard.py` | :61-85 | sperrt Edit/Write nur, wenn cwd im Worktree liegt; bei Exceptions offen |
| `core/hooks/bash_gate.py` | `_writes_main_repo` (:1433), Aufruf :2409 | nur im Worktree; `$VAR`/Glob werden übersprungen; mit Override-Token aus |

## Bestehende Specs und Entscheidungen

- `docs/specs/fix-1069-hauptordner-nachziehen.md`: ein gemeinsamer Kern für Banner, Automatik und `sync-main`.
- `docs/specs/fix-399-start-wartung.md`: SIGTERM statt SIGKILL (wegen `index.lock`); unversionierte Dateien zählen bewusst nicht als Blocker.
- `docs/specs/fast/feat-169-main-sync.md`: Dirty-Regel ohne unversionierte Dateien (`.claude/*`-Artefakte sollen nicht blockieren).
- `docs/specs/fix-417-bash-main-write.md`, `fix-435-symlink-parent.md`, `fix-653-target-dir-flag.md`: Bash-Schreibsperre.

Der Auftrag „zurücksetzen, wenn nachweislich Rest“ ändert die bisherige Zusage „kein reset/checkout“.

## Tests

- `tests/test_main_folder_sync_1069.py` (Hauptfälle), `tests/test_sync_main_169.py`, `tests/test_banner_behind_origin_185.py`.
- Lücke: kein Test mit unversionierten Dateien im Nachziehen; kein eigener Sperr-Test für `worktree_write_guard.py`.

## Offene Fragen für die Analyse

1. Abbruch-Ursache nachstellen. Verdacht (nicht belegt): 4-s-Limit beendet den Merge mitten im Schreiben. Die Grenze 524288 Bytes spricht eher für blockweises Schreiben oder eine Dateigrößengrenze.
2. Auf welchem Weg schrieb die Bau-Sitzung Briefing/Spec in den Haupt-Ordner (cwd im Haupt-Ordner, Teilagent, Bash mit Variable, `workflow.py`)?
3. Wie verhalten sich staged/neu angelegte/gelöschte Dateien im Rest eines Abbruchs?
4. Verwandt: #1034 (Reste auf dem iMac), #1106 (roter Nebenläufigkeits-Test auf macOS).

## Analysis

**Typ:** Bugfix, voller Prozess.

### Belegte Ursachen

- Unversionierte Datei am Zielpfad: `git merge --ff-only` verweigert sie immer (auch inhaltsgleich); `_blocker` sieht sie nicht, stderr geht nach DEVNULL, die Meldung ist generisch.
- Ignorierte Datei mit abweichendem Inhalt am Zielpfad wird beim Merge still überschrieben (nicht im Issue genannt).
- Server-Rest: Abbruch beim Schreiben von `CHANGELOG.md` (524288 Bytes), ORIG_HEAD und Dateien innerhalb von 15 ms. Das 4-s-Limit scheidet aus. Nachgestellt nur mit RLIMIT_FSIZE = 512 KiB (dabei bliebe `index.lock` liegen, auf dem Server liegt keiner). Herkunft **unbekannt**.
- Schreibsperre: `worktree_write_guard.py` greift nur bei Payload-cwd im Worktree. Wie die zwei Dateien im Fall flash-u entstanden, ist **nicht belegt**.

### Entscheidungen

- Nie löschen: betroffene Dateien nach `.git/agentos-reste/<Zeit>/` verschieben, dann ohne `-f` wiederherstellen.
- Unversioniert und gleich heißt: Typ, Ausführbit und Roh-Bytes stimmen mit dem eingehenden Stand überein. Alles andere: nichts anfassen, Pfade nennen (max. 5).
- `merge --no-overwrite-ignore` als zweite Sicherung (Wirkung per rotem Test belegen).
- Merge bei Zeitüberschreitung nicht mehr beenden, nur nicht mehr warten; stderr und Returncode in eine Datei im Git-Ordner.
- Neues Modul `core/hooks/main_folder_heal.py`; jeder Fehler darin führt zum heutigen Verhalten (blockieren).
- Keine Härtung der Bash-Sperre gegen `$VAR`, Glob, Heredoc (Flow vor Abwehr).

### Zuschnitt

| Schritt | Inhalt | ca. App-Zeilen |
|---|---|---|
| 1 (dieser Workflow, #1121) | gleiche / abweichende / ignorierte Dateien, Meldung mit Pfaden, Merge nicht mehr beenden, Merge-Protokoll | +150 / -20 |
| 2 (#1141) | Reste eines Abbruchs erkennen und heilen, alte `index.lock`, Betriebsnachweis Server und iMac | +140 |
| 3 (#1142) | Schreibsperre aus Worktree-Sitzungen | +30 |

### Offene Punkte

- Prüfen, ob `setup.py`, Copy-Modus und `migrate_to_plugin.py` das neue Modul mitkopieren.
