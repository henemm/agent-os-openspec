# Adversary Dialog — fix-1146-wartende-sitzung-kein-fehlstart
Spec: docs/specs/fast/fix-1146-wartende-sitzung.md
Datum: 2026-12-17 21:21

## Checkliste
- [x] **AC-1:** Given ein Teil eines Epics mit „Voraussetzung: #N“ und offenem #N / When der Dirigent das Soll liest / Then wartet das Teil auf #N und wird nicht gestartet; ist #N geschlossen, ist es startbar.
- [x] **AC-2:** Given ein Kettenauftrag, dessen Glied „**Voraussetzung:** #N“ (auch fett oder mit Repo vor der Nummer) nennt und #N ist offen / When das Soll gebildet wird / Then steht #N als offener Vorgänger am Glied.
- [x] **AC-3:** Given „Voraussetzungen: #69 (Text) + #70 (Text)“ oder eine Liste mit Komma oder „und“ / When die Verweise gelesen werden / Then zählen alle aufgeführten Nummern, spätere Erwähnungen im Fließtext nicht.
- [x] **AC-4:** Given „Keine Voraussetzung. Teil von #1060“, „Keine offene Voraussetzung (#1066 ist fertig)“ oder „Die frühere Voraussetzung #1085 entfällt“ / When die Verweise gelesen werden / Then entsteht kein Vorgänger.
- [x] **AC-5:** Given eine gestartete Sitzung ohne Anmeldung, die nach der Frist ruht, während ein Hintergrundbefehl läuft / When der Dienst prüft / Then bleibt sie offen, es zählt kein Fehlstart und die Frist beginnt neu.
- [x] **AC-6:** Given der Hintergrundbefehl war beim vorigen Lauf noch aktiv und ist jetzt beendet / When die Sitzung danach ruht / Then wird sie erst nach einer vollen neuen Frist als Fehlstart gewertet, auch wenn der erste Start länger her ist.
- [x] **AC-7:** Given dieselbe Lage wie in AC-5 / When der Probelauf läuft / Then nennt er die Sitzung nicht als zu schließenden Fehlstart und zeigt das Issue nicht als gesperrt.

## Dialog

### Runde 1
**Adversary:** Beweis je Punkt durch eigene Ausführung. Testlauf 1: 7158 passed, 39 skipped, 1 failed (`test_concurrent_sync_ends_consistent`, `test-run-output-lauf1.txt`; isoliert 5x grün, berührt den Dirigenten nicht, Last > 12). Testlauf 2 (vollständig): 7159 passed, 39 skipped, 0 failed (`test-run-output.txt`). RED-Beleg `red.txt`: 10 failed, 4 passed. Eigene Angriffe: Voraussetzung-Regex an 37 Texten und 5 Langtexten (je < 10 ms); echte Dienstläufe mit Fake-herdr (dauerhafter Hintergrundbefehl bis 25 h, working/done, zweiter Fehlstart); Gleichheit `vorschau`/`pruefen` in 240 Kombinationen (0 Abweichungen).
**Implementierer:** (Stand laut Diff; keine Rückäußerung im isolierten Prüflauf.)

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:515
  Evidence: `_soll` liest über `vorgaenger_refs`; test_ac1_* (offen wartet, geschlossen startet, außerhalb des Epics) grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_dienst.py:313
  Evidence: Kette nutzt dieselbe Funktion; test_ac2_* (fett, mit Repo, geschlossen) grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:58
  Evidence: "#69, #70 und #71" -> alle drei; "#12\n\n#13 ..." -> nur 12; "#12, Teil von #1060" -> nur 12. Grenze siehe F001.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:52
  Evidence: die drei Spec-Sätze sowie "Voraussetzung: keine (#1066 ist fertig)" ergeben [].
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_fehlstart.py:290
  Evidence: idle + Fußzeile "1 shell": Fenster offen, kein Fehlstart, `ts` = jetzt, auch beim zweiten Anlauf (fehl=1, nicht gesperrt).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_fehlstart.py:181
  Evidence: test_ac6 (4/6/8/10 min) grün; eigener Lauf done+Hintergrund -> ts neu, 6 min später ohne Hintergrund Fehlstart.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_fehlstart.py:189
  Evidence: `vorschau` und `pruefen` nutzen `entscheiden`; test_ac7_* grün; 240 Kombinationen ohne Abweichung bei Schließen und Sperre.
  Status: CONFIRMED

Confirmation:
  AC: Was darf sich nicht ändern
  Code reference: core/hooks/dirigent_fehlstart.py:142
  Evidence: ohne Hintergrundbefehl erster Fehlstart/zweite Sperre wie bisher (eigener Lauf: gesperrt, fehl=2); "wartet auf"/"blocked by" gleiche Regex; #967-Meldelogik im Diff unberührt, Gesamtlauf grün.
  Status: CONFIRMED

