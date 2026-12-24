# Adversary Dialog — 1104-nur-eigenes-projekt
Spec: docs/specs/fast/nur-eigenes-projekt-1104.md
Datum: 2026-12-24 06:57

## Checkliste
- [x] **AC-1:** Im `hc`-Zweig nennt `start_hinweis()` die Regel „nur das eigene Projekt“ und den Befehl `hc ls --json` mit `jq`-Filter auf den Repo-Ordner.
- [x] **AC-2:** Ist `CLAUDE_PROJECT_DIR` ein Worktree-Pfad (`<Repo>/.claude/worktrees/<name>`), steht im Befehl der Haupt-Ordner `<Repo>` ohne den Teil ab `/.claude/worktrees/`; ohne `CLAUDE_PROJECT_DIR` dient der Arbeitsordner.
- [x] **AC-3:** Der Hinweis nennt die Ausnahme „außer der PO nennt die andere Sitzung“ und enthält keine Sperre (keine Änderung an Gates oder `bash_gate.py`).
- [x] **AC-4:** Die Länge von `start_hinweis()` bleibt in allen Zweigen, auch im Worst Case mit 128-stelliger Terminal-ID und langem Projektpfad, höchstens 800 Zeichen; die drei Tests pinnen die neue Grenze.
- [x] **AC-5:** `docs/bedienung.md` beschreibt die Anweisung im Absatz bei #1254; `changes/1104-nur-eigenes-projekt.md` liegt bei.

## Dialog

### Runde 1
**Adversary:** VERIFIED. AC-1..AC-5 bestätigt (Code reference: core/hooks/herdr_env.py:55-75); 42 Tests grün; Worst Case 128er-ID + 150/300er-Pfad = 798 ≤ 800; nur herdr_env.py unter core/ geändert. F001 LOW edge_case (herdr_env.py:68): Pfad mit `"`, `$`, Backtick bricht den Befehl. F002 LOW (herdr_env.py:67): Platzhalter `<Repo>` bei überlangem Pfad.
**Implementierer:** Keine Codeänderung. F001: reine Anweisung ohne Sperre, kein Fix (Flow vor Abwehr). F002: Platzhalter gewollt, ein gekürzter Pfad würde den contains-Filter verfälschen.

### Runde 2
**Adversary:** VERIFIED, keine neuen Befunde (Code reference: core/hooks/herdr_env.py:67). (a) Keine Exception bei leerem/Whitespace-CLAUDE_PROJECT_DIR, Pfad nur `/.claude/worktrees/x`, gelöschtem cwd (OSError abgefangen), Pfad `/`, 900-Zeichen-Pfad. (b) Leerer Repo-Ordner ergibt keinen Filter (545 Zeichen ohne Befehl), kein überbreites contains("/"). (c) Nicht-hc-Zweig unverändert. (d) F001 nur Fehlbedienung, keine Befehlsinjektion (kein shell=True/os.system, Aufruf nur in session_banner.py:851).
**Implementierer:** Keine Codeänderung seit Runde 1.

## Klarstellungen
- Zu langer Pfad: Befehl mit Platzhalter `<Repo>`; fehlt der Ordner ganz, entfällt der Befehl.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
VERDICT: VERIFIED

## Belege
Code reference: core/hooks/herdr_env.py:55
Code reference: core/hooks/herdr_env.py:67

## Geprüfte Dateien

- sha256:42959f7de626f0cb280d64004317212ba1a654d1b4e3da2ab76071fef346f98f  core/hooks/herdr_env.py

## Prüfbasis

- base: fba860e24781fd723d2b668e2d1d222195e7e7da
- blob:baaf631995890aa276875a243cf272503d6c4d8d  core/hooks/herdr_env.py
- fp:5689d6ee6e54764f47f73c1af5ea38a4a9851c78d0854d6a5f76763b76605c46  core/hooks/herdr_env.py
