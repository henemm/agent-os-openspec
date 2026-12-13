# Adversary Dialog — fix-886-dirigent-kein-vorgaenger
Spec: docs/specs/fast/dirigent-kein-vorgaenger-886.md
Datum: 2026-12-13 12:32

## Checkliste
- [ ] **AC-1:** `start_session(..., handoff=False)` setzt bei `workspace create`, `tab create` und `pane split` kein `--env` und kein `OPENSPEC_HANDOFF_PREV_PANE`; Test prüft alle drei Wege an den Befehlszeilen.
- [ ] **AC-2:** Ohne `handoff`-Angabe (Standard `True`) bleibt das Verhalten unverändert: `--env OPENSPEC_HANDOFF_PREV_PANE=<Pane>` steht in allen drei Wegen; die bestehenden Handoff-Tests bleiben grün.
- [ ] **AC-3:** `core/commands/dirigent.md` ruft `start_session` mit `handoff=False` auf (lokal); `start_session_remote` bleibt wie es ist.
- [ ] **AC-4:** `workflow.py handoff` (beide Aufrufstellen) übergibt nicht `handoff=False`, Übergaben schließen die Vorgängerin weiterhin.
- [ ] **AC-5:** Skill-Generat ist synchron (`sync_skills.py`), CHANGELOG-Eintrag und Patch-Version 4.48.40 gesetzt.

## Dialog

### Runde 1
**Adversary:**
**Implementierer:**

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
