# Mini-Spec: Festes Eingabefeld in der Ansicht „Leitstand“ (#1257)

Teil von #1250, baut auf #1229 (Ansicht), #1208 (Leitstand starten) auf. Der PO kann in der Ansicht nur gestellte Fragen
beantworten. Er braucht ein immer sichtbares Feld, um den Leitstand von sich aus zu fragen und zu beauftragen, und liest die Antwort dort.

## Scope
- `core/herdr-app/openspec-cockpit/gespraech.js` (neu, reine Funktionen), `main.js` (Leiste, Zeichnen, Senden),
  `scripts/herdr_app_cockpit.py` (zwei Dateien mehr, Taste ⌘L), `tests/test_herdr_app_cockpit_1229.py` und neuer Test, `docs/bedienung.md`, CHANGELOG, Version.
- Umfang: rund 200 Zeilen Code.
- Nicht im Scope: Verlauf älterer Nachrichten, Anhänge, Leitstand ohne Eintrag in der Rechnerliste starten.

## Verhalten
1. Unten in der Bühne liegt in allen drei Ansichten eine feste Leiste: Empfänger, Eingabefeld, Knopf „Senden ⏎“. ⌘L holt die Ansicht nach vorn und setzt den Cursor ins Feld; Esc gibt die Tastatur an die Ansicht zurück, der Text bleibt.
2. Empfänger ist der Leitstand des zuletzt gewählten Projekts (Projekt aufgeschlagen oder Empfänger in der Auswahl angeklickt). Ohne Wahl gilt der erste laufende Leitstand. Ein gewählter Empfänger wird nie stillschweigend durch einen anderen ersetzt.
3. Leitstand ist eine Sitzung mit Label `openspec.rolle=leitstand` oder dem Bereichsnamen `Leitstand <Projekt>`. Ist der Rechner getrennt, steht „nicht erreichbar“ da, es wird weder gesendet noch gestartet.
4. Läuft für das Projekt keiner, heißt der Knopf „Starten und senden“. Er startet den Leitstand wie #1208, ohne die Ansicht zu wechseln, und gibt den Text als Auftrag des PO mit.
5. Enter sendet mit `hc send` (nie `--force`). Der Text bleibt im Feld, bis die Zustellung bestätigt ist. Bei Fehler oder offener Rückfrage des Leitstands bleibt er stehen, mit Grund in Alltagssprache. Ein Entwurf überlebt den Neustart der App.
6. Über der Leiste erscheint nach dem Senden das Gespräch: Nachricht, Stand („wird zugestellt“, „angekommen, liest sie nach der laufenden Arbeit“, „arbeitet“, „hat geantwortet“, „hat eine Rückfrage“) und die Antwort, scrollbar. „Ganzes Gespräch öffnen“ öffnet die Sitzung, „Ausblenden“ schließt den Bereich.
7. Solange der Cursor im Feld steht, lösen Ziffern, Enter und Buchstaben keine Entscheidung aus.

## Test Plan
- Unit-Tests über node für Empfängerwahl, Zustand, Antwort vom Bildschirm, Zustellung; Einrichter-Test für Dateien und Taste.
- Durchspielen in einer abgetrennten App mit eigenem Kern und echter Tastatureingabe, hell und dunkel, erfundene Daten.

## Acceptance Criteria
- **AC-1:** Given eine der drei Ansichten / When sie gezeigt wird / Then ist das beschriftete Eingabefeld ohne Klick sichtbar und ⌘L setzt den Cursor hinein.
- **AC-2:** Given ein gewähltes Projekt / When sein Leitstand läuft, fehlt oder sein Rechner getrennt ist / Then nennt die Leiste Empfänger und Lage und bietet Senden, Starten oder keines von beiden an; ein anderer Leitstand wird nie ersatzweise genommen.
- **AC-3:** Given Text im Feld / When Enter gedrückt wird / Then geht genau dieser Text einmal an den gezeigten Leitstand, und das Feld leert sich erst nach bestätigter Zustellung.
- **AC-4:** Given die Zustellung scheitert oder der Leitstand wartet auf eine Rückfrage / When gesendet wird / Then bleibt der Text im Feld und der Grund steht daneben.
- **AC-5:** Given eine zugestellte Nachricht / When der Leitstand arbeitet und danach fertig ist / Then zeigt die Ansicht erst „arbeitet“ und dann seine letzte Antwort auf diese Nachricht, nicht eine ältere; ein Klick öffnet das Gespräch.
- **AC-6:** Given der Cursor steht im Feld und eine Entscheidung mit Empfehlung liegt offen / When Ziffern oder Enter getippt werden / Then wird keine Entscheidung beantwortet.
- **AC-7:** Given der Einrichter läuft / When er fertig ist / Then liegen alle Dateien im Mod, ⌘L ist belegt, fremde Tasten und das gezeigte Layout bleiben; Entfernen räumt auch die Belegung der Vorversion auf.

## Definition of Done
- Tests grün, durchgespielt (Bild mit erfundenen Daten im Issue), veröffentlicht, auf dem MacBook Pro eingerichtet und im echten Fenster gesehen.
