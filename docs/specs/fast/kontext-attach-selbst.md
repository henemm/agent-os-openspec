# Mini-Spec: Selbst-Leeren liest die eigene Eingabezeile (#1178, Betriebsbefund 19.12.2026)

## Problem

Im Betrieb (MacBook Pro, 4.89.0) endete jedes Selbst-Leeren mit „angefangener Text, frische
Sitzung gestartet“, obwohl die Eingabezeile leer war oder nur Claude Codes grauen Vorschlag zeigte,
und die Ersatzsitzungen lösten dasselbe erneut aus (Kette t9k → t9m → t9n → t9p). Ursache: Der
Helfer läuft im Terminal der Sitzung und erbt `HC_TERMINAL_ID`; `hc attach <t> --observe` lehnt das
ab („attached to itself“), der Helfer erhält keinen Bildschirm, und „unlesbar“ zählt als Text des PO.

## Acceptance Criteria

- **AC-1:** Given der Helfer läuft mit der eigenen Terminal-ID im Umfeld (wie im Betrieb), When er die Eingabezeile liest, Then ruft er `hc attach` ohne `HC_TERMINAL_ID` auf und erkennt leere Zeile und grauen Vorschlag richtig, sodass die Sitzung geleert wird.
- **AC-2:** Given `hc attach` liefert keinen Bildschirm (leere oder zu kurze Ausgabe), When der Helfer prüft, Then startet er keine Ersatzsitzung und drückt keine Taste; der Grund steht im Protokoll.
- **AC-3:** Given eine Sitzung ist selbst eine Ersatzsitzung (Auftrag beginnt mit „Übernahme aus Terminal“) und findet wieder angefangenen Text, When der Helfer greift, Then startet er keine weitere Ersatzsitzung und protokolliert den Grund.

## Was darf sich nicht ändern

- Echter angefangener Text des PO bleibt unberührt und löst genau eine Ersatzsitzung aus (AC-5 aus #1178).

## Inline-Test

- [ ] Fake-`hc` lehnt `attach` ab, wenn `HC_TERMINAL_ID` gleich dem Ziel ist (wie das echte); bestehende Tests belegen AC-1.
- [ ] Neue Tests für AC-2 und AC-3.

## Scope

- **Affected Files:** `core/hooks/herdr_kontext.py` (Umfeld des `hc attach`-Aufrufs, Ablauf im Helfer), `tests/test_herdr_kontext_1178.py`, `CHANGELOG.md`, Versionsangaben.
- **Estimated Changes:** ~20 LoC App-Code

## Test Plan

Automatisch in `tests/test_herdr_kontext_1178.py` mit dem nachgebauten `hc`, das `attach` wie das echte
ablehnt, wenn `HC_TERMINAL_ID` dem Ziel entspricht. Danach Echtlauf an Wegwerf-Sitzungen auf dem
MacBook Pro und dem iMac (Sitzung leert sich, Text bleibt stehen, Rückfall greift).

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Echtlauf: Wegwerf-Sitzung leert sich selbst und arbeitet mit dem Stand weiter
- [ ] Regressionslauf grün, veröffentlicht, auf MacBook Pro und iMac im Betrieb belegt
