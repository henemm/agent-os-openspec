# Mini-Spec: Dirigent nimmt das ganze Epic ab und meldet Wiederholung ohne Wirkung (#916)

Teil von Epic #894, baut auf #915 (Abnahme je Issue) und #897/#917 (Fragesitzungen) auf. PO-Vorgabe 2026-12-15:
Der Dirigent soll „genau hinschauen, ob das Ziel des Epics auch wirklich erreicht wird". Anlass für die
Wiederholungsregel: 355 × dieselbe Ausfallmeldung `melden_rechner Server` im echten Protokoll, ohne dass jemand reagierte.

## Scope
- Neu `core/hooks/dirigent_epic.py` (Epic-Abnahme) und `core/hooks/dirigent_wiederholung.py` (Regel ohne Modell).
- `core/hooks/dirigent_dienst.py` (beide Schritte je Lauf, Epic-Sitzungen aus der Platzrechnung), `core/hooks/dirigent_stoerung.py` (erwartete Entscheidung für die neuen Störungen), `core/hooks/dirigent.py` (CLI `abnahme neu` auch für Epics), `core/commands/dirigent.md`, Tests, CHANGELOG, Version.
- Nicht im Scope: Abschlussbericht mit Vorführung (#919), Telegram/Claude MQ, Änderungen an der Seitenleiste.

## Verhalten: Epic-Abnahme
1. **Auslöser:** Auftrag der Art `epic`, mindestens ein Teil-Issue, alle Teile fertig (geschlossen und abgenommen bzw. nicht abnahmepflichtig), das Epic selbst ist offen. Ketten kennen kein Epic und lösen nichts aus. Ein schon geschlossenes Epic wird nie geprüft.
2. **Sitzung:** genau eine je Runde, frisch, Label `Epic-Abnahme #n`, Modell Opus, Rechner laut Ortsregel (#888), höchstens eine Epic-Abnahme gleichzeitig. Sie belegt keinen Umsetzungsplatz und erhält vom Plan keine Aktion.
3. **Auftrag der Sitzung:** Ziel des Epics lesen (Einleitung und PO-Vorgaben in Kommentaren), am laufenden Zustand prüfen, ob es als Ganzes erreicht ist. Dazu gehören Lücken zwischen den Teilen, vereinbarte, aber nie angelegte Schritte und der Betrieb über mindestens einen echten Zyklus (z. B. eine Nacht Protokoll ohne Fehlbild). Sie setzt nichts um, schließt nichts und macht nichts auf Geräten des PO. Für jede Lücke legt sie ein Teil-Issue im Epic an (vorher Duplikatsuche).
4. **Ergebnis:** danach genau ein Kommentar im Epic. Erste Zeile ist `Epic-Abnahme: erreicht`, `Epic-Abnahme: nicht erreicht` oder `Epic-Abnahme: warten bis <Zeitpunkt ISO 8601 mit Zone>`, darunter der Beleg. Bei „erreicht" lautet die zweite Zeile `Für den PO: <ein Satz in Alltagssprache>`. Es gelten nur Kommentare nach dem Start der Sitzung von Autoren mit Schreibrecht; der jüngste gültige zählt (wie #915).
5. **Erreicht** → der Dienst schließt das Epic; der Kommentar der Sitzung ist der Beleg. Der PO-Satz erscheint als Meldung im herdr und im Dienst-Protokoll. Scheitert nur die Meldung, bleibt das Epic geschlossen. Ist inzwischen ein Teil wieder offen, wird nicht geschlossen; nach dessen Abschluss folgt eine neue Runde.
6. **Nicht erreicht** → das Epic bleibt offen, die neuen Teil-Issues startet der normale Plan. Sind sie fertig, folgt die nächste Runde. Gibt es 30 Minuten nach dem Ergebnis kein neues und kein offenes Teil-Issue, entsteht die Störung `epic_ohne_luecken` (eine Fragesitzung).
7. **Warten** (der echte Zyklus ist noch nicht durchlaufen) → eine neue Sitzung startet erst nach dem Zeitpunkt. Ein Zeitpunkt in der Vergangenheit, mehr als 7 Tage voraus oder ohne Zone ist kein gültiges Ergebnis.
8. **Grenze:** Nach dem dritten „nicht erreicht" oder dem dritten „warten" in Folge startet keine weitere Runde. Das Epic steht in `wartet.json` (❗), ein Kommentar sagt, dass der PO entscheidet. Offene Teil-Issues laufen weiter. `dirigent.py abnahme neu <repo>#<Epic>` gibt einen neuen Anlauf frei.
9. **Ohne Ergebnis:** 30 Minuten idle oder Pane weg → Störung `epic_ohne_ergebnis` (genau eine Fragesitzung). Ein späteres Ergebnis gilt weiterhin. Wartet die Sitzung auf den PO, steht das Epic in `wartet.json`. Liegt das Ergebnis vor und ist sie idle/done, schließt der Dienst ihren Arbeitsbereich.
10. Ablage `epic_abnahmen.json`, getrennt von `abnahmen.json`, weil ein Epic zugleich Teil eines anderen Auftrags sein kann. Ein Abfragefehler ist nie ein Befund. Gescheitertes Starten, Schließen oder Kommentieren → Protokollzeile, Exit 1, neuer Versuch im nächsten Lauf. Fehler hier verhindern nie andere Aktionen.

## Verhalten: Wiederholung ohne Wirkung (ohne Modell)
11. Am Ende jedes Laufs zählt der Dienst die eigenen Protokollzeilen dieses Laufs je gleicher Aktion (Art und Ziel: Issue, Rechner oder Pane), höchstens einmal je Lauf. Veränderliche Angaben wie Minuten und der Fehlertext zählen nicht zur Gleichheit. Dieselbe Ausfallmeldung aus mehreren Aufträgen ist eine einzige Aktion.
12. Gezählt werden `starten`, `schliessen`, `anstossen`, `melden_rechner` und jede Aktion mit Ergebnis „fehler". Nicht gezählt wird, was regulär wiederkehrt oder schon eine eigene Störung ist: `melden_wartet`, `melden_steht`, `melden_haenger`, `fehler`, Aktionen rund um Fragesitzungen.
13. **Schwelle:** `starten` desselben Issues ab 3, alles andere ab 10 Wiederholungen. Eine Zählung verfällt, wenn die Aktion 60 Minuten nicht vorkam. Ablage `wiederholungen.json`.
14. Ab der Schwelle entsteht die Störung `wiederholung` mit Aktion, Anzahl und Beginn: genau eine Fragesitzung über die vorhandene Mechanik, auch wenn die Aktion weiterläuft. Mit dem Verfall der Zählung gilt sie als behoben. Die Aktion selbst wird nicht unterdrückt.

## Verworfene Alternativen
- Der Dienst legt die Lücken-Issues aus Stichworten der Sitzung an: ergibt dünne Issues ohne Problem und Ziel. Stattdessen legt die Sitzung sie an und der Dienst prüft, dass es sie gibt (Punkt 6).
- Feste Wartezeit von 24 Stunden vor jeder Epic-Abnahme: bremst Epics ohne Betrieb (nur Doku); der nötige Zyklus hängt vom Ziel ab.
- Ohne Modell geht die Epic-Abnahme nicht, weil das Ziel jedes Epics anders geprüft wird. Die Wiederholungsregel kommt ohne Modell aus.

## Test Plan
- Unit-Tests mit Attrappen für gh, Sitzungsstart, Pane-Status, Schließen und Meldung; jeder Ablauf über mehrere `dirigent_dienst.run`-Läufe.
- Bestehende Tests zu #881–#922 bleiben grün.

## Definition of Done
- Tests grün, Version und CHANGELOG aktualisiert, ausgeliefert, Version veröffentlicht und auf dem Server wirksam.
- Echtlauf unter Cron im Server-Protokoll belegt: ein echtes offenes Epic mit fertigen Teilen erhielt eine Epic-Abnahmesitzung und einen Kommentar, den der Dienst ausgewertet hat.
- Wiederholungsregel gegen das echte Server-Protokoll vom 14./15.12. nachgerechnet: aus der Serie `melden_rechner Server` wird genau eine Störung, und keine andere Aktion löst fälschlich aus.

## Acceptance Criteria
- **AC-1:** Given ein Epic-Auftrag mit offenem Epic, dessen letztes Teil-Issue abgenommen ist / When der Dienst mehrmals läuft / Then startet genau eine Epic-Abnahmesitzung.
- **AC-2:** Given ein Teil ist offen oder noch nicht abgenommen, das Epic ist schon geschlossen, hat keine Teile oder der Auftrag ist eine Kette / When der Dienst läuft / Then startet keine Epic-Abnahme.
- **AC-3:** Given die Sitzung kommentiert „Epic-Abnahme: erreicht" mit PO-Satz / When der Dienst läuft / Then ist das Epic geschlossen, der PO-Satz genau einmal gemeldet und die fertige Sitzung geschlossen.
- **AC-4:** Given „erreicht" liegt vor, aber ein Teil-Issue ist wieder offen / When der Dienst läuft / Then bleibt das Epic offen, und nach Abschluss des Teils folgt eine neue Runde.
- **AC-5:** Given „nicht erreicht" und neue Teil-Issues / When der Dienst läuft / Then bleibt das Epic offen, die Teile starten über den normalen Plan, und nach ihrem Abschluss startet die nächste Runde.
- **AC-6:** Given „nicht erreicht", aber 30 Minuten später weder ein neues noch ein offenes Teil-Issue / When der Dienst läuft / Then entsteht genau eine Störung `epic_ohne_luecken`.
- **AC-7:** Given „warten bis" mit gültigem Zeitpunkt / When der Dienst davor und danach läuft / Then startet erst danach eine neue Sitzung; ein ungültiger Zeitpunkt zählt nicht als Ergebnis.
- **AC-8:** Given das dritte „nicht erreicht" oder das dritte „warten" in Folge / When der Dienst läuft / Then startet keine weitere Runde, das Epic steht in `wartet.json`, und `abnahme neu` gibt es frei.
- **AC-9:** Given die Sitzung steht 30 Minuten idle oder ihre Pane ist weg, ohne Ergebnis / When der Dienst läuft / Then entsteht genau eine Störung und keine zweite Epic-Sitzung.
- **AC-10:** Given Abfrage, Start, Schließen oder Kommentar scheitert / When der Lauf endet / Then laufen andere Aktionen weiter und der nächste Lauf versucht es erneut; ein Abfragefehler schließt nie ein Epic.
- **AC-11:** Given eine Epic-Abnahmesitzung läuft / When der Plan rechnet / Then belegt sie keinen Umsetzungsplatz und erhält keine Aktion; es läuft nie mehr als eine gleichzeitig.
- **AC-12:** Given dieselbe Ausfallmeldung in 355 Läufen, auch aus zwei Aufträgen / When der Dienst läuft / Then entsteht ab dem 10. Lauf genau eine Störung `wiederholung` mit genau einer Fragesitzung.
- **AC-13:** Given `melden_wartet`, `melden_steht` oder eine erfolgreiche Seitenleiste wiederholen sich beliebig oft / When der Dienst läuft / Then entsteht keine Störung `wiederholung`.
- **AC-14:** Given dasselbe Issue wird zum dritten Mal gestartet, je weniger als 60 Minuten auseinander / When der Dienst läuft / Then entsteht die Störung; liegen mehr als 60 Minuten dazwischen, beginnt die Zählung neu.

## Was darf sich nicht ändern
- Abnahme je Issue (#915), Fragesitzungen (#897, #917), Anstoßen (#913), Seitenleiste (#922) und Platzrechnung bleiben wie bisher.
- `dirigent.plan()` bleibt rein, ohne Datei- oder Netzzugriff; der Altweg ohne Dienst verhält sich unverändert.

## Manuelle Test-Schritte
Keine für den PO; alles automatisiert, den Echtlauf belegt Claude im Server-Protokoll.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test: Auslöser und Ergebnisse AC-1 bis AC-8
- [ ] Test: ohne Ergebnis, Fehlerwege, Plätze AC-9 bis AC-11
- [ ] Test: Wiederholung AC-12 bis AC-14
