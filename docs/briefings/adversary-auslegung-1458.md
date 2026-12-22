---
spec_file: docs/specs/fast/fix-1458-adversary-auslegung.md
spec_sha256: bfa33194b13d3e4105f9e64816e33a5ed870757f4e0a2c58c85fc56f76365004
spec_frozen_sha256: 5cab2a89925fe7c368b6268e693c13a7c19d9313000380ce3573134a0abed17a
---

# PO-Briefing: adversary-auslegung-1458

- **Spec:** docs/specs/fast/fix-1458-adversary-auslegung.md
- **Issue:** #1458
- **Erstellt:** 2026-12-22

## Was gebaut wird

Auslegungsfragen der Gegenprüfung klärt der Tech Lead selbst; der PO wird nur bei Produktumfang oder sichtbarem Verhalten gefragt.

## Definition of Done

Die Gegenprüfung meldet Auslegungsfragen als Klarstellungsbefund, und Anleitung sowie Projektregeln nennen dieselbe Einschränkung für AMBIGUOUS.

## Wie geprüft wird

Automatische Tests prüfen, dass die drei Texte die Regel enthalten; sie beweisen nicht, dass die Gegenprüfung sich im Betrieb daran hält.

## Kritische Anmerkungen

- Vorschlag 3 des Issues (Leitstand-Eintrag für AMBIGUOUS) wird bewusst nicht gebaut, begründet mit Selbstfreigabe-Risiko.
- Wirkung hängt allein an Prompt-Text; kein Hook erzwingt die Regel, die Gegenprüfung könnte weiter AMBIGUOUS melden.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
