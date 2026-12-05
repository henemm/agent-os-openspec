# Adversary Dialog — feat-746-plugin-aktuell
Spec: docs/specs/feat-746-plugin-aktuell.md
Datum: 2026-12-05 22:48

## Checkliste
- [x] **Input:** `installed_plugins.json`, Zustandsdatei, Ausgaben von `claude`, `herdr`, `ps`, `ssh`, Env `HERDR_PANE_ID`, `HERDR_BIN_PATH`, `OPENSPEC_PLUGIN_REFRESH`, Config-Abschnitt `plugin_refresh`
- [x] **Output:** keine Ausgabe auf stdout/stderr der Hooks außer dem Einmal-Hinweis; Exit immer 0
- [x] **Side effects:** Plugin-Updates, bereinigte `installed_plugins.json` (mit Sicherung), Zustandsdatei, genau der Befehl `/reload-plugins --force` in geeignete Panes, ssh-Kopie und losgelöster Start auf weiteren Rechnern
- [x] **AC-1 (Update je Installation):** Given Fake-HOME mit `installed_plugins.json` (mehrere Einträge, darunter zwei mit gleicher Projekt-Wurzel und gleichem Scope sowie ein user-Eintrag ohne Pfad) und existierenden Pfaden / When `plugin_refresh.py update` läuft / Then ruft Fake-`claude` einmal `plugin marketplace update <marketplace>` auf, danach `plugin update agent-os-openspec@<marketplace> --scope <s> --json` genau einmal je (Projekt-Wurzel, Scope) und einmal für `user`
- [x] **AC-2 (Aufräumen):** Given Einträge mit nicht mehr vorhandenem `projectPath` und `prune_stale` an / When `update` läuft / Then sind genau diese Einträge aus der Datei entfernt, eine Sicherungskopie existiert, Einträge mit existierenden Pfaden und der user-Eintrag bleiben unverändert
- [x] **AC-3 (Unverändert-seit-Lesen):** Given die Datei wird zwischen erstem Lesen und Schreiben von außen verändert (Fake-`claude` schreibt sie während des Updates) / When der Aufräumschritt schreiben will / Then schreibt er nicht, die fremde Änderung bleibt erhalten und es entsteht kein Fehler (Exit 0)
- [x] **AC-4 (Schalter prune_stale):** Given `plugin_refresh.prune_stale: false` / When `update` läuft / Then bleibt `installed_plugins.json` byte-identisch, es entsteht keine Sicherungskopie, die Updates laufen trotzdem
- [x] **AC-5 (Zustand, Zielversion, Ankunftszeit):** Given ein Update bringt Version N (Fake-`claude` meldet `newVersion`) / When `update` abgeschlossen ist / Then enthält `~/.claude/openspec/plugin_refresh.json` Zielversion N und die Ankunftszeit von N; bei erneutem Lauf mit gleicher Version bleibt die Ankunftszeit unverändert, bei höherer Version wird sie neu gesetzt
- [x] **AC-6 (Reload-Entscheidung):** Given Sitzungen mit Prozessstart vor Ankunft + 60 s, nach Ankunft + 60 s und mit nicht ermittelbarer Startzeit (ps liefert nichts) / When `reload` läuft / Then wird nur für die erste und die dritte Sitzung neu geladen (unbekannt = nötig), nicht für die zweite
- [x] **AC-7 (Nur einmal je Schlüssel):** Given eine Sitzung wurde erfolgreich neu geladen (Schlüssel `(pane, pid, N)` erledigt) / When `reload` erneut läuft / Then erhält sie keinen weiteren Befehl; bei neuem pid oder neuer Version N gilt sie wieder als offen
- [x] **AC-8 (Status):** Given Sitzungen mit `agent_status` working, blocked, idle, done und sonst gültiger leerer Eingabebox / When `reload` läuft / Then wird in working und blocked nie gesendet, in idle und done genau einmal
- [x] **AC-9 (Positivprüfung der Eingabebox):** Given sichtbare Schirme (a) leere Box, (b) Box mit getipptem, nicht gedimmtem Text, (c) Box mit nur gedimmtem Vorschlag, (d) Menü oder Rückfrage ohne `❯`-Box, (e) mehrzeilige Eingabe (mehr als eine Zeile zwischen den zwei Linien) / When `reload` läuft / Then wird nur für (a) und (c) gesendet; für (b), (d), (e) kein `pane run`, die Sitzung bleibt offen
- [x] **AC-10 (Eigene Pane nie):** Given die eigene Pane (`HERDR_PANE_ID`) ist idle mit leerer Box und ihr Schlüssel offen / When `reload` läuft / Then erhält sie keinen Aufruf von `pane run`, `pane read` oder `pane process-info`
- [x] **AC-11 (Erneute Prüfung vor dem Senden):** Given Fake-herdr meldet beim ersten Lesen idle und leere Box, beim zweiten Lesen direkt vor dem Senden working bzw. getippten Text / When `reload` läuft / Then wird nicht gesendet und der Schlüssel bleibt offen
- [x] **AC-12 (Exakt der Befehl):** Given eine geeignete Sitzung / When gesendet wird / Then lautet der einzige `pane run`-Text exakt `/reload-plugins --force`; in allen Aufrufprotokollen des Fake-herdr kommt kein anderer `pane run`- oder Tipptext vor
- [x] **AC-13 (Erfolgsprüfung):** Given Fake-`pane wait-output` meldet Treffer „Reloaded“ bzw. Zeitüberschreitung / When `reload` läuft / Then wird der Schlüssel nur bei Treffer erledigt; bei Zeitüberschreitung bleibt er offen und `pending` ist gesetzt
- [x] **AC-14 (Pending und Wiederholung):** Given eine offene, aber nicht sendbare Sitzung (z. B. working) im losgelösten `run` / When die Zeit fortschreitet (injizierbare Uhr/Schlafzeit) / Then wird alle 60 s erneut geprüft, sobald die Sitzung idle ist einmal gesendet, und nach `retry_minutes` beendet sich der Lauf mit gesetztem `pending`
- [x] **AC-15 (Weitere Maschinen per ssh):** Given Fake-herdr liefert `machine list --json` mit einer aktivierten und einer deaktivierten Maschine, Fake-`ssh` über überschreibbaren Binärpfad / When `run` läuft / Then kopiert es das Modul nach `~/.claude/openspec/plugin_refresh.py` der aktivierten Maschine, startet dort `run --local-only` losgelöst und berührt die deaktivierte nicht; mit `--local-only` erfolgt kein ssh-Aufruf und kein `machine list`
- [x] **AC-16 (Hook SessionStart gedrosselt):** Given `check_interval_minutes: 60` / When der SessionStart-Hook zweimal innerhalb 60 min läuft / Then startet nur der erste einen losgelösten `run` (Aufrufprotokoll), der zweite nicht; bei `check_interval_minutes: 0` nie; der Hook endet jeweils mit Exit 0, ohne auf den Subprozess zu warten
- [x] **AC-17 (Hook Stop):** Given `pending` gesetzt und letzter Lauf älter als 120 s bzw. jünger / When der Stop-Hook läuft / Then startet er im ersten Fall losgelöst `reload`, im zweiten und bei nicht gesetztem `pending` nichts
- [x] **AC-18 (Hook UserPromptSubmit):** Given geladene Version kleiner als installierte / When der Hook läuft / Then gibt er außerhalb von herdr (`HERDR_ENV` ungesetzt) genau einmal je Sitzung und Version einen Hinweis über `additionalContext` aus; in herdr, bei gleicher Version und beim zweiten Aufruf keine Ausgabe
- [x] **AC-19 (Hook fail-open):** Given beschädigte Zustandsdatei, fehlende `installed_plugins.json` oder ein Fehler beim Start des Subprozesses / When einer der Hooks läuft / Then Exit 0 und leere Ausgabe (außer AC-18); die Hooks sind in `hooks/hooks.json` für SessionStart, UserPromptSubmit und Stop mit `${CLAUDE_PLUGIN_ROOT}/core/hooks/plugin_refresh.py hook` registriert
- [x] **AC-20 (ship.py-Auslöser):** Given `scripts/ship.py` beendet einen Merge mit `MERGED=yes` in einem Repo mit `.claude-plugin/plugin.json` bzw. in einem Repo ohne diese Datei bzw. bei nicht erfolgtem Merge / When der Auslöser läuft (Start-Funktion mit Fake-Popen/Fake-Binary geprüft) / Then wird nur im ersten Fall `plugin_refresh.py run` gestartet: losgelöst, cwd = HOME, Streams DEVNULL, eigene Session; nie vor dem Merge
- [x] **AC-21 (Abschalten):** Given `plugin_refresh.enabled: false` bzw. Env `OPENSPEC_PLUGIN_REFRESH=0` (auch bei Config an) / When `update`, `reload`, `run` oder ein Hook läuft / Then erfolgt kein Aufruf von `claude`, `herdr`, `ssh`, keine Schreibung in Zustand und Installationsliste, Exit 0
- [x] **AC-22 (Fail-open ohne Binaries):** Given weder `claude` noch `herdr` auffindbar (PATH leer, `HERDR_BIN_PATH` ungesetzt) / When `run` und `reload` laufen / Then Exit 0, keine Ausnahme, kein Eintrag im Zustand, der als erfolgreich gilt; Projekte ohne herdr sind nicht betroffen (kein Breaking Change)
- [x] **AC-23 (Sperre gegen parallele Läufe):** Given ein laufender Lauf hält die Sperrdatei / When ein zweiter `run` oder `reload` startet / Then endet er sofort mit Exit 0 ohne Aufrufe von `claude` oder `herdr`; eine verwaiste Sperre (Prozess nicht mehr vorhanden) wird übernommen
- [x] **AC-24 (Keine Änderung an fremden Hooks):** Given der fertige Stand / When `core/hooks/herdr_bridge.py` und `core/hooks/workflow.py` gegen origin/main verglichen und `plugin_refresh.py` auf Importe geprüft wird / Then sind beide Dateien unverändert und `plugin_refresh.py` importiert nur Standardbibliothek
- [x] **AC-25 (Doku der Ausnahme):** Given `docs/architektur.md` / When der Abschnitt zu „herdr tippt nie“ gelesen wird / Then nennt er die Ausnahme (nur `/reload-plugins --force`, Leitplanken, Schalter) und das Restrisiko „Tippen in derselben Sekunde“; `config.yaml` und `PLUGIN_CONFIG_KEYS` enthalten den Abschnitt `plugin_refresh` mit Default an

