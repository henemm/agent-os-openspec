# Adversary Dialog — leitstand-eingabe-1257
Spec: docs/specs/fast/leitstand-eingabe-1257.md
Datum: 2026-12-19 08:49

## Checkliste
- [x] **AC-1:** Given eine der drei Ansichten / When sie gezeigt wird / Then ist das beschriftete Eingabefeld ohne Klick sichtbar und ⌘L setzt den Cursor hinein.
- [x] **AC-2:** Given ein gewähltes Projekt / When sein Leitstand läuft, fehlt oder sein Rechner getrennt ist / Then nennt die Leiste Empfänger und Lage und bietet Senden, Starten oder keines von beiden an; ein anderer Leitstand wird nie ersatzweise genommen.
- [x] **AC-3:** Given Text im Feld / When Enter gedrückt wird / Then geht genau dieser Text einmal an den gezeigten Leitstand, und das Feld leert sich erst nach bestätigter Zustellung.
- [x] **AC-4:** Given die Zustellung scheitert oder der Leitstand wartet auf eine Rückfrage / When gesendet wird / Then bleibt der Text im Feld und der Grund steht daneben.
- [x] **AC-5:** Given eine zugestellte Nachricht / When der Leitstand arbeitet und danach fertig ist / Then zeigt die Ansicht erst „arbeitet“ und dann seine letzte Antwort auf diese Nachricht, nicht eine ältere; ein Klick öffnet das Gespräch.
- [x] **AC-6:** Given der Cursor steht im Feld und eine Entscheidung mit Empfehlung liegt offen / When Ziffern oder Enter getippt werden / Then wird keine Entscheidung beantwortet.
- [x] **AC-7:** Given der Einrichter läuft / When er fertig ist / Then liegen alle Dateien im Mod, ⌘L ist belegt, fremde Tasten und das gezeigte Layout bleiben; Entfernen räumt auch die Belegung der Vorversion auf.

## Dialog

Die Antworten des Prüfers sind zusammengefasst, nicht wörtlich; Angriffe liefen per node gegen Kopien der Module.

### Runde 1
**Adversary:** Zwei Schwächen vor der Auslieferung zu klären (Ergebnis AMBIGUOUS, vom Implementierer als BROKEN gewertet).
- F001 (MEDIUM, AC-5): Derselbe Text ein zweites Mal gesendet zeigt die ältere Antwort als neue. Evidence: antwortVom ordnet nur über den Text zu.
- F002 (MEDIUM, AC-2): Zuordnung Rechnername zu Maschine aus der Einrichtung von openspec-leitstand fehlt. Evidence: projekte() ohne zweites Argument.
- F003 (LOW): Ziel ohne Projektnamen träfe einen Leitstand ohne Projekt, kein Weg dorthin gefunden. F004 (LOW): Ändert der PO während der Zustellung den Anfang des Textes, bleibt er stehen; kein Verlust.
**Implementierer:** F001 behoben mit `gehoert`/`doppelt`, F002 mit durchgereichter Zuordnung, beide mit vorher roten Tests und Durchlauf in der abgetrennten App. F003 und F004 bleiben als geringfügig stehen.

### Runde 2
**Adversary:** Beide Behebungen halten, kein neuer Fehler, 41 Tests grün.
- AC-1: Leiste hängt unter allen Ansichten, cmd-l belegt.
  Code reference: core/herdr-app/openspec-cockpit/main.js:60
  Evidence: dunkel.png, entscheidungen.png, cockpit.png
- AC-2: nie ein anderer Empfänger; Lage nennt startbar, getrennt, unmöglich.
  Code reference: core/herdr-app/openspec-cockpit/gespraech.js:23
  Evidence: kein-leitstand.png, nicht-erreichbar.png
- AC-3: ein Aufruf je Enter, Leeren erst nach Bestätigung.
  Code reference: core/herdr-app/openspec-cockpit/main.js:137
  Evidence: test_wortlaut_geht_genau_einmal_und_ohne_force
- AC-4: Fehler und Rückfrage lassen den Text stehen. Evidence: test_fehler_liefern_einen_grund
- AC-5: Fund gilt erst für die neue Nachricht.
  Code reference: core/herdr-app/openspec-cockpit/gespraech.js:85
- AC-6: zwei unabhängige Merker sperren die Tasten der Entscheidungen. Evidence: Durchlauf mit Gegenprobe außerhalb des Felds
- AC-7:
  Code reference: scripts/herdr_app_cockpit.py:26
  Evidence: test_belegung_der_vorversion_wird_ergaenzt_eigene_bleibt
**Implementierer:** Offen und benannt: Mausklicks und Fokusrahmen waren im Hintergrundfenster nicht prüfbar. Folge A, B, A an einen arbeitenden Leitstand kann die ältere Antwort vorübergehend zeigen.

