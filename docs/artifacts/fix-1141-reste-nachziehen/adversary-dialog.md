# Adversary Dialog — fix-1141-reste-nachziehen
Spec: docs/specs/fix-1141-reste-nachziehen.md
Datum: 2026-12-18 08:35

## Checkliste
- [x] **Input:** Hauptordner im Rückstand, geänderte oder fehlende versionierte Dateien, die nach `status --untracked-files=no` heute „ungespeicherte Änderungen“ ergeben.
- [x] **Output:** Alle Dateien nachweislich Rest: Hauptordner auf Upstream (`nachgezogen`), Kopien in `agentos-reste`. Sonst: Hauptordner unverändert, Meldung nennt bis zu 5 Pfade.
- [x] **Side effects:** Sicherung unter `<git-dir>/agentos-reste/<Zeit>/`; bei `sync-main` zusätzlich eine alte `index.lock` dort.
- [x] **AC-1:** Given ein Hauptordner im Rückstand, dessen geänderte Dateien teils voll gleich dem Upstream-Blob, teils auf ein Vielfaches von 4096 Bytes (größer 0) abgeschnittener Anfang davon sind / When `sync_folder` bzw. `sync-main` läuft / Then steht er auf dem Upstream (`nachgezogen`) und die Arbeitskopien liegen unter `.git/agentos-reste/<Zeit>/`
- [x] **AC-2:** Given eine geänderte Datei, die weder voll noch abgeschnittener Anfang des Upstream-Blobs ist, neben passenden / When nachgezogen werden soll / Then bleibt HEAD stehen, alle Dateien sind unverändert und die Meldung nennt den Pfad, bei mehr als 5 Pfaden genau 5 plus „und N weitere“
- [x] **AC-3:** Given eine geänderte Datei, die nicht in `git diff HEAD <upstream>` vorkommt / When nachgezogen werden soll / Then wird blockiert, nichts verändert und der Pfad genannt
- [x] **AC-4:** Given eine gestagte Änderung neben sonst passenden Resten / When nachgezogen werden soll / Then wird blockiert und nichts verändert
- [x] **AC-5:** Given eine leere oder fehlende Datei als einziger Befund / When nachgezogen werden soll / Then wird blockiert; liegt daneben mindestens ein voller Treffer, wird geheilt und nachgezogen
- [x] **AC-6:** Given eine Datei, deren Länge 4095 oder 4097 Bytes beträgt und die ein Anfang des Blobs wäre / When nachgezogen werden soll / Then gilt sie als abweichend, es wird blockiert und nichts verändert
- [x] **AC-7:** Given eine Typänderung, Modusänderung oder ein Symlink an einem Kandidatenpfad / When nachgezogen werden soll / Then gilt der Fall als abweichend, es wird blockiert und der Pfad genannt
- [x] **AC-8:** Given ein erkannter Rest / When geheilt wird / Then liegt jede betroffene Arbeitskopie unter `.git/agentos-reste/<Zeit>/<Pfad>` mit ihrem alten Inhalt, und es wurde nichts gelöscht
- [x] **AC-9:** Given ein erkannter Rest, bei dem der anschließende Merge endgültig scheitert / When das Nachziehen endet / Then liegt die Sicherung wieder an ihrem Platz, ohne ein vorhandenes Ziel zu überschreiben
- [x] **AC-10:** Given eine verwaiste `index.lock`, älter als 10 Minuten / When `sync-main` läuft / Then liegt sie unter `agentos-reste/<Zeit>/index.lock` und die Meldung nennt das; bei Banner und Automatik bleibt sie unangetastet am Platz, und eine jüngere Lock wird nie bewegt
- [x] **AC-11:** Given eine Ausnahme im Heil-Modul (per monkeypatch ausgelöst) / When nachgezogen werden soll / Then entsteht keine Ausnahme, es wird wie heute mit „ungespeicherte Änderungen“ blockiert und keine Datei geht verloren
- [x] **AC-12:** Given das Zeitbudget ist für die Heilung nicht mehr ausreichend / When nachgezogen werden soll / Then wird blockiert und nichts verändert
- [x] **AC-13:** Given unversionierte Dateien im Hauptordner, die nicht zum Rest gehören / When ein Rest geheilt und nachgezogen wird / Then bleiben sie unverändert an ihrem Platz

## Dialog

### Runde 1
**Adversary:** Testlauf: tests/test_reste_nachziehen_1141.py plus Regression (1121, 1069, 169, 185): 110 passed, 0 failed. Je Punkt geprueft: Klassifikation (`_classify_remnants`, gestagt/ausserhalb Diff/abweichend/leer-nur-mit-voll), Heilung (`heal_remnants`), Rueckgabe in `_pull_forward`, Lock nur mit `heal_lock=True` aus `_do_sync_main`.
Confirmation: AC: AC-1..AC-13, Input, Output, Side effects
Code reference: core/hooks/main_folder_heal.py:257
Evidence: Regeln 1-3 in `_classify_remnants`, Anfang nur bei len%4096==0 und len>0 und blob.startswith (`_remnant_kind`); Typ/Symlink/Modus ueber `_same_kind` abweichend. CONFIRMED
Confirmation: AC: AC-8, AC-9, AC-11, AC-13
Code reference: core/hooks/main_folder_heal.py:297
Evidence: `_move_aside` (rename, nie loeschen), `checkout HEAD -- <Pfade>` nur fuer Kandidaten, Ausnahme faengt `restore_remnants`, Rueckgabe `_UNSAVED`; kein clean/reset. CONFIRMED
Confirmation: AC: AC-10
Code reference: core/hooks/main_folder_heal.py:323
Evidence: Lock nur regulaere Datei, aelter 600 s, rename nach agentos-reste; Probe: frisch bleibt, alt wird bewegt, Symlink-Lock bleibt. CONFIRMED
Confirmation: AC: AC-12, AC-4, AC-2, AC-3
Code reference: core/hooks/session_banner.py:583
Evidence: `_heal_remnants` nur bei reason == _UNSAVED (Zeile 494), `left(3)`-Budget, bei reason != None `_restore(moved, remnants)`. CONFIRMED
Confirmation: AC: AC-10 (sync-main-Schalter)
Code reference: core/hooks/session_singleton_guard.py:1012
Evidence: `heal_lock=True` nur in `_do_sync_main`; Banner/Automatik rufen ohne. CONFIRMED
**Implementierer:** (nicht beteiligt; Pruefung auf Basis Code und Tests)