## Dialog

### Runde 1
**Adversary:** Test-Suite selbst gestartet: 25 passed (docs/artifacts/feat-746-plugin-aktuell/adversary-test-run.txt). Angriff auf die Positivpruefung per reinen Funktionsaufrufen (adversary-attack.py, Fake-HOME, kein herdr/claude/ssh): getippter, farbiger Text in der Box wird als LEER erkannt, wenn die SGR-Sequenz Parameter 2 enthaelt (38;2;r;g;b, 38;5;2, 48;2;...). Das verletzt AC-9(b).
Weiter: Lock-Uebernahme bei leerer Sperrdatei (Halter hat noch keine PID geschrieben) gelingt (AC-23-Randfall). Config im Flow-Stil `plugin_refresh: {enabled: false}` wird nicht erkannt (adversary-attack2.py).
**Implementierer:** (entfaellt, Gegenpruefung ohne Rueckkanal)

### Runde 2
**Adversary:** Uebrige Punkte gegengelesen: ssh-Aufbau ohne Shell, Host mit fuehrendem "-" oder Leerzeichen abgelehnt, nur enabled is True; gesendet wird nur `/reload-plugins --force`; eigene Pane vor jedem herdr-Aufruf ausgeschlossen; Recheck vor Senden; Unveraendert-seit-Lesen per SHA-256, atomares os.replace; fail-open per BaseException-Fang und sys.exit(0). Keine weiteren Brueche. Hinweis F004: da `claude plugin update` installed_plugins.json selbst schreibt, greift das Aufraeumen nach einem echten Update praktisch nie (Spec-konform, nur Empfehlung).
**Implementierer:** (entfaellt)

