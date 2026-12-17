---
spec_file: docs/specs/fix-754-stop-wort-fehlalarm.md
spec_sha256: 6db7cd65de607ae999783ef3be2c314e1901f60b75084383154a310a3059c8b5
spec_frozen_sha256: e3c4925b33e95bc82ba83d8bd27d496ef681eba58bee569af226956143c70ef4
---

# PO-Briefing: fix-754-stop-wort-fehlalarm

- **Spec:** docs/specs/fix-754-stop-wort-fehlalarm.md
- **Issue:** #754
- **Erstellt:** 2026-12-16

## Was gebaut wird

Der Not-Aus sperrt nur noch bei erkennbarem Halt und meldet jede Sperre sichtbar.

## Definition of Done

Bloß erwähnte Stop-Wörter sperren nicht mehr; ein kurzes „stopp“ sperrt sofort und wird sichtbar gemeldet.

## Wie geprüft wird

Automatische Tests prüfen Beispielsätze zum Sperren, Aufheben und Melden, aber kaum lange, unmarkiert eingefügte Texte.

## Kritische Anmerkungen

- Unverlangt geändert: „weiter“ hebt nur noch als kurze Ansage in der ersten Zeile auf.
- Anders als vorgeschlagen zählt auch die letzte Zeile; eingefügtes „stop“ dort sperrt weiterhin.
- Gegenrisiko: „kannst du anhalten“ oder ein Halt in einer mittleren Zeile sperrt nicht.

## Freigabe-Frage

Sollen das strengere Aufheben per „weiter“ und das Sperren durch Stop-Wörter in der letzten Zeile gelten?

## Ampel

Ampel: rot
