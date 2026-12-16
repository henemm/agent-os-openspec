# Adversary Dialog — intake-nur-nachweis-994
Spec: docs/specs/fast/intake-nur-nachweis-994.md
Datum: 2026-12-16 12:01

## Checkliste
- [x] **AC-1:** Given ein offenes Issue mit gemergtem PR und jüngster Abnahme „nicht erreicht“ samt Zeile `Fehlt: Nachweis` / When `workflow.py nachweis <N>` läuft / Then Ausgabe `WEG=nachweis` mit dem Befundtext der Abnahme, und es entsteht kein Workflow.
- [x] **AC-2:** Given der Fall aus AC-1 / When der Befehl läuft / Then ist die Sitzung am Issue registriert; bei fremdem aktivem Eintrag bricht er mit Exit 1 ab, `--uebernehmen` übernimmt ihn.
- [x] **AC-3:** Given eine registrierte Nachweis-Sitzung / When `workflow.py nachweis <N> --fertig` läuft / Then ist der eigene Eintrag am Issue freigegeben, ohne dass ein Workflow abgeschlossen werden muss.
- [x] **AC-4:** Given die jüngste Abnahme enthält `Fehlt: Code` (auch zusammen mit `Fehlt: Nachweis`) / When der Befehl läuft / Then Ausgabe `WEG=bau` und es wird nichts am Issue registriert.
- [x] **AC-5:** Given kein verknüpfter gemergter PR, keine gültige Abnahme, jüngste Abnahme „erreicht“ oder ein geschlossenes Issue / When der Befehl läuft / Then Ausgabe `WEG=bau` ohne Registrierung.
- [x] **AC-6:** Given jüngste Abnahme „nicht erreicht“ ohne `Fehlt:`-Zeile (älterer Kommentar), sonst wie AC-1 / When der Befehl läuft / Then Ausgabe `WEG=pruefen` mit dem Befundtext; mit `--nur-nachweis` (die Sitzung hat den Text gelesen) gilt derselbe Weg wie in AC-1 und AC-2 samt Registrierung.
- [x] **AC-7:** Given `gh` fehlt oder die Abfrage scheitert / When der Befehl läuft / Then Ausgabe `WEG=bau` mit Fehlergrund und Exit 0, der Intake läuft wie bisher weiter.
- [x] **AC-8:** Given der Dirigent startet eine Abnahmesitzung / When er den Auftragstext baut / Then verlangt dieser bei „nicht erreicht“ die Zeile `Fehlt: Nachweis` oder `Fehlt: Code`.
- [x] **AC-9:** Given `/00-intake #<N>` / When der Befehl `WEG=nachweis` ergibt, oder `WEG=pruefen` und der Befundtext nennt nur fehlende Nachweise (dann Aufruf mit `--nur-nachweis`) / Then nennt die Anweisung diese Nachweise als nächsten Schritt statt Track und `workflow.py start`; nennt der Text fehlenden Code oder bleibt es unklar, gilt der bisherige Weg.
- [x] **AC-10:** Given die fehlenden Nachweise sind erbracht / When die Sitzung abschließt / Then schreibt sie den Beleg ans Issue, gibt mit `--fertig` die Registrierung frei und schließt das Issue, damit die Abnahme des Dirigenten erneut prüft.

## Dialog

### Runde 1
**Adversary:** Code gelesen, gezielte Tests (54 Dateien, `-n 4`, ohne vollen Lauf): 1200 passed, 0 failed (`adversary-targeted-tests.txt`). Ein lesender Lauf gegen ein echtes, geschlossenes Issue: `WEG=bau`, Grund geschlossen. Die AC-Tests ersetzen `issue_claim.register` und laufen nur in einem Projektordner; das Zusammenspiel zweier Sitzungen ist damit nicht belegt.
**Implementierer:** (nicht beteiligt, Kontext-Isolation)

