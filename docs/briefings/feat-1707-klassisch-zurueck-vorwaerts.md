---
spec_file: docs/specs/fast/feat-1707-klassisch-zurueck-vorwaerts.md
spec_sha256: c1c73ba68cffed50e8d452100b5c17aac75b8e454cdadba29387fc95e48ec128
spec_frozen_sha256: c0fb615ca4a42c5a0ec45426d1d999b8f0c0bc28e7dd74aa9a6da5f6bf560ed9
---

# PO-Briefing: feat-1707-klassisch-zurueck-vorwaerts

- **Spec:** docs/specs/fast/feat-1707-klassisch-zurueck-vorwaerts.md
- **Issue:** #1707
- **Erstellt:** 2026-12-28

## Was gebaut wird

In „Klassisch“ wechselst du mit den Knöpfen < und > oder Tastenkürzeln zwischen Sitzungen zurück und vor.

## Sichtbare Änderung

- **Heute:** Zwei Suchfelder, der Satz „Ein Klick links führt zurück“, rechts Pfeile, die nur durch Tickets blättern.
- **Danach:** Knöpfe < und > neben dem Umschalter. Nach Wechsel von „Versandkosten“ zu „Gutscheine“ führt < oder ⌘Ö zurück, > oder ⌘Ä wieder vor.
- **Was wegfällt oder schlechter wird:** In „Klassisch“ das Suchfeld „Suchen oder starten“, überall der Hinweissatz. Rechts Pfeile, Pfeiltasten und das gelbe Band „Älteres Ticket“: Ältere Tickets lassen sich dort nicht mehr durchblättern. Der Verlauf fasst höchstens 50 Wechsel und ist nach App-Neustart leer.

## Definition of Done

In „Klassisch“ führen < und > zur vorigen und nächsten Sitzung; eine Suche, kein Hinweissatz, keine Pfeile rechts.

## Wie geprüft wird

Automatische Tests prüfen Verlauf, Bedienung und Tasteneinrichtung an einer nachgebauten App; deine Macs erst nach der Veröffentlichung.

## Kritische Anmerkungen

- Sitzungen ohne eigenes Fenster (nur Vorschau) fehlen im Verlauf, obwohl du zwischen Sitzungen navigieren willst.
- Kein Abnahmekriterium prüft die Zeichen < und >; ältere Stellen der Spec nennen noch ← →.
- Sind ⌘Ö oder ⌘Ä schon selbst belegt, bleibt deine Belegung; unser Kürzel wirkt dann nicht.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
