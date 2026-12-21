---
spec_file: docs/specs/fast/qa-gate-wartezeit-879.md
spec_sha256: d272a8c27004770ef6f14b1fa291b4514b8f392b21f2002347dc3b6b91a7c24b
spec_frozen_sha256: da697e2378ab7743cfecf8d85446dd29f14ef1bd45c31ab2eccd7cd150bd7744
---

# PO-Briefing: qa-gate-wartezeit-879

- **Spec:** docs/specs/fast/qa-gate-wartezeit-879.md
- **Issue:** #879
- **Erstellt:** 2026-12-22

## Was gebaut wird

Wartezeit auf Rechnersperren zählt nicht mehr als gescheiterter Testlauf; echte Fehler und Hänger bleiben weiterhin BROKEN.

## Sichtbare Änderung

- **Heute:** Wartet der Testlauf auf eine Sperre, läuft die Zeit ab, das Gate meldet BROKEN; nach zwei solchen Abbrüchen muss der PO override tippen.
- **Danach:** Mit der neuen Einstellung zählt die Zeit erst ab dem ersten Test. Endet ein Lauf davor, meldet das Gate "NICHT GELAUFEN" und verlangt einen neuen Aufruf, ohne Urteil.
- **Was wegfällt oder schlechter wird:** Nichts. Ohne die Einstellung bleibt alles wie bisher.

## Definition of Done

Ein Testlauf, der lange auf eine Sperre wartet und dann grün endet, ergibt VERIFIED statt BROKEN.

## Wie geprüft wird

Automatische Tests mit echten Prozessen decken alle fünf Kriterien ab; ob das Restock-Projekt seinen Testbefehl anpasst, prüfen sie nicht.

## Kritische Anmerkungen

- Wirkt nur, wenn der Testbefehl des Projekts selbst das Startsignal setzt; dieser Projektumbau ist nicht Teil der Spec.
- Unklar: Befehl endet grün (Exit 0), aber ohne Startsignal. Die Spec regelt nur Exit ungleich 0.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
