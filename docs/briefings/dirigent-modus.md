---
spec_file: docs/specs/feat-881-dirigent-kern.md
spec_sha256: 82abeacfc7952384b9b88c4806504550b822e038febb575077fbe9e6a55daed6
spec_frozen_sha256: 7215a480025b25bbcbffe81eb3e86dc27248161749eb79b3a2ea7673b292ad7b
---

# PO-Briefing: dirigent-modus

- **Spec:** docs/specs/feat-881-dirigent-kern.md
- **Issue:** #881
- **Erstellt:** 2026-12-13

## Was gebaut wird

Mit /dirigent startet eine Sitzung automatisch die nächsten Epic-Issues auf freien Rechnerplätzen und meldet Wartestellen und Hänger.

## Definition of Done

Der Befehl füllt freie Plätze ohne Überbelegung oder Doppelstart, schließt Fertiges, meldet Wartende und Hänger, und alle zwölf Tests laufen grün.

## Wie geprüft wird

Automatische Tests prüfen die Entscheidungslogik mit erfundenen Daten; der echte Start auf Rechnern und die Befehlsschleife werden nicht getestet.

## Kritische Anmerkungen

- Höchstens ein Start je Rechner und Runde: Der iMac mit fünf Plätzen füllt sich nur schrittweise, anders als die Fertig-Definition suggeriert.
- Läuft ein Dirigent ab oder stürzt ab, ist die Sperre je Epic nicht regelbar; Aufheben ist nicht beschrieben.
- Seitenleiste mit ❗ und Telegram fehlen bewusst; PO-Schnitt, folgt in Folge-Issues.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
