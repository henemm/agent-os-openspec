# Adversary Dialog — fix-968-dirigent-doppelte-fragen
Spec: docs/specs/fast/fix-968-dirigent-doppelte-fragen.md
Datum: 2026-12-16 08:03

## Checkliste
- [x] **AC-1:** Bei zwei Aufträgen desselben Repos und einer hängenden Sitzung startet ein Lauf genau eine Fragesitzung, und zwar für den Auftrag, zu dessen Aufgaben die Sitzung gehört.
- [x] **AC-2:** Gehört das Issue der hängenden Sitzung zu beiden Aufträgen, entsteht je Lauf genau eine Meldezeile und insgesamt eine Fragesitzung; das gilt auch in Folgeläufen, in denen das Soll eines der beiden Aufträge nicht ermittelbar ist.
- [x] **AC-3:** Sitzungen fremder Aufträge belegen weiterhin Plätze: ein Auftrag startet auf einem dadurch vollen Rechner nichts.
- [x] **AC-4:** Störungseinträge in `stoerungen.json` werden nur vom Auftrag ausgetragen, dessen Präfix sie tragen; vorhandene Einträge bleiben ohne Umstellung lesbar.
- [x] **AC-5:** Die volle Testsuite ist mit `pytest -n 4` grün. — Lauf des Orchestrators: 5814 passed, 13 skipped, exit 0 (test-run-output.txt)

## Dialog

### Runde 1
**Adversary:** Diff der drei Hooks gelesen; `tests/test_dirigent_doppelfragen_968.py` und `tests/test_dirigent*.py` mit `-n 4`: 335 bestanden, 6 übersprungen. Die neuen Tests liefern für Fragesitzungen nie eine Pane, der Weg "offene Fragesitzung beim Wechsel des Zuständigen" ist damit ungetestet. Der Folgelauf-Test deckt nur "erst fragt A, dann fällt A aus" ab, nicht die umgekehrte Reihenfolge.
**Implementierer:** nicht befragt (Kontexttrennung).

### Runde 2
**Adversary:** Wegwerf-Tests außerhalb des Repos, alle herdr/gh-Stellen gefälscht, gegen Arbeitsstand und `HEAD` verglichen. (a) A fällt im ersten Lauf aus, B fragt zu #888, A erholt sich: B schließt seine Fragesitzung mit Kommentar "Stoerung behoben" (Hänger besteht weiter), im dritten Lauf startet A eine zweite Fragesitzung; ohne Pane ebenfalls zwei. (b) Gemeinsames Issue wartet auf den PO: nach 16 Minuten startet der zweite Auftrag eine Stillstand-Fragesitzung; auf `HEAD` keine.
**Implementierer:** nicht befragt (Kontexttrennung).

### Runde 3 (Gegenprüfung nach Fix)
**Adversary:** Stand nach dem Fix (`roh`, `bestehend`) geprüft. Repro wiederholt: (a) A fällt zuerst aus und kehrt zurück: genau eine Fragesitzung zu #888, B behält seinen Eintrag, kein "Stoerung behoben" dafür, mit und ohne Pane. (b) Keine Stillstand-Frage mehr. Zusätzlich: Fragesitzung des Vertreters schließt nach 30 min idle, bleibt als `geschlossen` ohne Nachfrage, fällt nach Behebung weg, ein neuer Vorfall fragt genau einmal; Altbestand mit zwei Panes und ein einzelner fremder Alteintrag werden abgebaut. Hinweis: Eine fremde `conftest.py` im gemeinsamen Scratchpad (schaltet `roh` ab) verfälschte zunächst die Läufe; gewertet sind nur die Läufe aus einem isolierten Unterordner. `tests/test_dirigent*.py` mit `-n 4`: 337 bestanden, 6 übersprungen.
**Implementierer:** F001 und F002 behoben, zwei neue Tests.

## Behobene Befunde (Runde 2, in Runde 3 gegengeprüft)

- F001 (kritisch, zweite Fragesitzung und falsche Behoben-Meldung beim Wechsel des Zuständigen): behoben.
- F002 (hoch, falscher Stillstand beim nicht zuständigen Auftrag): behoben.

