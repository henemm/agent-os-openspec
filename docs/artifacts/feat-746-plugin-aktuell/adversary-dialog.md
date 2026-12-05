# Adversary Dialog — feat-746-plugin-aktuell
Spec: docs/specs/feat-746-plugin-aktuell.md
Datum: 2026-12-05 22:35

## Checkliste
- [ ] **Input:** `installed_plugins.json`, Zustandsdatei, Ausgaben von `claude`, `herdr`, `ps`, `ssh`, Env `HERDR_PANE_ID`, `HERDR_BIN_PATH`, `OPENSPEC_PLUGIN_REFRESH`, Config-Abschnitt `plugin_refresh`
- [ ] **Output:** keine Ausgabe auf stdout/stderr der Hooks außer dem Einmal-Hinweis; Exit immer 0
- [ ] **Side effects:** Plugin-Updates, bereinigte `installed_plugins.json` (mit Sicherung), Zustandsdatei, genau der Befehl `/reload-plugins --force` in geeignete Panes, ssh-Kopie und losgelöster Start auf weiteren Rechnern
- [ ] **AC-1 (Update je Installation):** Given Fake-HOME mit `installed_plugins.json` (mehrere Einträge, darunter zwei mit gleicher Projekt-Wurzel und gleichem Scope sowie ein user-Eintrag ohne Pfad) und existierenden Pfaden / When `plugin_refresh.py update` läuft / Then ruft Fake-`claude` einmal `plugin marketplace update <marketplace>` auf, danach `plugin update agent-os-openspec@<marketplace> --scope <s> --json` genau einmal je (Projekt-Wurzel, Scope) und einmal für `user`
- [ ] **AC-2 (Aufräumen):** Given Einträge mit nicht mehr vorhandenem `projectPath` und `prune_stale` an / When `update` läuft / Then sind genau diese Einträge aus der Datei entfernt, eine Sicherungskopie existiert, Einträge mit existierenden Pfaden und der user-Eintrag bleiben unverändert
- [ ] **AC-3 (Unverändert-seit-Lesen):** Given die Datei wird zwischen erstem Lesen und Schreiben von außen verändert (Fake-`claude` schreibt sie während des Updates) / When der Aufräumschritt schreiben will / Then schreibt er nicht, die fremde Änderung bleibt erhalten und es entsteht kein Fehler (Exit 0)
- [ ] **AC-4 (Schalter prune_stale):** Given `plugin_refresh.prune_stale: false` / When `update` läuft / Then bleibt `installed_plugins.json` byte-identisch, es entsteht keine Sicherungskopie, die Updates laufen trotzdem
- [ ] **AC-5 (Zustand, Zielversion, Ankunftszeit):** Given ein Update bringt Version N (Fake-`claude` meldet `newVersion`) / When `update` abgeschlossen ist / Then enthält `~/.claude/openspec/plugin_refresh.json` Zielversion N und die Ankunftszeit von N; bei erneutem Lauf mit gleicher Version bleibt die Ankunftszeit unverändert, bei höherer Version wird sie neu gesetzt
- [ ] **AC-6 (Reload-Entscheidung):** Given Sitzungen mit Prozessstart vor Ankunft + 60 s, nach Ankunft + 60 s und mit nicht ermittelbarer Startzeit (ps liefert nichts) / When `reload` läuft / Then wird nur für die erste und die dritte Sitzung neu geladen (unbekannt = nötig), nicht für die zweite
- [ ] **AC-7 (Nur einmal je Schlüssel):** Given eine Sitzung wurde erfolgreich neu geladen (Schlüssel `(pane, pid, N)` erledigt) / When `reload` erneut läuft / Then erhält sie keinen weiteren Befehl; bei neuem pid oder neuer Version N gilt sie wieder als offen
- [ ] **AC-8 (Status):** Given Sitzungen mit `agent_status` working, blocked, idle, done und sonst gültiger leerer Eingabebox / When `reload` läuft / Then wird in working und blocked nie gesendet, in idle und done genau einmal
- [ ] **AC-9 (Positivprüfung der Eingabebox):** Given sichtbare Schirme (a) leere Box, (b) Box mit getipptem, nicht gedimmtem Text, (c) Box mit nur gedimmtem Vorschlag, (d) Menü oder Rückfrage ohne `❯`-Box, (e) mehrzeilige Eingabe (mehr als eine Zeile zwischen den zwei Linien) / When `reload` läuft / Then wird nur für (a) und (c) gesendet; für (b), (d), (e) kein `pane run`, die Sitzung bleibt offen
- [ ] **AC-10 (Eigene Pane nie):** Given die eigene Pane (`HERDR_PANE_ID`) ist idle mit leerer Box und ihr Schlüssel offen / When `reload` läuft / Then erhält sie keinen Aufruf von `pane run`, `pane read` oder `pane process-info`
- [ ] **AC-11 (Erneute Prüfung vor dem Senden):** Given Fake-herdr meldet beim ersten Lesen idle und leere Box, beim zweiten Lesen direkt vor dem Senden working bzw. getippten Text / When `reload` läuft / Then wird nicht gesendet und der Schlüssel bleibt offen
- [ ] **AC-12 (Exakt der Befehl):** Given eine geeignete Sitzung / When gesendet wird / Then lautet der einzige `pane run`-Text exakt `/reload-plugins --force`; in allen Aufrufprotokollen des Fake-herdr kommt kein anderer `pane run`- oder Tipptext vor
- [ ] **AC-13 (Erfolgsprüfung):** Given Fake-`pane wait-output` meldet Treffer „Reloaded“ bzw. Zeitüberschreitung / When `reload` läuft / Then wird der Schlüssel nur bei Treffer erledigt; bei Zeitüberschreitung bleibt er offen und `pending` ist gesetzt
- [ ] **AC-14 (Pending und Wiederholung):** Given eine offene, aber nicht sendbare Sitzung (z. B. working) im losgelösten `run` / When die Zeit fortschreitet (injizierbare Uhr/Schlafzeit) / Then wird alle 60 s erneut geprüft, sobald die Sitzung idle ist einmal gesendet, und nach `retry_minutes` beendet sich der Lauf mit gesetztem `pending`
- [ ] **AC-15 (Weitere Maschinen per ssh):** Given Fake-herdr liefert `machine list --json` mit einer aktivierten und einer deaktivierten Maschine, Fake-`ssh` über überschreibbaren Binärpfad / When `run` läuft / Then kopiert es das Modul nach `~/.claude/openspec/plugin_refresh.py` der aktivierten Maschine, startet dort `run --local-only` losgelöst und berührt die deaktivierte nicht; mit `--local-only` erfolgt kein ssh-Aufruf und kein `machine list`
- [ ] **AC-16 (Hook SessionStart gedrosselt):** Given `check_interval_minutes: 60` / When der SessionStart-Hook zweimal innerhalb 60 min läuft / Then startet nur der erste einen losgelösten `run` (Aufrufprotokoll), der zweite nicht; bei `check_interval_minutes: 0` nie; der Hook endet jeweils mit Exit 0, ohne auf den Subprozess zu warten
- [ ] **AC-17 (Hook Stop):** Given `pending` gesetzt und letzter Lauf älter als 120 s bzw. jünger / When der Stop-Hook läuft / Then startet er im ersten Fall losgelöst `reload`, im zweiten und bei nicht gesetztem `pending` nichts
- [ ] **AC-18 (Hook UserPromptSubmit):** Given geladene Version kleiner als installierte / When der Hook läuft / Then gibt er außerhalb von herdr (`HERDR_ENV` ungesetzt) genau einmal je Sitzung und Version einen Hinweis über `additionalContext` aus; in herdr, bei gleicher Version und beim zweiten Aufruf keine Ausgabe
- [ ] **AC-19 (Hook fail-open):** Given beschädigte Zustandsdatei, fehlende `installed_plugins.json` oder ein Fehler beim Start des Subprozesses / When einer der Hooks läuft / Then Exit 0 und leere Ausgabe (außer AC-18); die Hooks sind in `hooks/hooks.json` für SessionStart, UserPromptSubmit und Stop mit `${CLAUDE_PLUGIN_ROOT}/core/hooks/plugin_refresh.py hook` registriert
- [ ] **AC-20 (ship.py-Auslöser):** Given `scripts/ship.py` beendet einen Merge mit `MERGED=yes` in einem Repo mit `.claude-plugin/plugin.json` bzw. in einem Repo ohne diese Datei bzw. bei nicht erfolgtem Merge / When der Auslöser läuft (Start-Funktion mit Fake-Popen/Fake-Binary geprüft) / Then wird nur im ersten Fall `plugin_refresh.py run` gestartet: losgelöst, cwd = HOME, Streams DEVNULL, eigene Session; nie vor dem Merge
- [ ] **AC-21 (Abschalten):** Given `plugin_refresh.enabled: false` bzw. Env `OPENSPEC_PLUGIN_REFRESH=0` (auch bei Config an) / When `update`, `reload`, `run` oder ein Hook läuft / Then erfolgt kein Aufruf von `claude`, `herdr`, `ssh`, keine Schreibung in Zustand und Installationsliste, Exit 0
- [ ] **AC-22 (Fail-open ohne Binaries):** Given weder `claude` noch `herdr` auffindbar (PATH leer, `HERDR_BIN_PATH` ungesetzt) / When `run` und `reload` laufen / Then Exit 0, keine Ausnahme, kein Eintrag im Zustand, der als erfolgreich gilt; Projekte ohne herdr sind nicht betroffen (kein Breaking Change)
- [ ] **AC-23 (Sperre gegen parallele Läufe):** Given ein laufender Lauf hält die Sperrdatei / When ein zweiter `run` oder `reload` startet / Then endet er sofort mit Exit 0 ohne Aufrufe von `claude` oder `herdr`; eine verwaiste Sperre (Prozess nicht mehr vorhanden) wird übernommen
- [ ] **AC-24 (Keine Änderung an fremden Hooks):** Given der fertige Stand / When `core/hooks/herdr_bridge.py` und `core/hooks/workflow.py` gegen origin/main verglichen und `plugin_refresh.py` auf Importe geprüft wird / Then sind beide Dateien unverändert und `plugin_refresh.py` importiert nur Standardbibliothek
- [ ] **AC-25 (Doku der Ausnahme):** Given `docs/architektur.md` / When der Abschnitt zu „herdr tippt nie“ gelesen wird / Then nennt er die Ausnahme (nur `/reload-plugins --force`, Leitplanken, Schalter) und das Restrisiko „Tippen in derselben Sekunde“; `config.yaml` und `PLUGIN_CONFIG_KEYS` enthalten den Abschnitt `plugin_refresh` mit Default an

## Dialog

### Runde 1
**Adversary:**
**Implementierer:**

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
