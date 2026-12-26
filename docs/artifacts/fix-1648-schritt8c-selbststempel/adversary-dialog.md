# Adversary Dialog — fix-1648-schritt8c-selbststempel
Spec: docs/specs/qa-gate-selbstregistrierung-1648.md
Datum: 2026-12-26 03:17

## Checkliste
- [x] **Input:** `qa_gate.py --run --checklist <gestempeltes, gültiges Protokoll>` — Beleg: 6 passed
- [x] **Output:** Verdict VERIFIED wie bisher; Protokoll ist danach als `adversary_dialog` registriert. — Beleg: 6 passed
- [x] **Side effects:** Eintrag in `test_artifacts` des aktiven Workflows. — Beleg: 6 passed
- [x] **AC-1:** Given ein gültiges, vom Prüfer gestempeltes Protokoll und ein aktiver Workflow ohne registriertes Artefakt / When `qa_gate --checklist <Protokoll>` läuft / Then enthält `test_artifacts` genau einen Eintrag `adversary_dialog` mit diesem Pfad. — Beleg: 6 passed
- [x] **AC-2:** Given das Protokoll ist bereits registriert / When `qa_gate --checklist` erneut läuft / Then bleibt es bei genau einem Eintrag. — Beleg: 6 passed
- [x] **AC-3:** Given ein ungültiges oder ungestempeltes Protokoll / When `qa_gate --checklist` läuft / Then bricht der Lauf wie bisher ab und registriert nichts. — Beleg: 6 passed
- [x] **AC-4:** Given Schritt 8c in `50-implement.md` und Step 6 des Prüfers / When man sie liest / Then verlangt die Hauptsitzung dort weder `add-artifact adversary_dialog` noch `stamp`, und der Prüfer stempelt selbst. — Beleg: 6 passed

## Dialog

### Runde 1
**Adversary:** Nachpruefung F001 (nur Folgecommit 46872f2a). `git ls-files | grep -c '\.pyc$'` = 0; Folgecommit: 31 files changed, 0 insertions, 0 deletions (nur Loeschungen), qa_gate.py unveraendert. pytest test_keine_pycache_im_index_980.py + test_qa_gate_selbstregistrierung.py: 6 passed. Alle 7 Punkte funktional bereits in Runde 1 des Erstprotokolls belegt (4/4 Selbstregistrierungstests gruen, Code reference core/hooks/qa_gate.py:1133 Registrierung nach bestandener Pruefung, Idempotenz qa_gate.py:1094). F002 (LOW) bewusst offen.
**Implementierer:** (nicht befragt)

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict

Confirmation:
  AC: F001-Nachpruefung
  Code reference: core/hooks/qa_gate.py:1082
  Evidence: 0 .pyc im Index, 6 Tests gruen
  Status: CONFIRMED

VERDICT: VERIFIED
F001 behoben. Code reference: core/hooks/qa_gate.py:1082 (unveraendert). F002 LOW offen.

## Geprüfte Dateien

- sha256:b7e523d316a0f2c39a76ef004c637937a3b1c715faa03dfbbfbc1a4d614104d4  core/hooks/qa_gate.py

## Prüfbasis

- base: b2e80b2d451eb33010b9eb49bb67b5651bcd286a
- blob:9017c3dd0f51de64994b54491ffa913e7e608dee  core/hooks/qa_gate.py
- fp:4c808254120f0735c5d01d7b9cc80f74c0b28903034f552ca6713da2ed8e8cb1  core/hooks/qa_gate.py
