# Adversary Dialog — fix-1178-hintergrund-phantom
Spec: docs/specs/fast/fix-1178-hintergrund-phantom.md
Datum: 2026-12-21 09:34

## Checkliste
- [x] **AC-1:** Given eine Bausitzung über der Schwelle / When `background_tasks` nur Einträge enthält, deren Status gesetzt und nicht `running` ist / Then hält das das Leeren nicht auf; die Einträge stehen im Fortsetzungsauftrag (wie beim Leitstand).
- [x] **AC-2:** Given eine Bausitzung über der Schwelle / When ein Eintrag mit Status `running` (oder ohne Status) eine Kennung hat, die im aktuellen Gesprächsprotokoll (`transcript_path`) nicht vorkommt / Then hält er das Leeren nicht auf und steht im Fortsetzungsauftrag.
- [x] **AC-3:** Given eine Bausitzung über der Schwelle / When ein Eintrag `running` (oder ohne Status) ist und seine Kennung im aktuellen Gesprächsprotokoll vorkommt / Then bleibt es beim bisherigen Verhalten: nicht geleert, Grund „Hintergrundbefehle laufen“.
- [x] **AC-4:** Given `transcript_path` fehlt oder ist nicht lesbar, oder ein laufender Eintrag hat keine Kennung / When der Stop-Hook prüft / Then zählt der Eintrag vorsichtshalber als aufhaltend (bisheriges Verhalten).
- [x] **AC-5:** Given das Leeren wird wegen Hintergrundaufgaben nicht gemacht / When die Protokollzeile geschrieben wird / Then nennt sie Art, Status und Kennung der aufhaltenden Aufgaben (höchstens fünf), z. B. `Hintergrundbefehle laufen (shell/running/b7y5ugb30)`.
- [x] **AC-6:** Given `hc keys /clear` scheitert in `_leeren` / When die Protokollzeile geschrieben wird / Then enthält sie Exit-Code und Fehlertext (`hc keys /clear fehlgeschlagen (Exit N: …)`).

## Dialog

### Runde 1
**Adversary:** Testlauf `tests/test_herdr_kontext_1178.py`: 84 bestanden, 0 übersprungen (adversary-test-output.txt; auf Auftrag nur diese Datei, ohne `qa_gate.py --run`). AC-1 bis AC-6 im Code und in den Tests nachvollzogen (Confirmations unten). Leitstand: `_haelt_hintergrund` liefert für ihn immer False.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_kontext.py:409
  Evidence: nur Status None/""/running zählt als laufend; Test tests/test_herdr_kontext_1178.py:1082 (leert, Auftrag listet)
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_kontext.py:417
  Evidence: wörtlich erfüllt (Kennung nicht im Protokoll hält nicht auf); Test tests/test_herdr_kontext_1178.py:1092. Grenzen siehe F001/F002
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_kontext.py:418
  Evidence: Kennung im Protokoll hält auf; Test tests/test_herdr_kontext_1178.py:1129. Ausnahme siehe F001
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_kontext.py:416
  Evidence: unlesbar oder ohne Kennung hält auf; Tests tests/test_herdr_kontext_1178.py:1146 und :1155. Fehlt transcript_path ganz, endet stop() schon in _messung (kein Leeren)
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/herdr_kontext.py:426
  Evidence: höchstens fünf Art/Status/Kennung; Test tests/test_herdr_kontext_1178.py:1165
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/herdr_kontext.py:715
  Evidence: Exit-Code und Fehlertext in der Zeile; Test tests/test_herdr_kontext_1178.py:1178
  Status: CONFIRMED

**Implementierer:** (kein Gegenüber im Lauf)

### Runde 2
**Adversary:** Die Teilstring-Erkennung gegen echte Protokolle unter ~/.claude/projects (nur gelesen) und mit eigenen Proben angegriffen.

Finding:
  ID: F001
  Stand: behoben (Runde 3)
  Severity: HIGH
  Category: regression
  Code reference: core/hooks/herdr_kontext.py:418
  Description: Gelesen wird nur das Hauptprotokoll. Ein Hintergrundbefehl, den ein Teilagent gestartet hat, steht mit seiner Kennung nur in `<sitzung>/subagents/agent-*.jsonl`; im Hauptprotokoll erscheint sie erst mit der Fertigmeldung. Echter Fall: Restock fix-407, Sitzung 2b72cc42: b3jjkcwfk gestartet 07:59:41, Teilagent fertig 07:59:57, Zugende 07:59:59, Befehl fertig 08:23:41. Protokoll bis zum Zugende abgeschnitten: `_aufhaltend` liefert [] (vorher: aufgehalten). Muster (Zugende zwischen Start und späterer Meldung, Kennung noch nicht im Hauptprotokoll) 222-mal in 96 Sitzungen, 192-mal mehr als 60 s. Dass diese Befehle dabei in `background_tasks` des Hauptzugs stehen, ist aus der an die Hauptsitzung zugestellten Meldung geschlossen, nicht an einer Hook-Eingabe gemessen.
  Spec requirement: "Echte laufende Aufgaben des aktuellen Gesprächs halten das Leeren weiter auf"
  Conflict: Die Bausitzung leert, während ein eigener Befehl läuft.
  Remediation: auch `<transcript ohne .jsonl>/subagents/**/*.jsonl` durchsuchen (Phantome von vor /clear liegen in einem anderen Sitzungsordner); Test mit genau dieser Ablage.

