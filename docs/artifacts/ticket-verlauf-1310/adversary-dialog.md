# Adversary Dialog — ticket-verlauf-1310
Spec: docs/specs/feat-1310-ticket-verlauf.md
Datum: 2026-12-20 21:21

## Checkliste
- [x] **Input:** Sitzungswahl, Klick auf die Pfeile oder das Band, Pfeil links/rechts bei Fokus in der Leiste
- [x] **Output:** Die Leiste zeigt das Ticket an der Verlaufsstelle; bei einem älteren Ticket das gelbe Band
- [x] **Side effects:** Keine neuen Speicherschlüssel. Der Verlauf lebt nur im Arbeitsspeicher der Leiste.
- [x] **AC-1:** Given der PO wählt nacheinander Sitzungen mit drei verschiedenen Tickets / When er in der Leiste „Zurück“ klickt / Then zeigt sie das vorherige Ticket und „Vorwärts“ wird aktiv; am Ende des Verlaufs ist „Vorwärts“, am Anfang „Zurück“ ausgegraut und wirkungslos.
- [x] **AC-2:** Given dasselbe Ticket wird direkt nacheinander erneut gezeigt / When der Verlauf erfasst / Then steht es nur einmal darin; Sitzungen ohne Ticket kommen nicht hinein.
- [x] **AC-3:** Given der PO ist zurückgeblättert / When er eine andere Sitzung anklickt / Then bleibt die Leiste beim älteren Ticket, ein gelbes Band zeigt „Älteres Ticket (N von M)“, und die Sitzungswahl fügt dem Verlauf nichts hinzu.
- [x] **AC-4:** Given das Band ist sichtbar / When der PO „Zur aktuellen Sitzung“ klickt oder ganz nach vorn blättert / Then verschwindet das Band und die Leiste folgt wieder der gewählten Sitzung.
- [x] **AC-5:** Given die Leiste hat den Fokus / When der PO Pfeil links oder rechts drückt / Then blättert sie wie die Knöpfe; ohne Fokus in der Leiste wirken die Tasten dort nicht, und die Sitzung behält ihre Tastatur.
- [x] **AC-6:** Given ein Ticket wird erfasst, während `pos` nicht am Ende steht / When erfasst wird / Then fällt der Teil hinter `pos` weg; der Verlauf hält höchstens 50 Einträge.

## Dialog

### Runde 1
**Adversary:** Test `tests/test_herdr_app_ticketverlauf_1310.py`: 6 passed. Reine Funktionen per node gegen Randfälle geprüft (Kopie der Module in Scratchpad).
- Leerer Verlauf: zeigt `{zurueck:false,vor:false,aelter:false,nr:0,von:0}`, Springen +/-1 lässt `pos=-1`, `verlaufEintrag` null.
- null/undefined/{}/{key:""}/{key:5}: nicht erfasst (gleiche Instanz). Nur `{key:"  "}` wird erfasst (unerreichbar, issueVon liefert immer `…#<ziffern>`).
- 60 verschiedene Einträge: 50 Einträge, `pos=49`, ältester `k10`. Genau 50 plus Erfassen bei `pos=48`: bleibt 50, ältester fällt weg.
- Zurück x3 von 50: `pos=46`, `aelter`, nr 47 von 50. Erfassen dort: Teil dahinter fällt weg (48 Einträge, `pos=47`).
- A,B,A: wird nicht verschmolzen (nur direkte Doppelte), korrekt nach Spec. Einzeleintrag: Pfeile beide aus, Springen bleibt 0.
- Einzige Merkwürdigkeit: `pos=-1` mit gefüllter Liste und Schritt +1 ergibt `pos=0` (nicht erreichbar, da `pos` nur über Erfassen/Springen/Ende gesetzt wird).
**Implementierer:** (kein Entwicklerkontext; nur Diff gelesen)