### Runde 3 (zweite Gegenpruefung nach Fix, HEAD 9f1cda1)
**Adversary:** adversary-test-run-2.txt: 31 passed. adversary-attack.py/-attack2.py erneut: F001-Faelle (38;2, 38;5;2, 48;2, 22-Reset, Doppelpunkt) jetzt False, leere Box und gedimmter Vorschlag True. Neue Varianten (Fake-HOME, reine Funktionsaufrufe): `2;22m`+Text False, `22;2m`+Text True, `ESC[m`+Text False, Text vor erster Sequenz False, Nicht-SGR-CSI (`ESC[2K`) False, `ESC[K` allein False, fett/grau(90)/`2;38;5;2` False, Dim geerbt aus Vorzeile False (konservativ), NBSP nach Prompt True (leer, gewollt), `2;31m`+Text True (Terminal zeigt es tatsaechlich gedimmt). Sperre: leer+frisch False, leer+alt (3600 s) uebernommen, tote PID uebernommen, lebende PID False, Muellinhalt/negativ alt uebernommen, release raeumt auf. Config: Inline, off/no/nein/0/FALSE, Anfuehrungszeichen, Kommentar, unbekanntes Wort ergibt bei enabled/prune_stale aus; `plugin_refresh: false` und leerer Wert siehe unten. Parallel-Test (adversary-attack4, 10 Prozesse gleichzeitig auf tote Sperre, 15 Runden): in 4 Runden != 1 Gewinner (2x zwei Gewinner, 1x keiner) - F005.
**Implementierer:** (entfaellt)

