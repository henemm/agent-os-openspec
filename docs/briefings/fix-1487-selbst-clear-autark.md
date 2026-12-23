---
spec_file: docs/specs/fast/fix-1487-selbst-clear-autark.md
spec_sha256: 36828ea1256ed4c0768d786e904079df7e0929874bf9d2c96daa8e7ec2979aa8
spec_frozen_sha256: 67302bd24602111301f5cd1a8c82cb61540b8dd85822d05d4ed03562de8b513b
---

# PO-Briefing: fix-1487-selbst-clear-autark

- **Spec:** docs/specs/fast/fix-1487-selbst-clear-autark.md
- **Issue:** #1487
- **Erstellt:** 2026-12-23

## Was gebaut wird

Eine autarke Sitzung leert ihren Speicher an der Phasengrenze, statt fälschlich als „wartet auf den PO“ zu gelten.

## Definition of Done

Eine Auto-Modus-Sitzung mit geschriebener Spec, aber ohne Briefing, leert ihren Kontext und zeigt nicht mehr „Du“ als Zug an.

## Wie geprüft wird

Automatisierte Tests prüfen Endzustand, Leeren und Anzeige in allen fünf Fällen; echte Server-Sitzungen werden nicht geprüft.

## Kritische Anmerkungen

- Behebt nur die Ursache „Auto-Modus, Briefing fehlt“; andere stehengebliebene Labels ohne offene PO-Frage bleiben unbehandelt.
- Veraltetes, aber registriertes Briefing ist ausdrücklich ausgeklammert.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
