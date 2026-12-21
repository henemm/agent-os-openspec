# Mini-Spec: cockpit-aufraeumen-1345 (Issue #1345)

Nach einer beantworteten Entscheidung bleiben die Grundlage-Datei auf dem Rechner der
Sitzung und ihr Eintrag im Speicher des Cockpits liegen. Beides wird jetzt abgeräumt.

## Scope

- In: `core/herdr-app/openspec-cockpit/entscheidungen.js` (`zustellen`) und `main.js`
  (`antworten`), Tests `tests/test_cockpit_aufraeumen_1345.py`.
- Out: Anzeige der Entscheidungen, neue Fragen, Freigabe-Briefings (Datei im Projekt, wird nie
  gelöscht), Antworten am Cockpit vorbei (dafür bleibt die 30-Tage-Räumung von
  `scripts/entscheidung.py`).

## Was ändert sich

- Nach `gesendet` oder `erledigt` einer abgelegten Entscheidung löscht `zustellen` die
  Grundlage-Datei auf dem Rechner der Sitzung (`hc exec`, bei fremdem Rechner mit `--on`).
- Gelöscht wird nur der Pfad, der beim Anzeigen der Frage aus deren Label gelesen wurde, und
  nur, wenn er absolut ist, kein `..` enthält und auf `<Kennung dieser Frage>.json` endet.
- Ein gescheitertes Löschen ändert das Ergebnis der Zustellung nicht.
- `main.js` entfernt nach `gesendet` oder `erledigt` den Eintrag der Frage aus `this.grundlagen`.
- Bildcache: Die Räumung nach Alter (älter als 14 Tage) gibt es seit #1343 beim Bildladen.
  Kein neuer Code, nur ein Test, der sie festhält.

## Acceptance Criteria

- **AC-1:** Given eine abgelegte Frage mit Grundlage auf diesem Rechner / When die Antwort
  zugestellt ist (`gesendet`) / Then ist genau diese Grundlage-Datei gelöscht.
  - Test: `tests/test_cockpit_aufraeumen_1345.py::test_gesendet_loescht_grundlage`
- **AC-2:** Given die Sitzung läuft auf einem anderen Rechner / When die Antwort zugestellt ist
  oder sich die Frage schon erledigt hat / Then wird die Datei auf diesem anderen Rechner gelöscht.
  - Test: `tests/test_cockpit_aufraeumen_1345.py::test_fremder_rechner_und_erledigt`
- **AC-3:** Given die Zustellung scheitert (`fehler`) oder unter demselben Label steht inzwischen
  eine andere Frage / When zugestellt wird / Then bleibt die Datei liegen.
  - Test: `tests/test_cockpit_aufraeumen_1345.py::test_fehler_und_neue_frage_behalten_datei`
- **AC-4:** Given ein Label mit fremdem Pfad (nicht `<Kennung>.json`, relativ oder mit `..`) oder
  eine Freigabe-Karte mit Briefing / When die Antwort zugestellt ist / Then wird nichts gelöscht.
  - Test: `tests/test_cockpit_aufraeumen_1345.py::test_fremder_pfad_und_briefing_bleiben`
- **AC-5:** Given im Bildcache liegen ein 15 Tage altes und ein neues Bild / When ein Bild geladen
  wird / Then ist nur das alte Bild entfernt.
  - Test: `tests/test_cockpit_aufraeumen_1345.py::test_bildcache_raeumt_nach_alter`
- **AC-6:** Given eine beantwortete Frage mit gemerkter Grundlage / When die Zustellung `gesendet`
  oder `erledigt` meldet / Then ist ihr Eintrag aus `this.grundlagen` entfernt, bei `fehler` nicht.
  - Test: `tests/test_cockpit_aufraeumen_1345.py::test_eintrag_wird_entfernt`

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Nach einer im Cockpit beantworteten Entscheidung ist ihre Grundlage-Datei weg
- [ ] Regressionslauf der Cockpit-Tests grün

## Test Plan

- `pytest tests/test_cockpit_aufraeumen_1345.py` (node mit nachgebautem `hc`, erfundene Daten)
- `pytest tests/test_entscheidungskarte_1297.py tests/test_herdr_app_cockpit_1229.py tests/test_cockpit_briefing_karte_1344.py`
