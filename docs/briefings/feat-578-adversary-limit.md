---
spec_file: docs/specs/feat-578-adversary-limit.md
spec_sha256: c0d16086f725bd6e65d1cb72df6a758bb133c74305192d130514dc794877c458
spec_frozen_sha256: 4fc19a388d8611c8329f8d541d2f532c581d2f2dbf3143d0084034795a40778a
---

# PO-Briefing: feat-578-adversary-limit

- **Spec:** docs/specs/feat-578-adversary-limit.md
- **Issue:** #578
- **Erstellt:** 2026-12-02

## Was gebaut wird

Ein Prüf-Agent lässt sich nach bestandener Prüfung oder zwei Fehlschlägen nicht mehr starten; das Retro zeigt den Agenten-Verbrauch.

## Definition of Done

Ein dritter Prüf-Start wird mit Hinweis auf die PO-Entscheidung abgelehnt, andere Agenten laufen normal, und das Retro nennt Agenten und Prüfläufe.

## Wie geprüft wird

Automatische Tests belegen jede Anforderung; ob Claude Code den Hook live auslöst, zeigt erst der Retro-Zähler späterer Workflows.

## Kritische Anmerkungen

- Zusatzrunde nur per PO-„override“; dieser öffnet eine Stunde lang auch andere Sperren. Bewusst, keine engere Freigabe vorgesehen.
- Erkennung des Prüf-Starts ist eine Heuristik; Fortsetzen per Nachricht wird nicht gezählt. Kostenbremse, keine Sicherheitsgrenze.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
