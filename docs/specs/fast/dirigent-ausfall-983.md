# Mini-Spec: Dirigent-Dienst meldet Rechner-Ausfall an den PO (#983)

Teil von #894. Der Dienst hat die Dirigent-Sitzung ersetzt, ruft deren Ausfall-Meldung aber nie auf:
`melden_rechner` landet nur im Protokoll. Vereinbart ist „Telegram nur bei Rechner-Ausfall“ (#897, #882).

## Scope
- Neu `core/hooks/dirigent_ausfall.py` (Auswertung und Versand), `core/hooks/dirigent_dienst.py` (sammeln, am Laufende aufrufen), `core/hooks/dirigent_wiederholung.py`; `core/commands/dirigent.md` (+ generiertes Skill), Tests, CHANGELOG, Version.
- Umfang: rund 80 Zeilen Code.
- Nicht im Scope: Meldung bei Wiederkehr, Kommandozeile `dirigent.py ausfall` (bleibt für den Altweg), Änderungen an `henemm-infra`.
- Ändert die Festlegung „ohne Versand“ aus der Spec zu #897.

## Verhalten
1. Jeder Auftrag liefert die Erreichbarkeit aus `ist_sammeln` (mobile, ausgeschaltete und unbekannte Rechner sind dort schon entfernt, #963). Ausgelastete Rechner und die Sperre aus `lage.py --kapazitaet` zählen nicht. Sieht mindestens ein Auftrag einen Rechner, gilt er als erreichbar.
2. Nach allen Aufträgen wertet der Dienst einmal mit `dirigent.ausfall_pruefen` aus (zwei Läufe in Folge, einmal je Ausfall, Ende bei gutem Zustand). Zustand in `ausfall.json` im Datenordner des Dienstes.
3. Die eigene Abfrage gilt als kaputt, wenn der Rechner des Dienstes (`Server`) als unerreichbar erscheint oder kein Auftrag ein Ist geliefert hat: nichts senden, `ausfall.json` unverändert, Protokollzeile.
4. Neu ausgefallene Rechner gehen in **eine** Nachricht: `send.sh infra broadcast high "<Betreff>" "<Text>"`, Standardpfad `~/claude-mq/send.sh`, ersetzbar über `OPENSPEC_DIRIGENT_MELDEN`.
   - Betreff: `Rechner ausgefallen: <Namen, alphabetisch, mit Komma>`
   - Text: `Seit zwei Prüfungen nicht erreichbar: <Namen>. Der Dirigent startet dort keine neuen Aufgaben.`
5. Scheitert der Versand (Skript fehlt, Exit ≠ 0, Zeitüberschreitung 30 s), gilt der Ausfall nicht als gemeldet: Protokollzeile `fehler`, Lauf endet mit Exit 1, der nächste Lauf versucht es erneut.
6. `melden_rechner` zählt nicht mehr für die Wiederholungs-Erkennung (#916): Der PO ist informiert, eine Fragesitzung nach zehn Läufen wäre eine zweite Meldung zum selben Ausfall und kann einen ausgefallenen Rechner nicht reparieren.

## Bekannte Grenzen
- Ohne registrierten Auftrag wird nicht geprüft (wie zuvor: ohne Dirigent keine Meldung).
- Fällt der Server selbst aus, meldet das die Server-Überwachung, nicht dieser Dienst.

## Test Plan
- Unit-Tests über `dirigent_dienst.run()` mit Attrappen für Soll/Ist und einer Skript-Attrappe als Versand: Ausfall, Wiederkehr und erneuter Ausfall, mobiler Rechner, zwei Aufträge (auch widersprüchlich), kaputte Abfrage, gescheiterter Versand.
- Unit-Test: `dirigent_wiederholung.schluessel` liefert für `melden_rechner` nichts.
- Probelauf: `dirigent.py run` mit `env -i HOME=… PATH=/usr/bin:/bin`, herdr- und Versand-Attrappe, zwei und drei Läufe → genau eine Nachricht.
- Bestehende Tests zu #881–#977 bleiben grün, außer denen, die die Zählung von `melden_rechner` festschreiben (werden angepasst).

## Acceptance Criteria
- **AC-1:** Given ein fester Rechner ist unerreichbar / When zwei Läufe in Folge stattfinden / Then wird genau beim zweiten Lauf eine Nachricht mit dem festen Betreff und Text gesendet, bei weiteren Läufen keine.
- **AC-2:** Given ein gemeldeter Rechner war wieder erreichbar / When er erneut zwei Läufe lang fehlt / Then wird erneut genau einmal gesendet; die Wiederkehr selbst sendet nichts.
- **AC-3:** Given ein mobiler Rechner ist ausgeschaltet oder ein Rechner nur ausgelastet / When beliebig viele Läufe stattfinden / Then wird nichts gesendet.
- **AC-4:** Given zwei Aufträge und zwei ausgefallene Rechner / When zwei Läufe stattfinden / Then gibt es eine Nachricht mit beiden Namen; sieht einer der Aufträge einen Rechner, wird er nicht gemeldet.
- **AC-5:** Given der Server erscheint als unerreichbar oder kein Auftrag liefert ein Ist / When der Lauf endet / Then wird nichts gesendet und `ausfall.json` bleibt unverändert.
- **AC-6:** Given der Versand scheitert / When der nächste Lauf stattfindet / Then wird erneut gesendet; der gescheiterte Lauf endet mit Exit 1 und protokolliert den Fehler.
- **AC-7:** Given ein Rechner fehlt zehn und mehr Läufe lang / When die Wiederholungs-Erkennung läuft / Then startet sie dafür keine Fragesitzung.

## Definition of Done
- Alle AC durch Tests belegt, Probelauf unter Cron-Umgebung erzeugt genau eine Nachricht.
- CHANGELOG und Version angehoben, Änderung veröffentlicht, Issue #983 geschlossen.
