---
spec_file: docs/specs/feat-766-vorgaengerin-rechner.md
spec_sha256: e9175230777141ec60c8627dbbccb7a16ed921553f6c838bc3e018024edeea23
spec_frozen_sha256: 9785fcfaa13f7bedd03e03624bac4a8001e91714ddbb31242337bf8896a055ce
---

# PO-Briefing: feat-766-vorgaengerin-rechner

- **Spec:** docs/specs/feat-766-vorgaengerin-rechner.md
- **Issue:** #766
- **Erstellt:** 2026-12-06

## Was gebaut wird

Wechselt die Arbeit vom Server auf den iMac, schließt sich die alte Sitzung auf dem Server danach selbst.

## Definition of Done

Nach einer Übergabe Server zu iMac ist auf dem Server kein Tab und kein Arbeitsbereich der alten Sitzung mehr offen.

## Wie geprüft wird

Automatische Tests mit nachgebautem Fenster-Werkzeug decken jedes Kriterium ab; ein echter Lauf über zwei Rechner wird nicht geprüft.

## Kritische Anmerkungen

- Nicht wirklich „immer“: Endet die alte Sitzung mit Rückfrage oder ist der iMac unerreichbar, bleibt sie offen.
- Zusätzlich enthalten: eine kleine technische Korrektur aus der vorigen Rechnerwahl-Aufgabe, ohne Folgen für die Bedienung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
