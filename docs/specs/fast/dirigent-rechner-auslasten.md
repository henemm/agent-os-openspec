# Mini-Spec: dirigent-rechner-auslasten (Issue #963)

Der Dirigent verteilt Aufgaben auf mehrere Rechner. Das MacBook Pro bekommt nichts, weil das
herdr auf dem Server es nicht kennt und `core/hooks/dirigent.py` (`PLAETZE`, `ORTSWAHL`) es
trotzdem fest einplant: Der Start scheitert, der ganze Takt endet mit Fehler (#929). Das Lagebild
rechnet für den iMac mit 4 statt 5 Plätzen, die Auslastung ist nicht maschinenlesbar
(henemm/henemm-infra#671). Grundlage: PO-Entscheidung zu den Plätzen vom 2026-12-13 und der
Einwand des PO vom 2026-12-16.

## Scope

- In (dieses Repo): `core/hooks/dirigent.py`, `core/hooks/dirigent_dienst.py`,
  `core/hooks/lage_uebersicht.py`, Tests, Doku des Befehls `dirigent`.
- In (henemm/henemm-infra, eigener PR): `scripts/rechner.json` (neu, gemeinsame Quelle),
  `scripts/lage.py`, `scripts/sitzung-starten.sh`, Tests.
- In (Betrieb): MacBook Pro einmalig im herdr des Servers eintragen (`herdr machine add`,
  vorhandener SSH-Zugang `mbp`, Name „MacBook Pro“).
- Out: Aussehen der Anzeige „Lage“ (nur die Zahl 4 wird 5), Auswahlmenü „+ Neue Sitzung“ (bleibt
  iMac oder Server), Reihenfolge der Rechner, Zählweise belegter Plätze, MacBook Air.

## Was ändert sich

- **Gemeinsame Quelle** `henemm-infra/scripts/rechner.json`: je Rechner `plaetze` (iMac 5, Server 2,
  MacBook Pro 4, MacBook Air 0), `ssh`, `mobil` (Laptop, darf aus sein) und optional `ordner`
  (Repo -> Pfad). Ist `ordner` gesetzt, laufen dort nur diese Repos (auf dem MacBook Pro heißt
  z. B. der Ordner von gregor_zwanzig `gregor-zwanzig`). Dirigent, Lagebild und Starter lesen sie.
  Fehlt sie oder ist sie unlesbar, gelten die gleichen Werte aus dem Code.
- **Bekannte Rechner:** Der Dirigent fragt `herdr machine list` ab (eingeschaltete Einträge) und
  fragt die Sitzungen aller bekannten Rechner mit Plätzen ab, nicht nur `config.yaml`. Scheitert
  die Abfrage, gelten die Rechner aus `config.yaml`.
- **Unbekannt oder mobil und aus:** keine Plätze, kein `melden_rechner`, kein Exit 1; gilt auch
  für Abnahme-, Epic- und Abschluss-Sitzungen. Ein bekannter fester Rechner, der nicht antwortet,
  bleibt ein Ausfall.
- **Auslastung als JSON:** `lage.py --kapazitaet` gibt je Rechner `erreichbar`, `plaetze`,
  `druck` (normal/erhöht/kritisch), `swap_gb`, `load`, `kerne`, `sitzungen` aus. Der Dirigent ruft
  es einmal je Lauf auf und startet nichts Neues auf Rechnern mit kritischem Druck oder
  Load >= Kerne. Scheitert die Messung: eine Protokollzeile, keine Sperre (wie heute).

## Alternative

Rechnerliste nur in `config.yaml` ergänzen: kleiner, aber Plätze blieben an drei Stellen, und ein
ausgeschaltetes MacBook Pro wäre weiter ein Ausfall. Verworfen; keine frühere Entscheidung kippt.

## Acceptance Criteria

- **AC-1:** Given drei startbare, voneinander unabhängige Aufgaben und iMac, Server und MacBook Pro sind bekannt, erreichbar und frei / When der Dirigent einen Lauf macht / Then startet je eine Aufgabe auf iMac, Server und MacBook Pro.
- **AC-2:** Given drei startbare Aufgaben und dem Server ist nur der iMac bekannt / When der Dirigent läuft / Then starten genau zwei (iMac, Server), es gibt keinen Fehler, keine Ausfallmeldung und Exit 0, die dritte Aufgabe folgt in einem späteren Lauf.
- **AC-3:** Given das MacBook Pro ist bekannt, antwortet aber nicht / When der Dirigent läuft / Then bekommt es keine Plätze, es entsteht keine Ausfallmeldung und der Lauf endet mit Exit 0; antwortet dagegen der iMac nicht, wird er wie bisher als Ausfall gemeldet.
- **AC-4:** Given das MacBook Pro hat schon 4 laufende Sitzungen des Dirigenten, der iMac 5 und der Server 2 / When weitere Aufgaben startbar sind / Then startet nichts Neues; wird auf einem Rechner ein Platz frei, wird er im nächsten Lauf belegt.
- **AC-5:** Given ein Rechner meldet kritischen Speicherdruck oder eine Last mindestens so hoch wie seine Kernzahl / When der Dirigent läuft / Then startet dort nichts Neues, die Aufgabe geht an den nächsten freien Rechner, laufende Sitzungen bleiben unberührt.
- **AC-6:** Given die Auslastungsmessung scheitert oder liefert Unlesbares / When der Dirigent läuft / Then verteilt er ohne Last-Sperren weiter, schreibt eine Protokollzeile und endet nicht deswegen mit Fehler.
- **AC-7:** Given ein Projekt, dessen Ordner für das MacBook Pro nicht eingetragen ist, oder das laut Projekttabelle nur auf iMac oder nur auf dem Server läuft / When der Dirigent verteilt / Then startet es nie auf dem MacBook Pro; ein eingetragenes Projekt startet dort im eingetragenen Ordner.
- **AC-8:** Given die Datei `rechner.json` / When eine Platzzahl dort geändert wird / Then rechnen Dirigent, Lagebild und Starter mit der neuen Zahl; der iMac steht im Lagebild mit 5 Plätzen.
- **AC-9:** Given der Aufruf `lage.py --kapazitaet` / When ein Rechner nicht erreichbar ist / Then liefert er trotzdem gültiges JSON für alle Rechner, den fehlenden mit `erreichbar: false`.
- **AC-10:** Given der echte Dienst auf dem Server mit eingetragenem MacBook Pro / When mehrere unabhängige Aufgaben startbar sind / Then belegt das Protokoll Starts auf allen erreichbaren Rechnern einschließlich MacBook Pro, und die Sitzung dort arbeitet nachweislich.

## Was darf sich nicht ändern

- Ortsregel (#888): henemm-infra nur Server, Healthy Habits nur iMac, Label `ort:imac` nur iMac.
- Kein Doppelstart (#938): Sitzungen und Registrierungen aller bekannten Rechner zählen als belegt.
- Höchstens ein neuer Start je Rechner und Lauf; laufende Sitzungen werden nie wegen Last beendet.

## Testplan

- [ ] Unit: `plan()` mit Sperren, unbekanntem, mobilem und ausgefallenem Rechner (AC-1 bis AC-5, AC-7)
- [ ] Dienst-Lauf mit Attrappe für herdr und Messung: Exit-Code, Protokoll, Startordner (AC-2, AC-3, AC-6, AC-7)
- [ ] henemm-infra: JSON-Ausgabe, Platzzahl aus der Datei, Starter-Grenze (AC-8, AC-9)
- [ ] Echtbetrieb: Protokoll und Sitzungsliste nach Auslieferung (AC-10), danach #929 und henemm/henemm-infra#671 schließen

## Nebenwirkungen

Sitzungen auf dem MacBook Pro laufen mit Hintergrund-Priorität neben der Arbeit des PO, höchstens 4.
Keine neuen Abhängigkeiten, keine neuen Zugänge.

## Definition of Done

- [ ] AC-1 bis AC-9 durch automatische Tests belegt, beide Testläufe grün
- [ ] Beide Teile ausgeliefert, MacBook Pro im herdr des Servers eingetragen
- [ ] AC-10 im echten Betrieb belegt (Protokollauszug als Kommentar in #963)
- [ ] #929 und henemm/henemm-infra#671 geschlossen
