# Mini-Spec: Token-Report Messlücken und Härtungen (Issue #745)

Folgepunkte aus #738 (Epic #734). Betrifft nur das eigenständige Messwerkzeug
`scripts/token_report.py` (kein Hook, kein Gate) und dessen Tests.

## Was ändert sich

- **Punkt 1, Entscheidung (Tech Lead): Basiswert und Nachmessung nur aus Sitzungen dieses Rechners.**
  Cloud-Sitzungen legen ihre Protokolle nicht auf dem Server ab; es gibt keinen Weg, sie
  automatisch einzulesen. Vorher/Nachher bleibt vergleichbar, solange beide Messungen dieselbe
  Grundgesamtheit haben. Der Bericht sagt das in einer Hinweiszeile im Basiswert-Abschnitt
  („nur Sitzungen dieses Rechners; Cloud-Sitzungen fehlen“), die Docstring ebenso.
- **Punkt 2:** Bash-Kommandos mit fremdem Repo (`--repo X`, `--repo=X`, `-R X`) liefern weder
  Marken noch Rückfall-Treffer (`gh issue view 1042 -R andere/repo` zählt nicht).
- **Punkt 3:** `--baseline ²` (Ziffern außerhalb ASCII) endet mit Exit 2 und Meldung statt Traceback
  (`isascii() and isdigit()`).
- **Punkt 4:** Die Marken `start|switch <wort>-N` und `find N` greifen nur noch, wenn direkt davor
  `workflow.py` oder `$WF`/`${WF}` steht. `systemctl start nginx-2-foo` und `find 3` ergeben keine Marke.
  Die Marke `--issue N` bei `start|claim` bleibt unverändert.
- **Punkt 5:** `collect_issues` merkt sich je Issue die per Rückfall (`gh issue view`) zugeordneten
  Neu-Tokens (Feld `fallback`); der Bericht nennt unter „Je Issue“ eine Zeile
  „Davon per Rückfall (gh issue view) zugeordnet: X %“ (Anteil an allen Neu-Tokens).
- Version 4.43.1 → 4.43.2 (`.claude-plugin/plugin.json`, `CLAUDE.md`), CHANGELOG-Eintrag.

## Was darf sich nicht ändern

- Bestehende Tests in `tests/test_token_report.py` bleiben grün (alle Marken dort nutzen `$WF`/`workflow.py`).
- `collect()`, `collect_models()` und Rückgabeform von `collect_issues` (zusätzliches Feld ist abwärtskompatibel).
- Nur Standardbibliothek, kein Netz, keine Ausgabe von Befehlstexten.

## Manuelle Test-Schritte

1. `python3 scripts/token_report.py --baseline ²` → Exit 2, Meldung auf stderr.
2. `python3 scripts/token_report.py --md --since 2026-11-20` → Abschnitt „Je Issue“ mit Rückfall-Anteil.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] AC-2: `gh issue view 1042 -R x/y` und `--repo=x/y` ergeben weder Marke noch Rückfall; `$WF start fix-12 --issue 12 --repo x/y` ebenso keine Marke
- [ ] AC-3: `--baseline ²` → Exit 2, kein Traceback
- [ ] AC-4: `systemctl start nginx-2-foo`, `find 3 -name x` → keine Marke; `$WF start fix-12-x`, `python3 workflow.py find 12`, `${WF} switch fix-15-y` → Marke
- [ ] AC-5: Sitzung nur mit `gh issue view 7` → Bericht nennt Rückfall-Anteil > 0 %; Sitzung mit Marke → 0,0 %
- [ ] AC-1: Basiswert-Abschnitt enthält Hinweis auf Cloud-Sitzungen
