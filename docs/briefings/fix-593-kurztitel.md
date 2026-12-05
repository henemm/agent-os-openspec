---
spec_file: docs/specs/fix-593-kurztitel.md
spec_sha256: 1be0c197c5b1d1e9aeb6b7a4ab5d12637418881b4828ac72f62e8ab30b2c3b0a
spec_frozen_sha256: 25be224dd928015398246ae427c8150c2560709fe3ebde7e5d7477112bb59697
---

# PO-Briefing: fix-593-kurztitel

- **Spec:** docs/specs/fix-593-kurztitel.md
- **Issue:** #593
- **Erstellt:** 2026-12-05

## Was gebaut wird

Der Aufgabenvorschlag am Antwortende übernimmt Titel bereinigt: ohne Befehle und Symbole, in lesbarem Deutsch, mit genauerer Erkennung bereits laufender Arbeit.

## Definition of Done

Ein Titel wie „❗ Du: /50-implement Branch mergen“ erscheint ohne Symbol und Befehl in verständlichem Deutsch; alle automatischen Tests sind grün.

## Wie geprüft wird

Automatische Tests belegen jede Anforderung einzeln; ob die Ersatzwörter im Alltag gut klingen, beurteilt kein Test.

## Kritische Anmerkungen

- Ein Änderungsvorschlag ohne Schließwort, Titel- oder Branch-Nummer schließt sein Issue nicht mehr aus; es könnte doppelt vorgeschlagen werden (dokumentiert).
- Ersatzwörter stehen in der Spec nur beispielhaft; der genaue Wortlaut entsteht erst bei der Umsetzung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