### Runde 2
**Adversary:** Eigene Proben mit Ersatz-gh (Kommentare mit POST und PATCH), echtem `issue_claim`, Temp-Repo mit zwei Worktrees. (a) zweite Sitzung wird nicht abgewiesen und gibt mit `--fertig` den Eintrag der ersten frei; (b) `start` nach `nachweis` bricht an der eigenen Registrierung ab (Exit 1), erst nach `--fertig` Exit 0; (c) nach Uebernahme setzt ein erneuter Lauf den uebernommenen Eintrag wieder auf aktiv, zwei aktive Eintraege; (d) `Fehlt: Nachweis und Code`, `- Fehlt: Code` und `**Fehlt**: Code` neben `Fehlt: Nachweis` ergeben `WEG=nachweis`.
**Implementierer:** (nicht beteiligt)

### Runde 3 (Nachpruefung nach Behebung)
**Adversary:** Proben mit den neuen Ablagenamen, mit und ohne `CLAUDE_CODE_SESSION_ID`, echtes `issue_claim`, Ersatz-gh. F001: zweite Sitzung bekommt Exit 1, ihr `--fertig` laesst den fremden Eintrag aktiv. F002: `start` derselben Sitzung uebernimmt den eigenen Kommentar (Exit 0, ein aktiver Eintrag), `start` einer fremden Sitzung bricht ab. F003: nach Uebernahme bekommen erneuter Lauf und `start` Exit 1, ein aktiver Eintrag. F004: die vier frueheren Varianten ergeben bau. F005: Eintrag in `GITIGNORE_RUNTIME_ENTRIES`. F006: Nummer an beliebiger Stelle, unbekannte Schalter Exit 1, AC-Form unveraendert. F007: Stand ohne Kommentar-ID wird geloescht. Gezielte Tests (58 Dateien, `-n 4`): 1302 passed; `sync_skills.py --check` synchron.
**Implementierer:** F001 bis F007 behoben; F008 ist bestehendes Verhalten und bleibt.

## Stand der frueheren Befunde

F001, F002, F003, F004, F005, F006, F007: behoben und nachgeprueft (Runde 3). F008: offen als bekannte Grenze.

## Findings

Finding:
  ID: F008
  Severity: LOW
  Category: spec_violation
  Code reference: core/hooks/dirigent_abnahme.py:121
  Description: Steht das Issue auf `po`, gilt es nach dem Schliessen ohne neue Abnahme als erreicht. Bestehendes Verhalten, aus dem Code abgeleitet.
  Spec requirement: AC-10
  Conflict: Nur in diesem Sonderfall keine erneute Pruefung.
  Remediation: Bekannte Grenze.

Finding:
  ID: F009
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/nachweis.py:103
  Description: Wechselt die Sitzungskennung (vermutlich nach /clear; nicht nachgeprueft), meldet der Lauf den eigenen frueheren Eintrag als fremd; Weg heraus ist `--uebernehmen`, die alte Datei bleibt liegen. Ohne Kennung teilen zwei Sitzungen im selben Ordner den Stand.
  Spec requirement: AC-3
  Conflict: Randfall mit benanntem Ausweg.
  Remediation: Bei Bedarf in der Meldung oder Anweisung nennen.

Finding:
  ID: F010
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/nachweis.py:25
  Description: `1. Fehlt: Code` oder eine in Backticks gesetzte Zeile neben `Fehlt: Nachweis` wird nicht erkannt (Weg nachweis). Umgekehrt ergibt `Fehlt: Nachweis (Code ist ausgeliefert)` bau, also den bisherigen Weg.
  Spec requirement: AC-4
  Conflict: Abweichende Schreibweisen ausserhalb der verlangten Zeilenform.
  Remediation: Optional Nummernliste und Backticks zulassen.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/nachweis.py:68
  Evidence: Tests und Probe: WEG=nachweis mit Befund, kein Workflow.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/nachweis.py:144
  Evidence: Registriert je Sitzung; fremde Sitzung Exit 1, --uebernehmen uebernimmt, uebernommener Eintrag wird nicht reaktiviert.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/nachweis.py:185
  Evidence: Eigener Eintrag wird freigegeben, fremder bleibt aktiv, ohne Workflow.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/nachweis.py:81
  Evidence: Code in irgendeiner Fehlt-Zeile ergibt bau ohne Registrierung (Grenzen F010).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/nachweis.py:68
  Evidence: Geschlossen, kein Merge, keine Abnahme, erreicht ergeben bau (Tests, Runde 1).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/nachweis.py:68
  Evidence: Ohne Zeile pruefen, mit --nur-nachweis nachweis (Tests).
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/nachweis.py:91
  Evidence: Abfragefehler ergeben bau mit Grund und Exit 0 (Tests).
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_abnahme.py:290
  Evidence: Auftrag verlangt beide Zeilen; Auswertung der ersten Zeile unveraendert.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/commands/00-intake.md:33
  Evidence: Abschnitt 1d in Befehl und Skill, samt Rueckweg `--fertig`.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/commands/00-intake.md:36
  Evidence: Beleg, --fertig, Schliessen in dieser Reihenfolge (Sonderfall F008).
  Status: CONFIRMED

