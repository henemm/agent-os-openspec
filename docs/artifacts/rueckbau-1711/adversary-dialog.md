# Adversary Dialog — rueckbau-1711
Spec: changes/1711-befehle-agenten-rueckbau.md
Datum: 2026-12-29 06:06

## Checkliste

## Dialog

### Runde 1
**Adversary:** Beweis, dass REMOVED_SKILLS die 12 Phasenbefehle (01-feature, 10-context, 20-analyse, 30-write-spec, 40-tdd-red, 50-implement, 60-validate, 81-add-artifact, 82-test, 83-user-story, 90-retro, 99-reset) enthaelt, die alten 5 Eintraege nicht verloren gehen und projekteigene (unmarkierte) Dateien gleichen Namens nicht geloescht werden.
**Implementierer:** Eigenprobe mit Python: unmarkierte `01-feature.md` und `99-reset.md` im Befehlsordner -> `find_removed_aliases` liefert `[]`; nicht existierender Ordner -> `[]`; 17 Eintraege, 17 eindeutig (keine Doppelten). Die Schleife prueft per `is_alias_file` die Marker, bevor sie eine Datei meldet.
Code reference: core/hooks/alias_sync.py:315

### Runde 2
**Adversary:** Regression: Was bleibt von den Befehlen uebrig, und bricht ein Test? Komplettlauf und Gegenpruefung der Rest-Befehle.
**Implementierer:** `core/commands` und `.claude/commands` enthalten nur 00-intake, 70-deploy, 80-workflow. Gezielt: test_setup_alias_sync_150, test_alias_robust_350, test_rollen_entfernt_1615, test_commands_slim_740, test_deploy_selbst_707 = 67 passed. Komplettlauf `qa_gate.py --run --timeout 1500` auf dem rebasierten Stand: 8166 passed, 28 skipped, 0 failed (docs/artifacts/rueckbau-1711/test-run-output.txt). Frueher gefundene Regression (tests/test_nachpruefung_broken_561.py verlangte /50-implement in 70-deploy.md) ist im Commit 2ed1cc38 behoben; ein Zwischenlauf mit einem einzelnen Lastfehler (test_fetch_timeout_reste_911) bestand isoliert (12 passed, Datei unveraendert) und im Wiederholungslauf. Hinweis: core/hooks-Textverweise auf entfernte Befehle gehoeren zu #1712.
Code reference: core/hooks/alias_sync.py:322

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

Aenderung beschraenkt auf eine Konstante; Randfaelle (unmarkiert, fehlender Ordner, Doppelte) geprueft; Komplettlauf gruen.

## Geprüfte Dateien

- sha256:a67aef133cef5255139c41e81817fa0118383119c1d9908f26c7123bfae645e0  core/hooks/alias_sync.py

## Prüfbasis

- base: 042289d476b7ad0cc69ffcb50409724865b6d8af
- blob:100415c4cc33af44caf72698044f7f62ed0f8c1f  core/hooks/alias_sync.py
- fp:b043339e40efdaae61cdddeedc105abadfb129582c86f45cbf81993362e55755  core/hooks/alias_sync.py
