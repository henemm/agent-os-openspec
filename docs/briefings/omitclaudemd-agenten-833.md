---
spec_file: docs/specs/fast/omitclaudemd-agenten-833.md
spec_sha256: eb2202a7bd2b0211e0bed773b15a9fe4401e6685fd25cac72b8662f9c75f0d74
spec_frozen_sha256: 56eef43c0f021668d7ab2437e3b838a7131a0c149a84465e00227d2705a3bca7
---

# PO-Briefing: omitclaudemd-agenten-833

- **Spec:** docs/specs/fast/omitclaudemd-agenten-833.md
- **Issue:** #833
- **Erstellt:** 2026-12-08

## Was gebaut wird

Weitere Hilfsagenten starten schlanker ohne die grossen Regeldateien und lesen nur bei Bedarf die Projektregeln nach.

## Definition of Done

Jeder Hilfsagent ist umgestellt oder steht mit Begründung auf einer Ausnahmeliste, und ein neuer Agent ohne Entscheidung fällt automatisch auf.

## Wie geprüft wird

Ein automatischer Test prüft Einstellung und Regel-Abschnitt je Agent; die tatsächliche Token-Ersparnis wird nicht gemessen.

## Kritische Anmerkungen

- Drei Agenten aus der Ticketliste bleiben vorerst unverändert, weil ihnen sonst Server-Regeln fehlten; Ersparnis dort erst mit #841.
- Die Home-Assistant-Agenten werden nicht angepasst; sie wirken derzeit gar nicht, dafür kommt ein eigenes Ticket.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
