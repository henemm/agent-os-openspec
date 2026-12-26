# Adversary Dialog — plugin-cleanup-1664
Spec: docs/specs/chore-1664-plugin-aufraeumen.md
Datum: 2026-12-26 13:43

## Checkliste
- [x] **Input:** Plugin-Cache und `.trash` im Zustand wie oben. — Beleg: 15 passed in 1.44s
- [x] **Output:** abgelöste, unbenutzte Fassungen und alte `.trash`-Einträge sind weg; alles andere unverändert. — Beleg: 15 passed in 1.44s
- [x] **Side effects:** Löschung unter `~/.claude/plugins/` nur in den zwei genannten Bereichen. — Beleg: 15 passed in 1.44s
- [x] **AC-1:** Given eine Fassung mit `.orphaned_at` älter als 24 h, ohne `.in_use`-Eintrag lebender Prozesse und ohne Eintrag in `installed_plugins.json` / When der Lauf läuft / Then ist sie gelöscht. — Beleg: 15 passed in 1.44s
- [x] **AC-2:** Given eine Fassung mit `.orphaned_at` jünger als 24 h, mit einem lebenden Prozess in `.in_use` oder mit Eintrag in `installed_plugins.json` / When der Lauf läuft / Then bleibt sie unverändert. — Beleg: 15 passed
- [x] **AC-3:** Given die drei neuesten Fassungen sind abgelöst und alt / When der Lauf läuft / Then bleiben sie trotzdem erhalten. — Beleg: 15 passed in 1.44s
- [x] **AC-4:** Given `installed_plugins.json` fehlt, ist unlesbar oder enthält keinen Eintrag unter dem Cache-Ordner / When der Lauf läuft / Then wird keine Fassung gelöscht und der Lauf endet mit Fehler-Exit. — Beleg: 15 passed in 1.44s
- [x] **AC-5:** Given Fassungen, die nur ein lebender Prozess hält / When der Lauf läuft / Then bleiben sie, und die Ausgabe nennt Anzahl und PID des haltenden Prozesses. — Beleg: 15 passed in 1.44s
- [x] **AC-6:** Given `.trash`-Einträge älter als 24 h ohne Git-Stand oder mit vollständig gepushtem, sauberem Git-Stand / When der Lauf läuft / Then sind sie gelöscht; jüngere bleiben. — Beleg: 15 passed
- [x] **AC-7:** Given ein `.trash`-Eintrag älter als 24 h, der ein Git-Repo mit ungepushten Commits oder uncommitteten Änderungen ist, oder dessen Stand sich nicht prüfen lässt / When der Lauf läuft / Then bleibt er und wird in der Ausgabe gemeldet. — Beleg: 15 passed
- [x] **AC-8:** Given der Installer `scripts/install_plugin_cleanup_service.sh` / When er läuft / Then liegt ein launchd-Eintrag `com.henemm.plugin-cleanup` mit stündlichem Lauf und Protokoll unter `~/Library/Logs` bereit (Test mit Ersatzziel statt echtem `launchctl`). — Beleg: 15 passed in 1.44s
- [ ] **AC-9 (nachgelagert):** Given der Dienst auf dem iMac installiert ist / When zwei aufeinanderfolgende Tage gemessen werden / Then ist `.trash` nie größer als die Einträge der letzten 24 h, und keine laufende Sitzung verliert ihre Fassung (Beleg per `workflow.py nachweis`). — NACHGELAGERT

## Dialog

### Runde 1
**Adversary:** F001/F002 brechen: Symlink-Schleife, .git als Datei, 5-fach verschachteltes Repo ohne Remote, Symlink-Eintrag auf Repo, .git-Symlink, Repo in .git, Nicht-ASCII-Ziffern/Unterstrich/Plus/Leerzeichen in .in_use (Temp-Ordner, nie echtes ~/.claude).
**Implementierer:** Probe-Skript: Schleife -> keine Repos, kein Haenger (os.walk folgt Symlinks nicht). .git-Datei mit ungueltigem gitdir -> "Stand nicht pruefbar" (bleibt). Tief verschachtelt ohne Remote -> "x/y/z/w/v: kein Remote" (bleibt). Symlink-Eintrag auf Repo -> git_repos leer, remove() loescht nur den Link (unlink, nicht Ziel). .git-Symlink -> als Repo erkannt, bleibt. Repo in .git ignoriert. live_holders: '٣','1_0','+5',' 7' alle als lebend. 15 Tests in tests/test_plugin_cleanup_1664.py gruen (15 passed).
Code reference: core/hooks/plugin_cleanup.py:175
Code reference: core/hooks/plugin_cleanup.py:100

### Runde 2
**Adversary:** Restliche Punkte gegen HEAD 504273a0 beweisen: AC-1, AC-3, AC-4, AC-5, AC-8 per Test, Input/Output/Side effects per Code und Test.
**Implementierer:** Lauf `pytest tests/test_plugin_cleanup_1664.py`: 15 passed in 1.44s. Einzeln PASSED: test_ac1_alte_unbenutzte_fassung_wird_geloescht, test_ac3_neueste_drei_bleiben, test_ac4_ohne_lesbare_installationsliste_wird_nichts_geloescht[fehlt/kaputt/ohne_cache_eintrag], test_ac5_nur_von_lebenden_gehalten_wird_gemeldet, test_ac8_installer_legt_launchd_eintrag_an. Input/Output: Tests ac1/ac2/ac6 bauen Cache und .trash in Temp-Ordnern per PLUGIN_CLEANUP_CACHE/_INSTALLED/_TRASH, alte unbenutzte Fassungen und alte Trash-Eintraege sind danach weg, alles andere unveraendert. Side effects: remove() wird nur an zwei Stellen aufgerufen, fuer Fassung v (Zeile 140) und .trash-Eintrag (Zeile 219); alles andere bleibt unangetastet.
Code reference: core/hooks/plugin_cleanup.py:140
Code reference: core/hooks/plugin_cleanup.py:219

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

F001 und F002 hielten allen Angriffen stand; 15 gezielte Tests gruen.

## Geprüfte Dateien

- sha256:c462101c063e1177350caf46611f8d87761ce0f9d67c1e3780454d8d423bd5b0  core/hooks/plugin_cleanup.py

## Prüfbasis

- base: c6cd3a7617b58de90fd7bbbee050a876b4e8309e
- blob:71746e55ef220062caa4b66b04bc3508b8524601  core/hooks/plugin_cleanup.py
- fp:2529a7fb05ada767c34cbb957b94717b7c975480f6f615cd2be6b85090b67a97  core/hooks/plugin_cleanup.py

## Geprüfte Dateien

- sha256:c462101c063e1177350caf46611f8d87761ce0f9d67c1e3780454d8d423bd5b0  core/hooks/plugin_cleanup.py

## Prüfbasis

- base: c6cd3a7617b58de90fd7bbbee050a876b4e8309e
- blob:71746e55ef220062caa4b66b04bc3508b8524601  core/hooks/plugin_cleanup.py
- fp:2529a7fb05ada767c34cbb957b94717b7c975480f6f615cd2be6b85090b67a97  core/hooks/plugin_cleanup.py
