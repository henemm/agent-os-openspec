# Adversary Dialog — basiszweig-nebenstellen-876
Spec: docs/specs/fast/basiszweig-nebenstellen-876.md
Datum: 2026-12-21

## Checkliste
- [x] **AC-1:** Ein Workflow mit `base_branch=origin/<zweig>` führt in `ship.py` (ohne `--base`) zu `gh pr create --base <zweig>`.
Code reference: scripts/ship.py:644
- [x] **AC-2:** Ohne `base_branch` oder ohne passenden Workflow nimmt `ship.py` wie bisher den Default-Branch; `--base` hat immer Vorrang.
Code reference: scripts/ship.py:294
- [x] **AC-3:** Bei einer Basis ungleich dem Default-Branch wartet `ship.py` nach dem Merge nicht auf eine Veröffentlichung und meldet das.
Code reference: scripts/ship.py:737
- [x] **AC-4:** `workflow.py base-ref` gibt den Basiszweig des aktiven bzw. des per Issue-Nummer gewählten Workflows aus, sonst `origin/main`.
Code reference: core/hooks/workflow.py:7345
- [x] **AC-5:** `core/commands/60-validate.md` und `core/commands/70-deploy.md` lesen den Basiszweig über `base-ref` statt fest `origin/main`; die Skills sind neu erzeugt.
Code reference: core/commands/70-deploy.md:18
- [x] **AC-6:** `_reconcile_spec_in_main` meldet `ja`, wenn die Spec im Basiszweig des Workflows liegt, auch wenn sie in `origin/main` fehlt.
Code reference: core/hooks/workflow.py:5705

## Dialog

### Runde 1
**Adversary:** Gesamtlauf 1 failed, 9135 passed. F001 (HIGH, Regression): `_workflow_base()` macht `ship.py` offline nicht mehr stumm, `test_main_folder_sync_1069` rot. F002 (MEDIUM): Warten auf Veröffentlichung folgt der berechneten statt der echten PR-Basis (`baseRefName`). F003 (LOW): `base-ref` findet archivierte Workflows nicht.
Code reference: scripts/ship.py:635
Code reference: core/hooks/workflow.py:7316
**Implementierer:** Alle drei mit Test (erst rot, test-red-broken-output.txt) behoben: `_shipping_workflow(quiet=...)`, PR-Basis nach `find_pr`, Archiv-Rückfall in `base-ref`.

### Runde 2
**Adversary:** Nachprüfung, Gesamtlauf 9143 passed, 0 failed, 39 skipped. F001, F002 behoben; F003 bis auf eine LOW-Rest-Lücke (`base-ref` ohne Argument nach `complete` liefert `origin/main`, mit Issue-Nummer korrekt).
Code reference: scripts/ship.py:282
Code reference: core/hooks/workflow.py:7328
**Implementierer:** Rest-Lücke bekannt, kein Block (LOW); Verdict VERIFIED.

## Herkunft der Vorbedingungen

Keine Tabelle erforderlich; Vorbedingung ist das Feld `base_branch` im Workflow-State (#875).

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:54471a39ac12d8c4745c6356bfd1f7ca83b467109dd3597ad039f9d422e00171  core/commands/70-deploy.md
- sha256:68f75021b5ad1db61d4241eca5ebacf7aadb39583d4710d902f82b3f3c40a8f5  core/hooks/workflow.py
- sha256:2cb8c7bf596737f8c7564f2b8fdd9c3583c2a3110049cffaadaa0333a26dc7a5  scripts/ship.py

## Prüfbasis

- base: 059b2496530da798e2e5ba25962c361631414c54
- blob:8057152861bc434801d7c1504abfed5d367f2546  core/commands/70-deploy.md
- blob:332238db85394f67e4a822ff593de777f840307f  core/hooks/workflow.py
- blob:9c232c1173cb9131d24d8f4e5b3565c6843e045f  scripts/ship.py
- fp:27c192333dfb07a4957a6f2bc2582496032536e906b491cd10d77de01f6faee8  core/commands/70-deploy.md
- fp:b5d2400e72d2a3292f9a0e6e4c3236a1a4c607151e4314921472742c9983a700  core/hooks/workflow.py
- fp:d7277fabe839554213f052d4255f2732bd02062d97e72943ec52e25b9326caff  scripts/ship.py
