# Intake: Ticket aufnehmen

**Einstieg für jede Aufgabe**, auch für Bugs. Kein Track, keine Phasen, keine Freigabewörter (Epic #1709).

Hintergrund: `docs/befehle/00-intake.md` im Plugin.

## Ablauf

1. **Verstehen.** Aufgabe aus ARGUMENTS oder letzter Nachricht; mit Issue-Nummer `gh issue view <N> --json title,body,labels,comments`, bei Epic-Zugehörigkeit auch das Epic lesen. Problem in zwei Sätzen festhalten. Nur lesen: `Explore`.
   Bei Bugs: Duplikat suchen (`gh issue list --search "<Stichwort>" --state open`), Fehler nachstellen, Ursache mit `Datei:Zeile` belegen, erst dann fixen.
2. **Belegtes nicht anfassen.** Laufende Sitzungen (`hc ls`, `ListAgents`) und offene Pull Requests des Projekts prüfen.
3. **Eintragen.** Mit Issue-Nummer: `python3 .claude/hooks/session_singleton_guard.py claim --issue <N>[,<M>...]`. Lehnt es ab, nicht weiterarbeiten und melden, wer wo seit wann daran arbeitet; `--uebernehmen` nur, wenn die andere Sitzung nachweislich ruht. Stand prüfen: `python3 .claude/hooks/workflow.py claim status`.
4. **Eigene Arbeitskopie** (`EnterWorktree`) vom neuesten Hauptstand.
5. **Bauen und testen.** Tests für Logik und jede sichtbare Änderung zuerst rot, dann grün; Aufwand nach Risiko: Kleinkram ein gezielter Test plus betroffene Tests, Komplettlauf nur bei echtem Risiko (Daten, Sicherheit, Geld, schwer Umkehrbares).
6. **Benutzen.** Ergebnis so durchspielen, wie der PO es benutzt (App im Simulator, Seite im Browser, Dienst per Aufruf); Beleg ins Issue.
7. **Gegenprüfung bei echtem Risiko.** Frischer Teilagent `implementation-validator` vor dem Ausliefern.
8. **Abschlusskommentar am Issue (Anweisung, kein Gate, #1740).** Zwei feste Zeilen:
   - `Rot vorher:` Testname und Fehlerzeile vom alten Stand, oder Verweis auf den eigenen `test:`-Schritt vor dem Code (Test und Code nicht im selben Schritt).
   - `Benutzt:` eingebettetes helles Bild über die feste Commit-Adresse (`https://github.com/<owner>/<repo>/blob/<sha>/<pfad>?raw=true`), bei Hintergrunddiensten der echte Lauf mit Uhrzeit und Zone; nie nur ein Ordnerpfad.
9. **Ausliefern..** PR mit `Closes #<N>` über `python3 scripts/ship.py --merge` (wartet auf CI, führt zusammen); Release abwarten, Issue schließen, eigene Reste wegräumen.

## Grenzen

Höchstens 4–5 Dateien und ±250 Zeilen App-Code je Änderung; darüber aufteilen. Mehrere Issues: je Issue eine eigene Sitzung. Fragen nur zum Produkt, nie zur Umsetzung.
