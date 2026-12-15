# Adversary Dialog — footer-erledigt-restfehler
Spec: docs/specs/footer-erledigt-restfehler.md

## Checkliste
- [x] Input/Output/Side effects, AC-1..AC-4 (siehe Confirmations)

## Dialog

### Runde 1
**Adversary:** Tests: `pytest tests/test_footer_gate_948.py tests/test_footer_gate_234.py -n 4` -> 45 passed. Versuche: Helfer wirft (try/except -> {} -> end_state ohne Zusatz; `_done_line_hint` faengt zusaetzlich alles -> None, Exit 0). Ausgabe `endstate` HEAD-Kopie vs. neu im selben Workflow: identisch (ENDSTATE=waiting, gleiche FOOTER-Zeile). Seiteneffekte: Helfer ruft nur deploy_mode, deploy_autonomous, queue_end_args (Cache, kein Netz, kein Schreiben); Hook ruft kein `_endstate_reconcile`/Refresh.
**Implementierer:** n/a

Finding:
  ID: F001
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/workflow.py:6195
  Description: Der Helfer verschluckt Fehler von deploy_mode()/deploy_autonomous() als {}; cmd_endstate fiel frueher bei so einem Fehler mit Traceback aus, jetzt faellt es still auf deploy=off/autonomous=False zurueck. Nur Randfall, keine Spec-Verletzung (Spec verlangt "wirft nie").

Confirmation:
  AC: AC-1
  Code reference: core/hooks/footer_gate.py:221
  Evidence: end_state(data, **end_state_kwargs(data)) nutzt dieselben Argumente wie endstate (workflow.py:6214-6218); Test _auto prueft Subprozess-FOOTER fuer Phase 3/6/7
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/footer_gate.py:219
  Evidence: phase8_complete -> None; kein Workflow/archiviert -> _active_name leer bzw. _workflow_data None -> Exit 0 (Tests 141/149/156)
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/footer_gate.py:281
  Evidence: _already_blocked -> Exit 0, unveraendert, Test 165 gruen
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:6214
  Evidence: kw/queue aus Helfer identisch zusammengesetzt; Live-Vergleich alt/neu gleich; 234-Tests gruen
  Status: CONFIRMED
Confirmation:
  AC: Side effects
  Code reference: core/hooks/workflow.py:6188
  Evidence: reiner Lesezugriff, kein Netz
  Status: CONFIRMED

### Runde 2
**Adversary:** Neue Angriffe. (a) Archivierter Workflow: `cmd_endstate` setzt `archived` weiterhin selbst aus dem Pfad (workflow.py:6215), der Helfer liefert es bewusst nicht; `end_state` akzeptiert `archived`. Der Hook bricht bei archiviert vorher mit Exit 0 ab (Test Zeile 149). (b) `queue_end_args` mit leerem Cache und Eingaben None, {}, "x": Helfer liefert immer volles dict (deploy='unconfigured', autonomous=False, queue_next=None, suggest=None, partial=None), nie Exception. (c) `endstate nonexistent` -> Meldung auf stderr wie bisher; ohne Argument identisch zu HEAD (Runde 1). (d) Nicht-Auto-Modus/deploy off: deploy fliesst an beiden Stellen aus `deploy_mode()`, kein Auseinanderlaufen; Standardmodus-Test AC-1 gruen. Die Autonomie-Variable selbst zu setzen sperrt ein Hook, daher nicht im Subprozess variiert.
Code reference: core/hooks/workflow.py:6215
Code reference: core/hooks/footer_gate.py:221
**Implementierer:** n/a
Ergebnis Runde 2: keine neuen Findings, F001 (LOW) bleibt.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED
45 passed, 0 failed; nur LOW-Hinweis F001.

## Geprüfte Dateien

- sha256:203dbad4081d89f0aa23e2fb719df8ad070ea8f4b757ad4dac56f96eed674664  core/hooks/footer_gate.py
- sha256:b4ccd896cc77e204251de2c38b3b96591269127dbede5ffa174b44d657715943  core/hooks/workflow.py

## Prüfbasis