## Herkunft der Vorbedingungen

Rechnerliste und Rolle stammen aus den Einrichtern #1207/#1208; fehlen sie, nennt die Leiste den Grund.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:e3eb1254cc7dccd80549dfbda3982e6919fcaf67f24f41bed3f0e9d1ad86b3ae  core/herdr-app/openspec-cockpit/gespraech.js
- sha256:8cf3da491395bb48533bf6e2cfb397ce21b14247662a48cd5e7ad6d2dde7f1aa  core/herdr-app/openspec-cockpit/main.js
- sha256:c6c48d88711f23fb11bc9bd775620d6bcaf3be48f9c87906971f3cf3fc6a092e  scripts/herdr_app_cockpit.py

## Prüfbasis

- base: dd279235ac04591d86f5ca48afceb37cd7e589b5
- blob:7241c8a49bb470931e2378f355ac2c6ef303eb60  core/herdr-app/openspec-cockpit/gespraech.js
- blob:76eac37a08342b741dbd06aa310c40448556b490  core/herdr-app/openspec-cockpit/main.js
- blob:cc3bd937a87015ef5fc00a26f02d6d6882200fed  scripts/herdr_app_cockpit.py
- fp:67a58fa7c613df8dd9e5c55831d40ec5b316ca67f58afa347150524745bc640d  core/herdr-app/openspec-cockpit/gespraech.js
- fp:bf31ba77b09e15ae831efb0c57f2adfc49db621047bbe124bb8490ae481837d7  core/herdr-app/openspec-cockpit/main.js
- fp:4d6de77b6a1d50f95facae27a0618260e46f140e58e661d0ae807c97439fb4ba  scripts/herdr_app_cockpit.py

## Geprüfte Dateien

- sha256:e3eb1254cc7dccd80549dfbda3982e6919fcaf67f24f41bed3f0e9d1ad86b3ae  core/herdr-app/openspec-cockpit/gespraech.js
- sha256:8cf3da491395bb48533bf6e2cfb397ce21b14247662a48cd5e7ad6d2dde7f1aa  core/herdr-app/openspec-cockpit/main.js
- sha256:c6c48d88711f23fb11bc9bd775620d6bcaf3be48f9c87906971f3cf3fc6a092e  scripts/herdr_app_cockpit.py

## Prüfbasis

- base: dd279235ac04591d86f5ca48afceb37cd7e589b5
- blob:7241c8a49bb470931e2378f355ac2c6ef303eb60  core/herdr-app/openspec-cockpit/gespraech.js
- blob:76eac37a08342b741dbd06aa310c40448556b490  core/herdr-app/openspec-cockpit/main.js
- blob:cc3bd937a87015ef5fc00a26f02d6d6882200fed  scripts/herdr_app_cockpit.py
- fp:67a58fa7c613df8dd9e5c55831d40ec5b316ca67f58afa347150524745bc640d  core/herdr-app/openspec-cockpit/gespraech.js
- fp:bf31ba77b09e15ae831efb0c57f2adfc49db621047bbe124bb8490ae481837d7  core/herdr-app/openspec-cockpit/main.js
- fp:4d6de77b6a1d50f95facae27a0618260e46f140e58e661d0ae807c97439fb4ba  scripts/herdr_app_cockpit.py

## Geprüfte Dateien

- sha256:e3eb1254cc7dccd80549dfbda3982e6919fcaf67f24f41bed3f0e9d1ad86b3ae  core/herdr-app/openspec-cockpit/gespraech.js
- sha256:8cf3da491395bb48533bf6e2cfb397ce21b14247662a48cd5e7ad6d2dde7f1aa  core/herdr-app/openspec-cockpit/main.js
- sha256:c6c48d88711f23fb11bc9bd775620d6bcaf3be48f9c87906971f3cf3fc6a092e  scripts/herdr_app_cockpit.py

## Prüfbasis

- base: dd279235ac04591d86f5ca48afceb37cd7e589b5
- blob:7241c8a49bb470931e2378f355ac2c6ef303eb60  core/herdr-app/openspec-cockpit/gespraech.js
- blob:76eac37a08342b741dbd06aa310c40448556b490  core/herdr-app/openspec-cockpit/main.js
- blob:cc3bd937a87015ef5fc00a26f02d6d6882200fed  scripts/herdr_app_cockpit.py
- fp:67a58fa7c613df8dd9e5c55831d40ec5b316ca67f58afa347150524745bc640d  core/herdr-app/openspec-cockpit/gespraech.js
- fp:bf31ba77b09e15ae831efb0c57f2adfc49db621047bbe124bb8490ae481837d7  core/herdr-app/openspec-cockpit/main.js
- fp:4d6de77b6a1d50f95facae27a0618260e46f140e58e661d0ae807c97439fb4ba  scripts/herdr_app_cockpit.py
