# Mini-Spec: Freigabe-Karte im Cockpit zeigt das Briefing (#1344)

Karte „Freigabe der Anforderungen“ (Freigabewort `approved`) bekommt das PO-Briefing als Grundlage.
Dateien: `core/hooks/herdr_bridge.py`, `core/herdr-app/openspec-cockpit/{entscheidungen,grundlage,karte,main}.js`, `docs/bedienung.md`.

## Acceptance Criteria

- **AC-1:** Given ein Workflow mit registriertem Briefing, dessen Anforderungs-Freigabe aussteht / When die Sitzung ihren Stand an die App meldet / Then trägt sie das Label `openspec.briefing` mit dem absoluten Pfad der Briefing-Datei.
- **AC-2:** Given die Freigabe steht nicht (mehr) aus oder es gibt kein Briefing / When die Sitzung ihren Stand meldet / Then ist das Label `openspec.briefing` leer.
- **AC-3:** Given eine Sitzung mit diesem Label und offener Freigabe „approved“ (Meldung der App, Fußzeile oder Turn-Label) / When der Entscheidungsstapel entsteht / Then trägt die Freigabe den Pfad als `grundlagePfad`; die Freigaben „go“, „override“ und „Gerätetest“ tragen keinen.
- **AC-4:** Given ein lesbares Briefing, auch auf einem anderen Rechner / When die Freigabe-Karte erscheint / Then zeigt sie über dem Knopf die Abschnitte „Was gebaut wird“, „Sichtbare Änderung“ (falls vorhanden), „Fertig, wenn“ (aus Definition of Done) und „Bedenken“ (aus Kritische Anmerkungen).
- **AC-5:** Given die Briefing-Karte / When der PO auf „Ganzes Briefing zeigen“ klickt / Then steht der volle Briefing-Text ohne Datei-Kopfdaten auf der Karte, und „Nur Zusammenfassung“ führt zurück.
- **AC-6:** Given die Briefing-Datei fehlt, ist leer oder ihr Rechner antwortet nicht / When die Karte erscheint / Then steht dort ein Satz, warum das Briefing fehlt, und der Freigabe-Knopf bleibt benutzbar.

## Was darf sich nicht ändern

- Abgelegte Entscheidungen mit JSON-Grundlage (#1297) sehen aus und verhalten sich wie bisher.
- Freigaben ohne Briefing sehen aus wie bisher; der Freigabe-Knopf sendet weiter `approved`, die Eingabetaste löst ihn nicht aus.

## Manuelle Test-Schritte

1. Keine; alle Kriterien sind automatisiert. Fensterbeleg nur, wenn der iMac ohnehin entsperrt ist.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_cockpit_briefing_karte_1344.py`: Label-Meldung (AC-1/2), Stapel (AC-3), Kartenmodell (AC-4/5/6) über node

## Scope

Nur die Freigabe „approved“. Höchstens 5 Dateien App-Code, rund 100 Zeilen. Nicht dabei: andere Entscheidungskarten, rechte Spalte „Betroffene Tickets“, Aufräumen (#1345).

## Definition of Done

Die neuen Tests und die bestehenden Cockpit-Tests sind grün, die Version ist veröffentlicht und auf dem MacBook Pro eingeschaltet.

## Test Plan

`tests/test_cockpit_briefing_karte_1344.py` prüft AC-1 bis AC-3 an Meldung und Stapel, AC-4 bis AC-6 am Kartenmodell über node; danach laufen alle Cockpit-Tests.
