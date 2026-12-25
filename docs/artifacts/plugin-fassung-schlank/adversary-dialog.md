# Adversary Dialog — plugin-fassung-schlank
Spec: docs/specs/fast/plugin-fassung-schlank-1628.md
Datum: 2026-12-25 16:39

## Checkliste
- [x] **AC-1:** Given ein Commit von `main` / When `build_plugin_dist.py` ihn verarbeitet / Then enthält der Ergebnis-Baum keinen Pfad unter den fünf ausgeschlossenen Ordnern, aber jeden anderen Pfad des Quell-Baums byte-gleich (u. a. `.claude-plugin/plugin.json`, `hooks/hooks.json`, `core/`, `skills/`, `scripts/`, `docs/befehle/`), und der Gesamtumfang (`DIST_BYTES`) ist ≤ 20 MB.
- [x] **AC-2:** Given ein vorhandener `plugin-dist`-Kopf / When das Skript erneut läuft / Then ist der neue Commit dessen Nachfahre (Push ohne Zwang möglich); ohne vorhandenen Kopf entsteht ein Wurzel-Commit. Ist der Baum unverändert, entsteht kein neuer Commit (`DIST_SHA` = alter Kopf).
- [x] **AC-3:** Given der schlanke Baum entpackt in einen leeren Ordner / When jeder in `hooks/hooks.json` registrierte Hook mit `CLAUDE_PLUGIN_ROOT=<Ordner>` und leerem Ereignis gestartet wird / Then bricht keiner mit fehlender Datei oder fehlendem Modul ab; jede in `skills/*/SKILL.md` genannte Plugin-Datei (`docs/befehle/…`, `core/hooks/…`, `scripts/…`) existiert dort.
- [x] **AC-4:** Given `marketplace.json` / When Claude Code den Marktplatz liest / Then zeigt der Eintrag `agent-os-openspec` auf `github`/`henemm/agent-os-openspec`/`ref: plugin-dist`; `claude plugin validate` meldet keinen Fehler.
- [x] **AC-5:** Given `release.yml` / When eine Version veröffentlicht wurde / Then aktualisiert ein Schritt `plugin-dist` ohne `--force`; scheitert er, ist der Lauf rot (main und Tag bleiben, wie sie sind).
- [ ] **AC-6 (nachgelagert):** Die erste Fassung nach diesem PR liegt im Zwischenspeicher mit ≤ 20 MB, Sitzungsstart-Hooks laufen damit; `docs/artifacts` bleibt auf `main` und unter festen Commit-Adressen erreichbar. — NACHGELAGERT

## Dialog

### Runde 1
**Adversary:** Eigener Index (scripts/build_plugin_dist.py:47-52): HEAD und write-tree vor/nach realem Lauf identisch. Hooks aus hooks.json im entpackten Baum mit leerem Ereignis: kein Traceback. Plugin-relative Lesezugriffe auf docs/artifacts, specs, context, briefings, tests: keine gefunden (scripts/ship.py, sync_skills.py nutzen nur core/hooks). DIST_BYTES=4634629. claude plugin validate: bestanden (nur README-Hinweis). Tests: 13 passed (Spec), 60 passed (test_release_*).
**Implementierer:** n/a

### Runde 2
**Adversary:** release.yml: Schritt laeuft bei released=yes, legacy needed=true+success(), workflow_dispatch; bei main moved ist released leer, Schritt uebersprungen, kein falsches Rot. Quelle = Tag-Commit, Push ohne --force, fehlender Key/Tag/Skriptfehler (set -e) = rot. fetch-depth 0 liefert origin/plugin-dist; fehlt der Zweig, Wurzel-Commit. Kein Bruch gefunden.
**Implementierer:** n/a

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Bestaetigungen
Confirmation:
AC: AC-1
Code reference: scripts/build_plugin_dist.py:47
Evidence: Filter ueber eigenen Index, Test gruen, 4,6 MB.
Status: CONFIRMED

Confirmation:
AC: AC-2
Code reference: scripts/build_plugin_dist.py:68
Evidence: Eltern-Logik, gleicher Baum -> Elternteil.
Status: CONFIRMED

Confirmation:
AC: AC-3
Code reference: tests/test_plugin_dist_1628.py:102
Evidence: Hooks im entpackten Baum ohne Fehler, eigener Lauf bestaetigt.
Status: CONFIRMED

