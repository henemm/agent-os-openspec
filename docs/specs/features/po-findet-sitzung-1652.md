---
entity_id: po-findet-sitzung-1652
type: feature
created: 2026-12-26
updated: 2026-12-26
status: draft
workflow: po-findet-sitzung-1652
version: "1.0"
tags: [herdr-app, cockpit, handoff, leitstand]
---

# PO findet jede Sitzung mit einem Klick (#1652)

## Approval

- [ ] Approved

## Purpose

Bittet Claude den PO um etwas in einer Sitzung, kommt er mit einem Klick dorthin: über den Verweis `http://sitzung/<repo>/<ticket>`, die Befehlssuche der Herdr-App oder die Karte im Cockpit. Das gilt auch nach Übergaben und für Sitzungen ohne Fenster. Grundlage ist Entwurf A (`docs/artifacts/po-findet-sitzung-1652/entwurf.html`).

## Source

- **File:** `core/herdr-app/openspec-cockpit/sitzung.js` (neu, reine Zuordnung), `link.js` (neu)
- **Identifier:** `waehleSitzung`, `handleLink`; `core/hooks/workflow.py::_handoff_same_start`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| Herdr-App Mod-Schnittstelle | extern | `link_handlers`, `palette`, `terminals()`, `terminal.peek`, `pane.focus`, `notify` |
| `scripts/herdr_app_cockpit.py` | module | liefert die Mods aus; `plugin_refresh.sync_cockpit` richtet nach Updates neu ein |
| `scripts/herdr_app_bild.py` | module | Vorbild für den Eintrag in `link_handlers` der Layouts |
| `core/hooks/herdr_app.py`, `herdr_bridge.py` | module | Start der Nachfolgerin, Labels |

## Scope

- **Affected Files:**

| File | Change | Inhalt |
|------|--------|--------|
| `core/herdr-app/openspec-cockpit/sitzung.js` | CREATE | Verweis lesen, Sitzung wählen, Suchliste bilden |
| `core/herdr-app/openspec-cockpit/link.js` | CREATE | Klick auf den Verweis |
| `core/herdr-app/openspec-cockpit/mod.json` | MODIFY | `link_handlers` |
| `core/herdr-app/openspec-cockpit/main.js`, `leiste.js`, `themen.js` | MODIFY | Suchliste schreiben, „Sitzung öffnen ›“ |
| `scripts/herdr_app_cockpit.py` | MODIFY | Dateiliste, Mod `openspec-sitzung`, Eintrag in den Layouts, `entfernen` |
| `core/hooks/workflow.py`, `herdr_app.py`, `herdr_bridge.py` | MODIFY | Übergabe vererbt Ticket und Namen |
| `core/hooks/leitstand_warte_hinweis.py` | MODIFY | Meldungstext |
| `core/agents/leitstand.md`, `.claude/agents/leitstand.md` | MODIFY | Verweis statt „in der Sitzung zu #N“ (Generat per `scripts/sync_cloud_agents.py`) |
| `docs/bedienung.md`, `changes/1652-po-findet-sitzung.md` | MODIFY/CREATE | Anleitung, Notiz |
| `tests/test_po_findet_sitzung_1652.py` | CREATE | Tests |

- **Estimated Changes:** 16 Dateien, ~+450/-30 LoC (davon Tests ~200)

## Implementation Details

**Verweis.** `link_handlers` der Cockpit-`mod.json`: `{"kind": "url", "pattern": "^http://sitzung/[A-Za-z0-9._-]+/[0-9]+/?$"}`. Die Regel wirkt nur, wenn `openspec-cockpit` in `link_handlers` der persönlichen Layouts steht; `einrichten` trägt das ein (auch ins Layout „Leitstand“), `entfernen` nimmt es zurück, fremde Einträge bleiben.

**Wahl der Sitzung (`sitzung.js`, ohne gpui/herdr, per node testbar):**
- Kandidaten: alle Rechner aus `terminals()`, nur `state == "live"`, ohne Teilagenten und ohne Label `openspec.nachfolge` (übergeben).
- Ticket: Label `openspec.ticket`, sonst `#N` am Anfang von Name oder `where`.
- Repo: GitHub-Ziel der Arbeitskopie wie im Cockpit, ersatzweise ein Ordnername im `cwd` (auch Arbeitsbaum), ohne Groß-/Kleinschreibung.
- Mehrere: zuerst die auf den PO wartende (`status == "blocked"` oder `openspec.turn == "du"`), sonst die jüngste (`created_ms`).

**Öffnen.** Mit Fenster wie `oeffnen` in `main.js` (Ansicht „Klassisch“, dann `pane.focus`), sonst `terminal.peek` mit der vollen Adresse (z. B. `imac/t12`). Keine Treffer: Meldung per `notify`, Ergebnis `handled`, nie Browser.

