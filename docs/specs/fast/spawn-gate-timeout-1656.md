# Mini-Spec: Teilagenten starten auch unter hoher Rechnerlast (#1656)

`agent_spawn_gate.py` braucht unbelastet 0,31 s, unter Last 5,4–5,8 s und reißt die Zeitgrenze von 5 s. Der Aufruf wird dann verweigert.

## Acceptance Criteria
- **AC-1:** Given die Hook-Registrierung in `hooks/hooks.json` / When der Eintrag für `agent_spawn_gate.py` gelesen wird / Then beträgt seine Zeitgrenze 30 Sekunden.
- **AC-2:** Given die interne Kappe `RECORD_TIMEOUT_S` des Zähl-Unterprozesses / When sie mit der Zeitgrenze des Hooks verglichen wird / Then bleiben nach der Kappe mindestens 20 Sekunden Reserve für Start und Prüfung des Hooks.

## Was darf sich nicht ändern
- Entscheidungen, Zählverhalten und Meldungen des Hooks bleiben unverändert.
- Keine Ausnahme für Zwischenstände (Plugin eingefroren, #1655).

## Abweichungen
Technische Entscheidung des Tech Lead (vermerkt im Intake-Kommentar zu #1656): Der Vorschlag des Issues, den Hook schlanker zu machen, wird nicht umgesetzt. Grund: Fast die gesamte Eigenlaufzeit ist der synchrone Zähl-Unterprozess (0,27 von 0,31 s), er ist bereits bei 3 s gekappt. Ihn in den Hintergrund zu verlegen bräuchte mehr Code und änderte das Zählverhalten; die höhere Zeitgrenze behebt den Befund allein. Das Ziel „unter Last fertig in unter 1 s“ entfällt damit.

## Manuelle Test-Schritte
1. Keine für den PO.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] pytest liest `hooks/hooks.json` und die Kappe aus dem Hook, zuerst rot, dann grün.

## Scope
- `hooks/hooks.json`, ein Test, Notizdatei unter `changes/`.
- Nicht dabei: Zählung in den Hintergrund verlegen, `wip:`-Ausnahme.

## Test Plan
- Gezielter Test für AC-1 und AC-2, dazu die bestehenden Tests des Hooks.
- Nachstellung unter Last (ein Kern, Endlosschleifen): Hook läuft unter der neuen Grenze durch.

## Definition of Done
- Tests grün, Lastmessung belegt, Notizdatei, veröffentlicht.
