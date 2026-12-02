---
spec_file: docs/specs/fix-564-cache-toctou.md
spec_sha256: 17069bc016f5950c3d80a5eaf7039f480f7ce26a5bf5366d318432272f2c89b7
spec_frozen_sha256: 4e6426e0a7ab299dd486cf03b1e6a3b2ce6a7460be180dea39839f9a7861eb23
---

# PO-Briefing: fix-564-cache-toctou

- **Spec:** docs/specs/fix-564-cache-toctou.md
- **Issue:** #564
- **Erstellt:** 2026-12-02

## Was gebaut wird

Cloud-Sitzungen starten ihre Schutzprüfungen nur noch aus einer privaten Kopie der geprüften Dateien, nicht mehr aus dem austauschbaren Zwischenspeicher.

## Definition of Done

In 200 Läufen mit parallelem Austausch-Angriff wird nie manipulierter Inhalt ausgeführt, und die README nennt die verbleibende Restgrenze.

## Wie geprüft wird

Automatische Tests belegen Austausch-Angriff, Aufräumen und Rechte; der README-Text wird nur durch Lesen geprüft, nicht getestet.

## Kritische Anmerkungen

- Restlücke bleibt: Gleicher Nutzer kann nachgeladene Nachbardateien noch tauschen; Test prüft nur das gestartete Skript. In README benannt.
- Wirkt in Projekten erst nach erneutem Einspielen des Bausteins (Setup-Lauf).
- Pfad-Sperre und Begrenzung von Hintergrundprozessen bewusst nicht umgesetzt; Issue nannte sie nur als Möglichkeiten.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
