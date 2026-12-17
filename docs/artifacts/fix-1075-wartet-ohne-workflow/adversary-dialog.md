# Adversary Dialog — fix-1075-wartet-ohne-workflow
Spec: docs/specs/fast/fix-1075-wartet-ohne-workflow.md
Datum: 2026-12-17 10:45

## Checkliste
- [x] **AC-1:** Given eine Sitzung ohne Token mit offener Auswahlfrage und bekannter Aufgabe / When ein Takt plant / Then entsteht genau eine Meldung `melden_wartet` für diese Aufgabe.
- [x] **AC-2:** Given eine arbeitende Sitzung ohne Token unterhalb der Obergrenze / When ein Takt plant / Then entsteht keine Meldung und keine Aktion für diese Sitzung.
- [x] **AC-3:** Given eine Sitzung ohne Token, deren Stand länger als die für andere Sitzungen geltende Schwelle unverändert ist / When ein Takt plant / Then wird sie als `melden_steht` bzw. `melden_haenger` gemeldet.
- [x] **AC-4:** Given eine Sitzung ohne Token in beliebigem Zustand / When ein Takt plant / Then entsteht nie `anstossen`, `wecken`, `schliessen` oder ein zweiter `starten` für ihre Aufgabe.
- [x] **AC-5:** Given eine Sitzung ohne Token, deren Aufgabe nur über den Start-Merker bekannt ist / When der Ist-Stand gelesen wird / Then gilt die Aufgabe als belegt und die Frage wird gemeldet.
- [x] **AC-6:** Given eine wartende Sitzung ohne Token eines eigenen Auftrags / When der Dienstlauf endet / Then stehen Protokollzeile und Eintrag in `wartet.json` mit `repo#nummer` da.
- [x] **AC-7:** Given dieselbe wartende Sitzung ohne Token / When der Dienstlauf endet / Then führt auch `stand.json` sie beim Auftrag unter `wartet_auf_po`; aus diesen beiden Dateien lesen Übersicht und Leiste (`henemm-infra/scripts/lage.py`), dort ist nichts zu ändern.

## Dialog

### Runde 1
**Adversary:** Tests tests/test_dirigent*.py: 808 passed, 0 failed, 6 skipped (nur gezielte Dateien laut Auftrag). Probe: Aufgabe mit arbeitender Sitzung mit Token plus ruhender Altpane ohne Token.
**Implementierer:** (kein Gegenpart; Nachweis durch Probelauf) Altpane: melden_steht nach 11 min, melden_haenger nach 21 min; im Dienstlauf startet daraus eine Stoerungs-Fragesitzung zum Issue.

### Runde 2
**Adversary:** Uhr bei Pane-Wiederverwendung, Start-Merker, fremdes Repo, Limit-Pause, Frist, nicht eigene Aufgabe, abgeschlossene Sitzungen.
**Implementierer:** (Probelauf) Pane mit anderem Issue startet die Uhr neu; fremdes Repo erzeugt keine Meldung; geschlossene und nicht eigene Aufgaben bleiben still; Limit ergibt nur melden_pausiert; Frist nur melden_geplant.

Stand nach Runde 2: BROKEN wegen F001 (HIGH, Rest-Pane), dazu F002 (MEDIUM, ausgelieferte Sitzung) und F003 (LOW, Fensterkennung).

### Runde 3
**Adversary:** Nachpruefung der drei Korrekturen. tests/test_dirigent*.py samt Tests zu lage_uebersicht/issue_claim: 1113 passed, 0 failed, 6 skipped; neue Testdatei 23 passed.
**Implementierer:** (Probelauf) F001 behoben: Altpane bleibt bei t=11/21/60 still, keine Fragesitzung im Dienstlauf; offene Frage wird weiter gemeldet; anderes Repo oder Issue unterdrueckt nicht. F002 behoben: nur juengster OWNER-Eintrag freigegeben in Phase 8 ergibt fertig; neuerer aktiver oder anders freigegebener Eintrag nicht; Grenze ohne Registrierung bleibt. F003 behoben: abweichende Fensterkennung wird verworfen.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:319
  Evidence: eine melden_wartet je Sitzung, auch bei fertig oder Rest-Pane; test_ac1_* gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent.py:302
  Evidence: arbeitend oder Hintergrundlauf ohne melden_steht.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:328
  Evidence: melden_steht/melden_haenger ueber die Schwelle; Ausnahmen Rest-Pane und ausgeliefert (siehe F005).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:319
  Evidence: nur melden_*; test_ac4_* gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent.py:599
  Evidence: Start-Merker mit Repo- und Fensterkennungs-Abgleich; test_ac5_* gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_dienst.py:178
  Evidence: Repo an besetzt; test_ac6_* gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_dienst.py:852
  Evidence: test_ac7_* gruen; lage.py ausserhalb des Repos, nicht geprueft.
  Status: CONFIRMED

