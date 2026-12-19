# Mini-Spec: Nach jedem Abbruch des Selbst-Leerens geht die Arbeit weiter (#1178)

## Problem

Im Betrieb (imac/t6d, t6c, Plugin 4.89.2) brach der Helfer mit „kein Bildschirm von hc attach“ ab, die
Sitzung hatte vorher „frische Sitzung baut weiter“ gemeldet und stand danach 29 Minuten still: Stand
gesichert, aber weder geleert noch eine Ersatzsitzung. Kein Bildschirm darf nie stiller Stillstand sein.
Ursprünglich galt „Unlesbares zählt als Text des PO“, also Ersatzsitzung; 4.89.1 hat daraus einen
reinen Abbruch gemacht und damit den Stillstand erzeugt.

## Acceptance Criteria

- **AC-1:** Given `hc attach` liefert keinen Bildschirm (leer oder nur Terminal-Abfragen), When der Helfer prüft, Then liest er bis zu dreimal neu und startet danach genau eine frische Ersatzsitzung mit dem gesicherten Stand; es wird keine Taste gedrückt und der Grund steht im Protokoll.
- **AC-2:** Given die Sitzung ist selbst eine Ersatzsitzung und bekommt wieder keinen Bildschirm oder wieder angefangenen Text, When der Helfer greift, Then startet er keine weitere Ersatzsitzung, protokolliert den Grund und die Sitzung arbeitet normal weiter.
- **AC-3:** Given der Helfer bricht wegen einer neuen Eingabe des PO ab (neue Marke), When der nächste Zug endet, Then startet der Stop-Hook den Helfer erneut (die Arbeit bleibt nicht stehen).
- **AC-4:** Given die Eingabezeile ist leer oder zeigt nur den grauen Vorschlag (auch mit benannter Trennlinie eines Leitstands), When der Helfer prüft, Then wird wie bisher per `/clear` geleert, ohne Ersatzsitzung.

## Scope

- **Affected Files:** `core/hooks/herdr_kontext.py` (Ablauf im Helfer), `tests/test_herdr_kontext_1178.py`, `CHANGELOG.md`, Versionsangaben.
- **Estimated Changes:** ~20 LoC App-Code

## Test Plan

Tests in `tests/test_herdr_kontext_1178.py` mit dem nachgebauten `hc`: kein Bildschirm → eine Ersatzsitzung
(AC-1), Ersatzsitzung ohne Bildschirm/mit Text → keine weitere (AC-2), neue Marke und erneuter Stop (AC-3),
Vorschlag/leer bleibt Leeren (AC-4, bestehende Tests). Danach Echtlauf auf MacBook Pro und iMac.

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Echtlauf: kein stiller Stillstand nach Abbruch, Leeren und Rückfall belegt
- [ ] Regressionslauf grün, veröffentlicht
