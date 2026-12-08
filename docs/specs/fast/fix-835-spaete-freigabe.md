# Mini-Spec: Späte Freigabe ohne Cache-Neuaufbau (#835)

## Messung (Entscheidungsgrundlage)

Transcripts Server + iMac, je Freigabe-Nachricht (`approved` u. ä.) die erste Antwort danach:

| Rechner (seit) | Freigaben | mit Cache-Neuaufbau (Abstand > ~60 min) | Neu-Tokens dafür |
|---|--:|--:|--:|
| Server (24.11.) | 18 | 3 | ≈ 0,41 Mio. |
| iMac (24.11.) | 27 | 9 | ≈ 1,06 Mio. |
| zusammen, 2 Wochen | 45 | 12 (27 %) | ≈ 1,47 Mio. (Ø ≈ 120 Tsd.) |

Unter 60 min Abstand kostet die Freigabe-Antwort nur ≈ 0,5–2 Tsd. cache_create.

## Entscheidung

- **(c) nichts tun: verworfen.** Jede vierte menschliche Freigabe kommt spät; ≈ 0,7 Mio. Tokens je Woche.
- **(a) wie im Issue (alte Sitzung übergibt nach `approved` sofort): reicht nicht.** Schon das Lesen der
  Nachricht `approved` im alten Kontext baut den ganzen Cache neu auf; das ist genau der gemessene Posten.
- **(b) Übergabe vor dem Warten: verworfen.** Die frische Sitzung wartet dann selbst auf die Freigabe
  und baut bei später Freigabe ihren eigenen (kleineren) Cache neu auf; der PO müsste außerdem im
  neuen Tab freigeben, das Briefing stünde im alten.
- **Gewählt: (a) ohne Modell-Turn.** Der Hook, der `approved` ohnehin auswertet (`phase_listener`),
  startet die frische Sitzung selbst und hält die Nachricht von der alten Sitzung fern. Die alte Sitzung
  rechnet nichts mehr; Kosten der Freigabe in der alten Sitzung: 0 statt ≈ 120 Tsd. (spät) bzw. ≈ 2–5 Tsd. (früh).

## Scope

- `core/hooks/phase_listener.py`: Wirkt eine Freigabe (phase3_spec → phase4_approved) und
  - die Nachricht besteht nur aus dem Freigabe-Wort (z. B. `approved`, `approved.`, `lgtm`; keine weiteren Wörter),
  - es gibt keine Budget-Rückfrage und keinen Sperrgrund,
  - `workflow.py context` meldet für diese Sitzung `CONTEXT_HANDOFF=on` (dieselbe Bedingung, unter der
    `workflow.py chain` heute nach der Freigabe ohnehin übergibt: Auto-Modus, herdr, Verlauf gewachsen),

  dann startet der Hook `handoff --same --start` (wie `chain`) und blockiert die Nachricht
  (`decision: block`) mit einem kurzen Hinweis an den PO: „Freigabe gilt; die Umsetzung läuft in
  einer frischen Sitzung weiter.“ Die alte Sitzung bekommt die Nachricht nicht mehr und wird von der
  Nachfolgerin wie bisher geschlossen.
- Die Sitzungs-Id für die Kontextmessung kommt im Hook aus dem Payload (`session_id`), falls
  `CLAUDE_CODE_SESSION_ID` fehlt.
- CHANGELOG, Version 4.48.10 (bzw. nächste freie).

## Was darf sich nicht ändern

- Die Freigabe selbst: `spec_approved`, Phasenwechsel, Protokoll, Sperrgründe (ADR, Briefing, Spec-Inhalt) unverändert.
- Freigabe mit Zusatztext (`approved, aber …`), Budget-Rückfrage, manueller Modus, Cloud, kein herdr,
  `CONTEXT_HANDOFF=off` oder Start der Nachfolgerin gescheitert (`STARTED` ≠ yes/already):
  Nachricht geht wie heute an die alte Sitzung, `chain` übernimmt.
- Jeder Fehler im neuen Teil: fail-open auf das heutige Verhalten (Nachricht durchlassen).
- GREEN-Freigabe (`go`) und alle anderen Phasen unberührt.

## Acceptance Criteria

- **AC-1:** Given phase3_spec, `CONTEXT_HANDOFF=on` / When der PO nur `approved` tippt und die Nachfolgerin startet / Then Hook-Ausgabe `decision: block`, Zustand phase4_approved.
- **AC-2:** Given dieselbe Lage / When der PO `approved, aber …` tippt / Then kein Block, kein Handoff.
- **AC-3:** Given `CONTEXT_HANDOFF=off` / When `approved` / Then kein Block, kein Handoff.
- **AC-4:** Given `CONTEXT_HANDOFF=on` / When der Start der Nachfolgerin scheitert (`STARTED=no`) / Then kein Block.
- **AC-5:** Given ein Sperrgrund (Briefing fehlt) / When `approved` / Then kein Handoff, Verhalten wie heute.
- **AC-6:** Given eine Ausnahme im neuen Teil / When `approved` / Then kein Block (fail-open).

## Test Plan

- Neue Testdatei `tests/test_835_freigabe_handoff.py`: Hook als Subprozess bzw. `main()` mit gestubbtem
  `workflow.cmd_context`/`_cmd_handoff_same`, je AC ein Test. Keine manuellen Schritte.
- Bestehende Tests zu `phase_listener` laufen unverändert grün.

## Definition of Done

- AC-1 bis AC-6 durch Tests belegt, Gesamtsuite grün, Version veröffentlicht, Messung im Issue dokumentiert.
