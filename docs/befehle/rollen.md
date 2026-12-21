# Hintergrund zu /klaeren, /bauen, /pruefen (Rollen, #1158)

Begründungen und Sonderfälle zu `core/commands/klaeren.md`, `bauen.md` und `pruefen.md`. Spec: `docs/specs/feat-1158-rollen-uebergabe.md`.

## Ablauf

Eine Aufgabe läuft in eigenen Sitzungen je Rolle, jede startet mit einem Befehl:

| Rolle | Befehl | Phasen | Ergebnis |
|---|---|---|---|
| Klären | `/klaeren #42` | 1 bis 3 | freigegebene Anforderung |
| Bauen | `/bauen #42` | 4 bis 6 | rote Tests, dann grüne Lösung |
| Prüfen | `/pruefen #42` | 6b und 7 | unabhängiges Urteil mit Belegen |

Optional folgt `Auftraggeber <Terminal>`: Die Sitzung meldet dann ihr Ergebnis samt nächstem Rollenbefehl per `hc send` an dieses Terminal und schließt sich danach selbst (`hc kill`, im alten herdr `herdr pane close`). Ohne Auftraggeber bleibt sie offen und nennt den nächsten Befehl in der Schlusszeile.

Der Zusatz `Auftraggeber dirigent` (#1159) gilt, wenn der Dirigent (`dirigent_herdr.py`) die Rolle startet und anhand des Workflow-Stands selbst weiterschaltet:

- kein `hc send`: Beim Dirigenten zählt jede Zeile als getippt und setzt seine Fristen zurück;
- kein Selbstschließen: Der Dirigent beendet die ruhende Sitzung, sobald der Stand einen anderen Schritt verlangt;
- nicht selbst ausliefern und den Zug nach dem Ergebnis beenden;
- `/klaeren` ruft kein `auto-approve` auf; die Freigabe gibt der PO;
- `/pruefen` holt nach VERIFIED den Hauptstand ein, erhöht die Versionsnummer nach der Regel des Repos, committet und liefert nicht aus. Das Ausliefern startet der Dirigent ohne Sprachmodell (`ship.py --merge squash`).

`/klaeren` setzt beim vollen Prozess das Kennzeichen `ablauf=rollen` (`workflow.py set-field ablauf rollen`). Damit nennen nächster Schritt, Endzeile und Übergabe-Datei den Rollenbefehl statt der einzelnen Phasenbefehle, und keine Sitzung startet eine Folgesitzung (`handoff --same`, `model-switch --start`, Freigabe-Hook und `chain` starten nichts). Fehlt das Feld, gilt der heutige Ablauf unverändert.

Die Übergabe-Datei trägt den Stand zwischen den Rollen: Spec, Kontext, Briefing, betroffene Dateien, offene Punkte und den Abschnitt „Testen“ mit Testbefehl und Testumgebung (`set-field test_command`, `set-field test_env`, fehlend: „nicht angegeben“). Diese Felder sind reine Information; `qa_gate.py` führt weiterhin nur `qa_gate.test_command` aus der Konfiguration aus.

## Kurzer Weg

Ergibt die Einordnung in `/klaeren` Direkt oder Fast Track, wird `ablauf` nicht gesetzt und die Sitzung arbeitet wie heute weiter, ohne Rollen (der kurze Weg). Die Rollen lohnen sich nur beim vollen Prozess.

## Rückweg

Besteht die Prüfung nicht, setzt `/pruefen` zuerst `set-verdict BROKEN:<Grund> --source adversary`, notiert die Befunde (`note --offen`, `note --datei`) und stellt auf `phase6_implement`. Nächster Befehl ist `/bauen #42`. Die Bauen-Sitzung behebt genau diese Befunde, committet nicht und stellt wieder auf `phase6b_adversary`; danach `/pruefen #42`. Nach dem zweiten BROKEN folgt genau eine enge Nachprüfung der behobenen Befunde, an den PO geht nur ein Befund zu Produktumfang oder sichtbarem Verhalten; ab dem dritten entscheidet der Leitstand, ohne Leitstand der PO (#1081).

## Hintergründe

- **Kein Commit nach BROKEN:** Die Commit-Sperre in Phase 6 und 6b greift, sobald ein Urteil gesetzt ist; sie wird nicht umgebaut. Die Korrektur bleibt im Arbeitsordner, `/pruefen` prüft deshalb auch nicht committete und neue Dateien und committet nach VERIFIED.
- **Keine Versions-Erhöhung beim Bauen:** Versionsnummer und Hauptstand gehören zum Ausliefern; sonst erzwingt ein neuer Hauptstand eine zweite Nummer.
- **Keine `go`-Frage beim Bauen:** Entscheidung des PO vom 17.12.2026; die unabhängige Prüfung folgt in eigener Sitzung. Deshalb lässt `post_implementation_gate.py` bei `ablauf=rollen` ohne Sperre durch, und das Feld `ablauf` ist nach der Freigabe gesperrt (`set-field ablauf` wird abgelehnt).
- **Keine Folgestarts:** Die nächste Rolle startet die Auftraggeberin oder, mit `Auftraggeber dirigent`, der Dirigent (#1159). Meldungen an sie enthalten keine Freigabe-, Anhalte- oder Override-Wörter, weil sie dort als Nutzertext gelesen werden.
- **Herdr-Vorlagen verworfen:** Sie liegen je Rechner, kommen nicht mit dem Plugin-Update und fehlen im alten herdr und in Cloud-Sitzungen. Die Rollentexte sind deshalb Plugin-Befehle.
- **Nur vom PO oder der Auftraggeberin aufrufbar:** Die Skills tragen `disable-model-invocation: true`, eine Sitzung kann eine andere Rolle also nicht per Skill-Aufruf übernehmen. Ohne `--command-aliases` heißen die Befehle `/agent-os-openspec:klaeren` usw.
