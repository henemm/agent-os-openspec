# Adversary Dialog — fix-600-teilschritt-nicht-fertig
Spec: docs/specs/fast/fix-600-teilschritt-nicht-fertig.md
Datum: 2026-12-15 16:17

## Checkliste
- [x] **AC-1:** `end_state` mit `partial="2 Unter-Issues offen"` liefert in Phase 8 die Zeile „✅ Erledigt: Teilschritt von #N fertig, das Issue bleibt offen (2 Unter-Issues offen) …" statt „#N ist fertig"; mit Auslieferung bzw. Deploy bleibt „ausgeliefert"/„deployt" erhalten.
- [x] **AC-2:** Ohne `partial` (None oder fehlend) ist die Ausgabe in allen Zuständen unverändert; abgebrochen und „ohne Code-Änderung" bleiben unberührt.
- [x] **AC-3:** `next_suggestion.partial_note(raw)` liefert den Text nur, wenn das eigene Issue OPEN ist und `sub_issues_summary` mehr `total` als `completed` ausweist; sonst None (auch bei fehlenden oder kaputten Daten, ohne Ausnahme).
- [x] **AC-4:** `queue_end_args` enthält den Schlüssel `partial` (aus dem Cache, kein Netz) in jedem Rückgabepfad, damit Plan-Pane, Seitenleiste und `endstate` dieselbe Zeile zeigen.
- [x] **AC-5:** `workflow.py endstate` zeigt bei offenen Unter-Issues die Teilschritt-Zeile, auch wenn der Cache zuvor leer war (Rohdaten werden geholt); ohne Netz Verhalten wie heute.

## Dialog

### Runde 1
**Adversary:** Rohdaten-Angriffe auf partial_note: None, {}, done=None, CLOSED, total==completed, total als String, summary als String, Bool, completed>total. Alle liefern None bzw. plausiblen Text, keine Ausnahme.
**Implementierer:** Test 10 passed; Eigenaufrufe bestaetigt.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/next_suggestion.py:384
  Description: completed als String ("2"), negativ oder fehlend wird zu 0 normalisiert, "5 Unter-Issues offen" statt 3. GitHub liefert Ganzzahlen, praktisch nicht erreichbar.
  Spec requirement: AC-3 — Text nur bei total > completed
  Conflict: Zahl im Text kann bei kaputten Daten zu hoch sein; Teilschritt-Aussage bleibt richtig.
  Remediation: Bei nicht-ganzzahligem completed None liefern.

### Runde 2
**Adversary:** Kill-Switch, Fehlerpfade, end_state-Varianten, Regression.
**Implementierer:** cached_partial mit enabled=False -> None; settings wirft -> None, queue_end_args hat Schluessel partial; read_auftrag wirft -> empty enthaelt partial None. end_state: ship_status done -> "Teilschritt ... fertig und ausgeliefert, ..."; archived, deploy done wie erwartet; partial leer/Leerzeichen/Zahl -> alte Zeile; Zeilenumbruch wird per _one_line eingeebnet; abandoned/no_build_reason Zeile identisch mit/ohne partial; queue_next gesetzt -> "Du"-Zeile unberuehrt. 25 Testdateien zu endstate/queue_end_args/next_suggestion seriell gruen (1 skipped in herdr_sidebar, vorbestehend). cmd_endstate nutzt unveraendert _refresh_suggestion (fuellt Cache bei leerem Cache, fetch None -> alte Zeile, durch Test AC-5 belegt).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:545
  Evidence: finished() liefert Teilschritt-Text, behaelt "und ausgeliefert"/"und deployt" (Zeilen 562-566).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:681
  Evidence: partial=None -> note leer -> alte Zeile; abandoned/no_build gehen nicht durch finished().
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/next_suggestion.py:375
  Evidence: nur state open und total>completed; try/except -> None; Eigenaufruf mit 16 Eingaben.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:774
  Evidence: empty enthaelt partial, beide Rueckgabepfade setzen cached_partial (Zeile 748), Kill-Switch None.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:6149
  Evidence: cmd_endstate ruft queue_end_args nach _refresh_suggestion erneut auf, Cache gefuellt; Test AC-5 gruen, fetch None -> alte Zeile.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 10 passed (Zieldatei), 25 Nachbardateien gruen, 0 failed, 1 uebersprungen (vorbestehend)
Checklist: 5/5

## Geprüfte Dateien

- sha256:a9d3467e3f0cd96842e01fb335c3ac2710973d4dfd1d4cfa7bfa60c1bde46edf  core/hooks/next_suggestion.py
- sha256:017a1df24db7b6f7338daa1490d01c17db3a3c7200d0b266bb1714a5f2d78709  core/hooks/workflow.py

## Prüfbasis

- base: ccd62f265b9b133a2a14fb0f5646fe8d06bfb16b
- blob:91d8d88437d1597645ca471ad3cbc624997c606a  core/hooks/next_suggestion.py
- blob:dd17f1bd840d4f20108566edb440958b632466f7  core/hooks/workflow.py
- fp:cb683d99bae00776e0806203afb3b3c9d32d24eff3847667fc54110de71440e1  core/hooks/next_suggestion.py
- fp:1183b5bce389b1bc7bcb51a0b68e609fc2773d19f55c6250caddb20799759d08  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:a9d3467e3f0cd96842e01fb335c3ac2710973d4dfd1d4cfa7bfa60c1bde46edf  core/hooks/next_suggestion.py
- sha256:017a1df24db7b6f7338daa1490d01c17db3a3c7200d0b266bb1714a5f2d78709  core/hooks/workflow.py

## Prüfbasis

- base: ccd62f265b9b133a2a14fb0f5646fe8d06bfb16b
- blob:91d8d88437d1597645ca471ad3cbc624997c606a  core/hooks/next_suggestion.py
- blob:dd17f1bd840d4f20108566edb440958b632466f7  core/hooks/workflow.py
- fp:cb683d99bae00776e0806203afb3b3c9d32d24eff3847667fc54110de71440e1  core/hooks/next_suggestion.py
- fp:1183b5bce389b1bc7bcb51a0b68e609fc2773d19f55c6250caddb20799759d08  core/hooks/workflow.py
