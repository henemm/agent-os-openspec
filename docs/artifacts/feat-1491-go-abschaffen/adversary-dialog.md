# Adversary Dialog — feat-1491-go-abschaffen
Spec: docs/specs/fast/go-abschaffen-1491.md
Datum: 2026-12-23

## Checkliste
- [x] **AC-1:** manual + gueltiges Artefakt -> done (CONFIRMED)
- [x] **AC-2:** ungueltig/Stop-Lock -> human, phase6 nie "wartet auf PO" (CONFIRMED)
- [x] **AC-3:** Gate sperrt nie, Hook registriert, keine Aufrufer entfernter Funktionen (CONFIRMED)
- [x] **AC-4:** keine Aufforderung zu go in core/ und docs/bedienung.md (CONFIRMED nach Fix F001, Runde 3)

## Dialog

### Runde 1
**Adversary:** Diff gelesen (workflow.py, Gate, entscheidungen.js, Commands, Leitstand, bedienung.md). Die Pruefkette von auto-green ist bis auf die entfernte Modus-Zeile wortgleich. awaiting_human_approval kennt nur noch phase3. Das Gate ist nur noch allow(); hooks/hooks.json:81 registriert es weiter. grep nach den entfernten Funktionen: keine Aufrufer. phase_listener.py ohne Diff. sync_skills --check: synchron (19 geprueft).
**Implementierer:** keine Rueckmeldung

### Runde 2
**Adversary:** Real-Lauf: tests/test_go_abschaffen_1491.py startet auto-green als Subprozess gegen temporaeren Projekt-State (manual, none, auto -> done; missing/red/empty/stale/stop_lock -> human): 15 passed. Volllauf qa_gate --run: 9518 passed, 43 skipped, 1 failed (test_fetch_timeout_reste_911 ac1, einzeln 12 passed, Last-Flake, nicht aus dem Diff). Test-Diff: geloeschte Tests betreffen nur Lock/Marker/Batch-Fenster/Sperrmeldung (altes go-Verhalten), Gegenproben ergaenzt. Breiteres Suchmuster als der Grep-Test fand Reste (F001, F002).
**Implementierer:** offen

### Runde 3 (Nachpruefung F001/F002)

Confirmation:
  AC: AC-4 (F001 behoben)
  Code reference: core/commands/50-implement.md:119
  Evidence: Phasenende-Zeile lautet "Voraussetzung: VERIFIED" ohne `go`; grep auf `go` in 50-implement.md und skills/50-implement/SKILL.md leer. _GO_REQUEST (tests/test_go_abschaffen_1491.py:211) faengt die alte HEAD-Zeile 121 (per Skript geprueft), der Test schuetzt also. sync_skills.py --check: synchron.
  Status: CONFIRMED

Confirmation:
  AC: AC-2 (F002 behoben)
  Code reference: core/hooks/workflow.py:4856
  Evidence: Kommentar und BLOCKED-Meldung zu `ablauf` neutral formuliert; diff zeigt nur Text, kein Verhaltenswechsel (Bedingung key == "ablauf" unveraendert).
  Status: CONFIRMED

Tests: tests/test_go_abschaffen_1491.py + tests/test_auto_green_471.py: 44 passed, 0 failed (-n 4, venv).

## Findings

Finding:
  ID: F001
  Severity: MEDIUM
  Category: spec_violation
  Code reference: core/commands/50-implement.md:119
  Description: Phasenende nennt als Voraussetzung fuer chain 60-validate weiterhin "VERIFIED und go" (gleich in skills/50-implement/SKILL.md:135).
  Spec requirement: AC-4 — keine Vorlage fordert mehr go
  Conflict: Eine Sitzung liest go als offene Voraussetzung; die Regex in tests/test_go_abschaffen_1491.py:210 erfasst die Formulierung nicht. cmd_chain wertet go nicht aus, der Text ist veraltet.
  Remediation: Voraussetzung auf "VERIFIED" kuerzen, Skill per sync neu erzeugen, Regex erweitern.

Finding:
  ID: F002
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/workflow.py:4944
  Description: set-field-Fehlermeldung nennt "die go-Pruefung (#1158)", die es nicht mehr gibt (Kommentar Z. 4856 ebenso).
  Spec requirement: AC-4 — keine Ausgabe nennt go
  Conflict: Keine Aufforderung, aber irrefuehrender Ausgabetext.
  Remediation: Text anpassen.

