# Mini-Spec: Sitzung steuert Vorhaben über den Dienst (#1098)

## Ansatz

Neue Unterbefehle von `dirigent.py auftrag`, auszuführen wie bisher auf dem Rechner des Dienstes:
`anhalten <Vorhaben>`, `weiter <Vorhaben>`, `reihenfolge <Vorhaben> [<Vorhaben> …]` (die genannten
zuerst, der Rest behält seine Folge). `<Vorhaben>` ist der Schlüssel oder kurz `<Repo>#<N>`
(Epic, sonst die einzige Kette mit diesem Glied); das gilt auch für `remove`.

- **Ablage:** Feld `angehalten` je Eintrag in `auftraege.json`; die Reihenfolge ist die der Liste.
  Der Dienst arbeitet die Liste schon heute von oben ab, also bekommt das erste Vorhaben freie
  Plätze zuerst. Gemeint ist die Reihenfolge der Vorhaben, nicht der Aufgaben darin.
- **Sperre:** eigene kurze Sperre `auftraege.lock` um jedes Lesen-Ändern-Schreiben der Auftragsliste
  und um Aufbau und Schreiben von `lagebild.json`, in Befehl und Dienst. Nicht `dirigent.lock`: die
  hält ein Lauf oft über eine Minute, ein Befehl soll nicht so lange warten.
- **Sofort sichtbar:** Nach jeder Änderung (auch `add` und `remove`) zieht der Befehl das
  vorhandene `lagebild.json` nach und verteilt die Kopien. Er fragt weder GitHub noch herdr.
  `zeitpunkt` bleibt der des letzten Laufs, damit „VERALTET“ und „Dienst steht“ ehrlich bleiben.
- **Anhalten:** `dirigent_lagebild.zeilen` liefert startbare Aufgaben eines angehaltenen Vorhabens als
  `wartet`, Grund „angehalten“, statt `als_naechstes`. `plan` startet nur `als_naechstes`.
  Vor jedem Start wird `angehalten` frisch gelesen (Befehl mitten im Lauf).
- **Läuft trotz Anhalten weiter:** laufende Sitzungen samt Anstoßen, Wecken, Schließen und
  Störungsfragen, ebenso Abnahme, Epic-Abnahme und Abschluss. Sie bringen Begonnenes zu Ende.
- **Neue Felder** im Lagebild je Vorhaben: `angehalten`, `neu` (aufgenommen, noch kein Lauf).
  Nur Ergänzung, `version` bleibt 1; `auftraege.json` ohne das Feld gilt als nicht angehalten.

Verworfen: (a) Befehle in eine Warteschlange, die der Dienst im nächsten Takt liest: nicht sofort
sichtbar. (b) `run` nach jedem Befehl: dauert über eine Minute und startet Sitzungen nebenbei.

## Acceptance Criteria

- **AC-1:** Given ein vorhandenes Lagebild / When ein Vorhaben mit `auftrag add` aufgenommen wird / Then steht es ohne weiteren Befehl und ohne Dienstlauf in `lagebild.json` und `dirigent.py lage`, als „neu aufgenommen, Aufgaben folgen beim nächsten Lauf“ und nicht als Ausfall.
- **AC-2:** Given ein Dienstlauf ist schon unterwegs / When währenddessen ein Vorhaben aufgenommen, angehalten, umsortiert oder entfernt wird / Then zeigt auch das am Laufende geschriebene Lagebild den neuen Stand, und ein dabei neu aufgenommenes Vorhaben gilt nicht als Ausfall; war es dem Lauf bekannt und seine Abfrage scheiterte, gilt es wie bisher als Ausfall.
- **AC-3:** Given ein Vorhaben mit startbaren Aufgaben und freiem Platz / When es angehalten ist / Then startet der Dienst keine seiner Aufgaben, auch nicht, wenn das Anhalten nach Beginn des Laufs und vor dem Start kam; andere Vorhaben starten weiter.
- **AC-4:** Given ein angehaltenes Vorhaben mit laufender Sitzung / When der Dienst läuft / Then begleitet er die Sitzung unverändert (Anstoßen, Wecken, Schließen, Abnahme) und beendet sie nicht wegen des Anhaltens.
- **AC-5:** Given ein angehaltenes Vorhaben ohne laufende Sitzung / When mehr als 15 Minuten vergehen / Then entsteht keine Störung `stillstand`; nach `weiter` beginnt die Frist neu.
- **AC-6:** Given ein angehaltenes Vorhaben / When `weiter` aufgerufen wird / Then zeigt das Lagebild sofort wieder „als Nächstes“ statt „angehalten“, und der nächste Lauf startet bei freiem Platz.
- **AC-7:** Given mehrere Vorhaben / When `reihenfolge` mit einem oder mehreren davon aufgerufen wird / Then stehen diese sofort in Auftragsliste und Lagebild vorn, keines geht verloren, und bei nur einem freien Platz startet der nächste Lauf aus dem ersten Vorhaben mit startbarer Aufgabe.
- **AC-8:** Given ein unbekanntes, mehrdeutiges oder in `reihenfolge` doppelt genanntes Vorhaben / When ein Befehl damit aufgerufen wird / Then endet er mit Exit 1 und verständlicher Meldung, ohne Auftragsliste oder Lagebild zu ändern; `anhalten` und `weiter` zweimal hintereinander sind dagegen erlaubt und wirkungslos.
- **AC-9:** Given gleichzeitige Änderungen durch mehrere Sitzungen oder den Dienst (Abmelden) / When sie sich überschneiden / Then geht keine Änderung verloren und keine Datei ist halb geschrieben.
- **AC-10:** Given kein oder ein unlesbares Lagebild / When ein Befehl die Auftragsliste ändert / Then gelingt die Änderung, der Befehl nennt, dass sie mit dem nächsten Lauf sichtbar wird, und erfindet kein Lagebild.
- **AC-11:** Given ein nachgezogenes Lagebild / When es angezeigt wird / Then ist seine Uhrzeit die des letzten Laufs, `dirigent.py lage` nennt am Vorhaben „angehalten“, und erreichbare andere Rechner bekommen dieselbe Änderung als Kopie.
- **AC-12:** Given eine Leitstand-Sitzung / When eines ihrer Vorhaben aufgenommen, angehalten oder fortgesetzt wurde / Then nennt der Sitzungs-Hook das bei der nächsten Nachricht einmal als Änderung, auch wenn das Vorhaben keine Aufgabenzeile hat.

## Was darf sich nicht ändern

- `auftrag add`, `list` und `remove` mit vollem Schlüssel verhalten sich wie bisher; `add` hebt ein Anhalten nicht auf.
- Kennungen bleiben stabil und werden nie zweimal vergeben.
- Ohne angehaltenes Vorhaben startet der Dienst genau wie bisher.
- Ein Fehler beim Nachziehen oder Verteilen macht die Änderung der Auftragsliste nicht rückgängig und bricht keinen Lauf ab.

## Manuelle Test-Schritte

Keine für den PO; alles automatisiert.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_dirigent_steuern_1098.py` deckt AC-1 bis AC-12 ab, Befehle als Prozess, erfundene Daten
- [ ] `docs/dirigent.md`, `core/commands/dirigent.md` (samt Skill-Sync), CHANGELOG und Version im selben PR
