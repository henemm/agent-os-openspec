# Mini-Spec: Dirigent-Dienst stößt eine stehende Sitzung mit nächstem Schritt einmal selbst an (#913)

Teil von #894, baut auf #895 (`dirigent_dienst.py`), #897 (`dirigent_stoerung.py`). Regel 2 aus dem
Kommentar an #897 fehlt: Eine Sitzung, die an einer Phasengrenze steht, bleibt liegen, bis ein
Übergangsskript (an einer Claude-Sitzung) sie anstößt. Das übernimmt der Dienst, regelbasiert, ohne Modell.

## Scope
- agent-os-openspec: `core/hooks/lage_uebersicht.py` (`parse_agents` reicht `next`/`wartet` weiter), `core/hooks/herdr_bridge.py` (Token `wartet`, neue Funktion `prompt_pane`), `core/hooks/dirigent.py` (`_ist`, `_seit`, `_sitzung_aktion`), `core/hooks/dirigent_dienst.py` (`_ausfuehren`, Ablage `angestossen`), `core/hooks/dirigent_stoerung.py` (`KLARE_ARTEN`), `core/commands/dirigent.md`, Test, CHANGELOG, Version.
- Nicht im Scope: Telegram/Claude MQ; Sitzungen ohne `next`-Token; Änderungen an `starten`/`schliessen`/Platzrechnung.

## Begriffe
- **Stehend:** Agent-Status `idle` oder `done`, und `tokens.next` beginnt mit `/` (Befehl `/<Phase> #<N>`).
- **Wartend:** Token `wartet` ist gesetzt (= `waiting_on` des Workflows: CI, Hintergrund, geplantes Warten, frische Sitzung folgt) oder Status `blocked` (wartet auf den PO). Wartende werden nie angestoßen.
- Warum ein neues Token: `state=läuft` kann Auto-Kette und echtes Warten nicht unterscheiden (beide ⏳); nur `waiting_on` kennzeichnet echtes Warten.

## Verhalten
1. `lage_uebersicht.parse_agents` liefert je Sitzung zusätzlich `next` und `wartet` (aus `tokens`).
2. `herdr_bridge.build_report`: Token `wartet` = `waiting_on` (einzeilig, leer wenn keins); `TOKEN_NAMES` erweitert, damit es beim Clear mit geräumt wird.
3. `dirigent._ist` reicht `agent_status`, `next`, `wartet` an die Sitzung; `_seit` führt zusätzlich `steht_seit` (Merkmal: Status + `next`, nur wenn stehend, sonst `None`).
4. `dirigent._sitzung_aktion` (Reihenfolge nach `melden_wartet`): stehend, kein `wartet`-Token, `steht_seit` ≥ 5 min → Aktion `anstossen` (`befehl` = `next`). Wurde dieselbe Sitzung mit gleichem `next` schon angestoßen (`angestossen` aus dem Ist) und liegen ≥ 5 min seit dem Anstoß hinter uns, steht sie weiter → `melden_haenger` (Störung, Fragesitzung wie bisher).
5. `dirigent_dienst._ausfuehren` führt `anstossen` per `herdr_bridge.prompt_pane` aus (`[--machine M] agent prompt <pane> <befehl>`, Zeitlimit, wirft nie), vermerkt `{next, ts}` je `rechner|pane` in `zustand.json` (`angestossen`, Einträge verfallen, sobald die Sitzung nicht mehr stehend oder `next` anders ist) und protokolliert in `dirigent.log`.
6. `dirigent_stoerung.KLARE_ARTEN` enthält `anstossen` (keine Fragesitzung dafür).

## Test Plan
- Unit-Tests mit Attrappen (`plan`, `_ausfuehren`, `herdr_bridge.prompt_pane`, Ablage im Testordner): siehe Inline-Tests.
- Bestehende Tests zu #881–#897 bleiben grün.
- Echtlauf: nach Veröffentlichung Beleg im Server-Protokoll `~/.openspec/dirigent/dirigent.log` (Takt alle 2 min aus `origin/main`).

