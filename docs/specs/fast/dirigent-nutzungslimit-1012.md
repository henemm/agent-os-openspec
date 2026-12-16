# Mini-Spec: Dirigent erkennt das Nutzungslimit, hält still und macht danach selbst weiter (#1012)

Teil von #894, baut auf #902, #913, #917 und #967 auf. Ist das Nutzungslimit eines Claude-Kontos erreicht, meldet der
Dienst die stehenden Sitzungen heute als Hänger, schickt Anstöße ins Leere und startet Fragesitzungen, die am
selben Limit scheitern. Nach dem Zurücksetzen nimmt niemand die Arbeit wieder auf.

## Beleg
- Echte Meldung auf dem Bildschirm (2026-12-16): `⎿  You've hit your 5-hour limit · resets 3:40pm (Europe/Berlin)`,
  darunter `/usage-credits to finish what you’re working on.` Wochenlimit aus einem früheren Verlauf:
  `You've hit your weekly limit · resets Dec 4 at 1am (Europe/Berlin)`.
- Am selben Tag um 15:07 Uhr arbeitete eine betroffene Sitzung nach einem Kontowechsel schon vor 15:40 Uhr weiter.
  Eine Pause muss deshalb auch vor der Rücksetzzeit enden können.

## Scope
- Neu `core/hooks/dirigent_limit.py` (Erkennen, Pausen fortschreiben, Fortsetzen); `core/hooks/dirigent.py` (`plan`),
  `core/hooks/dirigent_dienst.py` (Einbau im Lauf, Zustand), `core/hooks/dirigent_stoerung.py` (klare Art, Rechnerwahl),
  `core/hooks/herdr_bridge.py` (`pane_lesen`); dazu `core/commands/dirigent.md` (+ generiertes Skill), Tests,
  CHANGELOG, Version.
- Umfang: rund 200 Zeilen Code in 5 Dateien.
- Gehört dazu, wird im Repo `henemm-infra` ausgeliefert: `scripts/lage.py` liest `limit.json` und zeigt die Pause im
  Arbeitsbereich „Lage“ (rund 20 Zeilen, eigene Tests dort). #1012 schließt erst, wenn auch das läuft.
- Nicht im Scope: Erkennen, welches Konto auf welchem Rechner angemeldet ist; Telegram.

## Verhalten
1. **Erkennen:** Nur ruhende Sitzungen (`idle`/`done`). Es zählt nur eine Zeile, die (nach `⎿`, `⏺` und Leerraum) mit
   `You've hit your … limit · resets …` beginnt (beide Apostroph-Arten) und nach der weder eine neue Antwort (`⏺`)
   noch eine neue Eingabe (`❯` mit Text) folgt. Zitate im Fließtext zählen nicht.
2. **Rücksetzzeit:** `3:40pm`, `3pm`, `Dec 4 at 1am`, jeweils mit Zeitzone in Klammern; ohne oder mit unbekannter Zone
   gilt Europe/Berlin. Ohne Datum gilt der nächste passende Zeitpunkt. Liegt er beim 5-Stunden-Limit mehr als 5 Stunden
   voraus, ist die Meldung alt und das Limit schon zurückgesetzt. Nicht lesbare Zeit: keine Pause, Verhalten wie heute.
3. **Merken:** `zustand.json` bekommt `limit` (`rechner|pane` → Rücksetzzeit, Rechner). Die zuerst ermittelte
   Rücksetzzeit bleibt bestehen, auch wenn die Pane verschwindet.
4. **Stillhalten je Rechner:** Das Limit gilt für den Rechner, auf dem die Meldung steht (ein Konto je Rechner). Bis zur
   Rücksetzzeit dort keine Anstöße, kein Wecken, keine Hänger- und Steht-Meldungen, keine Fragesitzungen, keine neuen
   Starts, auch keine Abnahme-, Epic- und Abschluss-Sitzungen. Der Rechner steht für das Konto, weil je Rechner genau ein
   Konto angemeldet ist und der Dienst das Konto selbst nicht verlässlich lesen kann. Andere Rechner arbeiten weiter. Teilt ein zweiter Rechner
   das Konto, hält er still, sobald dort selbst eine Sitzung die Meldung zeigt.
