# Mini-Spec: Ticket-Spalte der Herdr-App, Randfaelle (#1127)

Epic #1112, Folge der Gegenpruefung zu #1117. Alle drei Punkte haben geringe Schwere, kein Datenverlust.

Befund und Loesung:
1. `scripts/herdr_app_leiste.py entfernen` loescht erst das Layout, dann den ganzen Mod-Ordner samt `installation.json`. Bricht das Loeschen ab oder ist der Ordner ein Symlink, bleibt ein Mod ohne `installation.json`; `einrichten` und `entfernen` verweigern danach. Loesung: Mod-Ordner-Inhalt zuerst, `installation.json` zuletzt loeschen; ist der Mod-Ordner ein Symlink, wird nur der Link entfernt, nie sein Ziel.
2. Formfehler in `settings.json` (`layouts` als Liste, `layouts.main` als Text) oder `options` als Liste in `main.json` fuehren in `abgeleitetes_layout` zu einem Traceback. Loesung: Typen pruefen, sonst die Teile als leer behandeln (Einstellungen) bzw. mit klarer Meldung `Fehler: …` und Exit 1 abbrechen, ohne etwas zu aendern (`main.json`).
3. `core/herdr-app/openspec-tickets/modell.js`: `openspec.step=toString` trifft `Object.prototype` (`SCHRITTE[step]`); ein Label, das kein Text ist, bricht das Zeichnen ab (`.match`). Loesung: `Object.hasOwn(SCHRITTE, step)` und `String(...)` fuer Labels.

## Scope
- Betroffen: `scripts/herdr_app_leiste.py`, `core/herdr-app/openspec-tickets/modell.js`, ein neuer Test `tests/test_herdr_app_ticketspalte_randfaelle_1127.py`, `CHANGELOG.md`, Versionsnummer.
- Nicht betroffen: Aufbau des Layouts, Lagebild, `braucht-dich`, die Ausgabe im Normalfall.

## Acceptance Criteria
- **AC-1:** Given ein Mod-Ordner, dessen Loeschen mittendrin abbricht / When `entfernen` erneut laeuft / Then ist `installation.json` noch da (wird zuletzt geloescht) und der zweite Lauf raeumt vollstaendig auf, ohne zu verweigern.
- **AC-2:** Given der Mod-Ordner ist ein Symlink / When `entfernen` laeuft / Then wird nur der Link entfernt, das Ziel und sein Inhalt bleiben unveraendert.
- **AC-3:** Given `settings.json` mit `layouts` als Liste oder `layouts.main` als Text / When `einrichten` laeuft / Then gibt es keinen Traceback; die Einstellung zaehlt als nicht gesetzt und das Layout wird mit den Standardwerten abgeleitet.
- **AC-4:** Given `options` in `main.json` als Liste (oder Eintraege, die keine Objekte sind) / When `einrichten` laeuft / Then endet es mit der Meldung `Fehler: …` und Exit 1 (kein Traceback), und es wurde nichts geaendert.
- **AC-5:** Given ein Terminal mit `openspec.step=toString` (oder `constructor`, `__proto__`) / When die Karte gebaut wird / Then zeigt der Schritt den Rohtext des Labels statt einer Funktion aus `Object.prototype`.
- **AC-6:** Given ein Label, das kein Text ist (Zahl, Objekt, Liste) / When die Karte gebaut wird / Then bricht das Zeichnen nicht ab und die Karte erscheint mit leerem bzw. als Text dargestelltem Wert.

## Was darf sich nicht aendern
- Normalfall von `einrichten`, `entfernen` und `status` (Ausgaben, Merker, Layout-Inhalt) und alle Karten mit gueltigen Labels.
- Bestehende Tests `tests/test_herdr_app_ticketspalte_1117.py` und `tests/test_herdr_app_labels_1114.py` bleiben gruen.

## Test Plan
- Neuer Test je Punkt zuerst rot, dann gruen: Skript mit `HERDR_APP_HOME` im Temp-Ordner und Attrappe fuer `herdr-app`; `modell.js` per `node` mit Attrappen-Daten.

## Manuelle Test-Schritte
1. Automatisierter Test `tests/test_herdr_app_ticketspalte_randfaelle_1127.py`.
2. Bestehende Tests zur Ticket-Spalte laufen gruen.

## Definition of Done
- Je Punkt (1 bis 3) war ein Test rot und ist gruen; alle Tests der Ticket-Spalte gruen.
- CHANGELOG-Eintrag und Versionsnummer erhoeht; `docs/bedienung.md` unveraendert, da sich fuer Benutzer nichts aendert.
