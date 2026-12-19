---
entity_id: kontext-selbst-leeren
type: feature
created: 2026-12-19
updated: 2026-12-19
status: draft
version: "1.0"
tags: [herdr, kontext, fast-track]
---

# Sitzungen leeren ihren Kontext selbst (#1178)

## Approval

- [ ] Approved

## Purpose

Über der Kontext-Schwelle sichert jede Sitzung in der neuen Herdr-App ihren Stand, leert sich
selbst per `/clear` und arbeitet weiter, auch Leitstände ohne Workflow. Grundlage: PO-Entscheidung
vom 19.12.2026 in #1178. Kein Dauerprozess: Auslöser sind nur die vorhandenen Hook-Ereignisse.

## Scope

- **Affected Files:** `core/hooks/herdr_kontext.py` (neu), `core/hooks/post_bash.py`,
  `core/hooks/hook_utils.py`, `core/hooks/workflow.py`, `hooks/hooks.json`; dazu Tests,
  `docs/bedienung.md`, `CHANGELOG.md`, Versionsangaben.
- **Estimated Changes:** ~250 LoC App-Code

## Implementation Details

Vorbild für Aufbau, Marke je Terminal, Sperre, losgelösten Helfer und Fail-open ist
`core/hooks/herdr_selbst_schliessen.py`. Wirksame Schwelle wie heute
(`effective_context_threshold`, abschaltbar mit `context_budget.enabled: false`), zusätzlich
abschaltbar mit `OPENSPEC_KONTEXT_LEEREN=0`.

1. **Hinweis mittendrin (PostToolUse, alle Werkzeuge):** `_track_context` zieht aus `post_bash.py`
   nach `herdr_kontext.py` um und läuft nach jedem Werkzeugaufruf, nicht nur nach Bash. Messen
   und Vermerken geschehen unter einer Dateisperre je Sitzung, damit parallele Aufrufe nur einen
   Hinweis erzeugen. Aufrufe von Teilagenten (`agent_id` in der Eingabe) zählen nicht. Kann die
   Sitzung sich selbst leeren, lautet der Hinweis: Block zu Ende bringen, Stand sichern, Zug
   beenden; das Leeren kommt von selbst. Sonst bleibt der heutige Wortlaut.
2. **Zugende (Stop):** Über der Schwelle wird geleert, außer wenn: `background_tasks` nicht leer;
   die Sitzung auf den PO wartet (❗-Du-Zeile, Endzustand `you`, letzte Textzeile endet mit „?“);
   Stop-Sperre aktiv; die Sitzung schon übergeben hat (`own_pane_handed_over`); das
   Selbstschließen greift. Ohne gesicherten Stand antwortet der Hook einmal je Überschreitung mit
   `decision: block` und der Aufforderung, den Stand mit `herdr_kontext.py stand` (Text über
   stdin) zu sichern: Auftrag, Erledigtes, Entscheidungen, Offenes, nächster Schritt. Liegt der
   Stand vor, startet der Helfer.
3. **Stand:** `~/.claude/openspec-kontext/<Terminal>.stand.md`, nur gültig für die Sitzungs-ID,
   die ihn schrieb. Der Fortsetzungsauftrag nennt den Pfad; mit aktivem Workflow kommt der Auftrag
   von `handoff_same_prompt` ohne Schließ-Zeile hinzu.
4. **Helfer (einmalig, losgelöst):** wartet bis `done`/`idle` (`blocked` bricht ab), prüft die
   Marke, liest die Eingabezeile über `hc attach --observe` in einem eigenen Pseudo-Terminal.
   Leer oder Vorschlag: `hc keys <t> / c l e a r`, Zeile erneut lesen, nur bei genau `/clear`
   `enter`. Dann auf `SessionStart` mit `source=clear` warten (Marke, höchstens 20 s) und erst
   danach `hc send <t> <Auftrag>`. Andere Tasten als `/clear`, `enter` und das Zurücknehmen der
   eigenen sechs Zeichen gibt es nicht.
5. **Eingabezeile:** gilt nur zwischen zwei Trennlinien. Leer ist sie ohne Zeichen hinter `❯`;
   Vorschlag ist sie nur, wenn der gesamte Text in dem Grau steht, das Claude Code dafür benutzt
   (`38;2;95;95;95` bzw. abgeblendet, SGR 2). Alles andere, auch Unlesbares, zählt als Text des PO.
