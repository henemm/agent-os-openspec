# Adversary Dialog — issue-1371-projektbloecke
Spec: docs/specs/fast/issue-1371-projektbloecke.md
Datum: 2026-12-21 17:09

## Checkliste
- [x] **AC-1:** Eingeklappt hat jeder Projektblock bei keinem, einem, drei (samt Unter-Epic) und mehr als zehn Epics genau zwei Zeilen und eine Fußzeile mit festen Höhen, also dieselbe Gesamthöhe; auch ruhende Projekte.
- [x] **AC-2:** Die zwei Zeilen zeigen die wichtigsten Einträge nach den Regeln oben; eine leere zweite Zeile bleibt als Platz stehen.
- [x] **AC-3:** Die Fußzeile lautet „Alle Epics sichtbar“, „+ 1 weiteres Epic“ oder „+ N weitere Epics“, bei verdeckten Fragen ergänzt um „· davon M mit Frage“.
- [x] **AC-4:** Ein Klick auf „+ … weitere …“ zeigt alle Epics des Projekts, „weniger zeigen“ klappt wieder auf den festen Aufbau zu; der bisherige Aufklapp-Pfeil ruhender Projekte entfällt.
- [x] **AC-5:** „Kein Epic offen“ steht in einem Block ohne Epics nur einmal.
- [x] **AC-6:** Jeder Block hat einen eigenen Rahmen mit Abstand zum nächsten, der Projektname ist deutlich größer als ein Epic-Titel, und die Hervorhebung des gewählten Projekts umfasst den ganzen Block.
- [ ] **AC-7:** Die Liste hat genau einen Rollbalken, und kein Block schneidet Zeilen ab oder überlagert den nächsten; belegt im echten Fenster in breiter und schmaler Darstellung, mit erfundenen Daten.

## Dialog

### Runde 1
**Adversary:** Je Punkt ein Beweis: feste Höhen, Zeilenwahl, Fußzeile, Auf/Zu, einmaliger Text, Rahmen. Testlauf der Herdr-App- und Cockpit-Tests: 593 bestanden, 0 fehlgeschlagen, 0 übersprungen (`test-run-output.txt`; `qa_gate.py --run` nicht möglich, `qa_gate.test_command` ist leer).
**Implementierer:** Belege aus Code und `tests/test_herdr_app_cockpit_1371.py` (keine Antwort eines Entwicklers, Nachweise selbst erhoben).

Confirmation:
  AC: AC-1
  Code reference: core/herdr-app/openspec-cockpit/leiste.js:56
  Code reference: core/herdr-app/openspec-cockpit/leiste.js:65
  Evidence: Kopf h(40), zwei Zeilen h(40) (Zeile oder Platzhalter), Fußzeile h(28), alle flex_none; auch ruhende Projekte gehen denselben Weg. Test mit 0, 1, 3 und 12 Epics bei 1400 und 900 px.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/herdr-app/openspec-cockpit/modell.js:117
  Code reference: core/herdr-app/openspec-cockpit/modell.js:118
  Code reference: core/herdr-app/openspec-cockpit/leiste.js:54
  Evidence: Rang beauftragt/Frage/Sitzung, stabil nach Index; Ohne Epic belegt Platz 2 bzw. 1. Per node nachgestellt: leer, nur Ohne Epic, ein Epic.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/herdr-app/openspec-cockpit/modell.js:120
  Code reference: core/herdr-app/openspec-cockpit/modell.js:121
  Evidence: Drei Textformen; Fragenzähler nimmt verdeckte Epics mit eigener Frage, deren direktes Elternepic verdeckt ist.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/herdr-app/openspec-cockpit/leiste.js:51
  Code reference: core/herdr-app/openspec-cockpit/leiste.js:57
  Evidence: Klick schaltet epicsAuf mit stop_propagation (Projekt wird nicht aufgeschlagen); ohne weitere Epics kein Klickziel; kein lw-rp-Pfeil mehr. Aufgeklappt stehen alle Epics plus Ohne Epic.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/herdr-app/openspec-cockpit/leiste.js:55
  Code reference: core/herdr-app/openspec-cockpit/leiste.js:64
  Evidence: Text nur als Platzzeile; Kopf zeigt bei leerem Block nur ruht bzw. den Zustand.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/herdr-app/openspec-cockpit/leiste.js:65
  Code reference: core/herdr-app/openspec-cockpit/leiste.js:66
  Evidence: border(1), rounded(12), mb(12), Hover-Rahmen in Akzentfarbe am ganzen Block; Name 16 gegen Epic-Titel 13/12,5. Einen dauerhaften Auswahlzustand gibt es in der Übersicht nicht (auch vorher nicht); „gewählt“ ist als Überfahren mit der Maus gelesen.
  Status: CONFIRMED

