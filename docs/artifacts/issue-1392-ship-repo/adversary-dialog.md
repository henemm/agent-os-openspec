# Adversary Dialog — issue-1392-ship-repo
Spec: docs/specs/fast/issue-1392-ship-repo.md
Datum: 2026-12-21

Berichte des implementation-validator, von der Hauptsitzung eingetragen.

## Checkliste
- [x] **AC-1:** Given ein `origin` mit Push-Adresse auf github.com oder ssh.github.com (HTTPS-, SSH- oder scp-Schreibweise) / When `scripts/ship.py` gh aufruft / Then erhält jeder gh-Aufruf `GH_REPO=<owner>/<repo>` aus genau dieser Push-Adresse, auch wenn ein anderes Remote existiert; Anlegen und Suchen nennen weiterhin `--head <zweig>`.
- [x] **AC-2:** Given ein `origin` auf einem anderen Host, ein lokaler Pfad oder kein `origin` / When `scripts/ship.py` gh aufruft / Then setzt ship.py kein eigenes `GH_REPO` und gh verhält sich wie bisher.
- [x] **AC-3:** Given `gh pr create` scheitert und meldet zusätzlich `Warning: N uncommitted change(s)` / When ship.py den Fehler ausgibt / Then enthält die Meldung den eigentlichen Fehlertext, aber diese Warnzeile nicht.
- [x] **AC-4:** Given stdout oder stderr von `qa_gate.py --run` zeigt auf die Belegdatei `test-run-output.txt` des Workflows / When das Gate startet / Then bricht es mit einem Hinweis ab, ohne den Testbefehl auszuführen oder einen Stempel zu schreiben.
- [x] **AC-5:** Given die Anleitung zu `/50-implement`, Schritt 8d (Befehl und generierter Skill) / When man sie liest / Then steht dort, dass das Gate die Belegdatei selbst schreibt und die Ausgabe nie dorthin umgeleitet werden darf.

## Dialog

### Runde 1
**Adversary:** Diff gegen 645a1691 und Randfälle geprüft.

Finding:
  ID: F001
  Severity: CRITICAL
  Category: regression
  Code reference: core/commands/50-implement.md:94
  Description: Datei auf 8090 Bytes, 4 Budget-Tests rot.
  Spec requirement: Definition of Done, "Suite grün"
  Conflict: Größenbudgets verletzt.
  Remediation: Satz kürzen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: scripts/ship.py:69
  Description: `GH_REPO` ohne Host; bei abweichendem `GH_HOST` löst gh ihn dort auf.
  Spec requirement: AC-1
  Conflict: Im Wortlaut erfüllt.
  Remediation: Keine Pflicht.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/qa_gate.py:730
  Description: `| tee test-run-output.txt` wird nicht erkannt (aus dem Code gefolgert, nicht gemessen).
  Spec requirement: AC-4, "Pipe läuft wie bisher"
  Conflict: Kein Spec-Verstoß.
  Remediation: Keine Pflicht.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: scripts/ship.py:58
  Description: `git@github.com:/own/rep.git` wurde nicht erkannt.
  Spec requirement: AC-1
  Conflict: ship.py verhielt sich wie bisher.
  Remediation: `:/?` in der scp-Alternative.

**Implementierer:** F001 und F004 behoben. F002, F003 ohne Änderung.

### Runde 2
**Adversary:** F001, F004 behoben.

Finding:
  ID: F005
  Severity: CRITICAL
  Category: regression
  Code reference: core/commands/50-implement.md:94
  Description: Voller Belegpfad entfallen, 1 Test rot.
  Spec requirement: Definition of Done, "Suite grün"
  Conflict: 1 failed, 2434 passed.
  Remediation: Pfad wieder einsetzen.

**Implementierer:** Pfad wieder eingesetzt, anderswo gekürzt, Absatz in docs/befehle/50-implement.md ergänzt.

### Runde 3
**Adversary:** Nachprüfung nach "override" des PO. F005 behoben (core/commands/50-implement.md:94, skills/50-implement/SKILL.md:110). Neuer Absatz docs/befehle/50-implement.md:132 passt zu core/hooks/qa_gate.py:762. Gezielter Lauf: 3231 passed, 3 skipped, 0 failed. Keine neuen Befunde.

Confirmation:
  AC: AC-1
  Code reference: scripts/ship.py:72
  Evidence: `_gh` setzt `GH_REPO` aus `git remote get-url --push origin`; Tests grün, echte gh beachtet die Variable.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: scripts/ship.py:75
  Evidence: Ohne GitHub-Treffer `env=None`; getestet.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: scripts/ship.py:360
  Evidence: Nur die Warnzeile wird gefiltert; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/qa_gate.py:762
  Evidence: Prüfung vor Testbefehl und Stempel; Tests grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: skills/50-implement/SKILL.md:110
  Evidence: Befehl und Skill enthalten den Satz; Tests grün.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
F002 und F003 (LOW) bleiben offen, nicht blockierend.

## Geprüfte Dateien

- sha256:6296d5dbc7c0427891d536bedb24cb1fe5503f2faf1ba04c466bf6f5b4320323  core/commands/50-implement.md
- sha256:b786d1aa313b25cc6d08a85bb6520ea97a39a52d910e6a6981d003ae257c24d5  core/hooks/qa_gate.py
- sha256:ca2cc761b8bc3f31365358f1ed91457fd9e3b140793c840c92645f758802045b  scripts/ship.py
- sha256:c78173f2a987382f42402ccd73f3c5687dae9cf8541d0c9ad888f9f1db5d0392  skills/50-implement/SKILL.md

## Prüfbasis

- base: 645a1691add0fa95fb684137c87014e827ae60f4
- blob:c9a9429fe548d7c4f8b5324fe9a1198b25faf192  core/commands/50-implement.md
- blob:c686a62c2ff35a206eb54dab592a7fdf46f76a35  core/hooks/qa_gate.py
- blob:b51503ea56cfc18083708673fb4081481052795b  scripts/ship.py
- blob:87f9d6b40e804bdb2381f202e3a3050eecd5f9c1  skills/50-implement/SKILL.md
- fp:a0264fd5ef575735e22d1dcfbd2476c6494aea7a95bd62151e88e1fee6d87a4a  core/commands/50-implement.md
- fp:b4cfc110094b06d129b5c97bf9507ae32276216c130501c5dff1aa130b2ef3dc  core/hooks/qa_gate.py
- fp:d09235d1d7c5ea16f229bc90aadcc43671f7ead670936787d1826dd4ee381b6f  scripts/ship.py
- fp:a0264fd5ef575735e22d1dcfbd2476c6494aea7a95bd62151e88e1fee6d87a4a  skills/50-implement/SKILL.md