## Confirmations
Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:9297
  Evidence: Modus-Zeile entfernt; Subprozess-Lauf mit manual/none/auto ergibt AUTO_GREEN=done.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:1797
  Evidence: awaiting_human_approval nur phase3; Pruefkette wortgleich, stale/red/empty/missing/stop_lock ergeben human.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/post_implementation_gate.py:26
  Evidence: main() = allow(); Registrierung hooks/hooks.json:81 bleibt; keine Aufrufer entfernter Funktionen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4 (entscheidungen.js)
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:67
  Evidence: go-Zeile entfernt; approved/override unveraendert; phase_listener ohne Diff.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED** (Nachpruefung: F001 und F002 behoben, 44 Tests gruen, Skills synchron)

## Geprüfte Dateien

- sha256:a718633bd4d094deb36973f4ba6be999156ed2236e205c9108b313c4634ce3b1  core/commands/50-implement.md
- sha256:4591250978f9112f48dcf2894b89a97054c2f319c236036af3f65939c26508ec  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:347a2f79395a7f04dd50832f35b774b61beae481996fda5652472e53b7938648  core/hooks/post_implementation_gate.py
- sha256:a8ec70f2a0a4505b60eb30c27fc807c757539de3cd3c55814f4c55c1e2d0361e  core/hooks/workflow.py

## Prüfbasis

- base: 8ad897044f0723dd57b366f268bfca9d625d098d
- blob:e54eb1a45734b192b1da9076c6f62a5e1b251893  core/commands/50-implement.md
- blob:17f3f3341e93dcb32836eb980982a41e61729bf2  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:b74cd5616c5a236e80361702c593e1b6d8517215  core/hooks/post_implementation_gate.py
- blob:fc44241741123b35caeb17238f85d934dd418e6b  core/hooks/workflow.py
- fp:4efd9ffe6f14254998af78506bd98cba485a088603a2463c3f86b71348160f3e  core/commands/50-implement.md
- fp:035fd257ff5ee5cdb340efb07ea76416e1fe86ec66588c769c02dd614f813273  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:ea213f193900f7ad214c449598e6af04d377360506761017a78b661ead20f4be  core/hooks/post_implementation_gate.py
- fp:2a08e1c63153a2859e94928949d2affe433cc9bd2020744d2a47dc3137844a0d  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:6486d144e158d0498b4d516ec3e0559d0c54a27581a11fe25738f6e331948d02  core/commands/50-implement.md
- sha256:4591250978f9112f48dcf2894b89a97054c2f319c236036af3f65939c26508ec  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:347a2f79395a7f04dd50832f35b774b61beae481996fda5652472e53b7938648  core/hooks/post_implementation_gate.py
- sha256:d191e3dac6cd289f5b86493af0fdf88b864252d45a6a1f1f63f0a2e0eb6b9165  core/hooks/workflow.py

## Prüfbasis

- base: 8ad897044f0723dd57b366f268bfca9d625d098d
- blob:e971f6951b38c14d5dab9c48ea69487b99b30f16  core/commands/50-implement.md
- blob:17f3f3341e93dcb32836eb980982a41e61729bf2  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:b74cd5616c5a236e80361702c593e1b6d8517215  core/hooks/post_implementation_gate.py
- blob:3da233b74d1951f120fb606d28396d0e683c2108  core/hooks/workflow.py
- fp:2626150aa3de7cc48d725c7d947bba97d538657450aa031358a22993970a3e2f  core/commands/50-implement.md
- fp:035fd257ff5ee5cdb340efb07ea76416e1fe86ec66588c769c02dd614f813273  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:ea213f193900f7ad214c449598e6af04d377360506761017a78b661ead20f4be  core/hooks/post_implementation_gate.py
- fp:9fa41c885b37c653ffaf1c53c9feb4993a17fb1e5f480dacd5c9add1ee3d3def  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:6486d144e158d0498b4d516ec3e0559d0c54a27581a11fe25738f6e331948d02  core/commands/50-implement.md
- sha256:4591250978f9112f48dcf2894b89a97054c2f319c236036af3f65939c26508ec  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:347a2f79395a7f04dd50832f35b774b61beae481996fda5652472e53b7938648  core/hooks/post_implementation_gate.py
- sha256:d191e3dac6cd289f5b86493af0fdf88b864252d45a6a1f1f63f0a2e0eb6b9165  core/hooks/workflow.py

