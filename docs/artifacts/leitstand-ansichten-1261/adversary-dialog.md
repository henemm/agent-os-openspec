# Adversary Dialog — leitstand-ansichten-1261
Spec: docs/specs/fast/leitstand-ansichten-1261.md
Datum: 2026-12-19 10:32

## Checkliste
- [x] **AC-1:** Given eine Entscheidung mit Issue / When sie gezeigt wird / Then stehen rechts Nummer, Titel, worum es geht, Ziel, Epic mit Fortschritt, letzter Stand und Entwurfsbilder dieses Issues, und ein Klick öffnet es.
  - PROVEN. `core/herdr-app/openspec-cockpit/main.js:409` zeigt Nummer, Titel, Worum, Ziel, Epic, Stand, Bilder; Bilder entscheidung-hell.png, entscheidung-dunkel.png
- [x] **AC-2:** Given eine andere Entscheidung kommt nach vorn / When sie gezeigt wird / Then zeigt die Seitenleiste deren Issue und nie das der vorigen Frage.
  - PROVEN. Schlüssel repo#nr in `core/herdr-app/openspec-cockpit/main.js:135`, gelesen für die gezeigte Frage in `core/herdr-app/openspec-cockpit/main.js:398`
- [x] **AC-3:** Given eine Entscheidung ohne Issue, ein unbekanntes Issue oder GitHub ist nicht erreichbar / When sie gezeigt wird / Then sagt die Seitenleiste genau das, und beantworten bleibt möglich.
  - PROVEN. `core/herdr-app/openspec-cockpit/main.js:403` unterscheidet kein Issue, unbekannt, getrennt; Bilder ohne-issue.png, ohne-github.png
- [x] **AC-4:** Given die App startet, auch mit gemerktem „Beide“ oder „Klassisch“ / When das Layout „Leitstand“ erscheint / Then ist das Cockpit zu sehen.
  - PROVEN. `core/herdr-app/openspec-cockpit/main.js:61` und `core/herdr-app/openspec-cockpit/main.js:19`; Neustart aus klassisch und beide durchgespielt, cockpit-dunkel.png
- [x] **AC-5:** Given die Ansicht „Klassisch“ / When sie per ⌘3, Klick oder Öffnen einer Sitzung erscheint / Then stehen links Rechner mit Sitzungen, daneben die Sitzung, und Umschalter und Eingabefeld sind sichtbar; ein Klick führt zurück.
  - PROVEN. `core/herdr-app/openspec-cockpit/main.js:26` und `core/herdr-app/openspec-cockpit/main.js:90`; klassisch-hell.png, klassisch-dunkel.png
- [x] **AC-6:** Given zwei arbeitende Sitzungen desselben Projekts am selben Issue / When das Cockpit zeichnet / Then steht die Aufgabe einmal unter „Läuft gerade“ und zählt einmal; die Kachel benennt die gezählten Teilaufgaben.
  - PROVEN. `core/herdr-app/openspec-cockpit/modell.js:92` lässt je Ticket nur die jüngste Sitzung gelten; Kacheltext `core/herdr-app/openspec-cockpit/modell.js:124`
- [x] **AC-7:** Given der Einrichter läuft über einer Vorversion / When er fertig ist / Then zeigt ⌘3 auf „Klassisch“, eigene Tasten des PO und das gezeigte Layout bleiben, und Entfernen räumt alles samt zwischengespeicherter Bilder auf.
  - PROVEN. `scripts/herdr_app_cockpit.py:60` erkennt die Vorversions-Tasten; Sonderfall siehe F001
- [x] **AC-8:** Given eine offene Entscheidung und der Cursor im Eingabefeld / When Ziffern oder Enter getippt werden / Then wird keine Entscheidung beantwortet, in jeder der drei Ansichten.
  - PROVEN. Tasten nur in der Ansicht Entscheidungen, `core/herdr-app/openspec-cockpit/main.js:289`; Ziffern im Feld in allen drei Ansichten ohne Wirkung

## Dialog

Aus dem Schlussbericht des Prüfers (implementation-validator) übertragen; der Prüfer schreibt selbst keine Dateien.

### Runde 1
**Adversary:** Angriffe per node auf eine Kopie von issue.js: falsche Typen und null in allen Feldern (keine Ausnahme), 70.000 Zeichen (höchstens 2 ms), Bildadressen mit `..`, `$(id)`, `;`, Backtick (nur die harmlose kommt durch). Fragen: Shell-Einschleusung beim Bildladen, falsches Issue nach Wechsel, hängende Ladezustände, Tasten aus dem Eingabefeld.
**Implementierer:** Belege aus dem Durchspielen mit Maus- und Tastenereignissen in der abgetrennten App (Bilder in diesem Ordner); 304 Tests der Herdr-App grün.

