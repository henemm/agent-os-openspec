# Mini-Spec: Gelöste Wiederholungs-Störung gilt als behoben (#1028)

Ursache: `core/hooks/dirigent_wiederholung.py` behält `gesperrt: true` am Eintrag, bis 60 Minuten
seit dem letzten echten Start vergangen sind, auch ohne weiteren Startversuch.

Lösung: `gesperrt` trägt den Zeitpunkt des letzten gesperrten Versuchs. Die Störung gilt nur,
solange dieser weniger als 10 Minuten (fünf Takte) alt ist. Ohne Versuch im aktuellen Lauf ist
sie als ruhend markiert; `dirigent_stoerung.behandeln` startet dafür keine Fragesitzung.

## Scope
- `core/hooks/dirigent_wiederholung.py`, `core/hooks/dirigent_stoerung.py` (eine Zeile; PR #1030 ändert dieselbe Datei an anderer Stelle)
- neue Testdatei, CHANGELOG, Versionsnummer

## Acceptance Criteria
- **AC-1:** Given eine Störung aus gesperrten Startversuchen / When 10 Minuten lang kein Startversuch für das Issue mehr protokolliert ist / Then meldet der Dirigent keine Störung `wiederholung` mehr und behandelt die offene Fragesitzung wie bei jeder behobenen Störung.
- **AC-2:** Given die Fragesitzung hat sich geschlossen und der aktuelle Lauf enthält keinen Startversuch / When der Dirigent die noch nicht verfallene Störung behandelt / Then startet keine neue Fragesitzung und kein weiterer Anlauf wird gezählt.
- **AC-3:** Given der Startversuch wird weiterhin in jedem Lauf gesperrt / When beliebig viele Läufe vergehen / Then bleibt die Störung bestehen und Folgeanläufe laufen wie bisher.
- **AC-4:** Given eine als behoben geltende Störung innerhalb der 60 Minuten Sperrfrist / When ein neuer Startversuch gesperrt wird / Then ist der Start weiterhin gesperrt und die Störung gilt wieder.
- **AC-5:** Given eine vorhandene Ablage mit dem alten Wert `gesperrt: true` / When der neue Stand läuft / Then läuft er ohne Fehler und wertet den Eintrag erst beim nächsten gesperrten Versuch wieder als Störung.

## Was darf sich nicht ändern
- Die Startsperre selbst (#938, #960): Zeitpunkt, Schwelle und Verfall nach 60 Minuten.
- Störungen aus der reinen Anzahl (Schwelle 10 für schließen, anstoßen, wecken, Fehler).

## Manuelle Test-Schritte
1. Keine; alles automatisiert.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `tests/test_dirigent_wiederholung_behoben_1028.py`: AC-1 bis AC-5 über `lauf` mit Protokollzeilen

## Test Plan
- Neue Tests zuerst rot, dann grün (AC-1 bis AC-5); danach die ganze Testsammlung mit `pytest -n 4`.

## Definition of Done
- AC-1 bis AC-5 durch Tests belegt, bestehende Dirigent-Tests grün, Version veröffentlicht, #1028 geschlossen.
