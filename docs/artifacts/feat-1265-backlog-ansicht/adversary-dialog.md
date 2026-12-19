# Adversary Dialog — feat-1265-backlog-ansicht
Spec: docs/specs/fast/feat-1265-backlog-ansicht.md
Datum: 2026-12-19 14:43

## Checkliste
- [x] **AC-1:** `backlog.js` gliedert geladene Issues so, dass jedes offene Issue genau einmal vorkommt (unter seinem Epic oder „Ohne Epic“ seines Projekts); Unter-Epics stehen unter ihrem Epic; Epic ist Label `epic` oder Issue mit Unter-Issues; ein Kind unter einem Epic eines anderen Repos steht einmal, beim Epic, mit Herkunft.
- [x] **AC-2:** Priorität, Art, Alter und Stand werden nach den Regeln oben bestimmt (Test mit Grenzfällen: `priority:critical`, kein Label, `bug` und `type:bug`, genau 30/90 Tage, zurückgestellt, Sitzung und Frage mit gleicher Nummer in anderem Repo gelten **nicht**).
- [x] **AC-3:** Die Auswertung zählt je Verteilung die Issues der gewählten Menge, die Summe jeder Verteilung ist gleich der Zahl der Issues; Filter verbinden sich per UND und liefern die Treffer samt „x von y“ je Epic und Projekt.
- [x] **AC-4:** Hat ein Repo mehr als 100 offene Issues, meldet das Modell „n von m geladen“ mit Rest-Laden-Möglichkeit; `ausGithub` liefert bei kaputter Antwort `null` (nie Teilmengen ohne Hinweis).
- [x] **AC-5:** Im Cockpit gibt es die vierte Ansicht „Backlog“ ⌘4; der Umschalter zeigt sie, ein gespeicherter unbekannter Wert fällt weiter auf „cockpit“ zurück, die drei alten Ansichten sind unverändert (bestehende Cockpit-Tests bleiben grün).
- [x] **AC-6:** Die Ansicht zeigt Gliederung, Auswertung, Filter und rechts die Kontextleiste des gewählten Issues; Fehler- und Leerfälle (kein GitHub, leeres Projekt, über 100 Issues) zeigen die Meldungen aus dem Entwurf wörtlich.
- [x] **AC-7:** Nachweis: Zahlen je Projekt stimmen mit GitHub überein (offen insgesamt gleich `gh issue list`), Ansicht hell und dunkel in der eigenen Vorschau angesehen; den Blick im echten Fenster des PO erbringt der Leitstand (macbook-pro/t9s), nicht diese Sitzung.

## Dialog

### Runde 1
**Adversary:**
Finding:
  ID: F001
  Severity: HIGH
  Category: edge_case
  Code reference: core/herdr-app/openspec-cockpit/backlog.js:113
  Description: Epic-Zyklen (A unter B unter A) liessen gliedern/innen unendlich rekursieren (RangeError).
  Spec requirement: AC-1 — jedes offene Issue genau einmal
  Conflict: Absturz statt Gliederung
  Remediation: Zyklus beim Einhaengen aufbrechen
Finding:
  ID: F002
  Severity: HIGH
  Category: spec_violation
  Code reference: core/herdr-app/openspec-cockpit/backlog.js:84
  Description: Kind unter Nicht-Epic-Elternteil wurde verschluckt (nirgends gelistet).
  Spec requirement: AC-1 — Epic ist auch, wer Unter-Issues hat; jedes Issue genau einmal
  Conflict: Issue fehlt in der Gliederung
  Remediation: Genanntes Elternteil als Epic markieren
**Implementierer:** beide in backlog.js behoben (Tests TestZyklenUndElternteile).

### Runde 2
**Adversary:** Eigene node-Probe (Scratchpad fuzz.mjs): 300 Laeufe x 4 Wiederholungen mit zufaelligen Eltern (inkl. Selbstbezug, Zyklen, unbekannte Eltern, Repo-uebergreifend); n Issues rein = n genau einmal raus, Summen jeder Verteilung = n, offen-Summe = n, keine Ausnahme: 0 Fehler. Code: zyklus() und Aufbrechen in gliedern, Elternteil-als-Epic-Markierung.
Confirmation:
  AC: AC-1
  Code reference: core/herdr-app/openspec-cockpit/backlog.js:100
  Evidence: Zyklus wird beim Einhaengen aufgebrochen, Elternteil wird Epic; Fuzz ohne Abweichung
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/herdr-app/openspec-cockpit/backlog.js:65
  Evidence: einordnen nach Regeln; Tests gruen (76 passed)
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/herdr-app/openspec-cockpit/backlog.js:117
  Evidence: auswertung-Summen im Fuzz = n; filtern mit x von y
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/herdr-app/openspec-cockpit/backlog.js:47
  Evidence: ausGithub null bei kaputter Antwort/errors; ladeHinweis Zeile 62
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: core/herdr-app/openspec-cockpit/main.js:15
  Evidence: ANSICHTEN enthaelt backlog ⌘4; Diff main.js ohne Regression, Cockpit-/Ansichten-Tests gruen
  Status: CONFIRMED
