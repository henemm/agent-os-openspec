---
entity_id: plugin_cleanup
type: module
created: 2026-12-26
updated: 2026-12-26
status: draft
version: "1.0"
tags: [macos, speicher, plugin, launchd]
---

# Plugin-Aufräumer für die Macs (#1664)

## Approval

- [ ] Approved

## Purpose

Auf den Macs sammeln sich abgelöste Plugin-Fassungen und `plugins/.trash` an (iMac 26.12.2026: 12 GB + 10,5 GB). Ein stündlicher, sicherer Aufräumlauf entfernt, was niemand mehr braucht. Er übernimmt die Regeln des Server-Laufs (`henemm-infra/scripts/cleanup-tmp.py`), die auf den Macs fehlen.

## Source

- **File:** `core/hooks/plugin_cleanup.py` (neu), `scripts/install_plugin_cleanup_service.sh` (neu), `scripts/launchd/com.henemm.plugin-cleanup.plist` (neu)
- **Identifier:** `clean_versions()`, `clean_trash()`, `main()`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `~/.claude/plugins/cache/henemm-private/agent-os-openspec/<Fassung>/` | Daten | Fassungen mit `.orphaned_at` (ms) und `.in_use/<PID>` |
| `~/.claude/plugins/installed_plugins.json` | Daten | eingetragene Fassungen bleiben |
| `~/.claude/plugins/.trash/*` | Daten | Marktplatz-Kopien (`henemm-private.bak`) |
| `scripts/install_watchdog_service.sh` | Vorbild | launchd-Installation |

## Scope

- **Affected Files:** `core/hooks/plugin_cleanup.py`, `scripts/install_plugin_cleanup_service.sh`, `scripts/launchd/com.henemm.plugin-cleanup.plist`, `tests/test_plugin_cleanup_1664.py`, `docs/bedienung.md`, `changes/1664-plugin-aufraeumen.md`
- **Estimated Changes:** ~150 LoC App-Code, Tests zusätzlich

## Implementation Details

- Läuft einmal je Stunde per launchd (Anmeldung des Mac-Benutzers), reines Python 3.10+, ohne Abhängigkeiten. Pfade per Umgebungsvariable überschreibbar (für Tests).
- **Fassungen:** Verzeichnis mit Namen `\d+(\.\d+)+`, die neuesten 3 bleiben immer. Gelöscht wird nur, wenn alle gelten: `.orphaned_at` ist ≥ 24 h alt; kein Eintrag in `.in_use/` zeigt auf einen lebenden Prozess (`os.kill(pid, 0)`); der Pfad steht nicht in `installed_plugins.json`. Ist `installed_plugins.json` nicht lesbar oder enthält keinen Eintrag unter dem Cache-Ordner, löscht der Lauf nichts.
- **Lange Sitzungen:** Eine lebende Sitzung hält ihre Fassungen fest; sie wird nie beschnitten (sie verlöre ihre Hooks mitten im Lauf). Der Lauf meldet je Lauf, wie viele Fassungen nur von lebenden Prozessen gehalten werden und von welchen PIDs; das Wachstum ist seit #1628 klein (5–7 MB je Fassung).
- **`.trash`:** Einträge ≥ 24 h (Änderungszeit) werden gelöscht. Ein Eintrag, der ein Git-Repo ist und ungepushte Commits oder uncommittete Änderungen hat (oder dessen Stand sich nicht prüfen lässt), bleibt und wird gemeldet.
- Ausgabe: eine Zeile je Löschung/Behalt, Schlusszeile mit freigegebenen MB; Exit 0 bei Erfolg, 1 bei Fehlern. Kein Ping nötig (lokaler Mac-Dienst, Protokoll in `~/Library/Logs/plugin-cleanup.log`).

## Expected Behavior

- **Input:** Plugin-Cache und `.trash` im Zustand wie oben.
- **Output:** abgelöste, unbenutzte Fassungen und alte `.trash`-Einträge sind weg; alles andere unverändert.
- **Side effects:** Löschung unter `~/.claude/plugins/` nur in den zwei genannten Bereichen.

