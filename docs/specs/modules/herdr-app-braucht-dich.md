---
entity_id: herdr-app-braucht-dich
type: module
created: 2026-12-17
updated: 2026-12-17
status: retired
version: "1.0"
tags: [herdr-app, issue-1172]
workflow: feat-1172-braucht-dich
---

# Liste „Braucht dich“ in der Herdr-App

> **Entfernt mit #1240 (PO, 18.12.2026):** kein Mehrwert neben der Leiste „Projekte“. Nur noch Archiv.

## Approval

- [ ] Approved

## Purpose

Der Nutzer sieht in der Herdr-App an einer Stelle alles, was auf ihn wartet, über alle verbundenen Rechner, und kann direkt dort antworten. Die Liste sitzt als obere Hälfte der rechten Spalte (320 px) über den Ticket-Karten. PO-Entscheidung 2026-12-17: Entwurf A „Spalte rechts“ (verworfen: B „eigene Seite“ und „beides verbinden“).

Hintergrund: `docs/context/feat-1172-braucht-dich.md`.

## Source

- **File:** `core/herdr-app/braucht-dich/modell.js`, `core/herdr-app/braucht-dich/main.js`, `scripts/herdr_app_braucht_dich.py`
- **Identifier:** Mod `braucht-dich` (reine Modellfunktionen, View) und Skript `herdr_app_braucht_dich.py` mit `einrichten | entfernen | status`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| terminals(), agents(), machines() der App | API | Live-Daten je Sitzung und Rechner (Adresse, Zustand, Zug, Bericht, Labels, since, Erreichbarkeit) |
| hc read, hc get, hc send, hc keys | CLI | Wortlaut des Dialogs und der Fußzeile, Prüfung und Zustellung der Antwort |
| `scripts/herdr_app_leiste.py` | Modul | Nur importiert: `lies`, `app`, `umschalten`, `schreibe`, `gezeigtes_layout`; nicht verändert |
| layouts/openspec.json, mods/openspec-tickets/installation.json | Datei | Ausgangslayout und Ort der Lagebild-Datei, nur gelesen |
| lagebild.json (`wartet_auf`) | Datei | Zahl der aufgehaltenen Tickets |
| #1176 (`core/hooks/herdr_needs_you.py`) | Konvention | Meldet Warten auf den PO als `blocked` mit Text; nur gelesen, nicht verändert. Ohne #1176 gilt die Fußzeile vom Bildschirm |
| footer_gate.py | Konvention | Festes Format der Fußzeile (`❗ Du`, `⏳ Läuft noch`, `✅ Erledigt`) |
| herdr-app (`herdr-app check`) | extern | Prüfung des abgeleiteten Layouts |
| theme() | API | Alle Farben stammen daraus |
| docs/bedienung.md, CHANGELOG.md | Doku | Bedienung, Änderungsprotokoll |
| node, pytest | Werkzeug | Tests von Modell und Skript |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/herdr-app/braucht-dich/modell.js | CREATE | Reine Funktionen: Arten, Fragetexte, Zusammenfassen, Reihenfolge, Ausgeblendet (~115 Zeilen) |
| core/herdr-app/braucht-dich/main.js | CREATE | Zeichnung, Klick, Senden mit Prüfung und Sperre (~95 Zeilen) |
| core/herdr-app/braucht-dich/mod.json | CREATE | Modkennung |
| scripts/herdr_app_braucht_dich.py | CREATE | einrichten, entfernen, status (~40 Zeilen) |
| tests/test_herdr_app_braucht_dich_1172.py | CREATE | Modell über node, Skript gegen Wegwerf-Ordner |
| docs/bedienung.md | MODIFY | Ein Absatz zur Liste |
| CHANGELOG.md, Versionsangaben | MODIFY | Eintrag und Version |

Unverändert bleiben alles unter `core/herdr-app/openspec-tickets/`, `scripts/herdr_app_leiste.py`, Asks sowie die Dateien von #1150, #1176, henemm-infra#769 und #770.

### Estimated Changes

- Files: 7
- LoC: höchstens 250 Zeilen App-Code (Modell ~115, Zeichnung ~95, Skript ~40)

## Implementation Details

### Einträge und Arten (ohne Modell)