Finding:
  ID: F002
  Stand: behoben für shell/subagent (Runde 3)
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/herdr_kontext.py:418
  Description: Jede Erwähnung zählt, nicht nur ein Start. Proben: (B) liest das neue Gespräch den gesicherten Stand, der die Kennung nennt, hält das Phantom wieder auf (in echten Protokollen nennen 2 von 71 Stand-Schreibaufrufen eine Aufgabenkennung); (C) nennt der Befehlstext eines Phantoms die Kennung eines anderen (`.../tasks/<id>.output`), bringt `_hintergrund_text` (Zeile 399) sie selbst ins neue Protokoll. Auch Fertigmeldungen alter Aufgaben (queue-operation) landen im neuen Protokoll.
  Spec requirement: AC-2 / Zweck der Spec (Reste aus dem alten Gespräch halten nicht dauerhaft auf)
  Conflict: Der Dauerhänger kann in diesen Fällen wiederkehren. Wortlaut von AC-2/AC-3 ("vorkommt") ist eingehalten.
  Remediation: Kennung nur in Start-Einträgen zählen (`toolUseResult.backgroundTaskId`, `agentId` mit async_launched, `taskId`), zusammen mit F001.

Geprüft ohne Befund: eigene Haupt-Befehle, Teilagenten und Monitore tragen ihre Kennung in toolUseResult des Hauptprotokolls; Leitstand leert unverändert (der Auftrag nennt jetzt Art/Status statt Kennung als Rückfall, LOW, gewollt); übrige Abbruchgründe von stop() im Diff unberührt; Tests stellen Protokolle nur ohne subagents-Ordner nach (tests/test_herdr_kontext_1178.py:198).
Restrisiko ausserhalb der Spec: Der t7p-Hänger 20:11 hatte Aufgaben, die im selben Gespräch 20 s vorher gemeldet waren. Stehen solche mit Status running in der Liste, halten sie weiter auf (AC-3); das Protokoll nach AC-5 würde es zeigen.
**Implementierer:** (kein Gegenüber im Lauf)

### Runde 3 (zweite und letzte Prüfrunde: Behebung von F001/F002)
**Adversary:** `tests/test_herdr_kontext*.py` (es gibt nur `test_herdr_kontext_1178.py`): 97 bestanden, 0 fehlgeschlagen, 0 übersprungen. Geschärftes AC-2/AC-3 (bewusst, laut Auftrag): für shell/subagent zählt nur ein belegter Start.

Nachweise gegen echte Daten:
- F001: Replay b3jjkcwfk, Haupt- und Teilagenten-Protokolle auf 07:59:59 gekürzt: wird jetzt gehalten.
- F002: Proben "Stand lesen" und "Befehlstext nennt fremde Kennung": Phantom hält nicht mehr auf.
- Startbelege: Start-Meldungen in echten Protokollen belegt: Haupt 1954/1954 Teilagenten, 1362/1362 Befehle; in Teilagenten-Protokollen 1184/1187 Befehle (Rest siehe F005).
- Typ-Werte: Wegwerf-Sitzung `claude -p` (2.1.352) liefert für einen Befehls-Monitor `"type":"monitor"` (Start nur als `taskId`), er läuft also über die Teilstring-Suche und wird nicht fälschlich freigegeben.
- Laufzeit: Median 5 ms über 1115 Sitzungen; grösste Fälle (bis 67 MB) höchstens 0,18 s.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_kontext.py:445
  Code reference: tests/test_herdr_kontext_1178.py:1115
  Evidence: nur Status None/""/running hält
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_kontext.py:456
  Code reference: tests/test_herdr_kontext_1178.py:1125
  Evidence: ohne Startbeleg hält nicht auf; Auftrag ohne Kennung (:399)
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_kontext.py:453
  Code reference: tests/test_herdr_kontext_1178.py:1250
  Evidence: Start aus Haupt- oder Teilagenten-Protokoll hält auf, auch Test :1162
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_kontext.py:452
  Code reference: tests/test_herdr_kontext_1178.py:1179
  Evidence: unlesbar oder ohne Kennung hält auf
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/herdr_kontext.py:464
  Code reference: tests/test_herdr_kontext_1178.py:1198
  Evidence: höchstens fünf Art/Status/Kennung
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/herdr_kontext.py:753
  Code reference: tests/test_herdr_kontext_1178.py:1211
  Evidence: Exit-Code und Fehlertext
  Status: CONFIRMED

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_kontext.py:453
  Description: `splitlines()` trennt auch an U+2028/U+2029/U+0085, die Claude Code unmaskiert ins JSON schreiben kann. Steht so ein Zeichen in einer Start-Zeile (z. B. im Prompt eines Teilagenten), geht der Beleg verloren (Probe bestätigt). In 4880 echten Start-Zeilen kein Fall.
  Spec requirement: AC-3
  Conflict: laufender Teilagent gälte als Phantom.
  Remediation: `text.split("\n")`.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_kontext.py:456
  Description: Monitor, Workflow und andere Arten halten weiter bei jeder Erwähnung; ein solches Phantom, dessen Kennung im Stand steht, hält wieder auf (F002 gilt dort fort).
  Spec requirement: AC-2 (Wortlaut eingehalten)
  Conflict: Rest des Dauerhängers für diese Arten.
  Remediation: für monitor den Startbeleg `taskId` plus `timeoutMs` verlangen, oder so lassen.