### Runde 2
**Adversary:** Randfälle und Regressionen: Rechner-Filter (`auswahl` filtert nur ganze Projekte, zwei/fussText bleiben, Ziffern 1-9 zeigen auf dieselbe Liste); Stufe „ein Projekt“ (`flach=false` ergibt denselben Aufbau wie vorher); Leiste „Jetzt gerade“ unverändert; `sichtbar/weitere/weitereText` hat außerhalb von Tests keinen Leser (`this.weitere` in openspec-tickets ist eine eigene Funktion); schmale Breite; Unter-Epics.
**Implementierer:** Zwei Befunde.

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/herdr-app/openspec-cockpit/leiste.js:37
  Description: „#N“ steht neu als nicht schrumpfendes Element in der Titelzeile, neben den Marken; die Spalte hat keinen Beschnitt. Gerechnet (nicht im Fenster gemessen) bleiben bei Ansichtsbreite 760-800 px für die erste Spalte 132-172 px, #N plus „beauftragt“ plus „1 Frage“ brauchen rund 165 px: der Titel schrumpft auf 0-10 px, bei 760 px können die Marken in die Fortschrittsspalte ragen. Eng war es dort auch vorher.
  Spec requirement: AC-7 - nichts abgeschnitten oder überlagert, auch in schmaler Darstellung
  Conflict: In diesem Breitenband ist der Titel voraussichtlich nicht lesbar.
  Remediation: Im Fensterbeleg bei ca. 780 px mit Epic „beauftragt“ und „1 Frage“ prüfen; notfalls overflow_hidden auf der Titelspalte bzw. Marken oder #N schmal kürzen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/herdr-app/openspec-cockpit/modell.js:118
  Description: Die Rangfolge trennt Unter-Epics von ihrem Epic. Nachgestellt: Unter-Epic beauftragt und Eltern mit Frage ergibt [Unter-Epic, Eltern]; A beauftragt und Unter-Epic von B beauftragt ergibt [A, Unter-Epic von B], eingerückt unter A. In der Übersicht fehlt jetzt auch das Wort „Unter-Epic“.
  Spec requirement: AC-2 - zwei Zeilen nach den Rangregeln
  Conflict: Regelkonform, die Einrückung kann aber eine falsche Zugehörigkeit zeigen.
  Remediation: Einrückung nur, wenn das direkte Elternepic unmittelbar darüber gezeigt wird.

Hinweis ohne Befund: Eine Frage im Unter-Epic zählt auch beim Epic darüber und kann mit beiden Zeilen ein anderes Epic mit eigener Frage verdrängen; es steht dann in „davon M mit Frage“ (regelkonform, so auch getestet).

AC-7: nicht belegt (AMBIGUOUS). Aus dem Code belegbar: genau ein Rollbereich in der Projektliste (lw-zeilen), Blöcke und Zeilen flex_none mit festen Höhen, kein Rollbereich je Block; Inhalte passen rechnerisch in 40 px Höhe. Nicht belegbar: Verhalten im echten Fenster; die Ursache der früheren Rollbalken je Projekt ist laut Spec ungeklärt, und der Block hat jetzt overflow_hidden, das Abschneiden verdecken statt verhindern kann.
  Code reference: core/herdr-app/openspec-cockpit/leiste.js:82

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: AMBIGUOUS

AC-1 bis AC-6 belegt (6/7). AC-7 ist ohne Fensterbild nicht entscheidbar; F001 gehört in diesen Fensterbeleg. F002 ist geringfügig. Tests: 593 passed, 0 failed, 0 übersprungen.

## Geprüfte Dateien

- sha256:3d565ee812683ab3f4153c7162d620bfe3df72ade92fa9502869a5a1edf13a96  core/herdr-app/openspec-cockpit/leiste.js
- sha256:fb1d3157423d9e86a3b59f71fdd6066ad6ed4e4986d8c5a4f72b26f26d59c189  core/herdr-app/openspec-cockpit/modell.js

## Prüfbasis

- base: 7d4d592d412835bbc2b7578829d090b2eceb707b
- blob:af37906a4a66ce7678790914dd7aa1eef4f417e6  core/herdr-app/openspec-cockpit/leiste.js
- blob:e5bb4157d74effa17dd994ee64e9e9afcbbe4eab  core/herdr-app/openspec-cockpit/modell.js
- fp:e008d421b467e48cd26f65bac5e919190018e6fbe2042769299f5b1088bb7c72  core/herdr-app/openspec-cockpit/leiste.js
- fp:051dbe6f7500718e09308ac3e720d4aa181b1c23091ee071a2f8424a1c4bd1a9  core/herdr-app/openspec-cockpit/modell.js

## Geprüfte Dateien

- sha256:3d565ee812683ab3f4153c7162d620bfe3df72ade92fa9502869a5a1edf13a96  core/herdr-app/openspec-cockpit/leiste.js
- sha256:fb1d3157423d9e86a3b59f71fdd6066ad6ed4e4986d8c5a4f72b26f26d59c189  core/herdr-app/openspec-cockpit/modell.js

## Prüfbasis

- base: 7d4d592d412835bbc2b7578829d090b2eceb707b
- blob:af37906a4a66ce7678790914dd7aa1eef4f417e6  core/herdr-app/openspec-cockpit/leiste.js
- blob:e5bb4157d74effa17dd994ee64e9e9afcbbe4eab  core/herdr-app/openspec-cockpit/modell.js
- fp:e008d421b467e48cd26f65bac5e919190018e6fbe2042769299f5b1088bb7c72  core/herdr-app/openspec-cockpit/leiste.js
- fp:051dbe6f7500718e09308ac3e720d4aa181b1c23091ee071a2f8424a1c4bd1a9  core/herdr-app/openspec-cockpit/modell.js

## Freigabe trotz AMBIGUOUS

PO-Entscheidung 21.12.2026 in Sitzung t12h, Antwort auf die Frage, ob #1371 trotz fehlendem Fensterbeleg veröffentlicht werden soll, wörtlich: 'ja, veröffentlichen'. AC-1 bis AC-6 belegt. AC-7 (ein Rollbalken, nichts abgeschnitten) gilt als NICHT belegt; das Ticket bleibt offen, bis der Beleg am echten Fenster vorliegt, samt Befund F001 bei schmalem Fenster.

(workflow.py override-ambiguous, 2026-12-21T17:55:04)
