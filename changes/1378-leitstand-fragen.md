bump: minor

### Changed — Fragen der Arbeitssitzungen gehen an den Leitstand (#1378)

- `herdr_needs_you.py` legt beim Warten die ganze letzte Antwort mit Ticketnummer und Thema in `~/.openspec/antworten/<Terminal>.json` ab (0600, Ordner 0700); neue Eingabe, Sitzungsende und Anhalten ohne Warten räumen sie weg. Die Statusmeldung bleibt ein Kurztext; die eigene „❗ Du:“-Zeile geht jetzt vor dem Standardsatz des Workflows.
- `leitstand_warten.py`: Die Wartemeldung nennt Rechner und Pfad der Antwortdatei. Das Projekt bestimmt der Wecker wie das Cockpit (Label `openspec.projekt`, sonst Haupt-Repo-Ordner, auch im Worktree); Sitzungen mit fremdem Projektlabel meldet er nicht.
- Cockpit: Läuft im Projekt ein Leitstand, erscheint die Karte einer wartenden Arbeitssitzung erst nach 15 Minuten (oder bei unbekanntem Wartebeginn) beim PO; `override`, „Test möglich“, Fragen des Leitstands und abgelegte Entscheidungen bleiben sofort sichtbar.
- `scripts/entscheidung.py ablegen` verlangt `--ticket` und das neue `--thema`; `--ohne-ticket` (#1297) wird mit Hinweis abgewiesen. Fehlermeldungen sagen, dass die Frage an den Leitstand zurückgeht.
- Leitstand-Anleitung: Antwortdatei ganz lesen, Technisches selbst entscheiden, nur Produktfragen an den PO, nie `AskUserQuestion` und kein nacktes `openspec.frage`-Label.