Finding:
  ID: F005
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_kontext.py:421
  Description: Ältere Versionen (2.1.288, 2.1.308) schrieben in Teilagenten-Protokollen teils kein `toolUseResult` (3 von 1187 Befehlen). Aktuell nicht beobachtet.
  Spec requirement: AC-3
  Conflict: solche Befehle gälten als Phantom.
  Remediation: keine nötig.

Geprüft ohne Befund: Leitstand leert unverändert; kaputte Zeilen und unlesbare Teilagenten-Dateien (Test tests/test_herdr_kontext_1178.py:1326) sind abgefangen; Zitate in Nutzer-, Queue- und Ausgabezeilen belegen nichts (tests/test_herdr_kontext_1178.py:1293). Hinweis: Wortlaut von AC-2/AC-3 in der Spec noch nicht an die Schärfung angepasst.
**Implementierer:** F001 und F002 behoben.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

F001 und F002 behoben; offen nur F003 bis F005 (LOW). AC-1 bis AC-6 belegt; 97 bestanden, 0 fehlgeschlagen, 0 übersprungen.

## Geprüfte Dateien

- sha256:bd65aa331dc349891f0f717dafb5c3040c6ee904665f70b0798f08750c77cf65  core/hooks/herdr_kontext.py
- sha256:d6293a61e34ee39a0557f7c3839f6f759a0804949af78d5c1e547da11947ec73  tests/test_herdr_kontext_1178.py

## Prüfbasis

- base: e1bfdcf1e66f333c817d0373c67dc1073fbbd811
- blob:028a9f36bbefd4b600eb440179f600793cfbad42  core/hooks/herdr_kontext.py
- blob:6b760c8e51f70a1e5d002442b944bd90a4c042b6  tests/test_herdr_kontext_1178.py
- fp:c7625b6a93b2528247dc294fc001ab57c7a2824b401aff46f4b1066e4a29c40c  core/hooks/herdr_kontext.py
- fp:b90d3a6ba8cfe0c1759f5ea82e6ecad1e129407289cb66290c66bef16f73c4f8  tests/test_herdr_kontext_1178.py

## Geprüfte Dateien

- sha256:bd65aa331dc349891f0f717dafb5c3040c6ee904665f70b0798f08750c77cf65  core/hooks/herdr_kontext.py
- sha256:d6293a61e34ee39a0557f7c3839f6f759a0804949af78d5c1e547da11947ec73  tests/test_herdr_kontext_1178.py

## Prüfbasis

- base: e1bfdcf1e66f333c817d0373c67dc1073fbbd811
- blob:028a9f36bbefd4b600eb440179f600793cfbad42  core/hooks/herdr_kontext.py
- blob:6b760c8e51f70a1e5d002442b944bd90a4c042b6  tests/test_herdr_kontext_1178.py
- fp:c7625b6a93b2528247dc294fc001ab57c7a2824b401aff46f4b1066e4a29c40c  core/hooks/herdr_kontext.py
- fp:b90d3a6ba8cfe0c1759f5ea82e6ecad1e129407289cb66290c66bef16f73c4f8  tests/test_herdr_kontext_1178.py

## Geprüfte Dateien

- sha256:bd65aa331dc349891f0f717dafb5c3040c6ee904665f70b0798f08750c77cf65  core/hooks/herdr_kontext.py
- sha256:d6293a61e34ee39a0557f7c3839f6f759a0804949af78d5c1e547da11947ec73  tests/test_herdr_kontext_1178.py

## Prüfbasis

- base: e1bfdcf1e66f333c817d0373c67dc1073fbbd811
- blob:028a9f36bbefd4b600eb440179f600793cfbad42  core/hooks/herdr_kontext.py
- blob:6b760c8e51f70a1e5d002442b944bd90a4c042b6  tests/test_herdr_kontext_1178.py
- fp:c7625b6a93b2528247dc294fc001ab57c7a2824b401aff46f4b1066e4a29c40c  core/hooks/herdr_kontext.py
- fp:b90d3a6ba8cfe0c1759f5ea82e6ecad1e129407289cb66290c66bef16f73c4f8  tests/test_herdr_kontext_1178.py