Weitere gepruefte Dateien:

Confirmation:
  AC: AC-9
  Code reference: core/hooks/workflow.py:3610
  Evidence: Verzweigung zur neuen Form; `start` uebernimmt den eigenen Nachweis-Eintrag (eigener_stand), die AC-Form bleibt.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: setup.py:87
  Evidence: Laufzeitstand steht in den gitignore-Eintraegen fuer Konsumenten.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
F001 bis F007 behoben; offen nur F008 bis F010 (LOW).
Tests: 1302 passed, 0 failed, 0 uebersprungen (gezielt, kein voller Lauf). Checklist: 10/10.

## Geprüfte Dateien

- sha256:7f7fec16b7aa33a897363bbd943b4c6a3188d2b69507da35761074ca6437fa86  core/commands/00-intake.md
- sha256:d24fdc6a60c2a16252d3e1bc253245c5369776818f867ad5364885e290264f16  core/hooks/dirigent_abnahme.py
- sha256:c386bae0bce539e4c904a66f2e6d63278e1c73b357ff7095172580c5049c9110  core/hooks/nachweis.py
- sha256:03f1f2b7b737ac6847efe82ca2427f7ff5df58826ca78ab44c854f3b95345d63  core/hooks/workflow.py
- sha256:a06ec2dee56ba4a4e7bec3c9a98c31ac9ef7ece4009b1f10ae01e0525bda0476  setup.py

## Prüfbasis

- base: 208db0a2010ea1cbf5c5e2ad2dbaba12d96aea49
- blob:e35dd316b143f04797059336af9f34f32c5beabb  core/commands/00-intake.md
- blob:7e59acdd81b1034ea8eee3ca46a17332a1aba4f0  core/hooks/dirigent_abnahme.py
- blob:e8a3b2291fd5f05552d723fa19836d596f72e179  core/hooks/nachweis.py
- blob:d32844d9c461e0bbf64649ff2c2e9aecff729621  core/hooks/workflow.py
- blob:47656ebe49a7cf1702fcc50f54aa31d9a3f40ee8  setup.py
- fp:ea7c4db92ae8058668139d3e60ee7b406de5212edfa40eba2c79b6d6ceed9f18  core/commands/00-intake.md
- fp:4da2866ceae5f25b281a2bca71beaad10b69da159b155d95852695d0201f87cd  core/hooks/dirigent_abnahme.py
- fp:9d3d317b896b35147273c93f446b55641464cfa1f399f0c00b20699c89953aea  core/hooks/nachweis.py
- fp:2895d3f8beb214e68a9b52e75b3cb4cf8caf408fd88fe26c95d64802f9342c37  core/hooks/workflow.py
- fp:dce62eeb796df95363b1bd87e1e42b223d5a93a896b89c1ae59fe81a53f7892a  setup.py

## Geprüfte Dateien

- sha256:7f7fec16b7aa33a897363bbd943b4c6a3188d2b69507da35761074ca6437fa86  core/commands/00-intake.md
- sha256:d24fdc6a60c2a16252d3e1bc253245c5369776818f867ad5364885e290264f16  core/hooks/dirigent_abnahme.py
- sha256:c386bae0bce539e4c904a66f2e6d63278e1c73b357ff7095172580c5049c9110  core/hooks/nachweis.py
- sha256:03f1f2b7b737ac6847efe82ca2427f7ff5df58826ca78ab44c854f3b95345d63  core/hooks/workflow.py
- sha256:a06ec2dee56ba4a4e7bec3c9a98c31ac9ef7ece4009b1f10ae01e0525bda0476  setup.py