## Prüfbasis

- base: 8ad897044f0723dd57b366f268bfca9d625d098d
- blob:e971f6951b38c14d5dab9c48ea69487b99b30f16  core/commands/50-implement.md
- blob:17f3f3341e93dcb32836eb980982a41e61729bf2  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:b74cd5616c5a236e80361702c593e1b6d8517215  core/hooks/post_implementation_gate.py
- blob:3da233b74d1951f120fb606d28396d0e683c2108  core/hooks/workflow.py
- fp:2626150aa3de7cc48d725c7d947bba97d538657450aa031358a22993970a3e2f  core/commands/50-implement.md
- fp:035fd257ff5ee5cdb340efb07ea76416e1fe86ec66588c769c02dd614f813273  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:ea213f193900f7ad214c449598e6af04d377360506761017a78b661ead20f4be  core/hooks/post_implementation_gate.py
- fp:9fa41c885b37c653ffaf1c53c9feb4993a17fb1e5f480dacd5c9add1ee3d3def  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:6486d144e158d0498b4d516ec3e0559d0c54a27581a11fe25738f6e331948d02  core/commands/50-implement.md
- sha256:4591250978f9112f48dcf2894b89a97054c2f319c236036af3f65939c26508ec  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:347a2f79395a7f04dd50832f35b774b61beae481996fda5652472e53b7938648  core/hooks/post_implementation_gate.py
- sha256:d191e3dac6cd289f5b86493af0fdf88b864252d45a6a1f1f63f0a2e0eb6b9165  core/hooks/workflow.py

## Prüfbasis

- base: 8ad897044f0723dd57b366f268bfca9d625d098d
- blob:e971f6951b38c14d5dab9c48ea69487b99b30f16  core/commands/50-implement.md
- blob:17f3f3341e93dcb32836eb980982a41e61729bf2  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:b74cd5616c5a236e80361702c593e1b6d8517215  core/hooks/post_implementation_gate.py
- blob:3da233b74d1951f120fb606d28396d0e683c2108  core/hooks/workflow.py
- fp:2626150aa3de7cc48d725c7d947bba97d538657450aa031358a22993970a3e2f  core/commands/50-implement.md
- fp:035fd257ff5ee5cdb340efb07ea76416e1fe86ec66588c769c02dd614f813273  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:ea213f193900f7ad214c449598e6af04d377360506761017a78b661ead20f4be  core/hooks/post_implementation_gate.py
- fp:9fa41c885b37c653ffaf1c53c9feb4993a17fb1e5f480dacd5c9add1ee3d3def  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:6486d144e158d0498b4d516ec3e0559d0c54a27581a11fe25738f6e331948d02  core/commands/50-implement.md
- sha256:4591250978f9112f48dcf2894b89a97054c2f319c236036af3f65939c26508ec  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:347a2f79395a7f04dd50832f35b774b61beae481996fda5652472e53b7938648  core/hooks/post_implementation_gate.py
- sha256:d191e3dac6cd289f5b86493af0fdf88b864252d45a6a1f1f63f0a2e0eb6b9165  core/hooks/workflow.py

## Prüfbasis

- base: 8ad897044f0723dd57b366f268bfca9d625d098d
- blob:e971f6951b38c14d5dab9c48ea69487b99b30f16  core/commands/50-implement.md
- blob:17f3f3341e93dcb32836eb980982a41e61729bf2  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:b74cd5616c5a236e80361702c593e1b6d8517215  core/hooks/post_implementation_gate.py
- blob:3da233b74d1951f120fb606d28396d0e683c2108  core/hooks/workflow.py
- fp:2626150aa3de7cc48d725c7d947bba97d538657450aa031358a22993970a3e2f  core/commands/50-implement.md
- fp:035fd257ff5ee5cdb340efb07ea76416e1fe86ec66588c769c02dd614f813273  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:ea213f193900f7ad214c449598e6af04d377360506761017a78b661ead20f4be  core/hooks/post_implementation_gate.py
- fp:9fa41c885b37c653ffaf1c53c9feb4993a17fb1e5f480dacd5c9add1ee3d3def  core/hooks/workflow.py
