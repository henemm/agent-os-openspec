# Adversary Dialog — fix-1069-hauptordner-nachziehen
Spec: docs/specs/fix-1069-hauptordner-nachziehen.md
Datum: 2026-12-17 08:53

## Checkliste
- [x] **Input:** Eine Sitzung in einem Worktree führt `git push` auf den Standardzweig, `gh pr merge` oder `ship.py --merge` aus; der Hauptordner steht sauber auf dem Standardzweig und liegt hinter origin. Oder der PO tippt `session_singleton_guard.py sync-main` im Worktree.
- [x] **Output:** Der Hauptordner steht auf dem Stand von origin; es ist keine Meldung nötig. Kann nicht nachgezogen werden, bleibt der Hauptordner unverändert und Claude bekommt einen Hinweis mit Grund.
- [x] **Side effects:** Fetch und `git merge --ff-only` im Hauptordner (schreibend, nur Fast-Forward, nie bei offenen Änderungen). Kein Reset, kein Checkout, kein Stash, kein Rebase.
- [x] **AC-1:** Given ein echter Worktree, der Hauptordner steht sauber auf dem Standardzweig und liegt 1 Commit hinter origin / When `post_bash` die Meldung eines erfolgreichen `git push origin main` aus dem Worktree erhält (Ziel `-> main` in stderr) / Then steht der Hauptordner auf dem Stand von origin, der Exit-Code ist 0 und es gibt keinen Hinweis
- [x] **AC-2:** Given dieselbe Lage, der Push lief mit `-q` ohne Zielausgabe / When `post_bash` läuft / Then belegt der Refspec im Befehl das Ziel und der Hauptordner wird nachgezogen
- [x] **AC-3:** Given dieselbe Lage / When `post_bash` ein Ereignis zu `gh pr merge` meldet, sowohl als PostToolUse als auch als PostToolUseFailure mit dem Fehlerfeld `error` / Then steht der Hauptordner auf dem Stand von origin, Exit 0
- [x] **AC-4:** Given `gh pr merge` wurde ausgeführt, aber nichts übernommen (Hauptordner nicht zurückliegend) / When `post_bash` läuft / Then bleibt der Hauptordner unverändert, es gibt keinen Hinweis, Exit 0
- [x] **AC-5:** Given ein Hintergrundlauf von `scripts/ship.py --merge` mit erfolgreichem Merge (gestubbtes `gh`, echtes Git) / When `ship.py` endet / Then steht der Hauptordner auf dem Stand von origin, der Nachzug lief vor `start_plugin_refresh` und der Exit-Code von `ship.py` ist unverändert 0
- [x] **AC-6:** Given ungespeicherte Änderungen an einer versionierten Datei im Hauptordner / When ein Auslöser (`post_bash` nach `git push`) nachziehen will / Then bleibt der Hauptordner unverändert, Claude bekommt einen Hinweis mit Grund in Alltagssprache, Exit 0
- [x] **AC-7:** Given im Hauptordner läuft ein Merge oder Rebase (Marker `MERGE_HEAD`, `rebase-merge`, `rebase-apply`, je ein Fall) / When ein Auslöser nachziehen will / Then bleibt der Hauptordner unverändert, Hinweis mit Grund, Exit 0
- [x] **AC-8:** Given der Hauptordner hat eigene Commits, die origin nicht kennt / When ein Auslöser nachziehen will / Then bleibt der Hauptordner unverändert, Hinweis mit Grund, Exit 0
- [x] **AC-9:** Given der Hauptordner steht auf einem anderen Zweig als dem Standardzweig, auch detached (je ein Fall) / When ein Auslöser aus dem Worktree nachziehen will / Then bleibt der Hauptordner unverändert, Hinweis mit Grund, Exit 0
- [x] **AC-10:** Given ein Push aus dem Worktree auf einen Arbeitszweig (nicht Standardzweig) / When `post_bash` läuft / Then gibt es weder Nachziehen noch Hinweis noch Fetch, Exit 0
- [x] **AC-11:** Given kein Netz (Fetch scheitert) / When `post_bash` nach `git push` auf den Standardzweig und `ship.py` nach dem Merge nachziehen wollen / Then bleibt alles stumm und unverändert, Exit-Codes unverändert; derselbe Fall über `sync-main` endet mit Exit 1 und Meldung
- [x] **AC-12:** Given ein echter Worktree und ein sauberer, zurückliegender Hauptordner / When `session_singleton_guard.py sync-main` im Worktree läuft / Then wirkt es auf den zugehörigen Hauptordner, meldet "nachgezogen" und endet mit Exit 0 (aktuell und lokal voraus ebenfalls Exit 0); der Test `test_sync_aborts_in_worktree` in `tests/test_sync_main_169.py` ist entsprechend umgekehrt
- [x] **AC-13:** Given eine Sitzung im Hauptordner / When der Guard andere Bash-Befehle auf den Hauptordner prüft (freies `git pull`, `git -C <hauptordner> merge`, `sync-main` mit Zusatz-Argument) / Then bleiben sie gesperrt, nur der exakte `sync-main`-Aufruf wird durchgelassen
- [x] **AC-14:** Given `main_folder.auto_sync: false` in der Projekt-Config / When `post_bash` nach `git push` auf den Standardzweig läuft und `ship.py` nach dem Merge endet / Then wird nichts nachgezogen (kein Fetch, kein Unterprozess); `sync-main` von Hand zieht trotzdem nach; ohne den Schlüssel ist der Automatismus an
- [x] **AC-15:** Given zwei Worktrees ziehen gleichzeitig denselben Hauptordner nach (einer scheitert an `index.lock`) / When beide fertig sind / Then steht der Hauptordner auf dem Stand von origin, kein Prozess meldet einen Fehler an den Aufrufer, Exit 0
- [x] **AC-16:** Given ein Fehler im Nachziehen (Ausnahme im Kern, Timeout) / When `post_bash` und `ship.py` laufen / Then bleibt der Exit-Code von `post_bash` 0 und der von `ship.py` unverändert
- [x] **AC-17:** Given `framework.enabled: false` / When `post_bash` nach `git push` auf den Standardzweig läuft / Then zieht es trotzdem nach (die Worktree-Pflicht gilt weiter)
- [x] **AC-18:** Given Sitzungsstart im Hauptordner und in einem Worktree / When der Banner läuft / Then ist sein Verhalten wie vor der Änderung: im Hauptordner nachziehen oder Hinweis nach `session_banner.behind_check`, im Worktree still; `main_folder.auto_sync` hat darauf keinen Einfluss
- [x] **AC-19:** Given ein Befehl löst in `post_bash` sowohl den Hinweis zur Kontextgröße als auch den Hinweis zum nicht nachgezogenen Hauptordner aus / When der Hook endet / Then ist seine Ausgabe genau ein gültiges JSON-Objekt, dessen `additionalContext` beide Hinweise enthält