**Befehlssuche.** Die Kopfzeile des Cockpits (immer sichtbar) schreibt `mods/openspec-sitzung/mod.json` (`place: none`, `palette`): je Repo und Ticket ein Eintrag `{title: "Sitzung #N · Titel · Rechner · Zustand" (Zustand: „wartet auf dich“, „arbeitet“ oder „fertig“), group, words, command: "terminal.peek", args: {terminal}}`, Wahl wie oben. Nur bei geändertem Inhalt, nie während `checking()`. Die Cockpit-`mod.json` selbst wird zur Laufzeit nicht geändert.

**Cockpit-Karten.** „Jetzt gerade“ hat für laufende Sitzungen schon „öffnen ›“. Ohne direkten Sprung sind: die Karte unter „Braucht dich“ („Antworten“ führt bei offenem Thema nur zum Thema), die Zeilen „Mit dir zu klären“ und „Für dich entschieden“ sowie der Kopf der Themenansicht. Sie bekommen „Sitzung öffnen ›“, bei Themen nur, wenn die Wartestelle bekannt ist und lebt.

**Übergabe.**
- Direkt beim Start (vor dem Warten auf Claude) bekommt die Nachfolgerin `openspec.ticket=N`; das gilt für `handoff --same`, den Start der nächsten Ticket-Sitzung, den Rückfall `hc run` (zusätzlich `where="#N … / 1"`) und den Start per ssh auf dem MacBook.
- `handoff --same` setzt am eigenen Terminal `openspec.nachfolge=<neu>`.
- `herdr_bridge.report_active` (SessionStart) ohne auflösbaren Workflow lässt `openspec.ticket` stehen; heute löscht dieser Weg das geerbte Label sofort. `clear` bei Abschluss und Abbruch entfernt es weiterhin.
- `_eigener_bereichsname` liefert None, wenn der Name dem Ordnernamen des Arbeitsbaums oder Haupt-Repos gleicht; dann heißt die Nachfolgerin `#N <Titel>`. Vom Nutzer gesetzte Namen bleiben (#1073).
- Label-Fehler verhindern den Start nie.

**Anweisungen.** `leitstand.md` (Punkt 7) und die Meldung des Stop-Hooks verlangen den Verweis in eigener Zeile und verbieten „in der Sitzung zu #N“ ohne Verweis. Keine neue Prüfung, keine Härtung.

## Expected Behavior

- **Input:** Klick auf den Verweis, Ticketnummer in der Befehlssuche, Klick auf „Sitzung öffnen ›“.
- **Output:** Die passende Sitzung ist sichtbar.
- **Side effects:** neuer Mod-Ordner `openspec-sitzung`; Label `openspec.nachfolge`.

## Known Limitations

- Sitzungen, die schon vor der Auslieferung laufen und weder das Label `openspec.ticket` noch „#N“ im Namen tragen, werden nicht gefunden.
- Die Suchliste wird nur aktualisiert, solange das Layout „Leitstand“ gezeigt wird; der Verweis sucht dagegen bei jedem Klick neu.
- Ein vom Nutzer selbst gesetzter Bereichsname wird unverändert vererbt und beginnt dann nicht mit `#N`; Verweis und Suche finden die Sitzung über das Label.
- Keine Änderung an der Herdr-App selbst, keine Sichtbarkeit außerhalb der App (Telefon).
- Dass `link.js` die genannten Funktionen der App nutzen darf und ein Mod nur mit `palette` geladen wird, belegt erst die laufende App (AC-13, AC-14).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch Test oder Beleg nachgewiesen
- [ ] Der PO kommt auf seinem MacBook Pro mit einem Klick (auf dem Mac: Cmd-Klick) in die genannte Sitzung, egal ob sie dort oder auf dem iMac läuft
- [ ] Regressionslauf grün

## Acceptance Criteria

Alle Tests in `tests/test_po_findet_sitzung_1652.py`.

- **AC-1:** Given eine lebende Sitzung eines Rechners mit Ticket 412 im Repo `beispiel` / When der Verweis `http://sitzung/beispiel/412` geklickt wird / Then wird sie geöffnet (mit Fenster: Ansicht „Klassisch“ und `pane.focus`), eine Sitzung mit 412 in einem anderen Repo oder mit 4120 nicht.
  - Test: `test_ac1_verweis_oeffnet_passende_sitzung`
- **AC-2:** Given mehrere Sitzungen zum Ticket, darunter eine beendete und eine übergebene / When gewählt wird / Then scheiden beide aus, die auf den PO wartende gewinnt, sonst die jüngste.
  - Test: `test_ac2_wahl_bei_mehreren`
- **AC-3:** Given eine passende Sitzung ohne Fenster, auch auf einem anderen Rechner / When der Verweis geklickt wird / Then wird sie per `terminal.peek` mit voller Adresse sichtbar.
  - Test: `test_ac3_fensterlose_sitzung_wird_sichtbar`
- **AC-4:** Given keine passende Sitzung / When der Verweis geklickt wird / Then erscheint eine Meldung in der App und der Browser öffnet sich nicht.
  - Test: `test_ac4_ohne_treffer_meldung_kein_browser`
- **AC-5:** Given ein Wegwerf-App-Ordner mit fremden Layout-Einträgen / When `einrichten` zweimal und dann `entfernen` läuft / Then sind alle Mod-Dateien kopiert, `openspec-cockpit` steht genau einmal in `link_handlers`, `openspec-sitzung` existiert, und `entfernen` nimmt nur diese Einträge und Ordner zurück.
  - Test: `test_ac5_einrichten_und_entfernen`
- **AC-6:** Given Sitzungen mit Tickets / When die Kopfzeile die Suchliste schreibt / Then gibt es je Repo und Ticket einen Eintrag „Sitzung #N · Titel · Rechner · Zustand“ (wartet auf dich / arbeitet / fertig) mit `terminal.peek`, geschrieben nur bei Änderung und nie während `checking()`.
  - Test: `test_ac6_suchliste`
- **AC-7:** Given eine Karte unter „Braucht dich“ oder ein Eintrag unter „Entscheidungen“ (Zeile „Mit dir zu klären“, „Für dich entschieden“, Themenansicht) mit bekannter Sitzung / When der PO auf „Sitzung öffnen ›“ klickt / Then öffnet sich diese Sitzung; ohne bekannte Sitzung fehlt der Knopf.
  - Test: `test_ac7_karten_springen_in_die_sitzung`
- **AC-8:** Given eine Übergabe (`handoff --same`, nächstes Ticket, Rückfall `hc run`, Start per ssh) / When die Nachfolgerin startet / Then trägt sie sofort `openspec.ticket=N` und heißt `#N …` (im Rückfall auch `where`), und bei `handoff --same` trägt die Vorgängerin `openspec.nachfolge`.
  - Test: `test_ac8_uebergabe_vererbt_ticket_und_namen`
- **AC-9:** Given eine Nachfolgerin mit geerbtem Label, noch ohne Workflow / When SessionStart den Stand meldet / Then bleibt `openspec.ticket` erhalten; nach Abschluss oder Abbruch ist es entfernt.
  - Test: `test_ac9_sessionstart_behaelt_ticket`
- **AC-10:** Given ein Bereich, der wie der Arbeitsbaum heißt / When übergeben wird / Then erbt die Nachfolgerin den Namen nicht; ein anderer, vom Nutzer gesetzter Name bleibt.
  - Test: `test_ac10_automatischer_bereichsname`
- **AC-11:** Given Leitstand-Anweisung und Wartehinweis / When ihr Text gelesen wird / Then nennen sie den Verweis `http://sitzung/<repo>/<ticket>` statt „in der Sitzung zu #N“, und das Generat unter `.claude/agents` ist gleich.
  - Test: `test_ac11_anweisungen_nennen_verweis`
- **AC-12:** Given `docs/bedienung.md` / When sie gelesen wird / Then erklärt sie Verweis, Befehlssuche und „Sitzung öffnen ›“, und die Notizdatei unter `changes/` liegt vor.
  - Test: `test_ac12_anleitung_und_notiz`
- **AC-13 (nachgelagert):** Given das ausgelieferte Cockpit auf dem MacBook Pro und eine Sitzung ohne Fenster / When Verweis geklickt und Ticket in der Befehlssuche gewählt wird / Then ist die Sitzung sichtbar; Bildbeleg nur per `herdr-app shot` vom laufenden Fenster, nie eine zweite App.
- **AC-14 (nachgelagert):** Given das ausgelieferte Cockpit und eine Sitzung auf dem iMac / When ihr Verweis geklickt und ihre Ticketnummer in der Befehlssuche eingegeben wird / Then ist sie sichtbar und steht als Treffer da; Bildbeleg wie bei AC-13.

## Test Plan

- `pytest tests/test_po_findet_sitzung_1652.py` (JavaScript über node wie in `tests/test_herdr_app_cockpit_1229.py`, Hooks mit Attrappen für `hc` und `herdr-app`)
- Regression: `tests/test_herdr_app_*.py`, `tests/test_herdr_label_kurz_1073.py`, `tests/test_handoff_einmal_815.py`, `tests/test_leitstand_warte_hinweis_1459.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** nutzt die vorhandene Mod-Schnittstelle und das vorhandene Label `openspec.ticket`; keine neue Komponente, kein neuer Dienst.

## Changelog

- 2026-12-26: Initial spec created

## Klarstellungen

- AC-7, Wartestelle mit Rechner-Vorsatz: abgestreift wird nur der eigene Name laut `hostname -s` (ohne Unterschied Groß/Klein, nie wenn die App unter dem Namen einen anderen Rechner kennt). Die App nennt den eigenen Namen nicht; weicht der in der Wartestelle geschriebene Kurzname davon ab, fehlt der Knopf. Es wird nie geraten und nie eine fremde Sitzung geöffnet.