## Prüfbasis

- base: 208db0a2010ea1cbf5c5e2ad2dbaba12d96aea49
- blob:e35dd316b143f04797059336af9f34f32c5beabb  core/commands/00-intake.md
- blob:7e59acdd81b1034ea8eee3ca46a17332a1aba4f0  core/hooks/dirigent_abnahme.py
- blob:e8a3b2291fd5f05552d723fa19836d596f72e179  core/hooks/nachweis.py
- blob:d32844d9c461e0bbf64649ff2c2e9aecff729621  core/hooks/workflow.py
- blob:47656ebe49a7cf1702fcc50f54aa31d9a3f40ee8  setup.py
- fp:ea7c4db92ae8058668139d3e60ee7b406de5212edfa40eba2c79b6d6ceed9f18  core/commands/00-intake.md
- fp:4da2866ceae5f25b281a2bca71beaad10b69da159b155d95852695d0201f87cd  core/hooks/dirigent_abnahme.py
- fp:9d3d317b896b35147273c93f446b55641464cfa1f399f0c00b20699c89953aea  core/hooks/nachweis.py
- fp:2895d3f8beb214e68a9b52e75b3cb4cf8caf408fd88fe26c95d64802f9342c37  core/hooks/workflow.py
- fp:dce62eeb796df95363b1bd87e1e42b223d5a93a896b89c1ae59fe81a53f7892a  setup.py

## Geprüfte Dateien

- sha256:7f7fec16b7aa33a897363bbd943b4c6a3188d2b69507da35761074ca6437fa86  core/commands/00-intake.md
- sha256:d24fdc6a60c2a16252d3e1bc253245c5369776818f867ad5364885e290264f16  core/hooks/dirigent_abnahme.py
- sha256:c386bae0bce539e4c904a66f2e6d63278e1c73b357ff7095172580c5049c9110  core/hooks/nachweis.py
- sha256:03f1f2b7b737ac6847efe82ca2427f7ff5df58826ca78ab44c854f3b95345d63  core/hooks/workflow.py
- sha256:a06ec2dee56ba4a4e7bec3c9a98c31ac9ef7ece4009b1f10ae01e0525bda0476  setup.py

## Prüfbasis

- base: 208db0a2010ea1cbf5c5e2ad2dbaba12d96aea49
- blob:e35dd316b143f04797059336af9f34f32c5beabb  core/commands/00-intake.md
- blob:7e59acdd81b1034ea8eee3ca46a17332a1aba4f0  core/hooks/dirigent_abnahme.py
- blob:e8a3b2291fd5f05552d723fa19836d596f72e179  core/hooks/nachweis.py
- blob:d32844d9c461e0bbf64649ff2c2e9aecff729621  core/hooks/workflow.py
- blob:47656ebe49a7cf1702fcc50f54aa31d9a3f40ee8  setup.py
- fp:ea7c4db92ae8058668139d3e60ee7b406de5212edfa40eba2c79b6d6ceed9f18  core/commands/00-intake.md
- fp:4da2866ceae5f25b281a2bca71beaad10b69da159b155d95852695d0201f87cd  core/hooks/dirigent_abnahme.py
- fp:9d3d317b896b35147273c93f446b55641464cfa1f399f0c00b20699c89953aea  core/hooks/nachweis.py
- fp:2895d3f8beb214e68a9b52e75b3cb4cf8caf408fd88fe26c95d64802f9342c37  core/hooks/workflow.py
- fp:dce62eeb796df95363b1bd87e1e42b223d5a93a896b89c1ae59fe81a53f7892a  setup.py

## Geprüfte Dateien

