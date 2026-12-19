---
entity_id: feat-1278-klassisch-ticketleiste
type: feature
created: 2026-12-19
updated: 2026-12-19
status: draft
version: "1.0"
tags: [herdr-app, leitstand, cockpit]
---

# Ticket-Leiste in der Ansicht „Klassisch“ (#1278)

## Approval

- [ ] Approved

## Purpose

In „Klassisch“ sieht der PO links die Sitzungen und daneben die geöffnete Sitzung, aber nicht, worum es in ihrem Ticket geht.
Eine rechte Leiste zeigt das Ziel in Alltagssprache und so viel dazu, dass er das Ticket verstehen und bewerten kann.

Grundlage ist der vom PO am 19.12.2026 freigegebene Entwurf („Ja, so bauen“, Bilder `entwurf-c-*` und `zustaende2-*` in
`docs/artifacts/feat-1278-klassisch-ticketleiste/`, Wortlaut im Entscheidungskommentar von #1278).

## Source

- **File:** `core/herdr-app/openspec-cockpit/main.js`, `core/herdr-app/openspec-cockpit/issue.js`, `scripts/herdr_app_cockpit.py`
- **Identifier:** `OpenspecCockpit` (neuer Teil `ticket`), `ausIssue`, `abgeleitetes_layout`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| #1264 (`issueRepos`, `issueSuche`) | vorhanden | Ort des Issues je Projekt, auch für „The Wild“ |
| #1261 (`issue.js`, `issueLaden`) | vorhanden | Abfrage, Epic, letzter Stand; wird wiederverwendet, keine zweite Fassung |
| #1269, #1265 | vorhanden (Stand 4.90.0) | ändern dieselbe Datei `main.js`; `issueLaden` kennt seit #1265 neben „Entscheidungen“ auch den Backlog (`blIssue`), die neue Leiste wird der dritte Fall dort. Bau erst nach Freigabe der Cockpit-Dateien durch den Leitstand |
| #1283 | parallel | schreibt die Zusammenfassung ins Issue (Form maßgeblich dort, abgeglichen mit dessen Spec vom 19.12.2026); ohne sie zeigt die Leiste den Hinweis aus AC-3 |
| #1284 | danach | trägt die Zusammenfassung in alle offenen Issues nach |

## Scope

- **Affected Files:** `core/herdr-app/openspec-cockpit/issue.js`, `core/herdr-app/openspec-cockpit/main.js`,
  `scripts/herdr_app_cockpit.py`, `tests/test_herdr_app_ticketleiste_1278.py` (neu), `docs/bedienung.md`, CHANGELOG, Version
- **Estimated Changes:** rund 140 Zeilen App-Code in 3 Dateien
- **Nicht im Scope:** Zusammenfassungen schreiben (#1283) oder nachtragen (#1284), die Leiste in „Entscheidungen“ umgestalten,
  Issues in der Leiste bearbeiten, Entwurfsbilder in der neuen Leiste, ein Modellaufruf in der App.

## Implementation Details

**Form der Zusammenfassung im Issue-Text** (Vertrag mit #1283 und #1284; maßgeblich ist `docs/specs/fast/issue-1283-ticket-zusammenfassung.md`), höchstens einmal je Issue, bei #1283 am Anfang des Textes:

```
<!-- openspec-zusammenfassung v1 -->
## Zusammenfassung

**Ziel:** Ein bis zwei Sätze.

**Warum:** Ein bis zwei Sätze.

**Was sich ändert:**
- höchstens drei Punkte

**Nicht dabei:** Ein Satz; „Nichts Besonderes.“ ist erlaubt.
<!-- /openspec-zusammenfassung -->
```

Die Überschrift „## Zusammenfassung“ gehört zum Block und wird nicht angezeigt. „Nichts Besonderes.“ wird wie jeder andere Text gezeigt.

1. **Lesen (`issue.js`, rein):** `ausIssue` liefert zusätzlich `kurz: { ziel, warum, aendert: [], nicht } | null`. `null`, wenn der Block fehlt,
   nicht geschlossen ist oder kein Ziel enthält. Fehlen andere Teile, bleiben nur diese leer und ihre Überschrift entfällt. Mehr als drei
   Punkte werden auf drei gekürzt. Vor `worumUndZiel` wird der ganze Block samt Überschrift entfernt, damit „Entscheidungen“ unverändert bleibt.
2. **Aufteilung (`herdr_app_cockpit.py`):** `arbeit` bekommt als drittes Kind den Block `leitstand-ticket`, 340 px breit, `props.teil: "ticket"`.
3. **Gewählte Sitzung:** die Sitzung zu `focused().terminal`. Ist gerade keine fokussiert (Cursor im Eingabefeld), bleibt die zuletzt
   gewählte, solange es sie gibt. Ihr Ticket und Issue-Ort kommen aus `issueVon`.
4. **Laden:** `issueLaden` bekommt neben Frage (Entscheidungen) und Backlog-Wahl einen dritten Fall: die gewählte Sitzung in „Klassisch“. Takte und Fristen bleiben: höchstens einmal je
   Minute, nach einem Fehler nach 15 Sekunden, nur bei sichtbarem Fenster und sichtbarer Leiste. Der Schlüssel je Issue verhindert,
   dass eine späte Antwort beim falschen Ticket landet.
5. **Zeigen, von oben:** Kopf „Ticket dieser Sitzung“ und „Ausblenden“ · Ziel (groß) · Warum · Was sich ändert · Nicht dabei · Trennlinie ·
   Nummer, Projekt, Titel, „Ganzes Issue öffnen“ · Epic mit Balken · Letzter Stand. Reicht die Höhe nicht, rollt die Leiste. Bausteine, die
   es in `kontext` gibt (Nummer und Titel, Epic, letzter Stand, Lagetexte), werden gemeinsam genutzt.
6. **Ein- und Ausblenden:** Eine reine Funktion entscheidet aus gemerkter Wahl, Fensterbreite und „trotzdem zeigen“. Unter 1200 px weicht
   die Leiste von selbst; „Ticket zeigen“ holt sie auch dann, bis „Ausblenden“ geklickt oder das Fenster wieder breit wird. Das automatische
   Weichen ändert die gemerkte Wahl nicht. Den Knopf zeichnet der Kopf, nur in „Klassisch“ und nur bei ausgeblendeter Leiste. Geschaltet
   wird mit `layout.show` und `layout.hide`, nur bei einem Wechsel.

**Erster Schritt beim Bau:** in einer abgetrennten App prüfen, ob `layout.hide` in der verschachtelten Zeile die Breite freigibt. Wenn nicht,
wird `layout.resize` auf 0 px geprüft; das sichtbare Verhalten (AC-5, AC-6) bleibt in jedem Fall das Ziel.

**Verworfene Alternativen:** Auszug per Regel (verständlich bei 7 von 22 echten Issues), die ausführliche Leiste aus „Entscheidungen“
(Ziel erst in der Mitte), die ganz kurze Fassung. Alle drei sind seit der PO-Entscheidung vom 19.12.2026 verworfen. Keine ADR ist betroffen.

## Neue sichtbare Texte (wörtlich, vom PO freigegeben)

„Ticket dieser Sitzung“, „Ausblenden“, „Ticket zeigen“, „Warum“, „Was sich ändert“, „Nicht dabei“, „Diese Sitzung gehört zu keinem Ticket.“,
„Claude hat dieses Ticket noch nicht zusammengefasst.“ Alle übrigen Texte gibt es schon in „Entscheidungen“.

## Expected Behavior

- **Input:** gewählte Sitzung, Issue aus GitHub, gemerkte Wahl, Fensterbreite
- **Output:** die Leiste rechts in „Klassisch“ oder der Knopf „Ticket zeigen“ oben rechts
- **Side effects:** Die Wahl wird im vorhandenen Merker des Leitstands gespeichert. Je gezeigtem Ticket höchstens eine GitHub-Abfrage je Minute
  (nach einem Fehler alle 15 Sekunden).

## Known Limitations

- Bis #1283 und #1284 fertig sind, steht bei den meisten Tickets „Claude hat dieses Ticket noch nicht zusammengefasst.“
- Wer die App schon eingerichtet hat, bekommt die Leiste erst mit erneutem Einrichten; das macht Claude bei der Auslieferung.

## Test Plan

- Reine Logik über node und Einrichter gegen Wegwerf-Ordner: `tests/test_herdr_app_ticketleiste_1278.py`.
- Vorhandene Tests zu #1229, #1257, #1261 und #1264 bleiben grün.
- Durchspielen in einer abgetrennten App mit eigenem Kern und erfundenen Daten, hell und dunkel, von Claude mit echten Maus- und
  Tastenereignissen; ein Bild je Zustand als Beleg im Issue.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test oder den automatisierten Durchlauf belegt
- [ ] Die Leiste ist veröffentlicht, auf dem MacBook Pro eingeschaltet und im echten Fenster angesehen, auch mit einem Ticket aus „The Wild“
- [ ] `docs/bedienung.md` beschreibt die Leiste, Ausblenden und schmales Fenster
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given eine Sitzung mit zusammengefasstem Ticket / When sie in „Klassisch“ gezeigt wird / Then stehen rechts in dieser Reihenfolge Ziel, Warum, Was sich ändert, Nicht dabei, Nummer mit Projekt und Titel, Epic mit Fortschritt und letzter Stand, und ein Klick auf „Ganzes Issue öffnen“ öffnet das Issue.
  - Test: `tests/test_herdr_app_ticketleiste_1278.py::test_zusammenfassung_gelesen`, Durchlauf Bild „Ticket“
- **AC-2:** Given zwei Sitzungen mit verschiedenen Tickets / When der PO von einer zur anderen wechselt oder in das Eingabefeld unten klickt / Then zeigt die Leiste immer das Ticket der gezeigten Sitzung und nie Inhalte des vorigen.
  - Test: `tests/test_herdr_app_ticketleiste_1278.py::test_gewaehlte_sitzung`, Durchlauf Bild „Wechsel“
- **AC-3:** Given ein Ticket ohne oder mit unvollständiger Zusammenfassung / When es gezeigt wird / Then steht ohne Ziel „Claude hat dieses Ticket noch nicht zusammengefasst.“ über Nummer, Titel, Epic und letztem Stand, und fehlende andere Teile lassen nur ihre Überschrift weg.
  - Test: `tests/test_herdr_app_ticketleiste_1278.py::test_zusammenfassung_fehlt_oder_unvollstaendig`
- **AC-4:** Given eine Sitzung ohne Ticket, ein nicht gefundenes Ticket oder GitHub ist nicht erreichbar / When sie gezeigt wird / Then sagt die Leiste genau das, und früher geladener Inhalt bleibt bei fehlender Verbindung mit „Stand von HH:MM.“ stehen.
  - Test: `tests/test_herdr_app_ticketleiste_1278.py::test_lagetexte`, Durchlauf Bilder „ohne Ticket“, „nicht gefunden“, „getrennt“
- **AC-5:** Given die Leiste ist sichtbar / When der PO „Ausblenden“ klickt / Then bekommt die Sitzung die volle Breite, oben rechts steht „Ticket zeigen“, und die Wahl gilt auch nach einem Neustart der App; „Ticket zeigen“ holt die Leiste zurück.
  - Test: `tests/test_herdr_app_ticketleiste_1278.py::test_sichtbarkeit`, Durchlauf Bild „ausgeblendet“ samt Neustart
- **AC-6:** Given ein Fenster unter 1200 px Breite / When „Klassisch“ erscheint / Then weicht die Leiste von selbst, „Ticket zeigen“ holt sie trotzdem, und im wieder breiten Fenster gilt die gemerkte Wahl unverändert.
  - Test: `tests/test_herdr_app_ticketleiste_1278.py::test_sichtbarkeit_schmal`, Durchlauf Bild „schmal“
- **AC-7:** Given der Einrichter läuft über einer Vorversion / When er fertig ist / Then hat „Klassisch“ Seitenleiste, Sitzung und Ticket-Leiste, das gezeigte Layout und eigene Tasten des PO bleiben, und Entfernen räumt alles auf.
  - Test: `tests/test_herdr_app_ticketleiste_1278.py::test_layout_mit_ticketleiste`
- **AC-8:** Given ein Issue mit Zusammenfassung / When es in „Entscheidungen“ als Kontext erscheint / Then zeigt die dortige Leiste dasselbe wie ohne den Zusammenfassungs-Block.
  - Test: `tests/test_herdr_app_ticketleiste_1278.py::test_entscheidungen_unveraendert`
