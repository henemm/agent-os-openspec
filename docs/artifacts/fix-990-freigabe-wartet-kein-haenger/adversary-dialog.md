# Adversary Dialog — fix-990-freigabe-wartet-kein-haenger
Spec: docs/specs/fast/fix-990-freigabe-wartet-kein-haenger.md
Datum: 2026-12-16 10:48

## Checkliste
- [x] **AC-1:** Given eine ruhende Sitzung mit `state=du` und `next=approved` in `phase3_spec` seit über 40 Minuten / When der Dirigent plant / Then meldet er sie nur als `melden_wartet`, ohne `melden_haenger`, `melden_steht` oder `anstossen`.
- [x] **AC-2:** Given dieselbe Sitzung mit der Schreibweise `next="Du: Freigabe der Spec (...)"` und Status `done` / When der Dirigent plant / Then meldet er sie ebenfalls nur als `melden_wartet`.
- [x] **AC-3:** Given eine ruhende Sitzung mit `state=du` und einem `/`-Befehl als `next` seit über 5 Minuten / When der Dirigent plant / Then stößt er sie wie bisher an (`anstossen`).
- [x] **AC-4:** Given eine arbeitende Sitzung mit `state=du` und `next=approved` / When der Dirigent ihren Zustand bestimmt / Then gilt sie als `arbeitet` und nicht als wartend auf den PO.
- [x] **AC-5:** Given eine ruhende Sitzung ohne Token `state` oder mit `state=läuft` über der Zeitschwelle / When der Dirigent plant / Then meldet er sie wie bisher als stehend beziehungsweise Hänger.

## Dialog

### Runde 1
**Adversary:** Beweis je AC durch eigene Probe `parse_agents` -> `_ist` -> `plan`; schlagen die Tests bei kaputtem Code an; liefert der echte Token-Erzeuger diese Werte; Gesamtlauf.
**Implementierer (Belege):**
- AC-1/AC-2: nach 1 bis 1000 Minuten nur `melden_wartet`. AC-3: nach 4 Minuten nichts, nach 6 `anstossen`. AC-4: `working`, `unknown`, ohne Status -> `arbeitet`. AC-5: `state` fehlt/`läuft`/anderer Wert -> nach 25 Minuten `melden_steht`, nach 41 `melden_haenger`. `blocked` unverändert.
- Mutationsproben (Kopie im Scratchpad): jede entfernte Bedingung lässt den passenden AC-Test fallen.
- `herdr_bridge.build_report`: Spec liegt vor -> `du`/`approved`; `waiting_on` -> `läuft`; Slash-Schritte bleiben anstoßbar.
- Gesamtlauf: 8 failed, 6051 passed, 7 skipped. Befunde F001 (CRITICAL) und F002 (HIGH). Ergebnis Runde 1: BROKEN.

### Runde 2
**Adversary:** Sind F001 und F002 behoben, ohne dass der gekürzte Text etwas Falsches sagt? Ist der Gesamtlauf grün?
**Implementierer (Belege):**
- F001 behoben: `core/commands/dirigent.md` hat 4898 Byte (Budget 4900); Skill neu erzeugt.
- F002 behoben: die drei Aliase in `.claude/commands/` stehen auf 4.48.88.
- Gekürzter Text gegen den Code geprüft: Anstoß nur bei ruhender Sitzung ohne `wartet` (`blocked` ist damit ausgeschlossen), Hänger 5 Minuten nach dem Anstoß; arbeitend/Hintergrundlauf Hänger ab 180 Minuten; ruhend + `du` + `next` ohne `/` nur `melden_wartet`. Sachlich richtig.
- Gesamtlauf `pytest -n 4 tests core/hooks`: 6059 passed, 7 skipped, 0 failed (Exit 0). Produktivcode gegenüber Runde 1 unverändert.

## Findings

Finding:
  ID: F001
  Severity: CRITICAL
  Category: regression
  Code reference: core/commands/dirigent.md:27
  Description: In Runde 1 lag die Datei mit 5038 Byte über dem Budget 4900. Jetzt 4898 Byte.
  Spec requirement: Definition of Done, Regressionslauf grün
  Conflict: Behoben.
  Remediation: Erledigt (Text gekürzt, Skill neu erzeugt).

