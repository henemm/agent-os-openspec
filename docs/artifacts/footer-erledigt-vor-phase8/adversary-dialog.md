# Adversary Dialog — footer-erledigt-vor-phase8
Spec: docs/specs/fast/footer-erledigt-vor-phase8.md
Datum: 2026-12-15 20:31

## Checkliste
- [~] **AC-1:** Given ein aktiver Workflow steht in einer Phase vor `phase8_complete` (z. B. 3, 6 oder 7) / When die letzte Antwort eine Zeile „✅ Erledigt …“ enthält / Then blockiert `footer_gate.py` (Exit 2) und nennt die Zeile aus `end_state` (FOOTER-Zeile von `endstate`).
- [x] **AC-2:** Given der Workflow steht in `phase8_complete`, ist archiviert oder es gibt keinen aktiven Workflow / When die Antwort „✅ Erledigt …“ enthält / Then bleibt der Hook still (Exit 0).
- [x] **AC-3:** Given dieselbe Antwort-Runde wurde schon einmal beanstandet / When der Hook erneut läuft (gleiche Turn-Kennung oder Zeitfenster ohne `prompt_id`) / Then Exit 0, gleicher Schleifenschutz wie bei „❗ Du“.
- [x] **AC-4:** Given kaputter State, fehlender Workflow oder unlesbare Eingabe / When eine „✅ Erledigt“-Zeile vorkommt / Then Exit 0 (fail-open, wie bei „❗ Du“).
- [x] **AC-5:** Given die Übergabe-Anweisungen der Phasen-Skills (`core/commands/*.md`) / When der Schritt `handoff` greift / Then steht dort ausdrücklich, dass die ⏳-Zeile aus `endstate` gilt und nie „✅ Erledigt“ vor Phase 8.

## Dialog

### Runde 1
**Adversary:** Tests: 40 passed (test_footer_gate_948 + _234), 0 failed. Probe per Subprozess: ✅ in Phase 3/6 blockt (Exit 2, nennt end_state-Zeile); Phase 8, archiviert (mit und ohne active_workflow), ohne Workflow: Exit 0; "> ✅", "- ✅", "**✅**", Mitte der Zeile, "✅ erledigt": Exit 0.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/footer_gate.py:273
  Evidence: _check_done_line blockt in Phase != phase8_complete mit end_state-Zeile (Probe Phase 3/6 Exit 2). Aber siehe F001.
  Status: CONFIRMED (eingeschraenkt)

