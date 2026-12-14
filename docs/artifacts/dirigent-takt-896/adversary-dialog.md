# Adversary Dialog — dirigent-takt-896
Spec: docs/specs/fast/dirigent-takt-896.md
Datum: 2026-12-14 12:42

## Checkliste
- [x] **AC-1:** Given der Server-Cron / When alle 2 Minuten `henemm-infra/scripts/dirigent-takt.sh` läuft / Then aktualisiert es einen eigenen Checkout von agent-os-openspec auf `origin/main` und ruft daraus `dirigent.py run` genau einmal auf.
- [x] **AC-2:** Given `dirigent.py run` endet mit Exit 0 / When das Skript fertig ist / Then pingt es den BetterStack-Heartbeat (Readiness: erst nach der Arbeit, nur bei Erfolg).
- [x] **AC-3:** Given `dirigent.py run` endet mit Exit ungleich 0, der Checkout lässt sich nicht aktualisieren oder `herdr` fehlt / When das Skript endet / Then wird kein Heartbeat gesendet und die Ursache steht im Log.
- [x] **AC-4:** Given ein Lauf dauert länger als 2 Minuten / When der nächste Cron-Start kommt / Then läuft kein zweiter Dirigent parallel (Sperre; der übersprungene Lauf pingt nicht und ist kein Fehler im Log).
- [x] **AC-5:** Given `/dirigent <Repo> #<Epic>` in einer Sitzung / When der Befehl läuft / Then registriert er nur den Auftrag (`dirigent.py auftrag add`), zeigt den Stand (`auftrag list`, `dirigent.log`) und startet keine Schleife und keinen `warten`-Wecker.
- [x] **AC-6:** Given die globale Regel in `henemm-infra/claude-global/CLAUDE.md` / When ein Epic gesteuert werden soll / Then verweist sie auf den Dienst (`/dirigent` registriert) statt auf die Schleife in der Sitzung.
- [x] **AC-7:** Given das Ende des Auftrags / When die Dirigent-Sitzung `henemm-infra #690` noch läuft / Then ist ihr Auftrag im Dienst registriert und die Sitzung geschlossen; läuft keine solche Sitzung, ist das im Issue vermerkt.

## Dialog

### Runde 1
**Adversary:** Tests laufen lassen (DIRIGENT_TAKT_SCRIPT gesetzt, .venv des Hauptrepos): 8 passed. Skript mit Attrappen unter `env -i` (PATH nur Attrappen + /usr/bin:/bin, HOME gesetzt, kein Fehler durch set -u) geprueft. Angriffe:
- Heartbeat nur nach Arbeit/Exit 0: Reihenfolge im Code run (Z.93) -> Pruefung rc (Z.94) -> heartbeat (Z.95); Test prueft idx_ping > idx_run. Fehlschlag von dirigent.py (Exit 1/2), fetch, reset, clone, herdr fehlt: je `fehler` mit Logzeile, exit 1, kein curl. Heartbeat-URL leer: kein Ping, im Log, Exit 0 (stimmig). Curl-Fehler: kein Erfolgsvermerk, Logzeile.
- Fehlendes Checkout-Verzeichnis: Z.63 klont; Fehlschlag ruft fehler. Bei Lauf mit nicht klonbarer Quelle endet der Lauf mit Exit 1 ohne Ping (Z.64-65).
- Sperre normal: zweiter Lauf endet still (Exit 0, kein Ping, kein FEHLER) - Test belegt. SIGTERM entfernt die Sperre (EXIT-Trap, manuell geprueft). Verwaiste Sperre mit toter PID wird uebernommen (Test). Sperre ohne pid wird erst nach 60 min uebernommen.
- Secrets im Log: Skript loggt die URL nie selbst; curl stderr geht ins Log. Mit einer Attrappe, die die URL ausgibt, landet sie im Log (echtes curl -fsS nennt bei HTTP-Fehlern die URL nicht, bei Verbindungsfehlern nur den Host). Befund F003 (LOW).
- Cron-PATH: PATH wird um $HOME/.local/bin ergaenzt (Z.27), das passt zu allen anderen Skripten in henemm-infra (herdr unter ~/.local/bin). python3 und git liegen in /usr/bin. HERDR_BIN-Override wird nicht beachtet (nur Kosmetik).
- AC-5/AC-6: Befehlstext nennt auftrag add/list, dirigent.log, keine Schleife/Wecker, warten nur im Altweg; globale Regel Z.101 verweist auf den Dienst. AC-6 hat keinen Test, nur Textstelle (F004 LOW).
**Implementierer:** (nicht beteiligt; Implementierung gem. Commit 225944bb und infra 57279f3)

