# Adversary Dialog — dirigent-abbau-4
Spec: docs/specs/fast/dirigent-abbau-4.md
Datum: 2026-12-25 16:49

## Checkliste
- [x] **AC-1:** Die 17 genannten Module unter `core/hooks/` und alle Tests, die nur sie prüfen, existieren nicht mehr; die Suche nach ihren Modulnamen findet im lebenden Code (core, scripts, hooks, setup.py) nichts.
- [x] **AC-2:** `hooks/hooks.json` und die Projekt-Hook-Konfiguration enthalten keinen Eintrag `dirigent_sitzung` mehr und bleiben gültiges JSON; die übrigen Hook-Einträge sind unverändert.
- [x] **AC-3:** `hook_utils.dirigent_uebernehmen`, `_normalize_dirigent` und `scripts/dirigent-takt.sh` sind entfernt; `hook_utils` lässt sich ohne Fehler importieren und das Lesen der Zustandsdatei verhält sich für alle übrigen Felder unverändert.
- [x] **AC-4:** Der Befehl `/dirigent` ist entfernt (`core/commands/dirigent.md`, `skills/dirigent`); Alias-Kopien entfernt `--refresh-aliases`; Anleitung (`docs/dirigent.md`, `docs/bedienung.md`) nennt keinen Dienst und keinen Befehl `/dirigent` mehr, die Nutzungslimit-Absätze sind gestrichen.
- [x] **AC-5:** Die Bleibe-Module `dirigent_auslastung`, `dirigent_messung`, `dirigent_rechner` sind unverändert; ihre Tests (u. a. `test_dirigent_messung_1066`, `_rechner_963`, `_rechnerdatei_1049`, `_arbeitsordner_1046`, `_auslastung_1370`) laufen grün ohne den alten Dienst; `tests/conftest.py` hängt nicht mehr an den gelöschten Modulen.
- [x] **AC-6:** Die Auslastung (`dirigent_auslastung.py`) und die Leitstand-Wartestellen (`leitstand_warten.py`) laufen im echten Aufruf weiter (Aufruf beider Skripte endet ohne Fehler).
- [x] **AC-7:** Die gesamte Testsuite ist grün; die Version ist veröffentlicht (Notizdatei in `changes/`).

## Dialog

### Runde 1
**Adversary:** Geprüft: Namenssuche (nur CHANGELOG-Historie, Datenpfade `.openspec/dirigent/`, Label-Wörter), JSON gültig, hooks.json-Diff nur -5 Zeilen dirigent_sitzung, Projekt-Hook-Konfiguration 0 Einfügungen/5 Löschungen ohne verbleibendes "dirigent", Bleibe-Module 0 Diff, Aufrufe rc=0, Alias-Probelauf im Scratchpad entfernt markierten Alias, lässt eigene Datei stehen. Volle Suite: 17 Fehler, davon 1 echt.

Finding:
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: tests/test_skill_path_resolution.py:193
  Description: Der Test verlangt genau 18 Skills mit Hook-Setup-Snippet (Kommentar nennt "+ dirigent"); nach Löschung von skills/dirigent gibt es 17.
  Spec requirement: AC-7 — gesamte Testsuite grün
  Conflict: `pytest tests/test_skill_path_resolution.py` -> `assert 17 == 18` (test_e_all_skills_share_identical_snippet), reproduzierbar einzeln.
  Remediation: Erwartung auf 17 senken, Kommentar anpassen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/hook_utils.py:3576
  Description: Das Lesen der Zustandsdatei ist sauber (nur dirigent-Feld entfällt). Verbleibend: in tests/test_dirigent_rechner_963.py wurden alle Tests, die dirigent_rechner.anwenden (unbekannt/mobil, Zeile 210 in dirigent_rechner.py) prüfen, gelöscht (Plan-gekoppelt); anwenden hat jetzt keinen Aufrufer im lebenden Code und keine Verhaltenstests (nur "ändert Eingaben nicht"). Ähnlich 1049/902: von 15 auf 3 bzw. 28 auf 6 Tests.
  Spec requirement: AC-5 — Bleibe-Module mit eigenen Tests grün
  Conflict: Abdeckung eines Bleibe-Moduls sinkt; kein Bruch, aber totes Modulstück ohne Test.
  Remediation: Zwei kleine Direkttests für anwenden (unbekannt, mobil aus) ergänzen oder anwenden entfernen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/alias_sync.py:315
  Description: REMOVED_SKILLS enthält "dirigent"; Probelauf: markierter Alias wird gefunden, unmarkierte Datei bleibt tabu. Kein Mangel; Gate-Lauf `qa_gate.py --run` brach nach 540 s Timeout ab (Rechner belegt), 3 Tests der Singleton-/Lock-Gruppe schlugen unter Last mit ambienter OPENSPEC_ACTIVE_WORKFLOW fehl, einzeln grün (156 passed) - nicht dem Diff zuzuordnen.
  Spec requirement: AC-4
  Conflict: keiner
  Remediation: keine

**Implementierer:** offen.