Confirmation:
  AC: AC-2
  Code reference: core/hooks/footer_gate.py:209
  Evidence: _done_line_hint gibt None bei phase8_complete; Archiv/kein Workflow -> _active_name None bzw. State nicht lesbar -> Exit 0 (Probe).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/footer_gate.py:226
  Evidence: gemeinsamer _already_blocked (stop_hook_active, turn_id, Zeitfenster) fuer Du und Done; Test 948 deckt zweiten Lauf.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/footer_gate.py:196
  Evidence: _workflow_data faengt alle Fehler/UnsafeStateError -> None -> Exit 0; Hauptpfad Zeile 289-309 faengt unlesbare Eingabe.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/commands/50-implement.md:119
  Evidence: alle sechs Dateien (00,10,20,30,40,50) tragen im Diff "Zeile aus `workflow.py endstate`, nie ✅ Erledigt".
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: MEDIUM
  Category: spec_violation
  Code reference: core/hooks/footer_gate.py:261
  Description: _check_du_line ruft sys.exit(0), sobald der erwartete Befehl in der ❗Du-Zeile steht. main() erreicht DONE_LINE_RE (Zeile 307) dann nie.
  Spec requirement: AC-1 — jede Antwort mit "✅ Erledigt"-Zeile vor Phase 8 blockt.
  Conflict: Antwort "❗ Du: /50-implement #1\n✅ Erledigt: x" in phase6 -> Exit 0 (reproduziert), obwohl ✅ vor Phase 8 steht.
  Remediation: in _check_du_line return statt sys.exit(0) nutzen und danach ✅ pruefen (Exit 0 nur am Ende von main).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/footer_gate.py:33
  Description: Regex wertet Codebloecke nicht aus (Zeile "✅ Erledigt" im ```-Block blockt, Exit 2), erkennt aber "✅️" (mit VS16) nicht (Exit 0). Zitat/Bullet/Fettdruck werden nicht erfasst.
  Spec requirement: AC-1/AC-4 — fail-open bevorzugt
  Conflict: Codeblock-Fall ist ein Fehlalarm (einmalig, Schleifenschutz begrenzt auf 1 Block); VS16-Variante umgeht das Gate.
  Remediation: optional `\s*✅\ufe0f?\s*Erledigt`; Codebloecke ignorieren.

### Runde 2
**Adversary:** Zusammenspiel Du + Done: falsches Du plus ✅ blockt nur wegen Du (Exit 2, Du-Meldung wortgleich "Fußzeile nennt ... korrekt ist ..."); ✅ wird dann durch Schleifenschutz in derselben Runde nicht zusaetzlich beanstandet, korrigierte Antwort mit Done wird im Zeitfenster/gleicher prompt_id nicht erneut geblockt (Schleifenschutz hoechstens 1 Block) - akzeptabel. "❗ Du"-Pruefung selbst: Code-Diff bewegt Logik nur in _check_du_line, Meldungstext unveraendert (Test 234 gruen). Phasennamen: end_state(data) wird nur mit data aufgerufen (kein archived-Flag), final nur bei phase8_complete; archivierte Datei in _archive wird von read_state_json nicht gefunden -> None -> Exit 0.
**Implementierer:** n/a

### Runde 3 (Runde 2 nach Fix)
**Adversary:** Probe per Subprozess (nicht nur Tests): phase6 mit `❗ Du: /50-implement #1` + `✅ Erledigt: x` -> Exit 2 (F001 behoben); gleiche Probe mit VS16 `✅\ufe0f` -> Exit 2 (F002 behoben); falsche Du-Zeile `/60-validate` -> Exit 2, Text wortgleich "Fußzeile nennt `/60-validate`, korrekt ist `/50-implement`"; phase8_complete, archivierter Workflow, kein Workflow, nur korrekte Du-Zeile -> Exit 0. Schleifenschutz: zweiter Lauf gleicher prompt_id -> Exit 0; ohne prompt_id zwei Folgelaeufe und Lauf mit geaendertem Text -> je Exit 0 (Zeitfenster), keine Endlosschleife. main(): Du-Pruefung kehrt bei korrekter Zeile zurueck, danach Done-Pruefung, sonst Exit 0; Fail-open-Wrapper unveraendert. Tests 42 passed.
**Implementierer:** n/a

Confirmation:
  AC: AC-1
  Code reference: core/hooks/footer_gate.py:255
  Evidence: _check_du_line kehrt bei korrekter Zeile zurueck; main() (Zeile 308) prueft danach DONE_LINE_RE; Probe Exit 2.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/footer_gate.py:274
  Evidence: _check_done_line: ohne Workflow/Hint/bei Schleifenschutz Exit 0; Phase 8, archiviert, kein Workflow geprobt Exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/commands/50-implement.md:119
  Evidence: Handoff-Anweisung nennt ⏳-Zeile aus workflow.py endstate, nie ✅ Erledigt.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED (F001/F002 behoben, per Probe bestaetigt; 42 Tests gruen)

## Geprüfte Dateien

- sha256:22544cc6900562eefe549ba3624eb4bd2510e34c8fb7080587ac85d9153fe7d1  core/commands/50-implement.md
- sha256:167c638bf613604fafe31c985f7012ff6d3de9f914a09d2fdd43ca6d13a86c5d  core/hooks/footer_gate.py

## Prüfbasis

- base: 2043bde3e76c66e68414face4205f0fd8c122771
- blob:4c5ad8f9f7aa7e9b0eda2b68f088157e96210e92  core/commands/50-implement.md
- blob:f7f0f25175573c54ebf47b7456e3191c8bcbaf8c  core/hooks/footer_gate.py
- fp:6ba3b9d4eb1727864d80f92c8bd91a154e0ccb61b78051aaff931a3d176532e8  core/commands/50-implement.md
- fp:ca418843ef50a781c815d9058496258545212fa3615512dd8db1c55d9b64a51f  core/hooks/footer_gate.py
