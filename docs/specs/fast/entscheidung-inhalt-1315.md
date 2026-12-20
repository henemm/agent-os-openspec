# Mini-Spec: Entscheidungen an den PO tragen ihren Inhalt selbst (#1315)

## Problem
Leitstand-Anweisung, Briefing-Vorlage und Freigabe-Ausgabe verlangen eine Frage ohne Inhalt („so gebaut werden?“). Das Briefing zu #1282 nannte den Wegfall der Spalte „Heute fertig“ nicht.

## Was ändert sich
- Neu `docs/entscheidung-aufbau.md`: Heute / Danach mit Beispiel / Was wegfällt / Möglichkeiten mit Folge / Empfehlung; ❗-Zeile nennt die Sache.
- `core/agents/leitstand.md`: Aufbau in derselben Nachricht wie die Frage, bei jeder Wiederholung; Entwurfsbilder vorher selbst ansehen; gutes und schlechtes Beispiel.
- `core/agents/po-briefer.md`: optionaler Abschnitt `## Sichtbare Änderung` (Heute, Danach, Wegfall); neue Prüfung „Wegfall“; Freigabe-Frage nennt die Sache.
- `core/commands/30-write-spec.md`: ❗-Zeile sagt, was freigegeben wird.
- `core/hooks/workflow.py`: der optionale Abschnitt hat eine eigene Grenze (130 Wörter) und zählt nicht zur Gesamtgrenze.

## Was darf sich nicht ändern
- Briefings ohne den Abschnitt (alle alten) bleiben gültig, Gesamtgrenze 150 unverändert.
- Keine neue Sperre, kein neuer Hook, keine Cockpit-Dateien.

## Acceptance Criteria
- **AC-1:** Given ein Briefing ohne `## Sichtbare Änderung`, When geprüft, Then wie bisher gültig.
- **AC-2:** Given ein Briefing mit dem Abschnitt bis 130 Wörter, Then gültig und die Gesamtzählung bleibt unverändert; ab 131 Wörtern Meldung mit dem Abschnittsnamen.
- **AC-3:** Given Leitstand-Anweisung, Briefer-Vorlage und Freigabe-Ausgabe, Then enthalten alle den Aufbau (Heute, Danach, Wegfall) und verbieten „so“/„das“ in der ❗-Zeile.
- **AC-4:** Given die Spec und der Entwurf von #1282, When ein frischer po-briefer die neue Vorlage nutzt, Then nennt sein Briefing Heute, Danach und den Wegfall der Spalte „Heute fertig“.