### Runde 2
**Adversary:** Eigene Funde gegengeprüft: fehlendes created_ms fällt auf die Adresse zurück, es bleibt genau eine Sitzung; „Antworten“ führt zur passenden Entscheidung (`core/herdr-app/openspec-cockpit/main.js:443`). Kein Fund trifft den Nutzer im Normalfall.
**Implementierer:** F001 und F002 als bekannte Sonderfälle angenommen, kein weiterer Umbau nach VERIFIED.

## Funde

- **F001** (LOW, edge_case): Hat der Nutzer den Tastenabschnitt des Layouts selbst ergänzt, bleibt er beim Einrichten unverändert und ⌘3 zeigt weiter auf „beide“. Evidence: `scripts/herdr_app_cockpit.py:60`
- **F002** (LOW, edge_case): Eine kaputte, nicht leere Bilddatei wird erst nach 14 Tagen neu geladen. Evidence: `core/herdr-app/openspec-cockpit/main.js:17`

Grenzen: Der Prüfer hat die App nicht selbst gestartet, den Einrichter nur gelesen und die Bilder nicht neu angesehen.

## Geprüfte Codestellen

Code reference: core/herdr-app/openspec-cockpit/main.js:409
Code reference: core/herdr-app/openspec-cockpit/main.js:135
Code reference: core/herdr-app/openspec-cockpit/main.js:398
Code reference: core/herdr-app/openspec-cockpit/main.js:403
Code reference: core/herdr-app/openspec-cockpit/main.js:61
Code reference: core/herdr-app/openspec-cockpit/main.js:19
Code reference: core/herdr-app/openspec-cockpit/main.js:26
Code reference: core/herdr-app/openspec-cockpit/main.js:90
Code reference: core/herdr-app/openspec-cockpit/modell.js:92
Code reference: core/herdr-app/openspec-cockpit/modell.js:124
Code reference: scripts/herdr_app_cockpit.py:60
Code reference: core/herdr-app/openspec-cockpit/main.js:289
Code reference: core/herdr-app/openspec-cockpit/main.js:443
Code reference: core/herdr-app/openspec-cockpit/main.js:17
Code reference: core/herdr-app/openspec-cockpit/issue.js:84

## Herkunft der Vorbedingungen

- Einrichter und App liefen real in der abgetrennten App; die GitHub-Antworten dort waren erfunden, die Abfragen wurden zusätzlich gegen echte Issues ausgeführt.

## Verdict

**VERIFIED**

## Geprüfte Dateien

- sha256:f9cd52b855de07357727d0248e8f5cab25b8d0f4d0f60b924180ade6208eddc6  core/herdr-app/openspec-cockpit/issue.js
- sha256:4c8daf51d843586cd41b63011746f0a528a1948f08a6e397e494077c39f0118f  core/herdr-app/openspec-cockpit/main.js
- sha256:27d825dd903d260798f5727523293915b0cee31a881ad1a018738ccc4cae0ea4  core/herdr-app/openspec-cockpit/modell.js
- sha256:c8d70387ff203135c08d880bfe512c6c744384d65843f19db48bf709d91a4095  scripts/herdr_app_cockpit.py

## Prüfbasis

- base: 8f3df27b2c631f1e96861b36053e0ca594c34876
- blob:143d356b5d0bf0e59a6997e62a8335fca5d62a4a  core/herdr-app/openspec-cockpit/issue.js
- blob:31f0a7705a61179701e61e49b09265873b0000dd  core/herdr-app/openspec-cockpit/main.js
- blob:6f68ddba3f693d2235f6d3c6c5eac3ee9a7d713f  core/herdr-app/openspec-cockpit/modell.js
- blob:5978a7514274a94739fa8e26f2f348d254ea0e35  scripts/herdr_app_cockpit.py
- fp:d03ca64c7736815bd54342cb7685fa2e9b45e52d0bb8909fd8d936565b165525  core/herdr-app/openspec-cockpit/issue.js
- fp:bae0bb4b8a61d8f1fadba973fad998e3b209a3f827ad353446a2a2e705183a27  core/herdr-app/openspec-cockpit/main.js
- fp:831d6567f362b64d013d5f61de56857eae489870c6953445f4aabc66fc2e2a7c  core/herdr-app/openspec-cockpit/modell.js
- fp:af7126d24f3e0a9e18e38e3b9f9fbdd71a26b9bb0431d052c9855ac50adc7a2e  scripts/herdr_app_cockpit.py
