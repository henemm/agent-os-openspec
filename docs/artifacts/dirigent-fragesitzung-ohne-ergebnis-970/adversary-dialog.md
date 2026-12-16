# Adversary Dialog — dirigent-fragesitzung-ohne-ergebnis-970
Spec: docs/specs/fast/fix-970-fragesitzung-ohne-ergebnis.md
Datum: 2026-12-16 08:06

## Checkliste
- [x] **AC-1:** Ein PO-Fall ohne offene Frage und ohne ausgeschöpfte Anläufe erscheint weder in `wartet.json` noch in `wartet_auf_po` des Auftragsstands.
- [x] **AC-2:** Ein PO-Fall, dessen Fragesitzung `blocked` ist oder mit `❗ Du:`-Zeile ruht, erscheint in `wartet.json` als wartend auf den PO.
- [x] **AC-3:** Eine Fragesitzung mit offener Frage wird auch nach mehr als 30 Minuten Ruhe nicht geschlossen und nicht ersetzt.
- [x] **AC-4:** Endet eine Fragesitzung ohne Ergebnis (30 min ruhend oder Pane weg), startet der nächste Lauf genau eine Folgesitzung mit Hinweis auf den Fehlversuch.
- [x] **AC-5:** Je Störung starten höchstens drei Sitzungen; der Auftrag der dritten verlangt Lösen oder eine Frage an den PO per AskUserQuestion.
- [x] **AC-6:** Nach dem dritten Anlauf ohne Ergebnis entsteht genau ein Issue-Kommentar mit Frage an den PO, und der PO-Fall steht als wartend in `wartet.json`.
- [x] **AC-7:** Ein vorhandener Eintrag mit `geschlossen` und ohne Zähler (Stand von #948) führt im nächsten Lauf zu einer neuen Fragesitzung.
- [x] **AC-8:** Ein Issue-Kommentar „nochmal“ nach der Schlussfrage setzt den Zähler zurück, nimmt den Fall aus `wartet.json` und startet eine neue Fragesitzung.
- [x] **AC-9:** Der Auftrag einer Fragesitzung zu `abnahme_po` nennt für technische Reste den Rückweg in die Arbeit mit `dirigent.py abnahme neu` und der Issue-Kennung.

## Dialog

### Runde 1
**Adversary:** BROKEN mit F001 (HIGH, `anlauf`/`erschoepft` gingen bei Aussetzer verloren; 6 Sitzungen, 2 PO-Kommentare), F002 (MEDIUM, Du-Zeile mit Variation Selector nicht erkannt), F003 (LOW, CHANGELOG/Version fehlten).
**Implementierer:** alle drei behoben gemeldet (`_offen_halten`/`_zu`, `FRAGE_RE`, CHANGELOG und 4.48.76).

### Runde 2
**Adversary:** F001 und F002 am Code und mit den neuen Tests nachgeprüft: behoben. F003 nur teilweise: daraus F005. Gesamtsuite: 5766 bestanden, 63 fehlgeschlagen, 7 übersprungen (6 takt_896 wegen fehlendem flock, 57 wegen Versions-Bump; Gegenprobe in Wegwerfkopie mit vollständigem Bump: die 57 sind grün). Neue Stelle `_offen_halten` angegriffen: F004.
**Implementierer:** offen.

Finding:
  ID: F005
  Severity: HIGH
  Category: regression
  Code reference: README.md:5
  Description: Version nur in .claude-plugin/plugin.json und CLAUDE.md auf 4.48.76; README.md, .claude/commands/70-deploy.md, 80-workflow.md, 81-add-artifact.md und die skills/*/SKILL.md stehen auf 4.48.75. 57 Tests rot (test_skills_sync, test_readme_version_195 u. a.).
  Spec requirement: Scope und Definition of Done (Testlauf grün)
  Conflict: Testlauf ist rot.
  Remediation: Version in README und Befehlstexten nachziehen, dann `python3 scripts/sync_skills.py`.

Finding:
  ID: F004
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_po.py:120
  Description: `_offen_halten` prüft nur Abnahme-Status `po` und offenes Issue, nicht ob das Issue noch zu einem Auftrag gehört. Probe: PO-Fall mit Sitzung, dann `auftrag_remove` (ein anderer Auftrag läuft weiter): zwei weitere Sitzungen, ein PO-Kommentar, Fall steht in wartet.json. Vor der Korrektur wurde der Eintrag ausgetragen.
  Spec requirement: nicht geregelt
  Conflict: Entfernter Auftrag wird weiter bearbeitet; begrenzt auf drei Sitzungen, endet mit Schließen des Issues oder `abnahme neu`.
  Remediation: Nur offen halten, solange das Issue bzw. Epic noch in einem Auftrag steht; Test dafür.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_po.py:139
  Evidence: Filter auf `frage`/`erschoepft`; test_ac1.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_dienst.py:696
  Evidence: po_lauf vor _stand_wartet, beide sehen dieselbe Liste.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_stoerung.py:323
  Evidence: `FRAGE_RE` bzw. `blocked`; test_ac2 und test_f002 (F002 behoben).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_stoerung.py:26
  Evidence: Muster deckt Variation Selector, Doppelzeichen und TUI-Punkt ab, Satzmitte nicht.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_stoerung.py:350
  Evidence: Offene Frage wird nicht wegen Ruhe geschlossen; test_ac3.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_stoerung.py:267
  Evidence: Genau eine Folgesitzung; test_ac4 (beide).
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_stoerung.py:266
  Evidence: Grenze 3, auch nach Aussetzer: test_f001 (Zähler bleibt).
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_po.py:148
  Evidence: `_offen_halten` hält den Eintrag, `erschoepft` bleibt; test_ac5_ac6, test_f001 (F001 behoben, auch geschlossenes Issue und gescheiterte Statusabfrage).
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent_stoerung.py:266
  Evidence: Fehlender Zähler gilt als 1; test_ac7.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/dirigent_stoerung.py:229
  Evidence: Nur jüngere „nochmal“-Kommentare; test_ac8 (beide).
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/dirigent_stoerung.py:115
  Evidence: Auftrag nennt `dirigent.py abnahme neu <repo#n>`; test_ac9.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: BROKEN
F005 (HIGH, 57 rote Tests durch unvollständigen Versions-Bump), F004 (MEDIUM). F001 und F002 behoben. Tests: 5766 passed, 63 failed, 7 übersprungen. Checkliste: 9/9 bewiesen.

### Nachtrag des Orchestrators (nach Runde 2, nicht erneut unabhängig geprüft)
F005 (Versionsnummer) und F004 (entfernter Auftrag, Test test_f004_*) wurden danach behoben.
PO-Entscheidung per Auswahlfrage: "Erst beheben", ohne dritte Prüfrunde.
Gesamtsuite danach: 5825 bestanden, 6 fehlgeschlagen (alle test_dirigent_takt_896.py, flock fehlt lokal).

## Geprüfte Dateien

- sha256:19f5301e8bfe2b252faccae9372113f8031c4e246b7dfc4855cb5272a406aaa0  README.md
- sha256:8247fe1c20a81207b3db649097a40ce74e510ce57044b0d1cd18e04b13b8593b  core/hooks/dirigent_dienst.py
- sha256:cc007149717361329816e4b8a55972fe1fa34625853362be77d46d305547bf1c  core/hooks/dirigent_po.py
- sha256:ac2ed28147fcf953840574e681579042c3f079c1778df1740c85a62abbf9e363  core/hooks/dirigent_stoerung.py

## Prüfbasis

- base: 1bdf01cb3f043913aa736971e7a7f8e8fc0da4c2
- blob:7970de53a54cd76ab558b257aaed42593c25c651  README.md
- blob:d38bb18b722188cf4c9b4c56b262a8db80f4d80e  core/hooks/dirigent_dienst.py
- blob:4976e5f6a55658261ff0e668e6740f639e540bf9  core/hooks/dirigent_po.py
- blob:465e1b68c6f30371ec353ea7a538150f79f66f85  core/hooks/dirigent_stoerung.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  README.md
- fp:3ff1ea32353bee0d017d8ad1b3a86998aa15140e9c8a02eb06913be14dba0dad  core/hooks/dirigent_dienst.py
- fp:cc84e31a1b1d8b5969ba220f10e88f529c8809905df80f5cfae6952c66ad1ac0  core/hooks/dirigent_po.py
- fp:3d1433b0afeaa5325dcf3d9d3629984346371f9484ae8df0863da5e6b4c825ad  core/hooks/dirigent_stoerung.py

## Geprüfte Dateien

- sha256:440f18a52e9367598cb3814b9de5101f7fc3be56c48f4585399b58a73c10f879  README.md
- sha256:03531942a7baf40fd894064701900f27cf4c0af8d89c878e844a28b33b88f239  core/hooks/dirigent_dienst.py
- sha256:c0e23981c2c18ed53cf4b29be0f70b295a2cdd19c07f5469178cfea0be001f18  core/hooks/dirigent_po.py
- sha256:ac2ed28147fcf953840574e681579042c3f079c1778df1740c85a62abbf9e363  core/hooks/dirigent_stoerung.py

## Prüfbasis

- base: 1bdf01cb3f043913aa736971e7a7f8e8fc0da4c2
- blob:e045f7060c5fef64ea208a36b944ed4269973857  README.md
- blob:0cf3b8420553a449e96048b90f484b648e9ee2e1  core/hooks/dirigent_dienst.py
- blob:e0ead4953a02c5947fd0db876a87cb518240a439  core/hooks/dirigent_po.py
- blob:465e1b68c6f30371ec353ea7a538150f79f66f85  core/hooks/dirigent_stoerung.py
- fp:b2ed2ada52bb2c24e3d0ced0a2d6839ff43477997b817cdd9f450e98d13c0edf  README.md
- fp:1a5d97f023f03dc93e9ce1dbd45baa26016200ef979853dd39b1f45c0ce4c48f  core/hooks/dirigent_dienst.py
- fp:c00ce8cf56265fda32a60cc2e9781d5dda678fcf82511b1e6d56dd478666b13d  core/hooks/dirigent_po.py
- fp:3d1433b0afeaa5325dcf3d9d3629984346371f9484ae8df0863da5e6b4c825ad  core/hooks/dirigent_stoerung.py