### Runde 2
**Adversary:** Datenverlust-Angriffe in tmp-Repos (Skript im Scratchpad): (1) Pfad mit Leerzeichen und Umlaut, ein voller plus ein auf 4096 gekuerzter Treffer: geheilt, beide Kopien unter agentos-reste mit Unterordner. (2) Modus-/Inhaltsabweichung (chmod +x, alter Inhalt): blockiert. (3) Symlink statt Datei (Ziel /etc/passwd): blockiert, Symlink unberuehrt. (4) Datei im Upstream geloescht / nicht im Diff: blockiert. (5) restore_remnants nach Heilung, waehrend inzwischen neue Arbeit an dem Pfad liegt (ungleich HEAD): neue Arbeit bleibt, Kopie bleibt in agentos-reste, kein Ueberschreiben. (6) index.lock frisch/alt/Symlink: wie spezifiziert. (7) autocrlf=true: Roh-Byte-Vergleich, kein Datenverlust (Sicherung liegt vor checkout). Pfade ausserhalb des Repos (../) sind nicht erreichbar, da Kandidaten nur aus git diff -z stammen. Kein Datenverlust provozierbar.
Verbleibend (kein Finding, nach Spec akzeptiert): eine ueber 10 Minuten alte, aber noch aktive index.lock wuerde bei sync-main bewegt, da nur das Alter zaehlt (Spec Regel 5); restore_remnants prueft `diff --quiet` und ersetzt danach per os.replace, ein theoretisches Zeitfenster zwischen Pruefung und Ersetzen besteht, Wirkung nur auf Datei gleich HEAD. Beide LOW, Beobachtung.
**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 110 passed, 0 failed, 0 übersprungen
Edge cases: Leerzeichen/Unicode, Symlink, Modus, upstream geloescht, Lock-Alter, autocrlf, Restore ohne Ueberschreiben: none broken
Regressions: None found
Checklist: 16/16 points proven

## Geprüfte Dateien

- sha256:d093955246a562741aca3c84b9c45e47c2958eea122ce7e134f5d9bdbf3c3785  core/hooks/main_folder_heal.py
- sha256:86a7a7d1f723363ea714c70c147c43bfd8fca7819ef206814bf1cb398e55e31e  core/hooks/session_banner.py
- sha256:7850074a9962ddf512d4389ace2e2523ce5b323e224bf5597532aafdc9251d52  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: 27da0633e06c7c8795fd53d15814f1e5eea9f976
- blob:234a8854f90e674500250f4efaca21558e4d2156  core/hooks/main_folder_heal.py
- blob:b357064116917f8cffb9cfb71a8b4f7be93c5b44  core/hooks/session_banner.py
- blob:c488e4ada1bbe9b67c07913c5ae2d1a970402842  core/hooks/session_singleton_guard.py
- fp:b4d3fa7456f3977193cc486180d717697f81ec72e65120469ae91cdaf4211ec7  core/hooks/main_folder_heal.py
- fp:0ab07a45f5fc15bcf5ebda247fa94fffee7bc9533fa5271278123ec83f3474c8  core/hooks/session_banner.py
- fp:6f1ce881527fc901a43edbd5a8cb65255aca37514812e9752aa655bc127f1421  core/hooks/session_singleton_guard.py

## Geprüfte Dateien

- sha256:d093955246a562741aca3c84b9c45e47c2958eea122ce7e134f5d9bdbf3c3785  core/hooks/main_folder_heal.py
- sha256:86a7a7d1f723363ea714c70c147c43bfd8fca7819ef206814bf1cb398e55e31e  core/hooks/session_banner.py
- sha256:7850074a9962ddf512d4389ace2e2523ce5b323e224bf5597532aafdc9251d52  core/hooks/session_singleton_guard.py

## Prüfbasis

- base: 27da0633e06c7c8795fd53d15814f1e5eea9f976
- blob:234a8854f90e674500250f4efaca21558e4d2156  core/hooks/main_folder_heal.py
- blob:b357064116917f8cffb9cfb71a8b4f7be93c5b44  core/hooks/session_banner.py
- blob:c488e4ada1bbe9b67c07913c5ae2d1a970402842  core/hooks/session_singleton_guard.py
- fp:b4d3fa7456f3977193cc486180d717697f81ec72e65120469ae91cdaf4211ec7  core/hooks/main_folder_heal.py
- fp:0ab07a45f5fc15bcf5ebda247fa94fffee7bc9533fa5271278123ec83f3474c8  core/hooks/session_banner.py
- fp:6f1ce881527fc901a43edbd5a8cb65255aca37514812e9752aa655bc127f1421  core/hooks/session_singleton_guard.py