## Findings

Finding:
  ID: F001
  Status: BEHOBEN in Runde 3 (_sgr_dim, plugin_refresh.py:545)
  Severity: HIGH
  Category: spec_violation
  Code reference: core/hooks/plugin_refresh.py:545
  Description: _prompt_line_empty wertet jeden SGR-Parameter "2" als gedimmt, auch als Teil von 38;2;r;g;b, 38;5;2, 48;2;... (Parameter werden nicht als Folge gelesen). Text nach so einer Farbsequenz gilt als gedimmt.
  Spec requirement: AC-9 — nur leere Box oder rein gedimmter Vorschlag; Box mit getipptem, nicht gedimmtem Text: kein pane run
  Conflict: Reproduktion adversary-attack.py: `❯ <ESC>[38;2;255;255;255mhello<ESC>[0m` ergibt input_box_empty = True (ebenso 38;5;2, 48;2). Ein Entwurf des Nutzers in farbiger Darstellung bekaeme `/reload-plugins --force` angehaengt und abgeschickt. Farbfolgen ohne "2" (38;5;82) werden korrekt erkannt, das Verhalten haengt also vom Zufall der Farbzahl ab.
  Remediation: SGR-Parameter sequentiell parsen (38/48/58 samt ;5;n bzw. ;2;r;g;b ueberspringen), Dim nur bei eigenstaendigem 2; bei 38/48 im Zweifel nicht senden.

Finding:
  ID: F002
  Status: TEILWEISE behoben: leere frische Sperre und Atomaritaet der PID behoben (plugin_refresh.py:239, 301); Rest siehe F005
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/plugin_refresh.py:301
  Description: acquire_lock liest nach FileExistsError die PID; eine frisch per O_EXCL angelegte, noch leere Sperre ergibt pid=0, gilt als verwaist, wird geloescht und uebernommen; auch zwischen zwei Uebernehmern gibt es ein Rennen.
  Spec requirement: AC-23 — zweiter Lauf endet sofort; nur eine verwaiste Sperre (Prozess nicht mehr vorhanden) wird uebernommen
  Conflict: Reproduktion: leere Sperrdatei anlegen, acquire_lock() ergibt True (adversary-attack-output.txt). Zwei parallele Laeufe koennten dieselbe Sitzung doppelt mit `/reload-plugins --force` bedienen (Fenster sehr klein).
  Remediation: leere Sperre nur bei mtime-Alter von mehreren Sekunden uebernehmen oder die PID atomar (Temp-Datei + link) anlegen.

