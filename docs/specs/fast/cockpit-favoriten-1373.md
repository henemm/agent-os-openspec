# Mini-Spec: Cockpit-Übersicht, Projekte als Favorit, übrige hinter „N weitere Projekte“ (#1373)

## Was und warum

Die Übersicht zeigt immer alle Projekte, auch ruhende ohne offenes Epic; die Liste wird lang. Gebaut wird Entwurf B (Entscheidung des PO vom 21.12.2026, Kommentar in #1373, Bild `docs/artifacts/cockpit-favoriten-1373/b-hell.png`). Archivierte Repos sollen nirgends erscheinen.

## Änderung

- `core/herdr-app/openspec-cockpit/modell.js`: reine Funktionen `favoritenSicht(projekte, favoriten, auf)` (Favoriten oben, Rest, Zeile „N weitere Projekte“ samt Hinweisen, Kurztext je übrigem Projekt) und Archiv-Filter in `cockpit()`; die GitHub-Abfrage liefert zusätzlich die archivierten Repos (`isArchived`), `ausGithub` gibt sie als `archiviert` zurück.
- `core/herdr-app/openspec-cockpit/leiste.js`: Stern im Projektkopf (rechts, vor der Zifferntaste), gestrichelte Zeile „N weitere Projekte“, kompakte Einzeilen der übrigen Projekte.
- `core/herdr-app/openspec-cockpit/main.js`: Zifferntasten über dieselbe Sicht; Favoriten setzen und lösen über den bestehenden Merker `openspec.leitstand` (`favoriten`).
- `docs/bedienung.md`, `changes/1373-cockpit-favoriten.md`, Tests.

Die Stufen „ein Projekt“ und „ein Epic“, die Leiste „Jetzt gerade“ und die Kopfzeile bleiben im Aufbau unverändert.

## Regeln

- Ein Projekt ist ein Favorit, wenn sein Gruppenschlüssel (`gruppe()`, eine Gruppe wie in #1264 ist ein Projekt) in `favoriten` steht; der Schlüssel hängt weder an Ordner noch an Rechner.
- „Es gibt Favoriten“ gilt nur, wenn mindestens ein aktuell vorhandenes (nicht archiviertes, vom Rechner-Filter nicht ausgeblendetes) Projekt Favorit ist. Sonst bleibt alles wie heute, auch wenn ein gemerkter Favorit nicht mehr vorkommt.
- Mit Favoriten stehen oben nur die Favoriten als volle Blöcke in bisheriger Reihenfolge, darunter die gestrichelte Zeile „N weitere Projekte“ („1 weiteres Projekt“ bei einem) mit Hinweisen: „1 Frage wartet“ / „N Fragen warten“ und „1 Sitzung arbeitet“ / „N Sitzungen arbeiten“, jeweils nur bei Zahl über 0, getrennt durch „ · “. Gezählt werden Fragen (`wartet`) und laufende Sitzungen (`laeuft`) aller übrigen Projekte.
- Ein Klick auf die Zeile zeigt die übrigen Projekte als kompakte Einzeilen unter der Zeile (☆, Name, „<Zustand> · N offene Epics“, bei einem Epic „1 offenes Epic“, ohne Epic „Kein Epic offen“); rechts in der Zeile steht dann „weniger zeigen“, ein weiterer Klick verbirgt sie. Die Wahl gilt nur für die laufende Ansicht, nicht über einen Neustart.
- Klick auf eine Einzeile öffnet das Projekt wie ein Klick auf einen Block; Einzeilen haben keine Zifferntaste.
- Der Stern (★ Favorit, ☆ nicht) sitzt im Kopf jedes Blocks rechts vor der Zifferntaste und links in jeder Einzeile; sein Klick setzt bzw. löst den Favoriten und klappt nichts auf oder zu und öffnet kein Projekt.
- Zifferntasten 1 bis 9 gelten den vollen Blöcken in ihrer Reihenfolge (mit Favoriten nur den Favoriten). Die Kopfzeile („N Epics beauftragt …“, „N offene Epics“) zählt weiter alle (nicht archivierten) Projekte der Auswahl, nicht nur die Favoriten.
- Die Wahl steht in `openspec.leitstand` unter `favoriten` (Liste der Schlüssel) und bleibt nach Neustart und Plugin-Update.
- Archivierte Repos (Repo auf GitHub archiviert) fehlen in Liste, „N weitere Projekte“, Hinweisen und Zahlen der Kopfzeile, einschließlich ihrer Sitzungen, Fragen, Epics und „heute fertig“-Einträge. Ist die Archiv-Auskunft nicht erreichbar, gilt keines als archiviert.

## Acceptance Criteria

- **AC-1:** Ohne Favorit, auch mit einem gemerkten Favoriten, der nicht (mehr) vorkommt, zeigt die Übersicht alle Projekte als volle Blöcke wie heute und keine Zeile „weitere Projekte“.
- **AC-2:** Mit mindestens einem Favoriten zeigt die Übersicht nur die Favoriten als volle Blöcke und darunter die Zeile „N weitere Projekte“ (bei 1: „1 weiteres Projekt“); sind alle Projekte Favoriten, gibt es keine Zeile.
- **AC-3:** Die Zeile nennt „N Fragen warten“/„1 Frage wartet“ und „N Sitzungen arbeiten“/„1 Sitzung arbeitet“ nur für Zahlen über 0; wartet in einem ausgeblendeten Projekt eine Frage oder arbeitet dort eine Sitzung, steht das mit Zahl in der Zeile.
- **AC-4:** Ein Klick auf die Zeile zeigt die übrigen Projekte als kompakte Einzeilen mit ☆, Name und „<Zustand> · N offene Epics“ bzw. „Kein Epic offen“, mit „weniger zeigen“ rechts in der Zeile; ein weiterer Klick verbirgt sie wieder.
- **AC-5:** Der Stern im Block- oder Einzeilenkopf setzt und löst den Favoriten ohne ein Projekt aufzuklappen, aufzuschlagen oder die Zeile „weitere“ umzuschalten; ein gelöster letzter Favorit stellt den Zustand ohne Favoriten her.
- **AC-6:** Die Zifferntasten 1 bis 9 öffnen die sichtbaren vollen Blöcke in ihrer Reihenfolge (mit Favoriten nur Favoriten; Einzeilen haben keine Taste); die Zahlen der Kopfzeile bleiben die über alle Projekte der Auswahl.
- **AC-7:** Die Favoriten werden unter dem Gruppenschlüssel des Projekts in `openspec.leitstand` gespeichert und sind nach einem Neustart (neues Laden des Stands) wieder da; zwei Ordner oder Rechner derselben Gruppe teilen sich eine Wahl.
- **AC-8:** Archivierte Repos erscheinen weder als Block noch als Einzeile noch in der Zählung der Zeile „weitere Projekte“ noch in den Zahlen der Kopfzeile; ein nicht archiviertes Projekt bleibt unverändert, und ohne Archiv-Auskunft gilt keines als archiviert.
- **AC-9:** Belegt im echten Fenster (breit und schmal, erfundene Daten): Stern, Zeile, Einzeilen, Zifferntasten und Wahl nach Neustart. Dieser Beleg folgt später am iMac und ist ohne Fenster nicht erbringbar.

## Scope

Höchstens 3 Dateien App-Code (`modell.js`, `leiste.js`, `main.js`), etwa 110 Zeilen; dazu Doku, Notizdatei und Tests.

## Test Plan

Zuerst rot, dann grün: reine Funktionen über node (`favoritenSicht`, Archiv-Filter in `cockpit()`, `ausGithub`) und Zeichenweg mit nachgebildetem gpui wie in `tests/test_herdr_app_cockpit_1371.py`, nur erfundene Daten: kein Favorit / gemerkter fehlender Favorit (AC-1), ein Favorit (AC-2), alle Favoriten (AC-2), Frage und Sitzung in ausgeblendetem Projekt (AC-3), Auf- und Zuklappen und Texte der Einzeilen (AC-4), Stern-Klick (AC-5), Zifferntasten und Kopfzahlen (AC-6), Wahl nach Neustart (AC-7), archiviertes Repo (AC-8). Bestehende Tests, die die Zahl der Blöcke ohne Favoriten annehmen, bleiben unverändert grün. AC-9 per Fensterbild am iMac.

## Was darf sich nicht ändern

Ohne Favoriten und ohne archivierte Repos sieht die Übersicht aus wie nach #1371; Filter, Rechnerleiste und „Jetzt gerade“ bleiben gleich.

## Definition of Done

Tests grün, `herdr-app check` der zusammengesetzten Mod bestanden, Beleg im Fenster (AC-9) später am iMac im Ticket, ausgeliefert; Issue erst nach dem Beleg schließen.
