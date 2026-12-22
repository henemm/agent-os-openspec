# Mini-Spec: Gesprächsansicht im Cockpit, Thema groß öffnen, Bilder neben dem Dialog (#1394)

Teil von #1374 (Schritt 2b, sichtbar). Gestaltung: Entwurf C, Entscheidung des PO in #1374 (Bilder `docs/artifacts/leitstand-dialog-1374/c-hell.png` und `c-gross-hell.png`). Baut auf der Ablage je Thema aus #1379 (`~/.openspec/themen/<schlüssel>/thema.json` mit `verlauf`, Einträge `{von: "Leitstand"|"PO", text, zeit, bilder?}`) und der Übersicht aus #1380 (Block „Mit dir zu klären“, Lesen je Rechner in `themen.js`) auf. Abweichung vom Entwurfsbild: die empfohlene Möglichkeit ist nicht dunkel gefüllt, sondern trägt nur das Wort „Empfehlung“ samt Grund (Vorgabe des Issues, wie #1380).

## Acceptance Criteria
- **AC-1:** Given ein offenes Thema steht in „Mit dir zu klären“ / When der PO in seiner Zeile „Öffnen ›“ anklickt / Then füllt die Themenansicht die ganze Bühne: oben „‹ Zu den Projekten“, das Thema als Überschrift, darunter Ticket und „Leitstand <Projekt>“, rechts „Thema x von y“ passend zur Stelle des Themas in der Übersicht (bei nur einem Thema entfällt die Angabe); „‹ Zu den Projekten“ führt zurück in die Übersicht.
- **AC-2:** Given eine Themenansicht ist offen / When die Leiste unten gezeichnet wird / Then ist die untere Eingabeleiste (#1257) ausgeblendet; nach „‹ Zu den Projekten“ oder wenn das Thema nicht mehr offen ist (entschieden oder verschwunden), kehrt die Bühne in die Übersicht zurück und die Leiste erscheint wieder.
- **AC-3:** Given ein Verlauf mit einer Antwort des Leitstands aus Erklärung, Empfehlung, vier Bildern und Schlussfrage / When die Themenansicht gezeichnet wird / Then steht der ganze Verlauf in der Reihenfolge der Ablage: Einträge des Leitstands links mit der Marke „Leitstand“ und vollständigem Text (Markdown wie in der Leiste), Einträge des PO rechts als Sprechblase; alle vier Bilder erscheinen, nichts wird gekürzt; gilt auch, wenn der Leitstand auf einem anderen Rechner (iMac) läuft als die Anzeige (MacBook Pro).
- **AC-4:** Given ein Eintrag mit Bildern (`bilder`: kopierte Pfade `bilder/<nr>-<versatz>-<i>-<name>` oder Web-Adressen, #1379) / When er gezeichnet wird / Then steht jedes Bild an der Stelle seines Markdown-Bildverweises im Text (Unterschrift = Alt-Text, sonst Dateiname, daneben „Groß zeigen“); ein Bild ohne zuordenbaren Verweis steht am Ende des Eintrags; ein Verweis, dessen Bild nicht kopiert wurde, erscheint nur als Unterschrift; es gibt keine Obergrenze für die Zahl der Bilder je Thema.
- **AC-5:** Given ein Bild im Verlauf / When der PO es anklickt / Then wird es in der Ansicht selbst groß gezeichnet (kein Überlagerungs-Dialog): links das Bild über die frei bleibende Breite mit dem Knopf „Bild schließen“, rechts der Dialog in 420 Punkt Breite, weiter scroll- und bedienbar; bei 1400 Punkt Bühnenbreite ist das Bild rund 920 Punkt breit, die Höhe folgt dem Seitenverhältnis. Ein Klick auf ein anderes Bild wechselt das große Bild, ein erneuter Klick auf dasselbe Bild oder „Bild schließen“ schließt es; ohne großes Bild füllt der Dialog die Ansicht.
- **AC-6:** Given ein Bild liegt im Themenordner auf dem Rechner des Leitstands / When die Ansicht es braucht / Then wird es einmal in den Bildspeicher der App (`openspec-bilder`, Name aus Rechner, Schlüssel und Dateiname) geholt, lokal per Kopie, sonst per `hc exec --on <rechner>`, höchstens 10 MB, und mit seinen Maßen gezeichnet; schlägt das Holen fehl, steht nur die Unterschrift als Kachel, die Ansicht bleibt bedienbar. Web-Adressen von GitHub lädt der vorhandene Bildweg (#1343), andere öffnen beim Klick den Browser.
- **AC-7:** Given das Thema ist offen / When der Verlauf zu Ende ist / Then stehen darunter die Möglichkeiten, alle gleich gezeichnet (die empfohlene nur zusätzlich mit „Empfehlung: <Grund>“, nie dunkel gefüllt), und darunter das Textfeld mit dem Platzhalter „Nachfragen, widersprechen oder eigene Idee …“, der Knopf „Senden“ und der Satz „Die Eingabetaste schickt nur deinen Text. Gewählt wird nur per Klick auf eine Möglichkeit.“
- **AC-8:** Given die Themenansicht ist offen / When der PO eine Möglichkeit anklickt / Then geht genau `[Thema <schlüssel>] Ich wähle: <Titel>` (wie #1380) direkt an den Leitstand des Themas; When er Text tippt und die Eingabetaste drückt oder „Senden“ klickt / Then geht genau `[Thema <schlüssel>] <Text>` an diesen Leitstand, nie eine Möglichkeit oder ein Freigabewort; leerer Text schickt nichts. Bei Erfolg leert sich das Feld, sonst bleibt der Text stehen und darunter steht der Grund (vorhandene Texte aus `senden()`, ohne laufenden Leitstand „Der Leitstand zu diesem Thema läuft gerade nicht.“). Zugestellt wird über `hc send` der App, nicht aus einer Sitzung, damit der Hook den Text als PO zählt (Hinweis aus #1379).

## Was darf sich nicht ändern
- Themenablage, Marken, Verlauf und Hooks aus #1379 (`scripts/entscheidung.py`, `herdr_needs_you.py`): nur gelesen.
- Übersicht aus #1380 außer dem neuen Knopf „Öffnen ›“ je Themenzeile; Lesetakt der Themen (höchstens alle 15 Sekunden je Rechner) und Verhalten bei unlesbaren Dateien.
- Eingabeleiste (#1257) samt Zustellung, wenn keine Themenansicht offen ist; Ansichten „Klassisch“ und „Backlog“; Entscheidungskarte und ihr Bild-Dialog (#1343, #1311).

## Scope
- Neu `core/herdr-app/openspec-cockpit/thema.js` (rein, ohne App-Import): Ansicht eines Themas aus dem gelesenen Stand (Kopf, „Thema x von y“, Einträge in Text- und Bildteile zerlegt, Zuordnung der Bilder zu ihren Verweisen), Name im Bildspeicher, Maße des großen Bildes (geschätzt +70 Zeilen).
- `core/herdr-app/openspec-cockpit/main.js`: Knopf „Öffnen ›“, Themenansicht auf der Bühne (Kopf, Dialog, Möglichkeiten, Textfeld, großes Bild), Holen der Bilder je Rechner, Leiste ausblenden bei offenem Thema (geteilter Merker `thema`) (geschätzt +150 Zeilen).
- `docs/bedienung.md`, Notizdatei `changes/1394-gespraechsansicht.md`.
- Zusammen rund 220 Zeilen App-Code in 2 Dateien.

## Grenzen
- Kein Blättern zwischen Themen in der Ansicht (Wechsel über die Übersicht); keine Reiter über dem großen Bild (Wechsel per Klick im Dialog).
- Antworten des Leitstands erscheinen mit dem Lesetakt der Übersicht (bis 15 Sekunden), keine eigene schnellere Abfrage.
- Aufräumen alter Themen: #1396.

## Migration
- Neuer geteilter Merker `thema` (`{ schluessel, rechner }` oder null); fehlt er oder zeigt er auf kein offenes Thema, gilt die Übersicht. Keine weitere Umstellung.

## Test Plan
- Neu `tests/test_herdr_app_gespraech_1394.py`, zuerst rot, erfundene Daten (Ticket `beispiel#812`, Themen „Beetplan teilen“ und „Link gültig“, Bilder `entwurf-a.png` … `entwurf-d.png`): Node-Läufe der reinen Funktionen aus `thema.js` (AC-1 Kopf und „Thema x von y“, AC-3 Reihenfolge und Absender, AC-4 Bildstellen, nachträglich angehängter Text mit Versatz, fehlende Kopie, Web-Adresse, sechs Bilder ohne Kürzung, AC-5 Maße 1400 → rund 920/420, AC-6 Speichername, AC-8 Sendetexte über `themen.js`), dazu Textprüfungen von `main.js` (AC-1 „Öffnen ›“ und „‹ Zu den Projekten“, AC-2 Leiste aus bei `thema`, AC-5 kein `openOverlay` im Themenweg, AC-7 die neuen Texte wörtlich, AC-8 Submit schickt nur Text).
- Vorhandene Cockpit-Tests (`tests/test_herdr_app_uebersicht_1380.py` u. a.) laufen mit.
- Echter Durchlauf mit Wegwerf-Sitzungen in der Herdr-App (Leitstand als Wegwerf-Sitzung, erfundenes Thema mit vier Bildern): Frage, Rückfrage, geänderter Vorschlag, Entscheidung; dabei Leitstand und Anzeige auf verschiedenen Rechnern, sofern einer erreichbar ist.

## Definition of Done
- Tests grün, vorher rot belegt.
- `docs/bedienung.md` nachgezogen; Notizdatei `changes/1394-gespraechsansicht.md`.
- Bild aus dem echten Fenster (hell, volle Breite, großes Bild neben dem Dialog) nur bei ohnehin entsperrtem iMac (Hennings Geräte nur auf sein Wort); sonst als offen im Issue vermerkt.