Finding:
  ID: F003
  Status: BEHOBEN in Runde 3 (_apply_setting, plugin_refresh.py:124)
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/plugin_refresh.py:124
  Description: load_settings erkennt nur die Block-Schreibweise. `plugin_refresh: {enabled: false}` oder `enabled: nein` ergibt Default an. Ssh-gestartete Laeufe (cwd=~) lesen keine Projekt-Config.
  Spec requirement: AC-21 — enabled: false schaltet ab
  Conflict: Reproduktion adversary-attack2.py. Die Standardschreibweise der config.yaml und der Env-Abschalter funktionieren; nur Empfehlung.
  Remediation: Flow-Stil erkennen oder bei unlesbarem Wert abschalten.

Finding:
  ID: F004
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/plugin_refresh.py:411
  Description: prune_stale vergleicht gegen den Stand vor den Updates; da `claude plugin update` die Datei selbst aendert, schreibt das Aufraeumen nach einem echten Update nicht (AC-3-konform), erst im naechsten Lauf ohne Aenderung.
  Spec requirement: AC-2/AC-3
  Conflict: kein Bruch, Empfehlung.
  Remediation: Datei nach den Updates neu lesen, dann aufraeumen.

Finding:
  ID: F005
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/plugin_refresh.py:274
  Description: _remove_stale_lock schiebt die Sperre per rename beiseite und legt sie zurueck, wenn der inode abweicht. Im Fenster zwischen rename und Zurueck-link ist der Pfad frei: ein dritter Lauf legt dort seine Sperre an (_place_lock, Zeile 239) und der zurueckgelegte Link scheitert still; der urspruengliche neue Halter glaubt weiter, die Sperre zu halten.
  Spec requirement: AC-23 — zweiter Lauf endet sofort (hier: Uebernahme einer verwaisten Sperre durch mehrere gleichzeitige Laeufe)
  Conflict: Reproduktion: tote PID in die Sperrdatei, 10 Prozesse gleichzeitig acquire_lock(): in 4 von 15 Runden nicht genau ein Gewinner (zweimal zwei, einmal keiner). Folge: zwei Laeufe gleichzeitig, doppeltes `claude plugin update`/Reload; Fenster nur beim gleichzeitigen Start nach verwaister Sperre. Der AC-Wortlaut (lebender Halter, tote PID einzeln uebernommen) ist erfuellt.
  Remediation: Uebernahme ueber flock auf einer dauerhaften Datei, oder Sperre per os.replace/rename-auf-eindeutigen-Namen mit Pruefung nach dem Anlegen; bei Rest-Rennen ist es bewusst akzeptables Restrisiko zu dokumentieren.

## Bestaetigungen

