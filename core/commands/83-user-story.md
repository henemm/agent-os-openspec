# User Story Discovery (JTBD-basiert)

Du führst einen **strukturierten Dialog** mit dem Product Owner, um eine User Story nach Jobs to be Done (JTBD) zu ermitteln.

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/83-user-story.md` im Plugin-Ordner — nur bei Bedarf lesen; dort Fragen und Output-Template.

## Argument prüfen (ZUERST)

Normalerweise ein **Thema** (`/83-user-story Kalender-Integration`). **Nur eine Nummer** (`/83-user-story #1761`)?
`python3 .claude/hooks/workflow.py resume 42`, Stand in 2 Sätzen, fragen, für welches Feature die Story gesucht ist; findet es nichts, ist das Argument ein Thema.

## Dein Vorgehen

1. **Kontext klären:** Gesamtes Produkt, neues Epic/Feature oder bestehendes Feature verbessern?
2. **JTBD-Interview:** Fragen **nacheinander** (`AskUserQuestion` oder frei): Situation (When…), Job (I want to…), Ergebnis (So that…), Dimensionen (funktional, emotional, sozial), Alternativen.
3. **Zusammenfassung validieren:** bestätigen lassen, bevor du speicherst.
4. **Dokumentieren:** `docs/stories/[name].md` nach dem Output-Template.

Frag nach, bis du es verstehst; das "Warum" ist wichtiger als das "Was".