## Findings

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_stoerung.py:168
  Description: `_anderswo_gefragt` betrachtet nur angemeldete Aufträge. Wird der fragende Auftrag von Hand entfernt, während seine Fragesitzung offen ist, kann ein anderer eine zweite starten. (Am Code abgeleitet, nicht ausgeführt.)
  Spec requirement: AC-2, Spec Punkt 3 ("angemeldeter Auftrag")
  Conflict: Entspricht dem Spec-Wortlaut, nicht blockierend.
  Remediation: Bei Bedarf Einträge mit Pane nicht mehr angemeldeter Aufträge mit berücksichtigen.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_stoerung.py:184
  Description: Hat der Vertreter B gefragt und fällt sein Soll danach dauerhaft aus, trägt niemand seinen Eintrag aus. Verschwindet der Hänger und kommt wieder, fragt der zuständige A nicht, solange B ausfällt (ausgeführt).
  Spec requirement: AC-2, Spec Punkt 3 und 5
  Conflict: Seltener Doppelausfall; der Ausfall von B wird selbst als Störung gemeldet. Nicht blockierend.
  Remediation: Bei Bedarf darf der Zuständige fremde Einträge zu behobenen Störungen nicht mehr berücksichtigen.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:228
  Evidence: `melden_*` nur für eigene Paare; `test_ac1_*` grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_stoerung.py:184
  Evidence: `bestehend` hält den Eintrag des Vertreters, solange der ungefilterte Plan die Störung meldet; eigener Repro und `test_f001_*` grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_dienst.py:649
  Evidence: Stillstand-Prüfung erhält wieder den ungefilterten Plan; keine Zusatzfrage (`test_f002_*`, Repro).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:232
  Evidence: `belegt` und freie Plätze lesen weiter alle Sitzungen; `test_ac3_*` grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_stoerung.py:206
  Evidence: Austragen nur bei eigenem Präfix, Format unverändert; `test_ac4_*` grün.
  Status: CONFIRMED

AC-5: nicht Teil dieser Prüfung, die volle Suite läuft laut Auftrag separat und muss grün sein.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
AC-1 bis AC-4 bewiesen; F001 und F002 behoben; F003 und F004 nicht blockierend. Vorbehalt: AC-5 ist durch den separaten Gesamtlauf nachzuweisen.

## Geprüfte Dateien

- sha256:dfea78664cee1528fd57b10b4532423699968ae3cde9d27c44a63c1855881c38  core/hooks/dirigent.py
- sha256:c8713ee8bdcefe4f0eee32853d035a0860293beb0f28ce8ab4d272adc3c8cbfb  core/hooks/dirigent_dienst.py
- sha256:a6c1c07224ee0bf0a1d0cd92b17651498d60174d31d1681abd50da5a6e3c9331  core/hooks/dirigent_stoerung.py

## Prüfbasis

- base: 1bdf01cb3f043913aa736971e7a7f8e8fc0da4c2
- blob:85c45c3642a4e22940734511a0cadd759f2314b1  core/hooks/dirigent.py
- blob:4684db2b40871ace65191d72f1842b3cb6bc79f8  core/hooks/dirigent_dienst.py
- blob:09b23702fe471b9e12d20c402a6e88ee8d918791  core/hooks/dirigent_stoerung.py
- fp:e5d627afae2d8846ad6216245944da2142ae4567db0cdab4540bd0d5e9231b96  core/hooks/dirigent.py
- fp:740956f53bd00b00a01649b059f26b4c13e2889db3ab92e563f958ba55c053d9  core/hooks/dirigent_dienst.py
- fp:f885391e1bf7fe6ab47e49b075a6c62057c2103ae1b92721fce41632a86858aa  core/hooks/dirigent_stoerung.py

## Geprüfte Dateien

- sha256:dfea78664cee1528fd57b10b4532423699968ae3cde9d27c44a63c1855881c38  core/hooks/dirigent.py
- sha256:c8713ee8bdcefe4f0eee32853d035a0860293beb0f28ce8ab4d272adc3c8cbfb  core/hooks/dirigent_dienst.py
- sha256:a6c1c07224ee0bf0a1d0cd92b17651498d60174d31d1681abd50da5a6e3c9331  core/hooks/dirigent_stoerung.py

## Prüfbasis

- base: 1bdf01cb3f043913aa736971e7a7f8e8fc0da4c2
- blob:85c45c3642a4e22940734511a0cadd759f2314b1  core/hooks/dirigent.py
- blob:4684db2b40871ace65191d72f1842b3cb6bc79f8  core/hooks/dirigent_dienst.py
- blob:09b23702fe471b9e12d20c402a6e88ee8d918791  core/hooks/dirigent_stoerung.py
- fp:e5d627afae2d8846ad6216245944da2142ae4567db0cdab4540bd0d5e9231b96  core/hooks/dirigent.py
- fp:740956f53bd00b00a01649b059f26b4c13e2889db3ab92e563f958ba55c053d9  core/hooks/dirigent_dienst.py
- fp:f885391e1bf7fe6ab47e49b075a6c62057c2103ae1b92721fce41632a86858aa  core/hooks/dirigent_stoerung.py