Confirmation:
AC: AC-4
Code reference: .claude-plugin/marketplace.json:17
Evidence: github/ref plugin-dist, validate bestanden.
Status: CONFIRMED

Confirmation:
AC: AC-5
Code reference: .github/workflows/release.yml:233
Evidence: Schritt ohne --force, set -euo pipefail.
Status: CONFIRMED

Code reference: docs/specs/fast/plugin-fassung-schlank-1628.md:1
Code reference: changes/1628-plugin-fassung-schlank.md:1

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:5917c5121270897b43ec377489e29525b4a44b5273f8c51c3aacf43e448b44e7  changes/1628-plugin-fassung-schlank.md
- sha256:0a37f5bccd897705cffe2d12b8f43610652bb5cde58f8f57ac1139f1653f65fa  docs/specs/fast/plugin-fassung-schlank-1628.md

## Prüfbasis

- base: 80e1637a266f2da6b0fbe0307735863ba8b95ade
- blob:e61fd5e5a9d5562972c2d1e467339f8c3fe03e19  changes/1628-plugin-fassung-schlank.md
- blob:1899bcda21aa67e80df06ab21b276e2738d5d4fe  docs/specs/fast/plugin-fassung-schlank-1628.md
- fp:edbf283eaa1b5decd189154adb2ec5fe4731409e21df1a1a4f8db26efc6152ae  changes/1628-plugin-fassung-schlank.md
- fp:9650383960385eec9d4810d7aee672c641705729dd9fa67fb85156a24bfbe0f0  docs/specs/fast/plugin-fassung-schlank-1628.md

## Geprüfte Dateien

- sha256:b32a63cbcada8673b656f0be6d4890bc3380f117c4db0607a31f6ec66acfddeb  .claude-plugin/marketplace.json
- sha256:c7b05a0a1de255fd11ec0e3c67687a1ff642ad8be4d65b60394155992ad765c0  .github/workflows/release.yml
- sha256:5917c5121270897b43ec377489e29525b4a44b5273f8c51c3aacf43e448b44e7  changes/1628-plugin-fassung-schlank.md
- sha256:cb5c880fb1764cd2229e9af631b1824fe4059280722ef9e2f3662e04d82ef2aa  docs/specs/fast/plugin-fassung-schlank-1628.md
- sha256:1dccb96437c88e896c94acecd090daa776ca539e8e1ad58113b3b70c9bb0f21a  scripts/build_plugin_dist.py
- sha256:2fc152b680c8feb6683300849d889cfd2d63f241392703935cb3ca206347a4b9  tests/test_plugin_dist_1628.py

## Prüfbasis

- base: 80e1637a266f2da6b0fbe0307735863ba8b95ade
- blob:9de5190ae2c3b866c1ce0ada4c36045c5b33a903  .claude-plugin/marketplace.json
- blob:b995b3188825a98af7828033efed81753672bac6  .github/workflows/release.yml
- blob:e61fd5e5a9d5562972c2d1e467339f8c3fe03e19  changes/1628-plugin-fassung-schlank.md
- blob:6f933a64dbcd115b463ed29ec489d8fb54769448  docs/specs/fast/plugin-fassung-schlank-1628.md
- blob:ca1edd2029548a0fa02f272585cdc1e14ad3777f  scripts/build_plugin_dist.py
- blob:518ee4b50b18d0c1f800214959f33636ee8a0e92  tests/test_plugin_dist_1628.py
- fp:f27f9560ff46dfb408e6250cad4631d175598f6b35a1a2ce25fab4f3839f4c1e  .claude-plugin/marketplace.json
- fp:8f457f63194fd9b9a691a4deae116233d7862106b687f452b7d71ecf2e2ba87f  .github/workflows/release.yml
- fp:edbf283eaa1b5decd189154adb2ec5fe4731409e21df1a1a4f8db26efc6152ae  changes/1628-plugin-fassung-schlank.md
- fp:63f4bfd6fd7d0ccd2ad7634fb5ae1c92a03f115e1ec8fe387ac21263a9f5a7fe  docs/specs/fast/plugin-fassung-schlank-1628.md
- fp:8920f6b58c70fc95c15c8f175acc767b912ff87285a589d4f5e02c88cdebe58e  scripts/build_plugin_dist.py
- fp:08c4fcd185477683cf6ef25b5f8369b444e64fe4fdc0af3286e8d25576d7e235  tests/test_plugin_dist_1628.py
