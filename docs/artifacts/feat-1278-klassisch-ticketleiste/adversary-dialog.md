# Adversary Dialog — feat-1278-klassisch-ticketleiste
Spec: docs/specs/feat-1278-klassisch-ticketleiste.md
Datum: 2026-12-19 16:16

## Checkliste
- [x] **Input:** gewählte Sitzung, Issue aus GitHub, gemerkte Wahl, Fensterbreite
- [x] **Output:** die Leiste rechts in „Klassisch“ oder der Knopf „Ticket zeigen“ oben rechts
- [x] **Side effects:** Die Wahl wird im vorhandenen Merker des Leitstands gespeichert. Je gezeigtem Ticket höchstens eine GitHub-Abfrage je Minute
- [x] **AC-1:** Given eine Sitzung mit zusammengefasstem Ticket / When sie in „Klassisch“ gezeigt wird / Then stehen rechts in dieser Reihenfolge Ziel, Warum, Was sich ändert, Nicht dabei, Nummer mit Projekt und Titel, Epic mit Fortschritt und letzter Stand, und ein Klick auf „Ganzes Issue öffnen“ öffnet das Issue.
- [x] **AC-2:** Given zwei Sitzungen mit verschiedenen Tickets / When der PO von einer zur anderen wechselt oder in das Eingabefeld unten klickt / Then zeigt die Leiste immer das Ticket der gezeigten Sitzung und nie Inhalte des vorigen.
- [x] **AC-3:** Given ein Ticket ohne oder mit unvollständiger Zusammenfassung / When es gezeigt wird / Then steht ohne Ziel „Claude hat dieses Ticket noch nicht zusammengefasst.“ über Nummer, Titel, Epic und letztem Stand, und fehlende andere Teile lassen nur ihre Überschrift weg.
- [x] **AC-4:** Given eine Sitzung ohne Ticket, ein nicht gefundenes Ticket oder GitHub ist nicht erreichbar / When sie gezeigt wird / Then sagt die Leiste genau das, und früher geladener Inhalt bleibt bei fehlender Verbindung mit „Stand von HH:MM.“ stehen.
- [x] **AC-5:** Given die Leiste ist sichtbar / When der PO „Ausblenden“ klickt / Then bekommt die Sitzung die volle Breite, oben rechts steht „Ticket zeigen“, und die Wahl gilt auch nach einem Neustart der App; „Ticket zeigen“ holt die Leiste zurück.
- [x] **AC-6:** Given ein Fenster unter 1200 px Breite / When „Klassisch“ erscheint / Then weicht die Leiste von selbst, „Ticket zeigen“ holt sie trotzdem, und im wieder breiten Fenster gilt die gemerkte Wahl unverändert.
- [x] **AC-7:** Given der Einrichter läuft über einer Vorversion / When er fertig ist / Then hat „Klassisch“ Seitenleiste, Sitzung und Ticket-Leiste, das gezeigte Layout und eigene Tasten des PO bleiben, und Entfernen räumt alles auf.
- [x] **AC-8:** Given ein Issue mit Zusammenfassung / When es in „Entscheidungen“ als Kontext erscheint / Then zeigt die dortige Leiste dasselbe wie ohne den Zusammenfassungs-Block.

## Dialog