- sha256:7f7fec16b7aa33a897363bbd943b4c6a3188d2b69507da35761074ca6437fa86  core/commands/00-intake.md
- sha256:d24fdc6a60c2a16252d3e1bc253245c5369776818f867ad5364885e290264f16  core/hooks/dirigent_abnahme.py
- sha256:c386bae0bce539e4c904a66f2e6d63278e1c73b357ff7095172580c5049c9110  core/hooks/nachweis.py
- sha256:03f1f2b7b737ac6847efe82ca2427f7ff5df58826ca78ab44c854f3b95345d63  core/hooks/workflow.py
- sha256:a06ec2dee56ba4a4e7bec3c9a98c31ac9ef7ece4009b1f10ae01e0525bda0476  setup.py

## Prüfbasis

- base: 16cd0155d4685ed6cdc5399eef57833d65056b07
- blob:e35dd316b143f04797059336af9f34f32c5beabb  core/commands/00-intake.md
- blob:7e59acdd81b1034ea8eee3ca46a17332a1aba4f0  core/hooks/dirigent_abnahme.py
- blob:e8a3b2291fd5f05552d723fa19836d596f72e179  core/hooks/nachweis.py
- blob:d32844d9c461e0bbf64649ff2c2e9aecff729621  core/hooks/workflow.py
- blob:47656ebe49a7cf1702fcc50f54aa31d9a3f40ee8  setup.py
- fp:ea7c4db92ae8058668139d3e60ee7b406de5212edfa40eba2c79b6d6ceed9f18  core/commands/00-intake.md
- fp:4da2866ceae5f25b281a2bca71beaad10b69da159b155d95852695d0201f87cd  core/hooks/dirigent_abnahme.py
- fp:9d3d317b896b35147273c93f446b55641464cfa1f399f0c00b20699c89953aea  core/hooks/nachweis.py
- fp:2895d3f8beb214e68a9b52e75b3cb4cf8caf408fd88fe26c95d64802f9342c37  core/hooks/workflow.py
- fp:dce62eeb796df95363b1bd87e1e42b223d5a93a896b89c1ae59fe81a53f7892a  setup.py

## Geprüfte Dateien

- sha256:7f7fec16b7aa33a897363bbd943b4c6a3188d2b69507da35761074ca6437fa86  core/commands/00-intake.md
- sha256:d24fdc6a60c2a16252d3e1bc253245c5369776818f867ad5364885e290264f16  core/hooks/dirigent_abnahme.py
- sha256:c386bae0bce539e4c904a66f2e6d63278e1c73b357ff7095172580c5049c9110  core/hooks/nachweis.py
- sha256:03f1f2b7b737ac6847efe82ca2427f7ff5df58826ca78ab44c854f3b95345d63  core/hooks/workflow.py
- sha256:a06ec2dee56ba4a4e7bec3c9a98c31ac9ef7ece4009b1f10ae01e0525bda0476  setup.py

## Prüfbasis

- base: 16cd0155d4685ed6cdc5399eef57833d65056b07
- blob:e35dd316b143f04797059336af9f34f32c5beabb  core/commands/00-intake.md
- blob:7e59acdd81b1034ea8eee3ca46a17332a1aba4f0  core/hooks/dirigent_abnahme.py
- blob:e8a3b2291fd5f05552d723fa19836d596f72e179  core/hooks/nachweis.py
- blob:d32844d9c461e0bbf64649ff2c2e9aecff729621  core/hooks/workflow.py
- blob:47656ebe49a7cf1702fcc50f54aa31d9a3f40ee8  setup.py
- fp:ea7c4db92ae8058668139d3e60ee7b406de5212edfa40eba2c79b6d6ceed9f18  core/commands/00-intake.md
- fp:4da2866ceae5f25b281a2bca71beaad10b69da159b155d95852695d0201f87cd  core/hooks/dirigent_abnahme.py
- fp:9d3d317b896b35147273c93f446b55641464cfa1f399f0c00b20699c89953aea  core/hooks/nachweis.py
- fp:2895d3f8beb214e68a9b52e75b3cb4cf8caf408fd88fe26c95d64802f9342c37  core/hooks/workflow.py
- fp:dce62eeb796df95363b1bd87e1e42b223d5a93a896b89c1ae59fe81a53f7892a  setup.py