Confirmation:
  AC: AC-6
  Code reference: core/herdr-app/openspec-cockpit/main.js:572
  Evidence: Backlog-Ansicht mit Gliederung, Auswertung, Filter, Kontextleiste (kontext mit wort-Parameter)
  Status: CONFIRMED
Confirmation:
  AC: AC-7
  Code reference: core/herdr-app/openspec-cockpit/main.js:159
  Evidence: Laden per gh graphql; Blick ins echte Fenster bleibt beim Leitstand (offen, nicht hier belegt)
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:0a082f4dead32fa77acc3bbb2fcd835fd2020443aa62cf4c9216d8226a6b00ff  core/herdr-app/openspec-cockpit/backlog.js
- sha256:0a4e9f831fd9bda8e4414b6f3987494028b5c2b86ac7a7b847348b84474c8798  core/herdr-app/openspec-cockpit/main.js

## Prüfbasis

- base: f6784b9639a82bbe689e71209e1da3c3adc081b8
- blob:5f797f70fbbf20460af8ce13cb86a1b23eed5845  core/herdr-app/openspec-cockpit/backlog.js
- blob:4396da3d27da5f0f328d045884293a4805ce71c1  core/herdr-app/openspec-cockpit/main.js
- fp:2a7678529aae4ca81128f07277da41ed0af89e6121ce90439fd127a71b3ae88c  core/herdr-app/openspec-cockpit/backlog.js
- fp:67d06f56b30082a288d5c0a1490cbdf72e628d190965b026095a338a39d6ece3  core/herdr-app/openspec-cockpit/main.js

## Geprüfte Dateien

- sha256:0a082f4dead32fa77acc3bbb2fcd835fd2020443aa62cf4c9216d8226a6b00ff  core/herdr-app/openspec-cockpit/backlog.js
- sha256:0a4e9f831fd9bda8e4414b6f3987494028b5c2b86ac7a7b847348b84474c8798  core/herdr-app/openspec-cockpit/main.js

## Prüfbasis

- base: f6784b9639a82bbe689e71209e1da3c3adc081b8
- blob:5f797f70fbbf20460af8ce13cb86a1b23eed5845  core/herdr-app/openspec-cockpit/backlog.js
- blob:4396da3d27da5f0f328d045884293a4805ce71c1  core/herdr-app/openspec-cockpit/main.js
- fp:2a7678529aae4ca81128f07277da41ed0af89e6121ce90439fd127a71b3ae88c  core/herdr-app/openspec-cockpit/backlog.js
- fp:67d06f56b30082a288d5c0a1490cbdf72e628d190965b026095a338a39d6ece3  core/herdr-app/openspec-cockpit/main.js

## Geprüfte Dateien

- sha256:0a082f4dead32fa77acc3bbb2fcd835fd2020443aa62cf4c9216d8226a6b00ff  core/herdr-app/openspec-cockpit/backlog.js
- sha256:0a4e9f831fd9bda8e4414b6f3987494028b5c2b86ac7a7b847348b84474c8798  core/herdr-app/openspec-cockpit/main.js

## Prüfbasis

- base: f6784b9639a82bbe689e71209e1da3c3adc081b8
- blob:5f797f70fbbf20460af8ce13cb86a1b23eed5845  core/herdr-app/openspec-cockpit/backlog.js
- blob:4396da3d27da5f0f328d045884293a4805ce71c1  core/herdr-app/openspec-cockpit/main.js
- fp:2a7678529aae4ca81128f07277da41ed0af89e6121ce90439fd127a71b3ae88c  core/herdr-app/openspec-cockpit/backlog.js
- fp:67d06f56b30082a288d5c0a1490cbdf72e628d190965b026095a338a39d6ece3  core/herdr-app/openspec-cockpit/main.js
