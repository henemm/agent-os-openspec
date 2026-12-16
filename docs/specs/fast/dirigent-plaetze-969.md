# Mini-Spec: Dirigent zählt Plätze richtig (#969)

Teil von Epic #881. Setzt die PO-Entscheidung vom 2026-12-13 (#892) um: Nur arbeitende Sitzungen
belegen einen Platz; die Seitenleiste zählt bereits so.

## Regel

Ein Platz auf einem Rechner ist genau dann belegt, wenn dort eine Sitzung arbeitet
(`agent_status == working`) oder gerade startet (vom Dienst vor weniger als 5 Minuten gestartet und
noch nicht als arbeitend, wartend oder fertig erkennbar), gleich aus welchem Projekt und ob mit
Auftrag. Platzbelegung und Issue-Belegung sind getrennt.

## Scope

Nur die Platzzählung des Dirigenten (Dienst und `/dirigent`): drei Hook-Dateien, Tests,
CHANGELOG und Version. Geschätzt ±80 Zeilen App-Code. Nicht enthalten: Plätze je Rechner,
Seitenleiste (henemm-infra), Ortsregel.

## Definition of Done

Alle Acceptance Criteria durch Tests belegt (vorher rot), volle Testsuite grün, Version
veröffentlicht und im Betrieb am Issue belegt, dass der Dienst neben arbeitenden Sitzungen
fremder Projekte nichts startet und neben wartenden den freien Platz nutzt.

## Test Plan

Unit-Tests in `tests/` mit nachgestellten herdr-Antworten: je ein Fall für AC-1 bis AC-7,
auf Ebene von `plan()` und eines Dienst-Laufs mit zwei Aufträgen.

## Acceptance Criteria

- **AC-1:** Given ein Rechner mit 2 Plätzen und zwei auf den PO oder ein anderes Projekt wartenden Sitzungen (nicht `working`) / When der Dirigent plant und eine Aufgabe bereit ist / Then startet er sie auf diesem Rechner.
- **AC-2:** Given ein Rechner mit 2 Plätzen und zwei arbeitenden Sitzungen eines nicht angemeldeten Projekts, auch ohne Issue-Nummer / When der Dienst läuft / Then startet er dort nichts.
- **AC-3:** Given eine wartende oder stehende Sitzung zu einem offenen Issue des Auftrags / When der Dirigent plant / Then startet er für dieses Issue keine zweite Sitzung, obwohl ihr Platz frei ist.
- **AC-4:** Given ein vom Dienst vor weniger als 5 Minuten gestartetes Issue / When dessen Sitzung noch nicht sichtbar oder noch nicht angelaufen ist / Then belegt der Start genau einen Platz; arbeitet die Sitzung bereits, zählt sie nicht doppelt.
- **AC-5:** Given arbeitende Frage-, Abnahme- oder Abschluss-Sitzungen des Dirigenten / When er plant / Then belegen sie einen Platz, erhalten aber wie bisher weder Anstoß noch Meldung.
- **AC-6:** Given zwei angemeldete Aufträge in einem Lauf / When beide planen / Then zählt jede arbeitende Sitzung und jeder frische Start des Laufs genau einmal, und kein Rechner wird über seine Plätze hinaus belegt.
- **AC-7:** Given der Dirigent selbst läuft als Sitzung in herdr / When er die Plätze zählt / Then belegt seine eigene Pane wie bisher (#891) keinen Platz.

## Umsetzung

- `core/hooks/lage_uebersicht.py`: `collect_sessions` gibt zusätzlich alle Agenten aller Projekte
  zurück (optional, bestehende Aufrufer unverändert); weiterhin nur eine herdr-Abfrage je Rechner.
- `core/hooks/dirigent.py`: `_ist` liefert die Liste der arbeitenden Sitzungen;
  `_freie_rechner` zählt diese Liste plus frische Starts.
- `core/hooks/dirigent_dienst.py`: `ist_sammeln` führt die Liste ohne Dubletten zusammen; die
  Zählung über andere Aufträge (`gesehen`/`_fremd`) entfällt, soweit die Liste sie ersetzt.

## Was darf sich nicht ändern

- Ortsregel, Ortswahl-Reihenfolge, Rechner-Sperre wegen Auslastung und Label `ort:imac`.
- Anstoßen, Hänger-/Wartemeldungen und Schließen wirken nur auf Sitzungen der Auftrags-Repos.
- Die Lage-Übersicht zeigt weiterhin nur Sitzungen des eigenen Projekts.
- Nicht erreichbare Rechner bekommen keinen Start.

## Bekannte Grenzen

- Eine wartende Sitzung, die wieder loslegt (Antwort des PO, Anstoß), kann einen Rechner kurzzeitig
  über seine Plätze bringen; neue Starts gibt es erst wieder bei freiem Platz.
- Eine Sitzung, die auf eigene Hintergrundarbeit wartet und in herdr nicht als `working` erscheint,
  gibt ihren Platz frei (gleiche Regel wie die Seitenleiste).

## Manuelle Test-Schritte

Keine für den PO. Betriebsnachweis in `/60-validate`: Trockenlauf von `plan()` mit den echten
herdr-Daten (arbeitende Sitzungen fremder Projekte zählen, wartende nicht), nach Auslieferung
Beleg aus dem Protokoll des Dienstes am Issue.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/`: je ein Test für AC-1 bis AC-7, vorher rot