6. **Angefangener Text:** Die Sitzung bleibt mit dem Text offen; eine frische Sitzung startet mit
   demselben Auftrag und denselben Startschaltern (`herdr_resume.kept_flags`), ohne die alte zu
   schließen. Die alte gilt als übergeben und löst nicht erneut aus.
7. **`workflow.py handoff --same --start`:** nutzt in der neuen App den Helfer statt einer neuen
   Sitzung, auch ohne aktiven Workflow (dann mit gesichertem Stand, sonst `STARTED=no` mit Grund).
   Verlangt der nächste Schritt ein anderes Modell, bleibt es bei der neuen Sitzung. Die eigene
   Sitzung kommt beim Leeren nicht in `handed_over_panes`.

## Acceptance Criteria

- **AC-1:** Given eine Sitzung ohne Workflow über der Schwelle mit gesichertem Stand, When ihr Zug endet, Then wird sie per `/clear` geleert und erhält danach den Auftrag mit dem Pfad ihres Stands.
- **AC-2:** Given eine Sitzung über der Schwelle ohne gesicherten Stand, When ihr Zug endet, Then fordert der Hook genau einmal zum Sichern auf und leert nicht, solange der Stand fehlt.
- **AC-3:** Given ein langer Zug überschreitet die Schwelle bei einem beliebigen Werkzeugaufruf, When mehrere Aufrufe parallel oder nacheinander folgen, Then kommt der Hinweis genau einmal je Stufe, nie aus einem Teilagenten.
- **AC-4:** Given die Sitzung wartet auf den PO (Frage, Freigabe, Auswahl) oder Teilagenten bzw. Hintergrundbefehle laufen, When ihr Zug endet, Then wird weder zum Sichern aufgefordert noch geleert.
- **AC-5:** Given in der Eingabezeile steht angefangener Text, When der Helfer leeren will, Then bleibt der Text unverändert stehen, es wird nichts abgeschickt und eine frische Sitzung übernimmt den Auftrag.
- **AC-6:** Given Claude Code zeigt einen grauen Vorschlag in der Eingabezeile, When der Helfer leeren will, Then zählt die Zeile als leer und es wird geleert.
- **AC-7:** Given die Sitzung wurde gerade geleert, When ihr nächster Zug endet, Then löst weder der alte Stand noch der neue Grundkontext ein erneutes Leeren aus.
- **AC-8:** Given der PO schreibt vor dem Leeren eine Nachricht, When der Helfer noch wartet, Then bricht er ab, ohne eine Taste zu drücken.
- **AC-9:** Given ein aktiver Workflow in der neuen App, When `handoff --same --start` an einer Phasengrenze läuft, Then setzt dieselbe Sitzung den Workflow nach dem Leeren fort und wird nicht als übergeben gesperrt oder geschlossen.
- **AC-10:** Given kein `SessionStart` mit `source=clear` nach dem Abschicken, When die Frist abläuft, Then wird kein Auftrag gesendet und der Grund steht im Protokoll.

## Test Plan

Automatische Tests in `tests/test_herdr_kontext_1178.py`, mit einem nachgebauten `hc`, das
Aufrufe protokolliert, und den an einer echten Sitzung gemessenen Bytefolgen der Eingabezeile:

- Stop-Hook als Unterprozess: AC-1, AC-2, AC-4, AC-7
- PostToolUse mit parallelen Prozessen und `agent_id`: AC-3
- Helfer gegen das nachgebaute `hc` (leer, Text, mehrzeilig, Vorschlag, unlesbar, neue Marke, kein `SessionStart`): AC-5, AC-6, AC-8, AC-10
- `handoff --same --start` mit und ohne Workflow: AC-9

Dazu ein Echtlauf an Wegwerf-Sitzungen in der Herdr-App (mit Workflow, ohne Workflow, angefangener Text).

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] An Wegwerf-Sitzungen belegt: mit Workflow, ohne Workflow, angefangener Text
- [ ] Veröffentlicht, auf iMac und MacBook Pro eingeschaltet, im Betrieb belegt
- [ ] Regressionslauf grün

## Known Limitations

- Nur in der neuen Herdr-App; anderswo bleibt es beim Hinweis.
- Fragen des Agenten ohne Fragezeichen am Ende und ohne ❗-Du-Zeile erkennt der Hook nicht; Claude Code meldet viele davon selbst als `blocked`, dann bricht der Helfer ab.
- Ändert Claude Code die Farbe des Vorschlags, gilt er als Text: dann übernimmt eine frische Sitzung.