### Runde 2
**Adversary:** Gezielt Sperre gebrochen (scratchpad, Attrappen): 10 Durchgaenge mit 3 gleichzeitigen Starts auf verwaister Sperre: in 5/10 liefen zwei dirigent.py parallel (rm -rf + mkdir in sperre_holen Z.55-59 ist nicht atomar; Nachzuegler loescht die frische Sperre des Siegers). F001 (MEDIUM, weil dirigent_dienst._sperre per flock, dirigent_dienst.py:181, den zweiten Lauf abfaengt; ohne gleichzeitige Starts im 2-Minuten-Takt kaum erreichbar). Lebende fremde PID (z.B. PID-Wiederverwendung durch gleichen Nutzer) haelt die Sperre dauerhaft und lautlos (Z.47, kein Altersgrenze bei vorhandener pid, kein Timeout um python3 Z.93); ein haengender Lauf blockiert alle Folgetakte, der Heartbeat schlaegt dann an (gewollt). F002 (LOW). kill -0 auf PID eines anderen Nutzers (EPERM) wird als tot gewertet; bei Cron desselben Nutzers irrelevant. Gegenprobe zu Runde 1: Weder Exit-Code-Verschleierung (`|| rc=$?`, Z.93) noch set -u-Fehler gefunden; trap wird erst nach erfolgreicher Sperre gesetzt, uebersprungene Laeufe loeschen die fremde Sperre nicht.
**Implementierer:** (nicht beteiligt)

### Findings
Finding F001: Severity MEDIUM, edge_case, Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:55 - Uebernahme verwaister Sperre per rm -rf + mkdir ist nicht atomar. Spec AC-4. Konflikt: zwei Laeufe koennen parallel starten (5/10 im Versuch). Abmilderung durch flock in dirigent_dienst. Abhilfe: Uebernahme per atomarem mv der Sperre auf eindeutigen Namen, dann mkdir, oder flock auf Datei wo vorhanden.
Finding F002: Severity LOW, edge_case, Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:47 - PID-Wiederverwendung / haengender Lauf haelt die Sperre unbegrenzt, ohne Log. Abhilfe: timeout um python3 und Alterskontrolle (z.B. Prozessstartzeit).
Finding F003: Severity LOW, security, Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:78 - curl-stderr wird ungefiltert ins Log geschrieben; URL (enthaelt Token) koennte bei anderer curl-Version erscheinen. Abhilfe: curl -sS ohne URL im Fehlertext oder stderr filtern.
Finding F004: Severity LOW, anti_pattern, Code reference: /Users/hem/Developer/henemm-infra-wt-896/claude-global/CLAUDE.md:101 - AC-6 ohne automatischen Test.

### Confirmations
Confirmation: AC: AC-1, Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:67, Evidence: fetch + reset --hard origin/main, ein run (Z.93); Test test_erfolg_... Status: CONFIRMED
Confirmation: AC: AC-2, Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:95, Evidence: Ping nach Arbeit nur bei rc 0; Test Reihenfolge. Status: CONFIRMED
Confirmation: AC: AC-3, Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:34, Evidence: fehler loggt Ursache, exit 1, kein Ping; 3 Tests (run-Fehler, git, herdr). Status: CONFIRMED
Confirmation: AC: AC-4, Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:86, Evidence: zweiter Lauf still Exit 0 ohne Ping/FEHLER; Test + manuell (Einschraenkung F001). Status: CONFIRMED
Confirmation: AC: AC-5, Code reference: core/commands/dirigent.md:7, Evidence: auftrag add/list, dirigent.log, keine Schleife; 2 Tests. Status: CONFIRMED
Confirmation: AC: AC-6, Code reference: /Users/hem/Developer/henemm-infra-wt-896/claude-global/CLAUDE.md:101, Evidence: Regel verweist auf /dirigent-Registrierung und Server-Takt. Status: CONFIRMED
Confirmation: AC: AC-7, Code reference: tests/test_dirigent_takt_896.py:1, Evidence: nicht Teil dieser Pruefung (Server/Cron offen). Status: AMBIGUOUS (ausgenommen)
Confirmation: Code reference: core/commands/dirigent.md:1 und tests/test_dirigent_takt_896.py:120 gelesen und ausgefuehrt: 8 passed, 0 failed.