Confirmation:
  AC: Input/Output/Side effects
  Code reference: core/hooks/plugin_refresh.py:775
  Evidence: main: Env-Abschalter, Exit 0; nur Einmal-Hinweis auf stdout (Zeile 764); tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/plugin_refresh.py:369
  Evidence: do_update: marketplace update je Marktplatz, plugin update je (root,scope) per seen-Menge; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/plugin_refresh.py:336
  Evidence: prune_stale: Backup + atomares replace, nur stale projectPath; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/plugin_refresh.py:353
  Evidence: Hash-Vergleich vor Schreiben; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/plugin_refresh.py:411
  Evidence: prune nur wenn prune_stale nicht false; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/plugin_refresh.py:418
  Evidence: arrived_at nur bei neuer Zielversion; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/plugin_refresh.py:584
  Evidence: started >= arrived+60 ueberspringt, unbekannt = noetig; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/plugin_refresh.py:581
  Evidence: done-Schluessel pane|pid|N; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/plugin_refresh.py:587
  Evidence: nur idle/done; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/plugin_refresh.py:577
  Evidence: pane == own vor allen Aufrufen uebersprungen; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/plugin_refresh.py:558
  Evidence: Re-Check Status+Schirm direkt vor Senden in reload_round; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/plugin_refresh.py:518
  Evidence: einziger pane run Text RELOAD_TEXT; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/plugin_refresh.py:517
  Evidence: wait-output Treffer noetig; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: core/hooks/plugin_refresh.py:611
  Evidence: reload_loop mit retry_minutes; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: core/hooks/plugin_refresh.py:646
  Evidence: ssh nur bei enabled is True, Host-Validierung, kein Shell-Aufbau mit Host; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: core/hooks/plugin_refresh.py:718
  Evidence: SessionStart gedrosselt, spawn losgeloest; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-17
  Code reference: core/hooks/plugin_refresh.py:732
  Evidence: Stop: pending und >120 s; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-18
  Code reference: core/hooks/plugin_refresh.py:743
  Evidence: UserPromptSubmit einmal je Sitzung+Version, nicht in herdr; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-19
  Code reference: core/hooks/plugin_refresh.py:771
  Evidence: fail-open, Registrierung in hooks/hooks.json; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-20
  Code reference: scripts/ship.py:292
  Evidence: start_plugin_refresh nur bei merged und plugin.json; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-21
  Code reference: core/hooks/plugin_refresh.py:775
  Evidence: Env vor Config; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-22
  Code reference: core/hooks/plugin_refresh.py:369
  Evidence: ohne claude return; ohne herdr kein Reload; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-23
  Code reference: core/hooks/plugin_refresh.py:301
  Evidence: lebender Halter False, tote PID und alte leere Sperre uebernommen; Rest-Rennen siehe F005; tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-24
  Code reference: core/hooks/plugin_refresh.py:1
  Evidence: nur Standardbibliothek; herdr_bridge/workflow unveraendert (git diff origin/main leer); tests/test_plugin_refresh_746.py gruen (25 passed)
  Status: CONFIRMED

Confirmation:
  AC: AC-25
  Code reference: core/hooks/config_loader.py:51
  Evidence: plugin_refresh in PLUGIN_CONFIG_KEYS und Default an (Zeile 660); docs/architektur.md:312 nennt Ausnahme und Schalter
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/plugin_refresh.py:563
  Evidence: (a)-(e) korrekt; farbiger Text, 22-Reset, Doppelpunkt-Folgen, Nicht-SGR-CSI, Text vor Sequenz alle False (Angriffslauf Runde 3), 31 Tests gruen
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
F001 BEHOBEN, F003 BEHOBEN, F002 behoben bis auf das Mehrfach-Uebernahme-Rennen (F005, MEDIUM, Restrisiko ausserhalb des AC-Wortlauts).
Tests: 31 passed, 0 failed, 0 übersprungen (adversary-test-run-2.txt)
Edge cases: Dim/SGR-, Sperren- und Config-Varianten geprueft, nur F005 offen
Regressions: None found
Checklist: 28/28 points proven
Code references: core/hooks/config_loader.py:51, core/hooks/plugin_refresh.py:301

## Geprüfte Dateien

- sha256:33ca3d9be882ccabc908acb00bf96671a6e78f5aa9dc73bcd156b5527a9348b4  core/hooks/config_loader.py
- sha256:1ba613342c789002616d07abd162f423b6daaba87633ac78cf5a99229ee1cb5f  core/hooks/plugin_refresh.py
- sha256:4b6a78916f5dfd0e355cae4aacade757cb21b12d6268fa9d99e5401bc0da0571  scripts/ship.py

## Prüfbasis

- base: ce279b2233bb159ea7c6e99e982215a79380582b
- blob:d44ef0d83e5343d21fc3cf2b5339ac5a65786a55  core/hooks/config_loader.py
- blob:882faf3c05b9ed902506a8d9a5cb25ee3480d67e  core/hooks/plugin_refresh.py
- blob:19b0af79c750a7aa3469cdb3cf73f1481a6de627  scripts/ship.py
- fp:016e418d19dee7e28a83991db91685ad36b5d62d78590df2f64519b373419f6c  core/hooks/config_loader.py
- fp:fac722e9c96f9641f3e0490a511f2c35a0e8ecf7457c725f61b09d14ea7cac11  core/hooks/plugin_refresh.py
- fp:78be17eeb9b7c2101c27e9d823a14d168d87108c8aac72ce901ff4e45333c88f  scripts/ship.py
