# Mini-Spec: Ansichten des Leitstands umbauen (#1261)

Teil von #1250, baut auf #1229 (Ansicht) und #1257 (Eingabefeld) auf. Der PO hat die Aufteilung am 19.12.2026 selbst vorgegeben:
Kontext aus dem Issue neben jeder Entscheidung, klassische Ansicht statt „Beide“. Das ersetzt seine Wahl aus #1229 („Beide, Start mit Beide“).

## Scope
- `core/herdr-app/openspec-cockpit/issue.js` (neu, reine Funktionen), `main.js`, `modell.js`, `scripts/herdr_app_cockpit.py`,
  Tests, `docs/bedienung.md`, CHANGELOG, Version.
- Umfang: rund 230 Zeilen Code.
- Nicht im Scope: falsche Einträge unter „braucht dich“ (#1205, `entscheidungen.js` bleibt unverändert), Issues im Leitstand bearbeiten.

## Verhalten
1. Umschalter oben: „Entscheidungen“ (⌘1), „Cockpit“ (⌘2), „Klassisch“ (⌘3). „Beide“ entfällt; ein gemerktes „Beide“ wird zum Cockpit.
2. Nach jedem Start der App steht das Cockpit da.
3. **Entscheidungen:** Rechts steht der Kontext des Issues zur gezeigten Frage: Nummer, Titel, worum es geht, Ziel bzw. Fertig-Kriterien, Epic mit Fortschritt, letzter Stand (jüngster Kommentar ohne automatische Registrierung), Entwurfsbilder. Er wechselt mit der Frage. Ein Klick öffnet das ganze Issue im Browser. „Heute fertig“ entfällt hier; „Läuft von selbst“ bleibt und steht links unter den Projekten. Bei schmalem Fenster weicht zuerst die Projektliste links, nie der Kontext.
4. Ohne Issue steht dort, dass die Frage zu keinem Issue gehört. Ist GitHub nicht erreichbar, steht das dort; früher geladener Kontext bleibt mit diesem Hinweis stehen. Ein nicht gefundenes Issue wird als solches benannt.
5. **Klassisch:** links die Seitenleiste der Herdr-App mit Rechnern und ihren Sitzungen, daneben die geöffnete Sitzung. Öffnet der PO anderswo eine Sitzung, landet er hier. Umschalter und Eingabefeld bleiben sichtbar, es gibt ein einziges Eingabefeld für alle Ansichten.
6. **Cockpit:** Die Kachel nennt, was gezählt wird: „von N Teilaufgaben“, „fertig, in offenen Vorhaben“. Arbeiten bei einer Übergabe zwei Sitzungen am selben Issue, steht die Aufgabe unter „Läuft gerade“ und in der Zahl einmal. „Antworten“ führt zur passenden Entscheidung samt Kontext.

## Test Plan
- Unit-Tests über node (`tests/test_herdr_app_ansichten_1261.py`): Issue-Kontext, nicht gefunden, nicht erreichbar (AC-1, AC-3), Zählung und Übergabe (AC-6).
- Einrichter-Test gegen Wegwerf-Ordner: Aufteilung „Klassisch“, ein Eingabefeld, Tasten, Aufräumen (AC-5, AC-7).
- Durchspielen in einer abgetrennten App mit eigenem Kern und erfundenen Daten, hell und dunkel, von Claude automatisiert mit echten Maus- und Tastenereignissen; Bild je Schritt als Beleg (AC-1 bis AC-5, AC-8).

## Acceptance Criteria
- **AC-1:** Given eine Entscheidung mit Issue / When sie gezeigt wird / Then stehen rechts Nummer, Titel, worum es geht, Ziel, Epic mit Fortschritt, letzter Stand und Entwurfsbilder dieses Issues, und ein Klick öffnet es.
- **AC-2:** Given eine andere Entscheidung kommt nach vorn / When sie gezeigt wird / Then zeigt die Seitenleiste deren Issue und nie das der vorigen Frage.
- **AC-3:** Given eine Entscheidung ohne Issue, ein unbekanntes Issue oder GitHub ist nicht erreichbar / When sie gezeigt wird / Then sagt die Seitenleiste genau das, und beantworten bleibt möglich.
- **AC-4:** Given die App startet, auch mit gemerktem „Beide“ oder „Klassisch“ / When das Layout „Leitstand“ erscheint / Then ist das Cockpit zu sehen.
- **AC-5:** Given die Ansicht „Klassisch“ / When sie per ⌘3, Klick oder Öffnen einer Sitzung erscheint / Then stehen links Rechner mit Sitzungen, daneben die Sitzung, und Umschalter und Eingabefeld sind sichtbar; ein Klick führt zurück.
- **AC-6:** Given zwei arbeitende Sitzungen desselben Projekts am selben Issue / When das Cockpit zeichnet / Then steht die Aufgabe einmal unter „Läuft gerade“ und zählt einmal; die Kachel benennt die gezählten Teilaufgaben.
- **AC-7:** Given der Einrichter läuft über einer Vorversion / When er fertig ist / Then zeigt ⌘3 auf „Klassisch“, eigene Tasten des PO und das gezeigte Layout bleiben, und Entfernen räumt alles samt zwischengespeicherter Bilder auf.
- **AC-8:** Given eine offene Entscheidung und der Cursor im Eingabefeld / When Ziffern oder Enter getippt werden / Then wird keine Entscheidung beantwortet, in jeder der drei Ansichten.

## Definition of Done
- Tests grün, durchgespielt mit Maus und Tastatur (Bilder mit erfundenen Daten im Issue), Anleitung angepasst, veröffentlicht, auf dem MacBook Pro eingerichtet, aktiv und im echten Fenster gesehen.