5. **Fragesitzungen** weichen auf den anderen Rechner aus (iMac oder Rechner des Dienstes). Sind beide gesperrt,
   entfällt der Start bis zum nächsten Lauf, ohne als Fehler oder Anlauf zu zählen.
6. **Pausierte Sitzung:** `plan` liefert `melden_pausiert` mit `bis`, auch bei `state=du`. Die Art ist klar (keine
   Störung) und kein Stillstand.
7. **Fortsetzen:** Ab 60 Sekunden nach der Rücksetzzeit sendet der Dienst jeder pausierten Sitzung genau einmal einen
   festen Satz. Das gilt für Sitzungen mit Issue in einem Repo der Aufträge und für die eigenen Frage-, Abnahme-, Epic-
   und Abschluss-Sitzungen; fremde Sitzungen werden nie angesprochen. Danach 5 Minuten kein Anstoß. Steht die Meldung
   dann noch, wird die Rücksetzzeit neu ermittelt: wieder Pause oder Verhalten wie heute.
8. **Früher frei:** Zeigt eine pausierte Sitzung die Meldung nicht mehr und bleibt das mindestens 60 Sekunden so, ist das
   Konto wieder nutzbar (z. B. Kontowechsel). Die Sperre des Rechners endet, die übrigen Sitzungen werden fortgesetzt.
9. **Einmal sichtbar:** Beginn und Ende der Sperre je Rechner und jedes Fortsetzen sind je eine Protokollzeile;
   `melden_pausiert` wird nicht protokolliert. `limit.json` enthält je gesperrtem Rechner genau einen Eintrag
   `{"rechner", "bis"}` (ISO-Zeit mit Zone), sonst `[]`. Die „Lage“ zeigt daraus je Rechner eine Zeile:
   `Nutzungslimit <Rechner>: pausiert bis HH:MM, geht von selbst weiter` (Berliner Zeit; an einem anderen Tag mit Datum).
10. **Eigene Sondersitzungen:** `pane_lesen` gibt für eine ruhende Pane mit gültiger Limit-Meldung `working` zurück.
    Damit laufen die 30-Minuten-Uhren der Frage-, Abnahme-, Epic- und Abschluss-Sitzungen während der Pause nicht.

