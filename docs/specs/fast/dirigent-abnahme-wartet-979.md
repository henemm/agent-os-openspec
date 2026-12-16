# Mini-Spec: Wartende Abnahmesitzung ist nicht ergebnislos (#979)

## Problem

Eine Abnahmesitzung, die auf einen Hintergrundauftrag wartet, ruht äußerlich. Nach 30 Minuten meldet
der Dirigent sie als ergebnislos und startet eine Fragesitzung (Fehlalarm, Beleg: Abnahme von #966).
Die Störung bleibt außerdem eingetragen, wenn die Sitzung wieder arbeitet. Die Epic-Abnahme hat
dieselbe Logik.

## Änderung

Voraussetzung: #967 ist auf dem Hauptstand (`lage_uebersicht.hintergrund_laeuft`,
`dirigent.OBERGRENZE_S`). Beides wird wiederverwendet, keine zweite Erkennung.

- `core/hooks/dirigent_abnahme.py`: eine gemeinsame Prüfung „ergebnislos“ für beide Abnahmen.
  - Ruhende Sitzung mit Hintergrundlauf: nicht ergebnislos, solange der Lauf seit seiner ersten
    Erkennung in dieser Ruhephase weniger als `OBERGRENZE_S` (180 min) dauert. Die 30-Minuten-Frist
    beginnt erst nach dessen Ende. Kurze Lücken im Hintergrundlauf verlängern die Obergrenze nicht;
    erst echtes Arbeiten setzt sie zurück.
  - Ohne Hintergrundlauf oder über der Obergrenze: wie bisher nach 30 Minuten Ruhe.
  - Eine bereits gemeldete Störung **pausiert**, solange die Sitzung arbeitet, blockiert ist oder
    (innerhalb der Obergrenze) auf einen Hintergrundlauf wartet: Sie startet dann keine neue
    Fragesitzung, behält aber ihren Zähler (über den `roh`-Weg aus #968). Ruht die Sitzung danach
    wieder 30 Minuten ohne Ergebnis, folgt der nächste Anlauf nach #970 (höchstens drei, dann Frage
    an den PO).
- `core/hooks/dirigent_epic.py`: nutzt dieselbe Prüfung und dasselbe Pausieren.

## Acceptance Criteria

- **AC-1:** Eine Abnahmesitzung, die länger als 30 Minuten ruht, während ein Hintergrundlauf aktiv ist, wird innerhalb der Obergrenze nicht als ergebnislos gemeldet.
- **AC-2:** Endet der Hintergrundlauf und die Sitzung ruht weiter, erfolgt die Meldung erst 30 Minuten nach dem Ende, nicht sofort.
- **AC-3:** Läuft der Hintergrundlauf länger als die Obergrenze (auch mit kurzen Unterbrechungen), wird die Sitzung als ergebnislos gemeldet.
- **AC-4:** Arbeitet eine gemeldete Sitzung wieder, startet während dieser Zeit keine weitere Fragesitzung.
- **AC-5:** Ruht sie danach erneut 30 Minuten ohne Ergebnis, startet der nächste Anlauf mit fortgeschriebenem Zähler, sodass nach höchstens drei Anläufen die Frage an den PO folgt.
- **AC-6:** Eine ruhende Abnahmesitzung ohne Hintergrundlauf sowie eine verschwundene Sitzung werden wie bisher gemeldet.
- **AC-7:** AC-1, AC-4 und AC-5 gelten ebenso für die Epic-Abnahmesitzung.

## Scope

Die zwei genannten Dateien, eine neue Testdatei, CHANGELOG und Versionsnummer. App-Code unter
250 Zeilen. Nicht Teil: Erkennung des Hintergrundlaufs selbst (#967), Abschluss-Sitzungen (#919).

## Test Plan

Neue Datei `tests/test_dirigent_abnahme_wartet_979.py`, je AC mindestens ein Test; herdr- und
GitHub-Aufrufe ersetzt, Datenordner in `tmp_path`, nur erfundene Daten. Zuerst rot. Die bestehenden
Tests `tests/test_dirigent*.py` laufen mit.

## Definition of Done

- [ ] Alle ACs durch Tests belegt, Tests vorher rot
- [ ] Bestehende Dirigent-Tests grün
- [ ] CHANGELOG und Version aktualisiert, veröffentlicht
