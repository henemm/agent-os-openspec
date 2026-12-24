# Mini-Spec: „Klarstellungen“ in der freigegebenen Spec hält die Freigabe gültig (#1500)

Ursache: `SPEC_MOVABLE_SECTIONS` in `core/hooks/hook_utils.py` kennt die Überschrift „Klarstellungen“ nicht.
Der Abschnitt zählt daher zum eingefrorenen Teil der Spec; ein Nachtrag macht das PO-Briefing „veraltet“,
obwohl `50-implement` (#1458) genau diesen Weg vorschreibt.

Lösung: „klarstellungen“ (und „clarifications“) kommen in `SPEC_MOVABLE_SECTIONS`.

## Scope
- `core/hooks/hook_utils.py` (eine Konstante)
- neue Testdatei, CHANGELOG, Versionsnummer

## Acceptance Criteria
- **AC-1:** Given eine freigegebene Spec mit gültigem PO-Briefing / When unter „## Klarstellungen“ Text ergänzt oder geändert wird / Then bleibt das Briefing gültig und `workflow.py phase phase6b_adversary` blockt nicht wegen „PO-Briefing ist veraltet“.
- **AC-2:** Given dieselbe Spec / When ein Satz in einem eingefrorenen Abschnitt (z. B. „## Scope“ oder „## Acceptance Criteria“) geändert wird / Then gilt das Briefing weiterhin als veraltet.
- **AC-3:** Given eine Spec, in der „## Klarstellungen“ neu angelegt wird, obwohl sie vorher fehlte / When das Briefing geprüft wird / Then bleibt es gültig.

## Was darf sich nicht ändern
- Alle bisherigen verschiebbaren Abschnitte und das Einfrieren aller übrigen Abschnitte.

## Test Plan
- Neue Tests zuerst rot, dann grün (AC-1 bis AC-3); danach `pytest -n 4` auf die Spec-Gate-Tests.

## Definition of Done
- AC-1 bis AC-3 belegt, Version veröffentlicht, #1500 geschlossen.