Finding:
  ID: F002
  Severity: HIGH
  Category: regression
  Code reference: .claude/commands/70-deploy.md:75
  Description: In Runde 1 standen drei Aliase noch auf 4.48.87. Jetzt 4.48.88.
  Spec requirement: Definition of Done, Regressionslauf grün
  Conflict: Behoben.
  Remediation: Erledigt (Aliase neu erzeugt).

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent.py:123
  Description: Eine ruhende Sitzung mit `state=du`/`approved` und hängendem Hintergrundlauf gilt als wartend und wird nie Hänger.
  Spec requirement: AC-1, Bekannte Grenze
  Conflict: Kein Spec-Verstoß, die Spec wertet jede ruhende Sitzung so; offen als bekannte Grenze.
  Remediation: Keine nötig.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:119
  Evidence: `wartet_auf_po` -> `wartet_auf_dich`, `_sitzung_aktion` gibt nur `melden_wartet`.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent.py:123
  Evidence: `done` liegt in `STEHEND_STATUS`; lange Schreibweise beginnt nicht mit `/`.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:124
  Evidence: `/`-Befehl ausgenommen, `_anstoss_aktion` greift unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:437
  Evidence: `working` ist nicht stehend -> `arbeitet`.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/lage_uebersicht.py:217
  Evidence: Fehlendes Token wird `""`; nur exakt `du` zählt.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 6059 passed, 0 failed, 7 übersprungen
Edge cases: geprüft, kein Spec-Verstoß
Regressions: keine offen (F001, F002 behoben)
Checklist: 5/5 points proven

## Nachtrag 2026-12-16 (/60-validate, kein neuer Adversary-Lauf)

Seit dem Verdict hat sich an den gebundenen Dateien nur die Versionszeile in `.claude/commands/70-deploy.md` geändert
(4.48.88 -> 4.48.90, Versions-Bump der Auslieferung; per Blob-Vergleich belegt). Gesamtlauf am Stand 18190607:
6074 passed, 7 skipped, 0 failed. Danach neu gestempelt.
Zweiter Nachtrag: `main` hat #967 (4.48.90) ausgeliefert. Konfliktfrei zusammengeführt (Konflikt nur im CHANGELOG),
Version auf 4.48.91. Gesamtlauf am zusammengeführten Stand: 6084 passed, 7 skipped, 0 failed.

## Geprüfte Dateien

- sha256:86c6f2e4dd59133754aba9185cfaeb48ed9b8508f894d86daf73460f59509ba0  .claude/commands/70-deploy.md
- sha256:483d5711ef1f5976fa926322c4368ccf60ba8024413c167ee207c0c7c024feb7  core/commands/dirigent.md
- sha256:6b24ea63bf10549be850a59858870ce482ef47185170b1c85d38e49af7bf55e9  core/hooks/dirigent.py
- sha256:0f9cbafb555670293f54dd0c5f368f1b445e9a0a25f6dd629578f4f2d7e44053  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 2d7868369d2fb63bef0a465e41821f6f93684c4a
- blob:f1afb2c1caa5f1b287a8f22e26c19e9a7edf6ede  .claude/commands/70-deploy.md
- blob:86ca94d2f01fd216a43ccc82eb0e685ecf10189e  core/commands/dirigent.md
- blob:cc2a1127a8c3de814678d2f5578363830874f72b  core/hooks/dirigent.py
- blob:81723702f39958f7a8ceb82534194683f49cac9d  core/hooks/lage_uebersicht.py
- fp:ec59db49c2d976751f908e8fe10bf5b05689e269d0cd2928914fd5ba4f7b4efd  .claude/commands/70-deploy.md
- fp:11cb76ca6f95af25fbc30853d6e8d692a89fa55d236593c6b20903b133291cb0  core/commands/dirigent.md
- fp:f7ff2381bbec1045dbea92cb8879509cc752978b8bbf4dcda1414da854a91ff6  core/hooks/dirigent.py
- fp:02197e96bf2eaf7c96c8f853e91051edc0d09cba30358eea506804539252dcba  core/hooks/lage_uebersicht.py
