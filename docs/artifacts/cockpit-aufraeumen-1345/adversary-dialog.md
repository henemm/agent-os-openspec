# Adversary Dialog — cockpit-aufraeumen-1345
Spec: docs/specs/fast/cockpit-aufraeumen-1345.md
Datum: 2026-12-21 16:01

## Checkliste
- [x] **AC-1:** Given eine abgelegte Frage mit Grundlage auf diesem Rechner / When die Antwort zugestellt ist (`gesendet`) / Then ist genau diese Grundlage-Datei gelöscht.
- [x] **AC-2:** Given die Sitzung läuft auf einem anderen Rechner / When die Antwort zugestellt ist oder sich die Frage schon erledigt hat / Then wird die Datei auf diesem anderen Rechner gelöscht.
- [x] **AC-3:** Given die Zustellung scheitert (`fehler`) oder unter demselben Label steht inzwischen eine andere Frage / When zugestellt wird / Then bleibt die Datei liegen.
- [x] **AC-4:** Given ein Label mit fremdem Pfad (nicht `<Kennung>.json`, relativ oder mit `..`) oder eine Freigabe-Karte mit Briefing / When die Antwort zugestellt ist / Then wird nichts gelöscht.
- [x] **AC-5:** Given im Bildcache liegen ein 15 Tage altes und ein neues Bild / When ein Bild geladen wird / Then ist nur das alte Bild entfernt.
- [x] **AC-6:** Given eine beantwortete Frage mit gemerkter Grundlage / When die Zustellung `gesendet` oder `erledigt` meldet / Then ist ihr Eintrag aus `this.grundlagen` entfernt, bei `fehler` nicht.

## Dialog

### Runde 1
**Adversary:** Je Punkt ein Beweis aus Code, Test und eigener Probe. Lauf: 639 bestanden, 0 fehlgeschlagen, 0 übersprungen (Cockpit-, Entscheidungs- und App-Testdateien, `test-run-output.txt`); gezielte Dateien laut Auftrag, kein Gesamtlauf, `qa_gate.test_command` ist leer.
**Implementierer:** nicht beteiligt; Belege selbst erhoben.

Confirmation:
  AC: AC-1
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:188
  Evidence: Aufruf nach send und Label-Leeren. test_gesendet_loescht_grundlage grün; zusätzlich mit echtem hc 0.1.23 und eigener Wegwerf-Datei in einem mktemp-Ordner (Leerzeichen im Pfad): argv `exec rm -f -- <pfad>`, rc 0, Datei weg.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:170
  Evidence: `--on <Teil vor dem letzten />`, gleiche Zerlegung wie main.js beim Lesen der Grundlage. test_fremder_rechner_und_erledigt grün (gesendet und erledigt). Echtes hc parst die Form mit `--on` (unbekannter Rechner: machine_unknown, rc 4, Ergebnis bleibt gesendet). Ein echter zweiter Rechner war nicht vorhanden (`hc machine ls` leer): Löschen über die Leitung nicht belegt.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:183
  Evidence: Andere Frage kehrt vor dem Löschen zurück; `fehler` kehrt in Zeile 185 vorher zurück. test_fehler_und_neue_frage_behalten_datei grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:169
  Evidence: Test grün; eigene Grenzfälle (leer, null, relativer Name, Präfix vor der Kennung, Schrägstrich am Ende, `..` in der Mitte): kein exec. Briefing-Karte hat kein label und erreicht wegraeumen nicht (Zeile 181).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: tests/test_cockpit_aufraeumen_1345.py:176
  Evidence: Test führt BILD_LADEN aus main.js aus: 15 Tage altes Bild weg, neues und geladenes da. Bestehender Code aus #1343.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/herdr-app/openspec-cockpit/main.js:459
  Evidence: test_eintrag_wird_entfernt grün in allen drei Fällen. Grenzfall siehe F001.
  Status: CONFIRMED

### Runde 2
**Adversary:** Gezielte Angriffe (a) bis (d).
**Implementierer:** nicht beteiligt.

