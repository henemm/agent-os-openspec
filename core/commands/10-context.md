# Phase 1: Context Generation

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/10-context.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Wiedereinstieg (`/10-context #<N>`, nach `/clear`)

`python3 .claude/hooks/workflow.py resume 42` (`export` reicht NICHT), Stand in 2 Sätzen; Schritt 1 entfällt. `KEIN laufender Workflow`: fragen, ob neu starten.

## Your Tasks

1. **Start:** `python3 .claude/hooks/workflow.py start "[feature-name]" --issue <N>` (`--issue` nur mit bekannter Nummer). Bricht `start` ab (andere Sitzung am Issue registriert, #461): dem PO sagen, wer wo seit wann arbeitet; `--uebernehmen` nur, wenn die andere ruht (`workflow.py claim status`) oder der PO zustimmt. Bestehend: `workflow.py switch "[feature-name]"`.
2. **Gather Context:** betroffene Dateien, Specs in `docs/specs/`, ähnliche Lösungen, Dependencies. **Kontext-Haushalt:** Nachschlagen an einen Explore-Teilagenten (Haiku), nie `general-purpose`; das Context-Dokument schreibt der Hauptkontext (#834); selbst nur mit Zeilenbereich oder gezielter Suche lesen; `workflow.py batch a -- b -- c` bündelt Aufrufe.
3. **Context-Dokument** `docs/context/[workflow-name].md` (Vorlage im Hintergrund).
4. `python3 .claude/hooks/workflow.py set-field context_file docs/context/[workflow-name].md`, dann `python3 .claude/hooks/workflow.py phase phase2_analyse` (Kontrolle: `workflow.py status`).

## Next Step

### Ausgabe: Zusammenfassung (genau einmal, zuletzt)

---
**Kontext gesammelt.**

Was ich gefunden habe: [betroffene Bereiche, ähnliche Lösungen, Risiken — ohne Dateinamen oder Technik]

---

**Phasenende:** `python3 .claude/hooks/workflow.py chain 20-analyse` → erste Zeile von `workflow.py chain`: `CHAIN=call` (`AUTONOMY=auto`): Rufe den Skill `20-analyse` jetzt sofort selbst auf; `wait`: auf den PO warten; `stop`: Turn mit Übergabe und ❗ Du: `/20-analyse #<N>` beenden; `handoff`: Turn mit ⏳-Zeile beenden (Zeile aus `workflow.py endstate`, nie ✅ Erledigt).

Immer menschlich bleiben — auch bei `AUTONOMY=auto`: AMBIGUOUS-Verdict, zweites BROKEN bzw. Circuit Breaker, Override, Deploy, Stop-Lock.

Nichts zu bauen: `workflow.py no-build --reason "…"`, dann `/99-reset`.

**IMPORTANT:** Do NOT skip to implementation. Context → Analyse → Spec → Implement.
