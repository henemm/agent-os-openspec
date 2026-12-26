# Adversary Dialog — plugin-cleanup-1664
Spec: docs/specs/chore-1664-plugin-aufraeumen.md
Datum: 2026-12-26 13:15

## Checkliste
- [ ] **Input:** Plugin-Cache und `.trash` im Zustand wie oben.
- [ ] **Output:** abgelöste, unbenutzte Fassungen und alte `.trash`-Einträge sind weg; alles andere unverändert.
- [ ] **Side effects:** Löschung unter `~/.claude/plugins/` nur in den zwei genannten Bereichen.
- [x] **AC-1:** Given eine Fassung mit `.orphaned_at` älter als 24 h, ohne `.in_use`-Eintrag lebender Prozesse und ohne Eintrag in `installed_plugins.json` / When der Lauf läuft / Then ist sie gelöscht. — Beleg: Runde 1
- [x] **AC-2:** Given eine Fassung mit `.orphaned_at` jünger als 24 h, mit einem lebenden Prozess in `.in_use` oder mit Eintrag in `installed_plugins.json` / When der Lauf läuft / Then bleibt sie unverändert. — Beleg: Runde 1
- [x] **AC-3:** Given die drei neuesten Fassungen sind abgelöst und alt / When der Lauf läuft / Then bleiben sie trotzdem erhalten. — Beleg: Runde 1
- [x] **AC-4:** Given `installed_plugins.json` fehlt, ist unlesbar oder enthält keinen Eintrag unter dem Cache-Ordner / When der Lauf läuft / Then wird keine Fassung gelöscht und der Lauf endet mit Fehler-Exit. — Beleg: Runde 1
- [x] **AC-5:** Given Fassungen, die nur ein lebender Prozess hält / When der Lauf läuft / Then bleiben sie, und die Ausgabe nennt Anzahl und PID des haltenden Prozesses. — Beleg: Runde 1
- [x] **AC-6:** Given `.trash`-Einträge älter als 24 h ohne Git-Stand oder mit vollständig gepushtem, sauberem Git-Stand / When der Lauf läuft / Then sind sie gelöscht; jüngere bleiben. — Beleg: Runde 1
- [x] **AC-7:** Given ein `.trash`-Eintrag älter als 24 h, der ein Git-Repo mit ungepushten Commits oder uncommitteten Änderungen ist, oder dessen Stand sich nicht prüfen lässt / When der Lauf läuft / Then bleibt er und wird in der Ausgabe gemeldet. — Beleg: Runde 1
- [x] **AC-8:** Given der Installer `scripts/install_plugin_cleanup_service.sh` / When er läuft / Then liegt ein launchd-Eintrag `com.henemm.plugin-cleanup` mit stündlichem Lauf und Protokoll unter `~/Library/Logs` bereit (Test mit Ersatzziel statt echtem `launchctl`). — Beleg: Runde 1
- [ ] **AC-9 (nachgelagert):** Given der Dienst auf dem iMac installiert ist / When zwei aufeinanderfolgende Tage gemessen werden / Then ist `.trash` nie größer als die Einträge der letzten 24 h, und keine laufende Sitzung verliert ihre Fassung (Beleg per `workflow.py nachweis`). — NACHGELAGERT

## Dialog

### Runde 1
**Adversary:** Datenverlust-Angriffe in Temp-Ordnern (PLUGIN_CLEANUP_*): 6 Fassungen alt; eingetragene (auch ueber ../-Pfad), lebende PID (.in_use/<eigene PID>), junge, neueste 3; fehlende installed.json; Symlink in .trash auf Ordner ausserhalb.
**Implementierer:** Lauf: 1.0.1 (lebende PID) Behalten, 1.0.3 und 1.0.7 (eingetragen, Pfad mit ../ aufgeloest) bleiben, 1.0.2 (jung) bleibt, nur 1.0.4 geloescht, neueste 3 bleiben; Meldung "1 Fassung(en), PID(s) 93550". Fehlende installed.json: rc=1, keine Fassung geloescht (.trash laeuft weiter). Symlink in .trash: Link geloescht, Ziel ausserhalb unberuehrt.
Code reference: core/hooks/plugin_cleanup.py:123

### Runde 2
**Adversary:** .trash-Repos: sauber+gepusht, dreckig, ungepusht, Zweig nur lokal, Repo ohne Remote, verschachteltes Repo in nicht-Repo-Eintrag, Fehlerfaelle im .in_use.
**Implementierer:** gepusht/sauber und bare: geloescht; dreckig, ungepusht, lokaler Zweig: behalten und gemeldet (git_risk Zeile 152). Befund F001: Eintrag ohne eigenes .git, der ein Repo mit uncommitteter Arbeit enthaelt, wird geloescht (Spec: nur "Eintrag, der ein Git-Repo ist" - spezkonform, aber Datenverlustrisiko). Befund F002: .in_use/<Ziffer wie "²"> -> isdigit() wahr, int() wirft ValueError, ganzer Lauf bricht mit Traceback ab (Zeile 100); nichts geloescht, aber Dienst dauerhaft blockiert. Installer (Zeile 21-27) hat stuendliches StartInterval 3600, Log unter ~/Library/Logs.
Code reference: core/hooks/plugin_cleanup.py:192
Code reference: core/hooks/plugin_cleanup.py:100
Code reference: scripts/install_plugin_cleanup_service.sh:26
Code reference: scripts/launchd/com.henemm.plugin-cleanup.plist:11

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**BROKEN**

F001 (MEDIUM, edge_case) core/hooks/plugin_cleanup.py:192 - nur Eintraege mit eigenem .git werden geprueft; verschachtelte Repos mit uncommitteter Arbeit werden geloescht. F002 (MEDIUM, edge_case) core/hooks/plugin_cleanup.py:100 - .in_use-Name wie "²" (isdigit wahr, int wirft) bricht den ganzen Lauf mit Traceback ab. Gesamtsuite wegen ueberlasteter Maschine nicht abgeschlossen (bei 58 % stehen geblieben); gezielt 13/13 gruen.

## Geprüfte Dateien

- sha256:40f192922bdc4facc44d54fdf81ae412ceecca3ee06756c32a365bd455cf8f49  core/hooks/plugin_cleanup.py
- sha256:b0b22f5315a44b42386f7a89eacd2b753e5611d800a7db5bb9769b192eb400bc  scripts/install_plugin_cleanup_service.sh
- sha256:b8bc0df0f2a0dc4dde5a8d4e8ea16322e3b0ccf7d401c4d719bbf012133253a0  scripts/launchd/com.henemm.plugin-cleanup.plist

## Prüfbasis

- base: c6cd3a7617b58de90fd7bbbee050a876b4e8309e
- blob:f2667117ed5c97b2b6ec450d5ba63f478faedcdf  core/hooks/plugin_cleanup.py
- blob:be8109b092f05a7d9522126ff7a15947fe751503  scripts/install_plugin_cleanup_service.sh
- blob:c47ca7c0be2787313757ffcc18b2e875f3a579e9  scripts/launchd/com.henemm.plugin-cleanup.plist
- fp:87a661235e83e5cece24753a8c219bd7e6fcdf2fd14fe20fde773ccad8eddcb0  core/hooks/plugin_cleanup.py
- fp:d744b3b998b9b29151ac95f5598ec3cb9e92be3564ea6e81ede9acc990350cd2  scripts/install_plugin_cleanup_service.sh
- fp:d92340339d335fa9c7f2205573e09aa41e125828c739e96f8db6c143682270f7  scripts/launchd/com.henemm.plugin-cleanup.plist
