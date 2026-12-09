---
spec_file: docs/specs/fast/wortlaut-tests-827.md
spec_sha256: 67b2807c62972dc138c00dffd33cbc001542564a749cbe66921895eee1aad40f
spec_frozen_sha256: db8cc89bec3999798e76f8a047db03978d025c1519798be5b78a3d75f1b5f016
---

# PO-Briefing: wortlaut-tests-827

- **Spec:** docs/specs/fast/wortlaut-tests-827.md
- **Issue:** #827
- **Erstellt:** 2026-12-09

## Was gebaut wird

26 Prüfungen, die an harmlosen Umformulierungen scheitern, werden auf echte Schnittstellen umgestellt oder begründet gestrichen.

## Definition of Done

Jede der 26 Prüfungen ist umgestellt, begründet gestrichen oder als bewusst behalten markiert; volle Testsuite grün, Version veröffentlicht.

## Wie geprüft wird

Probeläufe zeigen: Umformulierungen lassen Tests grün, fehlende Schnittstellen machen sie rot; Vollständigkeit und unveränderte Texte prüft nur die Durchsicht.

## Kritische Anmerkungen

- Elf der 26 Prüfungen entfallen ersatzlos; die Spec verweist auf bestehende Verhaltenstests, das Ticket erlaubt Streichen reiner Prosa.
- Ob jede Entscheidung der Bestandsliste folgt, wurde nur gegen das Ticket geprüft, nicht gegen die Liste selbst.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