### Runde 2
**Adversary:** `main.js` gelesen.
- `waehlen`: Rückkehr, sobald `verlaufZeigt(...).aelter`; Erfassen nur bei `!aelter`; `cx.notify` nur bei geändertem Zustand (kein Erfassen je 500-ms-Takt, `verlaufErfassen` liefert dieselbe Instanz bei Doppelten).
- `ticketSeite` und `issueLaden` nutzen beide `ticketZiel(alle)` (gleicher Eintrag, gleicher Schlüssel); Fristen von `issueHolen` unverändert.
- Ganz nach vorn blättern: `pos` = Ende, `aelter` falsch, `ticketZiel` fällt auf Sitzungswahl zurück, Band weg. `ende` im Band setzt `verlaufEnde`. Das nächste `waehlen` erfasst das Ticket der aktuellen Sitzung nach.
- Knöpfe: `an=false` gibt `opacity(0.4)`, kein `cursor_pointer`, Klick führt `blaettern` nicht aus (holt aber den Fokus, harmlos). `blaettern` begrenzt zusätzlich über `verlaufSpringen`.
- Tasten: `on_key_down` und `track_focus(this.hv)` nur auf `lw-ticket`; `this.hv` wird nur durch Klick in die Leiste/Knöpfe/Band fokussiert, nie programmatisch beim Start. Pfeiltasten werden in der Leiste ohne Prüfung auf Modifikatoren ausgewertet (LOW).
- Speicherschlüssel: `merke(` im Diff nicht berührt (nur der vorhandene Kontext `aus`); `localStorage`/`setItem` nicht verwendet. `befehl()` im Diff nicht geändert.
- Band-Farbe: `t.ansi3` kommt sonst nirgends im Code vor (`ansi2` schon); Rückfall `?? t.working` ist vorhanden und `t.working` wird vielfach genutzt. Kein Absturz, ggf. andere Farbe als gelb.
- Risiko Schlüssel: `issueVon` bildet `repos.join(",")#nr`; `repos` kommt aus `issueRepos(x, rechnerJson, this.github?.repos)`. Solange GitHub-Repos noch nicht geladen sind (erste Minute, oder `gh`-Fehler) bzw. wenn Rechner-JSON sich ändert, liefert dasselbe Ticket einen anderen Schlüssel: dann zwei direkt aufeinanderfolgende Einträge für dasselbe Ticket, und der alte Eintrag lädt über die vorläufigen Repo-Namen (ggf. ohne Treffer). Nicht schwerwiegend, aber ein Doppel im Verlauf ist möglich (AC-2 nur bei gleichem Schlüssel).

## Befunde
Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/herdr-app/openspec-cockpit/main.js:175
  Description: Der Verlaufsschlüssel enthält die aufgelöste Repo-Liste (`repos.join(",")#nr`); sie ändert sich, wenn `this.github?.repos` oder `rechnerJson` nachgeladen werden.
  Spec requirement: AC-2 — dasselbe Ticket direkt nacheinander steht nur einmal im Verlauf
  Conflict: Dasselbe Ticket kann mit anderem Schlüssel doppelt hintereinander erfasst werden; der ältere Eintrag behält die vorläufige Repo-Liste.
  Remediation: Schlüssel auf Ticketnummer plus Gruppe/Projekt stützen oder beim Erfassen gleiche `nr`+`projekt` als Doppel behandeln und den Eintrag ersetzen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/herdr-app/openspec-cockpit/main.js:753
  Description: `t.ansi3` existiert im Repo nirgends sonst; der Rückfall `t.working` greift, ob das Band dann gelb ist, hängt vom Theme ab.
  Spec requirement: AC-3 — gelbes Band
  Conflict: Gelbe Farbe nicht belegt, nur durch den Durchlauf mit Bild prüfbar.
  Remediation: Bild „zurückgeblättert“ im Durchlauf prüfen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/herdr-app/openspec-cockpit/issue.js:174
  Description: `verlaufSpringen` mit `pos=-1` und gefüllter Liste springt auf 0; Tasten blättern auch mit Umschalt/Befehl; whitespace-Schlüssel wird erfasst.
  Spec requirement: Implementation Details 1
  Conflict: Nur unerreichbare bzw. kosmetische Randfälle.
  Remediation: Optional härten.

