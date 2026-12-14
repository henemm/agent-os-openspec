---
spec_file: docs/specs/fast/unterissue-verknuepfen-900.md
spec_sha256: afcd56f6d0417facfbb37ce0b5324bc21c886d23f0b1071cb4bfbf70af204920
spec_frozen_sha256: 5d2bb9e2795b1928d2144e12909dbb3f0b418ccf06ecb263562ebfb1e6506a02
---

# PO-Briefing: issue-900-unterissue

- **Spec:** docs/specs/fast/unterissue-verknuepfen-900.md
- **Issue:** #900
- **Erstellt:** 2026-12-14

## Was gebaut wird

Neue Issues mit „Teil von #N“ im Text hängen automatisch als Unter-Issue am Epic und erscheinen in der Seitenleiste.

## Definition of Done

Ein neu angelegtes Issue mit „Teil von #N“ erscheint sofort als Unter-Issue von #N, und Claude meldet die Verknüpfung.

## Wie geprüft wird

Automatische Tests mit nachgestelltem GitHub prüfen Treffer, Nicht-Treffer, Fehler und Erfolgsmeldung; ein Lauf gegen echtes GitHub ist nicht vorgesehen.

## Kritische Anmerkungen

- Die Spec-eigene Fertig-Definition ist technisch (Tests grün, gemergt); die beobachtbare Wirkung steht nur indirekt in den Kriterien.
- Bestehende, bereits falsch angelegte Issues werden bewusst nicht nachträglich verknüpft.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
