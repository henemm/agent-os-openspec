---
spec_file: docs/specs/fast/hc-run-bg-label-1536.md
spec_sha256: 73e22bf490a46e3e2021b8f241a3fde358c48aad2e8403ab8a73062a458195f2
spec_frozen_sha256: 94be5f678fa20ee66f020f16b9c1fcbf497050241ac94703eecdc787aa3d9576
---

# PO-Briefing: hc-run-bg-label

- **Spec:** docs/specs/fast/hc-run-bg-label-1536.md
- **Issue:** #1536
- **Erstellt:** 2026-12-24

## Was gebaut wird

Hand-gestartete Hintergrund-Sitzungen ohne Fenster bekommen zwingend einen eigenen Bereich und erscheinen so immer in der Seitenleiste „Klassisch“.

## Sichtbare Änderung

- **Heute:** Wer eine Sitzung per Hand im Hintergrund startet und das Bereichs-Label vergisst, sieht sie in „Klassisch“ nicht.
- **Danach:** Der Start ohne Label wird abgelehnt, die Meldung nennt den richtigen Befehl mit Bereichs- und Namens-Label. Hinweistext und Leitstand-Rolle nennen dieselbe Form.
- **Was wegfällt oder schlechter wird:** Nichts. Startwege im Code bleiben unverändert; Erwähnungen in Ausgaben, Commit-Texten und GitHub-Befehlen bleiben frei.

## Definition of Done

Ein Hintergrund-Start ohne Bereichs-Label wird abgelehnt, mit Label erlaubt, und beide Texte nennen die richtige Form; Release veröffentlicht.

## Wie geprüft wird

Automatische Tests belegen Hinweistext, Leitstand-Text und Ablehnung bzw. Erlaubnis, auch über ssh; die Anzeige in der Seitenleiste selbst prüfen sie nicht.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
