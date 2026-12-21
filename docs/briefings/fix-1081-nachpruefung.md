---
spec_file: docs/specs/fast/fix-1081-nachpruefung.md
spec_sha256: 4c4b8116a6ceb22fad7ab3a9716a02d8b45cffdb8b9969e0aba7cdb942ab3eec
spec_frozen_sha256: ce0173027354d85c5ed61ab6339a1bf9b12e155ebc3a70a6fe233c1d11b6fd28
---

# PO-Briefing: fix-1081-nachpruefung

- **Spec:** docs/specs/fast/fix-1081-nachpruefung.md
- **Issue:** #1081
- **Erstellt:** 2026-12-21

## Was gebaut wird

Nötige Nachprüfungen starten künftig ohne dein „override“, jeweils nur in eng begrenzter Zahl.

## Sichtbare Änderung

- **Heute:** Eine weitere Prüfung wird gesperrt, bis du „override“ tippst, auch wenn du nichts zu entscheiden hast.
- **Danach:** Beispiel: Eine Prüfung fällt zweimal wegen technischer Kleinigkeiten durch, beides wird behoben. Eine dritte Prüfung startet ohne dich. Fällt auch sie durch, entscheidet der Leitstand; ohne Leitstand bekommst du eine verständliche Meldung. Auch nach einer Änderung an bereits Bestandenem ist eine neue Prüfung frei.
- **Was wegfällt oder schlechter wird:** Bei rein technischen Befunden wirst du nach dem zweiten Durchfallen nicht mehr gefragt. Betrifft ein Befund Produktumfang oder Sichtbares, sollst du weiterhin gefragt werden.

## Definition of Done

Die beschriebenen Nachprüfungen starten ohne „override“; nach dem dritten Durchfallen sperrt das Werkzeug und verweist auf den Leitstand.

## Wie geprüft wird

Automatische Tests prüfen Freigeben, Sperren und Anleitungswortlaut, nicht aber, ob Sitzungen Befunde richtig einordnen.

## Kritische Anmerkungen

- Ob ein Befund rein technisch ist, beurteilt die arbeitende Sitzung selbst; das Werkzeug sperrt Produktfragen nicht.
- Nach zwei bestandenen Prüfungen braucht eine weitere Änderung wieder dein „override“.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
