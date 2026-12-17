# Mini-Spec: Wichtige Ereignisse wecken die Leitstand-Sitzung genau einmal (#1099)

## Ansatz

Der Dirigent-Dienst weckt selbst, am Ende jedes Laufs, nachdem `lagebild.json` geschrieben ist:
neues Modul `core/hooks/dirigent_wecken.py` (kein Hook), ein Aufruf in `dirigent_dienst.run`.
Wecken heißt: Er schickt der angemeldeten, ruhenden Leitstand-Sitzung **eine** gebündelte
Nachricht. Alternative (Mod in Claude Code, Probe #1094) ist durch die PO-Änderung vom
17.12.2026 überholt.

**Wichtig** sind genau drei Ereignisse an eigenen Vorhaben: Aufgabe wartet auf den PO
(`wartet_auf_po`), Störung (`haengt_fest`), fertig (Aufgabe oder ganzes Vorhaben). Alles andere
(gestartet, Phasenwechsel, arbeitet, steht, wartet auf Vorgänger) weckt nie.

**Adresse:** `auftrag add` speichert wie bisher `bereich` (altes herdr), in der Herdr-App
stattdessen `terminal` (`HC_TERMINAL_ID`). Die letzte Anmeldung gilt, die andere Angabe entfällt.
`dirigent_sitzung.py` erkennt die Leitstand-Sitzung auch am `terminal`.

**Weg:** Herdr-App: Status per `hc get`; bei `idle` `hc send --if idle`, bei `done` `hc send`
(ohne `--force`). Altes herdr: genau eine Claude-Sitzung im Bereich, Status `idle` oder `done`,
Eingabezeile nachweislich leer (`plugin_refresh.input_box_empty`), dann `prompt_pane`. Bei
mehreren zählt die mit dem jüngsten Lesestand (`agent_session` gleich `gelesen/<Sitzung>.json`),
sonst keine. Im Zweifel wird nicht gesendet.

**Entscheidungen**
- **Höchstens einmal senden:** Der Merker `geweckt.json` (im Ordner des Dienstes) wird vor dem
  Senden geschrieben. Nur bei eindeutiger Ablehnung (Programm meldet Fehler) wird er
  zurückgenommen und im nächsten Lauf neu versucht. Endet das Senden unklar (Zeitlimit), gilt es
  als gesendet. Verloren geht nichts: Der Hook aus #1097 zeigt die Änderung bei der nächsten
  Nachricht.
- **Ein Ereignis** ist Aufgabe + Zustand + Beginn (`seit`) bzw. Vorhaben + Abmeldung. Es wird aus
  den Zeilen des Lagebilds bestimmt, nicht aus der auf 50 begrenzten Ereignisliste. Eine Störung
  derselben Aufgabe, die binnen 30 Minuten nach ihrem Ende wiederkehrt, gilt als dieselbe.
- **Sitzung arbeitet oder fehlt:** Ereignisse sammeln, beim nächsten ruhenden Lauf gebündelt
  senden. Was sich vorher erledigt hat (wartet nicht mehr, hängt nicht mehr), entfällt; „fertig“
  bleibt höchstens 24 Stunden vorgemerkt.

**Nachricht:** höchstens 600 Zeichen, beginnt mit „Dirigent:“, nennt je Ereignis Nummer, Titel und
Art, Überzähliges als „+N weitere“, und bittet, es dem PO kurz zu melden und nichts weiter zu tun.
Steuerzeichen und Zeilenumbrüche aus Titeln werden entfernt.

## Acceptance Criteria

- **AC-1:** Given eine ruhende angemeldete Leitstand-Sitzung / When eine eigene Aufgabe auf den PO wartet, festhängt oder fertig wird oder ein eigenes Vorhaben fertig ist und der Dienst läuft / Then erhält genau diese Sitzung eine Nachricht mit Nummer, Titel und Art; beliebig viele weitere Läufe ohne neues Ereignis senden nichts.
- **AC-2:** Given mehrere wichtige Ereignisse seit dem letzten Wecken / When der Dienst läuft / Then kommt eine einzige Nachricht mit allen, höchstens 600 Zeichen, Überzähliges als „+N weitere“.
- **AC-3:** Given nur Zwischenstände (gestartet, Phasenwechsel, arbeitet, steht, wartet auf Vorgänger) oder Ereignisse fremder Vorhaben / When der Dienst läuft / Then wird die Sitzung nicht geweckt.
- **AC-4:** Given die Sitzung arbeitet, wartet auf eine Antwort, hat Text in der Eingabezeile, ist nicht eindeutig bestimmbar oder existiert nicht / When der Dienst läuft / Then sendet er nichts und holt das Ereignis nach, sobald sie ruht, außer es hat sich bis dahin erledigt.
- **AC-5:** Given der Hook aus #1097 hat der Sitzung den neuen Zustand schon gezeigt / When der Dienst danach läuft / Then weckt dieses Ereignis nicht noch einmal.
- **AC-6:** Given der erste Lauf mit dieser Funktion oder ein gerade erst angemeldetes Vorhaben / When schon wartende, hängende oder fertige Aufgaben im Lagebild stehen / Then gelten sie als bekannt und wecken nicht.
- **AC-7:** Given das Senden wird eindeutig abgelehnt bzw. endet unklar / When der nächste Lauf kommt / Then wird es nach Ablehnung genau einmal nachgeholt, nach unklarem Ende nicht wiederholt.
- **AC-8:** Given eine Sitzung in der Herdr-App ohne altes herdr / When sie ein Vorhaben anmeldet / Then wird ihr Terminal gespeichert, sie bekommt das Lagebild bei jeder Nachricht und wird über `hc` geweckt; im alten herdr bleibt die Anmeldung wie bisher.
- **AC-9:** Given das Vorhaben ist fertig und vom Dienst bereits abgemeldet / When der Dienst weckt / Then erreicht die Meldung die zuletzt angemeldete Leitstand-Sitzung trotzdem einmal.
- **AC-10:** Given Wecken scheitert, `hc`/herdr fehlt oder `geweckt.json` ist unlesbar / When der Dienst läuft / Then läuft er ohne Abbruch zu Ende, schreibt jeden Weckversuch mit Ergebnis in `dirigent.log` und sendet bei unlesbarem Merker keine Altereignisse.

## Was darf sich nicht ändern

- Starts, Anstoßen, Abnahme, PO-Fälle und der Inhalt von `lagebild.json`.
- Der Hook aus #1097 fragt weiter weder GitHub noch herdr und hält keine Nachricht auf.
- Bestehende Einträge in `auftraege.json` gelten ohne Umstellung weiter.

## Grenzen

- Startet in der Herdr-App eine Nachfolgerin in einem neuen Terminal, muss sie das Vorhaben neu
  anmelden (`/dirigent`), sonst gehen Weckrufe weiter an das alte Terminal.
- Dienst und Leitstand-Sitzung laufen auf demselben Rechner (wie bei #1097).
- Zwischen letzter Prüfung und Senden bleibt im alten herdr unter einer Sekunde Restrisiko, dass
  gleichzeitig Getipptes sich vermischt (wie #746).

## Umfang

App-Code rund 220 Zeilen: `dirigent_wecken.py` (neu), `dirigent_dienst.py`, `dirigent_sitzung.py`.
Dazu Doku: `docs/architektur.md` (Ausnahme „Dienst stößt Sitzungen an“: Anstoßen #913, Wartefrist
#902, Wecken #1099), `docs/dirigent.md`, CHANGELOG, Version. #1098 ändert dieselben Dateien:
vor dem Ausliefern auf den Hauptstand ziehen.

## Manuelle Test-Schritte

Keine für den PO. Nachweis im Betrieb durch Claude nach der Veröffentlichung: ein echtes Ereignis
am Dienst, Beleg aus `dirigent.log` und der Sitzung, dass sie es genau einmal meldet. Erst dann
wird #1099 geschlossen.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_dirigent_wecken_1099.py` deckt AC-1 bis AC-10 ab, mit nachgestelltem `hc` und `herdr` und erfundenen Daten
