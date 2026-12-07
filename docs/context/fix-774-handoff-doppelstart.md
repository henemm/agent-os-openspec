# Kontext: fix-774-handoff-doppelstart

Issue #774 (Teil Epic #734, Token-Haushalt): Nach `handoff --same` arbeitet die Vorgängerin weiter, derselbe Schritt wird doppelt übergeben (henemm-infra#602, Plugin 4.42.1).

## Belegte Ursache (Sitzungsprotokolle restock-b1-602, herdr_plan_pane.log)

1. **Abgeschnittene `chain`-Ausgabe.** `workflow.py chain <skill>` (`core/hooks/workflow.py` `cmd_chain`, ~6520) ruft bei `CONTEXT_HANDOFF=on` `_cmd_handoff_same(True)` auf und startet als Nebenwirkung eine frische Sitzung. Die Entscheidungszeile `CHAIN=` steht erst nach den Zeilen von `autonomy` und `context` (6–9 Zeilen). Sitzung a9ca2bb3 rief dreimal `chain … | head -N` (N=1..3) auf, sah `CHAIN=handoff` nie und rief den Folge-Skill selbst auf (16:22:22 → w41, 16:23:05 → w43, 16:51:44 → w48).
2. **Kein Halt für die Vorgängerin.** Nach `STARTED=yes` steht ihre Pane in `handed_over_panes` und im Vermerk `handoff_same.pane` (`_handoff_same_start`, ~7172). Kein Gate prüft das; die Vorgängerin kann weiter Phasen wechseln, Skills aufrufen und erneut übergeben.
3. **Doppelstart derselben Phase.** `_handoff_same_start` gibt `already` nur, wenn der Vermerk von derselben Pane stammt (#706-2). w41 (echte Nachfolgerin für /40) rief `chain 50-implement` auf; der phase6-Vermerk stammte von w3Z → zweiter Start w44. Die Ziel-Pane der Übergabe (`info["pane"]` aus `herdr_bridge.start_session`, ~885) wird nicht im Vermerk festgehalten.

## Betroffene Stellen

- `core/hooks/workflow.py`: `cmd_chain` (~6520), `_cmd_handoff_same` (~7228), `_handoff_same_start` (~7172), `HANDED_OVER_MAX`.
- `core/hooks/bash_gate.py`: `_starts_session` (~2232, #756) erkennt `chain`/`handoff --start` bereits; Ort für eine Sperre „Ausgabe von chain nicht abschneiden“ bzw. „übergebene Pane startet nichts mehr“.
- `core/hooks/skill_gate.py` (Matcher `Skill`, #707): Ort für „übergebene Pane ruft keinen Phasen-Skill mehr auf“.
- `core/hooks/herdr_bridge.py`: `_pane()` (~123), `start_session(info=…)` (~885), `_hc_marker_for` (~1390, liest `handed_over_panes`).
- Befehlstexte `core/commands/{10..50}-*.md` „Phasenende: chain …“.

## Verwandte Arbeit

- #668 handoff idempotent, #696 handoff --same, #700 Vermerk bei Phasenwechsel verwerfen, #706 (offen: Aufräumen einmalig, `already` in Nachfolgerin), #716 `handed_over_panes`, #740 `chain`, #756 Übergabe nur aus Hauptsitzung, #766 Selbstschließen nach Fernübergabe.
- Tests: `tests/test_chain_740.py`, `tests/test_feat_696_handoff_same.py`, `tests/test_fix_700_handoff_same_reset.py`, `tests/test_handoff_668.py`.
- Parallel: #755 (Sitzung agent-os-openspec-e6) ändert nur `cmd_reconcile`/`reconcile_result` (~4860–4975) und einen Archiv-Weg neben `cmd_abandon`; abgesprochen, keine Überschneidung.

## Risiken

- Eine Sperre für übergebene Panes darf die echte Nachfolgerin nie treffen (andere Pane) und muss ohne herdr (kein `HERDR_PANE_ID`) wirkungslos sein.
- Eine Pane-ID kann nach Schließen neu vergeben werden (herdr zählt fortlaufend, Wiederverwendung unwahrscheinlich; Vermerk wird bei `complete` verworfen).
- Fail-open bei Defekt (wie skill_gate), damit ein Fehler nicht jede Arbeit blockiert.

## Analysis

Ursache ist im Intake aus den Sitzungsprotokollen belegt (Issue-Kommentar 2026-12-07); keine erneute Bug-Untersuchung, Code-Stellen gelesen und bestätigt.

### Befund im Code

- `cmd_chain` (workflow.py ~6522) gibt `CHAIN=` erst nach allen Zeilen von `autonomy`, `context` und `handoff --same` aus. `… | head -N` schneidet die Entscheidung ab, die Nebenwirkung (Start) ist aber schon passiert.
- `_handoff_same_start` (~7172) schreibt nach dem Start `handoff_same.pane` und `handed_over_panes`, niemand liest das als Halt für die Absenderin. `handoff_same` wird beim Phasenwechsel verworfen (#700), `handed_over_panes` bleibt (#716).
- `already` nur bei gleicher Pane (#706-2). Die Ziel-Pane (`info["pane"]` aus `herdr_bridge.start_session`) wird nicht festgehalten; eine dritte Sitzung (weder Absenderin noch gestartete Nachfolgerin) startet deshalb erneut.

### Ansatz (drei kleine Teile, alle in bestehenden Gates/Funktionen)

1. **Entscheidung zuerst:** `chain` gibt `CHAIN=` als erste Zeile aus (dann die Messzeilen, dann `PROMPT_BEGIN…END`). `head -1` reicht dann; Befehlstexte bleiben gültig. Doku-String und Befehlstexte („erste Zeile“) angleichen.
2. **Halt für die übergebene Sitzung:** Steht die eigene Pane (`HERDR_PANE_ID`) in `handed_over_panes` des aktiven Workflows, sperren
   - `skill_gate.py`: Phasen-Skills (`00-intake` … `70-deploy`, mit/ohne Plugin-Präfix),
   - `bash_gate.py`: `workflow.py chain`, `workflow.py handoff … --start`, `workflow.py phase …`.
   Meldung: „Übergabe ist erfolgt, Turn mit ⏳ beenden“. Lesende Befehle (`status`, `endstate`, `waiting`) bleiben frei. Ohne herdr (keine Pane) wirkungslos; fail-open bei Defekt. Kein Override nötig: die Nachfolgerin hat eine andere Pane.
3. **Kein Doppelstart:** Vermerk `handoff_same` hält zusätzlich die Ziel-Pane (`to`). `already` bei gleicher Phase+NEXT, wenn die Aufruferin die Absenderin ist (wie bisher) **oder** eine dritte Pane (weder Absenderin noch `to`). Neu starten darf nur die gestartete Nachfolgerin selbst (#706-2 bleibt erhalten) oder ein Vermerk ohne Pane (Altstand → already wie bisher).

### Varianten

| Variante | Wirkung auf Ursache | Aufwand | Risiko |
|---|---|---|---|
| A: nur `CHAIN=` zuerst | behebt den beobachteten Auslöser, aber jede andere Weiterarbeit bleibt möglich | ~5 Zeilen | niedrig |
| B: A + Halt (Teil 2) | Vorgängerin kann nichts mehr starten oder Phasen wechseln | ~60 Zeilen + Tests | mittel (Gate) |
| **C: B + Ziel-Pane (Teil 3)** | auch Fremd-/Altsitzungen starten nicht doppelt | ~80 Zeilen + Tests | mittel |
| D: `chain \| head` per bash_gate verbieten | nur ein Muster, leicht anders formuliert wieder offen | klein | Abwehr-Härtung, gegen Leitlinie #734 |

**Empfehlung C.** Teil 2 ist Leitplanke gegen Versehen (Leitlinie #734 Punkt 4), keine Täuschungsabwehr.

### Risiken / Grenzen

- Pane-IDs sind je Rechner; Fernübergabe (#766) schreibt keinen lokalen Pane-Eintrag der Ziel-Maschine in die Sperrliste der Quelle → keine Verwechslung. Eine Pane-Wiederverwendung nach Schließen ist unwahrscheinlich; `handed_over_panes` wird bei `complete` mit dem Workflow abgelegt.
- Sperre darf die Nachfolgerin nie treffen: Test mit zwei Panes.
- Tests anfassen: `tests/test_chain_740.py` (Zeilenreihenfolge), `tests/test_feat_696_handoff_same.py`, `tests/test_fix_700_handoff_same_reset.py`, `tests/test_handoff_668.py`; neue Tests für skill_gate/bash_gate.
- Punkt 4 des Issues (Handmodus nach Intake) ist nicht Teil dieses Fixes.

### Betroffene Dateien

`core/hooks/workflow.py` (MODIFY), `core/hooks/skill_gate.py` (MODIFY), `core/hooks/bash_gate.py` (MODIFY), `core/commands/{10,20,30,40,50}-*.md` + generierte `skills/` (MODIFY, Formulierung „erste Zeile“), `CHANGELOG.md`, `.claude-plugin/plugin.json`, Tests.

Risiko: mittel (Gate-Verhalten, aber eng an herdr-Pane gebunden und fail-open).