### Runde 1
**Adversary:** Testlauf gezielter Dateien (#1278, #1261, #1229, #1257, #1264): 102 passed, 0 failed. AC-1 bis AC-8 gegen Code und node-Proben geprüft.
- AC-1 (Reihenfolge, Öffnen)
Code reference: core/herdr-app/openspec-cockpit/main.js:501
Code reference: core/herdr-app/openspec-cockpit/main.js:380
- AC-2 (gewählte Sitzung)
Code reference: core/herdr-app/openspec-cockpit/issue.js:151
- AC-3/AC-4 (Hinweis, Lagetexte, Stand bleibt bei getrennt)
Code reference: core/herdr-app/openspec-cockpit/issue.js:142
Code reference: core/herdr-app/openspec-cockpit/issue.js:136
- AC-5/AC-6 (ticketSichtbar-Tabelle auf node, Schalten nur bei Wechsel)
Code reference: core/herdr-app/openspec-cockpit/main.js:519
- AC-7
Code reference: scripts/herdr_app_cockpit.py:51
- AC-8: Block wird vor worumUndZiel entfernt
Code reference: core/herdr-app/openspec-cockpit/issue.js:100
**Implementierer:** entfällt (kein Dialogpartner).

### Runde 2
**Adversary:** Randfälle: Kürzung auf 3 Punkte, CRLF, ungeschlossener Block, Block ohne Ziel, Version v2, leerer Text ohne Absturz. Takt (60 s / 15 s, je Ticket-Schlüssel, nur bei sichtbarem Fenster und Leiste)
Code reference: core/herdr-app/openspec-cockpit/main.js:157
(späte Antwort schreibt ins beim Start gefasste Objekt)
Code reference: core/herdr-app/openspec-cockpit/main.js:171
Entscheidungen unverändert, Einrichter-Migration grün.
- F001 (LOW, edge_case): zweiter Zusammenfassungsblock wird nicht entfernt (Regex ohne g); Vertrag „höchstens einmal je Issue“, nicht blockierend. 
Code reference: core/herdr-app/openspec-cockpit/issue.js:100
- Ausstehend (nicht BROKEN): echtes Verhalten von layout.hide/show in der App, Bilder im Durchlauf.
**Implementierer:** entfällt.

## Herkunft der Vorbedingungen
Kein Sprachprofil konfiguriert, keine Tabelle.

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:ec84158b9fa762610c72750d412ed5d26231568e9fa5d1f90e3c321fb941f1a9  core/herdr-app/openspec-cockpit/issue.js
- sha256:781c33f03dbd821fa67480ec5a0963a778e3948bd9956ffd6afa22afef7d52ec  core/herdr-app/openspec-cockpit/main.js
- sha256:fe1aeabd96fd431cd5dacd11b42bd94c73838668cd0f6339d745afdab2d48c0e  scripts/herdr_app_cockpit.py

## Prüfbasis

- base: cdc8e121f1c73f1f99bb77a65f4ffb2c029008cb
- blob:5ebbe51cb24ce1f4e1480339e808a58ebb99237b  core/herdr-app/openspec-cockpit/issue.js
- blob:3acf8f7aea5dd2dee9082205f694e225bb6745d4  core/herdr-app/openspec-cockpit/main.js
- blob:79df6ecb2e5efca3d8e3b68b33ab4bad7beb1473  scripts/herdr_app_cockpit.py
- fp:954a1067cef3e489f689338391e722222c9dc8d169050aa085b12f265216041e  core/herdr-app/openspec-cockpit/issue.js
- fp:4e523e95b3a3a4cd943447479453bdda56c49c6c30597c085505ae3fdbd655df  core/herdr-app/openspec-cockpit/main.js
- fp:355dbeec21055864fe79e9012283ead4be015d297d6fa189f6f13bcda6e90427  scripts/herdr_app_cockpit.py

## Geprüfte Dateien

- sha256:ec84158b9fa762610c72750d412ed5d26231568e9fa5d1f90e3c321fb941f1a9  core/herdr-app/openspec-cockpit/issue.js
- sha256:781c33f03dbd821fa67480ec5a0963a778e3948bd9956ffd6afa22afef7d52ec  core/herdr-app/openspec-cockpit/main.js
- sha256:fe1aeabd96fd431cd5dacd11b42bd94c73838668cd0f6339d745afdab2d48c0e  scripts/herdr_app_cockpit.py

## Prüfbasis

- base: cdc8e121f1c73f1f99bb77a65f4ffb2c029008cb
- blob:5ebbe51cb24ce1f4e1480339e808a58ebb99237b  core/herdr-app/openspec-cockpit/issue.js
- blob:3acf8f7aea5dd2dee9082205f694e225bb6745d4  core/herdr-app/openspec-cockpit/main.js
- blob:79df6ecb2e5efca3d8e3b68b33ab4bad7beb1473  scripts/herdr_app_cockpit.py
- fp:954a1067cef3e489f689338391e722222c9dc8d169050aa085b12f265216041e  core/herdr-app/openspec-cockpit/issue.js
- fp:4e523e95b3a3a4cd943447479453bdda56c49c6c30597c085505ae3fdbd655df  core/herdr-app/openspec-cockpit/main.js
- fp:355dbeec21055864fe79e9012283ead4be015d297d6fa189f6f13bcda6e90427  scripts/herdr_app_cockpit.py

## Geprüfte Dateien

- sha256:ec84158b9fa762610c72750d412ed5d26231568e9fa5d1f90e3c321fb941f1a9  core/herdr-app/openspec-cockpit/issue.js
- sha256:781c33f03dbd821fa67480ec5a0963a778e3948bd9956ffd6afa22afef7d52ec  core/herdr-app/openspec-cockpit/main.js
- sha256:fe1aeabd96fd431cd5dacd11b42bd94c73838668cd0f6339d745afdab2d48c0e  scripts/herdr_app_cockpit.py

## Prüfbasis

- base: cdc8e121f1c73f1f99bb77a65f4ffb2c029008cb
- blob:5ebbe51cb24ce1f4e1480339e808a58ebb99237b  core/herdr-app/openspec-cockpit/issue.js
- blob:3acf8f7aea5dd2dee9082205f694e225bb6745d4  core/herdr-app/openspec-cockpit/main.js
- blob:79df6ecb2e5efca3d8e3b68b33ab4bad7beb1473  scripts/herdr_app_cockpit.py
- fp:954a1067cef3e489f689338391e722222c9dc8d169050aa085b12f265216041e  core/herdr-app/openspec-cockpit/issue.js
- fp:4e523e95b3a3a4cd943447479453bdda56c49c6c30597c085505ae3fdbd655df  core/herdr-app/openspec-cockpit/main.js
- fp:355dbeec21055864fe79e9012283ead4be015d297d6fa189f6f13bcda6e90427  scripts/herdr_app_cockpit.py

## Geprüfte Dateien

- sha256:ec84158b9fa762610c72750d412ed5d26231568e9fa5d1f90e3c321fb941f1a9  core/herdr-app/openspec-cockpit/issue.js
- sha256:781c33f03dbd821fa67480ec5a0963a778e3948bd9956ffd6afa22afef7d52ec  core/herdr-app/openspec-cockpit/main.js
- sha256:fe1aeabd96fd431cd5dacd11b42bd94c73838668cd0f6339d745afdab2d48c0e  scripts/herdr_app_cockpit.py

## Prüfbasis

- base: cdc8e121f1c73f1f99bb77a65f4ffb2c029008cb
- blob:5ebbe51cb24ce1f4e1480339e808a58ebb99237b  core/herdr-app/openspec-cockpit/issue.js
- blob:3acf8f7aea5dd2dee9082205f694e225bb6745d4  core/herdr-app/openspec-cockpit/main.js
- blob:79df6ecb2e5efca3d8e3b68b33ab4bad7beb1473  scripts/herdr_app_cockpit.py
- fp:954a1067cef3e489f689338391e722222c9dc8d169050aa085b12f265216041e  core/herdr-app/openspec-cockpit/issue.js
- fp:4e523e95b3a3a4cd943447479453bdda56c49c6c30597c085505ae3fdbd655df  core/herdr-app/openspec-cockpit/main.js
- fp:355dbeec21055864fe79e9012283ead4be015d297d6fa189f6f13bcda6e90427  scripts/herdr_app_cockpit.py