## Definition of Done
- Tests grün, Version und CHANGELOG aktualisiert, ausgeliefert und Version veröffentlicht, Echtlauf im Server-Protokoll belegt, Issue geschlossen; danach Server-Sitzung `agent-os-openspec` (wBW) per `herdr agent prompt` benachrichtigen (das Übergangsskript aus dem #897-Kommentar kann enden) und eigenen Arbeitsbereich zeitversetzt schließen.

## Acceptance Criteria
- **AC-1:** Given eine Sitzung steht (idle/done) mit `next` = `/40-tdd-red #5`, ohne `wartet`-Token, seit ≥ 5 min / When `plan` läuft / Then enthält der Plan genau eine Aktion `anstossen` mit `befehl` `/40-tdd-red #5`, Pane und Rechner.
- **AC-2:** Given dieselbe Sitzung steht erst seit < 5 min / When `plan` läuft / Then gibt es keine Aktion `anstossen`.
- **AC-3:** Given die Sitzung trägt ein `wartet`-Token oder ist `blocked` oder hat kein `next` mit `/` / When `plan` läuft / Then gibt es nie `anstossen`.
- **AC-4:** Given der Dienst hat die Sitzung mit diesem `next` angestoßen, seitdem < 5 min / When der nächste Lauf kommt / Then wird nicht erneut angestoßen (genau einmal).
- **AC-5:** Given angestoßen, `next` unverändert, Sitzung steht weiter, ≥ 5 min seit dem Anstoß / When `plan` läuft / Then liefert er `melden_haenger` (Störung, Fragesitzung nach #897), nie einen zweiten `anstossen`.
- **AC-6:** Given `anstossen` im Plan / When `_ausfuehren` läuft / Then wird `agent prompt <pane> <befehl>` (mit `--machine` für fremde Rechner) ausgeführt, `{next, ts}` in `zustand.json` vermerkt und eine Protokollzeile geschrieben; scheitert der Aufruf, steht der Grund im Protokoll, kein Vermerk, der nächste Lauf versucht es erneut, Lauf-Exit 1.
- **AC-7:** Given `anstossen` ist eine klare Art / When Störungen behandelt werden / Then startet es nie eine Fragesitzung.
- **AC-8:** Given ein Workflow hat `waiting_on` / When `build_report` läuft / Then ist Token `wartet` gesetzt (leer ohne `waiting_on`) und `parse_agents` gibt `next` und `wartet` weiter.

## Was darf sich nicht ändern
- `starten`, `schliessen`, Platzrechnung, `melden_wartet`/`melden_steht` und die Störungsbehandlung aus #897 bleiben wie bisher.
- Fehler beim Anstoßen brechen den Lauf nie ab und verhindern nie `starten`/`schliessen`.
- Keine Geheimnisse im gesendeten Befehl (nur der Wert von `next`, der mit `/` beginnt).

## Manuelle Test-Schritte
1. Test mit Attrappen: stehend 5 min → `anstossen`; < 5 min → nichts; `wartet`/`blocked` → nichts.
2. Test: nach Anstoß nicht erneut, nach weiteren 5 min `melden_haenger`.
3. Test: Anstoß scheitert → Protokoll, Wiederholung im nächsten Lauf.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test: `parse_agents` liefert `next`/`wartet`
- [ ] Test: `build_report` setzt `wartet` aus `waiting_on`
- [ ] Test: `anstossen` nach 5 min, nicht davor
- [ ] Test: nicht bei `wartet`-Token, `blocked`, `next` ohne `/`
- [ ] Test: genau einmal; danach `melden_haenger`
- [ ] Test: `_ausfuehren` ruft `prompt_pane`, vermerkt Ablage; Fehler wird protokolliert und wiederholt
- [ ] Test: `anstossen` löst keine Fragesitzung aus
