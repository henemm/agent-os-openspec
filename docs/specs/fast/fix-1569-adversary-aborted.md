# Mini-Spec: fix-1569-adversary-aborted (Issue #1569)

Das Adversary-Limit (#578, #1081) zählt jedes BROKEN gleich. Eine Zeitüberschreitung der
Gegenprüfung oder ein Umgebungsfehler (z. B. fehlendes `flock` auf macOS) ist kein Befund
am Code, verbraucht aber das Kontingent; danach sperrt `agent_spawn_gate` die enge
Nachprüfung nach einem Rebase, und nur `override` des PO hilft (#1531: keine
Steuerungsfragen an den PO).

## Scope

- In: `core/hooks/agent_spawn_gate.py`, `core/hooks/workflow.py` (`_verdicts`,
  `set-verdict`), `core/hooks/qa_gate.py` (Timeout-Urteil), Test, Doku-Zeile.
- Out: neue Härtung, Änderung der Regeln für echte BROKEN, Gate-Config.

## Was ändert sich

- Ein Ergebnis in `adversary_results`, dessen Verdict mit `ABORTED` oder `ENV` beginnt,
  zählt nicht: nicht als BROKEN, nicht als „letztes Urteil“ und hebt keine Sperre auf
  (es wird bei Zählung und Sperrprüfung übersprungen).
- `qa_gate.py --run` meldet eine Zeitüberschreitung als `ABORTED:Timeout …` statt
  `BROKEN:…` (Exit 1, Phase bleibt gesperrt, nur das Kontingent bleibt unberührt).
- `workflow.py set-verdict` nimmt zusätzlich `ABORTED[:Grund]` und `ENV[:Grund]` an
  (nur Eintrag ohne Zählung, hebt nie eine Sperre auf).

## Acceptance Criteria

- **AC-1:** Ein Workflow mit 1 echtem BROKEN, 1 `ABORTED:Timeout` und 1 `ENV:flock fehlt`
  wird von `agent_spawn_gate` nicht gesperrt (Exit 0), ein weiterer Start ist erlaubt.
- **AC-2:** Zwei echte BROKEN plus beliebig viele ABORTED/ENV verhalten sich wie zwei
  BROKEN; drei echte BROKEN sperren weiterhin (Exit 2); VERIFIED als letztes Urteil sperrt
  weiterhin, auch wenn danach ein ABORTED/ENV folgt.
- **AC-3:** `workflow.py set-verdict ABORTED:x` und `ENV:x` hängen einen Eintrag an
  `adversary_results` an; `VERIFIED`/`AMBIGUOUS` lehnt die CLI weiter ab.
- **AC-4:** `qa_gate._judge_run` liefert bei Zeitüberschreitung die Art `ABORTED`, bei
  Exit-Code ≠ 0 weiterhin `BROKEN`; `qa_gate.py` persistiert `ABORTED:…`.
- **AC-5:** `workflow._broken_count` und `_second_broken` ignorieren ABORTED/ENV-Einträge.

## Test Plan

Neue Datei `tests/test_adversary_aborted_1569.py`: Gate-Aufrufe mit Ergebnislisten
(AC-1, AC-2, je mit Positiv-Kontrolle), `set-verdict`-CLI (AC-3), `_judge_run` (AC-4),
`_broken_count`/`_second_broken` (AC-5). Danach bestehende Tests `test_agent_spawn_gate_578.py`
und die qa_gate-Tests.

## Definition of Done

- Neue Tests grün, bestehende Gate- und qa_gate-Tests grün.
- `docs/befehle/50-implement.md` nennt ABORTED/ENV als nicht gezählt.
- Notizdatei `changes/1569-adversary-aborted.md`.