## Code-Referenzen
Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:55
Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:47
Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:78
Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:67
Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:95
Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:34
Code reference: /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh:86
Code reference: /Users/hem/Developer/henemm-infra-wt-896/claude-global/CLAUDE.md:101
Code reference: core/commands/dirigent.md:7
Code reference: tests/test_dirigent_takt_896.py:120

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Begruendung: AC-1..AC-6 belegt (8 Tests gruen, eigene Attrappen-Laeufe). Offen: F001 (MEDIUM, Sperr-Uebernahme nicht atomar, durch flock in dirigent_dienst abgefedert), F002-F004 LOW. Empfehlung: F001 vor Cron-Eintrag mit einfachem Fix schliessen; AC-7 steht aus.
Tests: 8 passed, 0 failed, 0 uebersprungen

## Geprüfte Dateien

- sha256:d562d9fce9a3b8cae559915c0e959820a9b1b79d19c07222f734d87a8d282318  /Users/hem/Developer/henemm-infra-wt-896/claude-global/CLAUDE.md
- sha256:e3c8c92c7151432cf2f6866f4b5752012028e1ab1d3106bc985a3030aec073da  /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh
- sha256:f15cad0ff223ae8aaa8f90776f6a9b3284034f8334ca8be4308ada6a0bae5dd2  core/commands/dirigent.md
- sha256:11f98b23646aed59da4d4760b125211c8e20b4c92e95d072dd877b4c509b356d  tests/test_dirigent_takt_896.py

## Prüfbasis

- base: 38d77fceafee53521585946d8e4161c1da704edd
- blob:dc2f26475ff82cda34f680d36f316166fb2894de  core/commands/dirigent.md
- blob:6b135d035be42c2521e045a4f58454862fee02fc  tests/test_dirigent_takt_896.py
- fp:d8f578c3c4b2b89cc003d52f39c17e782a631bcb2db13eec899da726ddf6b2f3  core/commands/dirigent.md
- fp:9dbc4eadfa6176c68a1f661f4cba0da251ae0405c9f1e9fa3de09f5f3837136d  tests/test_dirigent_takt_896.py

## Geprüfte Dateien

- sha256:d562d9fce9a3b8cae559915c0e959820a9b1b79d19c07222f734d87a8d282318  /Users/hem/Developer/henemm-infra-wt-896/claude-global/CLAUDE.md
- sha256:e3c8c92c7151432cf2f6866f4b5752012028e1ab1d3106bc985a3030aec073da  /Users/hem/Developer/henemm-infra-wt-896/scripts/dirigent-takt.sh
- sha256:f15cad0ff223ae8aaa8f90776f6a9b3284034f8334ca8be4308ada6a0bae5dd2  core/commands/dirigent.md
- sha256:11f98b23646aed59da4d4760b125211c8e20b4c92e95d072dd877b4c509b356d  tests/test_dirigent_takt_896.py

## Prüfbasis

- base: 38d77fceafee53521585946d8e4161c1da704edd
- blob:dc2f26475ff82cda34f680d36f316166fb2894de  core/commands/dirigent.md
- blob:6b135d035be42c2521e045a4f58454862fee02fc  tests/test_dirigent_takt_896.py
- fp:d8f578c3c4b2b89cc003d52f39c17e782a631bcb2db13eec899da726ddf6b2f3  core/commands/dirigent.md
- fp:9dbc4eadfa6176c68a1f661f4cba0da251ae0405c9f1e9fa3de09f5f3837136d  tests/test_dirigent_takt_896.py