Ein Eintrag entsteht (1) bei Zustand `blocked`: meldet ihn das Plugin (`report.app=openspec`, #1176), ist `msg` der Text der Fußzeile (`<Schritt> — <warum>`, ohne Auszeichnung, höchstens 100 Zeichen), es gibt dann keinen Dialog; sonst ist ein Dialog offen. (2) Für Rechner ohne #1176 bei beendetem Zug (`idle`/`done`) durch die Fußzeile `❗ Du: …` auf dem Bildschirm oder, wenn keine Fußzeile lesbar ist, durch `openspec.turn=du`. Meldung und lesbare Fußzeile haben Vorrang vor dem Label; nur Claude-Sitzungen ohne Teilagenten. Quellen: offener Dialog (`report.kind=question` mit `msg` `answer: <Frage> (<Antwort> · <Antwort>)`, „(Recommended)“ = empfohlen; `kind=permission` mit `approve <Werkzeug>: <Inhalt>`; Nummern und Beschreibungen aus `hc read <address> --json`), Fußzeile der letzten Antwort eines beendeten Zugs (`hc read --lines 100 <address> --json`, einmal je Adresse und `turn`, nur Text nach der letzten Eingabe des PO) und Labels `openspec.*`.

| Art | Bedingung | Fragetext | Antwort |
|-----|-----------|-----------|---------|
| Freigabe | Schritt `approved`/`go`, ohne lesbare Fußzeile `turn=du` und `next=approved` | `Anforderungen für „<Titel>“ freigeben?` (bei `go`: `Ergebnis für „<Titel>“ freigeben?`) | Knopf „Freigeben“ sendet genau dieses Wort |
| Ausnahme | Schritt `override` | `Einmalig am Prüfschritt vorbei?` | „Freigeben“ sendet `override` |
| Gerätetest | Schritt enthält „Test möglich“ | das Warum der Fußzeile | „Freigeben“ sendet `jetzt ist ein Test möglich` |
| Auswahl | Dialog mit Antworten | Frage aus dem Bericht | je Antwort eine Zeile, „empfohlen“ |
| Erlaubnis | `kind=permission` | `Darf die Sitzung <Werkzeug> benutzen: <Inhalt>?` | Antworten vom Bildschirm |
| Frage | übriges `❗ Du`, `turn=du` ohne Fußzeile, Dialog ohne Antworten | Warum bzw. Frage; ohne beides der Titel der Sitzung; bei Mehrfachfragen die erste Frage | „Andere Antwort …“, bei offenem Dialog nur „Öffnen“ |

Unter dem Knopf steht immer `Sendet „<Wort>“ an diese Sitzung`. Aufgeklappt (ein Eintrag zugleich, anfangs keiner) steht das Warum als Zusammenhang. Freigabe, Ausnahme und Gerätetest zeigen „Freigeben“, „Andere Antwort …“ und „Öffnen“; eine Frage ohne offenen Dialog zeigt „Andere Antwort …“ und „Öffnen“. „Öffnen“ springt zur Sitzung. Jeder Eintrag zeigt Art, Wartezeit, Fragetext und darunter Projekt, Ticket und Rechner; der Kopf zeigt „Braucht dich“, die Zahl der Einträge und „alle Rechner“.

### Reihenfolge und „hält N auf“

N = wartende Sitzungen des Eintrags plus offene Lagebild-Zeilen, deren `wartet_auf` (`repo#N`) eines seiner Tickets nennt; sichtbar ab 2. Reihenfolge: N absteigend, dann längste Wartezeit. Der Ort der Lagebild-Datei steht in `mods/openspec-tickets/installation.json`; fehlt sie, zählen nur Sitzungen.

### Zusammenfassen

Nur Auswahl und Frage, bei gleichem Projekt, gleichem Fragetext und gleichen Antworten nach Vereinheitlichung (Leerraum, Groß/Klein, Satzzeichen). Sinngleiche, anders formulierte Fragen bleiben getrennt. Freigabewörter (Freigabe, Ausnahme, Gerätetest) und Erlaubnis werden nie zusammengefasst, jede gilt nur für ihre Sitzung. Die Antwort geht an jede Sitzung einzeln mit eigener Prüfung; scheitert eine, bleibt der Eintrag nur für diese.

### Antworten

- Unmittelbar vor dem Senden `hc get <address> --json`: Zustand, `turn` und `msg` müssen gleich sein, sonst „Hat sich erledigt“ und es wird nichts gesendet.
- Text: `hc send --json <address> <Text>` ohne `--force` (wartet auf einen angefangenen Entwurf). Nur wenn die Prüfung `blocked` mit `app=openspec` und gleicher `msg` bestätigt, mit `--force`: `hc` weist sonst jedes `blocked` ab, und ein Dialog, den die Eingabe treffen könnte, ist dann nicht offen. Bei einem echten Dialog nie Text und nie `--force`. Auswahl: Nummer per `hc keys`, bei noch offenem Dialog danach `enter` (Ablauf wie Asks `main.js`).
- Mehrere Fragen in einem Dialog (Reiterleiste `←  ☐ …  →`): nur „Öffnen“. „Andere Antwort …“ gibt es bei keinem offenen Dialog, dort „Öffnen“; auch ein Dialog ohne lesbare Antworten zeigt nur „Öffnen“.
- Während des Sendens sind die Knöpfe gesperrt, Doppelklick sendet einmal. Misserfolg: „Nicht angekommen“, der Eintrag bleibt.
- Keine Vorauswahl, kein „alles freigeben“. Kein Befehl der App zum Antworten (kein `nextCommand`, kein geteilter Wert, der eine Antwort auslöst); nur Klick und Eingabe im Feld.
- Eine Nachricht aus einer anderen Sitzung kommt mit `<hc from=…>` an und löst keine Freigabe aus. Die Nachricht aus der Erweiterung muss ohne diesen Vermerk ankommen; das ist per pytest nicht belegbar (siehe Definition of Done). Wer absichtlich ohne Absender sendet, konnte das schon vorher.

### Verschwinden, Rechner, Ausgeblendet, Leer

- Verschwinden beim nächsten Zeichnen, sobald Dialog weg, Label nicht mehr `du`, neuer Zug oder Sitzung geschlossen.
- Rechner mit `layout = unavailable`: letzte Einträge ausgegraut mit Alter, ohne Antwortknöpfe, mit dem Text „Rechner nicht erreichbar“; nie stillschweigend weg.
- Zeile `N ausgeblendet: a pausiert, b fertig, c läuft noch, d unklar`, Nullteile entfallen. pausiert = `turn=wartet`; läuft noch = `working`, `turn=claude` oder `⏳`; fertig = `✅`; unklar = alles andere. Klick klappt die Namen auf, Klick auf einen Namen springt zur Sitzung.
- Leere Liste: Kopf ohne Zähler und die Zeile „Nichts wartet auf dich“.

### Skript (herdr_app_braucht_dich.py), HERDR_APP_HOME, sonst ~/.config/herdr-app

- einrichten: leitet `layouts/braucht-dich.json` (Titel „Braucht dich“) aus `layouts/openspec.json` ab: Der Block `openspec-tickets` wird zur Spalte 320 px aus `braucht-dich` und `openspec-tickets`, je halbe Höhe, beide scrollen für sich. Asks fehlt in diesem Layout, bleibt aber installiert. Kopiert den Mod nach `mods/braucht-dich` samt `installation.json` (vorher gezeigtes Layout). Vorher prüft `herdr-app check` eine Kopie in einem Wegwerf-Ordner; schlägt er fehl, ändert sich nichts, Exit 1. Fehlt `layouts/openspec.json` oder darin der Block `openspec-tickets`, bricht es ohne Änderung mit dem Hinweis ab, zuerst die Ticket-Spalte einzurichten, Exit 1. Fremde gleichnamige Dateien (ohne `installation.json`) werden nicht überschrieben: Abbruch ohne Änderung, Exit 1.
- entfernen: schaltet auf das vorher gezeigte Layout zurück, löscht nur `layouts/braucht-dich.json` und `mods/braucht-dich`; ohne `installation.json` nichts; zweimal ist harmlos.
- status: eingerichtet ja/nein, gezeigtes Layout.
- Bedienung: Der Nutzer sagt Claude „Richte die Liste Braucht dich in der Herdr-App ein“ bzw. „Entferne …“ (docs/bedienung.md).

### Verworfene Alternativen

Eigene Seite über dem Gespräch (Entwurf B); ein App-Befehl zum Antworten (von außen aus einer Sitzung aufrufbar, würde den Absender-Vermerk umgehen).

## Expected Behavior

- **Input:** Live-Daten der App je Rechner; beim Skript ein Unterbefehl und HERDR_APP_HOME.
- **Output:** Liste der wartenden Einträge mit Antwortknöpfen; Skript legt Layout und Mod an oder entfernt sie.
- **Side effects:** Antworten gehen per `hc send`/`hc keys` an genau die Sitzung des Eintrags, nur auf Klick oder Eingabe des PO. Das Skript schreibt nur `layouts/braucht-dich.json` und `mods/braucht-dich`.

## Known Limitations

- Fragen im Fließtext ohne Fußzeile, Label oder Dialog erscheinen nicht als Eintrag, stehen aber unter „unklar“.
- Nur Claude-Sitzungen.
- Die ausgegrauten Einträge eines nicht erreichbaren Rechners gelten bis zum Neustart der App.
- Bei vielen Einträgen ist die obere Hälfte der Spalte voll; die Ticket-Karten behalten ihre halbe Höhe (Abweichung vom Entwurf, weil die App feste Anteile verteilt).
- Layout-Kopie und Mod folgen Updates erst nach erneutem Einrichten.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Beleg Absender-Vermerk: Eine Nachricht aus der Erweiterung kommt an einer echten Claude-Sitzung ohne `<hc from=…>` an (App-Version notiert); Beleg-Artefakt unter `docs/artifacts/feat-1172-braucht-dich/`. Scheitert der Nachweis, wird nicht ausgeliefert, der PO bekommt den Befund.
- [ ] Beleg Durchlauf in der laufenden App mit erfundenen Sitzungen auf mehreren Rechnern: je Rechner eine wartende Sitzung, Antwort kommt an, Eintrag verschwindet, zwei gleiche Fragen ergeben einen Eintrag; Bilder und Protokoll unter `docs/artifacts/feat-1172-braucht-dich/`
- [ ] Der Änderungsvergleich zeigt keine Änderung unter `core/herdr-app/openspec-tickets/`, an `scripts/herdr_app_leiste.py`, an Asks oder an Dateien von #1150, henemm-infra#769 und #770
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given Sitzungen im Schritt `approved`, `go`, `override` und „Test möglich“ / When das Modell die Einträge bildet / Then erscheinen Art, Fragetext und Antwortwort wörtlich wie in der Tabelle (Freigabe, Ausnahme, Gerätetest)
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_freigabearten_und_fragetexte
- **AC-2:** Given ein Dialog mit Antworten (eine empfohlen), eine Erlaubnis, eine Frage ohne Antworten und `turn=du` ohne Fußzeile / When Einträge gebildet werden / Then entstehen Auswahl, Erlaubnis und Frage mit den Fragetexten der Tabelle und „empfohlen“ an der richtigen Antwort
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_auswahl_erlaubnis_frage
- **AC-3:** Given Sitzungen mit Meldung des Plugins (`blocked`, `app=openspec`), auch bei widersprechendem Label, mit Fußzeile `❗ Du` (auch ohne Label), mit `✅` trotz Label `du`, nur Label und nur Dialog, sowie eine Fußzeile vor der letzten Eingabe des PO / When Einträge gebildet werden / Then zählt jede Quelle einmal je (Adresse, `turn`), die Meldung ergibt dieselbe Art wie die Fußzeile und keinen Dialog, Meldung und Fußzeile gehen dem Label vor und die veraltete Fußzeile zählt nicht
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_quellen_fusszeile_label_dialog
- **AC-4:** Given Einträge mit unterschiedlich vielen wartenden Sitzungen und Lagebild-Zeilen mit `wartet_auf` / When sortiert wird / Then steht N absteigend vorn, bei Gleichstand die längste Wartezeit, „hält N auf“ erscheint erst ab 2, und ohne Lagebild-Datei zählen nur Sitzungen
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_reihenfolge_und_haelt_auf
- **AC-5:** Given zwei Sitzungen im Projekt kassenbuch mit gleicher Frage (nur Groß/Klein und Satzzeichen verschieden) und gleichen Antworten, eine sinngleiche anders formulierte Frage und zwei Freigaben im Projekt wetterfrosch / When zusammengefasst wird / Then ergeben die zwei gleichen Fragen einen Eintrag, die anders formulierte bleibt getrennt und die Freigaben bleiben zwei Einträge
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_zusammenfassen_und_freigaben_nie
- **AC-6:** Given ein zusammengefasster Eintrag und ein Stub für `hc` / When geantwortet wird / Then wird je Sitzung einzeln geprüft und gesendet, und scheitert eine, bleibt der Eintrag nur für diese
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_zusammengefasst_antwort_je_sitzung
- **AC-7:** Given ein Eintrag, dessen Sitzung sich laut `hc get` in Zustand, `turn` oder `msg` geändert hat / When geantwortet wird / Then erscheint „Hat sich erledigt“ und `hc send` und `hc keys` werden nicht aufgerufen; bei unverändertem Zustand wird einmal gesendet
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_pruefung_direkt_vor_dem_senden
- **AC-8:** Given ein Texteintrag und ein Auswahleintrag / When geantwortet wird / Then lautet der Aufruf `hc send --json <address> <Text>` ohne `--force`, bei `blocked` mit `app=openspec` mit `--force`, bei einem echten Dialog nie Text, sondern die Nummer per `hc keys` und bei noch offenem Dialog danach `enter`
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_aufrufe_beim_antworten
- **AC-9:** Given ein laufendes Senden / When der Nutzer ein zweites Mal klickt / Then sind die Knöpfe gesperrt und es wird genau einmal gesendet
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_sperre_gegen_doppelklick
- **AC-10:** Given ein Stub, dessen `hc send` fehlschlägt / When geantwortet wird / Then erscheint „Nicht angekommen“ und der Eintrag bleibt
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_misserfolg_nicht_angekommen
- **AC-11:** Given ein Dialog mit Reiterleiste `←  ☐ …  →` sowie ein offener Auswahl- und Erlaubnis-Dialog / When die Knöpfe gebildet werden / Then gibt es bei Mehrfachfragen nur „Öffnen“ und bei Auswahl und Erlaubnis kein „Andere Antwort …“, sondern „Öffnen“
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_mehrfachfragen_nur_oeffnen
- **AC-12:** Given der Quelltext des Mods und seine mod.json / When er geprüft wird / Then enthält er kein `nextCommand`, keinen Befehl und keinen geteilten Wert, der eine Antwort auslöst, und `herdr-app check` ist grün (Test übersprungen ohne herdr-app)
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_kein_befehl_zum_antworten
- **AC-13:** Given einen Eintrag, bei dem Dialog, Label `du`, Zug oder Sitzung nicht mehr gelten / When neu gezeichnet wird / Then ist der Eintrag weg
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_verschwinden
- **AC-14:** Given ein Rechner mit `layout = unavailable` und Einträgen von zuvor / When gezeichnet wird / Then bleiben sie ausgegraut mit Alter und „Rechner nicht erreichbar“, ohne Antwortknöpfe
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_rechner_nicht_erreichbar
- **AC-15:** Given ruhende Sitzungen mit `turn=wartet`, `working`, `turn=claude`, `⏳`, `✅` und unbekanntem Wort / When die Zeile gebildet wird / Then lautet sie `N ausgeblendet: a pausiert, b fertig, c läuft noch, d unklar` mit entfallenden Nullteilen, das unbekannte Wort zählt als unklar
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_ausgeblendet_zeile
- **AC-16:** Given keine wartende Sitzung / When gezeichnet wird / Then zeigt der Kopf keinen Zähler und die Zeile lautet „Nichts wartet auf dich“
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_leere_liste
- **AC-17:** Given ein Wegwerf-Ordner (HERDR_APP_HOME) mit openspec.json und ein Stub herdr-app / When einrichten läuft (auch mit fremden gleichnamigen Dateien, ohne openspec.json und mit fehlschlagendem check) / Then entsteht `layouts/braucht-dich.json` mit Titel „Braucht dich“ und der Spalte 320 px aus beiden Blöcken ohne Asks, in den drei Fehlerfällen Abbruch ohne Änderung mit Exit 1
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_einrichten_und_fremde_dateien
- **AC-18:** Given ein eingerichteter Zustand / When entfernen (auch zweimal) läuft / Then ist der Ausgangszustand wiederhergestellt und nur `layouts/braucht-dich.json` und `mods/braucht-dich` sind gelöscht
  - Test: tests/test_herdr_app_braucht_dich_1172.py::test_entfernen_stellt_ausgangszustand_her

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):
- `pytest tests/test_herdr_app_braucht_dich_1172.py` (Modell über node, Skript gegen Wegwerf-Ordner und Stub herdr-app, Stub für `hc`)

Beleg außerhalb von pytest: siehe Definition of Done (Absender-Vermerk und Durchlauf in der laufenden App), Artefakte unter `docs/artifacts/feat-1172-braucht-dich/`.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Additiver Mod mit Einrichtungsskript nach dem Muster der Ticket-Spalte, ohne Eingriff in bestehende Architektur; die Layoutwahl (Entwurf A) ist eine PO-Entscheidung dieses Tickets.

## Changelog

- 2026-12-17: Initial spec created
- 2026-12-17: Meldung aus #1176 als Quelle aufgenommen, Senden dorthin
