---
spec_file: docs/specs/fast/fix-1569-adversary-aborted.md
spec_sha256: d17ccbc7706f7191b6ffc6c81d9a10778fc035cb045ae17dd6b5e44fa6147953
spec_frozen_sha256: f387cace76042defb17248b3662570b7e2423cc26df40b6e07d97924542c0b30
---

# PO-Briefing: fix-1569-adversary-aborted

- **Spec:** docs/specs/fast/fix-1569-adversary-aborted.md
- **Issue:** #1569
- **Erstellt:** 2026-12-24

## Was gebaut wird

Zeitüberschreitungen und Umgebungsfehler der Gegenprüfung verbrauchen das Fehler-Kontingent nicht mehr, sodass keine Freigabe per override nötig ist.

## Definition of Done

Ein Ablauf mit einem echten Befund, einer Zeitüberschreitung und einem Umgebungsfehler darf die Nachprüfung ohne override starten; drei echte Befunde sperren weiterhin.

## Wie geprüft wird

Neue automatische Tests decken alle fünf Kriterien samt Gegenprobe ab; nicht geprüft wird der Ablauf in einer echten Sitzung.

## Kritische Anmerkungen

- Zusatz: Die Zeitüberschreitung wird auch in der Qualitätsprüfung anders benannt und per Befehl manuell setzbar; Ticket nannte nur die Zählung.
- Manuell gesetztes ENV/ABORTED könnte echte Befunde am Kontingent vorbeischleusen; die Spec nennt dagegen keine Schranke.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
