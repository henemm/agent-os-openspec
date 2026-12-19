---
spec_file: docs/specs/fast/fremde-nachrichten-sperre-1058.md
spec_sha256: 474d00404087972376212a761b0a1c1fcf8cce45667ee1a132c11f03def31913
spec_frozen_sha256: 2ec7abf40144877502701ad5ba00abe47a3cd629c592ae3396f46dd2ae00b8df
---

# PO-Briefing: fehlausloesung-fremde-nachrichten-1058

- **Spec:** docs/specs/fast/fremde-nachrichten-sperre-1058.md
- **Issue:** #1058
- **Erstellt:** 2026-12-19

## Was gebaut wird

Nachrichten anderer Sitzungen setzen oder lösen die Stopp-Sperre nicht mehr; nur vom PO getippte Worte zählen.

## Definition of Done

Eine Fremdnachricht mit „Anhalten“, „weiter“ oder „approved“ verändert weder Sperre noch Freigabe, während getipptes „stop“ und „weiter“ wie bisher wirken.

## Wie geprüft wird

Automatische Tests prüfen beide Nachrichtenformen und getippte Worte; ungeprüft bleibt bewusst der Text ohne Absenderkennung, der nicht erkennbar ist.

## Kritische Anmerkungen

- Ein Sendebefehl ohne Absenderkennung bleibt von getipptem Text ununterscheidbar und kann die Sperre weiterhin auslösen (dokumentierte Grenze).

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
