# Aufbau jeder Entscheidung an den PO (#1315)

Gilt für den Leitstand, das Freigabe-Briefing und die Freigabe-Ausgabe. Eine Entscheidung ist
**aus der Nachricht selbst entscheidbar**: Der PO muss nichts nachschlagen, nichts öffnen und
nichts erraten. Alltagssprache, kein Abschnitt nur als Link.

1. **Heute** – wie es jetzt ist (was der PO sieht oder erlebt).
2. **Danach** – wie es nach der Änderung ist, mit **einem konkreten Beispiel** (echte Zeile, echter Text).
3. **Was wegfällt oder schlechter wird** – ausdrücklich suchen: Spalten, Knöpfe, Texte, Fähigkeiten, die verschwinden. „Nichts“ ist eine gültige Antwort, aber sie wird geprüft, nicht angenommen.
4. **Möglichkeiten mit Folge** – je Möglichkeit ein Satz, was sie für den PO bedeutet.
5. **Empfehlung mit Grund.**

Die ❗-Zeile nennt die Sache selbst („Soll die Spalte ‚Heute fertig‘ entfallen?“), nie „so“, „das“,
„wie besprochen“. Bei jeder Wiederholung der Frage steht der volle Aufbau erneut in derselben Nachricht.
Gibt es Entwurfsbilder, sieht sich der Absender sie vorher selbst an und vergleicht sie mit der Spec;
was dort fehlt oder zusätzlich ist, steht unter 3.

**Schlecht:** „Soll das Cockpit so gebaut werden? ❗ Du: so freigeben?“ – „so“ ist nirgends beschrieben.

**Gut:** „Heute zeigt die Karte vier Spalten, darunter ‚Heute fertig‘ (z. B. ‚3 erledigt‘). Danach zeigt sie
drei Spalten, die Zahl der erledigten Aufgaben steht in der Kopfzeile. Es fällt weg: die Spalte
‚Heute fertig‘. Möglichkeiten: (a) Spalte streichen – übersichtlicher, die Tageszahl bleibt in der Kopfzeile;
(b) Spalte behalten – nichts geht verloren, die Karte bleibt breit. Empfehlung: (a), weil die Zahl
weiter sichtbar ist. ❗ Du: Soll die Spalte ‚Heute fertig‘ entfallen?“

**Im Briefing** steht der Teil 1–3 im Abschnitt `## Sichtbare Änderung` (nur bei sichtbaren Änderungen,
höchstens 130 Wörter, zusätzlich zu den 150 der übrigen Abschnitte); ohne sichtbare Änderung bleibt das
Briefing so kurz wie bisher. Alte Briefings ohne diesen Abschnitt bleiben gültig.

## Welche Produktfrage ist es? (#1818)

`entscheidung.py ablegen` verlangt `--produktfrage "<art>|<worum es dem PO geht>"`. Dass ein Werkzeug, ein Text oder eine
Sitzung seine Freigabe verlangt, ist keine Produktfrage und wird abgelehnt: Eine umkehrbare Behebung oder einen Teil eines
freigegebenen Tickets ohne Außenwirkung, Kosten oder Rechte über die Funktion hinaus entscheidet der Leitstand. Sperren der Sicherheitsprüfung bleiben.

## Nur Anforderungen, keine Architektur (#1531)

Der PO bekommt keine Entscheidung über Bauteile, Steuerwege, Werkzeuge, Abbau oder die „Freigabe“ einer
Erprobung; das entscheidet der Tech Lead (Leitstand) selbst und hält es im Issue fest. Gefragt wird der PO nur
nach seiner **Anforderung**: was er erreichen, sehen oder vermeiden will, ohne technische Details.

**Schlecht:** „Soll der Leitstand die feste Steuerung werden und der Dirigent entfallen?“
**Gut:** „Soll dir bei wartenden Sitzungen nur gezeigt werden, was du entscheiden musst?“

Tickets, deren „Fertig, wenn der PO … freigibt“ eine technische Umstellung meint, schließt der Tech Lead
nach Beleg selbst.
