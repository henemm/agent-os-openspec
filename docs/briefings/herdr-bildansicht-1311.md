---
spec_file: docs/specs/fast/herdr-app-bildansicht-1311.md
spec_sha256: 6a8f555f70fbfeb3eef9920e875d391e0eb6754a2a8041ab6aab0faa3cd1a5f5
spec_frozen_sha256: b25cf72ebbad240932f296a59e53f54e5481c18628aac36bfe56f9e95ce0859e
---

# PO-Briefing: herdr-bildansicht-1311

- **Spec:** docs/specs/fast/herdr-app-bildansicht-1311.md
- **Issue:** #1311
- **Erstellt:** 2026-12-20

## Was gebaut wird

Ein Klick auf einen Bild-Link aus einem GitHub-Issue zeigt das Bild, auch privat, in der Herdr-App in voller Größe.

## Definition of Done

Auf dem iMac öffnet ein Bild-Link das Bild groß, Esc oder Klick schließt es, andere Links und Fehlerfälle gehen an den Browser.

## Wie geprüft wird

Automatische Tests prüfen Link-Erkennung, Laden ohne Token-Spur, Größenberechnung und Einrichtung; das echte Fenster wird nur per Handabnahme auf dem iMac geprüft.

## Kritische Anmerkungen

- Das Anzeigefenster samt Schließen per Esc oder Klick ist nur per Handabnahme belegt, nicht automatisch.
- Die Spec nennt Ctrl/Cmd-Klick als Auslöser; das Ticket sagt nur „Klick". Folge: normaler Klick könnte anders wirken.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
