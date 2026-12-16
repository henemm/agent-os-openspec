# Adversary Dialog — epic-teile-repo-nummer-989
Spec: docs/specs/fast/epic-teile-repo-nummer-989.md
Datum: 2026-12-16 10:37

## Checkliste
- [x] **AC-1:** Given ein Sub-Issue mit `repository_url` eines anderen Repos / When das Soll des Epic-Auftrags ermittelt wird / Then trägt das Teil dieses Repo, nicht das Repo des Epics.
- [x] **AC-2:** Given Runde `nicht_erreicht` mit gemerktem Teil `<epic-repo>#5` und alle Teile fertig / When ein Teil `<anderes-repo>#5` dazukommt / Then startet eine neue Epic-Abnahme.
- [x] **AC-3:** Given eine alte Ablage mit reinen Zahlen und unveränderte Teile des Epic-Repos / When der Dienst läuft / Then startet keine neue Epic-Abnahme.
- [x] **AC-4:** Given ein Epic mit Teilen aus zwei Repos / When die Epic-Abnahme oder die Abschluss-Sitzung startet / Then steht `teile` als Liste `repo#n` in der Ablage.
- [x] **AC-5:** Given ein Epic mit fremdem Teil, dessen Abnahme unter seinem Repo noch offen ist / When die Abschluss-Sitzung angefordert wird / Then wird die Anforderung mit „Teile nicht fertig“ abgelehnt.

## Dialog

### Runde 1
**Adversary:** F001 (HIGH): `_soll` setzte `repo` auch bei Teilen des Epic-Repos auf den GitHub-Namen; bei abweichendem Ordnernamen falsche Schlüssel, neue Runde aus alter Ablage (AC-3) und `anfordern` übersieht laufende Abnahme. F002-F004 (LOW, Altbestand). Verdict BROKEN.
Code reference: core/hooks/dirigent.py:323
**Implementierer:** F001 behoben (`repo` nur bei `repository_url` abweichend von der des Epics), Tests zuerst rot. F002-F004 als Issue #993 ausgelagert.

### Runde 2
**Adversary:** F001-Probe wiederholt und behoben; gh-Fehlerfall, fehlende URL, Mutationen geprüft. F005 (LOW): Schutz `epic_url and` ohne eigenen Test. Volle Suite: 43 rote Tests in test_evidence_gate_447.py, identisch am Basis-Commit (PATH ohne git), mit git im PATH grün. Verdict VERIFIED.
AC-1 CONFIRMED. Code reference: core/hooks/dirigent.py:324
AC-1 CONFIRMED. Code reference: core/hooks/dirigent_dienst.py:254
AC-2 CONFIRMED. Code reference: core/hooks/dirigent_epic.py:348
AC-3 CONFIRMED. Code reference: core/hooks/dirigent_epic.py:186
AC-4 CONFIRMED. Code reference: core/hooks/dirigent_epic.py:223
AC-4 CONFIRMED. Code reference: core/hooks/dirigent_abschluss.py:200
AC-5 CONFIRMED. Code reference: core/hooks/dirigent_abschluss.py:464
**Implementierer:** Kein weiterer Fix.

**Nachtrag Orchestrator nach dem Aufsetzen auf den Hauptstand (kein dritter Prüflauf):** #982 (e4de39e1) deckt Spec-Punkte 1 und 2 inzwischen ab (Erkennung über `parent_issue_url`, eigene Teile ohne `repo`); die eigene Änderung an `dirigent.py` und `dirigent_dienst.py` entfiel, ebenso die in `dirigent_abschluss.anfordern`. Geblieben sind `teile` als `repo#n` (`dirigent_epic.py`, `dirigent_abschluss._starten`). Zeilenbezüge zu AC-1 auf den Hauptstand-Code angepasst; die volle Suite lief danach neu.


## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict: VERIFIED
VERIFIED

## Geprüfte Dateien

- sha256:5b81a4da8ef99def61da7b0f36cb3d46893099749ec00b9f3a5f75351c4ce645  core/hooks/dirigent.py

## Prüfbasis

- base: 1937fa1e4e00439a7e9fed4640730f0357c0ba4d
- blob:101a4688b37d829d3be5e1d52654c7c2952f837f  core/hooks/dirigent.py
- fp:df284ffef8669078548a4a15f5c3eb5ff75856b85f0f76fe6afb3f864dd1b312  core/hooks/dirigent.py

## Geprüfte Dateien

- sha256:5b81a4da8ef99def61da7b0f36cb3d46893099749ec00b9f3a5f75351c4ce645  core/hooks/dirigent.py

## Prüfbasis

- base: 1937fa1e4e00439a7e9fed4640730f0357c0ba4d
- blob:101a4688b37d829d3be5e1d52654c7c2952f837f  core/hooks/dirigent.py
- fp:df284ffef8669078548a4a15f5c3eb5ff75856b85f0f76fe6afb3f864dd1b312  core/hooks/dirigent.py

## Geprüfte Dateien

- sha256:32d92739e5041ecef84db9f77de7c244c0d9f0e1cd2c159945dd96d027764250  core/hooks/dirigent.py

## Prüfbasis

- base: cc99564090900ac427dcd16844a878b15f627323
- blob:1361a8c85ef94199686a48fa0f152a50ddb03d10  core/hooks/dirigent.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/dirigent.py