## Dialog

### Runde 1
**Adversary:** Zugehörige Tests gezielt ausgeführt (102 Testdateien mit Bezug: 2149 passed, 2 skipped; dazu 61 passed in den drei Kerntestdateien; Ausgabe in test-run-output.txt). Kein Gesamtlauf und kein Run-Stempel (Auftrag: nur gezielt). Geänderte Testhilfen geprüft: nur ein Dateiname-Parameter und Anhängen statt Überschreiben im Stub, keine Zusicherung verändert.
**Implementierer:** Keine Antwort (Kontext getrennt); Belege aus Code und Test, siehe Confirmations.

### Runde 2
**Adversary:** Versuche in Wegwerf-Repos gegen Befehlsvarianten, Sonderformen von Repos, Unterordner, losgelösten Stand und Parallelläufe (8 Läufe zu je 4 Prozessen: keine Fehlmeldung). Vier Befunde.
**Implementierer:** Keine Antwort (Kontext getrennt).

### Runde 3 (zweite Prüfrunde nach Fixes)
**Adversary:** Testauswahl erneut ausgeführt: 2157 passed, 2 skipped. Testdatei gegen HEAD: entfernt sind nur Zeilen in Testhilfen, keine Zusicherung. F001 nachgestellt (separate-git-dir und Submodul: sync-main im Hauptordner zieht nach, post_bash dort unberührt), F002 (alle gemeldeten Befehle ziehen nach), F003 (Unterordner zieht nach), F004 (Grund statt "bereits aktuell", post_bash stumm): alle behoben. Die private Nutzung von session_banner._default_branch in post_bash (core/hooks/post_bash.py:354) funktioniert und liegt im try; kein Befund. Neu: F005 (Regression aus dem F002-Fix), F006.
**Implementierer:** Keine Antwort (Kontext getrennt).

