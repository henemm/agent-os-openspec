# Adversary Dialog — fix-1205-po-warten-melden
Spec: docs/specs/fast/fix-1205-po-warten-melden.md
Datum: 2026-12-18 13:36

## Checkliste
- [x] **AC-1:** Steht der aktive Workflow auf einer Freigabe-Wartestelle (Endzustand `you`, z. B. phase3_spec ohne Auto-Freigabe mit Wort `approved`), meldet der Stop-Hook `blocked` mit dem Kurzgrund aus dem Workflow, auch wenn die letzte Antwort keine „❗ Du:“-Zeile enthält.
- [x] **AC-2:** Der Meldetext aus dem Workflow-Zustand ist wie bisher auf höchstens 100 Zeichen gekürzt, ohne Steuerzeichen und ohne Backticks oder Fettdruck.
- [x] **AC-3:** Steht der Workflow auf `waiting` oder `done` (Claude arbeitet selbst, oder fertig), meldet der Hook nichts aus dem Workflow; trägt die Antwort dann eine „❗ Du:“-Zeile, greift der Rückfall auf den Antworttext wie bisher (#1176 unverändert).
- [x] **AC-4:** Gibt es keinen aktiven Workflow oder wirft das Lesen des Zustands eine Ausnahme, bleibt der Hook still beim Rückfall und endet mit Exit 0 ohne Ausgabe.
- [x] **AC-5:** Sobald der PO antwortet (UserPromptSubmit) oder die Sitzung endet bzw. `/clear` kommt (SessionEnd), räumt der Hook den Eintrag wie bisher (`state=clear`); das gilt auch für eine aus dem Workflow gemeldete Wartestelle.
- [x] **AC-6:** Messreihe mit Attrappe-`hc` und mindestens 20 gemischten Wartestellen (Freigaben mit und ohne Fußzeile, freie Fragen mit Fußzeile): jede erscheint als `blocked`, jede Antwort des PO räumt sie wieder; das Protokoll liegt als Testausgabe vor. Der Mitschnitt aus der echten neuen Herdr-App (`hc ls`, auch für den Frage-Dialog) folgt nach der Veröffentlichung auf einem eigenen Rechner; #1205 bleibt bis dahin offen.

## Dialog

### Runde 1
**Adversary:** Beweisführung je AC. Testlauf: 78 passed (test_herdr_needs_you_1205 + _1176, -n 4).
Confirmation: AC: AC-1
Code reference: core/hooks/herdr_needs_you.py:244
Evidence: handle nutzt workflow_wartet() vor kurztext; Test test_ac1_stop_without_footer_reports_workflow_wait
Status: CONFIRMED
Confirmation: AC: AC-2
Code reference: core/hooks/herdr_needs_you.py:89
Evidence: _bereinigt (ANSI, Backticks, **, Steuerzeichen, Kuerzung auf MAX_TEXT) wird von kurztext und workflow_wartet geteilt
Status: CONFIRMED
Confirmation: AC: AC-3
Code reference: core/hooks/herdr_needs_you.py:109
Evidence: nur kind==you liefert Text, sonst None und Rueckfall auf kurztext; real geprueft: phase3..7 = waiting, phase8 = done
Status: CONFIRMED
Confirmation: AC: AC-4
Code reference: core/hooks/herdr_needs_you.py:114
Evidence: except (Exception, SystemExit) -> None; kein Workflow -> None; Test test_ac4_main_exit0_silent_on_exception
Status: CONFIRMED
Confirmation: AC: AC-5
Code reference: core/hooks/herdr_needs_you.py:247
Evidence: Prompt/SessionEnd-Pfad in handle unveraendert, Tests test_ac5_* gruen
Status: CONFIRMED
Confirmation: AC: AC-6
Code reference: core/hooks/herdr_needs_you.py:244
Evidence: test_ac6_messreihe_attrappe_hc (Attrappe-hc, gemischte Wartestellen) gruen; echter App-Mitschnitt laut Spec ausdruecklich offen (#1205 bleibt offen)
Status: CONFIRMED

**Implementierer:** n/a (Einzeldurchgang).

### Runde 2
**Adversary:** Gegenangriff.
- SystemExit/Exception in end_state/read_active: abgefangen (Zeile 114), kein Absturz. KeyboardInterrupt bewusst nicht gefangen, ok.
- end_state liefert Nicht-dict oder line ohne Du-Praefix: None (Tests test_wartet_none_on_odd_state).
- Kuerzung: Zeile wird nach dem Praefix bereinigt, Laenge <= 100 inkl. Ellipse.
- data.setdefault("name") wirkt nur auf Kopie (dict(data)), keine Mutation des Zustands. Kein Schreibzugriff, kein Netz.
- Phase "phase0_idea" meldet real `you` ('Welche Aufgabe soll ich angehen?'). Das ist konform mit Spec (Art you = PO am Zug, Ableitung wie `workflow.py endstate`); phase6 meldet in meinen Proben waiting, nicht you. Ein you in phase6 kann nur aus end_state selbst kommen (z. B. Fehlerzustand) und ist dann gewollt, weil der Hook die Ableitung unveraendert uebernimmt.
- Aenderung an tests/test_herdr_needs_you_1176.py: nur Fixture-Stub von workflow.read_active_workflow_fast -> None; schwaecht keine Assertion, noetig damit der reale aktive Workflow die Altfaelle nicht beeinflusst. Alle 1176-Tests gruen.
- Restrisiko (LOW, kein Befund): Wartestellen ohne Workflow bleiben vom Antworttext abhaengig; in der Spec als Alternative dokumentiert.
Keine Befunde.

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`); keine Tabelle angehaengt. Das neue Lesen des Workflow-Zustands schreibt kein Feld.

## Verdict
VERDICT: VERIFIED
Tests: 78 passed, 0 failed, 0 uebersprungen; Checklist 6/6.

## Geprüfte Dateien

- sha256:95aa287e9ebcfffe66bd77a8741cdddab718afd19bb7f6f57b6550712647fa2d  core/hooks/herdr_needs_you.py

## Prüfbasis

- base: 36c2cb23d5d65819d7c0bb329861ab04aec8f4d7
- blob:999ac654c6c71d230b0a72618c67d3531c959c41  core/hooks/herdr_needs_you.py
- fp:bcdd5794809efc86832a0d6854cb873f416923cc8355b07c3c948db2ec289270  core/hooks/herdr_needs_you.py

## Geprüfte Dateien

- sha256:95aa287e9ebcfffe66bd77a8741cdddab718afd19bb7f6f57b6550712647fa2d  core/hooks/herdr_needs_you.py

## Prüfbasis

- base: 36c2cb23d5d65819d7c0bb329861ab04aec8f4d7
- blob:999ac654c6c71d230b0a72618c67d3531c959c41  core/hooks/herdr_needs_you.py
- fp:bcdd5794809efc86832a0d6854cb873f416923cc8355b07c3c948db2ec289270  core/hooks/herdr_needs_you.py
