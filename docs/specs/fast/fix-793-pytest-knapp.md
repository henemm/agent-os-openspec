# Mini-Spec: fix-793-pytest-knapp

Issue: #793 (Epic #734)

## Messung (Ausgangslage, 08.12.2026, alle Sitzungen dieses Rechners seit 24.11.2026)

Transcript-Auswertung (Bash-Ergebnisse von Aufrufen mit `pytest`, Haupt- und Subagenten-Sitzungen,
~3,5 Zeichen je Token):

- 1.187 pytest-Aufrufe, Ausgabe ~369.000 Tokens = **0,72 % der Neu-Tokens** (51,2 Mio.) und
  6,0 % aller Werkzeug-Ergebnisse. Wiederlesen im weiteren Verlauf (Cache-Lesen): ~0,84 %.
- Median je Ausgabe 466 Zeichen, 90 %-Wert 2.477, Maximum 20.677 Zeichen.
- 75 % der Ausgabezeichen stammen aus Aufrufen, die schon mit `| tail/grep/head` kürzen,
  aber mit zu großem Fenster oder ohne `-q`; `-v`-Läufe im Kontext machen nur ~2 % aus.
- `qa_gate.py --run` legt die Ausgabe schon in eine Datei und meldet nur das Urteil (~11.000 Tokens gesamt).
- Gesamtläufe der Suite: Median 2 je Sitzung, Ausreißer bis 27.

Folgerung: Der Hebel ist klein (unter 1 %). Gebaut wird deshalb nur die billige Vereinheitlichung
der Standardaufrufe; keine neue Mechanik, kein Gate.

## Was ändert sich

- Einheitlicher knapper Aufruf in Befehlstexten und Agenten-Briefs:
  `pytest -q --no-header -rfE --tb=short` (nur Fehlschläge und Zusammenfassung),
  lange Läufe in eine Datei, in den Kontext nur `tail -n 30` davon.
- `core/commands/40-tdd-red.md`: RED-Lauf mit knappen Optionen statt `-v`; in den Kontext nur das Ende der Datei.
- `core/commands/50-implement.md`: ein Satz: während der Arbeit nur betroffene Testdateien,
  die Gesamtsuite einmal je Phase über `qa_gate.py --run`.
- `core/agents/implementation-validator.md`, `core/agents/test-runner.md`: knapper Aufruf statt `-v`.
- `docs/arbeitsweise.md`: Venv-Aufruf mit knappen Optionen.
- `core/hooks/qa_gate.py`: Beispiel im Hinweis „Kein Testbefehl konfiguriert“ nennt den knappen Aufruf.
- `skills/` per `sync_skills.py` neu erzeugt; CHANGELOG und Version.

## Was darf sich nicht ändern

- `core/commands/60-validate.md` (gehört #795) bleibt unberührt.
- Verhalten von `qa_gate.py` (Ausführung, Urteil, Stempel) bleibt gleich; nur der Hinweistext ändert sich.
- Die Testausgabe-Erkennung (`_find_pytest_summary_line`) erkennt die Zusammenfassung von `-q --no-header` weiter.

## Nachmessung

Kommentar an #793: Messwerte oben als Ausgangslage, Wirkung nach einigen Issues mit demselben
Skript erneut (Erwartung: Anteil der Testausgaben sinkt von 0,72 % Richtung 0,4 %; Median je Issue
gegen 378.676 ändert sich dadurch kaum, das wird so benannt).

## Inline-Test

- [ ] Kein Befehlstext/Agenten-Brief in `core/` ruft `pytest ... -v` ohne Umleitung in eine Datei auf.
- [ ] `40-tdd-red.md`, `implementation-validator.md`, `test-runner.md` nennen `--no-header -rfE --tb=short`.
- [ ] `qa_gate`-Urteil auf einer echten `-q --no-header -rfE`-Ausgabe (grün und rot) bleibt richtig.
