# Adversary Dialog — fix-1141-zwischenstaende
Spec: docs/specs/fix-1141-zwischenstaende.md
Datum: 2026-12-18 09:17

## Checkliste
- [x] **Input:** Hauptordner mit Resten eines Zwischenstands, Upstream weiter voraus.
- [x] **Output:** Reste gesichert unter `.git/agentos-reste/<Zeit>/`, Ordner auf Upstream.
- [x] **Side effects:** keine neuen; unversionierte Dateien bleiben.
- [x] **AC-1:** Given ein Hauptordner mit Resten von Commit 2, während `origin/main` auf Commit 3 steht (Dateien dort geändert) / When `sync_folder` läuft / Then ist er auf dem Upstream, die Reste liegen unter `agentos-reste`
- [x] **AC-2:** Given Dateien, die teils volle Fassung von Commit 2, teils 4096er-Anfang einer Fassung von Commit 1 sind / When nachgezogen werden soll / Then wird geheilt und nachgezogen
- [x] **AC-3:** Given eine Datei, die zu keiner Fassung in HEAD..upstream passt, neben passenden / When nachgezogen werden soll / Then bleibt alles unverändert und die Meldung nennt den Pfad
- [x] **AC-4:** Given eine Datei, die nur Anfang einer Fassung ist, ohne dass eine Datei voll passt / When nachgezogen werden soll / Then wird blockiert
- [x] **AC-5:** Given eine Datei mit Länge 4095 oder 4097, die Anfang einer Fassung wäre / When nachgezogen werden soll / Then gilt sie als abweichend und es wird blockiert
- [x] **AC-6:** Given der Spitzenfall (Rest gleich dem Stand an der Spitze) / When nachgezogen werden soll / Then verhält es sich wie bisher (keine Regression)

## Dialog

### Runde 1
**Adversary:** Suite: 107 passed (4 Testdateien, -n 4), `-k zz`: 7 passed (test-run-output.txt). Eigener Probelauf mit echtem Git (Skript im Scratchpad) gegen `_classify_remnants`: Modus x passend -> heilbar; Modus falsch -> blockiert; leer + voll -> heilbar; gestagt -> blockiert; Seitenzweig-Fassung (Merge -s ours) -> blockiert; nur Anfang -> blockiert; Zeitbudget 0 -> blockiert (kein Heilen); Glob-Namen (`a*b`) -> je Pfad korrekt (literal-pathspecs).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/main_folder_heal.py:234
  Evidence: `_versions` sammelt per `git log HEAD..upstream -- rel` alle Fassungen; Test test_zz_rest_vom_zwischenstand_wird_nachgezogen gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/main_folder_heal.py:262
  Evidence: `any(b.startswith(data) for b in blobs)` mit Laenge%4096 ueber alle passenden Fassungen; voll hat Vorrang (Z.260); Test _zz_anfang_der_zwischenfassung gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/main_folder_heal.py:283
  Evidence: jede "abweichend"-Datei blockiert alles und nennt den Pfad; Test _zz_unpassende_datei gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/main_folder_heal.py:289
  Evidence: ohne "voll" wird blockiert; Probe "anfang allein" blockiert.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/main_folder_heal.py:262
  Evidence: `len(data) % _PAGE == 0` Pflicht; Test _zz_laenge_4095_4097 (parametrisiert) gruen.
  Status: CONFIRMED

**Implementierer:** (nicht beteiligt; Adversary-Isolation)

### Runde 2
**Adversary:** Gezielte Brechversuche an Randfaellen: (a) Datei mit Modus nur in Zwischenfassung: Filter `fitting` (Z.253) prueft Modus je Fassung, kein falsches "voll". (b) Leere Datei: Z.256 "leer", zaehlt nicht als voll, braucht anderen Treffer. (c) Fehlende Spitze (an Spitze geloescht/umbenannt): Zwischenfassung wird trotzdem gefunden und als Rest erkannt, d.h. heilbar statt "abweichend" wie in Known Limitations beschrieben. Unkritisch: Inhalt ist exakt eine Fassung aus der Historie und wird ohnehin nach agentos-reste gesichert; kein Datenverlust. (d) Fassungen nur auf Seitenzweigen von Merges bleiben unsichtbar (History-Vereinfachung) -> blockiert, konservativ. (e) Zeitbudget: `_run` mit deadline; Budget 0 blockiert.

Finding:
  ID: F001
  Severity: LOW
  Category: spec_violation
  Code reference: core/hooks/main_folder_heal.py:234
  Description: `_versions` findet fuer an der Spitze geloeschte/umbenannte Pfade fruehere Zwischenfassungen; die Spec (Known Limitations) behauptet "abweichend".
  Spec requirement: Known Limitations
  Conflict: Verhalten ist grosszuegiger als dokumentiert, aber sicher (Reste werden gesichert).
  Remediation: Known Limitations in der Spec praezisieren.

Confirmation:
  AC: AC-6
  Code reference: core/hooks/main_folder_heal.py:239
  Evidence: Spitze wird als `tip` immer an erster Stelle aufgenommen; Test _zz_spitzenfall_unveraendert sowie 100 bestehende Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: Input/Output/Side effects
  Code reference: core/hooks/main_folder_heal.py:283
  Evidence: Reste werden nur nach Klassifikation verschoben (heal_remnants), unversionierte Dateien unberuehrt.
  Status: CONFIRMED

**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict

VERDICT: VERIFIED
Tests: 107 passed, 0 failed. Einziger Befund F001 (LOW, Doku-Abweichung zugunsten Sicherheit). Checklist 9/9.

## Geprüfte Dateien

- sha256:2c962d055b49d18e9be10208d7c11c4a761e16490f4ec226084b1bfeeee3523f  core/hooks/main_folder_heal.py

## Prüfbasis

- base: afd07f0f58bb3d418b7ad028b55bbfc065deea4c
- blob:a70e8adfdb6c912b1a1f85174c4c15630047d95b  core/hooks/main_folder_heal.py
- fp:abd1c0f796c0140388386cd2a9b4abfa591f05c46eb1f780e429911c311fdb50  core/hooks/main_folder_heal.py

## Geprüfte Dateien

- sha256:2c962d055b49d18e9be10208d7c11c4a761e16490f4ec226084b1bfeeee3523f  core/hooks/main_folder_heal.py

## Prüfbasis

- base: afd07f0f58bb3d418b7ad028b55bbfc065deea4c
- blob:a70e8adfdb6c912b1a1f85174c4c15630047d95b  core/hooks/main_folder_heal.py
- fp:abd1c0f796c0140388386cd2a9b4abfa591f05c46eb1f780e429911c311fdb50  core/hooks/main_folder_heal.py

## Geprüfte Dateien

- sha256:2c962d055b49d18e9be10208d7c11c4a761e16490f4ec226084b1bfeeee3523f  core/hooks/main_folder_heal.py

## Prüfbasis

- base: afd07f0f58bb3d418b7ad028b55bbfc065deea4c
- blob:a70e8adfdb6c912b1a1f85174c4c15630047d95b  core/hooks/main_folder_heal.py
- fp:abd1c0f796c0140388386cd2a9b4abfa591f05c46eb1f780e429911c311fdb50  core/hooks/main_folder_heal.py
