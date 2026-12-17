# Adversary Dialog — issue-758-ac-ankreuzkaestchen
Spec: docs/specs/modules/ac-ankreuzkaestchen-758.md
Datum: 2026-12-17 21:53

## Checkliste
- [x] **Input:** Zeilen unter `## Acceptance Criteria`, mit oder ohne `[ ]`, `[x]`, `[X]`, mit oder ohne Fettschrift.
- [x] **Output:** Je AC ein Eintrag mit Label und Text, in Reihenfolge der Spec, ohne Kästchen.
- [x] **Side effects:** Jeder AC startet in der Prüf-Checkliste offen, auch bei `[x]` in der Spec, denn ein Haken in der Spec ist kein Beweis.
- [x] **AC-1:** Given eine Spec nur mit `- [x] **AC-1 (Lieferprobe):** …` und `- [x] **AC-2:** …` / When `adversary_dialog.py parse` läuft / Then werden beide Punkte gelistet statt „Keine Expected-Behavior-Punkte gefunden“
- [x] **AC-2:** Given eine gemischte Spec mit und ohne Kästchen (`[ ]`, `[x]`, `[X]`, ohne Fettschrift, Scheiben-Label AC-S6-1) / When `extract_ac_entries` liest / Then kommen alle Einträge in Reihenfolge, Label und Text ohne Kästchen
- [x] **AC-3:** Given eine Prüf-Checkliste aus einer solchen Spec / When sie erzeugt wird / Then gibt es je AC genau ein Kästchen und alle sind offen, auch bei `[x]` in der Spec
- [x] **AC-4:** Given `- [x] **AC-3 (nachgelagert):** …` / When die Spec gelesen und die Checkliste erzeugt wird / Then ist der AC als nachgelagert erkannt und in der Checkliste so gekennzeichnet
- [x] **AC-5:** Given eine freigegebene Spec nur mit Kästchen-ACs / When Edit-Gate und `spec-check` prüfen / Then sperrt das Gate nicht wegen fehlender ACs und `spec-check` meldet keinen fehlenden AC-Eintrag, ein Kästchen-AC unter 30 Zeichen wird von beiden als zu kurz gemeldet
- [x] **AC-6:** Given Einträge ohne Kästchen, eingerückte Unterpunkte und Kästchen außerhalb von `## Acceptance Criteria` / When `extract_ac_entries` liest / Then ist das Ergebnis unverändert gegenüber dem Stand vor der Änderung
- [x] **AC-7:** Given die Vorlage in `core/agents/spec-writer.md` / When ihr Acceptance-Criteria-Abschnitt gelesen wird / Then enthält er nummerierte Einträge, die `extract_ac_entries` erkennt, und das Generat `.claude/agents/spec-writer.md` stimmt überein

## Dialog

### Runde 1
**Adversary:** Behauptet ist: Kästchen-Zeilen zählen wie Zeilen ohne Kästchen. Beweise je Punkt, und zeigen die neuen Tests auf dem alten Code wirklich Rot?
**Implementierer:** (Beweise selbst erhoben, Bau-Sitzung nicht befragt.) Neue Testdatei gegen den alten `hook_utils.py`: 6 rot, 2 grün (Bestandsformate, Vorlage). Gesamtlauf am Stand: 7167 bestanden, 0 rot, 39 übersprungen (`test-run-output.txt`).

Confirmation:
  AC: Input
  Code reference: core/hooks/hook_utils.py:728
  Evidence: `[ ]`, `[x]`, `[X]`, Tab oder zwei Leerzeichen, mit und ohne Fettschrift werden erkannt (eigene Sonde).
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/hook_utils.py:782
  Evidence: raw enthält nur Label und Text, Reihenfolge der Spec, auch bei CRLF, Fortsetzungszeile und Unterpunkt.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/adversary_dialog.py:121
  Evidence: Checkliste entsteht aus raw, je AC ein offenes Kästchen, auch bei `[x]`.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/hook_utils.py:731
  Evidence: test_parse_listet_kaestchen_acs ruft die CLI als Subprozess; alt rot, neu grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/hook_utils.py:736
  Evidence: test_gemischte_spec_alle_eintraege_in_reihenfolge; alt rot, neu grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/hook_utils.py:782
  Evidence: test_checkliste_ein_offenes_kaestchen_je_ac prüft die Checklisten-Zeilen wörtlich.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/adversary_dialog.py:163
  Evidence: test_nachgelagerter_kaestchen_ac_gekennzeichnet; auch `AC-1 (nachgelagert)` ohne Fettschrift behält das Label.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/edit_gate.py:851
  Evidence: Edit-Gate und check_spec_content im Test; zusätzlich `workflow.py spec-check` auf eigener Datei: `[X]`-AC mit 4 Zeichen als zu knapp gemeldet, kein fehlender AC-Eintrag.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/hook_utils.py:781
  Evidence: Alte und neue Funktion über 1125 Markdown-Dateien (docs, openspec, tests): keine Abweichung. Eingerückt und `*` bleiben unerkannt.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/agents/spec-writer.md:116
  Evidence: Vorlage zeigt AC-1/AC-2; `sync_cloud_agents.py` lässt das Generat unverändert.
  Status: CONFIRMED

