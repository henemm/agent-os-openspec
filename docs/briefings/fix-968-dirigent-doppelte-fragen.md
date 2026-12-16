---
spec_file: docs/specs/fast/fix-968-dirigent-doppelte-fragen.md
spec_sha256: 516595e00eb87d723ca8ab2e630b2cdf07ca14eaa4aeb9dcf551793be3300c7a
spec_frozen_sha256: 57545c53711ac83899893b5163c69a1fd231f030162efaf24d394e9a9c2804ac
---

# PO-Briefing: fix-968-dirigent-doppelte-fragen

- **Spec:** docs/specs/fast/fix-968-dirigent-doppelte-fragen.md
- **Issue:** #968
- **Erstellt:** 2026-12-16

## Was gebaut wird

Jeder Vorfall wird nur einmal nachgefragt, und jeder Auftrag meldet ausschließlich Sitzungen seiner eigenen Aufgaben.

## Definition of Done

Bei zwei Aufträgen desselben Repos erscheint je Vorfall genau eine Fragesitzung, im Test und im Betriebsprotokoll.

## Wie geprüft wird

Automatische Tests prüfen einfache Meldung, Auftragsausfall und Platzbelegung; den laufenden Betrieb zeigt erst das Protokoll.

## Kritische Anmerkungen

- Sitzungen ohne angemeldeten Auftrag meldet der Dirigent künftig gar nicht mehr, auch keine wartenden.
- Doppelmeldungen werden an hängenden Sitzungen getestet; für wartende und stehende fehlt ein eigener Nachweis.
- Wie lange das Betriebsprotokoll ohne doppelte Fragesitzung bleiben muss, ist nicht festgelegt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
