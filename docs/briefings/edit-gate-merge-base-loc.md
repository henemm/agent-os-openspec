---
spec_file: docs/specs/fast/edit-gate-merge-base-loc.md
spec_sha256: 77cb2e3409e58dbdd0d60a5452a520f50e26c5d242e66f74934f97c4557ed44b
spec_frozen_sha256: 571be05ca7b5e3750a12d8877f2950da296a4d3ec0d010c9d11291b0e371288c
---

# PO-Briefing: edit-gate-merge-base-loc

- **Spec:** docs/specs/fast/edit-gate-merge-base-loc.md
- **Issue:** #1654
- **Erstellt:** 2026-12-26

## Was gebaut wird

Beim Zusammenführen mit main zählt die Zeilenbremse nur eigene Änderungen, sodass Konfliktauflösung nicht mehr fälschlich blockiert wird.

## Sichtbare Änderung

- **Heute:** Mitten im Merge zählt die Bremse auch Zeilen von main mit (+743 statt +207) und blockiert Konfliktdateien.
- **Danach:** Im Merge zählen nur eigene Zeilen; die +207 aus dem Beispiel bleiben unter der Grenze.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Ein Merge mit großem main-Vorsprung lässt sich ohne Blockade auflösen, während zu große eigene Änderungen weiterhin blockiert werden.

## Wie geprüft wird

Automatische Tests in echten Git-Repos belegen Merge, Rebase, Normalfall und Blockade; Ihr Original-Ablauf aus dem Ticket wird nicht manuell nachgespielt.

## Kritische Anmerkungen

- Rebase bleibt unverändert, obwohl das Ticket Merge und Rebase nennt; dort ließ sich das Überzählen nicht nachstellen.
- Gemessen wird gegen den hereingeholten Stand, nicht wörtlich gegen die Merge-Basis wie im Ticket gefordert.

## Freigabe-Frage

Ist es in Ordnung, nur den Merge zu beheben und den Rebase unverändert zu lassen, weil dort kein Überzählen auftrat?

## Ampel

Ampel: rot
