# Mini-Spec: Dirigent stellt das fertige Epic vor, Abschlussbericht mit Vorführung (#919)

Teil von Epic #894, baut auf der Epic-Abnahme (#916) und der Fragesitzungs-Mechanik (#917) auf. PO-Vorgabe 2026-12-15, wörtlich:
„Ich möchte auch, dass der Dienst am Ende, wenn er glaubt mit dem Epic fertig zu sein, dem User dieses in einem kurzen
Abschlussbericht vorstellt und auch, wenn möglich, eine Demonstration."

## Scope
- Neu `core/hooks/dirigent_abschluss.py` (Start, Auswertung und Ende der Abschluss-Sitzung).
- `core/hooks/dirigent_epic.py` („erreicht" schließt nicht mehr selbst, sondern löst den Abschluss aus), `core/hooks/dirigent_dienst.py` (Aufruf je Lauf, Platzrechnung, Leiste bleibt offen), `core/hooks/dirigent_leiste.py` (Eintrag „Abschluss"), `core/hooks/dirigent_stoerung.py` (erwartete Entscheidung), `core/hooks/dirigent.py` (Befehl `abschluss`), `core/commands/dirigent.md`, Tests, CHANGELOG, Version.
- In `henemm-infra`, als eigenes Issue: `scripts/seitenleiste.py` zeigt ein geschlossenes Issue mit wartender Sitzung als ❗ statt als „fertig".
- Nicht im Scope: Telegram/Claude MQ, Abschlussbericht für Ketten (sie haben kein Epic), rückwirkende Berichte für schon geschlossene Epics ohne ausdrücklichen Befehl.

