# Adversary Dialog — fix-1215-intake-regel
Spec: docs/specs/fast/intake-regel-1215.md
Datum: 2026-12-18 15:47

## Checkliste
- [x] **AC-1:** Given ein Vorhaben ohne benanntes Risiko und mit höchstens einer Code-Datei bzw. nur Doku/Konfiguration (~30 Zeilen) / When `workflow.py intake-rule` mit diesen Angaben läuft / Then lautet die Ausgabe `INTAKE_WORKFLOW=direct` samt Zeile `KRITERIUM=…`.
- [x] **AC-2:** Given ein normales Feature, das kein Risiko (Datenverlust, Sicherheit, Kundenwirkung) berührt, auch wenn es groß ist / When `intake-rule` läuft / Then lautet die Ausgabe `INTAKE_WORKFLOW=fast`.
- [x] **AC-3:** Given ein Vorhaben mit mindestens einem benannten Risiko UND großem Umfang (mehrere Module oder neue Schnittstelle) / When `intake-rule` läuft / Then lautet die Ausgabe `INTAKE_WORKFLOW=full`; ein Risiko bei kleinem Umfang ergibt `fast`, nie `full`.
- [x] **AC-4:** Given `workflow.py start <name> --type feature` ohne `--begruendung "<Kriterium>"` / When der Befehl läuft / Then erscheint ein Hinweis mit den Kriterien auf stderr, der Workflow wird trotzdem angelegt (Leitplanke, keine Sperre); mit `--begruendung` bleibt der Hinweis aus.
- [x] **AC-5:** Given `core/commands/00-intake.md` und `docs/bedienung.md` / When ein Mensch oder eine Sitzung sie liest / Then nennen beide die Regel „voll nur bei Risiko UND umfangreich, im Zweifel Fast Track“ und die Pflicht, Wahl plus Kriterium als Satz ins Issue zu schreiben.

## Dialog

### Runde 1
**Adversary:** Alle 12 Kombinationen risiko x umfang ausgefuehrt: keins/winzig=direct; keins/normal,gross=fast; Risiko+winzig/normal=fast; Risiko+gross=full (alle drei Risiken). Ohne Argumente: fast. Ungueltige Werte, fehlender Wert, unbekannter Schalter, Positionsargument: Exit 1 + Usage auf stderr. `start` in Wegwerf-Repo (HOME umgeleitet, OPENSPEC_ISSUE_CLAIM=0): `--type feature` ohne Begruendung -> HINWEIS auf stderr, Exit 0, Workflow-Datei angelegt; mit `--begruendung "..."` kein Hinweis; `--begruendung "Satz"` vor dem Namen: Name bleibt x1215c (kein Namensfang); leerer/Whitespace-Wert und fehlender Wert -> Hinweis, trotzdem angelegt; feature-fast und direct: kein Hinweis. Alte Regel "Im Zweifel Ja"/"ein Ja"/"Alle Nein" in 00-intake.md, bedienung.md, skills/00-intake/SKILL.md: kein Treffer. Vorbehalt: pytest ist in dieser Umgebung nicht installiert und qa_gate.test_command nicht konfiguriert; Testsuite daher NICHT ausgefuehrt, nur Verhalten manuell belegt.
Befund F001 (LOW, edge_case): `start x --begruendung --type feature` verschluckt `--type` als Begruendungswert (workflow.py:4298-4300); Leitplanke, kein Datenverlust.
**Implementierer:** (keine Antwort, nur Pruefung)

### Runde 2
**Adversary:** Gegenpruefung F001: gleiches Muster haben die uebrigen Wert-Optionen (`--issue`, `--score`, `--base`) in derselben Schleife; Verhalten konsistent, ohne Sperrwirkung, Spec fordert keine Validierung. Herabgestuft: nicht blockierend. Gegenpruefung "Hinweis nur bei feature": workflow.py:4326 prueft `== "feature"` nach Typvalidierung (4323), ungueltiger Typ bricht vorher ab. Gegenpruefung AC-5: 00-intake.md:17,19 und bedienung.md:36 nennen Regel, "im Zweifel Fast Track" und Pflicht Satz ins Issue. Keine weiteren Befunde.
**Implementierer:** (keine Antwort)

