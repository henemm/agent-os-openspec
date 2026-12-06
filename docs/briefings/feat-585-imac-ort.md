---
spec_file: docs/specs/fast/feat-585-imac-ort.md
spec_sha256: 92abeef50acede883c094e33d66d851b6a5c2407cf219b6b5101eb4ebaf235fd
spec_frozen_sha256: 06d40fa425f45096338fe96e98dfbfa7027777d5743ea28a40e3adde3f838128
---

# PO-Briefing: feat-585-imac-ort

- **Spec:** docs/specs/fast/feat-585-imac-ort.md
- **Issue:** #585
- **Erstellt:** 2026-12-06

## Was gebaut wird

Folgesitzungen dieses Projekts starten automatisch auf dem iMac, solange er frei ist, sonst auf dem Server.

## Definition of Done

Bei der Übergabe zum nächsten Ticket startet die neue Sitzung auf dem iMac; ist er nicht verfügbar, läuft alles wie bisher.

## Acceptance Criteria

AC-1 bis AC-6 (Ortswahl, Fernstart, Übergabe, Rückfall, Startauftrag, macOS-Test) sind eindeutig formuliert und je einzeln testbar.

## Wie geprüft wird

Tests mit Attrappen prüfen Ortswahl, Fernstart und Rückfall; ein echter Start auf dem iMac wird nicht nachgewiesen.

## Kritische Anmerkungen

- Die Vorgängersitzung wird über Rechner hinweg nicht geschlossen; das ist ein Folge-Issue und bleibt vorerst offen.
- Die Server-Speichermessung ist nur ein Kommentar am Issue ohne Test; #585 bleibt offen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
