---
spec_file: docs/specs/fast/melden-eigener-kurzname-1680.md
spec_sha256: bc12895b8c8e8bd678f3b659493979e67423f2e7c2e458d6214c1ea36d5ac687
spec_frozen_sha256: 24b1f2f1219ee7e93f840a12ae7486c5c2b454d635c880fd5c6540d4838bc7d9
---

# PO-Briefing: melden-eigener-rechner-1680

- **Spec:** docs/specs/fast/melden-eigener-kurzname-1680.md
- **Issue:** #1680
- **Erstellt:** 2026-12-27

## Was gebaut wird

Meldungen an den eigenen Rechner kommen an, auch wenn die Adresse nur den abgekürzten Namen nennt (imac statt imacm4).

## Definition of Done

Eine Meldung an imac/t1t wird auf dem iMac lokal zugestellt statt mit „nicht erreichbar“ zu scheitern, und die Gegenprüfung lautet VERIFIED.

## Wie geprüft wird

Drei neue automatische Tests decken Kurzname, zu kurze oder fremde Präfixe und Vorrang bekannter Rechner ab; echter iMac-Betrieb wird nicht getestet.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
