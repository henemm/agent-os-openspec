# Adversary Dialog — sync-main-zweig-1550
Spec: docs/specs/fast/sync-main-zweig-1550.md
Datum: 2026-12-24 10:04

## Checkliste
- [x] **AC-1:** Given ein Hauptordner auf einem Zweig, der in origin/main enthalten ist, mit inhaltsgleichen Resten (versioniert und unversioniert, auch `__pycache__`) / When `sync-main` läuft / Then steht der Hauptordner sauber auf main, die Reste liegen in `agentos-reste`, und die Meldung nennt Wechsel und Sicherungspfad. — Beweis: tests/test_sync_main_zweig_1550.py::test_ac1 (Zeile 45); core/hooks/session_banner.py:760 _leave_branch; Probe mit sieben Sonderzeichen-/Unterordner-Pfaden gruen
- [x] **AC-2:** Given derselbe Fall mit einer abweichenden Datei / When `sync-main` läuft / Then bleibt Zweig und Ordner unverändert, nichts liegt in `agentos-reste`, und die Meldung nennt den Pfad der abweichenden Datei. — Beweis: tests/test_sync_main_zweig_1550.py::test_ac2 (Zeile 64); core/hooks/main_folder_heal.py:343 outside/differ -> Block
- [x] **AC-3:** Given ein Zweig mit eigenem Commit, der nicht in origin/main enthalten ist / When `sync-main` läuft / Then bleibt alles unverändert und die Meldung nennt den Grund. — Beweis: tests/test_sync_main_zweig_1550.py::test_ac3 (Zeile 76); core/hooks/session_banner.py:766 merge-base --is-ancestor
- [ ] **AC-4 (nachgelagert, am iMac mit `sync-main --abweichende-sichern`):** Given der echte iMac-Hauptordner aus #1034 / When `sync-main` mit dem veröffentlichten Stand läuft / Then steht er sauber auf main (Echtbeleg, nach Auslieferung). — NACHGELAGERT (Echtbeleg am iMac nach Plugin-Update, laut Spec Definition of Done)
- [x] **AC-5:** Given das automatische Nachziehen nach Push (ohne `sync-main`) / When der Hauptordner auf einem anderen Zweig steht / Then ändert sich nichts, der Grund wird wie bisher gemeldet (bestehender Test AC-9 aus #1069 bleibt grün). — Beweis: tests/test_sync_main_zweig_1550.py::test_ac5 (Zeile 89); core/hooks/session_singleton_guard.py:1060 leave_branch nur im getippten sync-main

- [x] **AC-6:** Given derselbe Fall wie AC-2 / When `sync-main --abweichende-sichern` laeuft / Then steht der Hauptordner sauber auf main, die abweichende Datei liegt mit ihrem Inhalt in `agentos-reste`, und die Meldung nennt sie einzeln. — Beweis: tests/test_sync_main_zweig_1550.py::test_ac6; core/hooks/main_folder_heal.py:334 differing_ok; session_banner.py:786 names; Probe Mehrdatei (Leerzeichen, Umlaut, Binaer) gruen
- [x] **AC-7:** Given ein Zweig mit eigenem Commit / When `sync-main --abweichende-sichern` laeuft / Then bleibt alles unveraendert. — Beweis: tests/test_sync_main_zweig_1550.py::test_ac7; session_banner.py:770 merge-base-Pruefung steht vor dem Heilen

## Dialog

### Runde 1
**Adversary:** Code reference: core/hooks/session_banner.py:760 (_leave_branch), core/hooks/main_folder_heal.py:317 (pyc_ok), core/hooks/session_singleton_guard.py:1056. Angriffe mit Wegwerf-Repos (12 Faelle, Probe ausserhalb des Repos): Sonderzeichen/Leerzeichen/Umlaute/Unterordner, Dateiname mit Zeilenumbruch, abweichende unversionierte Datei, gestagte Aenderung, losgeloester HEAD, fehlendes lokales main, pyc+eigene Aenderung, Nicht-pyc in __pycache__, Zweig mit eigenem Commit. Ergebnis: alle Dateien byteweise gesichert, in jedem Sperrfall Zweig und Ordner unveraendert, agentos-reste leer, nie geloescht; kein reset/stash/rebase im Diff.
**Implementierer:** Bestaetigt durch Tests: 114 passed (test_sync_main_zweig_1550, 1141, 1121, 1069, 169) mit -n 4. AC-1/2/3/5 belegt, AC-4 nachgelagert.

### Runde 2
**Adversary:** Gezielte Gegenprobe Checkout-Fehler nach Beiseitelegen: lokales main mit eigener, nicht gepushter z.txt; im Hauptordner (Zweig feat) liegt eine abweichende unversionierte z.txt plus ein Rest x.txt. Der Checkout scheitert, Code: session_banner.py:778 (_restore(moved, remnants)). Zusaetzlich nicht beschreibbarer Unterordner (chmod 500): Beiseitelegen scheitert. Beleg: Meldung 'Wechsel auf main ist fehlgeschlagen — nichts geaendert', Zweig feat, Snapshot byteweise gleich, agentos-reste leer; beim Unterordner 'Reste liessen sich nicht sichern', ebenfalls unveraendert. Beobachtung LOW: heal_remnants sichert auch abgeschnittene Reste (Regel #1141), Spec nennt nur 'byteweise gleich'; kein Datenverlust, Spec-Klarstellung optional.
**Implementierer:** Kein Befund; kein Datenverlust, kein halber Zustand.

### Runde 3 (Nachtrag: Option --abweichende-sichern)
**Adversary:** Code reference: core/hooks/main_folder_heal.py:334 (differing_ok), core/hooks/session_banner.py:763 (_leave_branch), core/hooks/session_singleton_guard.py:306 (_is_sync_main_command). Angriffe mit Wegwerf-Repos (Probe ausserhalb des Repos, 13 Faelle):
1. Mehrere abweichende Dateien (Leerzeichen, Umlaut-Unterordner, Binaerinhalt `\xff\x00`) plus geloeschte versionierte und unversionierte Datei: Zweig main, `agentos-reste` enthaelt beide Dateien byteweise gleich, Meldung nennt `a b.txt, sub/ü.txt` einzeln, "nicht geloescht"; geloeschte Datei wird per checkout hergestellt (nichts verloren), unversionierte bleibt unberuehrt.
2. Zweig mit eigenem Commit (test_ac7) und Option: unveraendert, agentos-reste leer (merge-base-Pruefung laeuft vor dem Heilen).
3. Gestagte Aenderung mit Option: `diff --cached` blockiert, Snapshot gleich, nichts gesichert.
4. Losgeloester HEAD mit Option: Grund gemeldet, nichts geaendert.
5. Checkout scheitert (unversionierte z.txt kollidiert mit lokalem main-Commit) mit Option: Meldung "Wechsel auf main ist fehlgeschlagen — nichts geaendert", Zweig feat, Snapshot byteweise gleich, agentos-reste leer (Rueckstellung via _restore).
6. Ohne Option derselbe abweichende Fall: unveraendert, Pfad x.txt genannt, agentos-reste leer (AC-2 unveraendert).
7. Bash-Gate: erlaubt nur `python3 <guard> sync-main` und `... sync-main --abweichende-sichern`; abgelehnt: `;id`, `&&ls`, Zeilenumbruch, `$(id)`, Umleitung, Zusatz-Flag, `--force`, `=1`, Suffix, Grossschreibung, falsche Reihenfolge, `-c x`.
Beobachtung (LOW, kein Bruch): Die Option wirkt im Code auf alle geaenderten versionierten Dateien (auch abgeschnittene/volle) — gewollt, weil sie alles Geaenderte sichert; Dateinamen mit Zeilenumbruch erscheinen in der Meldung roh (nur Anzeige).
**Implementierer:** Kein Befund; Spec-Punkt 4 deckt das Verhalten.

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Pruefung manuell: Der Zweigwechsel schreibt Dateien nur nach der Klassifikation (Reste byteweise gleich/Anfang des upstream-Blobs oder reine __pycache__/*.pyc); mit Option zusaetzlich alles Geaenderte, aber erst nach der Enthalten-Pruefung (merge-base --is-ancestor) und ohne gestagte Aenderungen. Test fuer diesen Weg: tests/test_sync_main_zweig_1550.py::test_ac1, test_ac2, test_ac6, test_ac7.

## Verdict

VERDICT: VERIFIED

Tests: 9808 passed, 0 failed, 43 uebersprungen (Volllauf; 1. Lauf brach bei 97 % ohne Fehler am 540-s-Timeout ab, 2. Lauf mit 1500 s gruen). Checkliste: AC-1, AC-2, AC-3, AC-5, AC-6, AC-7 bewiesen, AC-4 nachgelagert (iMac mit `sync-main --abweichende-sichern`).

Code reference: core/hooks/main_folder_heal.py:334
Code reference: core/hooks/session_banner.py:763
Code reference: core/hooks/session_singleton_guard.py:306

## Geprüfte Dateien

- sha256:ac1c973db0f48e18e05bc7682ee48ec5ad4025aeca3546c7ee180cfe10657e8b  core/hooks/main_folder_heal.py
- sha256:ff5efee2922d15869971fc57b5f9ad2bf312d72d7a6a4eb521247e3c7a5abcc8  core/hooks/session_banner.py
- sha256:432f5d3000ed9b3e1a49602ba4206187f3ffe9f6593e2dda8e1e86ca75c6380a  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: a8fe84ab8cc4777113fc798c1f9be2b7d578e1bc
- blob:a869b805b321e48c7f6672de8ea83c6116dd6fa1  core/hooks/main_folder_heal.py
- blob:8504929b76a15e766c3c7be132b04f69776dc73f  core/hooks/session_banner.py
- blob:7313a3fcc0fe10bce91e9747b1057eb5b10fdcf3  core/hooks/session_singleton_guard.py
- fp:917344c50a64f0f29ebd4bc49a442bc6af91a4e1b7fcd62c89c87832bc44d340  core/hooks/main_folder_heal.py
- fp:cc3ec9bf3fd1f70b5b1d0ac8c8825f49163b1b4224770796aa8a82fa0ad87dc7  core/hooks/session_banner.py
- fp:eec4f90afc0115857241c53c85419f250517d9e8d2cfdf529d52af5c621e3f39  core/hooks/session_singleton_guard.py

## Geprüfte Dateien

- sha256:ac1c973db0f48e18e05bc7682ee48ec5ad4025aeca3546c7ee180cfe10657e8b  core/hooks/main_folder_heal.py
- sha256:ff5efee2922d15869971fc57b5f9ad2bf312d72d7a6a4eb521247e3c7a5abcc8  core/hooks/session_banner.py
- sha256:432f5d3000ed9b3e1a49602ba4206187f3ffe9f6593e2dda8e1e86ca75c6380a  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: a8fe84ab8cc4777113fc798c1f9be2b7d578e1bc
- blob:a869b805b321e48c7f6672de8ea83c6116dd6fa1  core/hooks/main_folder_heal.py
- blob:8504929b76a15e766c3c7be132b04f69776dc73f  core/hooks/session_banner.py
- blob:7313a3fcc0fe10bce91e9747b1057eb5b10fdcf3  core/hooks/session_singleton_guard.py
- fp:917344c50a64f0f29ebd4bc49a442bc6af91a4e1b7fcd62c89c87832bc44d340  core/hooks/main_folder_heal.py
- fp:cc3ec9bf3fd1f70b5b1d0ac8c8825f49163b1b4224770796aa8a82fa0ad87dc7  core/hooks/session_banner.py
- fp:eec4f90afc0115857241c53c85419f250517d9e8d2cfdf529d52af5c621e3f39  core/hooks/session_singleton_guard.py
