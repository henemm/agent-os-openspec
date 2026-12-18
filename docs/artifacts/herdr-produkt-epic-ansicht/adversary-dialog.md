# Adversary Dialog — herdr-produkt-epic-ansicht
Spec: docs/specs/fast/herdr-produkt-epic-ansicht-1137.md
Datum: 2026-12-18 08:53

## Checkliste
- [x] **AC-1:** Given Lagebild-Daten mit Epics aus zwei Repos und Sitzungskarten / When die Ansicht „Produkte“ berechnet wird / Then liefert sie je Produkt (Repo-Name) einen Block, darin je Epic eine Zeile mit Epic-Nummer, Titel und Fortschritt „N von M fertig“ (N = Zeilen im Zustand `fertig`, M = alle Zeilen des Epics), darunter die Sitzungen, die zu einer Zeile dieses Epics gehören.
- [x] **AC-2:** Given eine Sitzung, die zu keinem Epic gehört (Einzelaufgabe, Gespräch, Epic fehlt in der Datei) / When die Ansicht berechnet wird / Then steht ihre Karte direkt unter ihrem Produkt (Ordnername der Sitzung) ohne Epic-Ebene; ohne erkennbares Produkt unter „Ohne Produkt“.
- [x] **AC-3:** Given ein Epic ohne laufende Sitzung / When die Ansicht berechnet wird / Then erscheint es trotzdem mit Fortschritt und dem Hinweis, wie viele Aufgaben auf den PO warten (`wartet_auf_po`); Epics mit `ausfall` tragen den Hinweis „Ausfall“.
- [x] **AC-4:** Given mehrere Produkte und Epics / When sortiert wird / Then stehen Produkte und Epics mit Wartendem auf den PO zuerst (Sitzung mit Rückfrage/Freigabe oder `wartet_auf_po`), danach nach Name bzw. Epic-Nummer; die Sortierung ist stabil und deterministisch.
- [x] **AC-5:** Given die Lagebild-Datei fehlt, ist unlesbar oder veraltet / When die Ansicht „Produkte“ gewählt ist / Then zeigt sie dieselben Hinweise wie das Lagebild („Kein Lagebild vorhanden“, „Lagebild nicht lesbar“, „VERALTET, Stand vor N Min“, „Dienst steht, …“) und weiterhin alle Sitzungen nach Produkt, nur ohne Epic-Ebene; die Ansicht stürzt nie ab.
- [x] **AC-6:** Given die Spalte / When der Umschalter „Produkte“ geklickt wird / Then wechselt die Anzeige ohne Neustart, ein Klick auf eine Sitzungskarte fokussiert wie bisher die Sitzung; „Tickets“ zeigt unverändert Gruppen, „N weitere Sitzungen“ und Lagebild.

## Dialog

### Runde 1
**Adversary:** Alle 6 ACs gegen Diff und Randfälle geprüft (Node-Schnipsel, 56 Tests grün). AC-1 bis AC-6 belegt. Befunde: F001 LOW (Umschalter nur per Quelltext-Regex getestet, kein Render-Test), F002 LOW („Ohne Produkt“ alphabetisch einsortiert), F003 LOW (Sitzung in mehreren Epics nur im gewählten), F004 LOW (Epic ohne Titel zeigt leeren Titel).
Code reference: core/herdr-app/openspec-tickets/produkte.js:19
Code reference: core/herdr-app/openspec-tickets/produkte.js:38
Code reference: core/herdr-app/openspec-tickets/produkte.js:47
Code reference: core/herdr-app/openspec-tickets/main.js:111
Code reference: core/herdr-app/openspec-tickets/lagebild.js:74
**Implementierer:** F001: im Testgerüst gibt es keinen Renderer; Umschaltlogik durch `herdr-app check` und Echt-Durchlauf in /60-validate abgedeckt. F002–F004 bewusst, konsistent mit Spec und Ansicht „Tickets“.

### Runde 2
**Adversary:** F001 herabgestuft auf Hinweis (kein Render-Gerüst vorhanden, `herdr-app` kennt nur check/shot/status gegen das Fenster). Umschalt-Logik main.js:105-170 erneut geprüft: Standardansicht „Tickets“, beide Zweige, Lagebild und „weitere“ nur in Tickets, ein einziges run("pane.focus"). Kein Fehler gefunden.
Code reference: core/herdr-app/openspec-tickets/main.js:14
Code reference: core/herdr-app/openspec-tickets/main.js:119
**Implementierer:** keine Änderung nötig.

## Herkunft der Vorbedingungen

Keine Vorbedingungen aus fremden Quellen; Eingaben sind erfundene Lagebild-Daten in den Tests.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:0c09de40faff93949662ca0467921acab5b174a7d02c16a006cea56efc7a50f9  core/herdr-app/openspec-tickets/lagebild.js
- sha256:9543d62999753e7000d68cb1fa2b41c84d03c836f332dc21920d202eac254be9  core/herdr-app/openspec-tickets/main.js
- sha256:13faa307f3838b249f63a65cc343d5a96782b1832c7b13b8b6bd1bcbc3c86932  core/herdr-app/openspec-tickets/produkte.js

## Prüfbasis

- base: 27da0633e06c7c8795fd53d15814f1e5eea9f976
- blob:afe50680b1b94310777883f63f6b6212cf535771  core/herdr-app/openspec-tickets/lagebild.js
- blob:15e4648338f32ad566c1f6f3aea559128453a8b7  core/herdr-app/openspec-tickets/main.js
- blob:2fc1bc977f6b72133552328aebcc801702899efd  core/herdr-app/openspec-tickets/produkte.js
- fp:5fc8add2eed3af9d28291c18825c7257ead9b7358d09b996dcb3a660aba410c0  core/herdr-app/openspec-tickets/lagebild.js
- fp:0485ec7d0a347e5e5a76c332d75bc2cff0fcaab6c258cd309dfb65a08cfb109a  core/herdr-app/openspec-tickets/main.js
- fp:14f35d58866559e24e1b7c9af618dae22ae3be5875a7d104d9004bc7433822d4  core/herdr-app/openspec-tickets/produkte.js