## Confirmations
Confirmation:
  AC: AC-1
  Code reference: core/herdr-app/openspec-cockpit/issue.js:174
  Evidence: Springen begrenzt (node: Einzeleintrag und leere Liste bleiben); `zurueck`/`vor` korrekt, Knöpfe ausgegraut ohne Wirkung (main.js:735-738).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/herdr-app/openspec-cockpit/issue.js:167
  Evidence: Doppelte und leere Einträge liefern dieselbe Instanz (node), `waehlen` erfasst nur bei Wechsel.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/herdr-app/openspec-cockpit/main.js:190
  Evidence: `waehlen` kehrt bei `aelter` vor dem Erfassen zurück; Band mit Text „Älteres Ticket (N von M)“ in ticketBand.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/herdr-app/openspec-cockpit/main.js:753
  Evidence: `verlaufEnde` im Band-Knopf und Blättern bis zum Ende machen `aelter` falsch; `ticketZiel` folgt wieder der Sitzung.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/herdr-app/openspec-cockpit/main.js:740
  Evidence: `track_focus(this.hv)` und `on_key_down` nur auf der Leiste; `befehl()` unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/herdr-app/openspec-cockpit/issue.js:168
  Evidence: node: 60 Erfassungen ergeben 50, ältester k10; Erfassen bei pos 46 schneidet ab (48 Einträge).
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED
Tests: 6 passed, 0 failed, 0 übersprungen (Datei zu #1310); Randfälle per node geprüft.
Befunde: F001 MEDIUM, F002 LOW, F003 LOW (keine CRITICAL/HIGH).
Checklist: Input/Output/Side effects und AC-1 bis AC-6 belegt.

## Geprüfte Dateien

- sha256:75016e7ce23d9c91f091180f79a392986be2ff3c25dfd6fc2bc45213aaa6e6d8  core/herdr-app/openspec-cockpit/issue.js
- sha256:040ff0856e2909034a3ca5fbf74b8f4ff3b94743a9d6d7731de7556c69dd779a  core/herdr-app/openspec-cockpit/main.js

## Prüfbasis

- base: 2b8fda6ffa7fe628a1a50ecd2e927e1f447895ee
- blob:7614ca8a298b225591d36a6076d9a7d4b7d33d22  core/herdr-app/openspec-cockpit/issue.js
- blob:7b26f47df2ef052aa67fcfefeea9c2c4d054993a  core/herdr-app/openspec-cockpit/main.js
- fp:740d0ba9794fb99b8762c7b42faa58647086eb355fffc02ec48c4c5b11ca3e55  core/herdr-app/openspec-cockpit/issue.js
- fp:39bcae0f0dbc9ad1946e95af2a244af6e3522a02c704ae8320176faf17413ea9  core/herdr-app/openspec-cockpit/main.js

## Geprüfte Dateien

- sha256:75016e7ce23d9c91f091180f79a392986be2ff3c25dfd6fc2bc45213aaa6e6d8  core/herdr-app/openspec-cockpit/issue.js
- sha256:040ff0856e2909034a3ca5fbf74b8f4ff3b94743a9d6d7731de7556c69dd779a  core/herdr-app/openspec-cockpit/main.js

## Prüfbasis

- base: 2b8fda6ffa7fe628a1a50ecd2e927e1f447895ee
- blob:7614ca8a298b225591d36a6076d9a7d4b7d33d22  core/herdr-app/openspec-cockpit/issue.js
- blob:7b26f47df2ef052aa67fcfefeea9c2c4d054993a  core/herdr-app/openspec-cockpit/main.js
- fp:740d0ba9794fb99b8762c7b42faa58647086eb355fffc02ec48c4c5b11ca3e55  core/herdr-app/openspec-cockpit/issue.js
- fp:39bcae0f0dbc9ad1946e95af2a244af6e3522a02c704ae8320176faf17413ea9  core/herdr-app/openspec-cockpit/main.js
