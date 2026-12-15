# Mini-Spec: Dirigent-Dienst öffnet keine eigenen Fenster mehr, fertige Aufträge räumen sich weg (#936)

Teil von Epic #894, ersetzt den Zuschnitt aus #922. PO-Befunde 2026-12-15, wörtlich: „du hast mehrere Fenster-Zombies
hinterlassen (Dirigent Kette, Dirigent Epic…)“ und „Aber genau in den Sitzung läuft kein Claude mehr. Das hast du
irgendwie nicht im Griff!“ Für den PO ist ein Arbeitsbereich gleich einer Claude-Sitzung; ein Bereich nur mit Leiste und
leerer Shell wirkt wie eine tote Sitzung.

## Scope
- `core/hooks/dirigent_dienst.py`: `_seitenleiste`, `_leiste_aufrufen`, `seitenleiste_skript` entfallen; neu `_stand_schreiben`
  (Stand je Auftrag in `stand.json`), Abmeldung fertiger Aufträge, einmaliges Schließen alter „Dirigent …“-Bereiche.
- `core/hooks/dirigent_leiste.py`: Anlegen von Bereichen (`bereich`, `label`, `argumente`) entfällt; `herdr` und `schliessen`
  (nur Aufräumen alter Bereiche, nur Label `Dirigent `) bleiben.
- Tests zu #915, #919, #922 angepasst, CHANGELOG, Version.
- Nicht im Scope: die Anzeige im Bereich „Lage“ (Folgeschritt in `henemm-infra`, eigenes Issue), Telegram/Claude MQ.

## Acceptance Criteria
- **AC-1:** Ein Lauf des Dienstes legt nie einen herdr-Arbeitsbereich an: kein `workspace create` und kein Aufruf des Leisten-Skripts, weder bei neuem noch bei laufendem Auftrag, Kette oder Epic.
- **AC-2:** Stehen in `zustand.json` unter `leisten` noch „Dirigent …“-Bereiche, schließt der nächste Lauf jeden einmal (`workspace close`), leert `leisten` und schreibt je Bereich eine Protokollzeile; weitere Läufe schließen nichts mehr. Fremde Bereiche ohne Label-Präfix `Dirigent ` werden nie geschlossen.
- **AC-3:** Je Auftrag schreibt jeder Lauf in `stand.json` (Ordner des Dienstes, ein Eintrag je Auftragsschlüssel) die Felder: Vorhaben (Text), fertig, von, läuft (Issue-Liste), als Nächstes (Issue-Liste), wartet auf PO (Issue-Liste), abschluss (Wahrheitswert) und Zeitpunkt. Die Datei wird atomar geschrieben; ein Schreibfehler ist nur eine Protokollzeile und lässt den Lauf nicht scheitern.
- **AC-4:** „fertig“ zählt die Teile, die erledigt sind (geschlossen und abgenommen), „von“ alle Teile des Auftrags; „läuft“ sind die Teile mit offener Sitzung, „als Nächstes“ die bereiten Teile ohne Sitzung in Plan-Reihenfolge, „wartet auf PO“ die gemeldeten wartenden Sitzungen.
- **AC-5:** Ist ein Auftrag erledigt, meldet der Dienst ihn selbst ab (Eintrag aus der Auftragsliste und aus `stand.json` entfernt, eine Protokollzeile): Kette, wenn alle Glieder erledigt sind; Epic, wenn alle Teile erledigt sind, das Epic selbst geschlossen ist und keine Abschluss-Sitzung (#919) mehr offen ist. Davor bleibt der Auftrag mit seinem Stand bestehen.
- **AC-6:** Scheitert das Abfragen von Soll/Ist, bleibt der letzte Stand in `stand.json` stehen und der Auftrag wird nicht abgemeldet.
- **AC-7:** Alle übrigen Abläufe (Starten, Anstoßen, Abnahme #915, Epic-Abnahme #916, Abschluss #919, Störungen #897) bleiben unverändert; die zugehörigen Tests bleiben grün.

## Verworfene Alternativen
- Leere Shell im Bereich nur schließen: von Hand probiert, danach scheitert der nächste Leisten-Aufruf (Exit 1, weil die gespeicherte Pane die geschlossene Root-Pane ist) und der Bereich wird neu angelegt.
- Claude-Sitzung im Bereich der Leiste starten: ein weiterer Bereich je Auftrag, dasselbe Zombie-Risiko.

## Test Plan
- Unit-Tests mit Attrappen für gh und herdr; Läufe über mehrere `dirigent_dienst.run`-Aufrufe (AC-1 bis AC-6), bestehende Tests zu #881 bis #922 angepasst bzw. unverändert grün.

## Definition of Done
- Tests grün, Version und CHANGELOG aktualisiert, ausgeliefert, Version veröffentlicht.
- Nachweis: nach einem echten Lauf auf dem Server gibt es keinen Bereich „Dirigent …“ mehr und weitere Läufe legen keinen an.
