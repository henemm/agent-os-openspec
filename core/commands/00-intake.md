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
8. **Zwei Zeilen** in PR-Text und Abschlusskommentar, bei Code Pflicht (sonst `entfällt, weil …`):
   - `Rot vorher:` Test und Fehlerzeile vom alten Stand.
   - `Benutzt:` helles Bild (`…/blob/<sha>/<pfad>?raw=true`) oder echter Lauf mit Zeit und Zone.
   - Vertagt („ausstehend“, „folgt“, …) zählt als fehlend, Sichtbares braucht ein Bild (#1771). Geht der gewünschte Weg nicht zu bauen oder belegen, erfährt das der PO **vor** dem Ersatz.
9. **Ausliefern.** PR mit `Closes #<N>` über `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/ship.py" --merge squash --body-file <Datei>`; Release abwarten, Issue schließen, Reste wegräumen.

## Grenzen

Höchstens 4–5 Dateien und ±250 Zeilen App-Code je Änderung; darüber aufteilen. Mehrere Issues: je Issue eine eigene Sitzung. Fragen nur zum Produkt, nie zur Umsetzung.