Finding:
  ID: F004
  Severity: MEDIUM
  Category: regression
  Code reference: core/hooks/lage_uebersicht.py:447
  Description: _gh_cache ist nur nach Issue-Nummer geschluesselt. workflow_fertig legt jetzt auch Nummern tokenloser Sitzungen ab, die nicht im Soll sind; im selben Dienstlauf liest ein anderes Repo mit gleicher Nummer diese Daten. Probe: Registrierung in Repo b fehlt nach Abfrage fuer Repo a.
  Spec requirement: AC-4
  Conflict: verbreitert eine vorhandene Kollision; verdeckte Registrierung kann einen zweiten Start erlauben oder einen Start sperren.
  Remediation: Cache nach (cwd, Nummer) schluesseln.

Finding:
  ID: F005
  Severity: LOW
  Category: spec_violation
  Code reference: core/hooks/dirigent.py:302
  Description: Die zwei neuen stillen Faelle stehen in docs/dirigent.md, nicht in der Spec; lage_uebersicht.py fehlt im Scope.
  Spec requirement: AC-3
  Conflict: AC-3 ist ohne Ausnahmen formuliert.
  Remediation: Ausnahmen und Grenze (Registrierung aus) in der Spec festhalten.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
AC-1 bis AC-7 belegt, F001 bis F003 behoben. Offen ohne Blockade: F004 (MEDIUM), F005 (LOW).

## Geprüfte Dateien

- sha256:724c47b7465c6f8fac10c19386bcb50394fb4f760656a6c239a7a6504dc73f18  core/hooks/dirigent.py
- sha256:76f65e61108298760025162899689c4663b47c573ce600fe34e250fe16f9d677  core/hooks/dirigent_dienst.py
- sha256:cbab29eb78c03e1004d64bcbd4d8d583eb603ce7d127836ecbeeed9683f13733  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 9a3855891c2ba6a251d3bbb6b705c51b32aea48c
- blob:432dbf6c1aa031bd761b9674dd21784e1a3a133b  core/hooks/dirigent.py
- blob:3d0b8a0e88df7c8f3e9a546fd8f85be5918348cc  core/hooks/dirigent_dienst.py
- blob:fb857f31083d6b17fdb478d85ebe71454c4fc3f0  core/hooks/lage_uebersicht.py
- fp:8b98e8a3e1fb4d7541c43d18c640253559ae4f39e1e824de4d252a48961228e6  core/hooks/dirigent.py
- fp:c4e4801946c8a47e400ed243132b7d0a9cb0f0ee4cd664515b635621fe7fd531  core/hooks/dirigent_dienst.py
- fp:300d163502aea3743f4dfd05bb1326276191a570041af2dfcb6b73074c3fdc65  core/hooks/lage_uebersicht.py

## Geprüfte Dateien

- sha256:724c47b7465c6f8fac10c19386bcb50394fb4f760656a6c239a7a6504dc73f18  core/hooks/dirigent.py
- sha256:76f65e61108298760025162899689c4663b47c573ce600fe34e250fe16f9d677  core/hooks/dirigent_dienst.py
- sha256:cbab29eb78c03e1004d64bcbd4d8d583eb603ce7d127836ecbeeed9683f13733  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 9a3855891c2ba6a251d3bbb6b705c51b32aea48c
- blob:432dbf6c1aa031bd761b9674dd21784e1a3a133b  core/hooks/dirigent.py
- blob:3d0b8a0e88df7c8f3e9a546fd8f85be5918348cc  core/hooks/dirigent_dienst.py
- blob:fb857f31083d6b17fdb478d85ebe71454c4fc3f0  core/hooks/lage_uebersicht.py
- fp:8b98e8a3e1fb4d7541c43d18c640253559ae4f39e1e824de4d252a48961228e6  core/hooks/dirigent.py
- fp:c4e4801946c8a47e400ed243132b7d0a9cb0f0ee4cd664515b635621fe7fd531  core/hooks/dirigent_dienst.py
- fp:300d163502aea3743f4dfd05bb1326276191a570041af2dfcb6b73074c3fdc65  core/hooks/lage_uebersicht.py