### Runde 2
**Adversary:** Alles bestanden in Runde 1 ist verdächtig. Randfälle, Altformate, weitere Aufrufer, Laufzeit, Testlauf selbst?
**Implementierer:** Nicht erkannt werden `- [x]**AC-1:**` (ohne Leerzeichen), `- []`, `- [  ]`, `- [-]`, doppeltes Kästchen, `-[ ]`, `- [ ] __AC-1:__`; alle liegen außerhalb der Spec-Schreibweisen. `- [ ] Criterion 1` und `- [x](url)` zählen nicht. Aufrufer: nur adversary_dialog.py, edit_gate.py, workflow.py, ci_spec_gate.py (über check_spec_content); Signatur unverändert.
Laufzeit: eine künstliche Zeile mit 20 000 Ziffern braucht rund 4 s, alt wie neu gleich (Bestand, keine Verschlechterung).
Erster Gesamtlauf: 43 rot, alle in `tests/test_evidence_gate_447.py`. Ursache: `_xc_env` (Zeile 180) wirft jedes PATH-Verzeichnis mit `xcrun` hinaus, auf macOS also `/usr/bin` samt `git`. Am Basisstand 12d84ebe identisch 43 rot. Mit einem git-Verweis in eigenem Ordner vorn im PATH: Datei 65/65 grün, Gesamtlauf 7167 bestanden, 0 rot. Kein Code und kein Test geändert. Nicht Teil von #758.
Hinweis ohne Befund: die unausgefüllte Vorlage besteht die AC-Prüfung, wie schon `templates/spec_template.md:83`; von AC-7 so verlangt.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 7167 passed, 0 failed, 39 übersprungen
Edge cases: All checked, none broken
Regressions: None found
Checklist: 10/10 points proven

## Geprüfte Dateien

- sha256:94dbd3349aee0e5c842ff191da603d473bb005816b6f81c8329789ee177b7ff8  core/agents/spec-writer.md
- sha256:d92f4aff7238be67263db73dda035f5f2e32e55b6fd01a43aba774cd4cc7770e  core/hooks/adversary_dialog.py
- sha256:061220d0382a083a16fd8b05895ff22e46bf44c1d12c1cc17cd0e3395641b02c  core/hooks/edit_gate.py
- sha256:60cb4b3cb9ba97cf042cde7555c2d8902f529ceebd7c8f0ecfddd9ad7afb1892  core/hooks/hook_utils.py

## Prüfbasis

- base: 12d84ebe06d1018a0bc74ce983d7cf9f1bc678d3
- blob:58725377cea161b16ca13943ef7d5baf699d2e3c  core/agents/spec-writer.md
- blob:9cbfd0b7082b17f56246c2e79fe8dbd065ea418a  core/hooks/adversary_dialog.py
- blob:53cee03ddbe32ee86828430eb5610096d5e0a307  core/hooks/edit_gate.py
- blob:7f3169222b7466695339cb26b3d8b88e6c32e261  core/hooks/hook_utils.py
- fp:f8c9eb00d5a901cd582017ae54f71f6b00cd6edae1e1da5c5341300ef235a09f  core/agents/spec-writer.md
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/adversary_dialog.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/edit_gate.py
- fp:2fb3ab88d3cd7a4e2368293b65ffbc65f70c1ebd6b08528d66c94eb74b3a9a57  core/hooks/hook_utils.py