### Runde 4 (vom PO per "override" freigegeben, nur F005)
**Adversary:** Nur core/hooks/post_bash.py hat sich seit Runde 3 geändert (Blob-Vergleich). In Wegwerf-Repos ziehen nach: mehrzeilig, Backslash-Fortsetzung, VAR=1, timeout, time, env, voller Pfad, then, bash -c (mit Ausgabe), Commit-Text mit Zeilenumbrüchen vor dem Push, die Ketten aus F002. Kein Fehlauslösen bei "git push" nur in Commit-Text, echo, grep oder Push auf einen Arbeitszweig. Das frühere Muster _PUSH_RE ist als Rückfall erhalten. F005 behoben; ein Rest ohne praktische Folge ist F007. 513 Tests grün (alle Testdateien zu post_bash plus die drei Kerntestdateien).
**Implementierer:** Keine Antwort (Kontext getrennt).


## Findings

Behoben und nachgestellt (Runden 2 und 4): F001 (separate-git-dir und Submodul galten als Worktree), F002 (Refspec in Befehlsketten verloren), F003 (ship.py aus Unterordner), F004 ("bereits aktuell" bei altem losgelöstem Stand), F005 (mehrzeilige Befehle und Vorsatzbefehle lösten nicht aus). Offen sind nur die folgenden zwei Punkte der Stufe LOW.

Finding:
  ID: F006
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/session_banner.py:409
  Description: Bei verknüpften Worktrees eines --separate-git-dir-Klons oder eines Bare-Repos ist der erste Eintrag von `git worktree list` das Git-Verzeichnis. Nachziehen scheitert dort mit "Der Zustand des Hauptordners ist nicht lesbar"; post_bash gibt nach jedem Push auf main einen Hinweis aus. Nichts wird verändert. Entspricht dem Wortlaut der Spec ("erster Eintrag"), vorher brach sync-main im Worktree ohnehin ab.
  Spec requirement: Implementation Details, Standardzweig / Hauptordner
  Conflict: Störender Hinweis in einer seltenen Repo-Form.
  Remediation: Hauptordner ohne Arbeitsbaum (rev-parse --is-inside-work-tree nicht true) als "kein Hauptordner" behandeln, also stumm.

Finding:
  ID: F007
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/post_bash.py:295
  Description: Endet eine Zeile mit einem Kommentar (`git status # pruefen`) und folgt darunter `git push -q origin main`, verschluckt shlex den Zeilenumbruch mit dem Kommentar; der Push wird nicht erkannt. Nur bei -q; mit Ausgabe "-> main" zieht es nach. Praktische Folge gering, der nächste Auslöser oder Sitzungsstart holt nach.
  Spec requirement: AC-2
  Conflict: Sehr enge Befehlsform bleibt ohne Nachzug.
  Remediation: `lex.commenters = ""` setzen oder Kommentare vor dem Zerlegen zeilenweise entfernen.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/post_bash.py:338
  Evidence: Test test_git_push_to_default_branch_pulls_main_folder grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/post_bash.py:338
  Evidence: PR-Übernahme löst auch im Fehlerereignis aus; Test grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/hooks/post_bash.py:338
  Evidence: Hinweis nur bei nicht_nachgezogen und count > 0; Test grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: scripts/ship.py:643
  Evidence: Aufruf vor start_plugin_refresh; Test grün (Aufruf aus der Wurzel; Unterordner nachgestellt, zieht nach).
  Status: CONFIRMED
Confirmation:
  AC: AC-6
  Code reference: core/hooks/session_banner.py:472
  Evidence: status-Prüfung vor dem Merge; Test grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-7
  Code reference: core/hooks/session_banner.py:472
  Evidence: drei Marker; parametrisierter Test grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-8
  Code reference: core/hooks/session_banner.py:472
  Evidence: merge-base --is-ancestor; Test grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-10
  Code reference: core/hooks/post_bash.py:321
  Evidence: Ziel ungleich Standardzweig endet vor sync_folder; Test grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-11
  Code reference: core/hooks/session_banner.py:533
  Evidence: Fetch-Fehler ergibt nicht_messbar; Test grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-13
  Code reference: core/hooks/session_singleton_guard.py:259
  Evidence: Ausnahme unverändert; Test grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-14
  Code reference: core/hooks/config_loader.py:795
  Evidence: Vorgabe an, nur Literal false schaltet ab; Test grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-15
  Code reference: core/hooks/session_banner.py:499
  Evidence: Test grün; eigener Lastversuch mit 32 Prozessen ohne Fehlmeldung.
  Status: CONFIRMED
