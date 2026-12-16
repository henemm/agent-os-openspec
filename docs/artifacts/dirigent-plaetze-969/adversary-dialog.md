# Adversary Dialog — dirigent-plaetze-969
Spec: docs/specs/fast/dirigent-plaetze-969.md
Datum: 2026-12-16

## Checkliste
- [x] **AC-1:** Wartende Sitzungen belegen keinen Platz.
- [x] **AC-2:** Arbeitende Sitzungen fremder Projekte, auch ohne Issue-Nummer, belegen Plätze.
- [x] **AC-3:** Wartende oder stehende Sitzung zum Issue: kein zweiter Start.
- [x] **AC-4:** Frischer Start belegt genau einen Platz.
- [x] **AC-5:** Arbeitende Frage-/Abnahme-/Abschluss-Sitzungen belegen Plätze, ohne Aktion.
- [x] **AC-6:** Zwei Aufträge: jede Sitzung und jeder Start zählt einmal.
- [x] **AC-7:** Die eigene Pane des Dirigenten belegt keinen Platz.

## Dialog

### Runde 1
**Adversary:** BROKEN. F001 (CRITICAL) vier rote Tests durch das Größenbudget von core/commands/dirigent.md; F002 (HIGH) Störung `stillstand` mit Fragesitzung auf vollem Rechner; F003 (MEDIUM) CLI-Überbuchung bei gleicher Issue-Nummer eines fremden Repos; F004-F006 (LOW).
**Implementierer:** F001, F002, F003, F006 behoben, je Verhalten erst roter Test. F004 (Frage-/Abnahmestarts erst ab `working` gezählt) und F005 (Doppelzählung ohne Issue-Nummer, max. 5 Min) bleiben bekannte Grenzen.

### Runde 2
**Adversary:** AMBIGUOUS. F001, F002, F003, F006 behoben; AC-1 bis AC-7 belegt. Neu F007 (MEDIUM): `ohne_platz` unterdrückt Stillstand auch bei null Kapazität.
**Implementierer:** F007 behoben, Test test_f007_repo_nirgends_erlaubt_meldet_stillstand (erst rot).
**Adversary (Rückfrage zu F007):** CONFIRMED; 370 passed, 6 skipped. VERIFIED.

### Runde 3
Zusatzrunde nach Zusammenführung auf den Hauptstand 208db0a2 (vom PO per override freigegeben).
**Adversary:** VERIFIED. AC-1 bis AC-7 belegt, 543 passed/6 skipped (Dirigent, Epic); volle Suite 6067 passed/9 skipped. Befunde nur LOW: F101 veraltete Kommentare („belegen keinen Platz“), F102/F103 Testlücken.
**Implementierer:** Kein Fix nach VERIFIED; F101 bis F103 als Folgearbeit an Epic #881 notiert.

Code reference: core/hooks/dirigent.py:236
Code reference: core/hooks/dirigent.py:299
Code reference: core/hooks/dirigent_dienst.py:175
Code reference: core/hooks/dirigent_po.py:55
Code reference: core/hooks/lage_uebersicht.py:331

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:202
  Evidence: Nur arbeitende Sitzungen und nicht erkennbare frische Starts zählen; test_ac1 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/lage_uebersicht.py:295
  Evidence: `alle` enthält die Agenten aller Projekte; bei vollen Rechnern weder Aufgabenstart noch Störungssitzung.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:249
  Evidence: Issue-Belegung unverändert in `_kandidaten`; test_ac3 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:182
  Evidence: Genau ein Platz je frischem Start, auch im CLI-Pfad.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_dienst.py:512
  Evidence: `_ohne_fragesitzungen` filtert `arbeitend` nicht; test_ac5 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/dirigent_dienst.py:174
  Evidence: Zusammenführung ohne Dubletten je (rechner, pane); test_ac6 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/dirigent.py:406
  Evidence: Eigene Pane auf dem lokalen Rechner wird übersprungen; beide test_ac7 grün.
  Status: CONFIRMED

Confirmation:
  AC: F007
  Code reference: core/hooks/dirigent.py:264
  Evidence: `ohne_platz` nur wahr bei vorhandener, aber belegter oder gesperrter Kapazität.
  Status: CONFIRMED

Code reference: core/hooks/dirigent_dienst.py:609
Code reference: core/hooks/dirigent_po.py:55

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:6bf28611ca6bcf0781faa190320c809726154f5a3281506872ef02d4280469fa  core/hooks/dirigent.py
- sha256:39a5ccda9179a7e511bc5b6cb82587ee4c168a98bac00c954165f583e0cf30d5  core/hooks/dirigent_dienst.py
- sha256:aeab4155c0093676c38ea398be9b5f61e9ebe49ac3050b5c40ac2985f56225df  core/hooks/dirigent_po.py
- sha256:8721d2be213150e2ac5fdae1b979a581cc27f2efc65ef81ce5ffdfae3f221cda  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 208db0a2010ea1cbf5c5e2ad2dbaba12d96aea49
- blob:b55d0332b20d0c9d0807151b9578961f4118cef2  core/hooks/dirigent.py
- blob:d21c31dc916f60defb344f1664464346debd2e47  core/hooks/dirigent_dienst.py
- blob:4c3678a537036675b7fbeb743e8228e20ec1a9e4  core/hooks/dirigent_po.py
- blob:f9c4115b52e1d3a1a7682237e8d0d833934f4d57  core/hooks/lage_uebersicht.py
- fp:fc1031f8c4fe457587f556cb9b728b05a5f085e1e9a5266447b0b56282d915fa  core/hooks/dirigent.py
- fp:c3f0762f7a9178217decaba6c980c3bb66932b1c459ec42fd5c4d4c8999e7c40  core/hooks/dirigent_dienst.py
- fp:cf2e5a531205be98e3d1cbc2539d99c95eab1f0a808664b67cac4c0051cf1ad1  core/hooks/dirigent_po.py
- fp:5c489c1f26d31a5e48f0650d5cf60f2e3f5d5dce09a16d6e353d5e876e3970cd  core/hooks/lage_uebersicht.py
