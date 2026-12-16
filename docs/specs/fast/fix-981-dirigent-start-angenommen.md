# Mini-Spec #981: Nicht angenommener Start gilt als gescheitert

## Problem

Der Dirigent bucht einen Start als Erfolg, sobald in der neuen Pane ein Agent läuft. Auf dem iMac
war das Plugin für event-planer nicht eingeschaltet: `/00-intake` war unbekannt, die Sitzung ruhte,
das Issue galt als besetzt und niemand arbeitete daran.

## Lösung

1. **Ursache:** Der Fernstart (`herdr_bridge._ssr_command`) schaltet das Plugin für genau diese
   Sitzung ein (`claude --settings '{"enabledPlugins":{"<key>":true}}'`, Schlüssel aus
   `_plugin_key()`). Keine Datei auf dem Zielrechner wird geändert. Ohne eindeutigen Schlüssel
   bleibt der Startbefehl wie heute.
2. **Netz:** Neues Modul `core/hooks/dirigent_fehlstart.py`. Der Dienst merkt je Start Pane,
   Arbeitsbereich, Repo und Issue und prüft in jedem Lauf. Ein Start ist gescheitert, wenn nach
   5 Minuten die Sitzung ruht (`idle`/`done`), nie ein Token trug, das Issue offen ist und keine
   Registrierung hat.
3. Erster Fehlstart: Protokoll `fehler`, Bereich schließen, Start-Vermerk löschen (ein neuer Versuch).
   Zweiter Fehlstart: ebenso schließen, eine Störung `start_gescheitert` mit Bildschirmauszug
   (letzte Zeilen, höchstens 600 Zeichen) und kein weiterer Start, ohne Zeitablauf.
4. Die Sperre endet nur, wenn das Issue geschlossen ist, eine Sitzung dafür angenommen hat (Token
   oder Registrierung) oder die Klärung sie aufhebt (`dirigent.py fehlstart frei <repo>#<n>`).

Betroffen: `herdr_bridge.py`, `dirigent.py`, `dirigent_dienst.py`, `dirigent_stoerung.py`,
neu `dirigent_fehlstart.py`.

## Grenzen

- Sitzungen, die je ein Token trugen oder die der Dirigent nicht selbst gestartet hat, werden nie
  geschlossen (#938).
- Wartet die Sitzung auf eine Antwort (`blocked`) oder arbeitet sie, zählt das nicht als Fehlstart.
- Eine Sitzung, deren Agent ganz beendet ist (nicht mehr in der Agentenliste), bleibt wie heute.
- Unbekannte Antwort beim Schließen oder Lesen des Bildschirms: Vermerk bleibt, nächster Lauf.

## Acceptance Criteria

- **AC-1:** Given ein Fernstart mit eindeutigem Plugin-Schlüssel / When der Startbefehl gebaut wird / Then schaltet er das Plugin über `--settings` für die Sitzung ein und übergibt den Auftrag unverändert.
  - Test: tests/test_dirigent_fehlstart_981.py::test_startbefehl_schaltet_plugin_ein
- **AC-2:** Given eine vom Dirigenten gestartete Sitzung ohne Token und ohne Registrierung, die nach 5 Minuten ruht / When der Dienst läuft / Then steht `fehler` im Protokoll, der Bereich wird geschlossen und das Issue darf neu starten.
  - Test: tests/test_dirigent_fehlstart_981.py::test_erster_fehlstart_schliesst_und_gibt_frei
- **AC-3:** Given derselbe Start ist ein zweites Mal nicht angenommen worden / When der Dienst läuft / Then entsteht eine Störung mit Bildschirmauszug und es folgt auch nach Tagen kein dritter Start, bis die Sperre aufgehoben ist.
  - Test: tests/test_dirigent_fehlstart_981.py::test_zweiter_fehlstart_meldet_stoerung
- **AC-4:** Given eine Sitzung, die früher ein Token trug und jetzt ohne Token ruht / When der Dienst läuft / Then wird sie weder geschlossen noch als Fehlstart gemeldet.
  - Test: tests/test_dirigent_fehlstart_981.py::test_sitzung_nach_getaner_arbeit_bleibt
- **AC-5:** Given eine frisch gestartete Sitzung innerhalb der Frist, arbeitend, wartend oder mit Registrierung / When der Dienst läuft / Then bleibt sie unberührt.
  - Test: tests/test_dirigent_fehlstart_981.py::test_frist_arbeit_und_registrierung_schuetzen

## Nachweis im Betrieb

Nach der Auslieferung startet der Fernstart-Weg in event-planer auf dem iMac eine Sitzung, die
`/00-intake` annimmt.

## Scope

- **Affected Files:** `core/hooks/herdr_bridge.py`, `core/hooks/dirigent.py` (Status ohne Token, Befehl `fehlstart frei`), `core/hooks/dirigent_dienst.py`, `core/hooks/dirigent_stoerung.py`, `core/hooks/dirigent_fehlstart.py` (neu), Tests
- **Estimated Changes:** ~150 LoC App-Code

## Test Plan

- `python3 -m pytest tests/test_dirigent_fehlstart_981.py` (AC-1 bis AC-5), danach Regressionslauf aller Tests

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] In event-planer auf dem iMac nimmt eine per Fernstart-Weg gestartete Sitzung `/00-intake` an
- [ ] Regressionslauf grün