## Bestaetigungen
Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:7528
  Evidence: keins+winzig -> direct plus KRITERIUM-Zeile (manuell ausgefuehrt)
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:7538
  Evidence: kein Risiko, gross -> fast
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:7532
  Evidence: Risiko+gross=full, Risiko+kleiner Umfang=fast (9 Kombinationen)
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:4326
  Evidence: Hinweis stderr, Exit 0, Workflow angelegt; mit --begruendung still; Name unbeeinflusst (4298)
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: core/commands/00-intake.md:17
  Evidence: Regel + intake-rule/Issue-Pflicht (Z.19); docs/bedienung.md:36 ebenso
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: docs/bedienung.md:36
  Evidence: Regel "voll nur bei Risiko UND umfangreich, im Zweifel Fast Track" und Satz ins Issue
  Status: CONFIRMED

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:4298
  Description: `--begruendung` nimmt das naechste Token ungeprueft als Wert.
  Spec requirement: AC-4 — Leitplanke, keine Sperre
  Conflict: Nur bei fehlerhafter Eingabe; konsistent mit --issue/--score/--base.
  Remediation: optional Token mit "--" ablehnen.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict
VERDICT: VERIFIED
Alle 5 ACs manuell belegt; Tests nicht ausgefuehrt (kein pytest/test_command), Finding F001 LOW.

## Geprüfte Dateien

- sha256:ca1116655ed4fc8fcff75cca60f3245827a07ac825d496c5781117168bcc5180  core/hooks/workflow.py

## Prüfbasis

- base: cad643b8ab077ca0864a90d2b5c5822f9ae89e82
- blob:0046493e90b7926879ea9141445f505bd7df9288  core/hooks/workflow.py
- fp:c5b6e943e295e6f7f53b396f3cf0694f4bc438b7798da666959fcc66010c3782  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:c89953353a49a01135961b949677938faca6b4734f3fecd97daacfb1d0f4e9b7  core/commands/00-intake.md
- sha256:ca1116655ed4fc8fcff75cca60f3245827a07ac825d496c5781117168bcc5180  core/hooks/workflow.py
- sha256:a61b0c078ccb1e0c01c465efe91d49bb8e9511c8f61aef7d12d4d44afcf60abf  docs/bedienung.md

## Prüfbasis

- base: cad643b8ab077ca0864a90d2b5c5822f9ae89e82
- blob:846fb8b57f7ac13b5251f9576ad49a5aff00e2d3  core/commands/00-intake.md
- blob:0046493e90b7926879ea9141445f505bd7df9288  core/hooks/workflow.py
- blob:6f0922e4dde5dd3cdeebeff86b6b55200041bbac  docs/bedienung.md
- fp:bb7d45ed56dae0f5ec38662b75093e8e01e0ff4cea33110989bbfc8d93f268e2  core/commands/00-intake.md
- fp:c5b6e943e295e6f7f53b396f3cf0694f4bc438b7798da666959fcc66010c3782  core/hooks/workflow.py
- fp:262d8b06f56b24b8726f28449c4f1438b091466106dccdd4232053624250105f  docs/bedienung.md

## Geprüfte Dateien

- sha256:c89953353a49a01135961b949677938faca6b4734f3fecd97daacfb1d0f4e9b7  core/commands/00-intake.md
- sha256:ca1116655ed4fc8fcff75cca60f3245827a07ac825d496c5781117168bcc5180  core/hooks/workflow.py
- sha256:a61b0c078ccb1e0c01c465efe91d49bb8e9511c8f61aef7d12d4d44afcf60abf  docs/bedienung.md

## Prüfbasis

- base: cad643b8ab077ca0864a90d2b5c5822f9ae89e82
- blob:846fb8b57f7ac13b5251f9576ad49a5aff00e2d3  core/commands/00-intake.md
- blob:0046493e90b7926879ea9141445f505bd7df9288  core/hooks/workflow.py
- blob:6f0922e4dde5dd3cdeebeff86b6b55200041bbac  docs/bedienung.md
- fp:bb7d45ed56dae0f5ec38662b75093e8e01e0ff4cea33110989bbfc8d93f268e2  core/commands/00-intake.md
- fp:c5b6e943e295e6f7f53b396f3cf0694f4bc438b7798da666959fcc66010c3782  core/hooks/workflow.py
- fp:262d8b06f56b24b8726f28449c4f1438b091466106dccdd4232053624250105f  docs/bedienung.md