## Acceptance Criteria

- **AC-1:** Given eine Fassung mit `.orphaned_at` älter als 24 h, ohne `.in_use`-Eintrag lebender Prozesse und ohne Eintrag in `installed_plugins.json` / When der Lauf läuft / Then ist sie gelöscht.
- **AC-2:** Given eine Fassung mit `.orphaned_at` jünger als 24 h, mit einem lebenden Prozess in `.in_use` oder mit Eintrag in `installed_plugins.json` / When der Lauf läuft / Then bleibt sie unverändert.
- **AC-3:** Given die drei neuesten Fassungen sind abgelöst und alt / When der Lauf läuft / Then bleiben sie trotzdem erhalten.
- **AC-4:** Given `installed_plugins.json` fehlt, ist unlesbar oder enthält keinen Eintrag unter dem Cache-Ordner / When der Lauf läuft / Then wird keine Fassung gelöscht und der Lauf endet mit Fehler-Exit.
- **AC-5:** Given Fassungen, die nur ein lebender Prozess hält / When der Lauf läuft / Then bleiben sie, und die Ausgabe nennt Anzahl und PID des haltenden Prozesses.
- **AC-6:** Given `.trash`-Einträge älter als 24 h ohne Git-Stand oder mit vollständig gepushtem, sauberem Git-Stand / When der Lauf läuft / Then sind sie gelöscht; jüngere bleiben.
- **AC-7:** Given ein `.trash`-Eintrag älter als 24 h, der ein Git-Repo mit ungepushten Commits oder uncommitteten Änderungen ist, oder dessen Stand sich nicht prüfen lässt / When der Lauf läuft / Then bleibt er und wird in der Ausgabe gemeldet.
- **AC-8:** Given der Installer `scripts/install_plugin_cleanup_service.sh` / When er läuft / Then liegt ein launchd-Eintrag `com.henemm.plugin-cleanup` mit stündlichem Lauf und Protokoll unter `~/Library/Logs` bereit (Test mit Ersatzziel statt echtem `launchctl`).
- **AC-9 (nachgelagert):** Given der Dienst auf dem iMac installiert ist / When zwei aufeinanderfolgende Tage gemessen werden / Then ist `.trash` nie größer als die Einträge der letzten 24 h, und keine laufende Sitzung verliert ihre Fassung (Beleg per `workflow.py nachweis`).

## Was darf sich nicht aendern

- Server-Lauf `cleanup-tmp.py` in henemm-infra, `plugin_refresh.py`, Sitzungsstart (keine zusätzliche Startzeit).
- Fassungen laufender Sitzungen und eingetragene Fassungen werden nie gelöscht.

## Definition of Done

- ACs 1–8 durch Tests belegt (zuerst rot, dann grün), Installer auf dem iMac eingerichtet (kein Gerät: iMac ist Rechner des Projekts, kein Hennings Gerät), AC-9 am Folgetag und Tag danach gemessen; MacBook Pro erhält den Dienst über denselben Installer.
- `docs/bedienung.md` nennt den Dienst; Notizdatei `changes/1664-plugin-aufraeumen.md`.

## Test Plan

- Pytest mit temporärem Plugin-Cache, Ersatz-`installed_plugins.json`, Ersatz-PIDs (eigener Prozess lebt, hohe PID tot) und Ersatz-`.trash` mit echten Git-Repos im Temp-Ordner (keine echten Namen/Pfade).
- Installer-Test mit `HOME` im Temp-Ordner und Attrappe für `launchctl`.

## Verworfene Alternative

Aufräumen beim Sitzungsstart im Plugin: läuft in jeder Sitzung und kostet Startzeit; ein stündlicher Dienst reicht, weil Fassungen erst nach 24 h freigegeben werden.

## Known Limitations

- Fassungen, die eine tagelang laufende Sitzung festhält, bleiben bis zu deren Ende; nur Meldung, keine Löschung.
- Ursache der `.trash`-Einträge (vermutlich `claude plugin marketplace update`) wird nicht behoben, nur aufgeräumt.