## Acceptance Criteria
- **AC-1:** Given die Bildschirmausgabe mit `You've hit your 5-hour limit · resets 3:40pm (Europe/Berlin)` um 15:00 Uhr Berliner Zeit / When der Dienst sie auswertet / Then gilt die Sitzung als pausiert bis 15:40 Uhr Berliner Zeit, auch wenn der Dienst in UTC läuft.
- **AC-2:** Given `weekly limit · resets Dec 4 at 1am (Europe/Berlin)` am 2. Dezember / When der Dienst sie auswertet / Then ist die Rücksetzzeit der 4. Dezember, 1 Uhr Berliner Zeit.
- **AC-3:** Given ein Zitat der Meldung im Fließtext, eine Meldung mit späterer Antwort oder Eingabe darunter, eine unlesbare Zeit oder eine 5-Stunden-Meldung, deren Zeit über 5 Stunden voraus läge / When der Dienst sie auswertet / Then gilt die Sitzung nicht als pausiert.
- **AC-4:** Given eine pausierte Sitzung, auch mit `state=du` oder abgelaufener Wartefrist / When `plan` vor der Rücksetzzeit läuft / Then liefert er für sie nur `melden_pausiert` mit `bis`, und es entsteht keine Störung, auch kein Stillstand.
- **AC-5:** Given der iMac ist gesperrt und Aufgaben sind bereit / When der Dienst läuft / Then startet dort nichts und keine andere Sitzung dort wird angestoßen oder geweckt, während ein freier anderer Rechner wie bisher startet und anstößt.
- **AC-6:** Given eine Störung entsteht, während der iMac gesperrt ist / When der Dienst läuft / Then startet die Fragesitzung auf dem Rechner des Dienstes; sind beide gesperrt, startet keine, und der Lauf bleibt erfolgreich ohne verbrauchten Anlauf.
- **AC-7:** Given eine pausierte Sitzung eines Auftrags-Repos und die Rücksetzzeit ist 60 Sekunden vorbei / When der Dienst mehrmals läuft / Then bekommt sie genau einmal den Fortsetzen-Satz, protokolliert mit Rechner und Pane, und 5 Minuten lang keinen weiteren Anstoß.
- **AC-8:** Given eine pausierte Sitzung ohne Bezug zu einem Auftrag / When die Rücksetzzeit vorbei ist / Then sendet der Dienst ihr nichts, hat den Rechner bis dahin aber trotzdem gesperrt.
- **AC-9:** Given 5 Minuten nach dem Fortsetzen steht eine neue Limit-Meldung mit neuer Zeit auf dem Bildschirm / When der Dienst läuft / Then pausiert die Sitzung erneut; steht nur die alte Meldung da, gilt wieder das bisherige Verhalten.
- **AC-10:** Given eine pausierte Sitzung arbeitet vor der Rücksetzzeit mindestens 60 Sekunden ohne Limit-Meldung weiter / When der Dienst läuft / Then endet die Sperre des Rechners und seine übrigen pausierten Sitzungen werden fortgesetzt.
- **AC-11:** Given drei pausierte Sitzungen auf einem Rechner über mehrere Läufe / When der Dienst läuft / Then stehen in `limit.json` genau ein Eintrag mit Rechner und Uhrzeit und im Protokoll genau eine Zeile zum Beginn der Sperre; nach dem Ende ist `limit.json` leer.
- **AC-12:** Given eine Frage-, Abnahme-, Epic- oder Abschluss-Sitzung steht über 30 Minuten am Limit / When der Dienst läuft / Then wird sie weder geschlossen noch als ergebnislos gemeldet, sondern nach der Rücksetzzeit fortgesetzt.
- **AC-13:** Given `limit.json` mit einem Eintrag für den iMac bis 15:40 Uhr / When die „Lage“ sich aktualisiert / Then zeigt sie genau eine Zeile mit Grund, Rechner und 15:40; bei leerer oder fehlender Datei zeigt sie keine Zeile und keinen Fehler.

## Was darf sich nicht ändern
- Ohne Limit-Meldung bleiben Plan, Starts, Anstöße, Störungen und Protokoll unverändert.
- Ein Lesefehler der Limit-Prüfung bricht den Lauf nie ab und sperrt keinen Rechner.
- Alte `zustand.json` ohne `limit` bleibt lesbar.

## Test Plan
- `tests/test_dirigent_nutzungslimit_1012.py`: Unit-Tests mit Attrappen und festen Uhrzeiten, Bildschirmtexte nach den
  echten Meldungen, zuerst rot. Bestehende Dirigent-Tests bleiben grün.

## Manuelle Test-Schritte
1. Keine für den PO; der Ablauf Limit → Stillhalten → Fortsetzen läuft als Test über mehrere Dienstläufe.

## Definition of Done
- Tests grün, Version und CHANGELOG aktualisiert, ausgeliefert, Version veröffentlicht.
- Die Anzeige in der „Lage“ (AC-13) ist in `henemm-infra` getestet und ausgeliefert.
- Im Dienstprotokoll ist belegt, dass eine pausierte Sitzung nach der Rücksetzzeit ohne Zutun weiterarbeitet. Bis
  dahin bleibt das Issue offen.
