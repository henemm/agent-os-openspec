---
spec_file: docs/specs/fast/close-self-fallback-1646.md
spec_sha256: a3be66ef712292d8ce54a22b55aaa9e8425f8291c185262d0eba7066bd2a126e
spec_frozen_sha256: ff8b1840f1034f699cab5ff27c82a58dbe21eb4f22f1d91a7233229528575318
---

# PO-Briefing: close-self-fallback-1646

- **Spec:** docs/specs/fast/close-self-fallback-1646.md
- **Issue:** #1646
- **Erstellt:** 2026-12-26

## Was gebaut wird

Das Selbst-Schliessen beendet Hintergrundsitzungen ohne Fenster nun trotzdem und protokolliert Fehlschläge, statt sie zu verschlucken.

## Sichtbare Änderung

- **Heute:** Bei einer Hintergrundsitzung ohne Fenster scheitert das Schliessen unbemerkt, die Sitzung bleibt stehen.
- **Danach:** Scheitert das Schliessen des Bereichs, wird die Sitzung stattdessen beendet; der Fehler steht in einer Logdatei im Benutzerordner.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Eine Hintergrundsitzung ohne Fenster schliesst sich selbst, und ein Fehlschlag des ersten Versuchs steht in der Logdatei.

## Wie geprüft wird

Automatische Tests mit einer Attrappe, die „no space“ meldet, belegen Rückfall, Logeintrag und Verhalten im Erfolgsfall; echten iMac-Lauf belegen sie nicht.

## Kritische Anmerkungen

- Das Ticket verlangt „sichtbar melden“; die Spec schreibt nur in eine Logdatei, keine Meldung im Terminal.
- Der Test Plan nennt nur Bestandsdateien; die neuen Tests stehen nur im Abschnitt „Nachweis“.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
