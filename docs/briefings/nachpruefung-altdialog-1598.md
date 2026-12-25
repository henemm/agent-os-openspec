---
spec_file: docs/specs/fast/nachpruefung-altdialog-1598.md
spec_sha256: 792e7bbb9b6b2e08f639d7f3a70a065f7ed223b025850196829bd04bbd23c55e
spec_frozen_sha256: f2fceaa34e436e1374726c687827d105e42fba4883f033528b4d3781b8cc3bde
---

# PO-Briefing: nachpruefung-altdialog-1598

- **Spec:** docs/specs/fast/nachpruefung-altdialog-1598.md
- **Issue:** #1598
- **Erstellt:** 2026-12-25

## Was gebaut wird

Auch ältere Prüfdialoge ohne Prüfbasis erlauben nach einem Rebase die Nachprüfung, statt sie dauerhaft zu sperren.

## Definition of Done

Ein alter Dialog mit genau einem VERIFIED und abweichenden Prüflingen lässt einen neuen Dialog zu; bei zwei VERIFIED bleibt die Sperre.

## Wie geprüft wird

Automatische Tests prüfen Abweichung, keine Abweichung, zwei VERIFIED und unveränderte Dialoge mit Prüfbasis; echte Altdialoge im Betrieb werden nicht geprüft.

## Kritische Anmerkungen

- Ohne Prüfbasis lässt sich Hauptstand nicht von Eigenänderung trennen; jede Abweichung öffnet die Nachprüfung, auch bei Eigenänderungen. Von der Spec bewusst gewählt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
