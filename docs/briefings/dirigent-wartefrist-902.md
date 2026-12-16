---
spec_file: docs/specs/fast/dirigent-wartefrist-902.md
spec_sha256: be859e0c3f1d3bf3360c1667b408bf1bdde7a785646b5fde3815e63c42d1e660
spec_frozen_sha256: 17ff7a012134f35b11f9ca44adfe61810f6bf9ade0fdb08ca69e07b21a37525d
---

# PO-Briefing: dirigent-wartefrist-902

- **Spec:** docs/specs/fast/dirigent-wartefrist-902.md
- **Issue:** #902
- **Erstellt:** 2026-12-16

## Was gebaut wird

Geplant wartende Sitzungen lösen bis zum eingetragenen Termin keinen Hänger-Alarm aus und werden danach bei Stillstand geweckt.

## Definition of Done

Bis zum Termin erscheint nur „geplant“, danach wird eine stehende Sitzung einmal geweckt; ausgeliefert und im echten Betrieb belegt.

## Wie geprüft wird

Simulierte Tests prüfen Termin, Wecken und Meldungen; ob echte Sitzungen den Termin eintragen und auf das Wecken reagieren, zeigen sie nicht.

## Kritische Anmerkungen

- Der Schutz wirkt nur, wenn die Sitzung den Termin selbst einträgt; dafür bekommt sie lediglich einen Hinweis.
- Nicht festgelegt ist, ob „geplant“ nur einmal sichtbar wird oder bei jedem Prüflauf erneut erscheint.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
