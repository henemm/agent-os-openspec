# Mini-Spec: dirigent-messung-macbook-1336 (Issue #1336)

Auf dem MacBook Pro zeigt die Tabelle „Auslastung der Rechner“ alle Rechner als nicht
erreichbar. Zwei Ursachen: Das Messskript liest `vm.loadavg` mit deutschem Dezimalkomma
(`3,59`), und `eigener()` hält das MacBook Pro für den „Server“, weil die Rechnerliste aus
Sicht des Servers geschrieben ist (nur dort `ssh: null`).

## Scope

- In: `core/hooks/dirigent_messung.py` (Messskript und Auswertung),
  `core/hooks/dirigent_rechner.py` (`eigener()`), Test `tests/test_dirigent_messung_macbook_1336.py`.
- Out: Rechnerliste auf dem iMac (Nebenbefund), Ortswahl, Sperrenlogik.

## Was ändert sich

- Das Messskript ruft `sysctl -n vm.loadavg` mit `LC_ALL=C` auf; `auswerten()` liest
  zusätzlich ein Dezimalkomma als Punkt.
- `eigener()`: ohne Umgebungsvariable und ohne `zugang: lokal` gilt der Eintrag, dessen Name
  (Leerzeichen, Bindestriche, Groß-/Kleinschreibung ignoriert) am Anfang des Rechnernamens
  (`socket.gethostname()`) steht; erst dann die bisherige Regel (einziger Eintrag ohne `ssh`).
  Auf dem Server bleibt das Ergebnis „Server“.
- Ein Eintrag ohne `ssh`, der nicht der eigene Rechner ist (der Server aus Sicht eines Macs),
  wird über den Alias `rennwienix` gemessen.

## Acceptance Criteria

- **AC-1:** Eine Messausgabe mit Dezimalkomma (`{ 3,59 12,04 23,04 }`) ergibt load 3.59; mit Punkt unverändert.
- **AC-2:** Das Messskript ruft `sysctl -n vm.loadavg` mit `LC_ALL=C` auf.
- **AC-3:** Mit der Serverliste und Rechnername `MacBook-Pro.local` ist `eigener()` „MacBook Pro“; bei unbekanntem Rechnernamen (Server) bleibt es „Server“.
- **AC-4:** Vom MacBook Pro aus wird der eigene Rechner lokal, der iMac per `ssh imac` und der Server per `ssh rennwienix` gemessen, nie sich selbst per ssh.

## Definition of Done

- Neue Tests grün, betroffene Messungs- und Rechner-Tests grün, Version und CHANGELOG erhöht,
  Cockpit auf dem MacBook Pro zeigt drei erreichbare Rechner.

## Test Plan

- `tests/test_dirigent_messung_macbook_1336.py` (zuerst rot), dazu `test_dirigent_messung_1066.py`,
  `test_dirigent_auslastung_1262.py`, `test_dirigent_rechner_963.py`, `test_dirigent_rechnerdatei_1049.py`.