- base: 193e7b1e5e7c8933c487a9fa012fe431ac6bcf3e
- blob:3c623e2e35b6171706d50a48d5f03f24050a7f1d  core/hooks/footer_gate.py
- blob:ee424bc479908ba6b8fa317a71e946f9b952c01c  core/hooks/workflow.py
- fp:4fab97669cac66a2833836e24cf4683efc319b05eb6b56afbe2cea1d98bfe705  core/hooks/footer_gate.py
- fp:cd35213911908b319e1b9aea0b71ea8f6b0571874fac5b8d5d434b17e8eb4c03  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:203dbad4081d89f0aa23e2fb719df8ad070ea8f4b757ad4dac56f96eed674664  core/hooks/footer_gate.py
- sha256:b4ccd896cc77e204251de2c38b3b96591269127dbede5ffa174b44d657715943  core/hooks/workflow.py

## Prüfbasis

- base: 193e7b1e5e7c8933c487a9fa012fe431ac6bcf3e
- blob:3c623e2e35b6171706d50a48d5f03f24050a7f1d  core/hooks/footer_gate.py
- blob:ee424bc479908ba6b8fa317a71e946f9b952c01c  core/hooks/workflow.py
- fp:4fab97669cac66a2833836e24cf4683efc319b05eb6b56afbe2cea1d98bfe705  core/hooks/footer_gate.py
- fp:cd35213911908b319e1b9aea0b71ea8f6b0571874fac5b8d5d434b17e8eb4c03  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:203dbad4081d89f0aa23e2fb719df8ad070ea8f4b757ad4dac56f96eed674664  core/hooks/footer_gate.py
- sha256:b4ccd896cc77e204251de2c38b3b96591269127dbede5ffa174b44d657715943  core/hooks/workflow.py

## Prüfbasis

- base: 193e7b1e5e7c8933c487a9fa012fe431ac6bcf3e
- blob:3c623e2e35b6171706d50a48d5f03f24050a7f1d  core/hooks/footer_gate.py
- blob:ee424bc479908ba6b8fa317a71e946f9b952c01c  core/hooks/workflow.py
- fp:4fab97669cac66a2833836e24cf4683efc319b05eb6b56afbe2cea1d98bfe705  core/hooks/footer_gate.py
- fp:cd35213911908b319e1b9aea0b71ea8f6b0571874fac5b8d5d434b17e8eb4c03  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:203dbad4081d89f0aa23e2fb719df8ad070ea8f4b757ad4dac56f96eed674664  core/hooks/footer_gate.py
- sha256:b4ccd896cc77e204251de2c38b3b96591269127dbede5ffa174b44d657715943  core/hooks/workflow.py

## Prüfbasis

- base: 193e7b1e5e7c8933c487a9fa012fe431ac6bcf3e
- blob:3c623e2e35b6171706d50a48d5f03f24050a7f1d  core/hooks/footer_gate.py
- blob:ee424bc479908ba6b8fa317a71e946f9b952c01c  core/hooks/workflow.py
- fp:4fab97669cac66a2833836e24cf4683efc319b05eb6b56afbe2cea1d98bfe705  core/hooks/footer_gate.py
- fp:cd35213911908b319e1b9aea0b71ea8f6b0571874fac5b8d5d434b17e8eb4c03  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:203dbad4081d89f0aa23e2fb719df8ad070ea8f4b757ad4dac56f96eed674664  core/hooks/footer_gate.py
- sha256:b4ccd896cc77e204251de2c38b3b96591269127dbede5ffa174b44d657715943  core/hooks/workflow.py

## Prüfbasis

- base: 193e7b1e5e7c8933c487a9fa012fe431ac6bcf3e
- blob:3c623e2e35b6171706d50a48d5f03f24050a7f1d  core/hooks/footer_gate.py
- blob:ee424bc479908ba6b8fa317a71e946f9b952c01c  core/hooks/workflow.py
- fp:4fab97669cac66a2833836e24cf4683efc319b05eb6b56afbe2cea1d98bfe705  core/hooks/footer_gate.py
- fp:cd35213911908b319e1b9aea0b71ea8f6b0571874fac5b8d5d434b17e8eb4c03  core/hooks/workflow.py
