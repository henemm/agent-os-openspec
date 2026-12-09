---
spec_file: docs/specs/fast/fix-860-test-timeouts.md
spec_sha256: 2d0d5a46bc6b1f4efc648a80a8b0e6906e6cf1278ed6fb27415f1a7b84216c8b
spec_frozen_sha256: cda41e7f34db0846e843644d424fbfe92122754337e008901928496503850624
---

# PO-Briefing: fix-860-test-timeouts

- **Spec:** docs/specs/fast/fix-860-test-timeouts.md
- **Issue:** #860
- **Erstellt:** 2026-12-09

## Was gebaut wird

Die Testsuite gibt Prozessen automatisch viermal mehr Zeit, damit sie auf stark belasteten Rechnern nicht mehr zufällig scheitert.

## Definition of Done

Die volle Testsuite läuft unter hoher Rechnerlast ohne Zeitüberschreitungs-Fehler durch, und das Messprotokoll liegt dem geschlossenen Issue bei.

## Wie geprüft wird

Kurze Testprozesse belegen Faktor, Abschalter und Ausnahme für App-Code; der Belastungslauf wird einmalig protokolliert, nicht automatisch wiederholt.

## Kritische Anmerkungen

- Faktor 4 ist ein Erfahrungswert: Bei noch höherer Last als getestet (Last 15) können Zeitüberschreitungen wiederkehren.
- Der Belastungslauf (AC-4) ist eine einmalige manuelle Messung, kein dauerhafter Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
