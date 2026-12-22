# Adversary Dialog — fix-1465-spec-ruecksprung
Spec: docs/specs/fast/fix-1465-spec-ruecksprung.md
Datum: 2026-12-22 18:23

## Checkliste
- [x] **AC-1:** Given eine freigegebene Spec und ein Rücksprung auf phase3_spec, When nur bewegliche Teile der Spec (z. B. Testzuordnung) geändert wurden und `auto-approve` läuft, Then meldet es `AUTO_APPROVE=done`, der Workflow steht in phase4_approved und die PO-Freigabe wird nicht erneut verlangt.
- [x] **AC-2:** Given derselbe Rücksprung, When ein Akzeptanzkriterium, der Scope oder ein anderer eingefrorener Abschnitt geändert wurde, Then bleibt `auto-approve` bei `human` und `spec_approved` bleibt false (neue PO-Freigabe wie bisher).
- [x] **AC-3:** Given eine übernommene Freigabe, Then steht im Freigabe-Protokoll (`approvals`) ein Eintrag mit dem Grund „übernommen“ und der Hash des unveränderten Spec-Teils, und das alte PO-Briefing ist wieder registriert, sodass die Folgephasen nicht am Briefing-Gate scheitern.
- [x] **AC-4:** Given ein Workflow im Modus manual oder ein Rücksprung ohne vorherige Freigabe, When `auto-approve` läuft, Then gilt: ohne vorherige Freigabe unverändert wie heute; mit vorheriger Freigabe und unverändertem eingefrorenen Teil wird auch im Modus manual übernommen.

## Dialog

### Runde 1
**Adversary:** Angriff auf (a) geaenderten eingefrorenen Teil, (c) manual ohne carry, (e) Freeze unberuehrt, (f) Briefing-Gate. Eigene Laeufe (hermetisch, tmp): frozen geaendert in auto und manual -> human, spec_approved false (AC-2); frozen geaendert, dann zurueckgesetzt -> carry bleibt erhalten und uebernimmt korrekt (gewollt); manual ohne vorherige Freigabe -> human (AC-4). Code: _carry_spec_approval vergleicht carry.frozen_sha256 mit frozen_spec_sha256(aktuelle Spec), sonst None; frozen_spec_sha256 selbst nicht angefasst (Diff beruehrt nur 3 Stellen).
**Implementierer:** (nicht beteiligt)

### Runde 2
**Adversary:** Angriff auf (b) unveraenderte Spec, (d) mehrfacher Ruecksprung, carry-Reste, History, (f) Folgephase. Laeufe: Spec komplett unveraendert nach Ruecksprung -> human mit Grund Briefing-Gate (Test #647 AC-4 bleibt gruen; Spec-AC nicht verletzt, da AC-1 ausdruecklich geaenderte bewegliche Teile verlangt). Zweiter Ruecksprung nach uebernommener Freigabe + erneut bewegliche Aenderung, auto und manual -> done, `phase phase6_implement` ok (Briefing-Gate besteht); po_briefing_history enthaelt beide Backstep-Eintraege. approvals-Eintrag: reason 'Freigabe nach Rücksprung übernommen ...', evidence.frozen_sha256 = Hash (AC-3). Tieferer Ruecksprung phase3->phase2: carry faellt weg (spec_approved dann false -> else-Zweig in _remember_spec_approval); folgt aus Spec-Scope (Out: Ruecksprung ohne Freigabe), harmlos (nur neue Freigabe wie bisher).
**Implementierer:** (nicht beteiligt)

Finding F001 (LOW, edge_case)
  Code reference: core/hooks/workflow.py:4709
  Description: Ein zweiter, tieferer Ruecksprung (phase3 -> phase2) verwirft carry, weil spec_approved dann schon false ist. Konsequenz nur: neue PO-Freigabe wie bisher; kein Spec-Verstoss. Kein Blocker.

Confirmation: AC-1
  Code reference: core/hooks/workflow.py:7678
  Evidence: tests/test_freigabe_uebernahme_1465.py::test_ac1 gruen + eigene Laeufe; AUTO_APPROVE=done, phase4_approved.
Confirmation: AC-2
  Code reference: core/hooks/workflow.py:7690
  Evidence: Hash-Vergleich frozen; test_ac2 gruen, eigener manual-Lauf human.
Confirmation: AC-3
  Code reference: core/hooks/workflow.py:7697
  Evidence: approvals-Eintrag mit evidence.frozen_sha256, po_briefing wiederregistriert, Phasenwechsel phase6_implement ok.
Confirmation: AC-4
  Code reference: core/hooks/workflow.py:7725
  Evidence: manual nur mit carry (Zeile 7725), ohne carry human (test_ac4 + eigener Lauf).
Confirmation: Rueckspruenge
  Code reference: core/hooks/workflow.py:4700
  Evidence: _remember_spec_approval vor spec_approved=False, Bestandstests #647/#405/#487 (14+9) gruen.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: AMBIGUOUS

Gesamtlauf: 1 failed, 9458 passed, 43 skipped (docs/artifacts/fix-1465-spec-ruecksprung/test-run-output.txt). Der eine Fehlschlag tests/test_dirigent_ausfall_983.py::test_probelauf_cron_umgebung_genau_eine_nachricht schlaegt identisch auf dem Basisstand de64794d fehl (git archive, getestet), Test beruehrt weder workflow.py noch auto-approve (Umgebung). Alle vier ACs bewiesen; Regeln verbieten VERIFIED bei rotem Test, daher AMBIGUOUS mit Empfehlung: Vorfehler dokumentieren und freigeben.

## Geprüfte Dateien

- sha256:c760dd45b2389b3b44a8b954b3c1adfb7da8aaffef0c1d8fd6501160247eb2e5  core/hooks/workflow.py

## Prüfbasis

- base: de64794d314652b3514af8caf2316c7be0c07548
- blob:7e71074a6909760797de0b2de9ffbf767020e36c  core/hooks/workflow.py
- fp:716c5f0fc5d4bab202e5aedc9be16f8bf272af85e547b504793ebda5e64f3067  core/hooks/workflow.py