(a) Befehlsform: bestätigt wie oben (lokal echt; `--on` nur Parser).
(b) Adressform: `tN` ohne `--on`, `rechner/tN` mit `--on`; Pfad kommt aus `scripts/entscheidung.py` als aufgelöster absoluter Pfad `<id>.json`, die Kennung entspricht dem Label-Rest.
(c) Hängendes exec (Probe mit nie auflösendem hc): send und beide Label-Aufrufe sind da schon erfolgt, die Zustellung ist nicht blockiert; nur das Ergebnis wartet (F002).
(d) Nach dem Löschen bleibt die Kennung in `weg`; issueLaden lädt nur die erste Karte aus stapel(), also kein Neuladen und kein Anzeigefehler. Ausnahme: ein schon laufendes Lesen (F001).

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/herdr-app/openspec-cockpit/main.js:228
  Description: Läuft beim Ende der Zustellung noch ein Lesen der Grundlage, schreibt dessen Rückruf `g[x.id]` nach dem delete wieder hinein. Probe mit verzögertem readTextFile: nach Zustellung nicht vorhanden, nach spätem Laden wieder vorhanden.
  Spec requirement: AC-6
  Conflict: Nur wenn das Lesen länger dauert als die Frist bis zur Zustellung; Folge ist ein Eintrag im Speicher ohne Anzeigewirkung.
  Remediation: Im Rückruf nur schreiben, wenn der Eintrag noch existiert (optional).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:170
  Description: `hc exec` ohne `--timeout`; laut Hilfe endet es nach 60 s. Bei hängendem Rechner kommen die Meldung „Hatte sich schon erledigt“ und das Entfernen des Eintrags entsprechend verspätet.
  Spec requirement: Was ändert sich: ein gescheitertes Löschen ändert das Ergebnis nicht (eingehalten)
  Conflict: Keiner mit den AC; die Antwort selbst ist vorher zugestellt.
  Remediation: Optional `--timeout 10`.

Nicht belegt: Löschen auf einem echten zweiten Rechner; die hc-Funktion der Mod-API in der laufenden App (nur CLI geprüft).

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Tests: 639 bestanden, 0 fehlgeschlagen, 0 übersprungen. Checkliste 6/6 belegt. Zwei Befunde LOW (F001, F002), nicht blockierend.

## Geprüfte Dateien

- sha256:5cf58ca25eef13284ee8624b893eea83ceb9f81a3f93384b4b22b5d71f43dcb5  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:25c2462307013457b9b09160f97117efeca2363a33415ca4f246eca56f570577  core/herdr-app/openspec-cockpit/main.js
- sha256:7480c758a1c51f610fc4187c2a0d05f10d3df632b97f1e27c36be3d2967a95f0  tests/test_cockpit_aufraeumen_1345.py

## Prüfbasis

- base: 6ae652c1a267333fc34f115ceb9cfd5111ee52c8
- blob:66b7219950874caad1231a99c4d82f270329ac20  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:7bfe54ecc9ccb0fea272b5bf22d4765a00c46f87  core/herdr-app/openspec-cockpit/main.js
- blob:574a73f1da0e2c207a2ee24b6a31b37601d6bd55  tests/test_cockpit_aufraeumen_1345.py
- fp:d07be59496114209f2dde18640e898673d8713a62178b5b4714ad877922a83fe  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:a0345170bff0a53e11cfe07958bc0b9eb3b0ce8f5c17f4dd54d770fa9229df84  core/herdr-app/openspec-cockpit/main.js
- fp:634bd404b5908de8201c1f95bbef17d81087f86d411683090a1d5c8a0abebb4d  tests/test_cockpit_aufraeumen_1345.py

## Geprüfte Dateien

- sha256:5cf58ca25eef13284ee8624b893eea83ceb9f81a3f93384b4b22b5d71f43dcb5  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:25c2462307013457b9b09160f97117efeca2363a33415ca4f246eca56f570577  core/herdr-app/openspec-cockpit/main.js
- sha256:7480c758a1c51f610fc4187c2a0d05f10d3df632b97f1e27c36be3d2967a95f0  tests/test_cockpit_aufraeumen_1345.py

## Prüfbasis

- base: 6ae652c1a267333fc34f115ceb9cfd5111ee52c8
- blob:66b7219950874caad1231a99c4d82f270329ac20  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:7bfe54ecc9ccb0fea272b5bf22d4765a00c46f87  core/herdr-app/openspec-cockpit/main.js
- blob:574a73f1da0e2c207a2ee24b6a31b37601d6bd55  tests/test_cockpit_aufraeumen_1345.py
- fp:d07be59496114209f2dde18640e898673d8713a62178b5b4714ad877922a83fe  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:a0345170bff0a53e11cfe07958bc0b9eb3b0ce8f5c17f4dd54d770fa9229df84  core/herdr-app/openspec-cockpit/main.js
- fp:634bd404b5908de8201c1f95bbef17d81087f86d411683090a1d5c8a0abebb4d  tests/test_cockpit_aufraeumen_1345.py
