---
spec_file: docs/specs/fast/feat-1707-klassisch-zurueck-vorwaerts.md
spec_sha256: d62b61b93d1298f0f7c6014c2062dea21c2092f3d2265014d20ac9faacac290f
spec_frozen_sha256: cc6bfb6f546e64171329a64d2b9467ddd20a23fa68e767be37f8c6b1d2a30df0
---

# PO-Briefing: feat-1707-klassisch-zurueck-vorwaerts

- **Spec:** docs/specs/fast/feat-1707-klassisch-zurueck-vorwaerts.md
- **Issue:** #1707
- **Erstellt:** 2026-12-28

## Was gebaut wird

In „Klassisch“ gehst du mit zwei Pfeilen wie im Browser zwischen Sitzungen zurück und vor.

## Sichtbare Änderung

- **Heute:** Zwei Suchfelder, der Satz „Ein Klick links führt zurück“, rechts Pfeile, die nur Tickets blättern.
- **Danach:** Zwei Pfeile neben dem Umschalter. Nach Wechsel von „Versandkosten“ zu „Gutscheine“ führt ← oder ⌘Ö zurück, → oder ⌘Ä wieder vor.
- **Was wegfällt oder schlechter wird:** In „Klassisch“ das Suchfeld „Suchen oder starten“, überall der Hinweissatz. Rechts Pfeile, Pfeiltasten und das gelbe Band „Älteres Ticket“: Ältere Tickets lassen sich dort nicht mehr durchblättern. Der Verlauf fasst höchstens 50 Wechsel und ist nach App-Neustart leer.

## Definition of Done

In „Klassisch“ funktionieren Zurück und Vor, es gibt nur eine Suche, keinen Hinweissatz und keine Pfeile rechts.

## Wie geprüft wird

Automatische Tests prüfen Verlauf, Bedienung und Tasteneinrichtung an einer nachgebauten App; deine Macs erst nach der Veröffentlichung.

## Kritische Anmerkungen

- Sitzungen ohne eigenes Fenster (nur Vorschau) fehlen im Verlauf, obwohl das Ticket jeden Wechsel nennt.
- Die Spec belegt nicht, dass die verbleibende eingebaute Suche alles findet, was unsere fand.
- Sind ⌘Ö oder ⌘Ä bei dir schon selbst belegt, bleibt deine Belegung; dann wirkt unser Kürzel nicht.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
