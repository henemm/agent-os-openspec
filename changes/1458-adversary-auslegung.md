bump: patch
### Fixed — Auslegungsfragen der Gegenprüfung landen nicht mehr beim PO (#1458)
- Der Adversary meldet Spec-Auslegung als Befund „Spec-Klarstellung nötig“ (LOW), nicht als AMBIGUOUS.
- `/50-implement`: der Tech Lead klärt sie in „## Klarstellungen“ der Spec, die Gegenprüfung läuft einmal neu (zählt zum bestehenden Kontingent). AMBIGUOUS geht nur bei Produktumfang oder sichtbarem Verhalten an den PO.
