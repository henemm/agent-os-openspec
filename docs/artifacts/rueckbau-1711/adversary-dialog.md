# Adversary Dialog — rueckbau-1711
Spec: docs/artifacts/rueckbau-1711/spec-abnahme.md
Datum: 2026-12-29 06:42

## Checkliste
- [x] **AC-1:** REMOVED_SKILLS enthaelt die 12 entfernten Phasenbefehle (01-feature, 10-context, 20-analyse, 30-write-spec, 40-tdd-red, 50-implement, 60-validate, 81-add-artifact, 82-test, 83-user-story, 90-retro, 99-reset) und behaelt die frueheren Eintraege. — Beleg: 17 Eintraege, 17 eindeutig
- [x] **AC-2:** find_removed_aliases meldet nur markierte Alias-Dateien; unmarkierte Dateien gleichen Namens und fehlende Ordner bleiben unberuehrt. — Beleg: unmarkierte `01-feature.md` und `99-reset.md`
- [x] **AC-3:** Nach dem Rueckbau ist der Komplettlauf der Tests gruen. — Beleg: 8166 passed, 28 skipped, 0 failed

## Dialog

### Runde 1
**Adversary:** Beweis zu AC-1 und AC-2: REMOVED_SKILLS enthaelt die 12 Phasenbefehle, die alten 5 Eintraege bleiben, und projekteigene (unmarkierte) Dateien gleichen Namens werden nicht geloescht.
**Implementierer:** Eigenprobe mit Python: unmarkierte `01-feature.md` und `99-reset.md` -> `find_removed_aliases` liefert `[]`; nicht existierender Ordner -> `[]`; 17 Eintraege, 17 eindeutig. Die Schleife meldet nur Dateien, fuer die `is_alias_file` (Marker) zutrifft. Gezielte Tests (test_setup_alias_sync_150, test_alias_robust_350, test_rollen_entfernt_1615, test_commands_slim_740, test_deploy_selbst_707): 67 passed.
Code reference: core/hooks/alias_sync.py:315

### Runde 2
**Adversary:** AC-3 und Regression: Komplettlauf auf dem rebasierten Stand, was bleibt von den Befehlen uebrig?
**Implementierer:** `qa_gate.py --run --timeout 1500`: 8166 passed, 28 skipped, 0 failed (docs/artifacts/rueckbau-1711/test-run-output.txt). Zwischenlaeufe: die frueher gefundene Regression (test_nachpruefung_broken_561 verlangte /50-implement in 70-deploy.md) ist in Commit 2ed1cc38 behoben; ein einzelner Lastfehler test_fetch_timeout_reste_911 (Datei unveraendert) bestand isoliert und im Wiederholungslauf. `core/commands` und `.claude/commands` enthalten nur 00-intake, 70-deploy, 80-workflow. Textverweise in core/hooks gehoeren zu #1712.
Code reference: core/hooks/alias_sync.py:322

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

Aenderung beschraenkt auf eine Konstante; Randfaelle geprueft; Komplettlauf gruen.

## Geprüfte Dateien

- sha256:a67aef133cef5255139c41e81817fa0118383119c1d9908f26c7123bfae645e0  core/hooks/alias_sync.py

## Prüfbasis

- base: 042289d476b7ad0cc69ffcb50409724865b6d8af
- blob:100415c4cc33af44caf72698044f7f62ed0f8c1f  core/hooks/alias_sync.py
- fp:b043339e40efdaae61cdddeedc105abadfb129582c86f45cbf81993362e55755  core/hooks/alias_sync.py