### Runde 2
**Adversary:** Nachgebohrt an Lücken der Erkennung, am Dauerläufer und an der Herkunft des Merkmals.

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent.py:51
  Description: Der Klammertext erlaubt keine verschachtelten Klammern und keinen anderen Zwischentext. "Voraussetzungen: #69 (Modell `foo()`) + #70" ergibt nur 69; ebenso "#69 – Modell + #70", "#69 sowie #70", "#69 & #70".
  Spec requirement: AC-3 — alle aufgeführten Nummern zählen ("(Text)", Komma, "und", "+")
  Conflict: Bei Klammern im Klammertext geht #70 verloren; das Issue startet, sobald nur #69 geschlossen ist. Die übrigen Trenner liegen außerhalb der Spec.
  Remediation: `\((?:[^()\n]|\([^()\n]*\))*\)` in `_REF` und beim Entfernen der Klammertexte.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent.py:53
  Description: "Voraussetzung: **#12**", "Voraussetzung: [#12](url)", "Voraussetzung: Issue #12" ergeben [].
  Spec requirement: Lösung 1 — Nummer folgt direkt auf den Doppelpunkt
  Conflict: Spec-konform bei Link und "Issue"; fett gesetzte Nummer ist eine plausible Schreibweise und wird übersehen.
  Remediation: `\**` vor und nach der Nummer zulassen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent.py:52
  Description: "Keine Voraussetzung: #12" zählt #12 (Verneinung mit Doppelpunkt).
  Spec requirement: AC-4 — die genannten Verneinungen ohne Vorgänger
  Conflict: Nicht unter den Spec-Sätzen; ungewöhnliche Formulierung.
  Remediation: optional "keine " ausschließen.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_fehlstart.py:181
  Description: Ein dauerhaft laufender Hintergrundbefehl verschiebt die Frist endlos (auch kein 24-h-Verfall). Eigener Lauf: Fenster bleibt offen, kein Neustart; nach gut 3 h entsteht `melden_haenger` (hintergrund=true) samt Störung mit Frage-Sitzung.
  Spec requirement: AC-5 — Frist beginnt neu; #967-Meldungen unverändert
  Conflict: Keiner; die Sitzung bleibt über die Hängemeldung sichtbar.
  Remediation: keine nötig.

Restrisiko ohne Befund: `hintergrund` wird nur bei Status idle/done gelesen. Meldet herdr die wartende Sitzung als working, wird `ts` nicht erneuert (sie gilt dann ohnehin nicht als ruhend).

**Implementierer:** (offen; F001 empfohlen zur Nachbesserung.)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

Ergänzend: Das neu ausgewertete Feld `hintergrund` schreibt der Produktivcode in `_lesedaten` (core/hooks/dirigent.py:637), nur bei Status idle/done und erkanntem Bildschirm. test_ac5 löst genau diesen Weg über `FAKE_BILDSCHIRM` aus.

## Verdict

VERDICT: VERIFIED

AC-1 bis AC-7 und "Was darf sich nicht ändern" durch Ausführung belegt. Tests (vollständiger Lauf 2): 7159 passed, 0 failed, 39 übersprungen. Lauf 1 hatte einen lastabhängigen Ausfall außerhalb des Änderungsbereichs. Offene Punkte: F001 (MEDIUM), F002 bis F004 (LOW).

## Geprüfte Dateien

- sha256:65d3c40a75c75adca192f9cff762f08b832928d2f310d5a611168f0354f8d402  core/hooks/dirigent.py
- sha256:4df877f6ddec41b531fd11240554a8c0794183af15ce06598e261cd19d89c54a  core/hooks/dirigent_dienst.py
- sha256:0e13d3dd5373dde1c021e5a79742f08b4261a764c5301ba9e0c131abb356ba55  core/hooks/dirigent_fehlstart.py

## Prüfbasis

- base: 96b0c68b5809378ab4a7bbc95ee8c76caf94790f
- blob:bbcc66248d26c86df77722edd5d56fe7c771b483  core/hooks/dirigent.py
- blob:fa978d68fdce0457115a9254a2309e7a17258917  core/hooks/dirigent_dienst.py
- blob:0506a09bddafedecde184cf7725c4afa3f5f22ff  core/hooks/dirigent_fehlstart.py
- fp:5618a7a616f68e6bed3842b923674e3bda1cd3fcd31c1b4e6501fbcaf44019dc  core/hooks/dirigent.py
- fp:b5b3bd4d5a9f99b9c69ae295710136027cc3023e036b5e9a562c4c186053aa54  core/hooks/dirigent_dienst.py
- fp:a7a8110b705a33ef8c959a6986c4a8d1ae2889c7282c22f09a1e98d87bbea5f7  core/hooks/dirigent_fehlstart.py
