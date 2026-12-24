# Mini-Spec: nur-eigenes-projekt-1104 (Issue #1104)

Der Start-Hinweis der neuen Herdr-App (`core/hooks/herdr_env.py`, `start_hinweis()`, Zweig `hc`)
bekommt eine Anweisung „nur das eigene Projekt“. Keine Sperre, keine Bash-Prüfung: der
alte Zuschnitt (Sperre, Zweig `worktree-issue-1104`) entfällt nach PO-Vorgabe
„Anweisung statt Sperre“ (#1156, #1250). Leitlinie „Flow vor Abwehr“: Leitplanke gegen
Versehen, keine Abwehr gegen Umgehung.

## Scope

- In: eine zusätzliche Zeile im `hc`-Zweig von `start_hinweis()`; Anheben der Zeichengrenze
  von 600 auf 800 (Test-Pins in `tests/test_umgebung_banner_1115.py`,
  `tests/test_space_close_nur_mit_id_1254.py`, `tests/test_alte_befehle_entfernt_1387.py`);
  neuer Test; `docs/bedienung.md` (Absatz bei #1254); Notiz `changes/1104-nur-eigenes-projekt.md`.
- Out: jede Sperre vor Bash, Änderung am Zweig „gewöhnliches Terminal“, Änderung anderer Hooks.

## Was ändert sich

- **Neue Zeile im `hc`-Zweig:** „Nur das eigene Projekt: Sitzungen anderer Projekte weder
  auflisten noch lesen oder anschreiben, außer der PO nennt sie.“ samt gefiltertem Befehl
  `hc ls --json | jq -r --arg p "<Repo-Ordner>" '.terminals[] | select((.cwd + "/") | contains($p + "/")) | "\(.address) \(.status)"'`.
- **Repo-Ordner:** aus `CLAUDE_PROJECT_DIR`, sonst aus dem Arbeitsordner (`cwd`); der Teil
  ab `/.claude/worktrees/` wird abgeschnitten, damit Worktree-Sitzungen den Haupt-Ordner
  des Repos nennen. Fehlt beides, entfällt der Befehl, die Regel bleibt als Text.
- **Zeichengrenze 600 → 800:** Der Worst Case mit 128 Zeichen langer Terminal-ID liegt schon
  bei 593 Zeichen; die neue Zeile (rund 200 Zeichen) passt nicht mehr hinein. 800 lässt
  Platz, bleibt aber ein kurzer Hinweis (er steht in jeder Sitzung im Kontext).

## Acceptance Criteria

- **AC-1:** Im `hc`-Zweig nennt `start_hinweis()` die Regel „nur das eigene Projekt“ und den Befehl `hc ls --json` mit `jq`-Filter auf den Repo-Ordner.
- **AC-2:** Ist `CLAUDE_PROJECT_DIR` ein Worktree-Pfad (`<Repo>/.claude/worktrees/<name>`), steht im Befehl der Haupt-Ordner `<Repo>` ohne den Teil ab `/.claude/worktrees/`; ohne `CLAUDE_PROJECT_DIR` dient der Arbeitsordner.
- **AC-3:** Der Hinweis nennt die Ausnahme „außer der PO nennt die andere Sitzung“ und enthält keine Sperre (keine Änderung an Gates oder `bash_gate.py`).
- **AC-4:** Die Länge von `start_hinweis()` bleibt in allen Zweigen, auch im Worst Case mit 128-stelliger Terminal-ID und langem Projektpfad, höchstens 800 Zeichen; die drei Tests pinnen die neue Grenze.
- **AC-5:** `docs/bedienung.md` beschreibt die Anweisung im Absatz bei #1254; `changes/1104-nur-eigenes-projekt.md` liegt bei.

## Test Plan

- Neuer Test `tests/test_nur_eigenes_projekt_1104.py`: AC-1 bis AC-4 (Worktree-Pfad, ohne Env, Worst Case 128er-ID mit langem Pfad ≤ 800).
- Bestehende Pins (1115, 1254, 1387) auf 800 angehoben; Lauf der drei Dateien plus Banner-Tests.

## Definition of Done

- Neue und angepasste Tests grün, Notizdatei und `docs/bedienung.md` angepasst, kein Gate und keine Bash-Sperre geändert.
