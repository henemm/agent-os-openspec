# Adversary Dialog — sync-main-zweig-1550
Spec: docs/specs/fast/sync-main-zweig-1550.md
Datum: 2026-12-24 10:04

## Checkliste
- [x] **AC-1:** Given ein Hauptordner auf einem Zweig, der in origin/main enthalten ist, mit inhaltsgleichen Resten (versioniert und unversioniert, auch `__pycache__`) / When `sync-main` läuft / Then steht der Hauptordner sauber auf main, die Reste liegen in `agentos-reste`, und die Meldung nennt Wechsel und Sicherungspfad. — Beweis: tests/test_sync_main_zweig_1550.py::test_ac1 (Zeile 45); core/hooks/session_banner.py:760 _leave_branch; Probe mit sieben Sonderzeichen-/Unterordner-Pfaden gruen
- [x] **AC-2:** Given derselbe Fall mit einer abweichenden Datei / When `sync-main` läuft / Then bleibt Zweig und Ordner unverändert, nichts liegt in `agentos-reste`, und die Meldung nennt den Pfad der abweichenden Datei. — Beweis: tests/test_sync_main_zweig_1550.py::test_ac2 (Zeile 64); core/hooks/main_folder_heal.py:343 outside/differ -> Block
- [x] **AC-3:** Given ein Zweig mit eigenem Commit, der nicht in origin/main enthalten ist / When `sync-main` läuft / Then bleibt alles unverändert und die Meldung nennt den Grund. — Beweis: tests/test_sync_main_zweig_1550.py::test_ac3 (Zeile 76); core/hooks/session_banner.py:766 merge-base --is-ancestor
- [ ] **AC-4 (nachgelagert):** Given der echte iMac-Hauptordner aus #1034 / When `sync-main` mit dem veröffentlichten Stand läuft / Then steht er sauber auf main (Echtbeleg, nach Auslieferung). — NACHGELAGERT (Echtbeleg am iMac nach Plugin-Update, laut Spec Definition of Done)
- [x] **AC-5:** Given das automatische Nachziehen nach Push (ohne `sync-main`) / When der Hauptordner auf einem anderen Zweig steht / Then ändert sich nichts, der Grund wird wie bisher gemeldet (bestehender Test AC-9 aus #1069 bleibt grün). — Beweis: tests/test_sync_main_zweig_1550.py::test_ac5 (Zeile 89); core/hooks/session_singleton_guard.py:1060 leave_branch nur im getippten sync-main

## Dialog

### Runde 1
**Adversary:** Code reference: core/hooks/session_banner.py:760 (_leave_branch), core/hooks/main_folder_heal.py:317 (pyc_ok), core/hooks/session_singleton_guard.py:1056. Angriffe mit Wegwerf-Repos (12 Faelle, Probe ausserhalb des Repos): Sonderzeichen/Leerzeichen/Umlaute/Unterordner, Dateiname mit Zeilenumbruch, abweichende unversionierte Datei, gestagte Aenderung, losgeloester HEAD, fehlendes lokales main, pyc+eigene Aenderung, Nicht-pyc in __pycache__, Zweig mit eigenem Commit. Ergebnis: alle Dateien byteweise gesichert, in jedem Sperrfall Zweig und Ordner unveraendert, agentos-reste leer, nie geloescht; kein reset/stash/rebase im Diff.
**Implementierer:** Bestaetigt durch Tests: 114 passed (test_sync_main_zweig_1550, 1141, 1121, 1069, 169) mit -n 4. AC-1/2/3/5 belegt, AC-4 nachgelagert.

### Runde 2
**Adversary:** Gezielte Gegenprobe Checkout-Fehler nach Beiseitelegen: lokales main mit eigener, nicht gepushter z.txt; im Hauptordner (Zweig feat) liegt eine abweichende unversionierte z.txt plus ein Rest x.txt. Der Checkout scheitert, Code: session_banner.py:778 (_restore(moved, remnants)). Zusaetzlich nicht beschreibbarer Unterordner (chmod 500): Beiseitelegen scheitert. Beleg: Meldung 'Wechsel auf main ist fehlgeschlagen — nichts geaendert', Zweig feat, Snapshot byteweise gleich, agentos-reste leer; beim Unterordner 'Reste liessen sich nicht sichern', ebenfalls unveraendert. Beobachtung LOW: heal_remnants sichert auch abgeschnittene Reste (Regel #1141), Spec nennt nur 'byteweise gleich'; kein Datenverlust, Spec-Klarstellung optional.
**Implementierer:** Kein Befund; kein Datenverlust, kein halber Zustand.

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Pruefung manuell: Der Zweigwechsel schreibt Dateien nur nach der Klassifikation (Reste byteweise gleich/Anfang des upstream-Blobs oder reine __pycache__/*.pyc); Test fuer diesen Weg: tests/test_sync_main_zweig_1550.py::test_ac1 und test_ac2.

## Verdict

VERDICT: VERIFIED

Tests: 114 passed, 0 failed, 0 uebersprungen. Checkliste: AC-1, AC-2, AC-3, AC-5 bewiesen, AC-4 nachgelagert.

Code reference: core/hooks/main_folder_heal.py:317
Code reference: core/hooks/session_banner.py:760
Code reference: core/hooks/session_singleton_guard.py:1056

## Geprüfte Dateien

- sha256:6884be9552b1cf3cf4ceff507150116331392d202941d8ec598cb49c05608b55  core/hooks/main_folder_heal.py
- sha256:f87e1708a45f7d2b2b8d3c25a1e878c3a1244fe588ef6b5293443dac0dacd406  core/hooks/session_banner.py
- sha256:7f567a35cb78d140dbf93b268fce3a11489f17e4ed94ccab1332c00504e66348  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: 240b46247d6abe620450a40d7227857aa1d215db
- blob:89bc5aa51d3a92718c36178f4842a41e4348a2eb  core/hooks/main_folder_heal.py
- blob:0c685b65fd2b4ec07a9ba36aaacef289ccfd5d44  core/hooks/session_banner.py
- blob:e98e0d9373ca1793da000c3178338102857a8813  core/hooks/session_singleton_guard.py
- fp:8c1f26dad02568be570a130e48eb297959d24ddab6a2d339fb0ec44325225a77  core/hooks/main_folder_heal.py
- fp:67f9d38c7ba0475f851ba9931279be1f5a3c3a032d0552debe9c612326ee6ea1  core/hooks/session_banner.py
- fp:e41430f918f2430bfd9e9ffef0ab0be4b1d1752f227280a7f32ce93bf9d36c83  core/hooks/session_singleton_guard.py

## Geprüfte Dateien

- sha256:6884be9552b1cf3cf4ceff507150116331392d202941d8ec598cb49c05608b55  core/hooks/main_folder_heal.py
- sha256:f87e1708a45f7d2b2b8d3c25a1e878c3a1244fe588ef6b5293443dac0dacd406  core/hooks/session_banner.py
- sha256:7f567a35cb78d140dbf93b268fce3a11489f17e4ed94ccab1332c00504e66348  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: 240b46247d6abe620450a40d7227857aa1d215db
- blob:89bc5aa51d3a92718c36178f4842a41e4348a2eb  core/hooks/main_folder_heal.py
- blob:0c685b65fd2b4ec07a9ba36aaacef289ccfd5d44  core/hooks/session_banner.py
- blob:e98e0d9373ca1793da000c3178338102857a8813  core/hooks/session_singleton_guard.py
- fp:8c1f26dad02568be570a130e48eb297959d24ddab6a2d339fb0ec44325225a77  core/hooks/main_folder_heal.py
- fp:67f9d38c7ba0475f851ba9931279be1f5a3c3a032d0552debe9c612326ee6ea1  core/hooks/session_banner.py
- fp:e41430f918f2430bfd9e9ffef0ab0be4b1d1752f227280a7f32ce93bf9d36c83  core/hooks/session_singleton_guard.py
