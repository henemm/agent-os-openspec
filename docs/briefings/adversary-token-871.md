---
spec_file: docs/specs/fast/adversary-token-871.md
spec_sha256: e2bcfc7351de1aedeecea430b16143efb3f54094b6b522fd98860af45207c0c7
spec_frozen_sha256: 9cd8f9f92d0bdf53a4323e32fe16202a597014263bfe12ec8b4cb1682975f278
---

# PO-Briefing: adversary-token-871

- **Spec:** docs/specs/fast/adversary-token-871.md
- **Issue:** #871
- **Erstellt:** 2026-12-09

## Was gebaut wird

Die Gegenprüfung verbraucht weniger Tokens durch Wegfall von Doppelarbeit, und ein Messwerkzeug schlüsselt ihren Verbrauch wiederholbar auf.

## Definition of Done

Das Messwerkzeug liefert die erwarteten Zahlen, die Prüfer-Anweisung enthält die Spar-Regeln samt allen bisherigen Pflichten, Suite und CI sind grün.

## Wie geprüft wird

Tests prüfen Messwerkzeug an Beispieldaten und Anweisungstext; ob wirklich weniger Tokens verbraucht werden, zeigt erst die spätere Nachmessung.

## Kritische Anmerkungen

- Einsparung ist unbewiesen: Zielwerte (Neuaufbau unter 5 %, Median unter 80 Tsd.) werden erst nach drei weiteren Issues gemessen.
- Prüftiefe-Erhalt wird nur über Textbausteine in der Anweisung getestet, nicht über das tatsächliche Prüferverhalten.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
