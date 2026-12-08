---
spec_file: docs/specs/fast/fix-818-flaky-plan-pane.md
spec_sha256: b21d8ce257892674a36b377182adabf3889e7b45eeaf509fcf6e80214a3953f2
spec_frozen_sha256: 45a949f01c8ac348a36a59457681eb92c12451da183e2781c3a7c864954905d2
---

# PO-Briefing: fix-818-flaky-plan-pane

- **Spec:** docs/specs/fast/fix-818-flaky-plan-pane.md
- **Issue:** #818
- **Erstellt:** 2026-12-08

## Was gebaut wird

Zwei zufällig scheiternde Prüfungen zum Schliessen des Planfensters laufen künftig auch unter hoher Rechnerlast zuverlässig durch.

## Definition of Done

Mit künstlich verlangsamtem Testgerüst bleibt die ganze Prüfdatei grün, ohne Verlangsamung ebenso, und die gesamte Prüfsammlung ist grün.

## Wie geprüft wird

Vorher scheitern beide Prüfungen bei künstlicher Verzögerung nachweislich, danach nicht; das Verhalten im Alltag wird dabei nicht verändert.

## Kritische Anmerkungen

- Die meisten Prüfungen umgehen künftig die echten engen Zeitgrenzen; nur noch ein Fall prüft das Zeitbudget.
- Dieser Zeitbudget-Fall misst ohne Programmstart; er belegt einen Aufrufversuch, nicht, dass das Planfenster-Werkzeug antwortete.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