Confirmation:
  AC: AC-16
  Code reference: core/hooks/post_bash.py:338
  Evidence: try/except um den Auslöser, ship.py ebenso; Test grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-17
  Code reference: core/hooks/post_bash.py:338
  Evidence: Auslöser läuft vor framework_disabled; Test grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-18
  Code reference: core/hooks/session_banner.py:588
  Evidence: Banner schweigt im Worktree und bei losgelöstem Stand; Tests #185 grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-19
  Code reference: core/hooks/post_bash.py:372
  Evidence: ein JSON-Objekt mit verbundenem additionalContext; Test grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-9
  Code reference: core/hooks/session_banner.py:556
  Evidence: anderer Zweig oder losgelöst ergibt nicht_nachgezogen, auch ohne Rückstand des lokalen Standardzweigs; nachgestellt und Tests grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-12
  Code reference: core/hooks/session_singleton_guard.py:967
  Evidence: aus dem Worktree wirkt sync-main auf den Hauptordner, im separate-git-dir-Klon und Submodul wie früher; Tests grün.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/post_bash.py:295
  Evidence: Refspec belegt das Ziel bei -q auch in Ketten, mehrzeilig und mit Vorsatz; nachgestellt, Tests grün.
  Status: CONFIRMED


## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Alle 19 Kriterien belegt. Offen: F006, F007 (beide LOW).
Tests: 513 passed, 0 failed, 0 übersprungen (Runde 4, gezielt). Runde 3: 2157 passed, 2 übersprungen. Kein Gesamtlauf.

## Geprüfte Dateien

- sha256:d34ee9196930d662e57cc74de672a6a9d368e5474c0c777780f8584fedb784d4  core/hooks/config_loader.py
- sha256:2a7bcd82bd302e8db3652eed665c0a6955bcf0891115dcec4f753110c1c118fc  core/hooks/post_bash.py
- sha256:62f0c37f49845bdcfb68e426f7f530349c58d5914d5f17bb3c3726dfd7a6b6f8  core/hooks/session_banner.py
- sha256:0fec840d1427e6ec537cd181cc4efa237ed453583f1c8675ef1f83fba4a03dee  core/hooks/session_singleton_guard.py
- sha256:3cbf2fd264c41191034feec2b4b99f499b919bc382528d0608682b5aa54ea75c  scripts/ship.py

## Prüfbasis

- base: 6183353bad03c2267c9daef5b0f46bad1406ba0b
- blob:09a6aa18ef2e7c371d71bcf59d667b50cf305deb  core/hooks/config_loader.py
- blob:73647304db3806ec9d8bff0d511a50c0c66d2bec  core/hooks/post_bash.py
- blob:0e32627167beb8aba79175ab41b02f479340846e  core/hooks/session_banner.py
- blob:06a9d6562ef95a4d2c78fbe72eb3588160423cf0  core/hooks/session_singleton_guard.py
- blob:6202a7c16c6ad3e02af00193076799ef8887ea09  scripts/ship.py
- fp:ac2dd829ccecbccba426ece590cc8a1f5fecfac307cbd45baaa2f770f52fbc33  core/hooks/config_loader.py
- fp:b7e66a27e6128a5862a16a2fb101941f167310087aa51599fea42f3ee775017f  core/hooks/post_bash.py
- fp:83c32f47092861c3d7d9afe8c9e141880e6fbd6d010b7a45f15b1ecd26861cef  core/hooks/session_banner.py
- fp:bcc538daaf48d98ea655165c5f24cfe78e474c66ee9f2a9aabe1f623287dd293  core/hooks/session_singleton_guard.py
- fp:1d318d092a292ca4e8cc07f28ce24ce6ebf9443e44501431d84c1ae5ace59d14  scripts/ship.py