## Verhalten
1. **Auslöser:** Die Epic-Abnahme ergibt „erreicht" und alle Teile sind fertig. Das Epic bleibt noch offen und bekommt den Status `abschluss`. Ist ein Teil wieder offen, gilt wie bisher: kein Abschluss, später eine neue Abnahme-Runde.
2. **Sitzung:** genau eine je „erreicht", Label `Abschluss Epic #n`, Modell Opus, immer auf dem Rechner des Dienstes (Server-herdr, dort arbeitet der PO), unabhängig von der Ortsregel. Sie belegt keinen Umsetzungsplatz und erhält vom Plan keine Aktion.
3. **Auftrag der Sitzung, Bericht:** kurz und in Alltagssprache: Ziel des Epics in einem Satz, was jetzt anders ist und was es für den PO bedeutet, was bewusst nicht gemacht wurde, offene Folgepunkte. Keine Technikwörter, Nummern nur als Verweis.
4. **Auftrag der Sitzung, Vorführung:** zeigt das Ziel am echten System und ist fertig vorbereitet, bevor die Sitzung sich meldet. Dienst: Live-Lauf und Protokollauszug in Klartext. Sichtbares: Screenshots oder Aufnahme aus dem Simulator (auf dem iMac). Seite: gerenderte Seite. Auf Geräten des PO nur, wenn er in dieser Sitzung wörtlich „jetzt ist ein Test möglich“ schreibt, und dann nur für diesen einen Durchgang; ohne dieses Wort nie. Geht keine Vorführung, sagt der Bericht in einem Satz, warum. In öffentlichen Repos nur erfundene Daten.
5. **Bericht im Epic:** ein Kommentar mit erster Zeile `Epic-Abschluss: vorgestellt`, zweiter Zeile `Für den PO: <ein Satz>`, darunter Bericht und Vorführung. Bilder liegen auf einem eigenen Zweig und sind über die feste Commit-Adresse eingebettet. Danach zeigt die Sitzung dasselbe im Arbeitsbereich und fragt den PO per Auswahlfrage, ob es passt; dadurch steht sie als ❗ „wartet auf dich".
6. **Epic schließen:** Erst wenn der Bericht-Kommentar vorliegt, schließt der Dienst das Epic und meldet den PO-Satz einmal im herdr und im Protokoll. Ist inzwischen ein Teil wieder offen, bleibt das Epic offen, und nach dessen Abschluss folgt eine neue Abnahme-Runde.
7. **PO zufrieden:** Die Sitzung schreibt `Epic-Abschluss: bestätigt`. Sobald sie idle/done ist, schließt der Dienst ihren Arbeitsbereich.
8. **PO hat Einwände:** Die Sitzung legt je Einwand ein Teil-Issue im Epic an und schreibt `Epic-Abschluss: Einwände`. Der Dienst öffnet das Epic wieder (nicht die Sitzung) und schließt die Sitzung. Die neuen Teile laufen über den normalen Plan, danach folgen Abnahme und ein neuer Abschlussbericht. Fehlen 30 Minuten später neue Teile, greift die vorhandene Störung `epic_ohne_luecken`.
9. **Ohne Antwort-Kommentar:** War die Sitzung schon beim PO (`blocked`) und steht danach 30 Minuten idle, gilt der PO als bedient: Der Dienst schreibt ihre letzte Ausgabe ins Epic und schließt sie. Sonst schließt er sie 7 Tage nach dem Bericht, auch wenn sie noch auf eine Antwort wartet. Das Epic bleibt dabei geschlossen.
10. **Ohne Bericht:** 30 Minuten idle oder Pane weg, ohne Bericht-Kommentar → Störung `abschluss_ohne_bericht` (genau eine Fragesitzung), keine zweite Abschluss-Sitzung. Das Epic bleibt offen. Ein späterer Bericht gilt weiterhin.
11. Es zählen nur Kommentare nach dem Start der Sitzung von Autoren mit Schreibrecht, der jüngste gültige entscheidet (wie #916). Ein Abfragefehler ist nie ein Befund. Gescheitertes Starten, Schließen oder Öffnen → Protokollzeile, Exit 1, neuer Versuch im nächsten Lauf; andere Aktionen laufen weiter.
12. **Leiste:** Solange die Abschluss-Sitzung offen ist, bleibt die Leiste des Auftrags stehen und enthält zusätzlich den Eintrag „Abschluss #n". Die wartende Sitzung steht auch in `wartet.json`.
13. **Befehl:** `dirigent.py abschluss <repo>#<Epic>` fordert für ein registriertes, fertiges Epic einen Bericht an, auch wenn es schon geschlossen ist. Ohne passenden Auftrag oder bei offenen Teilen: Fehlermeldung, kein Start.
14. Ablage: Feld `abschluss` je Epic in `epic_abnahmen.json`. Beim Update schon geschlossene Epics lösen nichts aus.

## Verworfene Alternativen
- Die Epic-Abnahmesitzung schreibt den Bericht gleich mit: spart eine Sitzung, aber der Prüfer stellt dann seine eigene Abnahme vor, er läuft auf dem iMac statt im Server-herdr, und seine Sitzung müsste tagelang offen bleiben.
- Bericht ohne Modell aus Issue-Titeln zusammensetzen: ohne Modell geht es nicht, weil Alltagssprache und eine zum Ziel passende Vorführung je Epic anders sind. Start, Auswertung und Schließen bleiben ohne Modell.
- Epic erst nach der Antwort des PO schließen: lässt fertige Epics bis zu 7 Tage offen und widerspricht dem Issue.

## Test Plan
- Unit-Tests mit Attrappen für gh, Sitzungsstart, Pane-Status, Schließen, Öffnen und Meldung; jeder Ablauf über mehrere `dirigent_dienst.run`-Läufe.
- Tests zu #916, die „erreicht schließt sofort" prüfen, werden auf den neuen Ablauf umgestellt; alle anderen Tests zu #881 bis #922 bleiben unverändert grün.

## Definition of Done
- Tests grün, Version und CHANGELOG aktualisiert, ausgeliefert, Version veröffentlicht und auf dem Server wirksam.
- Anzeige in `henemm-infra` ausgeliefert.
- Probelauf unter Cron an einem kleinen abgeschlossenen Epic über den Befehl aus Punkt 13: Bericht und Vorführung stehen im Arbeitsbereich und im Epic, Belege im Server-Protokoll.
- Vermerk in #894, dass es nach Abschluss seiner letzten Teile als Epic-Auftrag registriert wird; registriert wird es erst dann.

## Acceptance Criteria
- **AC-1:** Given die Epic-Abnahme ergibt „erreicht" und alle Teile sind fertig / When der Dienst mehrmals läuft / Then startet genau eine Sitzung „Abschluss Epic #n" auf dem eigenen Rechner, und das Epic bleibt offen.
- **AC-2:** Given der Auftragstext der Abschluss-Sitzung / When sie startet / Then verlangt er die vier Berichtsteile, eine vorbereitete Vorführung oder einen Satz zum Grund, den Kommentar vor der Frage an den PO und verbietet Aktionen auf seinen Geräten ohne sein Wort „jetzt ist ein Test möglich“.
- **AC-3:** Given der Kommentar „Epic-Abschluss: vorgestellt" liegt vor / When der Dienst mehrmals läuft / Then ist das Epic geschlossen, der PO-Satz genau einmal gemeldet und die Sitzung weiter offen.
- **AC-4:** Given der Bericht liegt vor, aber ein Teil ist wieder offen / When der Dienst läuft / Then bleibt das Epic offen, und nach Abschluss des Teils folgt eine neue Abnahme-Runde.
- **AC-5:** Given „Epic-Abschluss: bestätigt" und die Sitzung ist idle oder done / When der Dienst läuft / Then ist ihr Arbeitsbereich geschlossen und das Epic bleibt geschlossen.
- **AC-6:** Given „Epic-Abschluss: Einwände" mit neuen Teil-Issues / When der Dienst läuft / Then ist das Epic wieder offen, die Sitzung geschlossen, die Teile starten über den Plan, und nach ihrem Abschluss folgen Abnahme und ein neuer Bericht.
- **AC-7:** Given die Sitzung war beim PO, steht danach 30 Minuten idle und schrieb keine Antwort / When der Dienst läuft / Then steht ihre letzte Ausgabe im Epic und sie ist geschlossen; stand sie nie beim PO, bleibt sie offen.
- **AC-8:** Given der Bericht ist 7 Tage alt und der PO hat nicht geantwortet / When der Dienst läuft / Then ist die Sitzung geschlossen, auch im Zustand „wartet", und vor Ablauf der 7 Tage bleibt sie offen.
- **AC-9:** Given kein Bericht und die Sitzung steht 30 Minuten idle oder ihre Pane ist weg / When der Dienst läuft / Then entsteht genau eine Störung `abschluss_ohne_bericht`, keine zweite Sitzung, und das Epic bleibt offen.
- **AC-10:** Given Abfrage, Start, Schließen oder Öffnen scheitert / When der Lauf endet / Then laufen andere Aktionen weiter, der nächste Lauf versucht es erneut, und ein Abfragefehler schließt oder öffnet nie ein Epic.
- **AC-11:** Given eine Abschluss-Sitzung ist offen / When Plan und Leiste rechnen / Then belegt sie keinen Platz, erhält keine Aktion, und die Leiste des Auftrags bleibt mit dem Eintrag „Abschluss" stehen, bis sie geschlossen ist.
- **AC-12:** Given `dirigent.py abschluss <repo>#<Epic>` für ein registriertes geschlossenes Epic mit fertigen Teilen / When der Dienst läuft / Then startet genau eine Abschluss-Sitzung; ohne Auftrag oder mit offenen Teilen kommt eine Fehlermeldung und nichts startet.

## Was darf sich nicht ändern
- Abnahme je Issue (#915), die Zweige „nicht erreicht" und „warten" der Epic-Abnahme (#916), Fragesitzungen (#897, #917), Anstoßen (#913) und Platzrechnung.
- `dirigent.plan()` bleibt rein, ohne Datei- oder Netzzugriff; der Altweg ohne Dienst verhält sich unverändert.

## Manuelle Test-Schritte
Keine für den PO; alles automatisiert, den Probelauf belegt Claude.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test: Start, Bericht, Antwort und Ende der Sitzung AC-1 bis AC-8
- [ ] Test: ohne Bericht, Fehlerwege, Plätze und Leiste, Befehl AC-9 bis AC-12
