# Phase 5: TDD RED - Write Failing Tests

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/40-tdd-red.md` im Plugin-Ordner — nur bei Bedarf lesen.

Tests vor der Implementierung; sie MÜSSEN scheitern.

## Step 0: Workflow-State auflösen (ZUERST)

Mit Issue-Nummer (`/40-tdd-red #42`, typisch nach `/clear`): `python3 .claude/hooks/workflow.py resume 42` (`export` reicht NICHT), Stand in 2 Sätzen. Ohne Issue-Argument reicht `workflow.py status`.

## Your Tasks

1. `python3 .claude/hooks/workflow.py phase phase5_tdd_red`
2. Je Anforderung aus dem Test Plan ein Test (GIVEN/WHEN/THEN), der am fehlenden Feature scheitert. Tests schon grün? Kein Fake-RED: `workflow.py phase-skip phase5_tdd_red "<Grund>" --evidence <Log>`. Schreibt ein developer-agent die Tests, dessen Agent-ID für `/50-implement` festhalten (Fortsetzen per `SendMessage`, #808).
3. Ausführen, echtes Artefakt sichern: `pytest tests/ -q --no-header -rfE --tb=short > docs/artifacts/[workflow]/test-red-output.txt 2>&1`, in den Kontext nur `tail -n 30` davon (FAIL mit klarer Fehlermeldung; UI/API: echte Screenshots/Antworten).
4. Register Artifacts: `python3 .claude/hooks/workflow.py add-artifact test_output "docs/artifacts/[workflow]/test-red-output.txt" "Test FAILED: [function] - assertion error line 42" phase5_tdd_red`
5. Gleich danach: `workflow.py mark-red "<kurzes Ergebnis, z. B. 3 tests failed>"`

## Next Step

Artefakte registriert, Spec + RED-Testdateien committed: `python3 .claude/hooks/workflow.py phase phase6_implement`

### Ausgabe: Zusammenfassung (genau einmal, zuletzt)

---
✅ Phase 5 (TDD RED) abgeschlossen.

Workflow: `<name>` · Issue: **#<N>** · jetzt: `phase6_implement`

**Was wurde gemacht:** Die Qualitätsprüfungen (Tests) sind aufgesetzt und schlagen wie geplant fehl, denn die Funktion ist noch nicht gebaut. Wir messen zuerst, dann bauen wir.

---

**Phasenende:** `python3 .claude/hooks/workflow.py chain 50-implement` → erste Zeile von `workflow.py chain`: `CHAIN=call` oder `wait`: Rufe den Skill `50-implement` jetzt sofort selbst auf (jeder Autonomie-Modus, #472); `stop`: Turn mit Übergabe und ❗ Du: `/50-implement #<N>` beenden; `handoff`: Turn mit ⏳-Zeile beenden (Zeile aus `workflow.py endstate`, nie ✅ Erledigt).

Immer menschlich bleiben — auch bei `AUTONOMY=auto`: AMBIGUOUS-Verdict, zweites BROKEN bzw. Circuit Breaker, Override, Deploy, Stop-Lock.

## Common Mistakes

Grüne Tests, alles gemockt, Platzhalter-Artefakte, Sprung zur Implementierung (Hook blockt).