### Runde 2
**Adversary:** Zweiter Durchgang auf AC-3 (Diff gegen HEAD: `_normalize_auftrag` verliert nur das dirigent-Feld, Rest unverändert), AC-6 (beide Skripte rc=0, Auslastung liefert JSON), AC-7 Notiz (`bump: minor`, `### Removed — ... (#1617)` laut changes/README.md). Außerdem verwaiste Verweise: herdr-app JS/Skripte nutzen nur Datenpfade/Schlüssel `dirigent`, keine Modulimporte; .github ohne Treffer.
**Implementierer:** offen.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/alias_sync.py:315
  Evidence: Nur Bleibe-Module in core/hooks; Namenssuche ohne Treffer im lebenden Code.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/hook_utils.py:3576
  Evidence: hooks.json und Projekt-Hook-Konfiguration gültiges JSON, Diff nur Entfernung dirigent_sitzung.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/hook_utils.py:3576
  Evidence: hasattr beide False, Import ok, Diff nur das dirigent-Feld; Skript/Befehl/Skill fehlen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/alias_sync.py:315
  Evidence: Probelauf find_removed_aliases findet markierten Alias; Docs ohne Dienst/Befehl/Limit-Absatz des Dienstes.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/hook_utils.py:3576
  Evidence: Bleibe-Module 0 Diff; 248 passed, 1 skipped in Bleibe-/Dirigent-Tests (siehe F002 zur Abdeckung).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/alias_sync.py:315
  Evidence: dirigent_auslastung.py und leitstand_warten.py rc=0.
  Status: CONFIRMED

### Runde 3 (Nachprüfung der behobenen Befunde aus Runde 1)
**Adversary:** F001: skills/ hat 18 Verzeichnisse, 17 tragen den Hook-Snippet (nur 01-feature nicht); Test erwartet 17 (tests/test_skill_path_resolution.py:193). Weitere feste Skill-/Befehlszahlen mit dirigent: grep ohne weitere Treffer im lebenden Code (nur historische Specs/Artefakte). F002: neue Direkttests für dirigent_rechner.anwenden (tests/test_dirigent_rechner_963.py:101 ff.) in Scratchpad-Kopie mutiert (Eigener-Ausnahme entfernt, Plätze 0->1, e2.pop entfernt, mobil-Bedingung invertiert, Eingaben nicht kopiert): alle 5 Mutanten schlagen fehl, Basis 16 passed. AC-4/Isolation: monkeypatch.delitem in tests/test_dirigent_abbau_1617.py:149/176 stellt sys.modules wieder her. Alle 29 geänderten/neuen Testdateien plus test_state_write_lock_859 und test_skill_path_resolution dreimal mit -n 4: je 378 passed, 1 skipped, kein Flake.
**Implementierer:** offen.

Confirmation:
  AC: AC-7
  Code reference: tests/test_skill_path_resolution.py:193
  Evidence: 17 Skills mit Snippet real gezählt, Test grün in 3 Läufen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/alias_sync.py:315
  Evidence: AC-4-Tests vorhanden (test_dirigent_abbau_1617.py:194/199), isoliert, grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/hook_utils.py:3576
  Evidence: Isolationstest test_ac3 grün, Reihenfolge-Flake weg.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED — F001 und F002 behoben, Mutationsprobe erkennt alle Mutanten, geänderte Testdateien 3x grün (378 passed, 1 skipped). Volle Suite nicht gelaufen (Orchestrator).

**Orchestrator-Beleg AC-7:** volle Suite `pytest -n 4 tests` = 8819 passed, 21 skipped (docs/artifacts/dirigent-abbau-4/suite-voll.txt).

## Geprüfte Dateien

- sha256:384d8ba715d8aee0a408cee901bd100dd42c39e94dfbdc3ddd60b3660d5a849a  core/hooks/alias_sync.py
- sha256:9b84954326a4e9ceeb156958692f773ac90405435a04b0e1ef693def60da65fa  core/hooks/hook_utils.py
- sha256:c1db36e90939835715fad77b86000165fd2529f1fd019b20ad480409d1b9b1fe  tests/test_skill_path_resolution.py

## Prüfbasis

- base: 6a8d3b3d2f0cc7fc0abbaf56403f4a7209e7ddf5
- blob:8344487a7cbde7095ef5722bf8dcfeca8a809bc2  core/hooks/alias_sync.py
- blob:3880c972c5f74dada9e2669e4d1b97f48149abce  core/hooks/hook_utils.py
- blob:2ec566ad85406758d05abf6e7d64a0857f57969c  tests/test_skill_path_resolution.py
- fp:a266101b319a26029a71cf4ffd365b8afde3327c2af43b4885ddf5b4c07f06f9  core/hooks/alias_sync.py
- fp:516e5092c8bb35b3e45df74e0fb85ac68a4f5eb016d7ca237cf48f163d465727  core/hooks/hook_utils.py
- fp:7c9bed214ce6c5716b434efec2bed1b1a0ea1f90a2463b5b9f7a48f990c9af44  tests/test_skill_path_resolution.py

## Geprüfte Dateien

- sha256:384d8ba715d8aee0a408cee901bd100dd42c39e94dfbdc3ddd60b3660d5a849a  core/hooks/alias_sync.py
- sha256:9b84954326a4e9ceeb156958692f773ac90405435a04b0e1ef693def60da65fa  core/hooks/hook_utils.py
- sha256:c1db36e90939835715fad77b86000165fd2529f1fd019b20ad480409d1b9b1fe  tests/test_skill_path_resolution.py

## Prüfbasis

- base: 6a8d3b3d2f0cc7fc0abbaf56403f4a7209e7ddf5
- blob:8344487a7cbde7095ef5722bf8dcfeca8a809bc2  core/hooks/alias_sync.py
- blob:3880c972c5f74dada9e2669e4d1b97f48149abce  core/hooks/hook_utils.py
- blob:2ec566ad85406758d05abf6e7d64a0857f57969c  tests/test_skill_path_resolution.py
- fp:a266101b319a26029a71cf4ffd365b8afde3327c2af43b4885ddf5b4c07f06f9  core/hooks/alias_sync.py
- fp:516e5092c8bb35b3e45df74e0fb85ac68a4f5eb016d7ca237cf48f163d465727  core/hooks/hook_utils.py
- fp:7c9bed214ce6c5716b434efec2bed1b1a0ea1f90a2463b5b9f7a48f990c9af44  tests/test_skill_path_resolution.py
