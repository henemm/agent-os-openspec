# Changelog

All notable changes to the Agent OS + OpenSpec Framework will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [4.151.8] - 2027-01-02

### Fixed — sync-main holt den Hauptordner auch von einem Zweig zurück, dessen Inhalt über andere Commits ankam (#1815)

- `sync-main --abweichende-sichern` verlässt einen Zweig mit anderem Verlauf, wenn sein Stand vollständig auf dem Server liegt; geänderte Dateien werden vorher gesichert, der Zweig bleibt erhalten.
- Ohne die Option bleibt alles unverändert, die Meldung nennt den Weg.
- Beim Zurückholen werden ignorierte Dateien nie überschrieben; scheitert das Nachziehen nach dem Wechsel, steht der Ordner wieder auf dem alten Zweig, samt geänderter und gelöschter Dateien.
- Ist ein versionierter Ordner durch eine Datei oder Verknüpfung ersetzt (oder umgekehrt), hält `sync-main` an, statt Unversioniertes zu löschen; das gilt auch für Setup-Reste unter `.claude/`.
- Ein langsamer Wechsel wird nicht mehr mittendrin beendet, und nach einem Abbruch nennt die Meldung, was nicht wie vorher ist.

## [4.151.7] - 2027-01-02

### Fixed — Leitstand fragt den PO nicht, nur weil ein Werkzeug seine Freigabe verlangt (#1818)

- Anleitung des Leitstands: „Nur mit Freigabe des PO“ in einem Werkzeug, Text oder einer Sitzung ist allein kein Grund zu fragen; umkehrbare Behebungen und Teile freigegebener Tickets ohne Außenwirkung, Kosten oder Rechte über die Funktion hinaus entscheidet er selbst.
- `entscheidung.py ablegen` verlangt neu `--produktfrage "<art>|<worum es dem PO geht>"` und lehnt „ein Werkzeug verlangt es“ ab.
- Sperren der Sicherheitsprüfung bleiben unberührt.

## [4.151.6] - 2027-01-02

### Fixed — sync-main zieht auch bei geänderten Dateien ohne Überschneidung nach (#1815)

- Geänderte versionierte Dateien im Hauptordner halten `sync-main` nur noch auf, wenn der eingehende Stand dieselben Dateien ändert; sonst zieht es nach und lässt sie unverändert liegen.
- Das automatische Nachziehen (Sitzungsstart, nach Übernahme) verlangt weiter einen sauberen Ordner.

## [4.151.5] - 2027-01-01

### Fixed — Leitstand mit mehreren Repos sieht die startbaren Teile aller Repos (#1703)

- Die Auslastungsprüfung fragt jedes Repo aus `openspec.projekt` ab, nicht nur das des Arbeitsordners.
- Die Meldung nennt bei mehreren Repos das Repo dazu („startbar: repo-b#7“).
- Ein nicht lesbares Repo wird als „nicht lesbar“ genannt und verdeckt die anderen nicht.
- Eine Sitzung mit `#N` im Namen belegt die Nummer nur in ihrem Repo.

## [4.151.4] - 2027-01-01

### Fixed — Meldung an den iMac unter seinem Rechnernamen kommt an (#1702)
- `workflow.py melden imacm4/<t>` schickt an den hc-Namen `imac/<t>`, statt mit `machine_unknown` zu scheitern.

## [4.151.3] - 2027-01-01

### Fixed — Auslieferung meldet Erfolg erst, wenn sie wirklich draußen ist (#1806)

- `ship.py --merge` meldet `RELEASE=yes` erst, wenn Versionsstand, Release und `plugin-dist` auf der neuen Version stehen, und verteilt die Plugin-Stände erst danach. Projekte ohne `plugin-dist` verhalten sich wie bisher.
- `release.yml` wiederholt das Anlegen des Releases bei einem GitHub-Fehler (bis zu vier Versuche). Jeder Lauf trägt ein fehlendes Release oder einen veralteten `plugin-dist` von selbst nach; ein erneuter Lauf ist gefahrlos.

## [4.151.2] - 2027-01-01

### Fixed — Neustart mit Versionswechsel zählt als Erfolg (#1760)
- `workflow.py neustarten` meldet keinen Fehler mehr, wenn Claude Code nach `/restart` statt „Session resumed“ einen Versionswechsel anzeigt („Successfully updated from …“ bzw. „… downgraded from …“).
- Anleitung und Leitstand nennen die Einschränkung: Ein neues Modell bekommen nur Sitzungen, die mit einem Kurznamen gestartet wurden.

## [4.151.1] - 2027-01-01

### Fixed — Arbeitskopien bleiben auf dem Server und nach Abstürzen nicht mehr liegen (#1734)

- Nach `close-self` hielt auf Linux die aufrufende Shell (dash) die Arbeitskopie selbst fest, sie blieb mit „laufendes Programm sh“ liegen. Das Aufräumen ersetzt die Shell jetzt.
- Die Sperre einer Claude-Sitzung, die nicht mehr läuft, hält eine Kopie nicht mehr fest. Alle übrigen Prüfungen (ausgeliefert, gesichert, unbenutzt, 6 Stunden Ruhe) gelten weiter.

## [4.151.0] - 2027-01-01

### Added — Arbeitskopien fertiger Sitzungen werden entfernt (#1734)

- Nach `close-self` und dem automatischen Schließen entfernt das Plugin die Arbeitskopie der Sitzung samt lokalem Zweig, höchstens stündlich auch verwaiste Kopien desselben Projekts.
- Eine Kopie bleibt, wenn ihr Stand nicht ausgeliefert ist, etwas Ungesichertes darin liegt, sie gesperrt ist oder benutzt wird, oder wenn der Server nicht erreichbar ist.
- Neu: `workflow.py aufraeumen [--dry-run]`; abschaltbar mit `worktree: aufraeumen: false`.
- `workflow.py aufraeumen` und `hc send <Terminal> '<Text>'` sind im Hauptordner erlaubt, damit eine Sitzung nach dem Entfernen ihrer Kopie noch melden kann.

## [4.150.13] - 2027-01-01

### Changed — Leitstand fragt den PO seltener (#1725, #1672, #1701)

- Vor jeder Frage an den PO prüft der Leitstand, ob übliche Praxis die Antwort gibt; dann entscheidet er selbst (#1725).
- Entwürfe legt er nur noch vor, wenn das Bedienkonzept dafür keine Regel hat (#1701).
- Tickets, die älter als vier Wochen sind, prüft er vor dem Start und schließt überholte mit Beleg (#1672).

## [4.150.12] - 2027-01-01

### Fixed — Suchausdruck ohne Schlüssel gilt nicht mehr als eingetragener Schlüssel (#1761)
- `grep -c '^RESEND_API_KEY=' datei.txt; grep -c '^ANDERE=' b.txt` wurde als „hardcoded API key“ abgelehnt, weil das schließende Anführungszeichen des Suchausdrucks als Beginn eines Werts galt. Folgt auf das Anführungszeichen ein Leerraum oder ein Trennzeichen mit weiterem Befehlstext, ist es kein Wert mehr. Dasselbe gilt für „hardcoded password“.
- Ein ausgeschriebener Wert in Anführungszeichen bleibt gesperrt, auch mit Leerzeichen im Wert und auch neben einem Suchausdruck.

## [4.150.11] - 2027-01-01

### Fixed — jq-Filter in Variable oder Filterdatei gilt nicht mehr als Schlüsseldatei (#1687)
- Ein Filter mit dem Feld `.key` in einer Variablen (`jq -r "$Q"`) oder einer eigenen `.jq`-Datei wurde zu Unrecht gesperrt, sobald im selben Befehl irgendwo `bash -c` stand. Wortweise geprüft wird jetzt nur noch, was ausgeführt werden kann; Argumente von Programmen wie jq, grep oder cat und Variablen, die nur dort ankommen, werden wie ohne `bash -c` geprüft.
- Eine Variable mit `cat server.key`, die an `bash -c`, `eval`, `ssh` oder eine zweite Variable geht, bleibt gesperrt, ebenso Schlüsseldateien als Argument.

## [4.150.10] - 2027-01-01

### Fixed — Umleitung in einer Befehlsersetzung endet an der Klammer (#1717)
- `G=$(ls -d x 2>/dev/null)/core/guard.py` wird nicht mehr als Schreiben auf eine fremde Datei gesperrt (auch mit Backticks). Echte Schreibziele dahinter (`$(…)>/etc/foo`, `| tee`) bleiben gesperrt, ebenso eine Ersetzung direkt hinter `>` oder `tee` (`> $(…)/foo`).

## [4.150.9] - 2027-01-01

### Fixed — jq-Feld `.key` gilt nicht mehr als Schlüsseldatei (#1687)
- Ein Befehl mit dem jq-Feld `.key` (auch `gh … --jq`) zusammen mit `bash -c`, `ssh` oder einem Skripttext wurde seit 4.150.8 zu Unrecht gesperrt. Felder im jq-Programm und Attribute wie `e.key` in Python und JavaScript zählen nicht mehr als Datei.
- Schlüsseldateien wie `server.key` oder `.key` bleiben gesperrt, auch als Argument von jq, in `bash -c`, Heredocs und Programmtext.

## [4.150.8] - 2027-01-01

### Fixed — Erwähnen einer Geheimnisdatei ist kein Zugriff (#1687)
- `bash_gate.py` und `secrets_guard.py` sperren einen Befehl nicht mehr, wenn er eine Geheimnisdatei nur nennt: Auftragstext (`herdr-app … --task`, `hc send`, `claude "…"`, `workflow.py melden`), `echo`/`printf`-Text, Suchmuster von `grep`/`rg`/`git grep`, Heredoc-Skripte, die die Datei nicht öffnen, und Attribute wie `self.env` im Programmtext.
- Echte Zugriffe bleiben gesperrt, auch über Variable, Schleife, `xargs`, `$(…)`, `ssh`, `bash -c` oder ein Skript, das die Datei öffnet. Im Zweifel gilt eine Erwähnung als Zugriff. Neu erkannt: `cat server.pem; ls`.
- Die Prüfung liegt jetzt einmal in `core/hooks/secret_refs.py` statt doppelt in beiden Hooks.

## [4.150.7] - 2027-01-01

### Fixed — `override` gilt auch bei abgeschalteter Steuerung (#1762)
- In Projekten mit `framework.enabled: false` (oder `OPENSPEC_FRAMEWORK=off`) wertet `phase_listener.py` die Eingabe `override` jetzt aus. Bisher liefen die Schutzsperren dort weiter und nannten `override` als Ausweg, die Eingabe blieb aber wirkungslos.
- Unverändert: automatische Meldungen und Nachrichten anderer Sitzungen lösen nie eine Ausnahme aus, der Stop-Lock bleibt bei abgeschalteter Steuerung aus.

## [4.150.6] - 2027-01-01

### Tests — Leitstand leert trotz Hintergrundbefehlen, nie mitten im Zug (#1705)

- Ursache behoben mit #1723: Ein zu Ende gegangener Zug mit laufendem Hintergrundbefehl
  (`working`, „1 shell still running“) zählt als ruhend.
- Neuer Test: Ein Leitstand, dessen Zug noch arbeitet, wird beim Leeren nie unterbrochen.

## [4.150.5] - 2027-01-01

### Fixed — Fertige Sitzung schließt sich auch im Hauptordner (#1726)

- `workflow.py close-self` und `workflow.py melden` sind trotz Worktree-Pflicht im Hauptordner erlaubt; bisher sperrte `session_singleton_guard.py` beide, und fertige Sitzungen blieben offen stehen.
- Die erlaubten Verwaltungsbefehle gehen dort auch mit `~` im Pfad, mit `2>&1 | tail -N` am Ende, mit Sonderzeichen im Text in Anführungszeichen und mit einer anderen installierten Fassung des Plugins.
- Scheitert ein solcher Befehl nur an seiner Form (etwa `(sleep 15; …) &`), nennt die Sperre den funktionierenden Befehl.

## [4.150.4] - 2027-01-01

### Fixed — Sitzung hängt nicht mehr, wenn ihre Arbeitskopie schon gelöscht ist (#1749)

- `EnterWorktree` mit dem Pfad einer gelöschten Arbeitskopie löst in Claude Code die Rückfrage „permission-root relocation … outside .claude/worktrees/“ aus und scheitert danach ohnehin. Das traf Sitzungen, die ihr Ticket fertig hatten, den Ordner entfernten und sich dann leerten: Der gesicherte Stand nannte den Ordner noch. `session_singleton_guard.py` beendet den Aufruf jetzt sofort mit dem Hinweis, am Issue zu prüfen, ob noch etwas offen ist, und sonst `name` statt `path` zu nehmen. Vorhandene Arbeitskopien bleiben ohne Rückfrage betretbar.

## [4.150.3] - 2027-01-01

### Fixed — Sitzungen bleiben beim Kontext-Leeren nicht mehr hängen (#1723)

- Ein Hintergrundbefehl, der nie endet (Beobachter, Server), hielt das Leeren für immer auf und
  nichts stieß die Sitzung wieder an. Jetzt wartet sie höchstens 30 Minuten ab dem ersten Zugende
  (`OPENSPEC_KONTEXT_HINTERGRUND_FRIST` in Sekunden, `0` = altes Verhalten), leert dann und nennt
  die laufenden Befehle im Fortsetzungsauftrag. Eingabe oder neues Zugende heben das Warten auf.
- Läuft beim Warten noch ein Zug (Zwischenmeldung, fertiger Befehl), wird der Stand neu gesichert;
  ein `/clear` von Hand beendet das Warten.
- Das Neuladen des Plugins tippt nicht mehr in ein Terminal, in dem gerade der Kontext geleert wird.
- Eine ruhende Sitzung mit laufendem Hintergrundbefehl meldet `hc` als `working` („1 shell still
  running“); das Leeren erkennt sie jetzt als ruhend, auch beim Leitstand.

## [4.150.2] - 2027-01-01

### Fixed — Cockpit wird auch über SSH neu eingerichtet (#1792)
- Startet die Plugin-Aktualisierung über SSH, finden die Einrichter von Cockpit und Leitstand-Vorlage jetzt `herdr-app`; bisher fehlte `~/.local/bin` im `PATH`, und das Cockpit blieb auf altem Stand.
- Scheitert das Einrichten, steht der Grund im Protokoll.

## [4.150.1] - 2027-01-01

### Fixed — Neue Plugin-Fassung erreicht alle Hauptordner und Rechner (#1775)
- Die Plugin-Aktualisierung erneuert je Projekt zuerst den Hauptordner; bisher traf sie nur den ersten Eintrag desselben Repos, oft eine Arbeitskopie, und der Hauptordner blieb alt.
- Scheitert der Abruf, folgt ein zweiter Versuch über den anderen Weg zu GitHub (SSH bzw. HTTPS). Danach wird am eingetragenen Stand nachgeprüft; zurückgebliebene Ordner stehen mit Grund als „nicht aktualisiert“ im Protokoll.
- Verteilt wird auch von Rechnern, auf denen `hc machine ls` leer ist (iMac, Server): an die bekannten SSH-Ziele.

## [4.150.0] - 2027-01-01

### Added — Bilder bleiben an der Frage unter „Für dich“ (#1784)

- Bilder, die eine Sitzung vor einer Frage an dich zeigt, stehen als Kacheln an der Karte „Frage an dich“, auch nach `/clear`, von anderen Rechnern und wenn die ursprüngliche Datei gelöscht ist. Ein Klick öffnet sie groß, dort blättern die Pfeiltasten durch alle Bilder der Karte.
- Einen Tag nach dem Abhaken werden die Kopien weggeräumt (`~/.openspec/fuer-dich/bilder/`).

## [4.149.0] - 2027-01-01

### Added — Leitstand wird geweckt, wenn sein Ziel steht, und benachrichtigt den PO (#1763)

- Bleibt eine Frage an den PO 5 Minuten unbeantwortet (`OPENSPEC_LEITSTAND_PUSH`), wird der Leitstand zu genau einer `PushNotification` aufgefordert, nach drei Stunden höchstens zu einer zweiten. Über alle Fragen liegen mindestens 30 Minuten dazwischen, ohne Eingabe des PO kommen höchstens vier in 24 Stunden.
- Ruht der Leitstand bei offenem Ziel, ohne Frage und ohne arbeitende Sitzung, heißt die Weckmeldung „Ziel steht: was blockiert?“, danach in wachsendem Abstand (30 Minuten, 1 Stunde, 2 Stunden, dann alle 4 Stunden).
- `OPENSPEC_LEITSTAND_PO=0` schaltet beides ab.

### Fixed — „Plätze frei“ ohne startbares Teil (#1763)

- Die Auslastungsprüfung las die startbaren Teile mit `gh issue list --json parent`; gh 2.46 kennt das Feld nicht, deshalb weckte sie alle 30 Minuten. Sie liest jetzt über `gh api`; ist auch das nicht lesbar, meldet sie es einmal.

## [4.148.0] - 2027-01-01

### Added — Offenes zieht zur Nachfolgerin um (#1781)

- „Für dich“: Übergibt eine Sitzung an eine Nachfolgerin auf demselben Rechner, ziehen offene Fragen und Antworten in deren Liste um, sobald die alte Sitzung geschlossen ist. Auf der Karte steht „Aus der vorigen Sitzung“. Abgehaktes bleibt zurück, nichts steht doppelt.
- Der Startauftrag der Nachfolgerin hakt Übernommenes nicht ab.

## [4.147.1] - 2027-01-01

### Fixed — Meldung einer anderen Sitzung hakt keine Frage an dich mehr ab (#1786)

- „Für dich“: Meldungen anderer Sitzungen, die ohne Absenderangabe ankommen (per SSH statt `workflow.py melden` geschickt), haken offene Fragen nicht mehr ab und zählen nicht als deine Frage. Erkannt werden sie an der Terminal-Kennung am Anfang („Von imac/t1ab:“, „#120 (t1ab)“).
- Beginnt eine Eingabe ohne Frage mit einer Ticketnummer, ist die Herkunft unklar: Die offene Frage bleibt stehen, bis du sie abhakst.
- Der Hinweis beim Sitzungsstart nennt für andere Rechner `workflow.py melden`, das den Absender mitschickt.

## [4.147.0] - 2026-12-31

### Added — „Noch offen“ links unter der Sitzungsliste (#1780)

- In der Ansicht „Klassisch“ steht links unter der Sitzungsliste je Sitzung mit offenen
  Fragen oder Antworten eine Zeile mit deren Zahl, auch für Sitzungen auf anderen
  Rechnern. Ein Klick öffnet die Sitzung.
- Geschlossene Sitzungen bleiben unter „Geschlossen, noch offen“ mit ihrem letzten Namen
  stehen, bis alles abgehakt ist. Ein Klick zeigt ihr Offenes rechts, „Zurück“ kehrt zur
  laufenden Sitzung zurück. Ist nichts offen, fehlt der Block.

## [4.146.0] - 2026-12-31

### Added — „Für dich“: Fragen und Antworten bleiben stehen, bis du sie abhakst (#1779)

- Rechts in der Herdr-App steht über dem Ticket „Für dich“: Antworten auf deine Fragen und Fragen an dich,
  je Sitzung gesammelt, auch bei Sitzungen auf anderen Rechnern. Offene Fragen stehen oben.
- Die Liste übersteht `/clear`, `/reload-plugins` und `/restart`. Sie leert sich nur durch Abhaken;
  eine Frage hakt auch deine nächste Eingabe ohne Fragezeichen ab. Abgehaktes lässt sich zurückholen.
- Deine Frage erkennt sie am Fragezeichen; `#Q` am Anfang nimmt auch alles andere auf.

## [4.145.1] - 2026-12-31

### Added — Ablage „Für dich“ je Sitzung (#1779)

- Antworten auf Fragen des PO und Fragen an ihn werden je Terminal unter `~/.openspec/fuer-dich/` abgelegt
  und überstehen `/clear`, `/reload-plugins` und `/restart`. Die Anzeige dazu folgt als eigene Auslieferung.

## [4.145.0] - 2026-12-31

### Added — Klick auf den Dateinamen öffnet das Bild groß (#1693)

- Ein Klick auf den Dateinamen neben einem Bild in einer Sitzung öffnet die große Ansicht im ganzen Fenster
  der Herdr-App, wie die Lupe darunter. Antwortet sie nicht, zeigt wie bisher der Finder die Datei.
- Abschalten mit `OPENSPEC_BILD_KLICK=0`; Befehle, die Claude selbst ausführt, sind nicht betroffen.

## [4.144.1] - 2026-12-31

### Fixed — Bilder in Sitzungen lassen sich groß öffnen (#1693)
- Unter jedem gelesenen oder geschickten Bild steht jetzt „🔍 Groß ansehen“ (bei mehreren „🔍 Groß ansehen (2 Bilder)“). Ein Klick öffnet das Bild über das ganze Fenster der Herdr-App, auch wenn die Sitzung auf einem anderen Rechner läuft. Nötig sind das Layout „Leitstand“ und ein erneutes `herdr_app_bild.py einrichten` und `herdr_app_cockpit.py einrichten`.
- Die Bildansicht (⇧⌘I) findet jetzt auch Bilder, die Claude per `SendUserFile` geschickt hat, samt relativer Pfade. Bisher zählten nur mit `Read` geöffnete Bilder, sonst hieß es „Keine Bilder in dieser Sitzung“.
- Der Secrets-Schutz hält Aufrufe eines Mods, die eine Umgebungsvariable lesen, nicht mehr für einen Dateizugriff.

## [4.144.0] - 2026-12-31

### Added — Prüffenster für die Herdr-App mit echtem Klick und echter Taste (#1772)

- `python3 scripts/herdr_fenster.py starten <schritte.txt>` spielt die Linux-Fassung der Herdr-App auf einem GitHub-Rechner mit virtuellem Bildschirm durch, mit dem Stand der Arbeitskopie, und holt Bilder und Protokoll. Kein Fenster auf den Macs (#1514).
- Behoben, damit gefunden: Bilder groß ansehen (#1311, #1448, #1693) scheiterte in der App immer, weil der Mod `TextEncoder` nutzte, das es dort nicht gibt. Belegt unter Linux im Prüffenster, auf dem Mac noch offen (#1693).

## [4.143.0] - 2026-12-31

### Changed — Vertagte Belege halten die Auslieferung an (#1771)

- `Benutzt:` mit vertagtem Beleg („ausstehend“, „folgt“, „gesperrt“, „nicht geprüft“ …) zählt als fehlend.
- Bei Änderungen an der Oberfläche ist Bild oder Aufzeichnung Pflicht; eigene Muster über `abschluss_zeilen: {oberflaeche: [...]}`.
- Anleitung, `/00-intake` und Leitstand: Geht der gewünschte Weg nicht, erfährt das der PO vor dem Bau eines Ersatzes.

## [4.142.0] - 2026-12-31

### Added — Abschlusszeilen vor dem Zusammenführen (#1767)
- Ändert ein PR Programmcode, führen `ship.py` und `gh pr merge` ihn nur zusammen, wenn `Rot vorher:` und `Benutzt:` mit Inhalt im PR-Text stehen (`entfällt, weil …` zählt).
- Reine Doku-, Konfigurations- und Release-Änderungen sind ausgenommen. Abschalten je Projekt: `abschluss_zeilen: false`.

## [4.141.0] - 2026-12-31

### Changed — Sitzungen früher frisch (#1766)

- Kontext-Schnitt ab 60.000 statt 75.000 Token über dem Grundkontext; der Hinweis während der Arbeit kommt alle 20.000 statt 50.000 Token erneut. Zurück: `context_budget.growth_tokens: 75000`.
- Der Grundkontext kommt aus der ersten Antwort im Gesprächsprotokoll, nicht mehr aus der ersten (oft späten) Messung.
- `token_tag.py` zeigt je Tag den Anteil der Hauptsitzungen mit über 160.000 Token.

## [4.140.0] - 2026-12-31

### Added — Leitstand bleibt nicht stehen, weil ein Ja fehlt (#1763)

- Meldet ein Leitstand am Zugende nur Offenes, ohne Frage an den PO und ohne laufende Arbeit, hält der Stop-Hook ihn an: Ja schon da? Selbst entscheiden? Erst dann fragen. Nach einer Sperre der Sicherheitsprüfung gilt das auch, wenn andere Sitzungen arbeiten; die Sperre bleibt bestehen.
- Offene Fragen an den PO bleiben über `/clear` hinweg festgehalten; seine Antworten stehen danach wörtlich am Sitzungsanfang, damit nichts zweimal gefragt wird.
- Abschalten per Umgebungsvariable `OPENSPEC_LEITSTAND_PO=0`.

## [4.139.0] - 2026-12-29

### Added — Ruhende Sitzungen per /restart neu starten (#1757)

- `workflow.py neustarten <rechner>/<terminal>` tippt `/restart` in eine ruhende Sitzung mit leerer Eingabezeile, damit sie neue Claude-Code-Version, Modell und Plugin lädt; das Gespräch bleibt erhalten. Arbeitende Sitzungen und Text in der Eingabe lehnt der Befehl mit Grund ab.
- Ist Remote Control verbunden (Claude Code verweigert dann `/restart`), trennt der Befehl sie über `/remote-control`; nach dem Neustart verbindet sie sich von selbst wieder.
- Leitstand-Anweisung: wann der Leitstand ruhende Sitzungen neu startet.

## [4.138.15] - 2026-12-29

### Changed — Rückbau 4: Doku und Tests ohne Phasen-Ablauf (#1713)
- `docs/architektur.md` neu auf den Stand ohne Phasen, Spec-Briefing, Prüf-Agent und TDD-Artefakte; `docs/WORKFLOW_GUIDE.md` (nur Phasen-Leitfaden) entfernt.
- `hook_utils.workflow_issue_number` (ohne Aufrufer) samt seiner Tests entfernt.

## [4.138.14] - 2026-12-29

### Removed — Letzte Reste des Phasen-Zustands in den Hooks (#1712, Teil 4k)

- `core/hooks/handoff_file.py` entfernt: hatte keinen Aufrufer mehr (löschte nur alte Übergabedateien des früheren Phasen-Ablaufs).
- Kontext-Hinweis (`hook_utils.context_cut_note`) nennt keine Spec, keinen Phasenwechsel, keinen Workflow-State und keine Übergabe-Datei mehr.
- Kommentar in `bash_gate` ohne `.claude/workflows`; Architektur-Doku nachgezogen.

## [4.138.13] - 2026-12-29

### Removed — Leitstand ohne Freigabe-Beleg aus alten Zustandsdateien (#1712, Teil 4j)

- `leitstand_warten.freigegeben()` entfernt: las PO-Freigaben (`approvals`) aus `.claude/workflows/*.json` der Projekte (#1379 AC-8); diese Dateien schreibt seit Teil 4f niemand mehr.
- `_thema_pruefen` merkt sich nur noch das Projekt der gebundenen Sitzung; Ticketabgleich (#1489) und Projektfilter (#1502) bleiben.
- Tests zum Freigabe-Beleg entfernt, neuer Test belegt: eine liegengebliebene PO-Freigabe erledigt kein Thema mehr.

## [4.138.12] - 2026-12-29

### Removed — Umzugsskript für den alten Phasen-Zustand (#1712, Teil 4i)

- `core/hooks/migrate_state.py` entfernt (keine Aufrufer mehr); `setup.py` nennt keine Workflow-Befehle und keine Migration mehr, Doku nachgezogen.

## [4.138.11] - 2026-12-29

### Changed — Hooks ohne Auflösung des aktiven Workflows (#1712, Teil 4h)

- `hook_utils` ohne `resolve_active_workflow`, `get_active_workflow_name` und die Zeiger-/Besitzerin-Logik (`.claude/active_workflows/`).
- Override-Token gilt immer global (`__global__`); `bash_gate` prüft nur noch `has_valid_token()`.
- `post_bash` ohne Testlauf-Erkennung (`last_test_run`).

## [4.138.10] - 2026-12-29

### Changed — Sitzungsregister und Übergabe-Brücke ohne Workflow-State (#1712, Teil 4g)

- `session_singleton_guard`: Registereinträge tragen nur noch `worktree`, `branch` und ein per `claim` gesetztes `issue`; `workflow`, `phase` und `issue_claim_workflow` werden nicht mehr gesetzt und verschwinden aus Alteinträgen beim nächsten Schreiben.
- `herdr_bridge._hc_marker_for`: eine Übergabe belegen nur noch Startumgebung und Auftrag (`handoff.pane`), keine Workflow-States mehr.
- Tests der entfernten Workflow-Kopplung entfallen (u. a. `test_session_register_cwd_coupling_109.py`); neu `test_rueckbau_1712_teil4g.py`.

## [4.138.9] - 2026-12-29

### Changed — workflow.py liest keinen Workflow-State mehr (#1712, Teil 4f)

- `read_active_workflow_fast`, die Suche nach Workflow-Dateien für `base-ref` und die toten Helfer (`_score_stage`, `_worktree_root_if_any`, `_atomic_write`, `_read_workflow`) entfallen; `hook_utils.workflow_base_ref` ebenso.
- `workflow.py base-ref` meldet den Standardzweig von `origin` (`origin/HEAD`, sonst `origin/main`); ein Argument wird hingenommen und nicht mehr gebraucht.
- Das eigene Issue für `handoff` kommt aus dem Sitzungsregister, sonst aus der führenden Nummer im Namen der Arbeitskopie (`1712-rueckbau` → #1712).
- `autonomy.session_model.deep` wirkt nicht mehr (hing an Score und Phasenbefehl); es gilt nur `default`.

## [4.138.8] - 2026-12-29

### Removed — Folgeschritt aus dem Workflow-State entfernt (#1712, Teil 4e)
- `workflow.py`: die Kette „nächster Pflicht-Schritt“ (`next_step`, `expected_footer_command`, Ampel-, Briefing- und Eskalationsschritte) ist weg; die Phasen-Befehle, auf die sie zeigte, gibt es nicht mehr.
- `handoff --same`: der Weg über einen Workflow-State mit Folgebefehl entfällt. In der Herdr-App leert sich die Sitzung wie bisher selbst und setzt mit dem gesicherten Stand fort; ohne App `HANDOFF=none`, `NEXT=none`.
- `session_banner.behind_lines` (unbenutzt) entfernt; Tests der entfernten Teile gelöscht.

## [4.138.7] - 2026-12-29

### Changed — Rückbau Teil 4d: `ship-status`, `ship-sweep` und der Workflow-Abgleich in `ship.py` entfernt (#1712)

- `workflow.py`: Befehle `ship-status` und `ship-sweep` samt aller Hilfsfunktionen entfernt; der Sitzungsstart startet `ship-sweep` nicht mehr.
- `scripts/ship.py`: schreibt keinen Auslieferungsstand mehr und liest keinen Workflow-Stand. Basis ist `--base`, sonst der Default-Branch. Der Merge prüft den Schließ-Vermerk nur noch im PR-Text (`Closes #<N>` oder `Refs #<N>`).
- `hook_utils`: `auftrag_mark_done` entfernt. Zugehörige Tests entfernt.

## [4.138.6] - 2026-12-29

### Fixed — Selbstfortsetzung bleibt nicht mehr liegen (#1745)
- `workflow.py context` und der Stop-Hook entscheiden über dieselbe Funktion (`herdr_kontext.kontext_grund`).
- `handoff --same --start` ohne gesicherten Stand sichert ihn selbst (Ordner, Zweig, offene Änderungen) und setzt fort.
- Jede Entscheidung des Stop-Hooks schreibt eine Zeile ins `kontext.log`, auch „unter Schwelle, nichts zu tun“.

## [4.138.5] - 2026-12-29

### Changed — Bedienungsanleitung auf den Ablauf ohne Phasen umgestellt (#1713)
- `docs/bedienung.md`: Einstieg, Auto-Modus, Statuszeilen, „Heutiger Standard“ und Einstellungen beschreiben den Ablauf ohne Phasen, Tracks und Freigabewörter.
- Epics #1293 und #431 geschlossen (erledigt bzw. überholt), #1460 mit Stand kommentiert.
- Test `test_intake_regel_1215.py` entfernt (prüfte nur die abgeschaffte Regel „Fast Track / Voller Prozess“ in der Anleitung).

## [4.138.4] - 2026-12-29

### Changed — /00-intake gibt Abschlusszeilen „Rot vorher:“ und „Benutzt:“ vor (#1740)
- Abschlusskommentar am Issue trägt zwei feste Zeilen als Anweisung (kein Gate); `docs/arbeitsweise.md` ergänzt.

## [4.138.3] - 2026-12-29

### Fixed — ship.py führt ohne CI nicht mehr still zusammen (#1741)
- Repos ohne CI-Workflow (Zustand `none`): Merge nur, wenn der PR-Text eine Zeile `Tests lokal: <Befehl> -> <Ergebnis>` trägt; sonst Hinweis und `MERGED=no`.
- Repos mit CI bleiben unverändert.

## [4.138.2] - 2026-12-29

### Changed — Rückbau Teil 4c-2: alte Gate-Prüfungen aus hook_utils entfernt (#1712)

- `hook_utils`: 52 nicht mehr erreichbare Namen entfernt (AC-Auszug, Code-/Testdatei-Einordnung, Allowlist, Gate-Diagnose, beobachtbare Oberfläche, Gegenprüfung nach Risiko, verwaiste Aufträge).
- Zugehörige Tests entfernt.

## [4.138.1] - 2026-12-29

### Changed — Rückbau Teil 4c-1: Fernstart, Übergabedatei und Leitstand-Freigabe entfernt (#1712)

- `herdr_bridge`: toter Fernstart (`start_session_remote`), `prompt_pane`, `pane_lesen`, `close_pane_workspace` und `_pp_*`-Hilfen entfernt.
- `handoff_file`: schreibt keine Übergabedateien mehr, räumt nur noch alte weg.
- `leitstand_freigabe`: Spec-Freigabe durch den Leitstand entfernt, nur die `hc`-/SSH-Hilfen für `melden.py` bleiben.

## [4.138.0] - 2026-12-29

### Changed — Rückbau Teil 4b-3: Workflow-Anzeige und Endzustand entfernt (#1712)

- `herdr_bridge`: Meldung des Workflow-Stands an die Herdr-App (`build_report`, `report_workflow`, Schrittnamen, Spur-, Warte- und Briefing-Angaben) entfernt; `clear` und `report_active` räumen nur noch die Labels.
- `workflow.py`: Endzustand (`end_state` samt Teilfunktionen), Wartevermerk, Aktivitätszeit, Titel-Cache, Deploy-Modus-Abfragen und Übergabe-Halt entfernt (53 Namen, rund 680 Zeilen), da kein Workflow-Zustand mehr entsteht.
- Tests für das entfernte Verhalten gelöscht.

## [4.137.0] - 2026-12-29

### Changed — Rückbau Teil 4b-2: Hooks lesen keinen Workflow-Zustand mehr (#1712)

- Seit Teil 4a entsteht kein neuer Workflow-Zustand mehr; die Hooks, die ihn noch lasen, sind davon befreit.
- `edit_verify`: Spec-Spur (#439) entfernt, prüft nur noch, ob die Änderung auf der Platte gelandet ist.
- `bash_gate`: Prüfungen auf laufenden bzw. übergebenen Workflow entfernt.
- `session_singleton_guard`: Aktivitätsvermerk am Workflow entfernt.
- `session_banner`: Übergabe-Kontext aus dem Workflow und Zurücksetzen der Statusnotiz entfernt.
- `herdr_selbst_schliessen`: Selbst-Schließen hängt nicht mehr an „Workflow fertig“, nur an geschlossenen Issues.
- `herdr_kontext`, `herdr_needs_you`: „Wartet auf dich“ und Fortsetzungsauftrag ohne Workflow-Angaben; Ticketnummer nur noch aus der Antwort.
- `herdr_bridge.report_active`: räumt beim Sitzungsstart nur die Labels, das Ticket bleibt.

## [4.136.0] - 2026-12-29

### Changed — Freigabewörter entfernt, phase_listener nur noch Not-Aus und override (#1712, Teil 4b-1)

- `phase_listener.py` reagiert nur noch auf `stop`/`weiter` (Not-Aus) und `override`; Freigabe (`approved` u. a.), GREEN-Signal, Statusvermerk, Leitstand-Freigabe und Freigabe-Übergabe entfallen.
- `workflow.py`: 51 nicht mehr erreichbare Funktionen des Phasen-Ablaufs entfernt (Statusvermerk, Spec-/Briefing-/ADR-Prüfung, Freigabe-Protokoll, Abgleich der Spec mit main).
- Einstellungen `workflow.approval_phrases` und `workflow.green_phrases` entfallen (stehen sie noch in einer Projekt-Konfiguration, werden sie ignoriert); `scripts/hook_report.py` entfernt.
- Anleitung: Abschnitt „Was du tippst“ ohne `approved`, Absatz „Der Leitstand gibt die Spec frei“ entfernt.

## [4.135.0] - 2026-12-29

### Removed — Rückbau Teil 4a: workflow.py auf Herdr-Befehle, Gate-Module entfernt (#1712)

- `workflow.py` behält nur noch die Befehle, die Herdr-Steuerung, Eintragen am Issue, Übergabe, Kontext und Auslieferung brauchen; Phasen-, Spec-, Briefing-, Freigabe-, Plan- und Zeitschätzungsbefehle sind entfernt.
- Gelöscht: `adversary_dialog.py`, `qa_gate.py`, `evidence_gate.py`, `nachweis.py`, `next_suggestion.py`.
- Prüfer- und Entwickler-Agent ohne Dialog-Artefakt und Stempel; Leitstand-Anweisung ohne Spec-Freigabe; `/70-deploy` ohne Phasen-Übergabe.
- Tests, die nur Entferntes prüften, sind entfernt; gemischte Testdateien behalten ihre Tests für weiter genutzten Code.
- Startaufträge der Übergabe nennen keine entfernten Befehle mehr: statt `queue add` eine Zeile mit den noch offenen Issues des Auftrags, statt `waiting --clear`/`resume` der Stand am Issue.

## [4.134.0] - 2026-12-29

### Added — Am Issue eintragen ohne Workflow (#1712)

- `workflow.py claim <N> [--uebernehmen]` trägt die Sitzung am Issue ein, ohne dass ein Workflow angelegt wird; bei fremdem gültigem Eintrag Abbruch mit Exit 1 und Hinweis auf `claim <N> --uebernehmen`, ohne Netz Warnung und Exit 0.
- `workflow.py claim status [<N>]` und `claim freigeben [<N>]` zeigen bzw. geben den eigenen Eintrag frei; ohne Nummer gilt die Issue-Nummer aus dem Sitzungsregister.
- Der eigene Stand liegt in `.claude/claims/<N>.json` (neu in `.gitignore` und den Laufzeit-Einträgen von `setup.py`). Die alten Formen `claim status <name>` und `claim nachholen` bleiben bis zum Rückbau von `workflow.py`.
- `scripts/ship.py --merge` ohne Workflow nimmt neben `Closes #<N>` auch `Refs #<N>` im PR-Text an (Teil-Auslieferung, das Issue bleibt offen).

## [4.133.0] - 2026-12-29

### Removed — Phasenbefehle und Phasen-Agenten, /00-intake schlank (#1711)
- Befehle 01, 10–60, 81–83, 90, 99 samt Skills und Dokuseiten entfernt; bleiben: `/00-intake`, `/70-deploy`, `/80-workflow`.
- Agenten po-briefer, spec-writer, spec-validator, feature-planner, bug-intake, bug-investigator, user-story-planner, analysis-challenger, fresh-eyes-inspector, docs-updater, external-validator, test-runner entfernt; bleiben developer-agent, implementation-validator, leitstand.
- `/00-intake` ohne Track und Freigabewörter: Ticket lesen, eintragen, Arbeitskopie, bauen, testen, benutzen, ausliefern.
- Migration: `setup.py --refresh-aliases` löscht die markierten Kurzbefehle der entfernten Befehle (`REMOVED_SKILLS`).

## [4.132.0] - 2026-12-29

### Removed — Phasenbefehle und Phasen-Agenten, /00-intake schlank (#1711)
- Befehle 01, 10–60, 81–83, 90, 99 samt Skills und Dokuseiten entfernt; bleiben: `/00-intake`, `/70-deploy`, `/80-workflow`.
- Agenten po-briefer, spec-writer, spec-validator, feature-planner, bug-intake, bug-investigator, user-story-planner, analysis-challenger, fresh-eyes-inspector, docs-updater, external-validator, test-runner entfernt; bleiben developer-agent, implementation-validator, leitstand.
- `/00-intake` ohne Track und Freigabewörter: Ticket lesen, eintragen, Arbeitskopie, bauen, testen, benutzen, ausliefern.
- Migration: `setup.py --refresh-aliases` löscht die markierten Kurzbefehle der entfernten Befehle (`REMOVED_SKILLS`).

## [4.131.0] - 2026-12-29

### Removed — Commit-, Merge- und CI-Sperren des Phasen-Ablaufs (#1712, Teil 2)

- `bash_gate.py` sperrt Commits nicht mehr nach Adversary-Verdict, Dialog-Nachweis, QA-Stempel oder Rebase-Stand, kein Merge-Riegel, keine Sperre für Freigabe-Marker, Workflow-State oder Simulator-Beleg mehr. Die Schutzprüfungen (Secrets, Zugangsdaten, Hauptordner, Gate-Config, Abhängigkeits-Ordner, Sitzungsregeln, Stop-Lock, Pflicht-Dateien) bleiben.
- CI-Prüfungen `spec-gate` und `adversary-gate` entfallen samt `scripts/ci_spec_gate.py`, `scripts/ci_adversary_gate.py` und ihren Vorlagen; `setup.py` installiert nur noch `.claude/scripts/ship.py`.
- `ship.py` committet keinen Adversary-Dialog und keinen „Spec-Gate: skip“-Vermerk mehr und setzt immer `Closes #<N>`.
- Migration: In Projekten bleiben vorhandene `.github/workflows/spec-gate.yml` und `adversary-gate.yml` stehen; zum Abschalten die beiden Dateien löschen (und die Pflicht-Prüfung `spec-gate` im Branch-Schutz austragen).

## [4.130.0] - 2026-12-29

### Removed — Eigenständige Ablauf-Gates entfernt, Teil 1 von #1712

- Entfernt: `edit_gate`, `tdd_enforcement`, `post_implementation_gate` (Edit/Write), `footer_gate` (Stop), `skill_gate` (Skill) und `agent_spawn_gate` (Agent|Task), samt Registrierung in `hooks/hooks.json` und den Cloud-Hooks. Schutzprüfungen (Secrets, CLAUDE.md, Worktree-Pflicht, Hauptordner) bleiben unverändert (Epic #1709).
- Migrationsweg: `setup.py <Projekt> --update` entfernt im Copy-Modus die Registrierung der entfernten Gates (`RETIRED_HOOKS`); eigene Hooks bleiben. Plugin-Modus ist mit dem Update automatisch konsistent; Cloud-Konsumenten bleiben auf ihren Release-Tag gepinnt, bis sie aktualisieren. Rücknahme: vorherige Plugin-Version installieren.
- `docs/bedienung.md`, `docs/architektur.md` und README angepasst; Tests der entfernten Gates gelöscht.

## [4.129.3] - 2026-12-28

### Fixed — secret_egress_guard erlaubt Umleitung nach ~/.claude/openspec-kontext (#1720)
- Schreiben per `>`/`>>` in den Ordner `~/.claude/openspec-kontext/` (gesicherter Stand vor `/clear`) wird nicht mehr blockiert; andere Ziele unter `~/.claude/` bleiben gesperrt.

## [4.129.2] - 2026-12-28

### Fixed — Ablauf-Schalter behält Kontext-Leeren und Leitstand (#1710)

- `framework: enabled: false` (bzw. `OPENSPEC_FRAMEWORK=off`) schaltet nur noch den Ablauf ab (Phasen, Spec-Pflicht, TDD-, Freigabe- und Footer-Gate, Stop-Lock, Sitzungs-Banner).
- Kontext-Sicherung und Selbst-Leeren, die Wartet-auf-dich-Meldung, das Selbstschließen und die Leitstand-Hooks laufen in solchen Projekten jetzt wie überall sonst.
- Der Leitstand verlangt in Projekten ohne Ablauf keine Freigabewörter (`approved`, `go`, `auto-approve`) mehr.

## [4.129.1] - 2026-12-28

### Changed — Gemeinsame Vorlage für Projekt-CLAUDE.md (#1714)
- Neue Vorlage `templates/projekt-claude-md.md`: Rollen (PO bestimmt Was und Warum, Claude entscheidet Wie), Qualitätsvorgaben und Ablauf je Ticket ohne Phasen und ohne Freigabewörter; der Rollen-Block steht in jedem Projekt wortgleich.
- Die CLAUDE.md dieses Repos folgt der Vorlage: Phasen, Adversary-Limit und Workflow-Zustand sind daraus entfernt, Projektfakten (Tests, Ausliefern, Hook-Regeln, generierte Dateien) bleiben. Tests, die Phasenregeln in der CLAUDE.md festhielten, prüfen sie nur noch in den Befehlen.

## [4.129.0] - 2026-12-28

### Added — Leitstand: zwischen Sitzungen zurück und vor (#1707)

- In „Klassisch“ führen die Knöpfe `<` und `>` neben dem Umschalter oder ⌘Ö und ⌘Ä zur vorher gezeigten Sitzung und wieder vor.
  Beim Darüberfahren steht dort das Ziel; geschlossene Sitzungen werden übersprungen.
- „Klassisch“ zeigt nur noch das Suchfeld der App, und der Hinweis „Ein Klick links führt zurück“ entfällt.
- Die rechte Leiste folgt immer der gezeigten Sitzung; ihre Pfeile und das gelbe Band „Älteres Ticket“ (#1310) entfallen.
- Damit die Tasten wirken, den Leitstand einmal neu einrichten (`herdr_app_cockpit.py einrichten`). Eigene Tastenbelegungen bleiben.

## [4.128.0] - 2026-12-28

### Added — Herdr-App: Bilder dieser Sitzung fenstergroß zeigen (#1693)

- Neues Kürzel ⇧⌘I (`cmd-shift-i`) und Eintrag „Bilder dieser Sitzung groß zeigen“ in der Befehlssuche: Die Ansicht füllt das ganze Fenster und zeigt alle Bilder, die Claude in der gewählten Sitzung gelesen hat, das neueste zuerst, mit Blättern und Zoom aus #1448. Die Bilder kommen aus dem Claude-Verlauf, so erscheinen sie auch, wenn Claude Code die Zeilen zu „+9 images“ zusammenfasst; ferne Sitzungen holen ihre Bilder über `hc exec`.
- Die Ctrl-/Cmd-Klick-Wege aus #1311/#1448 öffnen Bilder jetzt ebenfalls fenstergroß.
- `scripts/herdr_app_bild.py einrichten` trägt das Kürzel in eine vorhandene `keys.json` ein, wenn es dort frei ist; eine anders belegte oder fehlende Datei bleibt unverändert (Hinweis auf die Befehlssuche). `entfernen` nimmt nur diesen Eintrag heraus.

## [4.127.13] - 2026-12-27

### Changed — Leitstand füllt freie Plätze nur mit Teilen freigegebener Epics (#1694)

- Startbar ist nur ein offenes Issue ohne Sitzung und ohne Label `ruht`, dessen Epic das Label
  `epic:freigegeben` trägt; die Auslastungsprüfung weckt den Leitstand nur, wenn es solche Teile gibt.
- Jede Wartemeldung nennt die startbaren Teile („startbar: #7, #9“) oder „kein Teil eines
  freigegebenen Epics startbar, nichts zu füllen“.
- `leitstand.md` (Abschnitt „Auslasten“) nennt die Ausnahmen (direkter PO-Auftrag, laufender Ausfall),
  die Epic-Zuordnung jedes neuen Issues und die Ruhe-Regel für selbst angehängte Teile.

## [4.127.12] - 2026-12-27

### Fixed — Leitstand hält Eingabevorschlag nicht mehr für eine PO-Antwort (#1695)

- `core/agents/leitstand.md`: Text in der Eingabezeile einer Sitzung (`hc read`) ist nie eine Antwort des PO, sondern
  meist der graue Eingabevorschlag von Claude Code; er wird weder abgeschickt noch gemeldet.

## [4.127.11] - 2026-12-27

### Fixed — ship.py wartet nicht auf Veröffentlichung ohne release.yml (#1685)
- `ship.py --merge` wartet nur dann auf eine Veröffentlichung, wenn der Hauptstand `.github/workflows/release.yml` hat; sonst sofort `RELEASE=none`.

## [4.127.10] - 2026-12-27

### Fixed — qa_gate --run testet im Worktree den Worktree-Code (#1684)
- Bei `src/`-Layout setzt `qa_gate.py --run` im Worktree `PYTHONPATH=<worktree>/src`, damit ein editable install der Hauptkopie (verlinkte `.venv`) den Worktree-Code nicht verdeckt.

## [4.127.9] - 2026-12-27

### Fixed — Sitzungs-Verweise gehen nicht mehr an den PO (#1652, #1683)

- Ursache des Browser-Fehlers belegt: Claude Code im Vollbild (`tui: fullscreen`) fängt in der Herdr-App die Maus ab und öffnet angeklickte Links (OSC 8) selbst im Browser, weil die App `TERM_PROGRAM=ghostty` meldet; der Link-Handler `openspec-cockpit/link.js` bekommt den Klick nie. Nachgestellt mit Claude Code 2.1.352 im PTY: Klick ohne und mit Meta-Taste ruft den Link auf, ohne `ghostty`-Kennung nicht.
- Leitstand-Anweisung (Punkt 7), Meldung von `leitstand_warte_hinweis.py` und Anleitung verlangen den Verweis `http://sitzung/<repo>/<ticket>` nicht mehr; der Leitstand schickt ihn nicht mehr. Befehlssuche und Cockpit-Knopf bleiben.

Nebenbei (#1689): Der Klon-Test aus #280 läuft wieder, wenn der Testordner auf einem eigenen Laufwerk liegt.

## [4.127.8] - 2026-12-27

### Changed — Nichts geht an den PO, bevor der echte Weg belegt ist (#1683)
- Regel in `core/agents/leitstand.md` und `docs/arbeitsweise.md`: Link, Knopf, Karte oder Befehl für den PO erst nach Beleg des echten Wegs; „Beleg beim ersten Einsatz“ zählt nicht, sonst bleibt die Funktion abgeschaltet und das Ticket offen.

## [4.127.7] - 2026-12-27

### Fixed — `workflow.py melden` erkennt den eigenen Rechner an abgekürztem Namen (#1680)
- Adresse `imac/t1t` auf dem iMac (`hostname -s` = `imacm4`, `hc machine ls` leer) wird lokal zugestellt, wenn weder hc noch `leitstand.json` einen Rechner `imac` kennen und der Präfix (mindestens 3 Zeichen) am Anfang eines eigenen Namens steht. Echte Fremdrechner haben Vorrang.

## [4.127.6] - 2026-12-26

### Fixed — Freigabe per Nachricht setzt genau eine frische Sitzung fort (#1676)

- Kommt die Freigabe als Nachricht (etwa vom Leitstand), bleibt sie nicht mehr in der Eingabezeile stehen: der Helfer löscht genau dieses Freigabe-Wort und leert die Sitzung sofort, statt zehn Minuten zu warten und eine Ersatzsitzung zu starten. Angefangener Text des PO bleibt wie bisher unberührt.
- Ist das Terminal schon geschlossen, hört der Helfer auf und startet keine Ersatzsitzung mehr; solange das Selbst-Leeren aussteht, hält die Befehlsprüfung `hc kill` auf das eigene Terminal an (`SCHLIESSEN=nichts`).

## [4.127.5] - 2026-12-26

### Fixed — Zeilengrenze zählt Nachweise und ADRs nicht mehr als App-Code (#1674)

- Die Zeilengrenze (`edit_gate`, Abschlussmessung `loc_delta_final`) klammert vom Workflow erzeugte Nachweise unter `docs/artifacts/` und Architektur-Entscheidungen unter `docs/adr/` ohne Projekt-Config aus; übrige Doku und gleichnamige Ordner tiefer im Baum zählen weiter, `scope_guard.exclude_framework_docs: false` zählt sie wieder mit.

## [4.127.4] - 2026-12-26

### Fixed — Hooks suchen selbst ein passendes Python, ohne Fenster gestartete Sitzungen bekommen vollen PATH (#1673)
- `py_version_guard.py`: unter Python < 3.10 (kurzer PATH, System-Python 3.9) sucht der Guard Homebrew/`/usr/local` und startet den Hook damit neu; findet er keins, sperrt er schreibende Werkzeuge (Edit, Write, Bash; Exit 2) mit klarer Meldung, Lesen bleibt frei.
- Startweg ohne Fenster (`hc run`) setzt `env PATH=/opt/homebrew/bin:/usr/local/bin:…` (Leitstand-Start, Rückfall der Übergabe, Hinweis im SessionStart, Leitstand-Anweisung).

## [4.127.3] - 2026-12-26

### Fixed — Sitzungsverweis im Cockpit-Text anklickbar (#1652)

- Der Verweis `http://sitzung/<repo>/<ticket>` in einer Leitstand-Antwort, einer Themenkarte oder einem Issue-Stand im Cockpit öffnet jetzt die Sitzung. Bisher galt die Verweis-Erkennung nur für Terminal-Text; das Cockpit zeigt Markdown ohne Klick-Behandlung, nackte oder in Backticks gesetzte Verweise waren dort kein Link.
- `sitzung.js`: `verlinkeVerweise(md)` macht nackte und in Backticks stehende Verweise zu Markdown-Links; `main.js` gibt Klicks darauf an `handleLink` aus `link.js`, andere Links an den Browser.

## [4.127.2] - 2026-12-26

### Fixed — melden: eigener Rechnername und --force (#1666)

- `workflow.py melden <eigener-rechner>/<t>` stellt lokal zu (Kurzname aus `hostname -s` und LocalHostName), und `hc send` läuft mit `--force`, damit auch beschäftigte Zielsitzungen die Meldung erhalten (vorher Exit 9). Fehlertext nennt jetzt die hc-Meldung.

## [4.127.1] - 2026-12-26

### Fixed — Plugin-Aufräumer wiederholt das Löschen bei „Directory not empty“ (#1664)
- Beim Neustart schrieb ein anderer Prozess noch in einen Fassungsordner; der Lauf endete mit Exit 1. Das Löschen wird jetzt bis zu dreimal versucht.

## [4.127.0] - 2026-12-26

### Added — Plugin-Aufräumer für die Macs (#1664)

- Neuer stündlicher launchd-Dienst `com.henemm.plugin-cleanup` (`core/hooks/plugin_cleanup.py`, Installer `scripts/install_plugin_cleanup_service.sh`): löscht abgelöste Plugin-Fassungen, die seit mindestens 24 h verwaist, von keinem lebenden Prozess gehalten und nicht in `installed_plugins.json` eingetragen sind; die neuesten drei bleiben immer. Ohne lesbare Installationsliste wird keine Fassung gelöscht.
- `~/.claude/plugins/.trash`: Einträge ab 24 h werden gelöscht; Git-Repos mit ungepushten Commits, uncommitteten Änderungen oder nicht prüfbarem Stand bleiben und werden gemeldet. Protokoll in `~/Library/Logs/plugin-cleanup.log`.

## [4.126.5] - 2026-12-26

### Fixed — Testordner abgebrochener Läufe zeitnah löschen (#1665)

- Beim Start eines Testlaufs (nur Hauptprozess, nie in xdist-Workern) werden Ordner `pytest-<N>` hart beendeter Läufe gelöscht, deren Sperre eine tote oder wiederverwendete PID trägt; bisher blieben sie drei Tage liegen. Ordner ohne oder mit ungültiger Sperre, laufende Läufe, Symlinks und der eigene Basisordner bleiben unberührt.
- `test_previously_leaky_suites_do_not_touch_the_real_log` löscht seinen Repo-Klon (rund 190 MB) selbst nach dem Lauf.

## [4.126.4] - 2026-12-26

### Fixed — bash_gate sperrt .claude fremder Heimverzeichnisse und ssh-Fern-Befehle nicht mehr (#1660)

- Die Zustandsprüfung (Abschnitt 3b) blockt keine Schreibbefehle mehr, die `.claude` unter dem Heimverzeichnis eines anderen Benutzers nennen (`/home/<u>/.claude`, `/Users/<u>/.claude`); das eigene Heimverzeichnis und der Projektordner bleiben geschützt.
- Der Fern-Teil eines `ssh`-Aufrufs (alles nach dem Hostnamen) gilt nicht mehr als Projekt-Zustand. Lokale Befehle hinter dem ssh-Aufruf werden weiter geprüft.
- Freigabe-Marker bleiben per Bash gesperrt, egal unter welchem Pfad (Abschnitt 3a unverändert).

## [4.126.3] - 2026-12-26

### Fixed — Startprüfungen halten auch unter extremer Last (#1659)
- Die Prüfungen gegen Geheimnis-Abfluss (`secret_egress_guard.py`) und Mehrfach-Sitzungen (`session_singleton_guard.py guard`) haben jetzt 30 statt 5 Sekunden Zeit. Bisher konnte ein Teilagenten-Start bei stark belastetem Rechner daran scheitern.

## [4.126.2] - 2026-12-26

### Fixed — Teilagenten starten auch unter hoher Rechnerlast (#1656)
- Die Startprüfung für Teilagenten (`agent_spawn_gate.py`) hat jetzt 30 statt 5 Sekunden Zeit. Bisher riss sie die Grenze bei stark belastetem Rechner, und der Start wurde verweigert.

## [4.126.1] - 2026-12-26

### Fixed — LoC-Gate zählt im Merge-Zustand nicht mehr hereingeholte Änderungen (#1654)
- `edit_gate._check_loc_delta` misst während eines laufenden `git merge` gegen `MERGE_HEAD` statt gegen `HEAD`; von main hereingeholte Zeilen zählen nicht mehr als eigenes Delta, Konfliktauflösung wird nicht mehr zu Unrecht blockiert. Rebase und Normalfall unverändert (bei `HEAD`).

## [4.126.0] - 2026-12-26

### Added — Der PO findet jede Sitzung mit einem Klick (#1652)
- Verweis `http://sitzung/<repo>/<ticket>` (Cmd/Ctrl-Klick), Eintrag je Ticket in der Befehlssuche der Herdr-App und „Sitzung öffnen ›“ im Cockpit.
- Bei der Übergabe erbt die Nachfolgerin sofort Ticketnummer und Namen.

## [4.125.0] - 2026-12-26

### Added — Prüfer-Protokoll über eigene Schreibbefehle (#1650)

- `adversary_dialog.py` hat vier neue Befehle, die das Prüfprotokoll nur anlegen oder ergänzen, nie bestehenden Text ändern: `anlegen` (Gerüst ohne leere Runden), `runde` (nummeriert die Runde selbst, Text per stdin), `herkunft` und `verdict` (ein zweites Urteil wird angehängt, das letzte gilt).
- Der Prüfer (`implementation-validator`) legt sein Protokoll selbst an und schreibt es nur noch über diese Befehle; danach hakt er mit `tick` ab und stempelt mit `stamp`, jeweils als eigener Aufruf. Freies Schreiben per Python, `open()` oder Umleitung ist untersagt. Bisher sperrte der Auto-Modus von Claude Code diesen Schritt als vermeintliche Fälschung des Prüfnachweises.
- `/50-implement` Step 8a legt das Protokoll nicht mehr per `scaffold`-Umleitung an; der alte Befehl `scaffold` bleibt für Bestandsaufrufe erhalten.

## [4.124.7] - 2026-12-26

### Fixed — qa_gate registriert das Prüfprotokoll selbst (#1648)

- `qa_gate.py --checklist` trägt ein gültiges Prüfprotokoll nach bestandener Prüfung selbst als Artefakt `adversary_dialog` ein (idempotent; ein Fehler dabei gibt nur eine Warnung aus).
- Schritt 8c in `/50-implement`: Die Hauptsitzung führt nur noch `required-files` aus und registriert oder stempelt das Protokoll nicht mehr selbst; das Stempeln bleibt Aufgabe des Prüfers. Damit sperrt der Auto-Modus die Hauptsitzung an dieser Stelle nicht mehr.

## [4.124.6] - 2026-12-26

### Fixed — close-self fällt auf hc kill zurück, wenn space.close scheitert (#1646)
- `workflow.py close-self` ruft bei einer Sitzung mit Label `herdr.space`, aber ohne echten App-Bereich (etwa `hc run --keep` ohne Fenster), nach gescheitertem `space.close --id` jetzt `hc kill` auf und schreibt den Fehlschlag samt Ausgabe in `~/.claude/close-self.log`, statt ihn zu verschlucken.

## [4.124.5] - 2026-12-25

### Fixed — Fällige Nachprüfung nach VERIFIED trotz früherer BROKEN erlaubt (#1643)

- `agent_spawn_gate.limit_reached`: Ist das letzte Urteil VERIFIED und die Nachprüfung fällig (etwa nach einem Merge mit dem neuesten Hauptstand), darf die Gegenprüfung wieder starten, auch wenn sie vorher schon dreimal BROKEN ergeben hatte. Bisher half dann nur das PO-`override`.
- `workflow._recheck_open`: Die Auto-Nachprüfung wird bei VERIFIED zuletzt und fälliger Nachprüfung auch nach drei oder mehr BROKEN angeboten; die alte Drei-BROKEN-Sperre an dieser Stelle entfällt.
- Ohne fällige Nachprüfung bleibt die Sperre nach VERIFIED bestehen; drei BROKEN mit BROKEN zuletzt sperren weiterhin.

## [4.124.4] - 2026-12-25

### Fixed — Auslastungsprüfung des Leitstands bleibt stumm, wenn sich nichts ändert (#1642)
- `leitstand_warten.py`: die fällige Auslastungsprüfung weckt nur noch, wenn sich die Menge der startbaren Tickets (offene Issues ohne Epic-Label und ohne Sitzung mit `#N` im Namen) seit der letzten Prüfung geändert hat; die Signatur steht in der Datei `*.pruefung`.
- Ein Neuladen der Plugins (SessionStart) setzt die Frist nicht mehr zurück; ohne gespeicherte Prüfzeit ist die erste Prüfung weiter sofort fällig.

## [4.124.3] - 2026-12-25

### Fixed — bash_gate: kein Fehlalarm bei bloßer Erwähnung geschützter Pfade (#1638)
- Der Schutz „Direct state file manipulation“ schlägt nur noch an, wenn ein geschützter Pfad echtes Schreibziel ist (Umleitung, bekannte Schreiber); reine Leser wie `grep`/`cat` bleiben frei.
- Unbekannte Befehle und Substitutionen (`$(…)`, Backticks) bleiben fail-closed.

## [4.124.2] - 2026-12-25

### Fixed — Leitstand erkennt Rückfrage „Run anyway?“ sofort als Wartepunkt (#1633)
- Eine ruhende Sitzung, auf deren Bildschirm „Run anyway?“ steht, wird sofort als „wartet auf Erlaubnis des PO“ gemeldet (ohne 10 Minuten Ruhefrist), `openspec.turn=du` wird gesetzt, die Stillstandsmeldung entfällt; Meldung einmalig, die Sitzung wird nie automatisch beantwortet.

## [4.124.1] - 2026-12-25

### Changed — Dirigent-Abbau 6/6: Anleitung auf den heutigen Ablauf (#1619)
- `docs/dirigent.md` ist in `docs/bedienung.md` aufgegangen (Rechnerdatei, Auslastung, Wartestellen, Label-Vertrag) und entfernt.
- Neuer Abschnitt „Heutiger Standard“: Leitstand je Projekt, eine Sitzung je Ticket, frische Fortsetzung an Phasengrenzen, Direkt-Weg/Fast Track, Gegenprüfung als Teilagent.
- Verweise in README, CLAUDE.md und Workflow-Handbuch angepasst.

## [4.124.0] - 2026-12-25

### Removed — Dirigent-Abbau 5/6: Lagebild, Epic-Gruppierung und Dirigent-Label (#1618)
- Ticket-Spalte: Abschnitt „LAGEBILD“ und das Einklappen weiterer Sitzungen entfallen; `lagebild.js` ist gelöscht.
- Leiste „Projekte“: keine Epic-Gruppierung mehr; Leitstand zuerst, Wartendes vor Laufendem.
- Cockpit: das Label `openspec.dirigent` wird nicht mehr ausgewertet; die Rechnerliste liegt standardmäßig unter `.openspec/dirigent/rechner.json`.
- Einrichte-Skripte, Anleitung und Tests angepasst.

## [4.123.0] - 2026-12-25

### Added — Prüfliste per `adversary_dialog.py tick` abhaken (#1631)

- Neues Kommando `adversary_dialog.py tick <protokoll> <punkt> --beleg "<Zitat>"`: hakt einen offenen Checklisten-Punkt (Kennung wie `AC-2` oder eindeutiger Textteil) nur ab, wenn das Zitat wörtlich im Abschnitt `## Dialog` steht, und schreibt den Beleg in die Zeile (`— Beleg: …`).
- Ohne Beleg, mit Beleg außerhalb von `## Dialog`, bei keinem oder mehrdeutigem Treffer und bei nachgelagerten Punkten (`workflow.py nachweis`) bricht es mit Exit 1 ab und lässt das Protokoll unverändert; ein bereits abgehakter Punkt bleibt unverändert (Exit 0).
- `/50-implement` (8b/8c) und der Prüfer-Agent `implementation-validator` nennen diesen Weg; Häkchen werden nicht mehr per Texteditor gesetzt, was der Auto-Modus-Prüfer von Claude Code sperrte.

## [4.122.0] - 2026-12-25

### Removed — Alter Dirigenten-Dienst entfernt (#1617)

- Der seit 18.12. angehaltene Dirigenten-Dienst ist gelöscht: 17 Module unter `core/hooks/` (`dirigent.py` und `dirigent_*` außer Auslastung, Messung, Rechner) samt Tests, der Hook `dirigent_sitzung` in `hooks/hooks.json` und der Projekt-Hook-Konfiguration, `hook_utils.dirigent_uebernehmen` und `_normalize_dirigent` sowie der Taktgeber `scripts/dirigent-takt.sh` (Schritt 4 von 6 aus #1161, Epic #1156).
- Der Befehl `/dirigent` ist entfernt (`core/commands/dirigent.md`, `skills/dirigent`); `setup.py --refresh-aliases` räumt seine Alias-Kopien in den Projekten ab.
- `docs/dirigent.md` beschreibt nur noch, was bleibt: Rechnerdatei, Auslastung im Cockpit, Wartestellen und Label-Vertrag des Leitstands. `docs/bedienung.md`, `docs/architektur.md`, `docs/WORKFLOW_GUIDE.md` und `README.md` nennen den Dienst und den Befehl nicht mehr.
- Auslastung (`dirigent_auslastung.py`), Messung, Rechnerliste und die Leitstand-Wartestellen laufen unverändert weiter; die Daten in `~/.openspec/dirigent/` bleiben liegen.

## [4.121.0] - 2026-12-25

### Changed — Schlanke Plugin-Fassung über den Auslieferungszweig (#1628)

- Das installierte Plugin ist deutlich kleiner (bisher rund 57 MB, jetzt unter 20 MB): Prüfnachweise, Specs, Übergaben, Briefings und Tests werden nicht mehr mitgeliefert. Befehle, Hooks, Einstellungen und die Doku unter `docs/befehle/` bleiben gleich.
- Der Marktplatz zeigt dafür auf den Zweig `plugin-dist`; `release.yml` aktualisiert ihn nach jeder Veröffentlichung mit `scripts/build_plugin_dist.py` (normaler Push, nachholbar über einen manuellen Lauf). Auf `main` bleibt alles wie bisher.
- Migration: keine Handarbeit. Die automatische Aktualisierung holt die nächste Version schon aus dem schlanken Zweig.

## [4.120.2] - 2026-12-25

### Fixed — sync-main sichert versionierte Setup-Reste unter .claude/ als Patch (#1627)
- `sync-main` sichert ungespeicherte Änderungen (auch gelöschte Dateien) an versionierten Dateien, die nur unter `.claude/` liegen, als `setup-reste.patch` in `<git-dir>/agentos-reste/<Zeit>/` (nie gelöscht), setzt nur diese Dateien zurück und zieht dann nach. Scheitert der Merge, wird der Patch zurückgespielt.
- Änderungen an versionierten Dateien außerhalb von `.claude/` brechen weiter ab; das automatische Nachziehen ändert sich nicht.

## [4.120.1] - 2026-12-25

### Fixed — Nachprüfung auch für Altdialoge ohne Prüfbasis (#1598)
- Ein vor 4.118.8 gestempelter Adversary-Dialog ohne `## Prüfbasis` ließ die Nachprüfung nie fällig werden (Sackgasse mit Limit #578). Mit genau einem VERIFIED und mindestens einer abweichenden Prüfling-Datei ist sie jetzt fällig; ohne Abweichung oder mit zwei VERIFIED bleibt sie zu.

## [4.120.0] - 2026-12-25

### Removed — Rollen-Sitzungen /klaeren, /bauen, /pruefen entfernt (#1615)

- Die ungenutzten Rollenbefehle `/klaeren`, `/bauen` und `/pruefen` (#1158) samt Skills, Alias-Kopien und `docs/befehle/rollen.md` sind entfernt; die Arbeit läuft wie gewohnt über `/00-intake` bis `/60-validate`.
- `workflow.py` wertet das State-Feld `ablauf` nicht mehr aus: alte Stände mit `ablauf=rollen` laufen mit den normalen Befehlen weiter, `chain` stoppt nicht mehr wegen einer Rolle, und `ablauf` ist nach der Freigabe kein gesperrtes Feld mehr.
- Die Übergabe-Datei enthält den Abschnitt „Testen“ nicht mehr.
- Migration: `setup.py --refresh-aliases` bzw. der Start-Hinweis löscht markierte Alias-Kopien `klaeren.md`, `bauen.md`, `pruefen.md`; unmarkierte, projekteigene Befehle gleichen Namens bleiben.

## [4.119.3] - 2026-12-25

### Fixed — Auslastungsprüfung zählt arbeitende Sitzungen nicht mehr als frei (#1623)
- Der Prompt-Hook setzt bei jedem neuen Zug `openspec.turn=claude`; ein altes `wartet` aus dem vorigen Zug lässt eine wieder arbeitende Sitzung nicht mehr als frei zählen.

## [4.119.2] - 2026-12-25

### Changed — Lebende Teile vom alten Dirigenten gelöst (#1616)
- Nachweisweg in `/00-intake`, Rechnerliste und Herdr-Anbindung laden keine Module des alten Dirigenten mehr; er kann im nächsten Schritt (Epic #1156) gelöscht werden. Für Benutzer ändert sich nichts.
- `herdr_bridge.pane_lesen` meldet den Status, wie Herdr ihn liefert; eine Sitzung am Nutzungslimit gilt dort nicht mehr als arbeitend. Das betrifft nur den angehaltenen alten Dirigenten.
- Der ACL-Test zu #1575 läuft auch auf Rechnern, auf denen es zur geprüften Benutzernummer einen Namen gibt.

## [4.119.1] - 2026-12-25

### Fixed — Staging-AC: vorgesehener Weg auffindbar (#1610)

- Die Sperrmeldung für offene Dialog-Punkte nennt jetzt den vorgesehenen Weg: erst nach Deploy belegbare Punkte in der Spec als `(nachgelagert)` führen und später mit `workflow.py nachweis` belegen, nie ohne Beleg abhaken.
- `/30-write-spec` und der spec-writer-Agent weisen an, einen AC mit Nachweis erst nach Deploy/Staging als `- **AC-N (nachgelagert):**` zu führen; Phase 8 blockt bis zum Nachweis.
- `docs/arbeitsweise.md`: Nachgelagerte ACs gelten ausdrücklich auch für Staging-ACs.

## [4.119.0] - 2026-12-25

### Removed — Neuer Dirigent der Herdr-App entfernt (#1614)

- Der nie in Betrieb gegangene neue Dirigent (`dirigent_herdr*.py`, `dirigent_meldung.py`) ist samt Tests, Test-Fixture und Doku-Abschnitt entfernt (Schritt 1 von 6 aus #1161, Entscheidung #1160).
- `docs/dirigent.md` führt den Label-Vertrag des Leitstands (`openspec.rolle`, `openspec.stand`) jetzt als eigenen Abschnitt.

## [4.118.8] - 2026-12-25

### Fixed — Selbst-/clear bleibt nicht mehr hängen, Leitstand meldet Stillstand (#1613)

- Schlägt `hc keys /clear` fehl (etwa Zeitablauf), liest der Kontext-Helfer die Eingabezeile bis zu `OPENSPEC_KONTEXT_NACHLAUF` Sekunden (Standard 15) weiter; kommt `/clear` verspätet an, drückt er enter wie sonst.
- Kommt nach enter kein SessionStart und steht noch genau `/clear` in der Zeile, wird enter genau einmal wiederholt.
- Scheitert das Leeren endgültig bei unveränderter Marke, übernimmt eine frische Ersatzsitzung (Rückfall aus #1178); bei neuer Eingabe bleibt es beim Zurücknehmen ohne Ersatzsitzung.
- Der Leitstand-Warter meldet eine ruhende Sitzung (`done`/`idle`) mit `openspec.turn=claude` und `openspec.next` nach `OPENSPEC_LEITSTAND_STILLSTAND` Sekunden (Standard 600) genau einmal je Stillstand.

## [4.118.7] - 2026-12-25

### Changed — Leitstand: „nicht startbar, weil …“ statt „zurückgehalten“ (#1606)
- Leitstand-Anleitung nennt nicht startbare Tickets mit sachlicher Vorbedingung; Zurückhalten nur auf Anordnung des PO.

## [4.118.6] - 2026-12-25

### Fixed — ship.py: `--branch` gilt auch auf einem abweichenden Feature-Branch (#1605)
- Steht der Worktree auf `worktree-<name>` und `--branch <name>` nennt einen anderen Namen, wird dorthin gepusht und ein vorhandener PR gefunden, statt einen zweiten PR anzulegen.

## [4.118.5] - 2026-12-25

### Fixed — leitstand_warten erkennt Sitzungen in Ordnern mit anderem Namen als das Repo (#1607)
- Fehlen Labels in `hc ls` und passt der Ordnername nicht, entscheidet das Label `openspec.projekt` aus `hc get` (je Adresse zwischengespeichert).

## [4.118.4] - 2026-12-25

### Fixed — qa_gate --run prüft Protokoll und Screenshot vor dem Testlauf (#1602)
- `qa_gate.py --run --checklist/--screenshot` bricht bei offenem Punkt, fehlendem Verdict oder fehlendem Screenshot sofort ab, ohne den langen Testlauf zu starten; die Prüfung nach dem Lauf bleibt.
- `/50-implement` Step 8c nennt `adversary_dialog.py validate` nach `stamp`.

## [4.118.3] - 2026-12-25

### Fixed — Prüfbasis je Datei im eigenen Git-Repo (#1598)

- Liegen geprüfte Dateien eines Adversary-Dialogs in einem anderen Git-Repo als dem Bau-Repo, rechnen Stempel, `validate` und die Nachprüfung (#289, #1006) jetzt je Datei mit deren eigenem Repo und Basiszweig (`fbase`-Zeilen in `## Prüfbasis`). Die Sackgasse nach einem Rebase im fremden Repo (kein `override` möglich) entfällt.

## [4.118.2] - 2026-12-25

### Fixed — Ticket-Leiste zeigt die Phasenspur wieder (#1600)
- Die Seitenleiste „Ticket dieser Sitzung“ zeigt unter dem Titel die Phase der Sitzung mit der 8-teiligen Phasenspur.

## [4.118.1] - 2026-12-25

### Fixed — Cockpit-Installer schreibt keine Temp-Pfade in die echte Konfiguration (#1599)

- `einrichten` von Cockpit, Ticket-Spalte und Projekte-Spalte bricht ohne `HERDR_APP_HOME` aus einem Temp-Ordner (`tempfile.gettempdir()`, `/tmp`, `/var/folders`) mit Meldung „Temp“ ab und ändert nichts; isolierte Läufe mit `HERDR_APP_HOME` richten weiter ein.
- `plugin_refresh.sync_cockpit()` richtet ein schon eingerichtetes Cockpit nach jedem Plugin-Update aus der neuesten Version neu ein, damit der Messpfad zu `dirigent_auslastung.py` gültig bleibt.
- Das Server-Symbol kommt aus der Messung (`system` linux/macos aus `dirigent_messung.auswerten`, je Rechner durchgereicht), nicht mehr aus dem festen Namen „rennwienix“.

## [4.118.0] - 2026-12-25

### Added — `workflow.py melden`: Meldung an Sitzungen auf anderen Rechnern (#1593)
- Neuer Befehl `workflow.py melden <rechner>/<terminal> "<Text>"` wählt den Weg selbst: lokal, `hc send` für Rechner, die `hc` kennt, sonst SSH mit selbst geschriebenem Umschlag (iMac → MacBook Pro).
- `leitstand.md`, `bedienung.md` und `80-workflow.md` nennen den Befehl für Meldungen an einen Leitstand auf anderem Rechner.

## [4.117.4] - 2026-12-25

### Fixed — qa_gate wertet „nicht“ am Zeilenende nicht mehr als Rot (#1595)
- `_DE_RED_RE` erlaubt zwischen „nicht“ und „ok“ nur Leerraum derselben Zeile; grüne TAP-Ausgabe mit Testnamen „… nicht“ vor einer `ok`-Zeile gilt wieder als grün.

## [4.117.3] - 2026-12-25

### Fixed — entscheidung.py pruefen erledigt kurz geschlossene Tickets nicht mehr (#1592)
- Ein Thema wird erst erledigt, wenn sein Ticket seit mindestens 10 Minuten geschlossen ist (`closedAt`); sofort wieder geöffnete Tickets bleiben offen.

## [4.117.2] - 2026-12-25

### Fixed — Standard-Testbefehl in der Repo-Config (#1589)
- `qa_gate.test_command` steht jetzt auf `bash scripts/run_tests.sh`; `qa_gate.py --run` funktioniert damit in Arbeitskopien ohne lokale Überschreibung.
- Neu: `scripts/run_tests.sh` nimmt ein Python mit pytest, pyyaml und xdist, sonst legt es einmalig ein venv unter `~/.cache/openspec-test-venv` an, und startet `pytest tests/ -n 4`.

## [4.117.1] - 2026-12-25

### Fixed — Fortsetzung nach dem Leeren startet in der Arbeitskopie (#1586)
- `handoff_clear_prompt` nennt als Schritt 1 den Wechsel per `EnterWorktree` mit dem Pfad der Arbeitskopie, vor `workflow.py resume`; im Hauptordner bleibt der Auftrag unverändert (neues optionales Argument `worktree` in `handoff_same_prompt`).

## [4.117.0] - 2026-12-25

### Fixed — Sitzungen schließen sich auch auf dem Server selbst (#1574)
- Neuer Befehl `workflow.py close-self`: ohne App-Fenster `hc kill` auf das eigene Terminal, mit Fenster `space.close --id` nur bei alleiniger Sitzung im Bereich (Untersitzungen und Nachfolgerin bleiben, #1312).
- Start-Hinweis, Leitstand-Rolle und Übergabe-Text nennen `close-self`.

## [4.116.0] - 2026-12-25

### Added — Klartext-Gate erkennt Technikwörter außer Git (#1568)
- Das Gate hält Antworten an, die PR-/Commit-Nummern, Testzahlen, Dateinamen, Pfade, Code-Bezeichner oder Workflow-Wörter (Gegenprüfung, Adversary, Briefing, Arbeitsordner, Spec, „Phase N“) enthalten; Issue-Nummern, Code in Backticks und die ⚙-Versionszeile bleiben frei.
- Ausgabevorlagen von `/30-write-spec`, `/40-tdd-red`, `/50-implement` ohne diese Wörter.

## [4.115.4] - 2026-12-25

### Fixed — Sitzungsstart hinterlässt keine leere Git-Sperre mehr (#1567)
- `session_banner._status()` ruft `git status` mit `--no-optional-locks` auf; ein Abbruch bei Zeitüberschreitung kann keine leere `index.lock` mehr zurücklassen.

## [4.115.3] - 2026-12-25

### Fixed — Zeitüberschreitung und Umgebungsfehler verbrauchen das Adversary-Limit nicht mehr (#1569)

- Ergebnisse `ABORTED:…` und `ENV:…` zählen nicht als BROKEN und nicht als letztes Urteil; `agent_spawn_gate`, `_broken_count` und `_second_broken` überspringen sie.
- `qa_gate.py --run` meldet eine Zeitüberschreitung als `ABORTED` statt `BROKEN`.
- `workflow.py set-verdict` nimmt zusätzlich `ABORTED[:Grund]` und `ENV[:Grund]` an (hebt nie eine Sperre auf).

## [4.115.2] - 2026-12-25

### Fixed — Token-Bericht zählt lange Sitzungen ohne Platzhalter (#1582)

- `scripts/token_tag.py` zählt für „lang (>=150)“ nur echte Modellaufrufe der Hauptsitzung; `<synthetic>`-Einträge ohne Token (Werkzeugaufrufe im REPL, in henemm-buchfuhrung, buha und unified-inbox-app zwei Drittel aller Einträge) zählen nicht mehr. MacBook Pro 19.–24.12.: 1 statt 18 lange Sitzungen; die Kontext-Leerung selbst lief dort korrekt.

## [4.115.1] - 2026-12-25

### Fixed — Fortsetzen im Hauptordner hält versionierte settings.local.json sauber (#1576)

- Beim Fortsetzen im Hauptordner wird eine von git versionierte `settings.local.json` nicht mehr umgeschrieben, wenn der Sitzungszeiger bereits geschrieben wurde.
- Beim Schreiben bleiben Zeilenende am Dateiende und Dateimodus erhalten.

## [4.115.0] - 2026-12-24

### Added — Leitstand lastet die freien Plätze aus (#1560)

- `leitstand_warten.py` zählt bauende Sitzungen (Status `working`, `openspec.turn` weder `wartet` noch `du`; `turn` wird nur bei einer Meldung oder fälliger Prüfung gelesen) und hängt an jede Wartemeldung die Zeile „Auslastung: bauend x von y, z Plätze frei“.
- Bauen weniger als das Soll (`soll` in `~/.openspec/leitstand.json` oder `OPENSPEC_LEITSTAND_SOLL`, Standard 3), weckt der Hook den Leitstand beim Sitzungsstart und danach höchstens alle `OPENSPEC_LEITSTAND_AUSLASTUNG` Sekunden (Standard 1800) mit einer „Auslastungsprüfung“; die Zeit der letzten Prüfung liegt in einer eigenen Datei neben dem Stand.
- `leitstand.md` hat den Abschnitt „Auslasten“: nach jeder Wartemeldung, jedem Abschluss, beim Start und bei der Auslastungsprüfung offene Tickets ohne Sitzung per `sitzung-starten.sh --ort` starten; Teilüberschneidung ist eine Auflage im Auftrag statt Grund zu warten; Zurückgehaltenes nennt er je Ticket mit Grund.

## [4.114.31] - 2026-12-24

### Fixed — Worktree-Pflicht: `git commit` & Co. im Haupt-Ordner per `-C`/`cd` gesperrt (#1573)
- `session_singleton_guard`: Aus einer Arbeitskopie heraus sperrt der Wächter `git commit`, `checkout`, `switch`, `reset`, `merge` und `rebase`, wenn `git -C <Haupt-Ordner>` oder `cd <Haupt-Ordner> && git …` einen Haupt-Ordner mit Worktree-Pflicht trifft (eigenes und fremdes Projekt). Frei bleiben `worktree add`, `fetch`, Lesen, Override, `worktree: required: false` und Repos ohne `.claude/`.

## [4.114.30] - 2026-12-24

### Fixed — settings.local.json behält Modus und ACL (#1575)

- `hook_utils.atomic_write_text/json` kennt `keep_perms`; die Schreiber von `.claude/settings.local.json` (`workflow.py`, `herdr_bridge.py`) übernehmen damit Modus und POSIX-ACL der bestehenden Datei. Zustandsdateien des Plugins bleiben 0600.

## [4.114.29] - 2026-12-24

### Fixed — ship.py schließt kein Issue mit offenem nachgelagertem AC (#1570)
- `scripts/ship.py --merge` schreibt `Refs #<N>` statt `Closes #<N>` in den PR-Text, solange ein `(nachgelagert)`-AC der Spec ohne Beleg ist; ein vorhandenes `Closes #<N>` wird zu `Refs`. Der Merge läuft, das Issue bleibt offen.
- `workflow.py nachweis AC-<n>` gibt `ISSUE_SCHLIESSEN=#<N>` aus, sobald das letzte nachgelagerte AC belegt ist.

## [4.114.28] - 2026-12-24

### Fixed — tdd_enforcement: punktgetrennte Kennung mit „placeholder“ gilt nicht mehr als Platzhalter (#1571)

- `_PLACEHOLDER_RE` ignoriert TODO/PLACEHOLDER/FIXME, wenn sie per Punkt oder Bindestrich an einen Bezeichner gebunden sind (z. B. `app.detail.placeholder` in XCUITest-Ausgabe); freistehende Wörter und „TODO.“ am Satzende werden weiter gefunden.

## [4.114.27] - 2026-12-24

### Fixed — Cockpit erkennt Leitstand, der aus der Vorlage über `sh -c` startete (#1565)
- `sitzungen()` im Cockpit zählt eine Sitzung auch dann als Claude-Sitzung, wenn sie die Rolle `leitstand` trägt oder `claude` als Wort in der Shell-Befehlszeile steht; Leitstände auf anderen Rechnern werden dadurch gefunden (Folge von #1561).

## [4.114.26] - 2026-12-24

### Fixed — sync-main sichert abweichende unversionierte Dateien (#1559)
- `sync-main` legt unversionierte Dateien, die von main abweichen, beim Sichern in `agentos-reste` beiseite, statt das Nachziehen zu blockieren.

## [4.114.25] - 2026-12-24

### Fixed — Cockpit schickt die Wahl eines Themas nie an einen fremden Leitstand (#1561)
- Die Wahl („Ich wähle“, „Keine davon“, „Nachfragen“, „Anders machen“) geht zuerst an den Leitstand, der das Thema abgelegt hat, sonst an den Leitstand des Projekts zum Ticket, auch nach einem Neustart.
- Läuft kein passender Leitstand, wird nichts gesendet; die Zeile bleibt und das Cockpit meldet „Der Leitstand zu diesem Thema läuft gerade nicht.“

## [4.114.24] - 2026-12-24

### Fixed — Worktree-Zwang lässt das Selbstschließen der eigenen Sitzung durch (#1556)

- Im Hauptordner erlaubt der Worktree-Zwang jetzt die festen Befehle `hc kill $HC_TERMINAL_ID` und `herdr-app do space.close --id <Kennung> --confirmed true`, jeweils auch zeitversetzt als `nohup sh -c "sleep <N>; <Befehl>" &` (N höchstens 120). Angehängte Fremdbefehle und alle übrigen Bash-Befehle bleiben gesperrt.

## [4.114.23] - 2026-12-24

### Fixed — Starts ohne Fenster tragen das Label herdr.space (#1536)

- Umgebungshinweis und Leitstand-Rolle nennen für Starts ohne Fenster die Form
  `hc run --bg --no-parent --keep --label herdr.space=sp<neu> --label where="<Name> / 1" --cwd <Pfad> claude "<Auftrag>"`;
  ohne `herdr.space` fehlt die Sitzung in der Seitenleiste „Klassisch“.
- `bash_gate` lehnt `hc run --bg … claude` ohne `herdr.space=`-Label ab, auch hinter
  `ssh <rechner> '…'`, und nennt den richtigen Befehl. Erwähnungen in `echo`,
  `git commit -m` und `gh` bleiben frei.

## [4.114.22] - 2026-12-24

### Added — `sync-main --abweichende-sichern` (#1550)
- Neue ausdrückliche Option: sichert beim Zurückholen eines Hauptordners von einem schon übernommenen Zweig zusätzlich abweichende versionierte Dateien nach `<git-dir>/agentos-reste/<Zeit>/` (nie löschen); die Meldung nennt jede Datei einzeln. Wirkt nur, wenn der Zweig in den Standardzweig übernommen ist. Ohne Option unverändert.

## [4.114.21] - 2026-12-24

### Fixed — Mindestversion Python 3.10 mit klarer Meldung (#785)
- Neues Modul `core/hooks/py_version_guard.py`: unter Python < 3.10 (etwa macOS-System-Python 3.9 ohne Homebrew im PATH) brechen `hook_utils`, `config_loader`, `herdr_resume`, `plugin_refresh`, `process_watchdog` und `dirigent_sitzung` mit einer Zeile auf stderr (Mindestversion, gefundene Version, Hinweis PATH/Homebrew) und Exit 1 ab, statt mit einem TypeError beim Import.
- Docstring von `_leader_exited_kqueue` (qa_gate) korrigiert: EV_ERROR/ESRCH heißt Zombie oder bereits abgeholte PID; fremde lebende Prozesse meldet kqueue bis zur Frist nicht.
- README und CLAUDE.md nennen die Mindestversion Python 3.10.

## [4.114.20] - 2026-12-24

### Fixed — Übergabe startet genau eine Nachfolgerin (#1504)

- Meldet `herdr-app do space.new` einen Fehler, hat das Terminal aber trotzdem angelegt, übernimmt die Übergabe dieses Terminal (lebend, selber Ordner, nach dem Aufruf angelegt, Auftrag im Startbefehl) statt per `hc run` eine zweite Nachfolgerin zu starten.
- Erfolgsweg und Zeitlimit bleiben unverändert (dort keine Suche, kein zweiter Start).

## [4.114.19] - 2026-12-24

### Fixed — Neuer Leitstand zeigt „rennwienix“ statt „Server“ (#1545)
- Auswahl „Neuer Leitstand“ und Projektansicht der Herdr-App zeigen den Rechner „Server“ als „rennwienix“.

## [4.114.18] - 2026-12-24

### Fixed — sync-main holt einen Hauptordner von einem ausgelieferten Zweig zurück (#1550)
- `sync-main` (aus einem Worktree getippt) wechselt einen Hauptordner, der auf einem bereits in den Standardzweig übernommenen Zweig steht, selbst auf den Standardzweig zurück. Reste (inhaltsgleiche versionierte und unversionierte Dateien, geänderte `__pycache__/*.pyc`) werden vorher nach `<git-dir>/agentos-reste/<Zeit>/` gesichert, nie gelöscht.
- Bei abweichenden Dateien, eigenen Commits oder unklarem Zustand bleibt alles unverändert, die Meldung nennt Grund und Pfade. Das automatische Nachziehen nach Push ändert sich nicht.

## [4.114.17] - 2026-12-24

### Fixed — Prüfstempel im Datei-Modus trägt absoluten Pfad (#1513)

- `qa_gate.py` speichert im Datei-Modus den Pfad der Ausgabedatei absolut. Vorher meldete Phase 7 `QA_STAMP=stale` („liegt außerhalb des Projekts“) und erzwang einen unnötigen zweiten Komplettlauf.

## [4.114.16] - 2026-12-24

### Fixed — „approved“ gilt nur dem Workflow des eigenen Projekts (#1498)

- Liegt der aktive Workflow in einem anderen Projektordner als die Sitzung, setzt `phase_listener.py` keine Freigabe, kein GREEN und keinen Override mehr; stattdessen erscheint eine Warnung mit dem Projektnamen. Der Not-Aus (Stop-Lock) wirkt weiter.

## [4.114.15] - 2026-12-24

### Fixed — Home-Assistant-Modul: Agent-Dateien mit gültigem Frontmatter (#842)

- Die vier Agenten in `modules/home-assistant/agents/` tragen jetzt `name`, `description`, `model` und `tools`, sodass Claude Code sie lädt.
- `implementation-validator` setzt `omitClaudeMd: true` und hat einen Abschnitt „Projektregeln“ wie der Core-Agent.
- Test: `tests/test_ha_modul_agenten_frontmatter_842.py` (inkl. Kopie durch `setup.py`).

## [4.114.14] - 2026-12-24

### Fixed — Plugin-Refresh räumt verwaiste Einträge im selben Lauf wie ein Update auf (#751)

- `plugin_refresh.py update` liest `installed_plugins.json` nach den `claude plugin update`-Aufrufen frisch und räumt auf dieser Grundlage auf. Bisher entfiel das Aufräumen, sobald ein Update die Datei neu geschrieben hatte, und geschah erst in einem späteren Lauf ohne Versionswechsel.
- Der Schutz vor fremden Änderungen gilt weiter für das Fenster zwischen frischem Lesen und Schreiben; eine ungültige Datei nach dem Update bleibt unangetastet.

## [4.114.13] - 2026-12-24

### Fixed — Cockpit nennt den Server überall „rennwienix“ (#1532)

- Der Hetzner-Server stand im Cockpit als „Server“ und als „rennwienix“, von einem Mac aus sogar doppelt in der
  Auslastung. Er erscheint jetzt je Liste genau einmal und heißt überall „rennwienix“: in der Auslastung, bei
  Sitzungen und Tickets und beim Starten eines Leitstands.
- Die Rechnerliste des Dirigenten bleibt unverändert; „Server“ ist dort weiter der interne Schlüssel.

## [4.114.12] - 2026-12-24

### Fixed — Cockpit: Zeilen der Rechnerübersicht überlagern sich nicht mehr (#1540)
- Die Zeilen der Tabelle „Auslastung der Rechner“ werden im scrollenden Behälter nicht mehr zusammengeschoben; zweizeiliger Zustand hat die nötige Höhe.

## [4.114.11] - 2026-12-24

### Fixed — Auslieferung mit älterem gh (#1495)

`scripts/ship.py` zieht den Zweig bei fehlendem `gh pr update-branch` (z. B. gh 2.45.0 auf dem Server) über `gh api -X PUT …/update-branch` auf den Hauptstand nach, statt mit `MERGED=no` abzubrechen.

### Changed — Leitstand fragt den PO nie nach Architektur (#1531)

- `core/agents/leitstand.md` und `docs/entscheidung-aufbau.md`: Bauteile, Steuerwege, Werkzeuge und „Freigabe“ einer Erprobung entscheidet der Leitstand als Tech Lead selbst; den PO nur nach seiner Anforderung fragen. Technische „PO gibt frei“-Tickets schließt der Tech Lead nach Beleg.

## [4.114.10] - 2026-12-24

### Fixed — Edit-Gate erkennt Python-Testdateien neben dem Code (#1519)

- `test_*.py` und `*_test.py` gelten in `phase5_tdd_red` als Testdateien; Hook-Ordner (`hooks/`) bleiben ausgenommen.

## [4.114.9] - 2026-12-24

### Fixed — Cockpit zählt arbeitende Sitzungen wie `sitzung-starten.sh` (#1521)

- Das Messskript zählt auf jedem Rechner selbst (`hc ls --json`, `hc get`): Sitzungen, die nur noch auf eine Hintergrund-Shell oder einen Teilagenten warten („… still running“), ruhen.
- Die Rechnerleiste zeigt „belegt“ = arbeitende Sitzungen; „voll“ erst, wenn arbeitende die Plätze füllen, mit Hinweis „N ruhen zusätzlich“.
- Ohne gemessene Zählung zählt das Cockpit wie bisher aus dem Fenster, mit derselben „still running“-Regel.

## [4.114.8] - 2026-12-24

### Fixed — „Klarstellungen“ in freigegebener Spec hält das Briefing gültig (#1500)
- `klarstellungen` und `clarifications` sind verschiebbare Spec-Abschnitte (`SPEC_MOVABLE_SECTIONS`); ein Nachtrag macht das PO-Briefing nicht mehr „veraltet“.
- Neue Tests `tests/test_klarstellungen_beweglich_1500.py` (AC-1 bis AC-3).

## [4.114.7] - 2026-12-24

### Fixed — Deutsche Fehlerzeilen gelten als rote Evidenz im TDD-Gate (#1518)
- `tdd_enforcement.py`: `FEHLER <Fall>` am Zeilenanfang und `N Fehler` (N ≥ 1) zählen als Fehler-Evidenz; `0 Fehler` nicht.

## [4.114.6] - 2026-12-24

### Changed — Start-Hinweis: nur das eigene Projekt (#1104)

- Der Start-Hinweis der neuen Herdr-App enthält die Anweisung, Sitzungen anderer Projekte weder aufzulisten noch zu lesen oder anzuschreiben, außer der PO nennt sie, samt einem auf den Repo-Ordner gefilterten `hc ls --json | jq …`.
- Der Repo-Ordner kommt aus `CLAUDE_PROJECT_DIR`, sonst aus dem Arbeitsordner; der Teil ab `/.claude/worktrees/` entfällt. Eine Anweisung, keine Sperre.
- Die Zeichengrenze des Start-Hinweises steigt von 600 auf 800.

## [4.114.5] - 2026-12-23

### Fixed — Selbst-Leeren nicht wegen einer Freigabe ohne Briefing blockieren (#1487)

- Im Auto-Modus ist ein Workflow in `phase3_spec` mit Spec, aber ohne registriertes PO-Briefing nicht mehr „PO ist dran“: der Endzustand lautet „⏳ Läuft noch: Claude schreibt das PO-Briefing“ statt „❗ Du: Freigabe der Spec“.
- Damit setzt die Herdr-App `openspec.turn` nicht mehr auf `du`, und der Stop-Hook von `herdr_kontext.py` leert den Kontext an dieser Phasengrenze wieder selbst.
- Mit registriertem Briefing ohne greifende Auto-Freigabe und im manuellen Modus wartet der Workflow wie bisher auf die Freigabe „approved“.

## [4.114.4] - 2026-12-23

### Fixed — Keine zweite Herdr-App auf den Macs des PO (#1514)

- `bash_gate` blockt auf macOS jeden Start einer weiteren Herdr-App („Testfenster“): `HERDR_APP_HOME=… herdr-app up|open|run`, `open -a Herdr` (auch `-na`, `-n -a`) und `…/Herdr.app/Contents/MacOS/Herdr` als Kommandowort, auch hinter `env` und `&&`. Die Meldung nennt den erlaubten Weg (`herdr-app check`, `herdr-app shot` vom laufenden Fenster); Override hebt die Regel nicht auf. Erwähnungen in Argumenten (`echo`, `grep`, Commit-Messages) und Linux bleiben frei.
- Leitstand-Rolle und `docs/bedienung.md` verbieten das Testfenster und nennen den Ersatzweg: falsche Ansicht → Beleg „ausstehend“, der Leitstand nennt es dem PO.

## [4.114.3] - 2026-12-23

### Fixed — Keine Übernahme von Tickets, die eine Sitzung auf einem anderen Rechner hält (#1503)

- `workflow.py start … --uebernehmen` (und `claim nachholen … --uebernehmen`) prüft vor der Übernahme die Terminals aller erreichbaren Rechner (lokal `hc ls`, dazu per ssh die Rechner aus `issue_claim.rechner`). Läuft die Sitzung noch oder ist ein Rechner nicht erreichbar, wird nicht übernommen; die Meldung nennt den Grund und bietet `--uebernehmen` nicht erneut an.
- Nicht prüfbare Einträge (Cloud, Terminal) werden erst übernommen, wenn sie seit 12 Stunden nicht aktualisiert wurden.
- `workflow.py handoff` überspringt Issues, die eine andere Sitzung hält (Eintrag am Issue oder Label `openspec.ticket`), und nennt sie in der Zeile `BELEGT=`.

## [4.114.2] - 2026-12-23

### Fixed — Lokale Zustandsdateien nicht mehr versioniert (#1515)

- `.claude/active_workflow`, `gate-events.jsonl`, `herdr_plan_pane.log`, `scheduled_tasks.lock` und `settings.local.json` waren versehentlich im Repo. Neue Worktrees erbten so einen fremden Workflow, und der Hauptordner ließ sich nicht nachziehen.

## [4.114.1] - 2026-12-23

### Fixed — Arbeiten in neuen Repos ohne ersten Commit möglich (#1499)

- In einem Repo mit `git init`, aber ohne Commit, sperrte die Worktree-Pflicht alle schreibenden Werkzeuge, obwohl dort keine Arbeitskopie (Worktree) angelegt werden kann. Der erste Commit konnte so nie entstehen. `session_singleton_guard.py` gibt solche Repos jetzt frei; mit dem ersten Commit gilt die Pflicht wie gewohnt.

## [4.114.0] - 2026-12-23

### Changed — Entscheidungskarten sind abgeleitet, nicht gespeichert (#1502)
- Eine Karte steht nur, solange ihre Grundlage jetzt wirklich auf den PO wartet (Live-Zustand der Sitzung bzw. des Leitstands); im Zweifel ist sie weg.
- `entscheidung.py ablegen --fuer`, neu `verwerfen`, `schliessen --wahl`; Wahl und „Keine davon“ im Cockpit wirken sofort, neuer Knopf „Keine davon“.
- Entfallen: 4-Stunden-Regel und `geprueft`-Stempel (`geprueft` bleibt als Befehl ohne Wirkung).

## [4.113.3] - 2026-12-23

### Added — Regeldatei für die automatische Einordnung neuer Issues (#704)
- `.github/einordnung.md` mit Regeln für Ort (`cloud`/`imac`/`server`), Art, Meilenstein und Epic; Verweis in `CLAUDE.md`.

## [4.113.2] - 2026-12-23

### Fixed — Cockpit lädt nach dem Einrichten neu, Übersicht bleibt brauchbar (#1490)
- `herdr_app_cockpit.py einrichten` und `herdr_app_projekte.py einrichten` schreiben zuletzt `main.js` an Ort und Stelle neu; die laufende Herdr-App lädt den Mod dadurch sofort neu.
- Die Projektliste der Übersicht behält mindestens 180 Punkt Höhe; Themenblock und aufgeklappte Rechner-Auslastung geben Höhe ab und rollen.
- Kopfzeile „N Epics beauftragt, noch ohne Sitzung“ statt „an keinem wird gearbeitet“.
- „Jetzt gerade“ nennt den Ticket-Titel statt abgeschnittener oder Arbeitskopie-Namen; Leitstand-Sitzungen zählen nicht als Arbeit.
- Die Fußzeile „Es arbeiten:“ bricht um, statt rechts abzuschneiden.

## [4.113.1] - 2026-12-23

### Fixed — Grüne Ampel gibt die Spec in jedem Modus selbst frei (#1497)
- `auto-approve` und die Ampel-Prüfung gelten auch im Modus manual; der PO tippt bei grüner Ampel kein `approved` mehr.
- `set-briefing` meldet die Spec bei grüner Ampel nicht mehr dem Leitstand; Texte (`30-write-spec`, Leitstand, PO-Briefer, `docs/bedienung.md`) ziehen mit.

## [4.113.0] - 2026-12-23

### Changed — „go“ ist keine PO-Freigabe mehr (#1491)

- `workflow.py auto-green` gibt GREEN in jedem Modus frei, auch im Modus manual; die Prüfkette (RED, Artefakt, Alter, FAILED/ERROR, Stop-Lock) bleibt gleich. Bei `AUTO_GREEN=human` behebt die Sitzung die Ursache selbst.
- `awaiting_human_approval` meldet in phase6 nie mehr „wartet auf PO“.
- `post_implementation_gate` sperrt nicht mehr wegen fehlendem „go“, in keinem Modus.
- `50-implement` Step 6, `bauen`, Leitstand-Auftrag, Cockpit-Freigabekarte und `docs/bedienung.md` fordern kein „go“ mehr an. Ein getipptes „go“ bleibt harmlos.

## [4.112.20] - 2026-12-23

### Fixed — Laufende Leitstände bekommen geänderte Regeln automatisch (#1488)

- Ein Leitstand behielt bis zu seinem Ende den Auftrag vom Start und bat deshalb nach einem Plugin-Update weiter den PO um `approved`. Der neue Hook `leitstand_auftrag.py` vergleicht den Startauftrag mit der aktuellen Rolle und weist bei Abweichung einmal je Sitzung und Textstand auf die neue Fassung hin, nach `/clear` und Komprimierung erneut.
- `docs/bedienung.md` sagt jetzt richtig, dass der Leitstand Specs mit `approved` freigibt.

## [4.112.19] - 2026-12-23

### Fixed — Themenblock verdrängt die Projektliste nicht mehr (#1490)
- Cockpit-Übersicht: Der Block „Mit dir zu klären“ / „Für dich entschieden“ ist nur so hoch wie seine Einträge (`overflow_y_scroll()` statt `overflow_y_scrollbar()`, Höchsthöhe 440); die Projektzeilen stehen wieder darunter.
- „Für dich entschieden“ zeigt nur noch Entscheidungen des Leitstands der letzten 24 Stunden (höchstens 5, neueste zuerst); Entscheidungen des PO und Themen ohne `entschieden_von` erscheinen nicht.
- `entscheidung.py schliessen` kennt `--von po|leitstand` (Vorgabe `po`) und schreibt `entschieden_von` ins Thema; ein anderer Wert ist ein Fehler ohne Wirkung. Die Leitstand-Anleitung nennt, wann `--von leitstand` gilt.

## [4.112.18] - 2026-12-23

### Fixed — Erledigte Themen verschwinden aus „Mit dir zu klären“ (#1489)

- `entscheidung.py pruefen` erledigt offene Themen, deren Ticket in GitHub geschlossen ist (Labels der Grundlage weg); der Takt von `leitstand_warten.py` und jedes `ablegen` rufen die Prüfung auf, fail-open.
- Neues Feld `geprueft` (gesetzt von `ablegen` und `entscheidung.py geprueft <schlüssel>`); das Cockpit zeigt ein offenes Thema nur, wenn es höchstens 4 Stunden ungeprüft ist.
- Die Wartemeldung nennt ein länger ungeprüftes Thema einmal je Prüfstand; die Leitstand-Anleitung schreibt den Abgleich bei Start, nach Wartemeldungen und vor jedem `ablegen` vor.

## [4.112.17] - 2026-12-23

### Fixed — Chronik-Dateien machen den Dialog-Nachweis nicht mehr ungültig (#1456)

- Neue Einstellung `adversary_coverage_gate.chronicle_paths` (Liste von Mustern relativ zum Repo, Standard leer): Ändert sich nach der Gegenprüfung nur eine dort benannte Datei wie `stand.md`, bleibt der Nachweis gültig und es wird keine Nachprüfung fällig.
- Code-Dateien sind nie ausgenommen, auch wenn ein Muster auf sie passt; eine gelöschte oder unlesbare Chronik-Datei macht den Nachweis weiter ungültig. Ohne Eintrag bleibt alles wie bisher.

## [4.112.16] - 2026-12-22

### Fixed — Test test_ac2_skript_nutzt_dieselbe_sperrregel rechnerunabhängig (#1483)
- Der Test stellt `zusatz` (echtes `hc machine ls`) ab; auf Rechnern mit `hc` kam sonst der Hostrechner dazu.

## [4.112.15] - 2026-12-22

### Fixed — Probelauf-Test hängt nicht mehr am Rechnernamen (#1481)
- `test_probelauf_cron_umgebung_genau_eine_nachricht` setzt `OPENSPEC_DIRIGENT_RECHNER=Server`; auf dem iMac galt sonst der Hostname als „iMac“ und der simulierte iMac-Ausfall griff nicht (nur Testcode).

## [4.112.14] - 2026-12-22

### Fixed — Cockpit zählt beantwortete Entscheidungen nicht mehr mit (#1480)

- Ein Leitstand, der nur auf eine laufende Arbeitssitzung desselben Tickets verweist („Tippe approved in die Arbeitssitzung zu #N“), erzeugt keine eigene Karte mehr; fragt die Arbeitssitzung wirklich, hat sie ihre eigene.
- Eine Freigabe, die der Hook schon angenommen hat („Freigabe gilt; die Umsetzung läuft in einer frischen Sitzung weiter.“), bleibt nicht mehr als offene Karte stehen, auch nicht über das Label `openspec.turn`.
- Ein lokaler Kurzbefehl wie `/reload-plugins` nach der Fußzeile verdeckt sie nicht mehr; die Fußzeile davor gilt weiter.

## [4.112.13] - 2026-12-22

### Fixed — Warte-Hinweis nennt nur Sitzungen, die der PO im Cockpit findet (#1478)
- `leitstand_warte_hinweis.py` hält eine Leitstand-Antwort an, die eine noch wartende Sitzung ohne Ticket (Label `openspec.ticket`, sonst `#N` im Namen) als Ort für die Freigabe nennt.
- Leitstand-Anleitung: Ort nennen, den der PO ohne Raten öffnet, sonst selbst freigeben (#1368) oder im Cockpit neu starten.

## [4.112.12] - 2026-12-22

### Added — Stop-Hook hält veraltete Warte-Hinweise des Leitstands an (#1459)

- Nennt eine Leitstand-Antwort ein Terminal als wartend, das nicht mehr wartet, wird die Antwort angehalten („wartet nicht mehr, Hinweis streichen“). Fail-open.

## [4.112.11] - 2026-12-22

### Fixed — `setup.py --plugin-mode` entfernt alte Hook-Einträge (#1445)

- Ein erneuter Lauf von `setup.py --plugin-mode` entfernt aus `.claude/settings.json` die wirkungslosen `${CLAUDE_PLUGIN_ROOT}/core/hooks/…`-Einträge früherer Einrichtungen (vor 4.108.3); leere Gruppen, Ereignisse und ein leerer `hooks`-Schlüssel fallen weg, eigene Hooks des Projekts und alle anderen Schlüssel bleiben (#1444).
- Die Datei wird nur noch geschrieben, wenn sich etwas ändert; ein zweiter Lauf lässt sie unverändert.

## [4.112.10] - 2026-12-22

### Fixed — Datei-Stempel gilt in /60-validate, kein zweiter Gesamtlauf (#1464)

- Der Datei-Modus von `qa_gate.py` schreibt `valid` und `code_sha256` in den Stempel.
- `workflow.py qa-stamp` akzeptiert einen Datei-Stempel, wenn `qa_gate.require_run` nicht `true` ist, die Ausgabe gültig war, die Ausgabedatei unverändert ist und der Code-Stand passt; mit `require_run: true` bleibt er abgewiesen.

## [4.112.9] - 2026-12-22

### Fixed — Freigabe nach Rücksprung übernehmen (#1465)

- Nach einem Rücksprung auf `phase3_spec` übernimmt `auto-approve` die alte PO-Freigabe, wenn die Spec überarbeitet wurde, ihr eingefrorener Teil (Ziele, Scope, Akzeptanzkriterien, sichtbarer Wortlaut) aber unverändert ist, auch im Modus manual. Das alte PO-Briefing wird wieder registriert, das Freigabe-Protokoll vermerkt „übernommen“ mit dem Hash des eingefrorenen Teils.
- Geänderter eingefrorener Teil oder unveränderte Spec: neue PO-Freigabe wie bisher.

## [4.112.8] - 2026-12-22

### Fixed — Wartepunkte nach dem Leeren kommen aus hc, nicht aus der Stand-Datei (#1466)

- Nach dem Leeren nennt der Auftrag Wartepunkte und offene Fragen an den PO aus der Stand-Datei als veraltet; sie werden nicht übernommen.
- Der Auftrag hängt den Abschnitt „Wartepunkte laut hc (jetzt)“ an: wartende andere Terminals desselben Projekts laut `hc ls --json` mit ihren `openspec.frage.*`-Labels (fail-open: „nicht ermittelbar“).
- Die Anweisungen zur Stand-Sicherung verbieten, Wartepunkte oder offene Fragen an den PO in den Stand zu schreiben.

## [4.112.7] - 2026-12-22

### Fixed — Spec-Vorlagen nennen die Notizdatei statt CHANGELOG und Versions-Bump (#1470)

- `templates/spec_template.md`: Definition of Done verlangt `changes/<Issue>-<kurzname>.md`; CHANGELOG und Version bleiben unberührt.
- `templates/spec_template_dashboard.md` und Abschnitt „Changelog“ beider Vorlagen: Hinweis auf die Notizdatei.

## [4.112.6] - 2026-12-22

### Fixed — Leitstand mit mehreren Repos (#1454)

- `openspec.projekt` darf eine kommagetrennte Liste sein; die Freigabe des Leitstands zählt für jedes genannte Repo.

## [4.112.5] - 2026-12-22

### Fixed — Leitstand-Vorlage wird bei jeder Plugin-Aktualisierung neu erzeugt (#1368)
- `plugin_refresh.py update` ruft nach der Aktualisierung `scripts/herdr_app_leitstand.py einrichten` der neuesten Installation auf; Vorlage und Agent-JSON bleiben damit auf dem Stand von `core/agents/leitstand.md`, auf jedem Rechner, den der Lauf erreicht.

## [4.112.4] - 2026-12-22

### Fixed — qa_gate --run: verirrter Traceback kippt keinen grünen pytest-Lauf (#1457)
- Hat das Gate den Lauf selbst mit Exit 0 beendet und die Ausgabe enthält eine echte pytest-Schlusszeile, entscheidet diese Zeile; ein `Traceback (` allein (z. B. aus einem Hintergrund-Thread eines Test-Servers) macht den Lauf nicht mehr rot. Exit ≠ 0, `N failed`, `N errors` und Ausgaben ohne Runner-Zusammenfassung bleiben rot.

## [4.112.3] - 2026-12-22

### Docs — Abfrage der Leitstand-Freigaben dokumentiert (#1368)
- `docs/bedienung.md`: feste `jq`-Abfrage und Erklärung des Freigabe-Protokolls (`by`, `evidence`, `reason`, `at`; aktive und archivierte Workflows).

## [4.112.2] - 2026-12-22

### Fixed — Auslegungsfragen der Gegenprüfung landen nicht mehr beim PO (#1458)
- Der Adversary meldet Spec-Auslegung als Befund „Spec-Klarstellung nötig“ (LOW), nicht als AMBIGUOUS.
- `/50-implement`: der Tech Lead klärt sie in „## Klarstellungen“ der Spec, die Gegenprüfung läuft einmal neu (zählt zum bestehenden Kontingent). AMBIGUOUS geht nur bei Produktumfang oder sichtbarem Verhalten an den PO.

## [4.112.1] - 2026-12-22

### Changed — Texte und Einstellungen des alten herdr bereinigt (#1387)

- Rollenbefehle `/bauen`, `/klaeren`, `/pruefen` schließen die eigene Sitzung nur noch mit `hc kill <eigenes Terminal>`.
- `/60-validate` und `/80-workflow` nennen beim Start der Folgesitzung nur noch den eigenen Arbeitsbereich, keinen Tab-/Split-Rückfall mehr.
- Der Start-Hinweis kennt nur noch neue Herdr-App oder gewöhnliches Terminal; der Zweig mit Befehlen des alten herdr ist entfernt.
- `config.yaml`: wirkungsloser Block `herdr.auto_clear` gestrichen, Kommentar zur Sidebar-Meldung ohne alten Befehl; Doku, Docstrings und Tests ohne `OPENSPEC_HERDR_AUTO_CLEAR`.

## [4.112.0] - 2026-12-22

### Added — Gesprächsansicht im Cockpit (#1394)

- „Öffnen ›“ in „Mit dir zu klären“ zeigt ein Thema auf der ganzen Bühne: Kopf mit „‹ Zu den Projekten“, Ticket, Leitstand und „Thema x von y“, darunter der ganze Verlauf (Leitstand links, PO rechts) mit allen Bildern an ihren Stellen.
- Ein Klick auf ein Bild zeigt es groß neben dem Dialog (420 Punkt), ohne Überlagerung; Bilder aus dem Themenordner holt die App einmal, auch von einem anderen Rechner per `hc exec` (höchstens 10 MB).
- Möglichkeiten und Textfeld schicken direkt an den Leitstand des Themas; die Eingabetaste schickt nur den getippten Text. Solange die Ansicht offen ist, ist die untere Eingabeleiste ausgeblendet.

## [4.111.1] - 2026-12-22

### Changed — Alte herdr-Zweige in Brücke, Workflow und Vorschlag entfernt (#1386)
- `herdr_bridge.py`: Aufrufe des abgeschalteten alten herdr (`run_herdr`, Sitzungs-Epic, Workspace/Tab-Schliessen) entfernt; Anzeige, Eigenkennung und Schliessen laufen nur noch über die neue App (`hc`).
- `workflow.py`, `next_suggestion.py`, `hook_utils.py`: kein Sitzungs-Epic und kein Workspace-Cache mehr; der Auftrags-Schlüssel hängt nur noch an `CLAUDE_CODE_SESSION_ID`.
- Dirigent-Code bleibt bis #1155 unverändert.

## [4.111.0] - 2026-12-22

### Changed — Übersicht zeigt offene Themen, Ansicht „Entscheidungen“ entfällt (#1380)

- Oben in der Cockpit-Übersicht steht „Mit dir zu klären“: je offenem Thema der Leitstände (#1379) eine Zeile mit Thema, Ticket, Wartezeit, den gleich gezeichneten Möglichkeiten samt Folge (die empfohlene nur mit „Empfehlung: <Grund>“) und „Nachfragen“; bei mehreren „Thema x von y“, ältestes zuerst.
- Ein Klick auf eine Möglichkeit schickt `[Thema <schlüssel>] Ich wähle: <Titel>` an den Leitstand; „Nachfragen“ stellt das Eingabefeld (#1257) auf ihn, vorbelegt mit `[Thema <schlüssel>] `.
- Darunter „Für dich entschieden“ (höchstens 5 Entscheidungen der letzten 7 Tage) mit „Anders machen“.
- Themen werden je Rechner mit laufendem Leitstand höchstens alle 15 Sekunden gelesen (lokal oder per `hc exec`); bei Fehlern bleibt der letzte Stand.
- Der Umschalter kennt nur noch „Cockpit“ (⌘1), „Klassisch“ (⌘2) und „Backlog“ (⌘3); „Antworten“ in „Jetzt gerade“ führt zum Thema des Tickets in der Übersicht, sonst in die Sitzung. Erneutes Einrichten (`herdr_app_cockpit.py einrichten`) stellt die Tasten um.

## [4.110.1] - 2026-12-22

### Removed — Alter Startweg (Arbeitsbereich, Tab, Split) des abgeschalteten herdr (#1385)
- `herdr_bridge._start_session` startet Sitzungen nur noch über die neue Herdr-App; ohne App-Ziel klarer Fehlschlag („keine Herdr-App“).
- Entfernt: `_ss_verified`, `_env_args`, `_ss_workspace`, `_ss_run_workspace`, `_ss_tab`, `_ss_split`. `_ss_field`, `_ss_done` und der Fernstart des Dirigenten bleiben bis #1155.
- Tests des alten Wegs entfernt oder auf die App-Attrappe umgestellt.

## [4.110.0] - 2026-12-22

### Added — Leitstand startet selbst, wenn eine Sitzung wartet (#1381)

- Neues Modul `core/hooks/leitstand_start.py sicherstellen`: läuft auf keinem Rechner (eigener und `~/.openspec/leitstand.json`) ein Leitstand des Projekts, startet es genau einen ohne Fenster (`hc run --bg --no-parent --keep` mit `openspec.rolle=leitstand` und `openspec.projekt=<repo>`) auf dem Rechner aus `sitzung-starten.sh --ort`. Claim je Projekt auf dem Zielrechner (120 s), Entprellung 60 s, kein Start bei nicht erreichbarem Rechner oder fehlender Agent-JSON.
- Der Stop-Hook `herdr_needs_you.py` ruft es losgelöst auf, wenn eine Sitzung wartet und selbst kein Leitstand ist; abschaltbar mit `OPENSPEC_LEITSTAND_SELBSTSTART=0`.
- Jede Entscheidung steht als Zeile in `~/.claude/openspec-leitstand/selbststart.log`; Anleitung und Leitstand-Rolle nennen den Selbststart.

## [4.109.1] - 2026-12-22

### Fixed — Test hc templates (Leitstand) auf dem Server (#1245)
- Ursache: Unter Linux legt `hc` Socket und Vorlagen nach `XDG_*` ab, nicht nach `HOME`; der Test fragte deshalb den echten Kern des Servers (leere Vorlagenliste). Der Test setzt jetzt eigene `XDG_*`-Ordner und beendet seinen Wegwerf-Kern am Ende.

## [4.109.0] - 2026-12-22

### Added — Herdr-App: Bilder zoomen, verschieben und durchblättern (#1448)
- Ctrl-/Cmd-Klick auf einen Bild-Dateipfad öffnet das Bild groß (Mod `openspec-bild`).
- Zoom per Pinch, Strg/Cmd-Scrollen und `+`/`−`/`0`, Ziehen zum Verschieben, ←/→ zum Blättern, Leiste mit Zähler und Zoomstand.
- Gilt auch für GitHub-Bilder aus #1311.

## [4.108.6] - 2026-12-22

### Fixed — qa_gate liest Versionsangabe `rc.39` nicht mehr als Exit-Code (#1441)
- `rc` zählt nur noch mit `=` oder `:` als Exit-Code; „1.0.0-rc.39“ in Testausgaben löst keinen Fehlalarm BROKEN mehr aus.

## [4.108.5] - 2026-12-22

### Fixed — Einrichten der Ticket-Spalte ändert die gewählte Ansicht nicht mehr (#1238)
- `herdr_app_leiste.py einrichten` und `herdr_app_projekte.py einrichten` schalten die Ansicht nur bei der ersten Einrichtung oder von „main“ um; ein Update lässt die gewählte Ansicht, wie sie ist.
- `herdr_app_projekte.py einrichten` bringt eine vorhandene Ticket-Spalte (`openspec-tickets`) mit auf den Stand.

## [4.108.4] - 2026-12-22

### Fixed — Leiste „Projekte“ ordnet Sitzungen außerhalb bekannter Ordner über ihr GitHub-Ziel zu (#1244)

- `openspec-projekte`: Sitzungen, die weder Label noch `rechner.json` noch ein Ordner unter dem Benutzerverzeichnis einem Projekt zuweist (z. B. `/opt/homeassistant`), stehen unter dem Repo aus `<Arbeitskopie>/.git/config` statt unter „Ohne Projekt“; ohne Ziel bleibt es dabei. Test: `tests/test_issue_1244_leiste_repo.py`.

### Removed — Altes Selbst-Schließen `handoff-cleanup-self` entfernt (#1384)

- `herdr_bridge.py handoff-cleanup-self`, `start_self_cleanup` und die Ausgabe `CLEANUP=` von `workflow.py handoff --start` sind weg.
- Fernstart per altem herdr (`--machine`) entfällt; `handoff` startet nur noch lokal oder auf dem MacBook per ssh.

### Fixed — Auslieferungen nacheinander (#1426)

- `scripts/ship.py --merge` bringt den PR-Zweig vor dem Merge auf den Stand der Basis
  (`gh pr update-branch`), wartet die CI erneut ab und mergt erst dann; höchstens 3 Runden,
  Ausgabe `UPDATED=<Runden>`. Wird der Merge abgelehnt, weil die Basis inzwischen weiterzog,
  folgt genau eine weitere Runde. Ist der Abstand zur Basis nicht abfragbar, wird wie bisher
  gemergt. So prüft der Release-Hilfszweig wieder genau den getesteten Stand (`SCOPE=short`).

## [4.108.3] - 2026-12-22

### Fixed — `setup.py --plugin-mode` überschreibt keine Projektdateien mehr (#1435)

- Plugin-Modus trägt in `.claude/settings.json` nur noch `enabledPlugins` ein (bestehende Datei bleibt sonst unberührt); die wirkungslosen `${CLAUDE_PLUGIN_ROOT}`-Hooks, die bei jedem Start einen Fehler meldeten, entfallen.
- Vorhandene `openspec.yaml`, `CLAUDE.md` und `docs/specs/_template.md` werden nicht mehr mit der Vorlage überschrieben. **Migration:** Projekte mit den alten Hooks in `.claude/settings.json` den `hooks`-Block von Hand entfernen (ein neuer Lauf lässt vorhandene Einstellungen stehen). Tests: `tests/test_setup_plugin_mode_schont_projektdateien_1435.py`.

## [4.108.2] - 2026-12-22

### Fixed — Cockpit: weitere genannte Tickets stehen oben in der rechten Leiste (#1300)

- Nennt eine Frage mehrere Tickets, steht die zweite Nummer mit Titel jetzt direkt unter dem ersten Ticket und nicht mehr unter dem langen Issue-Text, wo sie ohne Scrollen nicht zu sehen war.

## [4.108.1] - 2026-12-22

### Removed — Plan-Anzeige des alten herdr entfernt (#1383)
- Der Plan-Pane-Mechanismus (Fenster „Workflow“ neben Claude, `plan --watch`, `plan --open`, SessionEnd-Hook `plan-pane-close`, `herdr.plan_pane.enabled`/`ratio`, `scripts/e2e_plan_pane.sh`) entfällt; das alte herdr ist seit 18.12.2026 abgeschaltet. `workflow.py plan` (einmalige Ausgabe) und `herdr.plan_pane.machines` bleiben; die Modi `plan-pane` und `plan-pane-close` enden weiter still mit Exit 0.

## [4.108.0] - 2026-12-22

### Fixed — TAP-Direktive „# TODO“/„# SKIP“ an ok/not-ok-Zeile ist kein Platzhalter (#708)

- `tdd_enforcement._find_placeholder` schneidet die TAP-Direktive (`# TODO …`, `# SKIP …`) von `ok`/`not ok`-Zeilen ab, bevor es nach Platzhaltern sucht; ein echtes RED-Artefakt von `node --test` mit todo-Tests wird nicht mehr abgelehnt. Testname und andere Zeilen werden weiter geprüft.

### Fixed — Test hinterlässt keinen override_token-Zustand mehr (#840)
- `tests/test_selfexplaining_gates.py` importiert `override_token` vor den Patches; vorher blieb ein gepatchtes `find_project_root` im Modul-Cache und ließ `test_state_files_source_422`/`test_state_followups_425` im seriellen Lauf scheitern.

### Fixed — qa_gate zählt Wartezeit auf Rechnersperren nicht mehr als BROKEN (#879)
- Neu, optional: `qa_gate.start_signal: true`. Der Testbefehl legt `$QA_GATE_START_FILE` an, sobald seine Tests beginnen; davor zählt nur `qa_gate.wait_timeout` (Standard 21600 s), nicht `run_timeout`.
- Endet der Lauf vor dem Start (Exit != 0) oder läuft die Wartegrenze ab, meldet `qa_gate.py --run` „NICHT GELAUFEN“ (Exit 3) ohne BROKEN-Verdict und ohne Stempel. Echte Fehler und Hänger nach dem Start bleiben BROKEN.
- Ohne Opt-in unverändert.

### Fixed — keine eingecheckten `__pycache__`-Dateien mehr (#980)

- 19 versehentlich versionierte `__pycache__/*.pyc` (`core/hooks/`, `tests/`) sind aus dem Index entfernt; lokale Dateien bleiben. `.gitignore` nennt den Ordner schon, wirkt aber nicht auf bereits erfasste Dateien. Die Aussage im CHANGELOG 4.48.68 („entfernt“) stimmt damit erst jetzt.
- Neuer Test `tests/test_keine_pycache_im_index_980.py` hält sie draußen. Weder Hooks noch Plugin-Paket erwarten die `.pyc`-Dateien aus dem Repo (Suche ohne Treffer).

### Fixed — Test `test_ac1_only_added_lines_count_not_deleted` ist unabhängig vom Ordnerpfad (#1051)

- Ursache: Der Test prüfte `"100" not in blocked`; die Sperrmeldung enthält seit dem config.yaml-Hinweis den Ordnerpfad, in dem „100“ vorkommen kann (z. B. `/tmp/claude-1000/…`).
- Der Test prüft jetzt gezielt `"Produktiv 100/" not in blocked` neben der bestehenden Prüfung `"Produktiv 10/5"`; gelöschte Zeilen mitzuzählen bleibt rot.

### Fixed — Testläufe hinterlassen keine stundenlang laufenden Aufraeumer-Prozesse (#1052)

- Ursache: Übergabe-Tests starten `herdr_bridge.py handoff-cleanup[-self]` abgekoppelt (`start_new_session`); mit simuliertem herdr ruht die Vorgängerin nie, der Prozess beobachtet bis zu 12 h. Beendet wurde er nur im Teardown am Lauf-Ende (#1000); wird der Lauf per SIGTERM/SIGHUP (Zeitlimit, geschlossenes Fenster) oder SIGKILL abgebrochen, fehlt der Teardown und der Prozess bleibt als Waise (PPID 1) stehen.
- `tests/conftest.py`: Signalbehandlung beendet die eigenen Aufraeumer auch bei SIGTERM/SIGHUP; beim Start eines Laufs werden Aufraeumer aus abgebrochenen früheren Läufen beendet (Skript im Temp-Ordner der Läufe, älter als 2 h; jüngere gehören womöglich einem laufenden Lauf einer anderen Sitzung).
- Neuer Test `tests/test_aufraeumer_haengen_1052.py`.

### Changed — Nachprüfung ohne override (#1081)

- Nach dem zweiten BROKEN folgt genau eine enge Nachprüfung der behobenen Befunde („Auto-Nachprüfung der behobenen Befunde“, Claude führt sie selbst aus); `agent_spawn_gate` lässt diesen dritten Start ohne `override` zu. Betrifft ein Befund Produktumfang oder sichtbares Verhalten, fragt die Sitzung stattdessen den PO.
- Ab dem dritten BROKEN (oder einem anderen Urteil als BROKEN/VERIFIED nach zwei BROKEN) sperrt das Gate; die Meldung verweist auf die Entscheidung des Leitstands, ohne Leitstand an den PO in Alltagssprache. `override` bleibt allein das Wort des PO, keine Sitzung tippt es.
- Eine eigene Änderung nach VERIFIED (geprüfte Datei geändert oder ungeprüfte Code-Datei hinzugekommen) öffnet bei genau einem VERIFIED die Nachprüfung wie ein neuer Hauptstand (#1006); laufender Rebase, ungelöste Dateien oder fehlende Prüfbasis öffnen nichts.
- Regelwortlaut in CLAUDE.md („Adversary-Limit“), 50-implement, pruefen, Rollen- und Architektur-Doku angeglichen.

### Fixed — Grüne Ampel ohne offene Frage: keine Freigabe-Bitte an den PO (#1348)
- `auto-approve` = human bei grünem Briefing im Auto-Modus ergibt den neuen Schritt „Auto-Freigabe offen: Grund … beheben“ (Claude, ⏳, kein „Needs you“) statt „approved“ für den PO; rote Ampel und Modus manual bleiben beim PO.
- Die Meldung zu verworfenen Freigabe-Wörtern nennt das einschränkende Wort (z. B. „aber“).
- `30-write-spec` und Leitstand-Anweisung: bei grüner Ampel `auto-approve` statt Stichwort, „Keine offene Frage“-Hinweis im Modus manual.

### Fixed — Prüfgate erkennt deutsche Zusammenfassungen und Vitest (#1349, #878)
- `qa_gate.py` wertet Schlusszeilen wie `Selbsttest: 14 ok, 0 Fehler` und `41 Prüfungen bestanden, 0 fehlgeschlagen` sowie Vitest-Zusammenfassungen (`Test Files … passed`, `Tests … passed`) als grün aus; `auto-green` verlangt dafür kein Freigabewort mehr.
- Rot gewinnt immer: Zahl > 0 bei `fehlgeschlagen`/`Fehler`/`failed` oder eine Zeile `exit N` mit N ≠ 0 in der Testausgabe macht sie nie grün.

### Fixed — Ampel bleibt grün bei technischer Abweichung mit Tech-Lead-Freigabe (#1350)

- Der `po-briefer` setzt die Ampel nicht mehr auf rot, wenn eine rein technische Abweichung in der Spec unter „Abweichungen“ mit Begründung als vom Tech Lead bzw. Leitstand freigegeben steht. Rot bleibt bei Fachlichem, Produktivdaten, sichtbarer Wirkung oder fehlender Freigabe in der Spec.
- Auslöser: #90 (flash-u_ontologie) musste trotz reiner Technikentscheidung vom PO freigegeben werden.

### Added — Rechnerleiste im Cockpit ein- und ausklappbar, wild-server sichtbar (#1370)

- Die Auslastung der Rechner steht standardmäßig als eine Zeile mit farbigen Marken („iMac 2/4 frei“) in fester Reihenfolge iMac, MacBook Pro, Server, danach die übrigen; „Details“ klappt die Tabelle auf, ein Klick auf ihre Kopfzeile wieder zu. Die Wahl steht im Merker `openspec.leitstand` (`rechnerOffen`).
- Hinweise wie „5 ruhende belegen Plätze“ stehen ausgeklappt vollständig in einer zweiten Zeile; im schmalen Fenster (unter 760) heißt es „MB Pro“ und „weg“.
- `dirigent_auslastung.py` zeigt zusätzlich Rechner aus `hc machine ls`, die nicht in der Rechnerliste des Dirigenten stehen, mit den Plätzen aus ihrer eigenen `rechner.json` (höchstens 20 s je Rechner). Nur Anzeige: `dirigent_rechner.laden()` und `dirigent_messung.messen()` bleiben unverändert.

### Added — Cockpit-Übersicht: Projekte als Favorit, übrige hinter „N weitere Projekte“ (#1373)

- Jeder Projektblock trägt rechts im Kopf einen Stern (★/☆); sein Klick setzt oder löst den Favoriten (gespeichert unter `favoriten` in `openspec.leitstand`, am Gruppenschlüssel des Projekts).
- Mit mindestens einem vorhandenen Favoriten zeigt die Übersicht nur diese als volle Blöcke, darunter die gestrichelte Zeile „N weitere Projekte“ mit Hinweisen („N Fragen warten“, „N Sitzungen arbeiten“); ein Klick zeigt die übrigen als kompakte Einzeilen, „weniger zeigen“ verbirgt sie. Zifferntasten gelten nur den vollen Blöcken.
- Archivierte Repos erscheinen nirgends mehr (Liste, Zeile, Zahlen der Kopfzeile); ohne Archiv-Auskunft gilt keines als archiviert.

### Added — Alte Leitstand-Themen werden weggeräumt (#1396)
- `entscheidung.py ablegen` löscht entschiedene und erledigte Themen nach 30 Tagen wie alte Grundlagen; offene Themen bleiben unbegrenzt liegen.

### Docs — Backlog in der Bedienung nur noch einmal beschrieben (#1400)

- Doppelten Textteil im Cockpit-Absatz von `docs/bedienung.md` gestrichen.

### Fixed — Veröffentlichung staut sich nicht mehr bei dichter Merge-Folge (#1426)

- `release_notes.py scope` löst `--parent`/`HEAD~1` zur Commit-SHA auf, bevor es den Tested-Nachweis fragt. Bisher fand der Nachweis für den Text `HEAD~1` nie einen PR, der Hilfszweig `release/v*` fuhr deshalb immer die volle Suite (~14 min) statt des Kurzlaufs, und jeder Merge in dieser Zeit brach die Veröffentlichung ab.

### Fixed — Wackeltest test_ac2_private_user_images_ohne_token (#1427)

- Der Test suchte „gh “ im ganzen Protokoll; der zufällige Zwischenordnername (mktemp) endete sporadisch auf „gh“ und löste Fehlalarm aus (release-Lauf rot, Pflicht-Checks). Aufrufe werden jetzt nur am Zeilenanfang gezählt.

## [4.107.0] - 2026-12-21

### Added — Basiszweig in ship.py, Commands und Abgleich (#876)

- `scripts/ship.py` nimmt als PR-Basis `--base`, sonst den Basiszweig (`base_branch`) des zum Branch passenden Workflows, sonst den Default-Branch. Bei einer anderen Basis als dem Default-Branch wartet es nach dem Merge nicht auf eine Veröffentlichung und meldet das.
- Neuer Befehl `workflow.py base-ref [<issue-nr|name>]` gibt `BASE_REF=origin/<zweig>` aus (ohne Workflow oder Feld `origin/main`); `/60-validate` und `/70-deploy` lesen die Basis darüber.
- Der Abgleich (`reconcile`) sucht die Spec im Basiszweig des Workflows statt fest in `origin/main`.

## [4.106.1] - 2026-12-21

### Fixed — Test findet pytest auch bei umgebogenem HOME (#689)

- `test_fail_open_und_rueckfall` scheiterte auf Rechnern, auf denen pytest nur im
  Benutzerordner installiert ist. Der Unterprozess bekommt jetzt den Fundort von
  pytest mit. Nur Testcode.

## [4.106.0] - 2026-12-21

### Fixed — Abbruch entfernt die Übergabe-Datei (#752)

- `workflow.py abandon` und `workflow.py closed-elsewhere` entfernen jetzt wie `complete` die Übergabe-Datei `.claude/workflows/_handoff/<workflow>.md` des eigenen Workflows; sie bleibt nicht mehr als Waise liegen. Übergabe-Dateien anderer Workflows bleiben liegen, ein Fehler beim Entfernen hält den Abbruch nicht an.
- Doku zu `autonomy.handoff_each_phase`: jeder YAML-Wahrheitswert falsch (`false`, `no`, `off`) schaltet ab, nicht nur das Literal `false`.

### Fixed — Abgebrochener Fetch beim Sitzungsstart hinterlässt keine Reste mehr (#911)

- Läuft der Fetch des Sitzungsbanners in den Timeout, wird seine Prozessgruppe angehalten, ihre offenen `tmp_*`-Dateien unter `<git-common-dir>/objects` werden ermittelt (Linux `/proc`, sonst `lsof`), die Gruppe wird beendet und genau diese Dateien werden gelöscht.
- Fremde Reste und Dateien außerhalb von `objects` bleiben erhalten; lassen sich die offenen Dateien nicht ermitteln, wird nichts gelöscht. Das Aufräumen dauert höchstens rund 1 Sekunde.

### Changed — Ticket-Leiste zeigt das richtige Ticket oder den Projektstand (#1367)

- Herdr-App, Ansicht „Klassisch“: Die Leiste findet das Projekt über das GitHub-Ziel der Arbeitskopie, auch wenn `.git` ein Verweis (`gitdir:`) auf einen zweiten Arbeitsordner ist oder die Sitzung in einem Unterordner steht, auf jedem Rechner.
- Ohne GitHub-Ziel, Einstellung in `rechner.json` und bekanntes Repo fragt die App GitHub nicht mehr nach einem aus dem Ordnernamen geratenen Repo.
- Das Ticket kommt aus dem Label `openspec.ticket`, sonst aus Workflow, Zweig oder Sitzungsname (`#N`, `issue-N…`, `…-N`), jeweils nur, wenn es das Issue gibt; nach dem Workflow bleibt das zuletzt bearbeitete Ticket stehen.
- Leitstand-Sitzungen zeigen „Stand des Projekts“: „Wartet auf dich“, „Läuft“ und die Epics mit Balken.
- Ohne Ticket klappt die Leiste ohne Meldung und ohne „Ticket zeigen“ weg; ist GitHub nicht erreichbar, bleibt sie mit Meldung und letztem Stand stehen.

### Fixed — Leitstand-Themen: Nacharbeiten aus der Gegenprüfung (#1401)

- Automatische Eingaben (`<bash-input>`, `<bash-stdout>`, `<bash-stderr>`, `<local-command-…>`, `<Name> hook feedback:`) erscheinen im Thema nicht mehr als Aussage des PO.
- Die Bildsuche in Antworten ist auch bei einer offenen Klammer mit vielen Leerzeichen sofort fertig; Bilder mit Leerzeichen, Klammerpaar, Titel oder `<…>` im Ziel werden weiter erkannt.
- Lokale Bilder als `file://`-Adresse oder mit `%20` statt Leerzeichen werden ins Thema kopiert; ein Dateiname mit wörtlichem `%20` wird weiter gefunden.
- Nur das Leitstand-Terminal (Label `openspec.rolle=leitstand`) merkt sich Eingaben für `zuordnen`; liegengebliebene Merkdateien über der Aufbewahrungsfrist räumt `ablegen` weg.
- `beispiel#812` und `henemm/beispiel#812` ergeben eine Themenablage, `schliessen` findet sie mit beiden Schreibweisen; Tickets anderer Eigentümer bleiben getrennt.

### Fixed — Verteilen trotz belegter SSH-Weiterleitung, keine Kette von Folgeläufen (#1403, #1397)

- Das Verteilen auf andere Rechner scheitert nicht mehr, wenn deren SSH-Konfiguration eine schon belegte Weiterleitung fordert (#1403).
- Eine nicht löschbare Auftragsdatei startet keine Folgeläufe mehr (#1397).

## [4.105.1] - 2026-12-21

### Fixed — `ship-status` ohne Angabe beschreibt nur eigene Abläufe (#1133)

- Ohne aktiven Workflow und ohne Issue-Nummer oder Name nimmt `workflow.py ship-status` nicht mehr blind den jüngsten offenen Archiv-Ablauf, sondern nur einen eigenen: einen, der zum aktuellen Git-Zweig passt (Name oder vermerkte Issue-Nummer, auch wenn ihn eine andere Sitzung begonnen hat), sonst einen mit dem Besitzer-Vermerk der laufenden Sitzung (gleiche Sitzungskennung oder gleicher Claude-Prozess samt Boot-Kennung). Der Zweig geht dem Vermerk vor; auf `main`/`master`, losgelöst oder ohne Git zählt nur der Vermerk. Fremde Abläufe bleiben unberührt; dann Exit 1 mit dem Hinweis, Nummer oder Name anzugeben.
- Der Vermerk (`ship_owner`) entsteht beim Offen-Markieren der Auslieferung und bei jedem `ship-status`.
- `ship-status`, `deploy-status`, `waiting` und `endstate` mit Issue-Nummer finden einen Ablauf auch über die im Zustand vermerkte Nummer (`issue_number`, `issue`, `issue_claim.issue`); widerspricht sie der Nummer im Namen, gilt die vermerkte. Alte Zustände ohne vermerkte Nummer werden weiter über den Namen gefunden.

## [4.105.0] - 2026-12-21

### Fixed — Kurzbefehl findet den Befehlstext auch im Sammelordner (#650)

- Startet eine Sitzung ohne geladenes Plugin in einem Sammelordner mehrerer Repos, durchsucht der Kurzbefehl nach der bisherigen Suche auch die direkten Unterordner (ohne versteckte Ordner und Symlinks): genau ein Framework-Checkout gewinnt, sonst der gültige Pin-Cache der Konsumenten-Repos, wenn alle auf denselben Stand zeigen.
- Bei mehreren Fundstellen stoppt er mit `BEFEHLSTEXT FEHLT` und nennt die Kandidaten.
- Der Hinweis „Cache noch nicht bereit“ erscheint nur noch, wenn `.claude/cloud_bootstrap.py` tatsächlich vorliegt, und nennt deren Pfad.
- Die Kurzbefehle in `.claude/commands/` sind neu erzeugt.

### Added — Gespräch zum Thema beim Leitstand (#1379)

- `scripts/entscheidung.py ablegen` legt je Ticket und Thema eine Ablage an (`~/.openspec/themen/<schlüssel>/thema.json`, nur für den eigenen Benutzer lesbar) mit Möglichkeiten, Empfehlung und Verlauf; die Grundlage nennt den Themenordner (`thema_pfad`). Erneutes `ablegen` zum selben Thema ersetzt den Vorschlag, der Verlauf bleibt („Vorschlag geändert“), die Labels der vorigen Grundlage verschwinden. `--fuer <rechner>/<adresse>` bindet das Thema an die Wartestelle einer Arbeitssitzung.
- Neue Befehle `themen`, `zeigen <schlüssel>`, `schliessen --ticket … --thema … --satz …` (Satz als Kommentar am Ticket, Thema entschieden) und `zuordnen <schlüssel>` (Eingabe des PO ohne Marke und Antwort des Zugs kommen in den Verlauf).
- `herdr_needs_you.py`: eine Eingabe mit der Marke `[Thema <schlüssel>]` steht als Eintrag „PO“ im Verlauf; die ganze Antwort des Leitstands in einem Zug mit Marke oder `ablegen` als Eintrag „Leitstand“, lokale Bilder werden in den Themenordner kopiert.
- `leitstand_warten.py`: ein gebundenes Thema wird erledigt, wenn im Workflow zum Ticket nach dem Ablegen eine Freigabe des PO steht; wartet die Sitzung ohne diesen Beleg nicht mehr, nennt die Wartemeldung das Thema einmal.

## [4.104.4] - 2026-12-21

### Changed — Projekte in der Cockpit-Übersicht als eigene, gleich hohe Blöcke (#1371)

- Jedes Projekt steht in der Übersicht in einem eigenen Block mit Rahmen und großem Namen; eingeklappt immer genau zwei Epic-Zeilen fester Höhe und eine Fußzeile, damit alle Blöcke gleich hoch sind, auch ruhende.
- Die zwei Zeilen wählt `zweiZeilen()` in `modell.js`: beauftragt vor Frage vor arbeitender Sitzung, sonst die bisherige Reihenfolge; „Ohne Epic“ belegt die zweite Zeile.
- Fußzeile „Alle Epics sichtbar“, „+ 1 weiteres Epic“ oder „+ N weitere Epics“, bei verdeckten Fragen „· davon M mit Frage“; ein Klick klappt alle Epics auf, „weniger zeigen“ zu. Der Aufklapp-Pfeil ruhender Projekte entfällt.
- „Kein Epic offen“ steht in einem Block ohne Epics nur noch einmal.
- Noch nicht belegt: dass die Liste im echten Fenster genau einen Rollbalken hat und nichts abschneidet (AC-7, auch bei sehr schmalem Fenster). Das Ticket bleibt bis zu diesem Beleg offen.

## [4.104.3] - 2026-12-21

### Fixed — ship.py nennt gh das Zielprojekt, qa_gate schützt die Belegdatei (#1392)

- `scripts/ship.py` gibt jedem `gh`-Aufruf (auch `gh api`) `GH_REPO=<owner>/<repo>` aus der Push-Adresse von `origin` mit, wenn diese auf github.com oder ssh.github.com zeigt; ein zusätzliches Remote wie `upstream` lenkt `gh` nicht mehr ab. Andere Hosts, lokale Pfade und fehlendes `origin` bleiben wie bisher.
- Scheitert `gh pr create`, nennt die Meldung den eigentlichen Fehler ohne die irreführende Zeile `Warning: N uncommitted change(s)`.
- `qa_gate.py --run` bricht ab, wenn stdout oder stderr auf die Belegdatei `test-run-output.txt` umgeleitet ist, ohne den Testbefehl auszuführen oder einen Stempel zu schreiben; `/50-implement` Schritt 8d sagt das.

## [4.104.2] - 2026-12-21

### Fixed — Cockpit räumt nach beantworteter Entscheidung auf (#1345)

- Nach einer im Cockpit beantworteten abgelegten Entscheidung (zugestellt oder schon erledigt) löscht das Cockpit ihre Grundlage-Datei auf dem Rechner der Sitzung, nur den eigenen Pfad `<Kennung>.json`; ein gescheitertes Löschen ändert das Ergebnis nicht.
- Der gemerkte Eintrag der Grundlage im Cockpit wird dabei mit entfernt; Briefings zur Freigabe bleiben unberührt.

### Fixed — Neue Version kommt auch bei belegter Nachlade-Sperre an (#1358, #1372)

- Läuft beim Veröffentlichen noch ein älterer Nachlade-Lauf, beendet sich der neue nicht mehr still: er hinterlässt einen Auftrag (`~/.claude/openspec/plugin_refresh.rerun`), den der laufende Lauf in der nächsten Runde übernimmt (neu installieren, bei Bedarf neu auf die anderen Rechner verteilen, volle Wiederholzeit).
- Auf andere Rechner wird `plugin_refresh.py` aus der höchsten installierten Version kopiert statt aus dem Stand der ausliefernden Sitzung.
- Neues kurzes Protokoll `~/.claude/openspec/plugin_refresh.log` (Start, Installieren, Verteilen, Senden, Sperre; höchstens rund 64 KB).
- Titel-Trennlinie über der Eingabezeile zählt nur mit höchstens einem führenden Leerzeichen; eingerückte Entwurfszeilen gelten nicht mehr als Trennlinie (#1372). `herdr_kontext` erkennt die Titel-Trennlinie jetzt ebenso.

## [4.104.1] - 2026-12-21

### Fixed — Rechner-Auswahl in der Cockpit-Übersicht ist sichtbar (#1388)

- Wirkt die Auswahl aus der Auslastungstabelle, nennt die Überschrift den Rechner, die Kopfzahlen passen dazu, und oben steht, wie viele Projekte ausgeblendet sind, mit „← Alle Projekte“.

## [4.104.0] - 2026-12-21

### Changed — Fragen der Arbeitssitzungen gehen an den Leitstand (#1378)

- `herdr_needs_you.py` legt beim Warten die ganze letzte Antwort mit Ticketnummer und Thema in `~/.openspec/antworten/<Terminal>.json` ab (0600, Ordner 0700); neue Eingabe, Sitzungsende und Anhalten ohne Warten räumen sie weg. Die Statusmeldung bleibt ein Kurztext; die eigene „❗ Du:“-Zeile geht jetzt vor dem Standardsatz des Workflows.
- `leitstand_warten.py`: Die Wartemeldung nennt Rechner und Pfad der Antwortdatei. Das Projekt bestimmt der Wecker wie das Cockpit (Label `openspec.projekt`, sonst Haupt-Repo-Ordner, auch im Worktree); Sitzungen mit fremdem Projektlabel meldet er nicht.
- Cockpit: Läuft im Projekt ein Leitstand, erscheint die Karte einer wartenden Arbeitssitzung erst nach 15 Minuten (oder bei unbekanntem Wartebeginn) beim PO; `override`, „Test möglich“, Fragen des Leitstands und abgelegte Entscheidungen bleiben sofort sichtbar.
- `scripts/entscheidung.py ablegen` verlangt `--ticket` und das neue `--thema`; `--ohne-ticket` (#1297) wird mit Hinweis abgewiesen. Fehlermeldungen sagen, dass die Frage an den Leitstand zurückgeht.
- Leitstand-Anleitung: Antwortdatei ganz lesen, Technisches selbst entscheiden, nur Produktfragen an den PO, nie `AskUserQuestion` und kein nacktes `openspec.frage`-Label.

## [4.103.3] - 2026-12-21

### Fixed — Wächter-Dienst läuft mit dem richtigen Python (#462)

- `scripts/install_watchdog_service.sh` trägt das Python der Sitzung (`command -v python3`, überschreibbar mit `WATCHDOG_PYTHON`) in den launchd-Dienst ein statt `/usr/bin/python3` (3.9): unter 3.9 scheiterte der Import von `bash_gate.py`, der Wächter endete fail-open still und beendete nie etwas.
- Vor dem Eintragen prüft das Skript, dass dieses Python `bash_gate` laden kann, sonst bricht es ohne Dienst ab.
- Der Wächter-Pfad zeigt auf den Marktplatz-Ordner des Plugins (bei Updates mitgezogen) statt auf den versionierten Cache.

## [4.103.2] - 2026-12-21

### Fixed — Übergabe über Rechnergrenzen schließt die Vorgängerin wieder (#1382)

- Der Schließ-Befehl des Fernstarts setzt keine alten herdr-Variablen mehr, sondern übergibt den `hc`-Pfad des Quell-Rechners als `OPENSPEC_HC_BIN`.
- `handoff --close-prev` nutzt diesen Pfad, wenn per ssh keine eigene App-Sitzung erkannt wird, und beendet die belegte, ruhende Vorgängerin per `hc kill`. Ohne gültigen Wert bleibt alles wie bisher.

## [4.103.1] - 2026-12-21

### Fixed — Leeren mit Fortsetzung hängt nicht mehr an Phantom-Hintergrundaufgaben (#1178)

- Der Stop-Hook leert eine Bausitzung jetzt auch dann, wenn `background_tasks` nur fertige Aufgaben enthält oder laufende, die das aktuelle Gespräch nicht gestartet hat (Reste aus dem Gespräch vor `/clear`). Diese Einträge stehen im Fortsetzungsauftrag, ohne Kennung.
- Hintergrundbefehle und Teilagenten gelten nur als gestartet, wenn das Gesprächsprotokoll oder ein Teilagenten-Protokoll (`subagents/agent-*.jsonl`) ihren Start strukturiert belegt (Hintergrundbefehl, asynchroner Agent-Start, Fortsetzung per SendMessage). Bloße Erwähnungen, etwa im gesicherten Stand, in Fertigmeldungen oder in Befehlsausgaben, zählen nicht.
- Laufende Aufgaben des aktuellen Gesprächs halten das Leeren weiter auf, auch wenn ein Teilagent sie gestartet hat; ebenso laufende ohne Kennung oder bei unlesbarem Protokoll.
- Die Protokollzeile nennt Art, Status und Kennung der aufhaltenden Aufgaben (höchstens fünf), z. B. `Hintergrundbefehle laufen (shell/running/b7y5ugb30)`.
- Scheitert `hc keys /clear`, enthält die Protokollzeile Exit-Code und Fehlertext.

## [4.103.0] - 2026-12-21

### Added — Freigabe der Spec durch den Leitstand zählt (#1368)

- Schickt der Leitstand des Projekts `approved` (Nachricht genau `<hc from="X">approved</hc>`, X mit den Labels `openspec.rolle=leitstand` und `openspec.projekt=<repo>`), gibt das die wartende Spec frei, im Handbetrieb wie im Auto-Modus. Briefing, ADR, Spec-Inhalt, Satzbau und Verneinung sperren wie beim PO.
- Absender auf anderen Rechnern löst der Hook über `hc get`, die Maschinenliste oder die SSH-Ziele aus `~/.openspec/leitstand.json` auf, innerhalb des Hook-Zeitlimits.
- Abgelehnt wird mit Grund: fehlendes Label (samt `hc label`-Befehl), Leitstand eines anderen Projekts, unbekannter oder nicht erreichbarer Rechner. Text neben dem Umschlag oder ein weiterer Umschlag wirken nicht. `override`, `go`, `stop` und `new ui` vom Leitstand wirken nie.
- `approvals` nennt den Freigeber: `leitstand` mit Terminal oder `po`.
- Wartet eine Spec auf Freigabe (Handbetrieb nach `set-briefing`, Auto-Modus nach `AUTO_APPROVE=human`), bekommt der Leitstand des Projekts per `hc send` Spec, Briefing, Terminal und Antwortbefehl; Fußzeile, „Needs you“ und Cockpit zeigen dann ⏳ „Leitstand gibt die Spec frei“. Ohne erreichbaren Leitstand bleibt die Aufforderung an den PO; Sitzungen mit „Leitstand“ im Namen ohne Rollen-Label werden genannt.
- Agent-Definition des Leitstands: Spec und Briefing gegen das Ticket prüfen und selbst freigeben; an den PO nur offene Produktfragen, nie `override`.

## [4.102.0] - 2026-12-21

### Added — Freigabe-Karte im Cockpit zeigt das PO-Briefing (#1344)
- Wartet eine Anforderung auf `approved`, meldet die Sitzung den absoluten Briefing-Pfad im Label `openspec.briefing` (sonst leer).
- Die Freigabe-Karte zeigt darüber „Was gebaut wird“, „Sichtbare Änderung“ (falls vorhanden), „Fertig, wenn“ und „Bedenken“; „Ganzes Briefing zeigen“ / „Nur Zusammenfassung“ schalten auf den vollen Text ohne Kopfdaten um.
- Fehlt das Briefing, ist es leer oder antwortet sein Rechner nicht, nennt ein Satz den Grund; der Freigabe-Knopf bleibt benutzbar. Entscheidungskarten mit JSON-Grundlage (#1297) bleiben unverändert.

### Fixed — Ruhende Sitzungen mit langem Titel laden nach (#1358)

- Plugin-Nachladen erkennt die obere Trennlinie der Eingabezeile auch dann, wenn sie
  einen gekürzten Sitzungstitel trägt (`<Titel>… ─`). Solche Sitzungen galten bisher
  als „unklar“ und blieben auf dem alten Stand.

## [4.101.4] - 2026-12-21

### Fixed — Plugin-Aktualisierung aller Sitzungen läuft über die neue Herdr-App (#1358)
- `plugin_refresh.py` nutzt `hc` statt des abgeschalteten alten `herdr`: Sitzungen und Rechner kommen aus `hc ls`/`hc machine ls`, `/reload-plugins --force` geht per `hc keys` nur an ruhende Sitzungen mit leerer Eingabezeile, nie ins eigene Terminal.
- Rechner ohne installiertes Plugin werden übersprungen.

## [4.101.3] - 2026-12-20

### Changed — Kurze Arbeitsbereichs-Namen in der Herdr-App (#1073)
- Neue Bereiche heißen `#N <Titelanfang bis zum Doppelpunkt>` (Standard 16 Zeichen, `herdr.label_max`).
- Ein vom Nutzer gesetzter Bereichsname bleibt bei `handoff --same --start` erhalten.

### Fixed — Ticket-Leiste: Band „Älteres Ticket“ gelb hinterlegt (#1363)
- Das Band „Älteres Ticket (N von M)“ hat jetzt eine gelbe Fläche wie im gewählten Entwurf A (Gelb aus dem Theme, im dunklen Modus passend abgedunkelt); bisher nur ein schmaler Strich. Text und Knopf „Zur aktuellen Sitzung“ unverändert.

## [4.101.2] - 2026-12-20

### Changed — Fensterbeleg für die Epic-Zahl im Backlog (#1355)
- Bilder des echten Cockpit-Fensters zu Verschieben, Herausnehmen und Rückgängig samt GitHub-Ständen unter `docs/artifacts/backlog-fortschritt-1355/` (nur Doku).

### Fixed — Backlog: Epic-Zahl bleibt nach dem Neuladen richtig (#1355)
- Der Fensterbeleg zeigte: Direkt nach dem Speichern lädt das Cockpit neu, und GitHubs Summe je Epic hinkt dann einige Zeit hinterher, die Zahl sprang auf den alten Wert zurück („0 von 2 fertig“ bei 3 Teilen). `mitTeilen()` in `reihenfolge.js` setzt die Gesamtzahl deshalb aus den Erledigten und den frisch geladenen offenen Teilen zusammen. Test: `test_zahl_folgt_frischen_teilen_1355`.

## [4.101.1] - 2026-12-20

### Docs — Fensterbeleg Ticket-Verlauf (#1310)
- Helle Bilder der vier Zustände der Ticket-Leiste aus einem Wegwerf-Fenster der Herdr-App (docs/artifacts/ticket-verlauf-1310/).

### Fixed — Backlog: Fortschrittszahl der Epic-Zeile folgt Verschieben, Herausnehmen und Rückgängig (#1355)

- Nach Verschieben, Herausnehmen oder Rückgängig zeigte die Epic-Zeile im Backlog kurz die alte Zahl („0 von 2 fertig“ bei 3 Teilen), weil die sofortige Anzeige (`anwenden()` in `reihenfolge.js`) nur das Issue umhängte, die GitHub-Summe des Epics aber stehen ließ. Jetzt zählt `bewegen()` bei Epic-Wechsel das alte Epic um eins herunter und das neue um eins herauf; Umordnen im selben Epic ändert nichts. Nach dem nächsten Laden gilt wieder GitHubs Summe. Test: `test_fortschritt_folgt_verschieben_1355`.

### Fixed — Veröffentlichung und Testlauf hängen nicht mehr ohne Zeitgrenze (#1357)
- `release_notes.py wait-checks`: jeder `gh`-Aufruf endet spätestens mit der Restzeit der Frist; abgelaufene Frist meldet `CHECKS=timeout` mit Klartext auf stderr.
- CI-Job `tests`: `timeout-minutes: 25` und `pytest-timeout` (`--timeout=300` je Test), ein hängender Test macht den Lauf rot statt endlos.

## [4.101.0] - 2026-12-20

### Added — Ticket-Verlauf in der Ticket-Leiste (#1310)

- Die Leiste „Ticket dieser Sitzung“ der Herdr-App hat links oben „←“ (Zurück) und „→“ (Vorwärts) und blättert durch die zuletzt gezeigten Tickets (höchstens 50); mit Fokus in der Leiste auch per Pfeil links/rechts.
- Zurückgeblättert folgt die Leiste der Sitzungswahl nicht und zeigt das gelbe Band „Älteres Ticket (N von M)“ mit „Zur aktuellen Sitzung“.

## [4.100.1] - 2026-12-20

### Changed — Fensterbeleg für Backlog-Reihenfolge (#1266)
- Bilder des echten Cockpit-Fensters zu Umordnen, Zuordnen, Verschieben, Herausnehmen, Rückgängig, Fehlerfall und gleichzeitiger Änderung unter `docs/artifacts/backlog-reihenfolge-1266/` (nur Doku, kein Code).

## [4.100.0] - 2026-12-20

### Added — Backlog: Reihenfolge festlegen und Epics zuordnen (#1266)
- Im Backlog des Cockpits lassen sich Issues und Epics umordnen: Ziehen, ⌥↑/⌥↓ oder rechts „↑ Höher“, „↓ Tiefer“, „Ganz nach oben“; mit Filter ist nur das Umordnen gesperrt.
- Issues lassen sich einem Epic desselben Projekts zuordnen oder herausnehmen: Ziehen oder Taste E „Epic zuordnen“; „Rückgängig ⌘Z“ nimmt die letzte Änderung zurück.
- Der Vorschlag fürs nächste Ticket nimmt zuerst, was im Backlog oben steht (Reihenfolge vor Priorität); ohne gespeicherte Reihenfolge bleibt er wie bisher. Der Leitstand startet in dieser Reihenfolge.

## [4.99.0] - 2026-12-20

### Added — Cockpit-Übersicht: Landkarte links, Leiste „Jetzt gerade“ rechts (#1334)
- Das Cockpit zeigt links alle Projekte und Epics mit der Marke „beauftragt“, „1 Frage“, Fortschrittsbalken und der Zahl arbeitender Sitzungen; oben steht, wie viele Epics beauftragt sind und an wie vielen gearbeitet wird.
- Rechts steht immer die Leiste „Jetzt gerade“ (Braucht dich, Läuft gerade, Als Nächstes, Heute fertig, „Anderswo“); bei Auswahl eines Projekts oder Epics zeigt sie nur dessen Teil. Esc und „‹ Zurück · esc“ gehen eine Stufe zurück.
- Entfällt: Zahlenkacheln samt Kennzahlen-Filter und die alte Schublade.

## [4.98.1] - 2026-12-20

### Fixed — Richtigstellung zum Veröffentlichungsschlüssel (#1326)

- Spec und Briefing nennen jetzt: Der Schlüssel schiebt den Versions-Commit nach grünen Pflichtprüfungen auch auf `main` (zuvor stand dort „nur Hilfszweig“).

## [4.98.0] - 2026-12-20

### Changed — Versionen entstehen erst bei der Veröffentlichung (#1326)
- Jede Änderung bringt nur noch eine eigene Notizdatei `changes/<Issue>-<kurzname>.md` mit (`bump: patch|minor|major` plus CHANGELOG-Block); Versionsnummer, CHANGELOG-Kopf und erzeugte Dateien mit Versionsnummer fasst kein PR mehr an. Damit entfällt der Konflikt, wenn mehrere Auslieferungen gleichzeitig fertig werden, und mit ihm der wiederholte Testlauf.
- Neu `scripts/release_notes.py`: `build` führt alle Notizen zu genau einer Version zusammen (höchste Stufe gewinnt, Blöcke nach Issue-Nummer, gefüllter `[Unreleased]`-Text zieht mit, Datum des Elterncommits in UTC, `plugin.json`, README, `CLAUDE.md`, `skills/` und `.claude/commands/` ziehen mit) und löscht die Notizen; `plan` wählt alten Weg, Notiz-Weg oder nichts.
- `release.yml`: Eine noch nicht veröffentlichte Version auf `main` (PR nach altem Muster) wird wie bisher veröffentlicht. Liegen Notizen vor, schiebt der Lauf den Versions-Commit per Deploy Key (`RELEASE_DEPLOY_KEY`) auf `release/v<x.y.z>`, wartet auf die Pflicht-Checks, schiebt ihn ohne Zwang auf `main`, setzt Tag und Release und löscht den Hilfszweig. Ist `main` inzwischen weiter, endet der Lauf grün ohne Push; Checks rot, Zeitüberschreitung oder fehlender Schlüssel lassen `main` und Tags unberührt und enden rot.
- `ci.yml`: Auf `release/**` laufen nur die versionsabhängigen Tests, wenn der Elterncommit den Tested-Nachweis hat und ein Nachbau exakt denselben Baum ergibt; sonst die volle Suite.
- `release_check.py --pr-gate` prüft das Notizformat und meldet Notiz plus eigenen Versions-Bump im selben PR als rot. `ship.py --merge` wartet bei einem PR mit Notiz bis zu 40 Minuten auf die Veröffentlichung und meldet `RELEASE=yes` oder `RELEASE=pending`, erst danach werden Hauptordner und Plugin-Stände aktualisiert.

## [4.97.3] - 2026-12-20

### Added — Cockpit: Entscheidungskarte zeigt Vorschaubilder (#1343)

- Bilder der Entscheidungskarte (GitHub-`blob`/`raw`-Adresse) erscheinen als Vorschau; ein Klick öffnet sie groß im Bild-Dialog aus #1311. Lädt ein Bild nicht, bleibt die Titelkachel mit Browser-Link (F7 aus #1297).
- `issue.js`: `bildVon(url)`; `main.js`: `kartenBild`. Keine neuen Dateien, kein neues Einrichten nötig.

## [4.97.2] - 2026-12-20

### Added — Cockpit: Hineinzoomen in Projekt und Epic (#1317)
- Drei Stufen im Cockpit: Übersicht, Projekt (Epics mit Fortschritt, Fragen, laufenden Sitzungen), Epic (Issues mit Stand und Wer arbeitet daran). Brotkrume und Esc gehen eine Stufe zurück. `modell.js` liefert je Epic die Issue-Zeilen mit Stand und Phase.

## [4.97.1] - 2026-12-20

### Fixed — Cockpit einrichten brach seit 4.97.0 ab (#1297)
- `herdr_app_cockpit.py einrichten` kopierte `karte.js` und `grundlage.js` nicht mit, der Import in `main.js` scheiterte. Beide stehen jetzt in der Dateiliste; neuer Test: jede Datei des Mod-Ordners steht in der Liste.

## [4.97.0] - 2026-12-20

### Added — Entscheidungskarte mit Grundlage im Cockpit (#1297)
- `scripts/entscheidung.py ablegen`: Claude legt zu einer Frage die Grundlage ab (Heute, Danach, Was wegfällt, Möglichkeiten mit Folge, Empfehlung mit Grund, Tickets, bei Gestaltung Bilder) unter `~/.openspec/entscheidungen/<id>.json` und setzt die Labels `openspec.frage.<id>` und `openspec.grundlage.<id>`; lehnt Unvollständiges, mehr als eine Frage, ungültige id/URL ab und räumt Dateien über 30 Tage weg.
- Cockpit: `grundlage.js` und `karte.js` (rein, testbar) zeigen die Karte; fehlt die Grundlage, erscheint der Kasten „Hier fehlt die Grundlage.“ mit „Grundlage anfordern“ und „Trotzdem antworten“; rechts „Betroffene Tickets“. Eine Antwort leert beide Labels. Bilder öffnen nur http(s)-Adressen.
- Offen als Folge-Issue: Freigabe-Karte, Bilder vergrößern, Aufräumen nach der Antwort.

## [4.96.15] - 2026-12-20

### Fixed — Cockpit: Auslastung auf dem MacBook Pro (#1336)
- Das Messskript liest `vm.loadavg` mit `LC_ALL=C`, die Auswertung nimmt auch ein Dezimalkomma; `eigener()` erkennt den Rechner am Rechnernamen, wenn die (aus Sicht des Servers geschriebene) Liste ihn nennt; der Server wird von einem Mac aus per `ssh rennwienix` gemessen. Auf dem Server unverändert.

## [4.96.14] - 2026-12-20

### Fixed — Cockpit: „Entscheidungen“ stürzt bei offener Frage nicht mehr ab (#1335)

Zwei Methoden hießen `karte`; die Epic-Karte heißt jetzt `epicKarte`. Neuer Test gegen doppelte Methodennamen in den Cockpit-Dateien.

## [4.96.13] - 2026-12-20

### Added — Cockpit: Auslastung der Rechner (#1262)
- Neue Tabelle im Cockpit-Fuß: je Rechner Plätze, Prozessor, Speicher, Sitzungen (arbeiten/wartet/ruhen) und Zustand frei/voll/ausgelastet; nicht erreichbare Rechner grau mit letztem Stand; Klick filtert nach Rechner. Messung durch das neue `core/hooks/dirigent_auslastung.py` (gleiche Sperrregel wie `--ort`), Anzeige in `auslastung.js`; ohne Messung bleibt die bisherige Zahlenzeile.

## [4.96.12] - 2026-12-20

### Fixed — Fertige Sitzung schließt sich auch ohne Auftrag und ohne Registereintrag (#1247)
- `herdr_selbst_schliessen.py`: Der Hook merkt sich beim Prompt die Nummer direkt hinter `/00-intake` je Terminal (mit Erzeugungszeit, neu vergebene Kennungen erben sie nicht; beim Entfernen gelöscht). Zum Schließen zählen Auftrag und diese Nummer, das Sitzungsregister nur als Rückfall. Offenes Issue, Workflow nicht fertig oder Fortsetzung per `/clear` bzw. `handoff --same` schließen weiterhin nichts.

## [4.96.11] - 2026-12-20

### Fixed — `/klaeren` startet ohne überflüssigen Intake-Hinweis (#1241)
- Der Startbefehl im Befehlstext gibt das Kriterium aus der Einordnung als `--begruendung` mit. Der Hinweis aus #1215 erscheint damit nur noch, wenn die Begründung wirklich fehlt.

## [4.96.10] - 2026-12-20

### Fixed — Leitstand mit Plugin-Kennung wird nicht mehr von der Worktree-Pflicht blockiert (#1309)
- `session_singleton_guard.py`: `agent_type` `agent-os-openspec:leitstand` (so setzt Claude Code die Kennung bei Plugin-Agenten, per Probe belegt) gilt wie `leitstand` als Leitstand-Hauptsitzung, weiterhin nur ohne `agent_id`; Namen, die nur auf `leitstand` enden, bleiben gesperrt.

## [4.96.9] - 2026-12-20

### Fixed — `ship.py` liefert ohne Workflow aus, wenn der PR-Text einen Schließ-Vermerk trägt (#1304)
- Passt kein Workflow mit Issue-Nummer zum Branch, zählt ein ausdrücklicher Vermerk (`Closes #<N>`, auch `Fixes`/`Resolves`) im PR-Text. Aus dem Branch-Namen wird weiterhin nichts geraten (#912).
- Wird nicht gemergt, nennt die Meldung den tatsächlichen Grund: Ergänzung fehlgeschlagen, PR-Text nicht lesbar oder kein Vermerk vorhanden.

## [4.96.8] - 2026-12-20

### Fixed — Abgleich des Hauptordners meldet nicht mehr fälschlich „ungespeicherte Änderungen“ (#1106)
- Läuft gleichzeitig ein zweiter Abgleich mit Fast-Forward, zeigt `git status` kurz gestagte Dateien (Index neu, `HEAD` noch alt). `_blocker` misst eine schmutzige Antwort jetzt bis zu viermal im Abstand von 0,2 s nach; nur dauerhaft schmutzige Ordner blockieren weiter. Das behebt das Flackern von `test_concurrent_sync_ends_consistent` (macOS und Linux-CI); der Test selbst ist unverändert.

## [4.96.7] - 2026-12-20

### Added — Herdr-App: Bild-Links aus GitHub-Issues in voller Größe (#1311)
- Neuer Mod `openspec-bild`: Ein Ctrl/Cmd-Klick auf einen Bild-Link (`github.com/user-attachments/assets/…`, `private-user-images.githubusercontent.com/…`, `github.com/<owner>/<repo>/assets/…`) öffnet das Bild in einem Dialog, so groß wie das Fenster erlaubt und nie größer als seine Pixel; Esc oder ein Klick schließt. Andere Links bleiben beim Browser. Scheitert das Laden, öffnet der Browser wie bisher, dazu die Meldung „Bild nicht geladen“.
- Laden per Shell: `gh auth token` geht nur über eine Pipe als Kopfzeile an `curl` und nur an `github.com`; das Bild liegt unter festem Namen in `<App-Ordner>/cache/openspec-bilder/`, die Maße kommen von `sips`. Fehler hinterlassen keine halbe Datei.
- Einrichten: `python3 scripts/herdr_app_bild.py einrichten`; `entfernen` nimmt es zurück.

## [4.96.6] - 2026-12-20

### Changed — Entscheidungen an den PO tragen ihren Inhalt selbst (#1315)
- Gemeinsamer Aufbau (Heute, Danach mit Beispiel, Wegfall, Möglichkeiten mit Folge, Empfehlung) in `docs/entscheidung-aufbau.md`; Leitstand, po-briefer und Freigabe-Ausgabe nutzen ihn, die ❗-Zeile nennt die Sache statt „so“.
- Briefing: optionaler Abschnitt „Sichtbare Änderung“ (eigene Grenze 130 Wörter); alte Briefings bleiben gültig. Keine neue Sperre.

## [4.96.5] - 2026-12-20

### Changed — Cockpit: rechte Ansicht nach Epics (#1314)
- Die rechte Ansicht der Herdr-Cockpit-App zeigt je Epic eine Karte mit Unter-Epic-Sitzungen und offenen Fragen.

## [4.96.4] - 2026-12-20

### Fixed — Neuer Dirigent: ausgeliefertes, noch offenes Issue läuft nicht mehr nach 15 Minuten neu an (#1306)

`_nach_lieferung` startet nur noch dann einen neuen Klären-Schritt, wenn die Abnahme das Issue nach der Lieferung wieder geöffnet hat (Marker „Abnahme: wieder geöffnet“ jünger als `ship_at`); „noch offen“ allein reicht nicht mehr.

## [4.96.3] - 2026-12-20

### Fixed — Übergabe: Nachfolgerin im eigenen Bereich, Ausgabe nennt das Schließen (#1312, #1218)
- Läuft die Übergabe ohne `herdr-app` über `hc run`, bekommt die Nachfolgerin eine frische Kennung `herdr.space=sp<32 hex>`: eigener Eintrag in der Seitenleiste, und das Schließen des Bereichs der Vorgängerin beendet sie nicht mehr mit. Vorher erbte sie den Bereich der Vorgängerin (oder gar keinen).
- `handoff --same --start` gibt bei `STARTED=yes` je Weg eine Zeile `SCHLIESSEN=` aus: Fortsetzung im selben Terminal (/clear) = nichts schließen (auch kein `hc kill`); neues Terminal = nur das eigene per `hc kill $HC_TERMINAL_ID`, nie den ganzen Bereich schließen.

## [4.96.2] - 2026-12-20

### Fixed — Abschlusszeile schiebt den Folgeauftrag nicht mehr an den PO (#1202)
- `workflow.py endstate`: „✅ Erledigt: …“ nennt den PO nie als Ausführenden von `/clear` oder `/00-intake`; mit Vorschlag steht dort „Als Nächstes startet die Sitzung #M selbst (<Grund>).“
- `/60-validate` und `docs/befehle/60-validate.md`/`fusszeile.md`: bei Vorschlag startet die Sitzung den Folgeauftrag selbst (`ZIEL=keins`: Grund melden).

## [4.96.1] - 2026-12-20

### Fixed — Abschluss ohne Auslieferung gibt die Belegung frei (#1184)
- Ein Workflow ohne Auslieferung (z. B. `no_build_reason`) lässt nie ein `ship-status done|skipped` folgen; sein Eintrag am Issue blieb nach `complete` bzw. `phase phase8_complete` für immer auf „aktiv“. Beides gibt die Belegung jetzt selbst frei. Mit Auslieferung bleibt es wie bisher (Freigabe bei `ship-status`).

## [4.96.0] - 2026-12-20

### Added — Cockpit zeigt Epics unter dem Projekt, Balken selbsterklärend (Teil 1, #1282)
- Übersicht nach Entwurf A: je Projekt eine Zeile pro Epic mit „<f> von <g> fertig“ und Balken (`balken()`, Zählung wie im Backlog, Unter-Epics eingerückt); höchstens drei Epics je Projekt (aktive zuerst, Epics mit Frage oder Arbeit immer), Rest hinter „+ n weitere Epics“; ruhende Projekte auf einer Zeile; „Ohne Epic“ ohne Balken; Legende dauerhaft unten, Balken-Hilfetext im Klartext. Das Wort „Epic“ ersetzt „Vorhaben“ in der Oberfläche. Rechte Ansicht folgt mit #1314.

## [4.95.0] - 2026-12-19

### Added — Backlog: Auswertung folgt der Auswahl, Fortschritt als Balken (#1290)
- Im Backlog zeigt die Auswertung oben (Kacheln mit Priorität, Art, Alter, Stand) immer die Auswahl: nichts gewählt = alle Projekte, sonst das angeklickte Projekt, Epic (samt Unter-Epics) oder Issue (dann sein Epic, ohne Epic sein Projekt). Darüber steht die Zeile „Alle Projekte › Projekt › Epic“ mit anklickbaren Gliedern, dazu „← Alle Projekte“ und Esc. Die Liste bleibt unverändert, ein Klick auf ein Projekt filtert sie nicht mehr; der Filter bleibt beim Wechsel gesetzt.
- Jede Epic-Zeile zeigt einen durchgehenden Balken (grün fertig, gestreift in Arbeit, grau offen) mit „<f> von <g> fertig“; Unter-Epics zählen über ihre Teile mit. Neu: `balken.js` (rein, auch für #1282) und `auswahl()`/`fortschritt()` in `backlog.js`; `balken.js` kommt bei der Einrichtung mit (erneut einrichten). Hinweise „unvollständig geladen“ erscheinen nur für die gezeigte Auswahl.

## [4.94.1] - 2026-12-19

### Fixed — Leitstand leert sich auch bei laufenden Hintergrundbefehlen (Refs #1178)
- `herdr_kontext.py stop`: Hintergrundbefehle verhinderten bei jeder Sitzung stillschweigend das Leeren. Jetzt wartet nur noch eine Bausitzung (laufende Tests); der Leitstand leert, die laufenden Befehle stehen im Fortsetzungsauftrag („nur fehlende neu starten“). Wie `/clear` Hintergrundbefehle behandelt, belegen Berichte widersprüchlich (anthropics/claude-code#32052, #54658, #44357), daher diese Absicherung.
- `prompt`: Systemmeldungen (`<task-notification>`, `<system-reminder>`, Meldungen anderer Sitzungen) setzen keine neue Marke mehr und entwerten einen gesicherten Stand nicht; echte Eingabe des PO weiterhin.
- Jedes Nicht-Auslösen schreibt einmal je Anlass eine Zeile ins Protokoll `~/.openspec/kontext.log`.

## [4.94.0] - 2026-12-19

### Added — Dirigent startet Schritte als eigene Herdr-Sitzungen (#1159)
- Neues Modul `dirigent_herdr_schritte.py`: der Dirigent startet Klären, Bauen und Prüfen je als eigene Herdr-Sitzung mit frischem Kontext (Schritt-Befehle `klaeren`, `bauen`, `pruefen`, Anleitung `docs/dirigent.md`, `docs/befehle/rollen.md`).

## [4.93.4] - 2026-12-19

### Fixed — Entscheidungskarte erkennt das in der Frage genannte Ticket (#1300)

- Hat eine Sitzung (etwa ein Leitstand) kein eigenes Ticket, gilt das in der Frage genannte `#N`; bei mehreren stehen alle rechts (das erste mit allen Angaben, die weiteren mit Nummer und Titel). Gilt für Rückfragen mit Auswahl, „❗ Du“-Zeilen und abgelegte Entscheidungen. Ohne Nummer bleibt der Hinweis „gehört zu keinem Issue“.
- Antworterklärungen erscheinen vollständig, auch wenn sie über mehrere Bildschirmzeilen umbrochen sind; Trennlinie, nächste Antwort und Bedienhinweis gehören nicht dazu.

## [4.93.3] - 2026-12-19

### Fixed — Der Leitstand leert sich selbst, ohne Entscheidungen zu verlieren (Refs #1178)
- Der Leitstand (`openspec.rolle=leitstand`) leert seinen Kontext auch, wenn er auf eine Entscheidung des PO wartet („❗ Du: …“, `blocked` der App). Ein echter Dialog von Claude Code hält das Leeren weiter auf, ebenso das Warten bei allen anderen Sitzungen.
- Ist eine Entscheidung offen, kommen die letzte Antwort an den PO (wörtlich) und die Labels `openspec.frage.*` in den Stand. Der Auftrag nach dem Leeren sagt: nicht selbst entscheiden, Frage als letzte Zeile „❗ Du: …“ wiederholen, auf die Antwort warten.
- Ein Stand gilt nur, wenn er nach der letzten Eingabe geschrieben wurde, und nur für einen Versuch. Nach jedem Fehlschlag fragt das nächste Zugende neu nach.
- Meldet `hc keys enter` einen Fehler, wartet der Helfer trotzdem auf `SessionStart` (source=clear) und sendet dann den Auftrag; sonst nimmt er `/clear` zurück. Fehlertext und Exit-Code von `hc` stehen im Protokoll. `hc send` wird nur bei Exit 9 (blocked) mit `--force` wiederholt.
- Text in der Eingabezeile: keine Taste, weiter beobachten, leeren, sobald die Zeile leer ist. Eine Ersatzsitzung startet erst nach 10 Minuten unverändertem Text (`OPENSPEC_KONTEXT_RUHE`) und nie bei offener Entscheidung. Die Übergabe merkt sich die Terminal-ID der Ersatzsitzung und gilt nur, solange diese lebt. Eine Eingabe in der alten Sitzung hebt sie auf, und die Ersatzsitzung erfährt, dass sie nicht mehr zuständig ist.

## [4.93.2] - 2026-12-19

### Fixed — Platzhalter „Ohne Projekt“ ersetzt im Backlog keinen Projektnamen mehr (#1244)
- Das Cockpit merkt den Platzhalter nicht mehr als Projektnamen und ignoriert einen schon gemerkten; ohne echten Namen gilt der Repo-Name (`modell.js`, `backlog.js`).

## [4.93.1] - 2026-12-19

### Changed — Ticket-Leiste in „Klassisch“ (#1278)
- Ganz oben in der Leiste steht jetzt der Projektname als große Hauptüberschrift (PO-Wunsch nach der Auslieferung); die Zeile mit Nummer und Titel darunter bleibt.

## [4.93.0] - 2026-12-19

### Added — Offene Entscheidungen des Leitstands bleiben unter „Entscheidungen“ stehen (#1205)
- Der Leitstand legt jede Entscheidung einzeln als Label `openspec.frage.<Unixzeit>` an seinem Terminal ab (Rolle `core/agents/leitstand.md`). Das Cockpit zeigt je Label eine Karte, auch während er arbeitet, Meldungen anderer Sitzungen bekommt oder der PO über etwas anderes schreibt. Die Antwort nennt die Frage und räumt nur dieses Label; sonst räumt es der Leitstand. Nach dem Update einmal `scripts/herdr_app_cockpit.py einrichten` und `scripts/herdr_app_leitstand.py` (Rolle) ausführen.

## [4.92.0] - 2026-12-19

### Added — Ticket-Leiste in der Ansicht „Klassisch“ (#1278)
- Rechts neben der geöffneten Sitzung zeigt die Leiste „Ticket dieser Sitzung“ die Zusammenfassung aus dem Issue (Ziel, Warum, Was sich ändert, Nicht dabei, Form aus #1283), darunter Nummer, Projekt, Titel, Epic mit Fortschritt und letzten Stand. Sie folgt der gewählten Sitzung, lädt höchstens einmal je Minute (nach einem Fehler nach 15 Sekunden) und nur, solange Fenster und Leiste sichtbar sind.
- „Ausblenden“ und „Ticket zeigen“ (im Kopf) schalten sie, die Wahl bleibt über einen Neustart; unter 1200 px Fensterbreite weicht sie von selbst, ohne die Wahl zu ändern.
- In „Entscheidungen“ bleibt der Kontext unverändert: der Zusammenfassungs-Block wird vor „Worum es geht“ herausgenommen. Die Einrichtung ergänzt den Block `leitstand-ticket` im Layout „Leitstand“.

## [4.91.0] - 2026-12-19

### Added — Ticket-Zusammenfassung in Alltagssprache im Issue (#1283, Teil 1 von #1278)
- Jedes Issue kann oben einen festen, maschinenlesbaren Block mit Ziel, Warum, Was sich ändert (höchstens drei Punkte) und Nicht dabei tragen. `/00-intake` schreibt ihn, wenn er fehlt; `/30-write-spec` schärft ihn nach der Freigabe (ersetzt, nie doppelt, übriger Text unverändert). Neues Hilfsmodul `ticket_zusammenfassung.py` (`read`/`write`, ohne GitHub-Zugang `ZUSAMMENFASSUNG=offline`), Form in `docs/ticket-zusammenfassung.md`.

## [4.90.1] - 2026-12-19

### Fixed — Selbst-Leeren: nach einem Abbruch geht die Arbeit weiter (#1178)
- Liefert `hc attach` keinen Bildschirm, liest der Helfer bis zu dreimal neu und startet danach genau eine frische Ersatzsitzung (statt nur abzubrechen und stillzustehen). Eine Ersatzsitzung startet keine weitere.

## [4.90.0] - 2026-12-19

### Added — Cockpit: Ansicht „Backlog“ (#1265)

- Vierte Ansicht „Backlog“ (⌘4) im Leitstand der Herdr-App: alle offenen Issues aller Projekte als aufklappbare Gliederung Projekt › Epic › Issue mit „Ohne Epic“, oben Auswertung nach Priorität, Art, Alter und Stand, jede Zahl ein Filter (UND), rechts der Inhalt des gewählten Issues. Laden über eine GraphQL-Abfrage beim Einschalten und alle 5 Minuten; mehr als 100 offene Issues je Repo werden gemeldet und lassen sich mit „Rest laden“ nachholen. Neue reine Logik in `core/herdr-app/openspec-cockpit/backlog.js`, Taste ⌘4 in der Belegung.

## [4.89.3] - 2026-12-19

### Fixed — Selbst-Leeren erkennt den echten Bildschirm (#1178)
- 4.89.1 wertete jeden Bildschirm als „kein Bildschirm“, weil auch ein gültiger mit den Terminal-Abfragen beginnt; jetzt zählt nur eine Ausgabe ohne weiteren Inhalt (die Ablehnung von `hc attach`) so.
- Die obere Trennlinie der Eingabe darf einen Namen tragen (`──── leitstand ─`); vorher las der Helfer bei Leitständen nie die Eingabezeile und leerte sie nie.

## [4.89.2] - 2026-12-19

### Fixed — Cockpit: Antwort bleibt stehen, Auswahl bei Unter-Epics (#1269, #1268)

- Eine gegebene Antwort im Cockpit bleibt sichtbar stehen, bis sie endgültig ist; neben dem Eingabefeld erscheint bei mehreren wählbaren Vorhaben eine Auswahlzeile „Nur: … / Alle anzeigen“; Unter-Epics sind wählbar.

## [4.89.1] - 2026-12-19

### Fixed — Selbst-Leeren liest die eigene Eingabezeile (#1178)
- Der Helfer rief `hc attach --observe` mit der eigenen `HC_TERMINAL_ID` auf; hc lehnt das ab („attached to itself“), der Helfer sah keinen Bildschirm und wertete das als angefangenen Text. Folge im Betrieb: nie `/clear`, stattdessen eine Kette von Ersatzsitzungen. Der Aufruf läuft jetzt ohne `HC_TERMINAL_ID`.
- Kein Bildschirm von `hc attach` (leer oder nur Terminal-Abfragen): keine Taste, keine Ersatzsitzung, Grund im Protokoll `~/.openspec/kontext.log`.
- Eine Ersatzsitzung startet bei wieder angefangenem Text keine weitere Ersatzsitzung.

## [4.89.0] - 2026-12-19

### Changed — Cockpit: eine Zeile je Projekt, auch bei abweichenden Namen (#1264)

- Sitzungen, Vorhaben und Fortschritt eines Projekts stehen in einer Zeile, zugeordnet über das GitHub-Ziel `origin` der Arbeitskopie, dann über `rechner.json`, dann über den Namen.
- Issue-Repos eines Projekts lassen sich in `rechner.json` unter `issues` angeben; mehrere Ordner und Repos lassen sich unter `anzeige` zu einem Projekt mit eigenem Namen (z. B. „The Wild“) zusammenfassen: eine Cockpit-Zeile, ein Empfänger im Eingabefeld. Ohne Eintrag bleibt alles wie bisher.

## [4.88.1] - 2026-12-19

### Fixed — Wartemeldungen (#1209): Einrichtung für andere Rechner in der Anleitung
- `docs/bedienung.md` sagte, es brauche keine Einrichtung; für Sitzungen auf anderen Rechnern braucht der Leitstand `~/.openspec/leitstand.json` mit den SSH-Namen der anderen Rechner. Die Anleitung nennt das jetzt samt der Belegung je Rechner.

## [4.88.0] - 2026-12-19

### Added — Sitzungen leeren ihren Kontext selbst (#1178)
- Neuer Hook `core/hooks/herdr_kontext.py` (Stop, PostToolUse, UserPromptSubmit, SessionStart): über der Kontext-Schwelle sichert eine Sitzung in der neuen Herdr-App ihren Stand (`herdr_kontext.py stand`), ein einmaliger Helfer tippt nach Zugende `/clear` und sendet nach dem `SessionStart` (source=clear) den Fortsetzungsauftrag mit dem Pfad des Stands. Auch ohne Workflow.
- Kein Leeren, wenn die Sitzung auf den PO wartet, Hintergrundaufgaben laufen, die Stop-Sperre gilt oder die Sitzung schon übergeben hat; eine neue Eingabe bricht den Helfer ab. Angefangener Text in der Eingabezeile bleibt stehen, dann übernimmt eine frische Sitzung mit denselben Startschaltern.
- Der Kontext-Hinweis kommt nach jedem Werkzeugaufruf (nicht nur nach Bash), unter einer Sperre je Sitzung genau einmal je Stufe, nie aus Teilagenten (`_track_context` aus `post_bash.py` nach `herdr_kontext.track_context`).
- `workflow.py handoff --same --start` nutzt in der neuen App den Helfer statt einer neuen Sitzung (ohne Workflow nur mit gesichertem Stand); bei Modellwechsel bleibt es bei der neuen Sitzung. Abschalten: `OPENSPEC_KONTEXT_LEEREN=0`.

### Changed — Cockpit: eine Zeile je Projekt, auch bei abweichenden Namen (#1264)

- Sitzungen, Vorhaben und Fortschritt eines Projekts stehen in einer Zeile, zugeordnet über das GitHub-Ziel `origin` der Arbeitskopie (gelesen auf dem Rechner der Sitzung, je Ordner einmal), dann über `rechner.json`, dann über den Namen. Die Zeile heißt nach dem Ordner und behält den Namen, wenn die Sitzungen enden.
- Filter, Aufschlagen, Ziel-Merker, Eingabefeld und Issue-Kontext nutzen dieselbe Zuordnung. Ein laufender Leitstand ohne Labels wird am Bereichsnamen mit „Leitstand“ erkannt, einer je Projekt.
- Issue-Repos eines Projekts lassen sich in `rechner.json` unter `issues` in Reihenfolge und mit Besitzer angeben; das erste gilt, weitere nur, wenn die Nummer fehlt. Die rechte Leiste nennt das verwendete Repo.

## [4.87.0] - 2026-12-19

### Added — Wartemeldungen erreichen den Leitstand des Projekts (#1209)
- Neuer Hook `core/hooks/leitstand_warten.py` (SessionStart und Stop, `asyncRewake`): Nur Sitzungen mit Herdr-Label `openspec.rolle=leitstand` warten; alle 20 Sekunden liest er `hc ls` (eigener Rechner und per SSH die anderen) und weckt den Leitstand, sobald eine Sitzung seines Projekts auf den PO wartet oder endet. Kein Modell, kein `hc send` der Sitzungen.
- `kurztext()` in `herdr_needs_you.py` wertet „❗ Du: nichts …“ nicht mehr als Rückfrage (wie im Cockpit seit 4.84.1).

## [4.86.0] - 2026-12-19

### Changed — Ausfall bemerken: Label-Vertrag für den Wiederanlauf (#1255)

- Der Dirigent in der Herdr-App lässt `openspec.dirigent` bei SIGTERM und SIGHUP stehen; nur reguläres Ende und Strg-C räumen es ab. So erkennt ein Wächter den Ausfall; ein altes Label sperrt weiterhin niemanden aus.
- Neuer SessionEnd-Hook `leitstand_ende.py`: Ein per `/exit` beendeter Leitstand leert `openspec.rolle`, bei `/clear` und anderen Gründen bleibt sie stehen.
- Die Leitstand-Rolle trägt das führende Issue als `openspec.stand=<N>` ein und leert `openspec.rolle` vor einem bewussten Selbstbeenden. Der Label-Vertrag steht in `docs/dirigent.md`.

## [4.85.0] - 2026-12-19

### Changed — Ansichten des Leitstands in der Herdr-App umgebaut (#1261)

- **Entscheidungen** zeigt rechts den Kontext aus dem Issue zur gezeigten Frage: worum es geht, Ziel und Fertig-Kriterien, Epic mit Fortschritt, letzter Stand, Entwurfsbilder; ein Klick öffnet das ganze Issue. Ohne Issue oder ohne GitHub steht das dort. „Heute fertig“ entfällt in dieser Ansicht.
- **Klassisch** (⌘3) ersetzt „Beide“: links die Rechner mit ihren Sitzungen, daneben die geöffnete Sitzung. Umschalter und Eingabefeld bleiben in allen Ansichten sichtbar; es gibt nur noch ein Eingabefeld.
- Die App startet mit dem **Cockpit**. Die letzte Kachel sagt, dass sie Teilaufgaben zählt, und eine Übergabe steht unter „Läuft gerade“ nur noch einmal.
- Nach dem Update einmal `scripts/herdr_app_cockpit.py einrichten` ausführen; das stellt auch ⌘3 um.

## [4.84.1] - 2026-12-19

### Fixed — Cockpit: „❗ Du: nichts, …“ ist keine Rückfrage mehr (#1205)
- Die Entscheidungsliste der Herdr-App wertete jede Fußzeile „❗ Du: …“ als Rückfrage, auch „❗ Du: nichts, die Sitzung arbeitet selbständig weiter“. Solche Zeilen zählen nicht mehr (`fusszeile()` in `entscheidungen.js`); echte Rückfragen und Freigaben erscheinen unverändert.

## [4.84.0] - 2026-12-19

### Added — Festes Eingabefeld für den Leitstand in der Herdr-App (#1257)

- Die Ansicht „Leitstand“ hat unten in allen drei Ansichten ein festes Eingabefeld „Leitstand fragen oder beauftragen“ (⌘L, Enter sendet). Es nennt den Empfänger und seine Lage; ohne laufenden Leitstand startet es ihn mit dem Text als erstem Auftrag.
- Zustellung, laufende Arbeit und Antwort erscheinen direkt darüber, „Ganzes Gespräch öffnen“ führt in die Sitzung. Der Text bleibt im Feld, bis die Zustellung bestätigt ist, und übersteht einen Neustart der App.
- Nach dem Update einmal `scripts/herdr_app_cockpit.py einrichten` ausführen; das ergänzt auch die Taste.

## [4.83.4] - 2026-12-19

### Fixed — Nachrichten anderer Sitzungen lösen keine Stichwörter aus (#1058)
- `core/hooks/phase_listener.py`: `NOTIFICATION_MARKERS` erkennt jetzt auch `<cross-session-message` und `<hc from=`, sodass Nachrichten anderer Claude-Sitzungen weder Stopp noch Weiter noch eine Freigabe auslösen. Das ist eine zweite Absicherung neben der Halt-Teilsatz-Regel (#754).

## [4.83.3] - 2026-12-19

### Fixed — Bereich schließen nur mit `--id` (#1254, prüft #1247)
- Start-Hinweis der neuen Herdr-App und Leitstand-Rolle nennen `herdr-app do space.close` nur noch mit `--id <Kennung> --confirmed true` (Kennung: Label `herdr.space` aus `hc get $HC_TERMINAL_ID`). Ohne `--id` beendet der Befehl den aktiven, womöglich fremden Bereich (19.12.2026, 00:23 Uhr MEZ: Steuerung und Untersitzung endeten gemeinsam). Mit `--id` an Wegwerf-Bereichen belegt: nur der genannte endet. Globale Regeln: henemm-infra#797. #1247: Selbst-Schließen (#1214) nutzt nur `hc kill <eigenes Terminal>`, per Test gesichert.

## [4.83.2] - 2026-12-19

### Fixed — Leitstand-Sitzungen im Hauptordner von der Worktree-Pflicht ausgenommen (#1236, #1237)
- `session_singleton_guard.py`: Hauptsitzung mit `agent_type == "leitstand"` und ohne `agent_id` (Start per `--agents <json> --agent leitstand`) darf im Hauptordner `hc ls`, `gh issue list` usw. ausführen. Normale Sitzungen, Teilagenten und andere Agenten bleiben auf den Worktree verwiesen.

## [4.83.1] - 2026-12-19

### Added — Token-Messung je Tag und Ticket (#1249)
- `scripts/token_tag.py`: gewichteter Tagesbericht über alle Projekte eines Rechners (Opus-, Teilagenten-, Cache-Lese-Anteil, lange Sitzungen), Top-Tickets, optional je geliefertem Ticket und als JSONL-Log für Vorher/Nachher.

### Fixed — handoff startet auf dem Rechner, den `sitzung-starten.sh --ort` nennt (#1251)

- `workflow.py handoff --start` vom Server: bei `ZIEL=MacBook` startet die Nachfolgerin per `ssh mbp` und `herdr-app do space.new` im gemeldeten Ordner des MacBook Pro (Nachweis `hc ls --json` auf dem Ziel); ohne `handoff_ort`-Config gilt der Starter des Servers mit dem Repo-Namen als Projekt. `--same` bleibt unverändert. iMac läuft weiter über den alten Weg.

## [4.83.0] - 2026-12-18

### Added — Leitstand mit Entscheidungsstapel und Cockpit in der Herdr-App (#1229)

- Neues Layout „Leitstand“ (Mod `openspec-cockpit`, einrichten mit `scripts/herdr_app_cockpit.py einrichten`): Umschalter „Entscheidungen“, „Cockpit“, „Beide“ (⌘1 bis ⌘3), Start mit „Beide“.
- Entscheidungen: eine Frage groß, Antworten per Klick oder Taste. Die Eingabetaste nimmt nur eine ausgewiesene Empfehlung, nie eine Freigabe. Eine Antwort geht erst nach 8 Sekunden an die Sitzung, bis dahin gilt „Rückgängig“.
- Cockpit: je Projekt Vorhaben mit Fortschritt, offene Frage, laufende Sitzungen, heute Erledigtes und nächster Schritt; Klick öffnet die Einzelheiten. Fortschritt kommt direkt aus GitHub.
- Das Einrichten schaltet die gezeigte Ansicht nie um und ergänzt in `keys.json` nur den Abschnitt `layout:leitstand`.

## [4.82.0] - 2026-12-18

### Removed — Herdr-App: Liste „Braucht dich“ (#1240)
- `scripts/herdr_app_braucht_dich.py` und `core/herdr-app/braucht-dich/` entfallen; die Leiste „Projekte“ zeigt Wartendes schon oben. Der Wartezustand aus #1205 bleibt.
- Migration: `herdr_app_projekte.py einrichten` entfernt eine vorhandene Installation der Liste (nur mit eigenem Merker) und schaltet auf „Projekte“ um; als vorheriges Layout gilt, was vor der Liste gezeigt wurde. Wird die Liste trotz Umschalten noch gezeigt, bleibt sie mit Hinweis stehen.
- Doku: `docs/bedienung.md`. Tests: `tests/test_herdr_app_braucht_dich_weg_1240.py`.

## [4.81.1] - 2026-12-18

### Fixed — Leiste „Projekte“ zeigt auch nicht erkannte Sitzungen (#1232)

- `openspec-projekte`: Live-Terminals mit Label `herdr.space`, die die App nicht als Agent führt (Anzeige `sh`), erscheinen unter ihrem Projekt mit neutralem Status. Eine Shell neben einer erkannten Sitzung bleibt draußen. Ursache der Nicht-Erkennung: `CLAUDE_CODE_DISABLE_TERMINAL_TITLE=1` in der Shell-Konfiguration schaltet auch die Statusmeldung von Claude Code ab.

### Changed — Herdr-App: Ansicht „Produkte“ holt Epics direkt aus GitHub (#1137)
- `core/herdr-app/openspec-tickets/produkte.js`, `github.js`, `main.js`: ein `gh api graphql`-Aufruf alle 60 s (nur bei sichtbarem Fenster) statt `lagebild.json`; Epics mit „N von M“, Balken auf 100 % begrenzt, roter Indikator für Wartende, Hinweise „Epics werden geladen …“ / „GitHub nicht erreichbar“.
- Doku: `docs/bedienung.md`. Spec: `docs/specs/fast/herdr-produkt-epic-ansicht-1137.md`.

## [4.81.0] - 2026-12-18

### Added — Rollen Klären, Bauen, Prüfen mit Übergabe (#1158)
- Neue Befehle `/klaeren`, `/bauen`, `/pruefen` (`core/commands`, Skills, Kurzbefehle): je Rolle eine Sitzung, Einstieg `/<rolle> #N` über `workflow.py resume N` und die Übergabe-Datei, optional `Auftraggeber <Terminal>` (Meldung per `hc send`, danach Selbstschließen). Keine Rolle startet die nächste. Skills mit `disable-model-invocation: true`.
- `/klaeren` setzt nur beim vollen Prozess `ablauf=rollen`; Direkt und Fast Track bleiben der kurze Weg ohne Rollen. Commit vor der Freigabe-Frage, Testbefehl und Testumgebung als State-Felder `test_command`, `test_env`.
- `/bauen` ohne Versions-Erhöhung, ohne `go`-Frage, nach BROKEN ohne Commit; `/pruefen` ändert keinen Code, prüft auch nicht committete Dateien, Rückweg über `set-verdict BROKEN … --source adversary` und `/bauen #N`.
- `workflow.py`: bei `ablauf=rollen` nennen nächster Schritt und Endzeile den Rollenbefehl, `chain` stoppt nach der Freigabe mit `NEXT=/bauen #N`, `handoff --same`, `model-switch --start` und der Freigabe-Hook starten keine Sitzung. Übergabe-Datei mit Abschnitt „Testen“. Ohne das Feld unverändert.
- Ausnahme in `post_implementation_gate.py`: bei `ablauf=rollen` setzt der Hook keine Sperre und verlangt kein `go` (die Prüfung übernimmt `/pruefen`). Damit das nicht umgangen werden kann, ist das Feld `ablauf` nach der Freigabe gesperrt (`set-field ablauf` wird abgelehnt), auch nach einem Rücksprung auf die Spec-Phase.
- Doku: `docs/befehle/rollen.md`, `docs/bedienung.md`, README. Tests: `tests/test_rollen_uebergabe_1158.py`, `tests/test_rollen_befehle_1158.py`.

## [4.80.1] - 2026-12-18

### Fixed — Neuer Dirigent läuft ohne aktuelles Lagebild des alten (#1154)

- `dirigent_herdr.py`: Fehlt das Lagebild des alten Dirigenten oder ist es 15 Minuten oder älter, gilt der alte als nicht aktiv; der neue verweigert deshalb nicht mehr. Seit dem Abschalten des alten (henemm-infra#772) konnte er sonst kein Epic führen. Ein frisches Lagebild sperrt wie bisher; `auftraege.json` und „anderes Terminal führt das Epic“ bleiben.
- `dirigent_herdr_plaetze._alt_belegt`: zählt Plätze nur aus einem frischen Lagebild.

## [4.80.0] - 2026-12-18

### Added — Herdr-App: Ansicht „Produkte“ in der Ticket-Spalte (#1137)

- `core/herdr-app/openspec-tickets/produkte.js` (neu): baut aus `lagebild.json` und den Sitzungskarten die Ansicht Produkt → Epic („N von M fertig“, Hinweis „N warten auf dich“ bzw. „Ausfall“) → Sitzungskarten; Sitzungen ohne Epic stehen direkt unter ihrem Produkt, sonst unter „Ohne Produkt“; Wartendes auf den PO zuerst, sonst nach Name bzw. Epic-Nummer. Fehlt das Lagebild, ist es unlesbar oder veraltet, gelten dieselben Hinweise wie beim Lagebild, die Sitzungen stehen dann ohne Epic-Ebene.
- `core/herdr-app/openspec-tickets/main.js`, `lagebild.js`: Umschalter „Tickets | Produkte“ am Kopf der Spalte; „Tickets“ bleibt unverändert. `scripts/herdr_app_leiste.py` installiert `produkte.js` mit. Doku: `docs/bedienung.md`.

### Fixed — Test `test_evidence_gate_447` auf dem Mac

- `tests/test_evidence_gate_447.py`: der gefilterte PATH (ohne `xcrun`) verlor auf dem Mac auch `git` (beide in `/usr/bin`); eine eigene `git`-Verknüpfung stellt es wieder bereit (43 Fehlschläge behoben).

## [4.79.2] - 2026-12-18

### Added — Leitstand 5/6: rechte Spalte folgt dem gewählten Projekt (#1210)

- Herdr-App: Klick auf einen Projektkopf (oder eine Sitzung) in der Leiste „Projekte“ schreibt `openspec.auswahl`; die Ticket-Spalte zeigt nur Karten dieses Projekts, „Du bist dran“ bleibt vollständig. Zweiter Klick hebt die Auswahl auf; Umstellung ohne Neustart.

## [4.79.1] - 2026-12-18

### Fixed — Bewährte Start- und Zuordnungsregeln im neuen Dirigenten (#1174)

- Neuer Dirigent (`dirigent_herdr.py`): Start, Beenden und Meldungen lesen den Eintrag der eigenen Aufgabe, nie einen Teil gleicher Nummer aus einem anderen Repo (#1090); eine nicht abfragbare Voraussetzung außerhalb des Epics gilt als offen, die Aufgabe startet nicht (#1164, Schalter `unbekannt_offen` in `dirigent._soll`; der alte Dirigent bleibt bei #938).
- `dirigent.vorgaenger_refs` liest neben „wartet auf“/„blocked by“ die Zeile „Voraussetzung(en): …“ mit Fett, Links, `Issue #N`, Aufzählungen (`,` `+` `und` `sowie` `&`) und verschachtelten Klammern; Klammertexte, Linkziele und „Keine (offene/weiteren) Voraussetzung“ zählen nicht (#1166, gilt für beide Dirigenten).
- Aufgaben- und Prüfsitzungen starten im Ordner laut `rechner.json` (`ordner`), nie ersatzweise im Repo-Ordner (#1111); der Startauftrag nutzt den vollen Befehlsnamen `/agent-os-openspec:00-intake` (#1110). `docs/dirigent.md` beschreibt, wie man eine von Hand gestartete Sitzung zuordnet (#1088).
- Tests: `tests/test_dirigent_herdr_startregeln_1174.py`.

## [4.79.0] - 2026-12-18

### Added — Neuer Dirigent prüft und stellt das fertige Epic vor (#1188)

- Neues Modul `core/hooks/dirigent_herdr_epic.py`: Sind alle Aufgaben abgenommen, schreibt `dirigent_herdr.py` `Epic: Start` ins Epic und startet eine Prüfsitzung (Label `openspec.dirigent_epic_pruefung`), die das Ziel am laufenden Stand prüft und `Epic: erreicht` oder `Epic: nicht erreicht` kommentiert.
- „Erreicht“ steht unter „Needs you“, bis der PO `Epic: bestätigt` kommentiert; dann kommentiert der Dirigent `Epic: abgeschlossen`, schließt das Epic und endet. „Nicht erreicht“ öffnet nichts, der PO entscheidet (`Epic: neu`). `status:deferred` oder `Epic: zurückgestellt`: keine Prüfung, keine Frage.
- Der Dirigent endet erst nach geschlossenem oder zurückgestelltem Epic; jeder gh-Fehler heißt „nicht prüfbar“. Alter Dirigent und Abnahme je Aufgabe unverändert. Tests: `tests/test_dirigent_herdr_1188.py`.

## [4.78.0] - 2026-12-18

### Added — Abnahme kann mit „warten bis <Zeitpunkt>“ enden (#1189)

- Die Prüfsitzung darf statt eines Urteils als erste Zeile `Abnahme: warten bis <ISO-Zeit mit Zone>` kommentieren (z. B. `2026-12-19T07:45:00+01:00`), wenn der Nachweis erst ab dann möglich ist. Der Auftrag (`dirigent_herdr_abnahme.auftrag`) nennt die Option; `dirigent_abnahme.auftrag_text` bleibt unverändert.
- Neuer Stand `wartet` in `core/hooks/dirigent_herdr_abnahme.py`: vor dem Zeitpunkt kein Neustart, keine Meldung „ohne Ergebnis“ oder „keine Aufgabe startbar“, eine ruhende Prüfsitzung wird beendet, unter den Gründen steht „Abnahme von #N wartet bis <Zeit>“; ab dem Zeitpunkt startet eine frische Prüfung mit neuer Startmarke. Ungültige Warte-Kommentare (ohne Schreibrecht, ohne Zone, unlesbar) zählen nicht; ein Urteil schlägt das Warten. Die Aufgabe zählt als offen.
- Tests: `tests/test_dirigent_herdr_1152.py` (`*1189*`).

## [4.77.0] - 2026-12-18

### Added — Fertige Sitzung schließt sich in der neuen Herdr-App selbst (#1214)

- Neuer Hook `core/hooks/herdr_selbst_schliessen.py` (Stop und UserPromptSubmit): Nach „✅ Erledigt“, mit Issues der Sitzung, die laut `gh` alle CLOSED sind, und Workflow im Endzustand `done` (falls aktiv) startet ein losgelöster Schließer. Er wartet auf `done`/`idle` des eigenen Terminals, dann 20 s (`OPENSPEC_SELBST_SCHLIESSEN_WARTE`), prüft erneut, ruft `hc kill` und `hc rm` und bestätigt per `hc get`; Protokoll in `~/.openspec/selbst-schliessen.log`.
- Jede neue Eingabe oder jeder neue Zug bricht einen wartenden Schließer ab; nur das eigene Terminal wird berührt. Abschalten mit `OPENSPEC_SELBST_SCHLIESSEN=0`; Fehler führen nie zur Sperre. Netz im Dirigenten folgt in #1221.
- Tests: `tests/test_herdr_selbst_schliessen_1214.py` (simuliertes `hc`/`gh`).

## [4.76.0] - 2026-12-18

### Added — Intake-Regel für die Workflow-Wahl (#1215)

- `workflow.py intake-rule [--risiko keins|daten|sicherheit|kunden] [--umfang winzig|normal|gross]` gibt `INTAKE_WORKFLOW=direct|fast|full` und `KRITERIUM=<Satz>` aus: kein Risiko und winzig → Direkt; Risiko UND umfangreich → voller Workflow; sonst Fast Track.
- `workflow.py start … --type feature` ohne `--begruendung "<Kriterium>"` schreibt einen Hinweis mit den Kriterien auf stderr und legt trotzdem an (Leitplanke, keine Sperre).
- `/00-intake` und `docs/bedienung.md` nennen die Regel „voll nur bei Risiko UND umfangreich, im Zweifel Fast Track“ und die Pflicht, Wahl plus Kriterium als Satz ins Issue zu schreiben. Tests: `tests/test_intake_regel_1215.py`.

## [4.75.0] - 2026-12-18

### Added — +-Knopf neben „Projekte“ öffnet die Leitstand-Auswahl (#1208)

- `core/herdr-app/openspec-projekte/main.js`: Der freie Platz in der Kopfzeile trägt jetzt den +-Knopf; Klick öffnet `mod.open openspec-leitstand`, dieselbe Projektauswahl wie die Befehlssuche „Neuer Leitstand“.
- Tests: `tests/test_herdr_app_leitstand_1208.py` (AC7), Befehlsliste in `tests/test_herdr_app_projekte_1207.py` um `mod.open` erweitert.

## [4.74.0] - 2026-12-18

### Added — Herdr-App: Seitenleiste nach Projekt, Epic und Sitzung (#1207)

- Neuer Mod `core/herdr-app/openspec-projekte/` (`modell.js` rein, `main.js` zeichnet): Die linke Leiste zeigt die Sitzungen aller Rechner je Projekt (Label `openspec.projekt`, sonst längster Ordner aus `rechner.json` des Dirigenten, sonst aus dem Ordner, sonst „Ohne Projekt“). Die Leitstand-Sitzung steht zuerst; gehören die Sitzungen eines Projekts zu mehreren Epics laut Lagebild, gliedern Zeilen „Epic #N · x/y“ und „Ohne Epic“. Jede Zeile zeigt Status, Titel und gedimmt den Rechner („hier“ für diesen); ein Klick holt die Sitzung nach vorn. Kopfzeile „Projekte“ mit freiem Platz rechts für den „+“-Knopf (#1208). Fehlt `rechner.json` oder das Lagebild, gruppiert die Leiste allein nach Ordner.
- `scripts/herdr_app_projekte.py einrichten|entfernen|status`: leitet `layouts/projekte.json` aus `openspec.json` (sonst `main.json`) ab, ersetzt dort die Listen `spaces` und `agents` von `sheet-side` durch die neue Liste, kopiert den Mod samt `lagebild.js` aus der Ticket-Spalte, prüft vorher mit `herdr-app check` und merkt sich das vorher gezeigte Layout und den Dirigent-Ort. Tests: `tests/test_herdr_app_projekte_1207.py`.

## [4.74.0] - 2026-12-18

### Added — Leitstand-Rolle mit Start per Befehlssuche (#1208, Teil von #1190)

- `core/agents/leitstand.md`: Rolle „Leitstand“ (liest, legt Issues an, startet und beendet Sitzungen; ohne `Edit`/`Write`/`NotebookEdit`, tippt nie Freigabewörter).
- `scripts/herdr_app_leitstand.py`: erzeugt Herdr-Vorlage und Rollen-JSON im Herdr-Konfigurationsordner.
- `core/herdr-app/openspec-leitstand/`: Mod mit Eintrag „Neuer Leitstand“ in der Befehlssuche; startet je Projekt einen Leitstand-Bereich, ein vorhandener wird nur angesprungen. Der +-Knopf in der Projektliste folgt nach dem Merge von #1207.
- Tests: `tests/test_herdr_app_leitstand_1208.py`.

## [4.73.2] - 2026-12-18

### Fixed — „Needs you“ meldet das Warten auf den PO aus dem Workflow-Zustand (#1205)

- `core/hooks/herdr_needs_you.py`: Der Stop-Hook fragt zuerst den aktiven Workflow (`workflow_wartet()`: derselbe Endzustand wie `workflow.py endstate`, ohne Netz). Steht er auf `you` (z. B. Spec wartet auf `approved`), erscheint die Sitzung unter „Needs you“, auch wenn Claudes Antwort keine „❗ Du:“-Zeile trägt. Sonst gilt wie bisher die Fußzeile der Antwort; Fehler beim Lesen des Zustands bleiben still (fail-open). Räumen bei Antwort, Sessionende und `/clear` unverändert.
- Tests: `tests/test_herdr_needs_you_1205.py`, mit Messreihe über 22 gemischte Wartestellen und einer Attrappe-`hc`. Der Mitschnitt aus der echten Herdr-App folgt (#1205 bleibt offen).

## [4.73.1] - 2026-12-18

### Fixed — Ticket-Spalte der Herdr-App: Randfälle (#1127)

- `scripts/herdr_app_leiste.py entfernen`: Der Mod-Ordner wird von innen geleert, `installation.json` zuletzt; bricht das Löschen ab, räumt der nächste Lauf vollständig auf, statt zu verweigern. Ist der Mod-Ordner ein Symlink, wird nur der Link entfernt, nie das Ziel.
- `einrichten`: Formfehler in `settings.json` (`layouts` oder `layouts.main` kein Objekt) gelten als nicht gesetzt; `options` in `layouts/main.json`, das kein Objekt aus Objekten ist, bricht mit `Fehler: …` und Exit 1 ab, ohne etwas zu ändern (statt Traceback).
- `core/herdr-app/openspec-tickets/modell.js`: Schrittnamen nur aus eigenen Schlüsseln (`Object.hasOwn`), `openspec.step=toString` zeigt den Rohtext; Labels, die kein Text sind, werden als Text gelesen und brechen das Zeichnen nicht mehr ab. Tests: `tests/test_herdr_app_ticketspalte_randfaelle_1127.py`.

## [4.73.0] - 2026-12-18

### Added — Warten auf den PO erscheint in der Herdr-App unter „Needs you“ (#1176)
- Neuer Hook `core/hooks/herdr_needs_you.py` (Stop, UserPromptSubmit, SessionEnd): Endet die letzte Antwort mit „❗ Du: …“ (nicht im Zitat oder Codeblock), meldet ein losgelöster Nachsender nach Claudes eigenem `done` den Zustand `blocked` mit dem Text der Zeile (höchstens 100 Zeichen) an das Terminal von `claude`; er wartet per `hc get` höchstens 60 s. Jeder neue Zug macht ältere Nachsender ungültig; `SessionEnd` (Ende, `/clear`) sendet `state=clear`. Nur in der neuen Herdr-App, interaktiv und mit eingeschaltetem Framework; sonst still mit Exit 0.
- `core/hooks/workflow.py`: Liefert `auto-approve` `human`, obwohl die Ampel grün ist, vermerkt es das zur Briefing-Prüfsumme (`.claude/workflows/<name>.auto-human`, die State-Datei bleibt unverändert); `next_step` nennt dann die PO-Freigabe (`openspec.turn=du`, `openspec.next=approved`). `set-briefing` hebt den Vermerk auf.
- `docs/bedienung.md`: Abschnitt „Needs you“, inklusive `hc send --force` für wartende Sitzungen. Tests: `tests/test_herdr_needs_you_1176.py`.

## [4.72.1] - 2026-12-18

### Fixed — Heilung der Reste: Tempo und abweichende .pyc (#1141)

- `main_folder_heal`: Die Fassungen aller geänderten Dateien im Rückstand kommen aus einem `git log --raw --diff-merges=first-parent` (Merge-Commits eingeschlossen), die Inhalte aus einem `git cat-file --batch`, statt zwei Prozessen je Commit. 150 Commits Rückstand heilen in unter 3 s; die Klassifizierung (voll, anfang, leer, abweichend) ist unverändert.
- Abweichende, nicht versionierte `__pycache__/*.pyc` am Zielpfad eingehender Dateien werden nach `.git/agentos-reste/<Zeit>/` beiseitegelegt statt das Nachziehen zu blockieren; andere abweichende Dateien blockieren weiter.
- `session_banner`: Frist der Reste-Heilung von 3 s auf 8 s als Sicherheitsnetz. Tests: `tests/test_heilung_tempo_1141.py`.

## [4.72.0] - 2026-12-18

### Added — Neuer Dirigent: Plätze, weitere Rechner und Nutzungslimit (#1153)

- `core/hooks/dirigent_herdr_plaetze.py` (neu): Der neue Dirigent startet mehrere Sitzungen nebeneinander, so viele, wie die Rechner Plätze haben, auch auf anderen Rechnern (`hc run --on`). Erste Wahl ist der erste Rechner der `rechner.json` mit freiem Platz; `ort:<Rechner>` beschränkt eine Aufgabe, Ordner je Rechner und `ohne_repos` gelten. Jeder Start zählt unter der Dateisperre `plaetze.lock` frisch nach (keine Überbelegung durch mehrere Dirigenten); bei Verbindungsabriss startet und beendet auf dem Rechner nichts, ohne Doppelstart nach der Rückkehr; hohe Auslastung sperrt neue Starts.
- `core/hooks/dirigent_herdr_limit.py` (neu): Meldet eine eigene Sitzung ein Nutzungslimit, pausiert der Rechner bis zur Rücksetzzeit; danach schickt der Dirigent einmal „weitermachen“ an diese Sitzung (einzige Ausnahme von „er tippt nie in eine Sitzung“).
- `core/hooks/dirigent_herdr.py`, `core/hooks/dirigent_herdr_abnahme.py`: `_planen` startet mehrere Aufgaben je Runde, `start_befehl` kennt Rechner und Ordner, Prüfsitzungen belegen einen lokalen Platz. Ohne `rechner.json` bleibt es bei einem Platz je Epic. Grenzen: mehrere Steuerrechner teilen die Sperre nicht, keine Rücknahme einer Überbelegung, der alte Dirigent sieht die neuen Sitzungen nicht. Doku: `docs/dirigent.md`.

## [4.71.0] - 2026-12-18

### Added — Liste „Braucht dich“ in der Herdr-App (#1172)

- Neuer Mod `core/herdr-app/braucht-dich/`: oben in der rechten Spalte (320 px, Ticket-Karten darunter) steht alles, was über alle Rechner auf den PO wartet: Freigabe, Ausnahme, Gerätetest, Auswahl, Erlaubnis und Frage, mit Wartezeit, Projekt, Ticket, Rechner und „hält N auf“ (wartende Sitzungen plus Lagebild-Zeilen mit `wartet_auf`). Quellen: Meldung des Plugins (#1176), offener Dialog, Fußzeile `❗ Du` der letzten Antwort, Label `openspec.turn=du`. Gleiche Fragen im selben Projekt werden zusammengefasst, Freigaben und Erlaubnisse nie.
- Antworten nur per Klick oder Eingabe im Feld: vor dem Senden prüft `hc get`, ob sich die Sitzung geändert hat („Hat sich erledigt“), Text per `hc send` (mit `--force` nur bei der Meldung des Plugins), Auswahl per `hc keys`; Knöpfe gesperrt während des Sendens, Misserfolg „Nicht angekommen“. Kein App-Befehl zum Antworten.
- Nicht erreichbare Rechner: letzte Einträge ausgegraut mit „Rechner nicht erreichbar“. Darunter die Zeile „N ausgeblendet: … pausiert, … fertig, … läuft noch, … unklar“.
- `scripts/herdr_app_braucht_dich.py einrichten | entfernen | status` leitet `layouts/braucht-dich.json` aus `layouts/openspec.json` ab (Asks bleibt installiert). Tests: `tests/test_herdr_app_braucht_dich_1172.py`.

## [4.70.2] - 2026-12-18

### Fixed — Reste von Zwischenständen im Hauptordner werden erkannt (#1141)

- `core/hooks/main_folder_heal.py`: neu `_versions` — eine geänderte Datei gilt als Rest, wenn sie byteweise (mit passendem Modus) einer beliebigen Fassung aus `HEAD..upstream` gleicht oder deren auf ein Vielfaches von 4096 Bytes abgeschnittener Anfang ist, nicht mehr nur dem Stand an der Spitze. Damit heilt ein Hauptordner, dessen Nachziehen bei einem Zwischen-Commit abgebrochen ist. Alle übrigen Regeln (gestagt blockiert, nur Pfade im Diff, mindestens ein voller Treffer, Zeitbudget) bleiben.

## [4.70.1] - 2026-12-18

### Fixed — Reste eines abgebrochenen Nachziehens im Hauptordner heilen sich (#1141, Schritt 2 aus #1121)

- `core/hooks/main_folder_heal.py`: neu `heal_remnants` — meldet `_blocker` „ungespeicherte Änderungen an versionierten Dateien“, prüft das Nachziehen jede geänderte oder fehlende versionierte Datei byteweise gegen den Blob des eingehenden Stands. Nur wenn alle voll gleich, ein auf ein Vielfaches von 4096 Bytes abgeschnittener Anfang oder (neben mindestens einem vollen Treffer) leer/fehlend sind und alle im Diff `HEAD..upstream` liegen, werden die Arbeitskopien nach `.git/agentos-reste/<Zeit>/` verschoben (nie gelöscht), per `checkout HEAD` hergestellt und dann per `--ff-only` nachgezogen; scheitert der Merge endgültig, liegt die Sicherung wieder am Platz. Gestagte Änderungen, abweichende Inhalte, Typ-/Modusänderungen und Symlinks blockieren wie bisher, die Meldung nennt bis zu 5 Pfade. Jeder Fehler und ein erschöpftes Zeitbudget ergeben das bisherige Verhalten. Unversionierte Dateien bleiben unberührt.
- `core/hooks/session_banner.py`, `core/hooks/session_singleton_guard.py`: Einhängung in `_pull_forward`; nur `sync-main` verschiebt zusätzlich eine verwaiste `index.lock` (älter als 10 Minuten) nach `agentos-reste` und nennt das, Banner und Automatik nach Push lassen sie liegen. Doku: `docs/bedienung.md`.

## [4.70.0] - 2026-12-18

### Added — Neuer Dirigent nimmt jede geschlossene Aufgabe ab (#1152)

- `core/hooks/dirigent_herdr_abnahme.py` (neu): Nach jeder Schließung startet der neue Dirigent eine frische Prüfsitzung (Label `openspec.dirigent_pruefung`, ohne `openspec.ticket`); erstes „nicht erreicht“ gibt die Registrierung frei und öffnet das Issue wieder, das zweite meldet „Needs you“ (`Abnahme: PO entscheidet`). Der Stand steht nur in Issue-Kommentaren (Stichtag im Epic, Startmarke, Urteil, `Abnahme: neu`, `Abnahme: zurückgestellt`) und überlebt so jeden Neustart; als „nicht geplant“ Geschlossenes, Zurückgestelltes und Schließen durch den PO während der Prüfung (#1068) werden nicht geprüft.
- `core/hooks/dirigent_herdr.py`: `runde` hängt den Abnahmestand nach `_eigene_pruefen` an; das Epic endet erst ohne offene Abnahme; gh-Fehler der Abnahme heißen „nicht prüfbar“ (die Runde startet nichts). Doku: `docs/dirigent.md`.

## [4.69.2] - 2026-12-18

### Fixed — Hauptordner-Nachziehen scheitert nicht mehr an inhaltsgleichen unversionierten Dateien (#1121, Schritt 1)

- Unversionierte (auch ignorierte) Dateien, die byteweise gleich den eingehenden sind, ließen `git merge --ff-only` scheitern; der Hauptordner blieb beliebig weit zurück. `core/hooks/main_folder_heal.py` (neu) verschiebt sie vor dem Merge nach `<git-dir>/agentos-reste/<Zeit>/` (nie löschen) und schiebt sie bei endgültig gescheitertem Merge zurück, ohne ein vorhandenes Ziel zu überschreiben. Abweichende Dateien (auch Ausführbit, Symlink, Verzeichnis im Weg, Datei auf einem Elternpfad) bleiben unberührt und werden mit Pfad genannt (höchstens 5, dann „und N weitere“).
- Der Merge läuft mit `--no-overwrite-ignore`: eine ignorierte Datei mit anderem Inhalt wird nicht mehr still überschrieben.
- Ein langsamer Merge wird nicht mehr per SIGTERM beendet (kippt #399), sondern läuft im Hintergrund zu Ende; neuer Status `laeuft_noch`, `sync-main` meldet „wird noch nachgezogen“.
- Jeder Merge wird mit Exit-Code in `<git-dir>/agentos-nachziehen.log` protokolliert (ab 64 KB neu); der Grund bei Fehlschlag nennt den Pfad des Protokolls. Beleg: `tests/test_hauptordner_reste_1121.py`.

## [4.69.1] - 2026-12-18

### Fixed — Testläufe schreiben nicht mehr per ssh auf echte Rechner (#1170)

- Testdateien entfernten für ihre Abschottung alle `OPENSPEC_`-Variablen und damit auch `OPENSPEC_LAGEBILD_VERTEILEN=0`; der Dirigent kopierte dann Test-Lagebilder per ssh auf iMac, MacBook Pro und Air (nachgestellt: 48 Kopien und 32 Messungen je Lauf der Dirigent-Tests).
- `tests/conftest.py` legt für den ganzen Lauf ein verweigerndes `ssh` vorn in den Suchpfad (Exit 255, Protokoll `ssh.log` daneben); Tests mit eigenem ssh-Ersatz gehen weiter vor. Beleg: `tests/test_kein_netz_im_test_1170.py`.

## [4.69.0] - 2026-12-18

### Added — Neuer Dirigent 2/6: Fragen und Stillstand als „Needs you“ (#1151, Epic #1149)
- `core/hooks/dirigent_meldung.py` (neu): der neue Dirigent meldet `working`, `blocked` oder `done` per OSC 7501 an die Herdr-App. `blocked` bei offener Frage oder Fehler einer Sitzung (mit Nummer, Terminal, Fragetext), nicht mehr startender Aufgabe, 15 Minuten Ruhe bei offener Aufgabe, über 3 Stunden `working` ohne Statuswechsel, 15 Minuten nichts startbar oder `hc`/GitHub unlesbar, Epic nicht führbar.
- `core/hooks/dirigent_herdr.py`: eine Zeile im Terminal des Dirigenten erlaubt neue Startversuche und setzt die Fristen zurück; am Ende bleibt das Terminal bis zu einer Zeile offen. Alter Dirigent unverändert. Tests: `tests/test_dirigent_herdr_1151.py`.

## [4.68.1] - 2026-12-17

### Fixed — Dirigent schließt Sitzungen mit Workflow erst nach Ruhe (#1074)
- `core/hooks/dirigent_dienst.py`: Ist eine Aufgabe geschlossen, schließt der Dienst das Fenster ihrer Sitzung nicht mehr sofort, sondern merkt es in `fenster.json` vor (`dirigent_fenster.vormerken`, Feld `zu`; kein Protokolleintrag, erneutes Vormerken lässt die Ruhefrist unberührt). Laufende Arbeit, Hintergrundläufe und offene Fragen gehen nicht mehr verloren.
- `core/hooks/dirigent_fenster.py`: Der Schließlauf aus #1071 behandelt vorgemerkte Fenster mit Workflow wie Fenster ohne (Regeln 2 bis 9: 10 Minuten Ruhe, kein Hintergrundlauf, keine offene Frage, kein Wartevermerk, allein im Bereich, Aufgabe geschlossen); die Nummer im Bereichsnamen muss nicht passen. Verliert die Sitzung ihr Token, bleibt die Vormerkung; nennt das Token eine andere Aufgabe, entfällt sie. Auch ohne laufenden Auftrag wird geschlossen. Protokoll mit Art `schliessen` (Wiederholungsregel #916), danach Freigabe der Registrierung (#966); scheitert das Schließen, Exit 1 und neuer Versuch im nächsten Lauf. Ist die Aufgabe wieder offen, beginnt die Ruhefrist neu; ist ihr Status nicht lesbar, fragt der nächste Lauf erneut.
- Unverändert: `dirigent.plan()` und der Weg ohne Dienst. Tests: `tests/test_dirigent_schliessen_ruhe_1074.py`; angepasst: `test_dirigent_dienst_895.py`, `test_dirigent_registrierung_966.py`, `test_dirigent_nutzungslimit_1012.py`.

## [4.68.0] - 2026-12-17

### Added — Neuer Dirigent 1/6: ein Epic in der Herdr-App abarbeiten (#1150, Epic #1149)
- `core/hooks/dirigent_herdr.py <Repo> '#<Epic>'` (neu, Erprobung, ohne Sprachmodell): läuft als eigenes Terminal, startet je Epic eine Claude-Sitzung für die nächste bereite Aufgabe (Reihenfolge und „wartet auf #N“), beendet sie nach Abschluss und startet die folgende; höchstens zwei Starts je Aufgabe.
- Verweigert, wenn der alte Dirigent oder ein anderes Terminal das Epic führt oder das nicht prüfbar ist. Der alte Dirigent bleibt unverändert.
- Doku: `docs/dirigent.md`, `docs/architektur.md`. Tests: `tests/test_dirigent_herdr_1150.py`.

## [4.67.4] - 2026-12-17

### Fixed — kein Stillstand, solange eine fertige Sitzung noch ausliefert (#1077)
- `dirigent_po._steht`: Eine Sitzung in `phase8_complete` zählt gegen den Stillstand, solange sie einen Hintergrundbefehl, einen Wartevermerk oder `agent_status == "working"` hat (höchstens `OBERGRENZE_S`, 180 min ab `seit`; ohne `seit` gilt sie als gerade beobachtet) oder `wartet_bis` in der Zukunft liegt. Das gilt auch, wenn sie zugleich auf dich wartet. Ohne diese Merkmale, mit abgelaufener Frist oder nach 180 min meldet der Dienst wie bisher nach 15 min Stillstand. Sitzungen vor `phase8_complete` und die Platzbelegung (#891) bleiben unverändert.
- Doku: `docs/dirigent.md`. Tests: `tests/test_dirigent_stillstand_hintergrund_1077.py`.

## [4.67.3] - 2026-12-17

### Fixed — Dirigent gibt Registrierungen ohne lebende Sitzung frei (#1143)
- `dirigent_registrierung.beobachten()`, je Auftragsrunde aus `dirigent_dienst._auftrag_lauf`: Offene, eigene Aufgaben mit aktiver Registrierung bekommen eine Uhr (`registrierung_uhr.json` im Dienst-Ordner, überlebt den Neustart). Sitzung sichtbar (mit oder ohne Kennung): Rechner der Sitzung gemerkt, Uhr gelöscht; frischer Start: Uhr gelöscht. Nach 30 Minuten ohne Unterbrechung entsteht der Vermerk aus #966, der nächste Lauf gibt über den vorhandenen Weg frei und startet die Aufgabe.
- Vor dem Vermerk zusätzlich: `Erreichbar: herdr`, Rechnerliste lesbar, alle festen Rechner antworten, der gemerkte Rechner der Sitzung antwortet (auch ein mobiler); ohne gemerkten Rechner alle bekannten. Sonst Störung `registrierung_unsicher` (eine Klärungssitzung je Lage, entfällt mit sichtbarer Sitzung oder freier Registrierung). Cloud-Registrierungen: keine Uhr, keine Freigabe, keine Meldung.
- Vermerke aus der Beobachtung sind gekennzeichnet (`beobachtet`, gemerkter Rechner): Die Freigabe wiederholt die Prüfung im selben Lauf und verwirft den Vermerk, wenn die Sitzung lebt, die Lage unsicher oder der Vermerk älter als 10 Minuten ist; #966-Vermerke bleiben unverändert. Lücke in der Beobachtung über 10 Minuten: Frist beginnt neu, eine bestehende Meldung bleibt (Anlauf-Zähler läuft weiter). Aufgabe nicht mehr offen oder ohne Registrierung: Uhr und Vermerk weg. gh-Fehler: Uhr, Rechner und Meldung bleiben.
- Registrierung wird im Ordner des richtigen Repos gelesen: der gh-Cache in `lage_uebersicht` merkt sich den Ordner, bei anderem Ordner eigene Abfrage.
- Der Probelauf schreibt die Uhr nicht.
- Tests: `tests/test_dirigent_registrierung_1143.py`.

## [4.67.2] - 2026-12-17

### Fixed — AC-Zeilen mit Ankreuzkästchen werden erkannt (#758)
- `core/hooks/hook_utils.py`: `extract_ac_entries` erkennt `- [ ] **AC-1:** …` (auch `[x]`, `[X]`) wie Einträge ohne Kästchen; das Kästchen gehört nicht zum Rohtext, die Prüf-Checkliste startet je AC offen. Prüfer, Edit-Gate und `spec-check` sehen damit alle ACs, die Mindestlänge gilt auch hier.
- `core/agents/spec-writer.md`: Vorlage zeigt nummerierte Einträge `- **AC-1:** Given … / When … / Then …`. Tests: `tests/test_ac_ankreuzkaestchen_758.py`.

## [4.67.1] - 2026-12-17

### Fixed — Stillstand ohne Aufgabennummer erreicht den PO (#1144)
- Störungen ohne eigene Aufgabennummer (`stillstand`, `fehler`) bekommen ein Anker-Issue: beim Epic das Epic-Issue, bei der Kette das erste offene Glied (`dirigent_stoerung.anker_von`). Dorthin gehen das Ergebnis der Fragesitzung und nach drei Anläufen ohne Ergebnis die Schlussfrage („Vorhaben steht still“, Neustart per Kommentar „nochmal“, das Issue bitte nicht schließen). Bisher endete der Fall still mit „kein Issue“.
- Wartet der Fall auf den PO (offene Frage oder Schlussfrage), steht das Anker-Issue einmal als „wartet auf dich“ in `wartet.json`, `stand.json` und im Lagebild; nach einem Soll/Ist-Ausfall kommt es zum alten Stand von `wartet.json` dazu.
- Ist das Anker-Glied inzwischen geschlossen, fragt er einmal am neuen ersten offenen Glied. Ist der Issue-Status nicht lesbar, sendet er nichts und versucht es im nächsten Lauf erneut. Altbestand mit `ohne_issue` holt die Schlussfrage nach.
- Kein Telegram. Störungen mit Aufgabennummer und PO-Fälle bleiben unverändert.
- Tests: `tests/test_dirigent_stillstand_1144.py`.

## [4.67.0] - 2026-12-17

### Added — Lagebild in der Ticket-Spalte der Herdr-App (#1118, Epic #1112)
- `core/herdr-app/openspec-tickets/lagebild.js` (neu): reine Funktionen für den Abschnitt „LAGEBILD · Stand hh:mm“ unter den Karten: Epic der fokussierten Sitzung (Label `openspec.ticket` oder „#N“ im Namen, Repo = Projekt; das Epic selbst, dann eines mit offener Zeile, dann das erste), Zeilentexte je Zustand, „N fertig“, „Ausfall, Stand hh:mm“, Meldungen „Kein Lagebild vorhanden“, „Lagebild nicht lesbar“, „Rechner des Dirigenten nicht erreichbar“ (mit letztem Stand), „VERALTET“ ab 6 und „Dienst steht“ ab 15 Minuten; Laden ohne Überlappung, Zeitablauf nach 60 s, verspätete Antworten werden verworfen.
- `core/herdr-app/openspec-tickets/main.js`, `modell.js`: liest `lagebild.json` per `readTextFile` beim Start und im 30-s-Takt; mit Epic zeigen die Karten nur dessen Sitzungen, die übrigen hinter der aufklappbaren Zeile „N weitere Sitzungen“ / „N wartet auf dich“; ohne Epic „Kein Epic für #58“ bzw. „Kein Epic für diese Sitzung“ und alle Karten.
- `scripts/herdr_app_leiste.py`: kopiert `lagebild.js` mit; `einrichten --dirigent <Maschine>` schreibt `dirigent: {rechner, pfad}` in `installation.json` (ohne Option bleibt der frühere Wert, sonst der eigene Rechner).
- Doku: `docs/bedienung.md`, `docs/dirigent.md`, `docs/architektur.md`. Tests: `tests/test_herdr_app_lagebild_1118.py`, `tests/test_herdr_app_ticketspalte_1117.py`.

## [4.66.1] - 2026-12-17

### Fixed — Worktree-Sitzungen lesen den gemergten Stand auch ohne origin/HEAD (#885)
- `config_loader.merged_config_text`: Fehlt im Haupt-Ordner der Verweis `refs/remotes/origin/HEAD` oder zeigt er ins Leere, gilt der Stand von `origin/main`, ersatzweise `origin/master`. Ein einziger `git for-each-ref` liest die drei Verweise, Namen werden exakt verglichen (`origin/main/x` zählt nicht); höchstens 5 git-Aufrufe, Zeitgrenze 3 s. Zeigt `origin/HEAD` nicht unter `refs/remotes/origin/` oder ist er nicht symbolisch, gilt weiter der Haupt-Ordner. `load_config`, `trusted_config`, `evidence_gate` und `deploy_autonomous` folgen automatisch.
- `config_source_note()` nennt den genutzten Verweis, etwa `gemergter Stand (origin/main)`.
- Bekannte Grenze: Heißt der Hauptzweig weder `main` noch `master`, kann ohne `origin/HEAD` ein alter `origin/main` gelten.
- Tests: `tests/test_worktree_config_885.py`.

## [4.66.0] - 2026-12-17

### Added — Leitstand-Sitzung bekommt das Lagebild bei jeder Nachricht (#1097, Lagebild 3/6)
- `core/hooks/dirigent_sitzung.py` (neu), als `UserPromptSubmit`-Hook in `hooks/hooks.json` (Zeitgrenze 5 s): Eine Sitzung, deren herdr-Bereich (`HERDR_WORKSPACE_ID`) in `auftraege.json` bei einem Vorhaben als `bereich` steht, bekommt bei der ersten Nachricht Stand und die Zeilen ihrer eigenen Vorhaben (höchstens 1500 Zeichen), danach nur die Änderungen an Zustand, Phase, Grund oder Warten (höchstens 600) und ohne Änderung genau eine Zeile (höchstens 120). Zu Langes nach Dringlichkeit, nur ganze Einträge, Rest als „+N weitere: `dirigent.py lage`“. Ein fertiges Vorhaben (Abmeldezeile im `dirigent.log` oder Ereignis `vorhaben_fertig` im Lagebild, jünger als die erste Sichtung) wird einmal gemeldet, auch bevor das Lagebild neu geschrieben ist; ein abgebrochenes verschwindet still; danach schweigt der Hook. Zeilen eines Vorhabens mit Ausfall tragen „(Ausfall, Stand HH:MM)“ wie in `dirigent.py lage`.
- Der Stand kommt nur aus `lagebild.json` (`dirigent.log` dient allein als Fertig-Nachweis); Vorhaben und Ereignisse anderer Bereiche kommen nicht vor. Veraltetes, stehendes, fehlendes oder unlesbares Lagebild nennt den Hinweis wie `dirigent.py lage`. Lesestand je Sitzung in `gelesen/<session_id>.json` im Ordner des Dienstes. Sitzungen ohne Vorhaben merken nichts; der Hook fragt weder GitHub noch herdr und endet immer mit Exit 0.
- Doku: `docs/dirigent.md`. Tests: `tests/test_dirigent_sitzung_1097.py`.

## [4.65.0] - 2026-12-17

### Fixed — Lagebild bleibt bei Ausfällen und Sonderfällen richtig (#1126)
- `core/hooks/dirigent_lagebild.py`: „hängt fest“ wird nur noch durch ein nie ermitteltes Epic aus dem Repo des Vorgängers aufgehalten, nicht mehr durch leere Epics, Ketten oder Epics anderer Repos (F013). Scheitert das Schreiben von `lagebild.json` oder `kennungen.json`, werden dieselben Daten erneut geschrieben; ohne alte Datei wird nur nach einem Aufbaufehler gebaut (F014). `dirigent.py lage` zeigt „unbekannt“ statt „None von 5 frei“ (F017). Eine abgebrochene Kopie auf einen anderen Rechner ersetzt dort die alte Datei nicht mehr (F019). „gehört zu keinem Vorhaben“ nennt nur die fremden Vorgänger, die Zeile führt sie in `fremde_vorgaenger` (F021).
- `core/hooks/dirigent_po.py`: Eine offene Aufgabe, die auf einem nicht erreichbaren Rechner gehalten wird, gilt nicht als Stillstand; es startet keine Fragesitzung (F016).
- Bewusst belassen: F020 (Kopien nacheinander) und F022 (Rechnerliste ohne Vorhaben), Begründung in `docs/specs/fast/fix-1126-lagebild-randfaelle.md`.
- Tests: `tests/test_lagebild_randfaelle_1126.py`.

## [4.64.0] - 2026-12-17

### Added — Probelauf des Dirigenten (#1062, Epic #1060)
- `dirigent.py probe <Repo> '#<Epic>'` (neu, `core/hooks/dirigent_probe.py`): zeigt in Alltagssprache, was der Dienst im nächsten Lauf für dieses Epic täte (Aufgaben mit Zustand, erkannte Sitzungen, freie Plätze je Rechner, geplante Aktionen, nachrückende Aufgaben) und endet mit einem festen Hinweis, was nicht gezeigt wird. Braucht keinen angemeldeten Auftrag, nimmt die Sperre des Dienstes nicht, führt nichts aus und schreibt keine Datei. Die Lage entsteht wie im Dienstlauf, `dirigent.plan` bleibt die einzige Entscheidungsstelle; Starts, die der Dienst nach zwei Fehlstarts oder wegen zu vieler Starts auslassen würde, stehen mit Grund da. Falsche Argumente, eine kaputte Rechnerdatei oder ein Soll-/Ist-Fehler: eine verständliche Zeile, Exit 1.
- `dirigent._seit`, `dirigent._ist`, `dirigent_dienst.ist_sammeln`, `dirigent_abnahme.markieren`: Schalter `nur_lesen` (Standard aus, Verhalten des Dienstes unverändert). `dirigent_dienst.anstoss_verfall_rein` und `dirigent.belegt_je_rechner` als reine Teile herausgelöst.
- `docs/dirigent.md` (Tabelle „Benutzen“) und `core/commands/dirigent.md` (samt Skill) erklären den Probelauf.
- Tests: `tests/test_dirigent_probe_1062.py`.

## [4.63.0] - 2026-12-17

### Added — Ticket-Spalte rechts in der neuen Herdr-App (#1117, Herdr-App 5/7)
- `core/herdr-app/openspec-tickets/` (neu): Mod für die Herdr-App. Je Claude-Sitzung eine Karte mit Ticket, Schritt, Fortschritt und Projekt, gruppiert nach „Du bist dran“, „Claude arbeitet“, „Wartet, nicht auf dich“ und „Ohne Ticket“, am längsten Wartendes zuerst. Liest die Labels `openspec.*` live, schreibt nichts; Klick springt zur Sitzung.
- `scripts/herdr_app_leiste.py` (neu): `einrichten`, `entfernen`, `status`. Leitet ein eigenes Layout `openspec` aus dem mitgelieferten der App ab und schaltet um; Einstellungen, mitgelieferte und fremde Dateien bleiben unverändert, Entfernen stellt die vorherige Ansicht wieder her.
- Bedienung: „Richte die Ticket-Spalte in der Herdr-App ein“ (`docs/bedienung.md`). Bekannte Randfälle: #1127.
- Tests: `tests/test_herdr_app_ticketspalte_1117.py`.

## [4.62.0] - 2026-12-17

### Added — Übergabe und Start neuer Sitzungen in der neuen Herdr-App (#1116, Herdr-App 4/7)
- `workflow.py handoff --start` und `handoff --same --start` starten in der neuen Herdr-App die Folgesitzung in einem eigenen Bereich `#N Titel`, mit dem ganzen Auftrag im Startbefehl (`herdr-app do space.new`). Meldet die App einen Fehler, läuft der Start über `hc run` im Bereich der Vorgängerin; nach einem Zeitlimit gibt es keinen zweiten Start.
- Als gestartet gilt die Sitzung erst, wenn Claude im neuen Terminal nachweislich läuft (höchstens 20 s); sonst wird das Terminal beendet und `STARTED=no` mit Grund gemeldet.
- `handoff --close-prev` und der Hintergrund-Läufer beenden die Vorgängerin per `hc kill` unter denselben Bedingungen wie im alten herdr; danach wird nur die Auftragsdatei mit Übergabe-Vermerk auf genau dieses Terminal entfernt.
- `core/hooks/herdr_app.py` (neu) kapselt die Aufrufe; Vermerke und Zeiger nennen in der App die Terminal-ID. Das alte herdr ist unverändert.
- Tests: `tests/test_herdr_app_uebergabe_1116.py`.

## [4.61.0] - 2026-12-17

### Added — Claude weiß beim Start, in welcher Umgebung es läuft (#1115, Herdr-App 3/7)
- `core/hooks/herdr_env.py`: `start_hinweis()` nennt in höchstens 600 Zeichen die Umgebung (neue Herdr-App, altes herdr, keine) und die passenden Befehle zum Starten, Anschreiben und Auflisten von Sitzungen; in der neuen App mit Verweis auf `hc --skill` und `herdr-app --skill` und ohne Befehle des alten herdr.
- `core/hooks/session_banner.py`: gibt den Hinweis bei jedem Startanlass (auch clear und compact) an Claude weiter; die sichtbare Startzeile bleibt gleich. Entfällt in Cloud-Sitzungen und mit `herdr.enabled: false`.
- Tests: `tests/test_umgebung_banner_1115.py`.

## [4.60.0] - 2026-12-17

### Added — Claude-Gespräch in der neuen Herdr-App nach Absturz oder Neustart fortsetzen (#1113, Epic #1112 Schritt 1)
- `core/hooks/herdr_resume.py` (neu, SessionStart und PostToolUse `EnterWorktree|ExitWorktree`): meldet der neuen Herdr-App per signierter Steuerzeile (OSC 7577), wie das Gespräch weitergeht, samt Ordner und Startschaltern wie `--model`. Gilt auch nach `/clear` und nach dem Wechsel in eine Arbeitskopie. Eine Sitzung ohne Nachricht startet frisch. Außerhalb der App ein No-op, fail-open.
- Wächter-Prozess je Sitzung: hält die Meldung gültig, wenn Claude als erstes Programm des Terminals per `kill -9` endet; er endet mit Claude.
- Bekannte Grenze: Läuft unter Claude eine Shell weiter, startet die App nach einem reinen Claude-Absturz nichts neu (herdrdev/herdr-core#605).
- Tests: `tests/test_herdr_resume_1113.py`.

## [4.59.0] - 2026-12-17

### Added — Arbeitsstand als Labels in der neuen Herdr-App (#1114, Herdr-App 2/7)
- `core/hooks/herdr_env.py` (neu): gemeinsame Erkennung der Umgebung, `umgebung()` liefert `herdr` (altes herdr, gewinnt bei beiden), `hc` (neue App, `HC_TERMINAL_ID`) oder `None`.
- `core/hooks/herdr_bridge.py`: In der neuen App setzen `report_workflow`, `report_active` und `clear` per `hc label` die Labels `openspec.ticket`, `.phase`, `.step`, `.next`, `.turn` (`du`, `claude`, `wartet`) am eigenen Terminal und entfernen sie ohne laufenden Workflow. Höchstens 1 s je Meldung, fail-open; `herdr.enabled: false` schaltet auch das ab. Das alte herdr ist unverändert.
- `core/hooks/issue_claim.py`: Registrierung nennt in der neuen App `Erreichbar: Herdr-App <ID>`.
- Tests: `tests/test_herdr_app_labels_1114.py`; `tests/conftest.py` entfernt `HC_TERMINAL_ID` und `HC_TERMINAL_SOCKET`, damit Testläufe die Labels der laufenden Sitzung nicht überschreiben.

## [4.58.0] - 2026-12-17

### Added — Lagebild: eine Quelle für Dienst, Stand und Seitenleiste (#1095, Lagebild 1/6)
- Neues Modul `core/hooks/dirigent_lagebild.py`: ordnet jeden Teil eines Vorhabens genau einem Zustand zu (`arbeitet`, `steht`, `wartet_auf_po`, `ausgeliefert`, `als_naechstes`, `wartet`, `haengt_fest`, `fertig`). `dirigent.plan` startet nur noch Zeilen mit `als_naechstes` dieser Zuordnung; `stand.json` wird daraus abgeleitet. Behebt #885: eine Sitzung ohne Workflow-Token oder eine bloße Registrierung steht nicht mehr unter „als Nächstes“.
- Der Dienst schreibt nach jedem Lauf `lagebild.json` (atomar, Ordner des Dienstes): Kopf mit `version`, `zeitpunkt`, `rechner` (Name, erreichbar, Plätze, frei), `ereignisse` (letzte 50); je Vorhaben Schlüssel, Art, Titel, `bereich`, `zeitpunkt`, `ausfall` und Zeilen mit `kennung`, `repo`, `n`, `titel`, `zustand`, `phase`, `modell`, `rechner`, `seit`, `wartet_auf`, `grund`, `pane`. Kennungen (`A<n>`) in `kennungen.json`, nie zweimal vergeben. Bei Ausfall von GitHub oder herdr bleiben die letzten Zeilen mit `ausfall: true`; Aufgaben, die zuletzt auf einem jetzt nicht erreichbaren Rechner liefen, gelten als belegt und starten nicht anderswo neu. Nach Fehlstarts gesperrte Aufgaben stehen als `wartet` mit Grund. Ohne lesbare `kennungen.json` gelten die Kennungen der letzten Datei. `vorhaben_fertig` nur beim Abmelden eines erledigten Vorhabens, die zuletzt fertigen Aufgaben bekommen dabei `fertig`.
- `dirigent.py lage [--json]` zeigt das Lagebild ohne eigene Abfrage, mit „VERALTET, Stand vor N Min“ (ab 6 Min), „Dienst steht“ (ab 15 Min), „Kein Lagebild vorhanden“.
- `auftrag add` merkt den herdr-Bereich der aufrufenden Sitzung (`bereich`, aus `HERDR_WORKSPACE_ID`).
- Soll trägt Issue-Titel und offene externe Vorgänger (`vorgaenger_extern`); das Modell liest der Dienst vom Bildschirm (`OPENSPEC_MODELL_LESEN=0` schaltet ab, in Tests Standard).
- Kopie von `lagebild.json` nach jedem Schreiben auf jeden anderen Rechner der Rechnerdatei mit `ssh`-Eintrag, der im Lagebild als erreichbar steht (`~/.openspec/dirigent/lagebild.json`, atomar, `bereich` dort null); ein Fehlschlag gibt eine Protokollzeile, bricht den Lauf nicht ab und löst keine Störungs-Sitzung aus. `OPENSPEC_LAGEBILD_VERTEILEN=0` schaltet ab (in Tests Standard).
- Doku: `docs/dirigent.md` (Lagebild, Befehl `lage`, Kopie auf andere Rechner). Tests: `tests/test_dirigent_lagebild_1095.py`, `tests/test_dirigent_lagebild_verteilen_1095.py`.

## [4.57.0] - 2026-12-17

### Added — Taktgeber des Dirigenten im Plugin (#1082, Dirigent-Umzug 2/6)
- `scripts/dirigent-takt.sh` (neu): Taktgeber für Cron, übernommen aus der Server-Vorlage ohne festen Secrets-Pfad und ohne private Verweise. Eigener Checkout (`git clone` bzw. `fetch` + `reset --hard origin/main`), genau ein `dirigent.py run`, Sperre per `flock`, Erfolgsstempel nur bei Erfolg. Variablen und Standardwerte unverändert (`DIRIGENT_TAKT_CHECKOUT`, `_REPO`, `_STAMP`, `_LOCK`); Heartbeat nur mit gesetzter `DIRIGENT_TAKT_HEARTBEAT_URL`, genau einmal.
- `docs/dirigent.md`: Abschnitt „Takt einrichten“ (Skript der neuesten installierten Version finden, erster Lauf, Cron-Zeile mit Protokoll auf das Skript im eigenen Checkout, `PATH=<herdr-Ordner>:…` für herdr außerhalb der Standardorte, `%` in der Crontab, optionaler Heartbeat), Voraussetzungen `flock`, `timeout`, `git`, `python3`, `herdr`, `curl` nur für den Heartbeat; Hinweis zum privaten Repo gilt nur noch für die Seitenleiste.
- `core/commands/dirigent.md` (samt Skill): verweist auf das Plugin-Skript statt auf das private Repo.
- Tests: `tests/test_dirigent_takt_896.py` prüft jetzt das Skript aus dem Repo (übersprungen nur ohne `flock`), inklusive Einrichtungstest auf leerem Home unter Cron-Umgebung.

## [4.56.0] - 2026-12-17

### Added — Dirigent erkennt Sitzungen ohne Kennung und meldet sie einmal (#1061, Schritt 1)
- `core/hooks/lage_uebersicht.py`: Die Ersatznummer einer Sitzung ohne Token kommt zuerst aus der Marke `· #N` am Ende des Bereichsnamens, zuletzt aus `#N` am Ende des Bereichsnamens (etwa „Fundament #85“); `parse_agents` liefert zusätzlich `angemeldet`. Die Übersicht ändert sich nicht. Bewusste Änderung an #938: im Bereichsnamen zählt nicht mehr nur der Anfang.
- `core/hooks/dirigent.py`: neue Aktion `melden_ohne_kennung` (Text „Sitzung ohne Kennung auf <Rechner>: …“), wenn eine nicht angemeldete Sitzung ohne Token eine sonst startbereite Aufgabe besetzt (nicht frisch gestartet, nicht registriert, keine Sitzung mit Token, keine Fehlstart-Sperre). `_besetzt` reicht `angemeldet` durch.
- `core/hooks/dirigent_dienst.py`: Merker `ohne_kennung` (`rechner|pane` -> {issue, ts}) in `zustand.json`, damit je Fenster und Aufgabe nur einmal gemeldet wird. `core/hooks/dirigent_stoerung.py`: die Art ist klar, es startet keine Fragesitzung.
- `docs/dirigent.md`: Meldung und Abhilfe (Marke `· #N` anhängen oder Sitzung schließen).
- Tests: `tests/test_dirigent_ohne_kennung_1061.py`, angepasst `tests/test_dirigent_doppelstart_938.py`.

## [4.55.1] - 2026-12-17

### Fixed — Auto-Modus verlangt vom PO keinen Befehl, den Claude selbst ausführt (#1072)
- `core/hooks/workflow.py`: Im Auto-Modus wird eine gescheiterte Auslieferung zu „⏳ Läuft noch: Claude behebt die Auslieferung von #N: <Grund>“ (`cmd` `/60-validate #N`), ein gescheitertes Deploy bei `deploy.autonomous` zu „Claude behebt das Deploy von #N …“ (`cmd` `/70-deploy #N`). Der Grund kommt per fester Textsuche aus `ship_note`/`deploy_note` (`fail_reason`), technischer Rohtext erscheint nicht. Ein Wartevermerk geht nur vor, wenn `waiting_at` nicht älter als `ship_at` bzw. `deploy_at` ist.
- Ebenfalls nur im Auto-Modus: „ausgeliefert, nicht abgeschlossen“ (#1015) ist ⏳ „Claude schließt #N ab …“; `/00-intake` und das nächste Issue aus einem nicht autarken Auftrag werden zur Frage ohne Befehl. Ohne `deploy.autonomous` bleibt `❗ Du: /70-deploy #N` (#707). Modus `manual` unverändert.
- `core/hooks/herdr_bridge.py`: `build_report` setzt bei ⏳ mit Befehl `next` auf diesen Befehl und leert `wartet`/`wartet_bis`; im autonomen Auto-Modus meldet Phase 8 bei laufendem oder gescheitertem Deploy den Stand `DEPLOY`. `deploy-status` meldet dann an die Seitenleiste (nicht bei anderem aktiven Workflow). So stößt der Dirigent eine ruhende Sitzung einmal an.
- Befehle `60-validate`, `70-deploy` (samt Skills), `docs/bedienung.md`, `docs/dirigent.md`.
- Tests: `tests/test_anzeige_auto_modus_1072.py`, angepasst `test_du_zeile_773.py`, `test_plan_kopf_und_auslieferung_612.py`, `test_ship_endstate_1015.py`, `test_ship_upgrade_plan_1021.py`.

## [4.55.0] - 2026-12-17

### Added — Hauptordner nach Übernahme auf main selbst nachziehen, auch aus dem Worktree (#1069, Epic #1060)
- `core/hooks/session_banner.py`: gemeinsamer Kern `sync_folder(folder, *, fetch_timeout, deadline, default_branch_only)` mit Ergebnis `SyncResult` (`aktuell`, `nachgezogen`, `lokal_voraus`, `nicht_nachgezogen`, `nicht_messbar`); wirft nie. Ausschlussgründe in Alltagssprache: offene Änderungen an versionierten Dateien, laufender Merge/Rebase, eigene Commits, Hauptordner auf anderem Zweig oder detached (nur bei Auslösern aus einem Worktree), gescheiterter Fast-Forward (Rückstand wird neu gemessen, 0 gilt als erledigt), Zeitbudget. Standardzweig = `origin/HEAD`, sonst `main`, dann `master`. Der Banner ruft den Kern, Verhalten unverändert (#185, #399).
- `session_singleton_guard.py sync-main` funktioniert auch aus einem Worktree und wirkt auf den Hauptordner (erster Eintrag von `git worktree list`). Die Entscheidung aus #169 („nur im Hauptordner“) entfällt; freie Git-Befehle im Hauptordner bleiben gesperrt.
- `core/hooks/post_bash.py`: zieht nach erfolgreichem `git push` auf den Standardzweig (Ziel aus `-> <zweig>` in stdout/stderr, ersatzweise Refspec) und nach `gh pr merge` (auch PostToolUseFailure) aus einem Worktree nach, auch bei `framework.enabled: false`. Hinweis an Claude nur, wenn der Hauptordner zurückliegt und nicht nachgezogen wurde. Mehrere Hinweise (Unter-Issue, Kontextgröße, Hauptordner) kommen als EIN JSON-Objekt.
- `scripts/ship.py`: nach erfolgreichem Merge `sync-main` als Unterprozess (20 s), vor `start_plugin_refresh`; Exit-Code unverändert, offline stumm.
- Schalter `main_folder.auto_sync` (Vorgabe `true`, `config.yaml`, `config_loader`, `ci_spec_gate`-Fallback); gilt nur für den Automatismus, nicht für `sync-main`.
- Doku: `docs/bedienung.md` (Worktree-Abschnitt, Einstellungen), `docs/architektur.md`.
- Tests: `tests/test_main_folder_sync_1069.py`; `tests/test_sync_main_169.py::test_sync_aborts_in_worktree` umgekehrt.

## [4.54.2] - 2026-12-17

### Fixed — Dirigent schließt die ruhende Vorgängerin nach „nicht erreicht“ (#1076)
- `core/hooks/dirigent_fenster.py`: Einträge in `fenster.json` tragen `erstmals` (erster Zeitpunkt, zu dem das Fenster bekannt war; nie überschrieben, Bestandseinträge erhalten es beim ersten Lauf). `merken()` nimmt optional `jetzt`. Steht die Abnahme einer Aufgabe auf `nicht_erreicht` und war das Fenster schon vor diesem Zeitpunkt (`seit`) bekannt, gilt es als Vorgängerin: Sie wird nach 600 Sekunden Ruhe auch bei offener Aufgabe geschlossen, tokenlos oder mit dem Token der Aufgabe in `phase8_complete`. Alle übrigen Schutzregeln aus #1071 gelten weiter. Nach dem Schließen wird die Freigabe der Registrierung neu vorgemerkt, die bestehende Kette gibt frei und startet die Nacharbeit. Der Rückfall erfasst zusätzlich Sitzungen mit Token (nur erfassen, nicht schließen).
- Doku: `docs/dirigent.md` Abschnitt „Fenster schließen“.
- Tests: `tests/test_dirigent_fenster_nacharbeit.py`.

## [4.54.1] - 2026-12-17

### Fixed — Dirigent meldet wartende und hängende Sitzungen ohne Workflow-Token (#1075)
- `core/hooks/dirigent.py`: `_ist` liest Sitzungen ohne Token mit bekannter Aufgabe (Ersatz-Nummer aus Pfad, Titel, Bereichsname; sonst Start-Merker `dirigent_fenster.zuordnung()` aus #1071, gleiches Repo) mit denselben Daten wie andere Sitzungen (Status, `next`, Wartevermerk, Hintergrundlauf, Zustand aus `state`) und führt sie in derselben Zustandsuhr (`dirigent-seit.state`). Eine nur über den Start-Merker bekannte Aufgabe gilt jetzt auch als belegt. Ein Start-Merker mit anderer Fensterkennung (`terminal`) als die Sitzung gilt nicht.
- `plan()` erzeugt für diese Sitzungen ausschließlich Meldungen (`melden_wartet`, `melden_geplant`, `melden_steht`, `melden_haenger`, `melden_pausiert`); nie `anstossen`, `wecken`, `schliessen` oder einen zweiten Start. Arbeitend oder mit Hintergrundlauf ohne Token: erst nach der Obergrenze (180 min) `melden_haenger`, kein `melden_steht`. Kein `melden_steht`/`melden_haenger` (aber `melden_wartet`), wenn dieselbe Aufgabe (Repo und Nummer) eine Sitzung mit Token hat (Rest-Fenster) oder der Workflow ausgeliefert ist: jüngste Registrierung am offenen Issue in `phase8_complete` freigegeben, keine aktive (`lage_uebersicht._gh_issue` liefert `fertig`, neu `workflow_fertig()` aus demselben Cache, keine weitere Abfrage). Geschlossene Aufgaben: keine Meldung, das Schließen bleibt bei #1071.
- `core/hooks/dirigent_dienst.py`: `ist_sammeln` gibt `besetzt`-Einträgen das Repo mit; damit stehen sie mit `repo#nummer` im Protokoll, in `wartet.json` und in `stand.json` (`wartet_auf_po`).
- `core/hooks/lage_uebersicht.py`: `_gh_issue` liefert `fertig`; neu `workflow_fertig()`.
- Doku: `docs/dirigent.md` Abschnitt „Was er von dir braucht“.
- Tests: `tests/test_dirigent_wartet_ohne_workflow_1075.py`.

## [4.54.0] - 2026-12-17

### Changed — Dirigent misst die Auslastung selbst (#1066)
- Neu `core/hooks/dirigent_messung.py`: ein Messskript (sh) für Linux (`/proc/meminfo`, `/proc/loadavg`, Kernzahl) und macOS (`sysctl`: Druckstufe, `hw.ncpu`, `vm.loadavg`). Der eigene Rechner wird per `sh -c` gemessen, andere Rechner mit `ssh` und Plätzen per `ssh -o BatchMode=yes -o ConnectTimeout=5 -- <ssh>`, nur lesend; Rechner ohne `ssh` oder ohne Plätze nicht.
- `dirigent_rechner.kapazitaet_holen` ruft nicht mehr `lage.py --kapazitaet` aus `henemm-infra`; die Auslastungssperre wirkt damit ohne dieses Repo. Schwellen unverändert (Linux unter 5 % verfügbarer Speicher, macOS Druckstufe ab 4, Load ≥ Kerne).
- Gelingt keine Messung, nennt die Protokollzeile `kapazitaet` kein `lage.py` mehr; nichts wird gesperrt.
- Doku: `docs/dirigent.md`, `core/commands/dirigent.md`.
- Tests: `tests/test_dirigent_messung_1066.py` (Skript echt unter `sh` mit Fake-`/proc` und Fake-`sysctl`); angepasst `test_dirigent_rechner_963.py` (AC-9).

## [4.53.1] - 2026-12-17

### Fixed — Dirigent schließt Fenster fertiger Aufgaben auch ohne Workflow-Token (#1071)
- `core/hooks/dirigent_fenster.py` (neu): Ablage `fenster.json` (`rechner|pane` → Aufgabe, Fensterkennung, Ruhe-Stand; dazu die betreuten Projekte) und Schließlauf `lauf()`. Geschlossen wird eine tokenlose Sitzung erst nach 600 Sekunden ununterbrochener Ruhe (idle/done, kein Hintergrundlauf, keine Rückfrage, lesbarer Bildschirm mit Eingabebox, unveränderte Eingabezeile und `state_change_seq`, allein im Bereich, kein Sonderfenster) und nur bei geschlossener Aufgabe; der Status wird erst nach der Frist abgefragt. Rückfall ohne Starteintrag: Bereichsname `#N` in einem Projekt mit laufendem oder früherem Auftrag. `zuordnung()` liefert die Einträge (für #1061).
- `core/hooks/dirigent_dienst.py`: `_starten` merkt Fenster und Aufgabe; `run` ruft den Schließlauf vor dem Ausstieg ohne Auftrag. `plan()` bleibt unverändert.
- `core/hooks/lage_uebersicht.py`: `parse_agents` liefert `bereich`, `terminal`, `seq`; neu `bildschirm()` (None = unlesbar) und `eingabe_aus_text()`.
- Doku: `docs/dirigent.md` Abschnitt „Was er selbst tut“.
- Tests: `tests/test_dirigent_fenster_1071.py`.

## [4.53.0] - 2026-12-17

### Changed — Dirigent liest Rechner aus einer eigenen Datei (#1049)
- Rechner, Plätze und Ortsregel stehen in `<Dirigent-Ordner>/rechner.json` (Vorgabe `~/.openspec/dirigent/rechner.json`): `plaetze`, `ssh`, `mobil`, `ordner`, `arbeitsordner`, `zugang` und neu `ohne_repos`. Die Reihenfolge der Datei ist die Reihenfolge der Ortswahl (Aufgaben, Abnahmen, Klärungssitzungen). Keine fest eingetragenen Rechner mehr im Code.
- Ort-Label `ort:<rechner>` (klein, Leerzeichen als `-`); `ort:imac` wirkt wie bisher. Ein `ort:`-Label ohne passenden Rechner sperrt die Aufgabe (vorher ignoriert).
- Klärungssitzungen: erster Rechner mit Plätzen nur, wenn herdr ihn kennt und er antwortet; sonst der eigene Rechner.
- Rechnernamen nur wie in herdr erlaubt (A–Z, a–z, Ziffern, Leerzeichen, `.`, `_`, `-`); andere machen die Datei ungültig.
- Eigener Rechner: `OPENSPEC_DIRIGENT_RECHNER`, sonst Eintrag mit `zugang: lokal`, sonst der einzige ohne `ssh`, sonst der Systemname; seine Sitzungen werden ohne `--machine` abgefragt. Ohne Datei nur er, mit 1 Platz.
- Kaputte Datei (im Übergang auch die alte `rechner.json`): Der Dienst startet, schließt und stößt nichts an, schreibt Pfad und Grund nach `dirigent.log` und endet mit Exit 1; `dirigent.py plan` meldet den Grund als `fehler`.
- Weitere Rechner der Sitzungsabfrage ohne Projekteintrag `herdr.plan_pane.machines`: die Rechner mit Plätzen aus der Datei statt der Plugin-`config.yaml`.
- Übergang bis #1050: Fehlt die Datei oder enthält sie keinen Eintrag mit `plaetze`, gelten `rechner.json` und `sitzung-starten.sh` aus `henemm-infra` weiter (Reihenfolge der bisherigen Ortswahl); einmal am Tag ein Hinweis mit dem neuen Pfad im Protokoll.
- Doku: `docs/dirigent.md` (Einrichtung mit Beispiel), `core/commands/dirigent.md`.
- Tests: `tests/test_dirigent_rechnerdatei_1049.py`; `tests/conftest.py` gibt allen Tests die bisherige Rechnerliste als Einstellungsdatei in einem eigenen Ordner; angepasst `test_dirigent_rechner_963.py` (keine festen Ersatzwerte mehr), `test_dirigent_arbeitsordner_1046.py`, `test_dirigent_ortsregel_888.py`, `test_dirigent_dienst_895.py`, `test_dirigent_registrierung_966.py`, `test_dirigent_ausfall_983.py`.

## [4.52.2] - 2026-12-17

### Fixed — Worktree-Sitzungen lesen die Projekt-Config aus dem gemergten Stand (#885)
- `core/hooks/config_loader.py`: neu `merged_config_text(root)` liefert in einer echten Worktree-Sitzung den Config-Text aus `refs/remotes/origin/HEAD` (Kandidaten nach `CONFIG_NAMES`, gelesen als `ref:./pfad`, Root-`config.yaml` ohne Plugin-Schlüssel übergangen wie #372). Rückfall auf den Haupt-Ordner: Sitzung im Haupt-Ordner (dann kein git-Aufruf), `origin/HEAD` fehlt oder zeigt nicht unter `refs/remotes/origin/`, keine Config in origin, eingecheckter Symlink als Config, eigene Änderung an einem Kandidaten im Haupt-Ordner (uncommittet, untracked, ignoriert oder committet, nicht gemergt; eine App-`config.yaml` ohne Plugin-Schlüssel zählt nicht), git-Fehler oder Timeout (höchstens 2 s je Aufruf, 3 s gesamt). Kandidaten per einem `git ls-tree`, alle Aufrufe mit `--no-optional-locks` (kein Schreiben von `.git/index`). `GIT_DIR`, `GIT_WORK_TREE` u. ä. lenken nicht um.
- `load_config`, `config_source_note` (nennt „gemergter Stand (origin/HEAD)“ oder den Pfad im Haupt-Ordner), `_worktree_secrets_section` (#292, Grundmuster bleiben Untergrenze), `workflow.trusted_config`, `workflow._merged_deploy_autonomous` (#707) und `evidence_gate._raw_config_mentions_gate` lesen dieselbe Quelle. `settings.local.json` kommt weiter aus dem Haupt-Ordner und hat Vorrang.
- Folge: `qa_gate.py --run` meldet im Worktree nicht mehr „Kein Testbefehl konfiguriert“, wenn der Haupt-Ordner hinterherhinkt. #153 bleibt gültig: eine nur im Zweig geänderte Config wirkt erst nach dem Merge.
- Doku: `docs/bedienung.md` Abschnitt Einstellungen.
- Tests: `tests/test_worktree_config_885.py`.

## [4.52.1] - 2026-12-17

### Fixed — Stop-Lock greift nur, wenn die Nachricht selbst ein Halt ist (#754)
- `core/hooks/phase_listener.py`: Der Not-Aus sperrt nur noch, wenn ein Teilsatz der ersten oder letzten Zeile mit einem Stop-Wort beginnt und keine Verneinung enthält; der erste Teilsatz von Zeile 1 darf höchstens 2 Zusatzwörter haben, jeder andere keine (Füllwörter wie `bitte`, `jetzt`, `dann` zählen nicht). Eingefügte Blöcke (`<pasted_content>`), Codeblöcke, `>`-Zeilen, Zitate (auch „…“, «…», ‚…‘) und Klammern (auch verschachtelt) zählen nicht; Teilsätze trennen auch ` – ` und ` — `; lange Nachrichten werden in linearer Zeit geprüft. `Bitte prüfe, ob der Dienst nach dem stop wieder läuft` sperrt nicht mehr; `stop`, `bitte stopp`, `…, dann stopp.` sperren weiter.
- Die Aufhebung (`weiter`, …) folgt derselben Regel, nur in Zeile 1; ein Halt in derselben Nachricht gewinnt. Gilt auch im Pfad mit unsicherem Workflow-State (`_finish_unsafe()`) und für konfigurierte Phrasen.
- Sichtbar: Eine gesetzte Sperre meldet Auslöser und Freigabewort (`systemMessage`), ein erkanntes, aber verworfenes Stop-Wort einen Hinweis.
- `config.yaml`: `fortfahren` in `stop_lock.resume_keywords` ergänzt (wie im Code-Default). Doku nennt `halt` nicht mehr als Stop-Wort.
- Bewusste Haltungsänderung: Die frühere Regel „Not-Aus darf großzügig greifen“ entfällt zugunsten der Leitlinie „Flow vor Abwehr“ (#734); bekannte Grenzen stehen in der Spec `docs/specs/fix-754-stop-wort-fehlalarm.md`.
- Tests: `tests/test_stop_lock_clause_754.py`; angepasst `tests/test_phase_listener_keyword_guard.py`, `tests/test_phase_listener_go_discussion_170.py`, `tests/test_status_note_325.py` (Sperre meldet sich als `systemMessage`), `tests/test_fast_track_standard_742.py` (`resume_keywords` gewollt geändert).

## [4.52.0] - 2026-12-16

### Added — Dirigent erkennt Sitzungen in anderen Arbeitsordnern (#1046)
- `core/hooks/dirigent_rechner.py`: neu `ordner_zuordnung(cfg)` liest den optionalen Eintrag `"arbeitsordner": {"<issue-repo>": ["<ordnername>", ...]}` je Rechner aus `rechner.json`. Falsche Typen werden ignoriert; ein Ordnername unter zwei Repos desselben Rechners wird keinem zugeordnet.
- `core/hooks/lage_uebersicht.py` `collect_sessions`: Sitzungen aus eingetragenen Ordnern zählen auf diesem Rechner als Sitzungen des Issue-Repos (auch mit Ersatznummer und in der Gesamtliste). Der Eintrag gilt nur für seinen Rechner.
- `core/hooks/dirigent_dienst.py`, `core/hooks/dirigent_po.py`: Haben alle eigenen Repos des Epics einen `arbeitsordner`-Eintrag und sind alle offenen, nicht zurückgestellten Teile als „in Arbeit“ registriert, entsteht ohne erkannte Sitzung keine Störung `stillstand`. Fehlt eine Registrierung, wird Stillstand wie bisher gemeldet.
- `arbeitsordner` kommt aus der Plugin-Datei `~/.openspec/dirigent/rechner.json` (bzw. `$OPENSPEC_DIRIGENT_DIR`), `henemm-infra` ist dafür nicht nötig (`dirigent_rechner.arbeitsordner_zuordnung`). Ist sie lesbar, gilt nur ihr `arbeitsordner`; fehlt sie oder ist sie unlesbar, gilt der Eintrag aus `henemm-infra/scripts/rechner.json`. Plätze, `ordner` und übrige Angaben bleiben unverändert.
- Ohne Eintrag unverändert; Starts erfolgen weiter im Ordner des Issue-Repos. Beschreibung in `core/commands/dirigent.md` und `docs/dirigent.md`.
- Für `arbeitsordner` im Dienst zählen nur Repos offener, nicht zurückgestellter eigener Teile; ein geschlossener oder zurückgestellter Teil in einem Repo ohne Eintrag hebt die Regel nicht auf.
- Budget `core/commands/dirigent.md` 5300 → 5350 Bytes (Gesamtbudget aus #740 56 000 → 56 050); der Rechner-Absatz wurde dafür gestrafft.
- Tests: `tests/test_dirigent_arbeitsordner_1046.py`.

## [4.51.0] - 2026-12-16

### Added — Worktree-Pflicht je Projekt abschaltbar (#1048)
- Neu `worktree: required: false` in der Projekt-Konfiguration: Sitzungen im Hauptordner dürfen dann schreiben. Ohne Eintrag ändert sich nichts.
- `core/hooks/hook_utils.py::worktree_required(cwd)`: liest nur die wirksame Projekt-Datei per `yaml.safe_load` (nicht `settings.local.json`), zählt nur ein ausdrückliches `false` und nur, wenn die Git-Wurzel von `cwd` die Projekt-Wurzel ist; jeder Fehler lässt die Pflicht an.
- `core/hooks/session_singleton_guard.py`: Ausstieg vor der Override-Prüfung (kein Token, kein Sperr-Ereignis); die Sperrmeldung nennt die Einstellung, die nur der Projektinhaber setzt.
- `core/hooks/config_loader.py`: `worktree` in `PLUGIN_CONFIG_KEYS`, damit eine Root-`config.yaml` mit diesem Block wirkt und schreibgeschützt ist.
- `core/hooks/session_banner.py`: Starthinweis bei jeder Start-Quelle, auch bei abgeschaltetem Framework (dann ausschließlich dieser Hinweis).
- Doku: `docs/WORKFLOW_GUIDE.md` (Konfiguration, Risiken ohne Worktree).
- Tests: `tests/test_worktree_required.py`, `tests/test_session_banner.py`.

## [4.50.4] - 2026-12-16

### Added — Bedienungsanleitung und Dirigent-Doku (#1053)
- Neu `docs/bedienung.md`: Einrichten, erste Aufgabe, Freigabewörter, Auto-Modus, mehrere Aufgaben, Hilfe bei Sperren, Einstellungen.
- Neu `docs/dirigent.md`: Benutzen des Dirigenten samt heutiger Einschränkung auf fremden Rechnern (#1049, #1050).
- README: Einstieg über `/00-intake` statt veralteter Startbefehle, drei Wege, Worktree-Pflicht, `/dirigent`, Einstellungen `autonomy` und `stop_lock`.
- `docs/WORKFLOW_GUIDE.md` berichtigt: Stop-Wörter (`anhalten` statt `halt`), `override` gilt eine Stunde statt einmal, Direkt-Weg und Auto-Modus ergänzt.
- `CLAUDE.md`: Regel, dass Änderungen am Bedienen die Anleitung mitändern.

## [4.50.3] - 2026-12-16

### Fixed — Dirigent: kein Stillstand, wenn alles Offene zurückgestellt ist (#1044)
- `core/hooks/dirigent_po.py`, `_steht`: Sind alle Soll-Einträge erledigt oder mit `status:deferred` zurückgestellt, ist das kein Stillstand. Bisher startete `_bereit` zurückgestellte Issues nicht, `_steht` zählte sie aber als offen, und nach 15 Minuten kam eine Fragesitzung `stillstand`.
- Unverändert: Gibt es daneben ein offenes, nicht zurückgestelltes Teil, wird Stillstand weiter gemeldet.
- Tests: `tests/test_dirigent_stillstand_deferred_1044.py`.

## [4.50.2] - 2026-12-16

### Fixed — Dirigent: Reste aus dem Fehlstart-Fix (#1035)
- `core/hooks/dirigent_fehlstart.py`, `core/hooks/dirigent_dienst.py`: Zeigt der Bildschirm beim ersten Fehlstart `Unknown command` oder `Unknown skill`, startet der Dienst das Issue beim zweiten Versuch mit dem Kurzbefehl `/00-intake #N`. Bei jeder anderen Ursache und bei unlesbarem Bildschirm bleibt der volle Name `/agent-os-openspec:00-intake #N` (F011).
- Ruht eine frisch gestartete Sitzung am Nutzungslimit, wird wie bisher nur die Frist neu gesetzt. Ist der Rechner laut Dienst nicht (mehr) gesperrt und steht nur noch die Limit-Meldung oder ein Pauseneintrag, gilt das höchstens 6 Stunden ab der ersten Limit-Beobachtung ohne Rechnersperre (`limit_seit` im Vermerk; die Zeit der Sperre zählt nicht mit, auch wenn der Dienst währenddessen nicht lief); ohne Limit fällt `limit_seit` weg; danach zählt es als Fehlstart und der Bereich wird geschlossen. Ein neuer Start setzt die Zählung zurück (F012).
- `dirigent.py fehlstart frei` nimmt dieselbe Sperre `dirigent.lock` wie der Dienstlauf, wartet bis zu 120 Sekunden und meldet sonst einen Fehler mit Rückgabe 1, ohne etwas zu schreiben (F013).
- Unverändert: zwei Fehlstarts sperren ohne Zeitablauf; ein gültiges Nutzungslimit zählt nicht.
- Tests: `tests/test_dirigent_fehlstart_reste_1035.py`.

## [4.50.1] - 2026-12-16

### Fixed — Keine Eskalation nach der Auslieferung, liegen gebliebene Stände (#1038)

- Nach fertiger Auslieferung (`ship_status: done`) nennen `endstate`, Plan und Seitenleiste keine „PO-Entscheidung nach zweitem BROKEN“ mehr; vor der Auslieferung und nach einem Rücksprung gilt #794 unverändert (`next_step` in `core/hooks/workflow.py`).
- `ship-sweep` schließt ausgelieferte Stände ab, die in `phase7_validate` liegen geblieben sind: nur wenn die jüngste Zeit aus `ship_at`, `last_updated`, `waiting_at` mindestens 24 h zurückliegt, der Stand nicht aktiv ist, kein lebender Sitzungs-Lock zu Name oder Issue besteht, das Issue geschlossen und der PR gemergt ist. Jede unklare Auskunft lässt den Stand liegen, ebenso eine PR-Nummer in anderer Schreibweise und ein unlesbarer Lock-Ordner. Nach den gh-/git-Abfragen wird der Stand unter Sperre neu gelesen; hat er sich geändert oder ist er inzwischen aktiv oder gesperrt, bleibt er liegen. Abschluss: Log `outcome: shipped-unverified`, Archiv ohne `phase8_complete`, Wartevermerk geleert. Löst für diesen Fall den Ausschluss des automatischen Abschlusses aus #1015 ab.
- Tests: `tests/test_ship_sweep_1038.py`, `tests/test_ship_endstate_1015.py`.

## [4.50.0] - 2026-12-16

### Added — Volläufe auf demselben Rechner laufen nacheinander (#1033)
- Neu `core/hooks/volllauf_sperre.py`: rechnerweite Sperre (`fcntl.lockf` auf `~/.openspec/volllauf/sperre.lock`, Test-Override `OPENSPEC_VOLLLAUF_DIR`). Ein zweiter angemeldeter Volllauf wartet, meldet sofort und alle 5 Minuten Projekt, Prozessnummer und Laufzeit des Halters, versucht es alle 2 Sekunden neu und startet von selbst. Die Sperre endet mit dem Halter, auch bei SIGKILL; `python3 core/hooks/volllauf_sperre.py status` nennt Halter und Wartende.
- Hält derselbe Halter länger als 90 Minuten (`OPENSPEC_VOLLLAUF_MAX`), läuft der Wartende mit deutlicher Meldung ohne Sperre los. Kindprozesse eines haltenden Laufs (`OPENSPEC_VOLLLAUF_PID`) warten nie. Ohne Linux oder bei nicht beschreibbarem Ablageordner läuft der Lauf ohne Sperre, mit Hinweis.
- `pytest_anmelden(config, projekt)` für `pytest_configure`: belegt nur bei Läufen über Testordner, nicht bei einzelnen Dateien, `-k`, `--collect-only`, `--help`/`--version` oder xdist-Workern. Dieses Repo ist in `tests/conftest.py` angemeldet.
- `qa_gate.serial_run` (Standard `false`): `qa_gate.py --run` belegt die Sperre vor dem Testlauf; der Wartegrund steht als `waiting_on` im Workflow, die Zeitgrenze `run_timeout` beginnt erst mit dem Testlauf.
- Tests: `tests/test_volllauf_sperre_1033.py`.

## [4.49.6] - 2026-12-16

### Fixed — Dirigent: Reste zum Fehlstart (#988)

- Solange ein Issue nach dem zweiten Fehlstart gesperrt ist, meldet der Auftrag keinen `stillstand` mehr; es bleibt bei der Störung `start_gescheitert` und einer Fragesitzung. Nach `dirigent.py fehlstart frei` beginnen die 15 Minuten neu (`core/hooks/dirigent_po.py`).
- `stand.json`: gesperrte Issues stehen nicht mehr in `als_naechstes`; die Sperre gilt je Repo (`core/hooks/dirigent_dienst.py`).
- Doku: `/dirigent` und der Startbefehl (`herdr_bridge._ssr_command`) nennen, dass der Start das Plugin auch gegen `enabledPlugins: false` im Zielrepo einschaltet.
- Tests: `tests/test_dirigent_fehlstart_reste_988.py`.

## [4.49.5] - 2026-12-16

### Fixed — Fremder Workflow im Haupt-Ordner (#1031)

- Im Haupt-Ordner bekommt jeder Workflow eine Besitzerin: `workflow.py start`, `switch` und `resume` schreiben einen Zeiger je Sitzung nach `.claude/active_workflows/<kennung>.json` (Name, Besitzer, herdr-Pane). Eine neue fremde Sitzung erbt Pflicht-Schritt, Übergabe-Datei und herdr-Issue eines laufenden fremden Workflows nicht mehr, auch nicht über `settings.local.json` oder die eingefrorene Env-Variable.
- Die Besitzerin behält ihren Workflow nach `/clear` (gleiche Kennung bzw. gleicher `CLAUDE_PID`); `handoff --same --start` setzt den Weitergabe-Vermerk vor dem Start, damit die Nachfolgerin ihn sofort sieht, und nimmt ihn bei Fehlstart zurück. Ein normales `handoff` für ein anderes Issue gibt nichts weiter.
- Abschluss und Abbruch entfernen alle Zeiger auf den archivierten Namen; den gemeinsamen Zeiger nur, wenn er diesen Namen trägt. Zwei Workflows im selben Haupt-Ordner stören sich nicht mehr.
- Unverändert: Altbestand ohne Besitzer, Sitzungen ohne Kennung, Einzelsitzungs-Projekte und die Worktree-Auflösung (#58). Neustart ohne herdr neben einer anderen lebenden Sitzung braucht `workflow.py resume`.
- Der Weitergabe-Vermerk vor dem Start ist vorläufig (`handover_pending`, verfällt nach 10 Minuten); ein Abbruch während des Starts lässt keinen Vermerk zurück, eine Wiederholung startet erneut. Nach mehrfachem `/clear` ohne herdr bleibt je Claude-Prozess nur ein Zeiger.
- Auch ein Abschluss durch eine andere Sitzung räumt den gemeinsamen Zeiger und `settings.local.json`, wenn sie den archivierten Namen tragen.
- `.claude/active_workflows/` steht in `.gitignore`, in der Ignorierliste von `setup.py` und in der Schutzliste des Edit-Gates; der Ordner bekommt beim Anlegen eine eigene `.gitignore` (Bestandsprojekte ohne neues Setup).

## [4.49.4] - 2026-12-16

### Fixed — Gelöste Wiederholungs-Störung gilt als behoben (#1028)
- `core/hooks/dirigent_wiederholung.py`: `gesperrt` am Eintrag in `wiederholungen.json` trägt jetzt den Zeitpunkt des letzten gesperrten Startversuchs statt `true`. Die Störung `wiederholung` aus gesperrten Versuchen gilt nur, solange dieser weniger als 10 Minuten (fünf Takte) alt ist; danach gilt sie als behoben, und die offene Fragesitzung wird wie bei jeder behobenen Störung geschlossen. Bisher blieb sie bis zum Verfall der Startsperre (60 Minuten nach dem letzten echten Start) bestehen.
- Ohne Startversuch im aktuellen Lauf ist die noch nicht verfallene Störung als `ruhend` markiert; `dirigent_stoerung.behandeln` startet dafür keine neue Fragesitzung und zählt keinen Anlauf. Wird der Start weiter in jedem Lauf gesperrt, bleiben Störung und Folgeanläufe wie bisher.
- Die Startsperre selbst (#938, #960) und die Störungen aus der reinen Anzahl sind unverändert. Ein Altwert `gesperrt: true` läuft ohne Fehler und zählt erst ab dem nächsten gesperrten Versuch wieder als Störung.
- Tests: `tests/test_dirigent_wiederholung_behoben_1028.py`.

## [4.49.3] - 2026-12-16

### Fixed — Dirigent: nicht angenommener Start gilt als gescheitert (#981)

- Der Fernstart schaltet das Plugin für die gestartete Sitzung ein (`--settings`) und übergibt den vollen Befehlsnamen `/agent-os-openspec:00-intake #N`; der Kurzbefehl fehlt in manchen Zielprojekten.
- Ruht eine vom Dirigenten gestartete Sitzung nach 5 Minuten ohne je ein Token und ohne Registrierung bei offenem Issue, wird der Bereich geschlossen und der Start einmal wiederholt; danach Störung `start_gescheitert` und kein weiterer Start (`dirigent.py fehlstart frei <repo>#<n>`, auf dem Rechner des Dienstes).
- Am Nutzungslimit wartende Sitzungen werden weder geschlossen noch gezählt.

## [4.49.2] - 2026-12-16

### Fixed — Abnahme findet das jüngste Release unabhängig von der Versionsnummer (#1026)
- `core/hooks/dirigent_abnahme.py` (`letztes_release`): Die Abfrage läuft jetzt per `gh api graphql` über `releases(first: 100, orderBy: {field: CREATED_AT, direction: DESC})` statt über die unsortierte REST-Liste `releases?per_page=10`. Ergebnis ist das jüngste `publishedAt` der Nicht-Entwürfe; ohne veröffentlichtes Release `None`. GraphQL-Fehler werden als Ausnahme gemeldet, die Vorprüfung protokolliert sie und zählt keinen Versuch. Damit meldet die Abnahme nicht mehr „kein Release nach dem Merge“, wenn das neue Release in der REST-Liste nicht unter den ersten zehn steht (#1021).
- Tests: `tests/test_dirigent_abnahme_release_1026.py`.

## [4.49.1] - 2026-12-16

### Fixed — Wartende Abnahmesitzung ist nicht ergebnislos (#979)

- Eine Abnahme- oder Epic-Abnahmesitzung, die ruht, während ein Hintergrundlauf aktiv ist, gilt bis zur Obergrenze von 180 Min (ab erster Erkennung in der Ruhephase) nicht als ergebnislos. Die 30-Minuten-Frist beginnt erst, wenn der Dienst die Sitzung erstmals ohne Lauf sieht; die Dauer des Laufs zählt bis zur letzten Sichtung (eine Dienstpause verkürzt die Frist nicht). Kurze Lücken und „blockiert“ verlängern die Obergrenze nicht, erst echtes Arbeiten setzt sie zurück. Startet eine neue Runde, beginnt sie ohne die Störung der vorigen. Erkennung wie bei #967 (`lage_uebersicht.hintergrund_laeuft`).
- Eine gemeldete Störung pausiert, solange die Sitzung arbeitet, blockiert ist oder auf einen Hintergrundlauf wartet: keine neue Fragesitzung, der Anlauf-Zähler bleibt. Ruht sie danach wieder 30 Min ohne Ergebnis, folgt der nächste Anlauf (höchstens drei, dann Frage an den PO).
- Ruhende Sitzung ohne Hintergrundlauf und verschwundene Sitzung: unverändert.

## [4.49.0] - 2026-12-16

### Fixed — Nachprüfung nach neuem Hauptstand (#1006)
- Wird nach VERIFIED auf einen neuen Hauptstand aufgesetzt und hat main dabei eine geprüfte Datei geändert, deren Nachweis #289 nicht überlebt, lässt `agent_spawn_gate` einen neuen Prüferstart ohne „override“ durch (`adversary_dialog.recheck_due`). Reine Nacharbeit, ungelöste Konflikte, laufender Rebase, fremder Workflow, fehlende Prüfbasis oder Git-Fehler öffnen nichts; nach zwei BROKEN bleibt die Sperre. Ohne Hash-Abweichung läuft kein Git-Aufruf.
- Ein offener Merge aus dem Basiszweig zählt mit MERGE_HEAD als neue Prüfbasis (auch für den Stempel).
- `next_step` nennt in phase6, 6b und 7 „Auto-Nachprüfung …“ (vor `step_override`, nach `/99-reset`); `endstate` und Statusvermerk zeigen ⏳, in phase8 nur bei `ship_status` open/failed. Ein zweites BROKEN nach einem VERIFIED eskaliert auch in phase7.
- `/50-implement`: Abschnitt „Nachprüfung nach neuem Hauptstand“ (neue Datei `adversary-dialog-nachpruefung.md`, nach VERIFIED über den alten Dialog verschieben); `implementation-validator` nutzt einen im Auftrag genannten Dialog-Pfad.

## [4.48.100] - 2026-12-16

### Fixed — Auslieferungsstand nach Hochstufen und im Plan vor Phase 8 (#1021)
- `core/hooks/workflow.py` (`cmd_upgrade`): Das Hochstufen vom Direkt-Weg entfernt jetzt dieselben Auslieferungs- und Deploy-Felder (`ship_status`, `ship_at`, `ship_note`, `deploy_*`) wie der Phasen-Rücksprung; beide nutzen die gemeinsame Feldliste `DELIVERY_FIELDS`. Danach meldet die Fußzeile nicht mehr „ausgeliefert“, und der Plan zeigt «Ausliefern» wieder offen.
- `core/hooks/workflow.py` (`_plan_ship_line`): Bei `ship_status: done` zeigt der Plan auch vor Phase 8 `✔ Ausliefern`; ohne Marker oder mit anderem Stand bleibt `○ Ausliefern`.
- Tests: `tests/test_ship_upgrade_plan_1021.py`, darunter ein Test für den Fußzeilen-Rückfall `/00-intake #N` im Direkt-Weg.

## [4.48.99] - 2026-12-16

### Fixed — Ausgeliefert vor Phase 8 meldet kein dauerhaftes „Läuft noch“ (#1015)
- `core/hooks/workflow.py` (`_end_state_open`): Ist `ship_status: done`, der Workflow aber noch nicht in Phase 8, wird aus jedem ⏳ „Läuft noch“ (Auto-Modus, autarker Auftrag, Auto-Freigabe, Direkt-Weg) eine ❗-Zeile mit dem nächsten Befehl samt Issue-Nummer (z. B. `/60-validate #N`, ohne Befehl `/00-intake #N`) und der Begründung „ausgeliefert, der Workflow ist aber noch nicht abgeschlossen“. Fußzeile, Plan und Seitenleiste folgen derselben Funktion. Ein neuer `waiting`-Vermerk hat weiter Vorrang; `open`, `running`, `failed`, `skipped` unverändert.

## [4.48.98] - 2026-12-16

### Fixed — Dirigent-Dienst meldet Rechner-Ausfall an den PO (#983)

- Ist ein fester Rechner zwei Läufe in Folge für keinen Auftrag erreichbar, sendet der Dienst einmal je Ausfall eine Nachricht: `send.sh infra broadcast high "Rechner ausgefallen: <Namen>" "Seit zwei Prüfungen nicht erreichbar: <Namen>. Der Dirigent startet dort keine neuen Aufgaben."` (Standard `~/claude-mq/send.sh`, ersetzbar über `OPENSPEC_DIRIGENT_MELDEN`). Mehrere neue Ausfälle gehen in eine Nachricht; die Wiederkehr sendet nichts, ein erneuter Ausfall wieder einmal. Neues Modul `core/hooks/dirigent_ausfall.py`, Zustand `ausfall.json` im Datenordner des Dienstes.
- Mobile, ausgeschaltete und nur ausgelastete Rechner zählen nicht. Erscheint der eigene Rechner unerreichbar oder liefert kein Auftrag ein Ist, wird nichts ausgewertet (Protokollzeile, Zustand unverändert).
- Scheitert der Versand (Skript fehlt, Exit ≠ 0, 30 s), gilt der Ausfall nicht als gemeldet: Protokollzeile `fehler`, Exit 1, der nächste Lauf versucht es erneut.
- `melden_rechner` zählt nicht mehr für die Wiederholungs-Erkennung (#916); ein Ausfall startet keine Fragesitzung mehr.

## [4.48.97] - 2026-12-16

### Added — Dirigent erkennt das Nutzungslimit und macht danach selbst weiter (#1012)
- Neues Modul `core/hooks/dirigent_limit.py`: erkennt auf dem Bildschirm ruhender Sitzungen die Meldung `You've hit your … limit · resets …` (beide Apostroph-Arten, Zeitformen `3:40pm`, `3pm`, `Dec 4 at 1am`; ohne oder mit unbekannter Zone Europe/Berlin). Zitate, Meldungen mit späterer Antwort oder Eingabe, unlesbare Zeiten, 5-Stunden-Meldungen mehr als 5 Stunden und andere mehr als 8 Tage voraus zählen nicht; eine Meldung, deren Rücksetzzeit schon vorbei ist, löst unverändert nie wieder eine Pause aus. Die Sperre steht aus den Sitzungen aller Aufträge fest, bevor ein Auftrag startet, anstößt oder weckt.
- Pausierte Sitzungen bekommen nur `melden_pausiert` (klar, kein Stillstand, nicht protokolliert). Ihr Rechner bekommt bis zur Rücksetzzeit keine Starts, Anstöße, Weckrufe, Hänger- und Steht-Meldungen, auch keine Abnahme-, Epic- und Abschluss-Starts; Fragesitzungen weichen auf den anderen Rechner aus oder entfallen bis zum nächsten Lauf, ohne Fehler und ohne Anlauf.
- 60 Sekunden nach der Rücksetzzeit bekommt jede eigene pausierte Sitzung genau einmal einen festen Fortsetzen-Satz, danach 5 Minuten Ruhe; fremde Sitzungen werden nie angesprochen. Arbeitet eine pausierte Sitzung vorher 60 Sekunden ohne Meldung (Kontowechsel), endet die Sperre früher.
- `zustand.json` bekommt `limit`, `limit.json` je gesperrtem Rechner `{"rechner", "bis"}`; Protokoll `limit_beginn`, `limit_ende`, `fortsetzen`. `herdr_bridge.pane_lesen` meldet eine ruhende Pane mit gültiger Meldung als `working`, die 30-Minuten-Uhren der Sondersitzungen laufen in der Pause nicht.
- Ruhende Agenten aller Projekte (auch ohne Issue) stehen im Ist als `ruhend`, damit auch fremde Sitzungen den Rechner sperren.
- Das Eingabefeld (zwischen den letzten Trennlinien) zählt bei der Erkennung nicht; als Antwort gelten `⏺`, `●` und `›`. Eine Meldung, deren Pause vorbei ist, gilt als alt, solange genau diese Zeile dasteht, auch in `pane_lesen`. Vor dem Fortsetzen liest der Dienst die Pane frisch und sichert den Versand vorher; die Sperre endet früher erst nach zwei Beobachtungen ohne Meldung. Alle Fragesitzungen und der Abschluss-Start beachten die Sperre; der Limit-Schritt läuft auch ohne Aufträge.

## [4.48.96] - 2026-12-16

### Fixed — Testläufe lassen keine Aufräum-Prozesse mehr zurück (#1000)
- `tests/conftest.py`: am Ende jedes Testlaufs (bei xdist je Worker) werden die abgekoppelten `herdr_bridge.py handoff-cleanup[-self]`-Prozesse beendet, deren Skript im Temp-Ordner dieses Laufs liegt; andere Prozesse bleiben unberührt. Vorher liefen sie bis zur Höchstlaufzeit von 12 Stunden weiter. Verhalten im Betrieb unverändert; die Höchstlaufzeit beider Aufräumer ist jetzt per Test festgehalten.

## [4.48.95] - 2026-12-16

### Fixed — Kein „Läuft noch“ nach abgeschlossener Auslieferung (#1011)
- `ship-status done`/`skipped` (auch über `ship-sweep` und den Abgleich in `endstate`) entfernt jetzt den Wartevermerk (`waiting_on`, `waiting_until`, `waiting_at`). Vorher blieb er stehen, hatte in `end_state` Vorrang, und Fußzeile, Plan und Seitenleiste meldeten nach der Auslieferung dauerhaft ⏳ „Läuft noch“.
- Jeder neu gesetzte Vermerk (`waiting`, Übergabe an eine frische Sitzung) trägt zusätzlich den Zeitpunkt `waiting_at`; `waiting --clear` und der Phasenwechsel entfernen ihn mit.
- Altbestand: Steht `ship_status` auf `done`/`skipped` und hat der Vermerk kein `waiting_at`, gilt er als veraltet. Fußzeile, Plan-Schlusszeile und Seitenleiste (`wartet`, `wartet_bis`) zeigen ihn nicht; die Regel steht an einer Stelle (`workflow.waiting_note`), der State wird dafür nicht umgeschrieben. `open`, `running` und `failed` verhalten sich wie bisher.

## [4.48.94] - 2026-12-16

### Added — Intake-Weg „nur der Nachweis fehlt“ (#994)
- Neuer Befehl `workflow.py nachweis <N>` (Modul `core/hooks/nachweis.py`): wertet Issue, verknüpfte gemergte PRs und die jüngste gültige Abnahme nach dem Merge aus und nennt `WEG=nachweis`, `WEG=bau` oder `WEG=pruefen` mit `GRUND=` (und `BEFUND:`). Bei `WEG=nachweis` registriert sich die Sitzung am Issue, ohne Workflow (Stand je Sitzung in `.claude/nachweis/`, Kennung aus `CLAUDE_CODE_SESSION_ID`, sonst Worktree; neu in den Laufzeit-Einträgen der `.gitignore`); fremder aktiver Eintrag bricht mit Exit 1 ab, `--uebernehmen` übernimmt, `--fertig` gibt nur den eigenen Eintrag frei, `--nur-nachweis` macht aus `pruefen` den Nachweis-Weg, unbekannte Schalter werden abgelehnt. Ein erneuter Lauf derselben Sitzung verwendet ihren Kommentar weiter, ein inzwischen übernommener Eintrag wird nicht reaktiviert. `workflow.py start` desselben Issues in derselben Sitzung übernimmt den eigenen Nachweis-Eintrag. `Fehlt:`-Zeilen werden auch mit Listenzeichen, Fettdruck und mehreren Werten erkannt; nennt eine davon Code, gilt `WEG=bau`. Scheitert `gh`: `WEG=bau`, Exit 0. Ohne eingeschaltete Registrierung rein lesend. `workflow.py nachweis AC-<n> '<beleg>'` (#444) bleibt unverändert.
- Abnahmesitzung des Dirigenten: bei „nicht erreicht“ zusätzlich eine Zeile `Fehlt: Nachweis` oder `Fehlt: Code` (fehlt beides: `Fehlt: Code`).
- `/00-intake` ruft den Befehl vor der Bewertung auf (Step 1d); Budget des Befehlstexts +500 Bytes.

## [4.48.93] - 2026-12-16

### Fixed — Vorschlag nach Abschluss nennt kein Teil-Issue als Sammelaufgabe (#1003)

- Heißt der Arbeitsbereich „#N …“ und hat N keine Unter-Issues, prüft `endstate` jetzt, ob N wirklich eine Sammelaufgabe ist (Label `epic` oder offenes Issue „Teil von #N“).
- Sonst gilt das Eltern-Epic von N im selben Repo als Sitzungs-Epic; ohne Eltern-Issue gilt die übliche Rangfolge statt `epic-leer`.
- Ist N nicht lesbar, bleibt alles wie bisher. Teile, die eine andere Sitzung bearbeitet, werden weiter nicht vorgeschlagen.

## [4.48.92] - 2026-12-16

### Fixed — Dirigent zählt Plätze richtig (#969)

- Ein Platz ist nur belegt, wenn dort eine Sitzung arbeitet (`working`, gleich aus welchem Projekt und auch ohne Issue-Nummer) oder ein Start jünger als 5 Minuten noch nicht als arbeitend, wartend oder fertig erkennbar ist. Wartende und stehende Sitzungen geben ihren Platz frei; für ihr Issue startet trotzdem keine zweite Sitzung.
- Arbeitende Frage-, Abnahme- und Abschluss-Sitzungen belegen einen Platz (weiterhin ohne Anstoß und Meldung); die eigene Pane des Dirigenten nicht (#891).
- Im Dienst zählen frische Starts anderer Aufträge für die Plätze, sperren aber keine gleichlautende Issue-Nummer eines anderen Repos; die Zählung über `gesehen` entfällt.
- `lage_uebersicht.collect_sessions(..., alle=[])` liefert zusätzlich alle Agenten aller Projekte, weiterhin mit einer herdr-Abfrage je Rechner.

## [4.48.91] - 2026-12-16

### Fixed
- Dirigent: Eine ruhende Sitzung mit `state=du`, deren `next` kein `/`-Befehl ist (etwa Freigabe der Spec), gilt als wartend auf den PO; sie erscheint nur unter „wartet auf dich“, ohne Hänger-Meldung und Fragesitzung. `lage_uebersicht.parse_agents` übernimmt dafür das Token `state` (#990).

## [4.48.90] - 2026-12-16

### Changed — Dirigent: Hänger-Meldung mit Nachweis, Protokoll länger (#967)

- `melden_haenger` trägt zusätzlich `agent_status` (herdr-Status der Sitzung, wie gelesen) und `hintergrund` (Hintergrundlauf erkannt ja/nein), an allen drei Stellen: Obergrenze bzw. doppelte Schwelle, Anstoß ohne Wirkung, Wecken nach Fristablauf ohne Wirkung. Der Hintergrundlauf wird wie bisher nur bei ruhenden Sitzungen geprüft. Wann und mit welchen `minuten`/`befehl` gemeldet wird, bleibt gleich; Zähl- und Störungsschlüssel hängen nicht an den neuen Feldern.
- `dirigent.log` hält 5000 statt 1000 Zeilen (bei rund 190 Zeilen je Stunde etwa 26 Stunden), damit eine ganze Nacht nachprüfbar bleibt.

## [4.48.89] - 2026-12-16

### Fixed — Fragesitzungen fragen den PO nur als Auswahlfrage (#970)

- Der Auftrag jeder Fragesitzung schreibt für alle Störungsarten und ab dem ersten Anlauf vor, den PO nur per AskUserQuestion zu fragen, nie als Freitext; das gilt auch für die Bitte um ein Freigabe-Wort (approved, override). So steht die Sitzung auf `blocked`, gilt als wartend und wird nicht nach 30 Minuten geschlossen.

## [4.48.88] - 2026-12-16

### Fixed — Epic-Abnahme merkt sich die Teile mit Repo (#989)

- `teile` in `epic_abnahmen.json` steht jetzt als Liste `repo#n` (Start der Epic-Abnahme und der Abschluss-Sitzung).
- Kommt nach „nicht erreicht“ ein Teil aus einem anderen Repo dazu, dessen Nummer schon bekannt ist, startet eine neue Runde.
- Alte Ablagen mit reinen Zahlen gelten beim Lesen als `<Epic-Repo>#n`.

## [4.48.87] - 2026-12-16

### Fixed
- `ship-sweep` gleicht neben `open` auch `failed` und `running` (älter als 3600 s) ab; der in der Notiz genannte PR entscheidet (offen oder unklar: unverändert; gemergt bei `failed`: erledigt, auch bei wieder offenem Issue), neueste Stände zuerst (#984).

## [4.48.86] - 2026-12-16

### Tests — Epic-Teile aus fremden Repos nach Repo und Nummer unterschieden (#993)

- Je ein Test für die drei gemeldeten Stellen: Teil mit der Nummer des Epics, „wartet auf #N“ in einem fremden Teil, Unter-Issues eines fremden Kindes. Behoben wurden sie bereits mit #982 (4.48.83); gegen den Stand davor schlagen alle drei Tests fehl.

## [4.48.85] - 2026-12-16

### Fixed — Dirigent meldet arbeitende Sitzungen nicht mehr als Hänger (#967)

- Arbeitende Sitzungen (`working`) meldet der Dirigent erst nach der Obergrenze von 180 Min als Hänger; ab der Phasen-Schwelle bleibt nur die Information `melden_steht` (ohne Fragesitzung).
- Ruhende Sitzungen: der Dienst liest den sichtbaren Bildschirm (`herdr pane read`). Zeigt er einen Hintergrundlauf (Zähler in der Fußleiste wie „· 1 shell ·“, laufender Teilagent „◯ …“ unter der Fußleiste, „✻ … · 1 shell still running“ über der Eingabebox), gibt es weder Anstoß noch Hänger bis zur Obergrenze, auch nach abgelaufener Wartefrist nicht (geweckt wird die Sitzung nach Fristablauf weiterhin einmal). Mit dem Ende des Laufs beginnen `seit` und die Anstoß-Uhr neu; ein Anstoß-Vermerk von vor dem Lauf zählt nicht mehr. Verlaufszeilen wie „Ran 2 shell commands“ zählen nicht; nicht lesbar heißt kein Hintergrundlauf.
- Die Uhr `seit` beginnt auch beim Wechsel zwischen arbeitend und ruhend neu (`idle` und `done` gelten als gleich). Ruhend ohne Hintergrundlauf: unverändert.

## [4.48.84] - 2026-12-16

### Fixed — Dirigent: offene Frage trotz Nachladen und recap erkannt (#970)

- Eine Fragesitzung mit offener Du-Frage wird nicht mehr nach 30 Minuten geschlossen, wenn danach recap-Blöcke, Hinweise oder Plugin-Nachladen eingeblendet wurden.
- Beantwortet gilt eine Frage erst, wenn danach eine neue Antwort, eine eingegangene Nachricht oder eine getippte Eingabe folgt; Eingabefeld und Statusleiste zählen nicht.
- Eine erkannte Frage bleibt gemerkt, bis die Sitzung wieder arbeitet.

## [4.48.83] - 2026-12-16

### Fixed — „Teil von Epic #N“ hängt neue Issues am Epic, auch über Repos hinweg (#982)

- Neue Issues mit „Teil von Epic #N“, „Part of epic #N“ oder „Teil von [owner/]repo#N“ werden automatisch unter das Epic gehängt, bei Repo-Angabe im genannten Repo; die Meldung nennt das Ziel-Repo.
- Der Vorschlag „nächste Aufgabe“ erkennt dieselben Schreibweisen; ein Präfix eines anderen Repos zählt nicht. Unter-Issues aus anderen Repos werden nicht vorgeschlagen; sind nur noch solche offen, nennt der Hinweis sie (`repo#N`) statt zum Epic-Abschluss zu raten.
- Der Dirigent zählt offene Unter-Issues aus anderen Repos als offene Teile (das Epic gilt dann nicht als fertig, keine Epic-Abnahme), startet sie aber nicht und legt für sie keine Abnahme an; gleiche Nummern im eigenen Repo bleiben unberührt.

## [4.48.82] - 2026-12-16

### Fixed — Dirigent führt die Hänger-Uhr je Sitzung (#972)

- `dirigent-seit.state` speichert je Sitzung (`rechner|pane`, ohne Pane weiter je Issue) und führt das Issue mit. Zwei Sitzungen zum selben Issue mit verschiedenen Wartevermerken setzen sich die Uhr nicht mehr gegenseitig zurück; trägt ein Pane ein anderes Issue, beginnen beide Uhren neu.
- Alt-Einträge je Issue werden beim ersten Lauf übernommen.

## [4.48.81] - 2026-12-16

### Fixed — `ship.py` findet die Issue-Nummer und mergt wieder (#912)

- Die Issue-Nummer kommt aus `issue_number`, sonst `issue`, sonst `issue_claim.issue` des Workflow-States (bisher nur `issue`, das `workflow.py start` nicht setzt). Gilt für den Schließ-Vermerk, die Zuordnung zum Branch und den Spec-Gate-Vermerk im Direkt-Weg; aus dem Workflow-Namen wird nie geraten.
- `Closes #N` wird per REST (`gh api -X PATCH …/pulls/<N>`) ergänzt statt per `gh pr edit`, das in gh 2.45 am abgeschafften `projectCards` scheitert.

## [4.48.80] - 2026-12-16

### Fixed — Dirigent: ergebnislose Fragesitzung bleibt nicht mehr als „wartet auf dich“ stehen (#970)

- „Wartet auf dich“ erscheint für Abnahme-Fälle nur noch, wenn wirklich eine Frage an den PO offen ist.
- Endet eine Fragesitzung ohne Ergebnis, folgt ein neuer Anlauf (höchstens drei), danach eine Frage im Issue; „nochmal“ als Kommentar startet neu.

## [4.48.79] - 2026-12-16

### Fixed — Dirigent respektiert geplantes Warten mit Frist (#902)

- `workflow.py waiting "<worauf>" --bis <ISO-Zeit>` speichert `waiting_until` = `{fuer, bis}` (ohne Zone Ortszeit; ungültige oder vergangene Zeit: Exit 1, nichts geschrieben). `--clear`, `waiting` ohne `--bis` und ein anderer Wartegrund lassen die Frist verfallen; der Fußzeilen-Hinweis nennt `--bis`.
- Seitenleisten-Token `wartet_bis`, durchgereicht von `parse_agents` und `_ist`.
- Vor der Frist meldet der Dirigent nur `melden_geplant` (kein Anstoßen, kein Hänger). Danach, wenn die Sitzung steht: einmal `wecken` mit festem Satz, vermerkt unter `geweckt` in `zustand.json`; steht sie 5 Min später noch, `melden_haenger`. Arbeitet sie, zählt die Schwelle ab Fristablauf.
- `melden_geplant` und `wecken` sind klare Arten; `wecken` zählt für Wiederholungen wie `anstossen`, `melden_geplant` nie; beide gelten nicht als Stillstand.

## [4.48.78] - 2026-12-16

### Fixed — Dirigent stellt eine Frage nicht mehr doppelt (#968)

- Ein Auftrag meldet wartende, stehende und hängende Sitzungen nur noch für eigene Issues (Paare aus Repo und Issue; beim Epic-Auftrag samt Epic). Sitzungen außerhalb aller Aufträge meldet der Dirigent nicht mehr, sie belegen aber weiter Plätze.
- Steht ein Issue in mehreren Aufträgen, meldet es je Lauf nur der erste in der Auftragsliste; fällt dessen Soll aus, übernimmt der nächste.
- Keine zweite Fragesitzung, wenn ein anderer angemeldeter Auftrag zu derselben Art und demselben `repo#n` schon eine hat. `stoerungen.json` behält Format und Schlüssel.

## [4.48.77] - 2026-12-16

### Fixed — Dirigent gibt verwaiste Registrierungen frei (#966)

- Schließt der Dienst eine fertige Sitzung oder öffnet die Abnahme ein Issue wieder, merkt er das Issue vor (neues Modul `dirigent_registrierung.py`, Datei `registrierung.json` im Dienst-Ordner, gültig 24 Stunden).
- Im nächsten Lauf, vor der Planung und auch ohne verbliebenen Auftrag, setzt er aktive Eigentümer-Einträge mit `Erreichbar: herdr`, die vor dem Vormerken angelegt wurden, auf `freigegeben`; das wiedergeöffnete Issue startet im selben Lauf neu.
- Nichts wird freigegeben, solange eine Sitzung des Issues lebt (mit oder ohne Kennung), ein frischer Start läuft oder ein fester Rechner nicht antwortet oder die Rechnerliste von herdr unlesbar ist; Cloud-, Terminal-, fremde und spätere Einträge bleiben unberührt. Scheitert gh, steht eine Protokollzeile da und der Vermerk bleibt.

## [4.48.76] - 2026-12-16

### Fixed — Dirigent: Startsperre läuft ab und gilt je Repo (#960)

- Ein gesperrter Start (`gesperrt` im Protokoll) zählt nicht mehr mit und erneuert `zuletzt` nicht: 60 Minuten nach dem zweiten Start wird das Issue wieder gestartet. Die Störung `wiederholung` bleibt bestehen, solange gesperrt wird.
- Startschlüssel nennt das Repo (`starten|<repo>#<n>`), die Protokollzeile ebenfalls: gleiche Issue-Nummern zweier Repos sperren sich nicht mehr gegenseitig.

## [4.48.75] - 2026-12-16

### Fixed — Dirigent lastet alle bekannten Rechner aus, auch das MacBook Pro (#963)

- Plätze, Ordner und `mobil` je Rechner aus `henemm-infra/scripts/rechner.json` (neues Modul `dirigent_rechner.py`); fehlt die Datei, gelten iMac 5, Server 2, MacBook Pro 4, MacBook Air 0.
- Bekannte Rechner aus `herdr machine list` (sonst `config.yaml`); unbekannte und mobile, ausgeschaltete Rechner bekommen keine Plätze, keine Ausfallmeldung, der Lauf endet mit Exit 0 (#929). Abnahme- und Epic-Sitzungen wählen sie ebenfalls nicht.
- Mit `ordner` startet ein Repo dort nur, wenn es eingetragen ist, und im eingetragenen Pfad.
- Auslastung einmal je Lauf per `lage.py --kapazitaet`: kritischer Speicherdruck oder Load ≥ Kerne sperrt neue Starts auf dem Rechner; scheitert die Messung, eine Protokollzeile und keine Sperre.

## [4.48.74] - 2026-12-16

### Fixed — Abschluss-Sitzung zeigt den vollen Bericht im Arbeitsbereich (#919)

- Der Auftrag an die Abschluss-Sitzung verlangt Bericht und Vorführung vollständig als Textblock vor der Auswahlfrage; Kurzfassung oder Verweis auf das Epic genügt nicht (zweite Abnahme: Bericht stand nur im Epic).

## [4.48.73] - 2026-12-16

### Fixed — Dirigent-Stand: wartende Teile eines Epics stehen beim Vorhaben (#958)

- `stand.json` wird erst nach Abnahme-, Epic- und Abschluss-Schritt geschrieben; `wartet_auf_po` jedes Auftrags enthält alle seine wartenden Teile (Sitzung, `abnahme_po`, Epic-Fälle), einmal je Issue, das Epic selbst beim Epic-Auftrag. Fremde Issues stehen in keinem Auftrag.
- `wartet.json` wird je Lauf nur noch einmal am Ende geschrieben (nach Soll/Ist-Ausfall bleibt der letzte Stand).

## [4.48.72] - 2026-12-15

### Fixed — Abnahme: formale Lücken zählen nicht als gescheitertes Ziel (#944)

- `dirigent_abnahme.vorpruefung` liefert für offene Kästchen unter `## Definition of Done` die Art `hinweis` mit dem Wortlaut der Kästchen statt `befund`; echte Befunde (PR nicht gemergt, Release fehlt) und `warten` gehen vor und bleiben unverändert.
- Bei `hinweis` startet der Dirigent die Abnahme-Sitzung (kein Öffnen, kein „nicht erreicht“-Kommentar, `versuche` unverändert); `auftrag_text` nennt die offenen Kästchen: Ziel am laufenden Stand prüfen, Kästchen mit Beleg im Ergebniskommentar nachtragen, formale Lücken allein sind kein Grund für „Abnahme: nicht erreicht“.

## [4.48.71] - 2026-12-15

### Fixed — Dirigent: Label des Bereichs und Vorgänger-Vermerk in Ketten (#938, Nachtrag)

- `lage_uebersicht._herdr_agents` fragt je Rechner zusätzlich `workspace list` und ordnet das Label über `workspace_id` zu; die Ersatz-Nummer (`issue_ersatz`) nimmt Pfad, dann Titel, dann Label (`#<N>` am Anfang). Fehler oder Unlesbares bei `workspace list` blockieren nicht (Sitzungen ohne Label-Ersatz, Rechner bleibt erreichbar).
- `dirigent_dienst.issue_status` liefert den Issue-Text (`text`); `_soll_von` setzt bei Ketten `vorgaenger_extern_offen`, wenn `wartet auf <Ref>` / `blocked by <Ref>` auf ein offenes Issue zeigt. Geschlossen oder gh-Fehler: das Glied startet.

## [4.48.70] - 2026-12-15

### Fixed — Fußzeile ohne PR: ungesicherte Arbeit nie als erledigt, Altfälle räumen sich auf (#947)

- `workflow.py endstate` setzt `skipped` nur noch, wenn keine ungesicherte Arbeit vorliegt (neu `_reconcile_unsecured_work`): geänderte tracked Datei, Commits des ausgecheckten Zweigs außerhalb `origin/main` oder ein lokaler Zweig mit der Issue-Nummer im Namen und Commits außerhalb `origin/main` lassen den Stand `open`; Git-Fehler ebenso.
- Neu `workflow.py ship-sweep`: gleicht bis zu 20 Stände mit `ship_status: open` (phase8_complete oder archiviert) ab, gibt nur Zähler aus (`done=`, `skipped=`, `open=`), idempotent.
- `session_banner.py` startet `ship-sweep` beim Sitzungsstart losgelöst (ohne Warten, fail-open).

## [4.48.69] - 2026-12-15

### Fixed — Fußzeile: Aufträge ohne PR enden nicht mehr in Dauer-⏳ (#947)

- `workflow.py endstate` gleicht jetzt auch Aufträge ohne PR ab (Analyse, Abgleich, reine Betriebsarbeit): Ist das Issue geschlossen, gibt es zur Nummer keinen PR (`gh pr list --state all`, neu `_reconcile_pr_any`) und keinen Commit mit `#<N>` auf einem Zweig außerhalb von `origin/main` (neu `_reconcile_unshipped_commits`), setzt der Abgleich `ship_status: skipped` (Notiz „Abgleich: Issue geschlossen, kein PR“) und schließt ab; die Fußzeile zeigt ✅ statt ⏳ bzw. ❗.
- Gemergter PR bleibt `done` (#927); offener PR, offenes Issue, unausgelieferter Commit oder eine Prüfung ohne eindeutige Antwort (kein Netz, git-Fehler) lassen den Stand unverändert.
- `docs/befehle/60-validate.md` nennt den Ausgang `skipped` für Analyse- und Betriebsaufträge ohne PR.

## [4.48.68] - 2026-12-15

### Fixed — Fußzeile „✅ Erledigt“ vor Phase 8 wird beanstandet (#948)

- `footer_gate.py` blockiert „✅ Erledigt …“, solange ein aktiver Workflow vor `phase8_complete` steht, und nennt die Zeile aus `workflow.py endstate`; die Prüfung läuft auch nach einer korrekten ❗Du-Zeile.
- Die `handoff`-Anweisung der Phasen-Befehle (00-intake bis 50-implement) sagt ausdrücklich „nie ✅“.
- Versehentlich eingecheckte `__pycache__`-Dateien entfernt, `__pycache__/` in `.gitignore`.

## [4.48.67] - 2026-12-15

### Fixed — Dirigent: Rechnerliste im Cron, gestartete Sitzungen werden mitgeprüft (#943)

- `lage_uebersicht._machines()`: Ist `herdr.plan_pane.machines` leer (Cron startet im Home-Verzeichnis, keine Config in Sicht), gilt die `config.yaml` im Wurzelordner des Plugins neben `core/hooks`. Eine gefüllte Liste bleibt unverändert.
- `dirigent_dienst._starten` merkt sich die Pane jeder erfolgreich gestarteten Sitzung als `rechner|pane` unter `starts` in `zustand.json`; `_zustand_lesen` verwirft Einträge älter als 7 Tage und liest alte Dateien ohne `starts` fehlerfrei.
- `dirigent_po._panes()` nimmt diese Panes hinzu: Läuft dort zwei Takte in Folge kein Claude-Agent mehr, schließt der Dienst den Bereich und protokolliert `verwaist_schliessen`.

## [4.48.66] - 2026-12-15

### Fixed — Dirigent: PO-Entscheidungen und Stillstand erreichen den PO (#943)

- Neu `core/hooks/dirigent_po.py`: Steht ein Abnahme- oder Epic-Fall auf `po` (`abnahme_po`, `epic_po` in der Wartendenliste), startet der Dienst genau eine Fragesitzung (Sonnet) mit Issue und Befund. Sie klärt technische Ursachen selbst und legt dem PO nur seine Entscheidung in Alltagssprache mit Empfehlung per AskUserQuestion vor. Ist der Fall erledigt, wird er ausgetragen und die Sitzung nach Rückkehr in den Ruhezustand geschlossen; tritt er erneut auf, startet wieder eine.
- Stillstand ist eine Störung: Hat ein Auftrag offene Aufgaben, aber seit 15 Minuten ununterbrochen keine arbeitende, beim PO wartende oder startende Sitzung (und keinen PO-Fall, keine laufende Abnahme), startet genau eine Klärungssitzung (`stillstand`); jede Aktivität setzt die Uhr zurück, Ende des Stillstands trägt die Störung aus.
- Vom Dienst geöffnete Bereiche (Frage-, Abnahme-, Epic-, Abschluss-Sitzung), deren Pane noch existiert, in der aber kein Claude-Agent mehr läuft, schließt der nächste Takt (Protokoll `verwaist_schliessen` mit Pane, Rechner, Grund); ist der Agent wieder da, bleibt der Bereich offen. Neu `herdr_bridge.kein_agent`. Lese- oder Schließfehler: Protokoll, Exit 1, neuer Versuch im nächsten Lauf. Ablage `po.json`.

## [4.48.65] - 2026-12-15

### Fixed — Dirigent startet ein Issue nicht mehr doppelt (#938)

- Besetzt auch ohne Token: Eine lebende Sitzung, deren Worktree-Pfad auf `issue-<N>` endet (ersatzweise Sitzungstitel beginnt mit `#<N>`), gilt im Plan als besetzt, auch nachdem der Startvermerk (5 min) abgelaufen ist, z. B. nach `/99-reset`. `lage_uebersicht.parse_agents` liefert dazu das Zusatzfeld `issue_ersatz`; die Anzeige „Lage“ bleibt unverändert. Sitzungen mit Token verhalten sich wie bisher, Sitzungen anderer Repos zählen nicht.
- Startsperre: Pro Issue führt der Dienst nach dem ersten Start höchstens einen weiteren innerhalb der Zählfrist (`wiederholungen.json`, 60 min) aus; weitere Versuche werden nicht ausgeführt (Protokollzeile `gesperrt`) und lösen die Störung `wiederholung` aus.
- Vorgänger außerhalb des Epics (`wartet auf`/`blocked by` mit `#N`, `repo#N` oder `owner/repo#N`) werden per `gh api` geprüft: offen → das Issue startet nicht, geschlossen → es startet. Ist der Vorgänger nicht abfragbar, blockiert er nicht.

## [4.48.64] - 2026-12-15

### Added — Test-Simulatoren nach Ticket-Abschluss löschen (#939)

- Neu `core/hooks/sim_cleanup.py`: Beim Wechsel auf `phase8_complete` (über `phase` und `complete`) löscht `workflow.py` per `xcrun simctl delete` die eigenen Simulator-Geräte des Workflows (Name enthält Workflow-Name oder `issue<N>`/`feat<N>`) sowie benannte Geräte, die laut `lastUsedAt` länger als 3 Tage nicht benutzt wurden. Standardgeräte (Name gleich Gerätetyp), gebootete Geräte und Geräte, die zu einem anderen aktiven Workflow gehören, bleiben stehen; ohne `lastUsedAt` wird nie nach Alter gelöscht. Ohne `xcrun` oder bei Fehlern läuft der Abschluss unverändert weiter (höchstens eine Hinweiszeile). `OPENSPEC_SIM_CLEANUP=0` schaltet das Aufräumen ab; die Test-Suite setzt die Variable per autouse-Fixture in `tests/conftest.py`, damit Testläufe nie echte Geräte löschen.

## [4.48.63] - 2026-12-15

### Fixed — Dirigent-Dienst öffnet keine eigenen Fenster mehr, fertige Aufträge räumen sich weg (#936)

- `dirigent_dienst` legt keinen herdr-Arbeitsbereich mehr an und ruft das Leisten-Skript nicht mehr auf (`_seitenleiste`, `_leiste_aufrufen`, `seitenleiste_skript` entfallen); `dirigent_leiste` behält nur `herdr` und das Schließen.
- Alte Bereiche „Dirigent …“ aus `zustand.json` (`leisten`) schließt der nächste Lauf einmal, je Bereich eine Protokollzeile; fremde Bereiche ohne Label-Präfix `Dirigent ` bleiben offen.
- Neu `stand.json` im Ordner des Dienstes: je Auftrag Vorhaben, `fertig`/`von` (erledigt = geschlossen und abgenommen), `laeuft`, `als_naechstes` (bereit ohne Sitzung, Plan-Reihenfolge), `wartet_auf_po`, `abschluss` und Zeitpunkt; atomar geschrieben, ein Schreibfehler ist nur eine Protokollzeile. Scheitert Soll/Ist, bleibt der letzte Stand stehen.
- Erledigte Aufträge melden sich selbst ab (Auftragsliste und `stand.json`, Protokollzeile `abmelden`): Kette, wenn alle Glieder erledigt sind; Epic, wenn alle Teile erledigt sind, das Epic geschlossen ist und kein Abschluss (#919) offen oder angefordert ist. Für `dirigent.py abschluss` auf ein schon abgemeldetes Epic den Auftrag vorher neu eintragen.

## [4.48.62] - 2026-12-15

### Added — Dirigent stellt das fertige Epic vor: Abschlussbericht mit Vorführung (#919)

- Neu `core/hooks/dirigent_abschluss.py`: Ergibt die Epic-Abnahme „erreicht“ (alle Teile fertig), schließt der Dienst das Epic nicht mehr sofort. Es bleibt offen mit Status `abschluss`, und genau eine Sitzung `Abschluss Epic #n` startet (Opus, immer auf dem Rechner des Dienstes, belegt keinen Platz, erhält keine Aktion). Sie schreibt einen kurzen Bericht in Alltagssprache mit vorbereiteter Vorführung als Kommentar `Epic-Abschluss: vorgestellt` + `Für den PO: <Satz>` und fragt danach den PO per Auswahlfrage. Auf Geräten des PO handelt sie nur nach seinem Wort „jetzt ist ein Test möglich“.
- Liegt der Bericht vor, schließt der Dienst das Epic und meldet den PO-Satz einmal (ist ein Teil wieder offen: Epic bleibt offen, neue Abnahme-Runde danach). `Epic-Abschluss: bestätigt` → Sitzung zu, sobald idle/done; `Epic-Abschluss: Einwände` → Sitzung zu, Epic wieder offen, neue Teile laufen über den Plan, danach Abnahme und neuer Bericht.
- Ohne Antwort: war die Sitzung beim PO und steht danach 30 Minuten, schreibt der Dienst ihre letzte Ausgabe ins Epic und schließt sie; sonst nach 7 Tagen. Ohne Bericht (30 Minuten idle oder Pane weg) → Störung `abschluss_ohne_bericht` als Fragesitzung, keine zweite Sitzung.
- Seitenleiste des Epic-Auftrags bleibt stehen, solange die Abschluss-Sitzung offen ist, mit Eintrag `<Repo> #N:Abschluss`; eine wartende Sitzung steht in `wartet.json`.
- Neuer Befehl `dirigent.py abschluss <repo>#<Epic>` fordert den Bericht für ein registriertes, fertiges Epic an (auch geschlossen); ohne Auftrag oder bei offenen Teilen Fehlermeldung. Ablage: Feld `abschluss` je Epic in `epic_abnahmen.json`; schon geschlossene Epics lösen beim Update nichts aus.

## [4.48.61] - 2026-12-15

### Fixed — Ausgang „nichts bauen“ auch nach Beginn der Umsetzung (#926)

- `workflow.py no-build --reason "…"` ist jetzt in jeder Phase vor `phase8_complete` erlaubt, auch in `phase6_implement`, `phase6b_adversary` und `phase7_validate`; `next_step` und Fußzeile nennen danach `/99-reset`, das per `abandon` archiviert. In `phase8_complete` und `phase0_idle` bleibt `no-build` gesperrt.
- `/99-reset` weist darauf hin, dass vorhandener Code (Worktree, PR) nicht automatisch verworfen wird.
- Doku (`80-workflow`, `abandon`-Docstring, README, `docs/befehle/{10-context,20-analyse,30-write-spec,fusszeile}`) sagt nicht mehr „nur bis phase5“.

## [4.48.60] - 2026-12-15

### Fixed — Teilschritt eines offenen Epics meldet nicht mehr „ist fertig“ (#600)

- `workflow.py endstate` holt vor der ✅-Zeile Zustand, Labels und offene Unter-Issues des Issues (`gh api`, fail-open, Cache `.claude/issue_facts.json`). Ist das Issue offen und ein Epic, hat es offene Unter-Issues oder ist der Workflow bereits ausgeliefert, lautet die Zeile „Teilschritt <Workflow> von #N ist fertig, #N bleibt offen“ statt „#N ist fertig“. Geschlossene und normale offene Issues sowie Läufe ohne Netz bleiben wie bisher.
- Plan und Seitenleiste lesen dieselben Fakten nur aus dem Cache (`queue_end_args`), damit sie nie von `endstate` abweichen; `end_state` bleibt rein.
- `start --issue N` und `find N` geben bei einem offenen Epic die Hinweiszeile `EPIC_WARNUNG=#N ist ein Epic, bitte ein Kind-Issue verwenden` aus (kein Abbruch).

## [4.48.59] - 2026-12-15

### Fixed — Ausgang „nichts bauen“ auch ab der Spec-Phase (#926)

- `workflow.py no-build --reason "…"` ist jetzt in `phase1_context` bis `phase5_tdd_red` erlaubt (bisher nur Phase 1/2); `next_step` nennt danach in denselben Phasen `/99-reset`, die Fußzeilenprüfung akzeptiert ihn. Ab `phase6_implement` bleibt `no-build` gesperrt; die Fehlermeldung nennt die erlaubten Phasen aus der Konstante.
- `/99-reset` ist für Claude per Skill aufrufbar (`disable-model-invocation: false`).
- `10-context`, `20-analyse` und `30-write-spec` nennen den Ausgang; README, `80-workflow` und der `abandon`-Docstring stimmen mit dem Verhalten überein.

## [4.48.58] - 2026-12-15

### Fixed — `endstate` meldet nach fremdem Merge nicht mehr „läuft noch“ (#927)
`workflow.py endstate` gleicht eine offene Auslieferung mit der Wirklichkeit ab: Ist das Issue geschlossen und der PR gemergt (auch ohne `ship.py`), wird der Stand auf `done` gesetzt, der Workflow archiviert und ein alter Wartevermerk geleert.

## [4.48.57] - 2026-12-15

### Fixed — `--help` hinter Unterbefehlen von `workflow.py` hat keine Wirkung mehr (#928)

- `workflow.py <unterbefehl> --help` (oder `-h`) zeigt nur noch die Hilfe (Aufrufform und Liste der Unterbefehle), Exit 0, und führt den Unterbefehl nicht aus. Bisher brach `abandon --help` den aktiven Workflow ab und `start --help` legte einen Workflow namens `--help` an.
- `start` lehnt Workflow-Namen ab, die mit `-` beginnen (BLOCKED, Exit 1, nichts angelegt); `abandon` lehnt eine Begründung ab, die mit `-` beginnt.

## [4.48.56] - 2026-12-15

### Added — Dirigent nimmt das ganze Epic ab und meldet Wiederholung ohne Wirkung (#916)

- Neu `core/hooks/dirigent_epic.py`: Sind bei einem Epic-Auftrag alle Teile fertig (geschlossen und nach #915 abgenommen bzw. nicht abnahmepflichtig) und ist das Epic offen, startet genau eine Sitzung `Epic-Abnahme #n` (Opus, Ortsregel, höchstens eine gleichzeitig, belegt keinen Umsetzungsplatz). Ihr Kommentar `Epic-Abnahme: erreicht` / `nicht erreicht` / `warten bis <Zeitpunkt>` entscheidet: erreicht schließt das Epic und meldet den PO-Satz im herdr und im Protokoll; nicht erreicht lässt neue Teile über den Plan laufen und startet danach die nächste Runde; warten startet erst nach dem Zeitpunkt neu. Nach drei Runden gleicher Art entscheidet der PO (`wartet.json`, `dirigent.py abnahme neu <repo>#<Epic>`). Störungen `epic_ohne_luecken` und `epic_ohne_ergebnis` als Fragesitzung. Ablage `epic_abnahmen.json`.
- Neu `core/hooks/dirigent_wiederholung.py`: Am Ende jedes Laufs zählt der Dienst gleiche Aktionen (`starten` ab 3, sonst ab 10; Verfall nach 60 Minuten) und meldet die Störung `wiederholung` mit genau einer Fragesitzung, ohne die Aktion zu unterdrücken. Ablage `wiederholungen.json`.

## [4.48.55] - 2026-12-15

### Fixed — Dirigent-Dienst hält die Seitenleiste je Auftrag zuverlässig (#922)

- Neu `core/hooks/dirigent_leiste.py`: Der Dienst legt je Auftrag einen eigenen herdr-Bereich `Dirigent <Auftrag>` an (auch unter Cron ohne `HERDR_WORKSPACE_ID`/`HERDR_PANE_ID`), ruft das Leisten-Skript mit dessen Umgebung auf und merkt die Zuordnung Auftragsschlüssel → Bereich in `zustand.json` (`leisten`); vorhandene Bereiche werden per `workspace list` geprüft und wiederverwendet, fehlende neu angelegt.
- Argumente im Format des Skripts: `--neu --epic '<Repo> #N'` bzw. `--neu '<Repo> #N' …` (statt `--issues repo#n`, das Exit 2 ergab).
- Bereiche ohne Auftrag (Kettenwechsel, entfernter oder fertiger Auftrag) schließt der Dienst; fremde Bereiche nie. herdr- oder Skriptausfall: nur Protokollzeile `seitenleiste: fehler: …`.

## [4.48.54] - 2026-12-15

### Added — Dirigent nimmt jedes Issue gegen sein eigentliches Ziel ab (#915)

- Neu `core/hooks/dirigent_abnahme.py`, Ablage `abnahmen.json` (`repo#n` → Status `offen`/`geschlossen`/`laeuft`/`erreicht`/`nicht_erreicht`/`po`). Abnahmepflichtig ist nur ein Issue, das der Dienst offen gesehen hat; „not planned“ zählt sofort als fertig.
- Vorprüfung ohne Modell: verknüpfter PR nicht gemergt (offener PR oder keiner gemergt), Release fehlt 30 Minuten nach dem Merge (bei `release.yml`), offene Kästchen unter `## Definition of Done` einer geänderten Spec → „nicht erreicht“ mit Befund-Kommentar. Abfragefehler oder ein jüngerer Merge: nichts passiert, der nächste Lauf prüft erneut.
- Sonst genau eine Abnahmesitzung je Schließung (`Abnahme #n`, Opus, Ortsregel, höchstens 2, belegt keinen Umsetzungsplatz, erhält keine Plan-Aktion). Ergebnis aus dem jüngsten Kommentar nach dem Start von OWNER/MEMBER/COLLABORATOR mit erster Zeile `Abnahme: erreicht` bzw. `Abnahme: nicht erreicht`. Erreicht → Nachfolger dürfen starten, Sitzung wird bei idle/done geschlossen. Nicht erreicht → Issue wieder offen, normaler Neustart; beim zweiten Mal Status `po` (Kommentar, `wartet.json`, kein Neustart), Freigabe per `dirigent.py abnahme neu <repo>#<n>`. 30 Min idle oder Pane weg ohne Ergebnis → Störung `abnahme_ohne_ergebnis` mit genau einer Fragesitzung. Gescheiterter Start, Öffnen oder Schließen: Protokoll, Exit 1, erneuter Versuch.
- `dirigent.plan()` bleibt rein: Soll-Einträge tragen `abnahme`; geschlossen zählt nur ohne Angabe (Altweg) oder mit `erreicht` als fertig. Schließgrund (`state_reason`) als `grund` im Soll. Seitenleiste bekommt `OPENSPEC_DIRIGENT_ABNAHMEN` und wird bei Statuswechsel neu gezeichnet.

## [4.48.53] - 2026-12-15

### Added — Dirigent-Dienst schließt erledigte Fragesitzungen selbst (#917)

- `dirigent_stoerung._fragen` merkt sich Pane, Arbeitsbereich, Rechner und Issue der Fragesitzung in `stoerungen.json`. Neu `dirigent_stoerung.aufraeumen` je Lauf: Status per `herdr_bridge.pane_lesen` (neu: `agent list` + letzte 40 Zeilen aus `pane read`; Pane weg → `weg`, Fehler → `None`). `idle`/`done` seit 30 Minuten oder Störung behoben → zuerst Kommentar ins Issue (`gh issue comment`, letzte Ausgabe auf 1500 Zeichen gekürzt), dann `close_pane_workspace`; `working`/`blocked` nie. Der Eintrag bleibt mit `geschlossen` stehen, solange die Störung vorkommt (keine zweite Fragesitzung). Gescheitertes Schließen: Protokoll `fragesitzung_schliessen`, Exit 1, erneuter Versuch; ein gescheiterter Kommentar verhindert das Schließen nicht.
- Offene Fragesitzungen fallen vor `plan()` aus den Ist-Sitzungen: kein belegter Platz, kein `anstossen`/`melden_*`.

## [4.48.52] - 2026-12-15

### Fixed — Dirigent-Dienst startet Sitzungen auch auf dem Server (#918)

- `herdr_bridge._start_session_remote`: ohne `machine` und ohne `taskpolicy` (Linux) startet `nice -n 10 claude …`; Mac-Ziele und eigener Mac bleiben bei `taskpolicy -b`. Erfolg gilt erst, wenn `herdr agent list` in der neuen Pane einen Agenten zeigt (Wartezeit `SS_AGENT_WAIT_S`, Standard 20 s); sonst Arbeitsbereich schließen und `False` (der Dienst protokolliert `fehler` statt `ok`).
- `dirigent_dienst._seitenleiste`: bei Exit ≠ 0 steht die erste stderr-Zeile (150 Zeichen) im Protokoll.

## [4.48.51] - 2026-12-14

### Added — Dirigent stößt eine stehende Sitzung einmal selbst an (#913)

- Steht eine Sitzung (Agent `idle`/`done`, `next` beginnt mit `/`) seit mindestens 5 Minuten ohne echtes Warten, sendet der Dienst `next` per `herdr [--machine M] agent prompt <pane> <befehl>` (neu: `herdr_bridge.prompt_pane`) und vermerkt `{next, ts}` je `rechner|pane` in `zustand.json` (`angestossen`). Genau einmal je `next`; steht sie 5 Minuten nach dem Anstoß weiter, folgt `melden_haenger` (Fragesitzung nach #897). Der Vermerk verfällt, sobald die Sitzung weiterläuft oder `next` sich ändert; ein gescheiterter Anstoß steht im Protokoll und wird im nächsten Lauf wiederholt (Exit 1).
- Neues Seitenleisten-Token `wartet` (= `waiting_on`, leer ohne); wartende und `blocked` Sitzungen werden nie angestoßen. `lage_uebersicht.parse_agents` reicht `next` und `wartet` weiter; `anstossen` löst keine Fragesitzung aus.

## [4.48.50] - 2026-12-14

### Added — Dirigent meldet unklare Fälle an eine Fragesitzung (#897)

- Was die Regeln von `plan()` nicht lösen (`fehler`, `melden_haenger`, unbekannte Aktion), wird zur Störung `<Auftrag>|<Art>|<Issue oder Text>`; je neuer Störung startet der Dienst genau eine Claude-Sitzung (Sonnet, bevorzugt iMac, sonst eigener Rechner), deren Auftrag Issue, Beleg (Aktion, letzte Protokollzeilen) und erwartete Entscheidung nennt. Ablage `stoerungen.json`; der Eintrag fällt weg, sobald die Störung nicht mehr vorkommt. Scheitert der Start, steht der Grund im Protokoll, der nächste Lauf versucht es erneut (Exit 1).
- `wartet.json`: Sitzungen, die auf den PO warten (`repo#n` mit Rechner); der Pfad geht in `OPENSPEC_DIRIGENT_WARTET` an das Seitenleisten-Skript. `starten`, `schliessen`, `melden_wartet`, `melden_steht` und `melden_rechner` lösen keine Fragesitzung aus.

## [4.48.49] - 2026-12-14

### Fixed — ship.py stellt den Schließ-Vermerk `Closes #N` sicher (#906)

- `scripts/ship.py` holt die Issue-Nummer aus dem zum Branch passenden Workflow und ergänzt `Closes #<N>` im PR-Text per `gh pr edit`, falls er fehlt (beim Anlegen und bei bestehendem PR, auch ohne `--merge`). `Fixes`/`Resolves` zählen ebenfalls.
- Mit `--merge` wird nur gemergt, wenn der Vermerk danach im PR-Text steht; ohne bekannte Issue-Nummer oder bei misslungener Ergänzung meldet ship.py `MERGED=no` mit Hinweis und endet mit Exit 1. So bleiben ausgelieferte Issues nicht mehr offen.
- Neuer Test `tests/test_ship_closes_vermerk_906.py`; `tests/test_ship_verhalten_824.py` liefert für den vollen Merge-Lauf jetzt eine Issue-Nummer mit Vermerk.

## [4.48.48] - 2026-12-14

### Fixed — Kette läuft nach /00-intake weiter (#905)

- `/00-intake` hat jetzt ein Phasenende wie die übrigen Phasenbefehle: `workflow.py chain 30-write-spec` (Fast Track) bzw. `workflow.py chain 10-context` (voller Prozess). Im Auto-Modus ruft Claude den nächsten Schritt sofort selbst auf, statt nach dem Intake stehen zu bleiben; die ⏳-Zeile erscheint nur noch bei Übergabe an eine Folgesitzung.
- Neuer Test prüft, dass jeder Phasenbefehl mit Folgeschritt (00 bis 50) den chain-Aufruf enthält.

## [4.48.47] - 2026-12-14

### Changed — Dirigent läuft im Server-Takt mit Heartbeat (#896)

- `/dirigent <Repo> #<Epic>` registriert nur noch den Auftrag im Dienst (`dirigent.py auftrag add`) und zeigt den Stand (`auftrag list`, `dirigent.log`); keine Runde-Schleife und kein `warten`-Wecker mehr in der Sitzung. `plan`, `ausfall` und `warten` bleiben als Altweg erhalten.
- Takt auf dem Server: `henemm-infra/scripts/dirigent-takt.sh` läuft per Cron alle 2 Minuten, aktualisiert einen eigenen Checkout auf `origin/main`, ruft `dirigent.py run` genau einmal und pingt den BetterStack-Heartbeat nur bei Erfolg; Sperre gegen Doppelläufe, Ursache jedes ausbleibenden Pings im Log.

## [4.48.46] - 2026-12-14

### Added — Dirigent als Dienst ohne Modell (#895)

- `dirigent.py run` führt Starten und Schließen selbst aus, ohne Claude-Sitzung und ohne eigene Pane: je Auftrag eine Runde von `plan()`; Start über den Fernstart-Weg (eigener Rechner ohne `--machine` und ohne Pfadübersetzung), Schließen des Arbeitsbereichs (Pane schon weg = Erfolg), Meldungen nur ins Protokoll.
- Auftragsliste unabhängig von einer Sitzung: `dirigent.py auftrag add <Repo> #<Epic>` bzw. Kette `#<N> #<M> …` (auch über Repos), `auftrag list`, `auftrag remove`. Daten in `$OPENSPEC_DIRIGENT_DIR` (Standard `~/.openspec/dirigent/`).
- Dateisperre gegen Doppelläufe („läuft schon“, Exit 0), Starts gelten 5 Minuten als belegt (auch für andere Aufträge desselben Laufs), Exit 1 bei gescheiterter Aktion, Protokoll `dirigent.log` auf 1000 Zeilen begrenzt, Seitenleiste nach Start/Schließen.
- `herdr_bridge`: Rechnernamen mit Leerzeichen (z. B. „MacBook Pro“) für `--machine`, neue Funktion `close_pane_workspace`. Takt und Heartbeat folgen in #896.

## [4.48.45] - 2026-12-14

### Added — Unter-Issue wird automatisch verknüpft (#900)

- `post_bash.py`: Nach `gh issue create`, dessen Titel, `--body` oder `--body-file` „Teil von #N“ oder „Part of #N“ enthält, hängt der Hook das neue Issue per GitHub-Sub-Issue-API unter #N und meldet „#M als Unter-Issue von #N verknüpft“.
- Schlägt das Verknüpfen fehl (Issue-ID nicht ermittelbar, API-Fehler), kommt ein Hinweis „FEHLGESCHLAGEN“ mit #M und #N an Claude; der Exit-Code bleibt 0.

## [4.48.43] - 2026-12-14

### Fixed — Dirigent zählt Plätze richtig (#891)

- `_ist` lässt die eigene Pane (`HERDR_PANE_ID` auf dem lokalen Rechner) aus: Der Dirigent belegt keinen Platz mehr.
- `phase_schluessel` erkennt „8 abgeschlossen“, „8/8“ und `phase8_complete` als `phase8_complete` („8/8 SHIP“ bleibt offen). Solche Sitzungen belegen keinen Platz, halten aber ihre Issue-Nummer belegt und lösen nur noch `schliessen` aus, keine Meldungen.
- `dirigent_uebernehmen(None, …)` schreibt nicht mehr in den Plugin-Cache (Ordner ohne `.git` mit `.claude-plugin/plugin.json`), Rückgabe False.

## [4.48.42] - 2026-12-13

### Fixed — Dirigent hält die Ortsregel ein (#888)

- `dirigent.ortsplaetze()` begrenzt die Plätze auf die erlaubten Rechner laut Tabelle `PROJEKTE` in `henemm-infra/scripts/sitzung-starten.sh` (nur Server-Ordner → nur Server, nur iMac-Ordner → nur iMac, mehrere Einträge → Schnittmenge, Einträge mit iMac-Ordner gehen reinen Server-Einträgen vor, unbekannt/Tabelle fehlt → unverändert). Gilt jede Runde, auch für laufende Dirigenten.
- `plan()`: Issues mit Label `ort:imac` dürfen auch auf gesperrten Rechnern starten; je Rechner höchstens ein Start pro Runde.

## [4.48.41] - 2026-12-13

### Fixed — Fernstart landet im Projektordner (#887)

- `herdr_bridge.remote_cwd`: beim Fernstart wird der Server-Pfad (`/home/hem/<repo>`, auch Worktree) in den Mac-Pfad `/Users/hem/Developer/<repo>` übersetzt, statt still in `/Users/hem` zu landen.
- `_start_session_remote` prüft vor `pane run` per `pane get` den Ordner der neuen Pane; weicht er ab oder scheitert die Abfrage, wird der Arbeitsbereich geschlossen und der Start meldet Fehlschlag (Soll und Ist im Grund).

## [4.48.40] - 2026-12-13

### Fixed — Dirigent schließt sich nicht mehr selbst (#886)

- `herdr_bridge.start_session(..., handoff=False)` setzt keinen Übergabe-Vermerk (`OPENSPEC_HANDOFF_PREV_PANE`); der Dirigent startet damit Geschwister, ohne dass die neue Sitzung ihn als Vorgängerin schließt. Standard bleibt `handoff=True`.

## [4.48.39] - 2026-12-13

### Changed — Dirigent: Abstimmung mit dem Aufräumer, Telegram nur bei Rechner-Ausfall (#882)

- `workflow.py handoff --close-prev <pane> --fertig`: der Dirigent kann Sitzungen geschlossener Issues ohne Übergabe-Beleg schließen (ruhende Pane, nie die eigene); „schon weg" bleibt Erfolg, auch im Wettlauf mit dem Aufräumer.
- `dirigent.py ausfall`: meldet einen Rechner-Ausfall erst nach zwei Runden und einmal je Störung (eine Nachricht über Claude MQ); Wartestellen und Hänger bleiben in Sitzung und Leiste.
- `dirigent.md` gekürzt und um „Wer schließt was" ergänzt.

## [4.48.38] - 2026-12-13

### Added — Dirigent-Kern und Befehl `/dirigent` (#881)

- Neuer Befehl `/dirigent`: eine Sitzung steuert ein Epic, plant je Runde die Starts nach freien Plätzen je Rechner (iMac 5, Server 2, MacBook Pro 4, MacBook Air 0), startet Folgesitzungen und wartet im Hintergrund.
- Neues Modul `core/hooks/dirigent.py` (`plan`, `warten`, `gestartet`) und `hook_utils.dirigent_uebernehmen`.
- Befehlsbudget in den Tests um 1200 Bytes auf 51 200 angehoben (dirigent.md 1687 Bytes).

## [4.48.37] - 2026-12-11

### Fixed — Vorgängerin wird nach der Übergabe zuverlässig geschlossen (#706)

- Schritt 1 jedes Startauftrags (`handoff --same`, nächstes Issue, anderer Rechner, `model-switch --start`) ist jetzt Pflicht: Vorgängerin mit genauem Befehl schließen und prüfen, dass sie weg ist. Bisher stand das nur als Rückfall im Text.
- Neuer Befehl `workflow.py handoff --close-prev [<pane>]`: wartet bis 90 s, schließt die ruhende Vorgängerin und meldet `CLOSED=yes` erst nach Gegenprüfung, sonst `CLOSED=no` mit `REASON=`. Auf einem anderen Rechner läuft er per `ssh` (`autonomy.handoff_ort.quelle`, Standard: Rechnername).
- `handoff-cleanup` und `handoff-cleanup-self` geben nicht mehr auf: bei letzter Marke ❗, `blocked`, `working` oder nicht lesbarem Zustand beobachten sie bis zu 12 Stunden weiter. Ist die Übergabe belegt (auch im archivierten Workflow), wird die ruhende Vorgängerin bei jeder Endmarke geschlossen. `working` und `blocked` werden nie geschlossen.
- Tests: `tests/test_fix_706_vorgaengerin.py` mit den Protokollfällen vom 11.12.2026.

## [4.48.36] - 2026-12-11

### Added — Basiszweig je Workflow (#875)

- Der Workflow-State trägt das Feld `base_branch` (Vorgabe `origin/main`, alte States ohne Feld bleiben gültig). Prüfbasis der Gegenprüfung und Phase-8-Änderungsmenge (`adversary_dialog.py`), Commit-Gate (`bash_gate.py`) und `workflow.py` lösen den Vergleichszweig daraus auf statt fest `origin/main`; Hilfsfunktionen `workflow_base_ref` und `normalize_base_ref` in `hook_utils.py`. Nachsetzen nur über `workflow.py set-base`.
- Tests: `tests/test_base_branch_875.py`; Doku: `docs/WORKFLOW_GUIDE.md`.

## [4.48.35] - 2026-12-09

### Changed — Gegenprüfung: Token-Verschwendung des Prüfers entfernt (#871, Folge aus Epic #734)

- Messung (25 Prüfer-Läufe seit 08.12., 3,0 Mio. Neu-Tokens): 18 % Ausgabe, 18–22 % Neuaufbau des Zwischenspeichers nach Wartepausen > 5 min (Polling auf Hintergrund-Gesamtlauf, Gesamtlauf doppelt), Ergebnisvolumen zu 62 % Dateien und Diffs (doppelt gelesen), Dialog-Datei mehrfach neu geschrieben.
- `core/agents/implementation-validator.md`: neuer Abschnitt „Token-Disziplin“ (Gesamtlauf einmal, unter 10 min blockierend, sonst mit kurzen Warteaufrufen ohne Turn-Ende, Diff einmal lesen, Ausgaben begrenzen, Dialog-Datei einmal schreiben, Befehle bündeln). Prüfumfang und alle Pflichten unverändert; doppelte Regelzeile 8 entfernt; Generat `.claude/agents/` nachgezogen.
- Neu: `scripts/pruefer_report.py` schlüsselt Prüfer-Läufe auf (Ausgabe, Neuaufbau nach Pause, Ergebnisvolumen je Werkzeugklasse) für die Nachmessung (AC-3: nach 3 Issues an #871 posten).

## [4.48.34] - 2026-12-09

### Fixed — Anderswo abgeschlossene Workflows sauber beenden (#755, Epic #734)

- `workflow.py reconcile` gibt zusätzlich `ISSUE_CLOSED=ja|nein|unbekannt` aus (gh, Timeout 10 s, nie ein Fehler). Sind Issue geschlossen und PR gemergt, kommt `SUGGEST_COMMAND=workflow.py closed-elsewhere` und `SUGGEST_STEP=-` statt des alten Pflicht-Schritts.
- Neuer Befehl `workflow.py closed-elsewhere`: prüft selbst per gh, dass das Issue geschlossen und ein PR zur Nummer gemergt ist, archiviert dann mit `status: completed_elsewhere`, gibt den Claim am Issue frei und entfernt State und aktiven Verweis. Sonst `BLOCKED:` und Exit 1, nichts verändert. `abandon` nutzt denselben Archiv-Helfer und verhält sich unverändert.

## [4.48.33] - 2026-12-09

### Fixed — ship.py setzt den Spec-Gate-Vermerk auch auf Worktree-Branches ohne Workflow-Namen (#810)

- `_shipping_workflow()` erkennt jetzt den aktiven Workflow der eigenen Sitzung auch dann, wenn der Branch (`worktree-<Zufallsname>`) weder Workflow-Namen noch Issue-Nummer enthält. Passt kein Workflow, meldet ship.py das auf stderr statt still zu schweigen.

## [4.48.32] - 2026-12-09

### Fixed — ship.py erkennt den Default-Branch über den ls-remote-Ausweichweg (#853)

- `default_branch()` las bei fehlendem `refs/remotes/origin/HEAD` den Namen falsch aus (`ref:` statt Branch-Name). Ein Default-Branch außer `main`/`master` wird jetzt erkannt und geschützt. Die beiden `xfail`-Markierungen in `tests/test_ship_verhalten_824.py` sind entfernt.

## [4.48.31] - 2026-12-09

### Fixed — Gestartete Sitzungen landen automatisch im Auftrag des eigenen Projekts (#867)

- `herdr_bridge.start_session(workspace=True)` aus einer Sitzung ohne Workflow startet eine Sitzung für ein Issue des eigenen Projekts jetzt mit dem Issue im Auftrag und öffnet das Übersicht-Fenster. Fremde Repos sind ausdrücklich nicht Teil des Umfangs (PO-Kommentar 2026-12-09).

## [4.48.30] - 2026-12-09

### Fixed — Staging-Schalter des Secrets-Schutzes wirkt in Worktree-Sitzungen (#864)

- `secrets_guard.py` und `bash_gate.py` erkennen den Marker `.claude/staging` jetzt auch im Arbeitsbaum der Sitzung (Worktree aus dem CWD bzw. dem Payload-Feld `cwd`, oder `CLAUDE_PROJECT_DIR`, wenn das ein Worktree ist), nicht mehr nur im Haupt-Ordner, den die Worktree-Pflicht für Schreibzugriffe sperrt. Gemeinsame Funktion `hook_utils.secrets_staging_active()`; `bash_gate` wertet damit auch `OPENSPEC_ENV` aus.
- `secrets_guard` übernimmt das Payload-Feld `cwd` (`adopt_payload_cwd`, wie `bash_gate` seit #384).
- Sperrmeldungen nennen nur noch wirksame Wege: `touch .claude/staging` im Arbeitsordner der Sitzung; `OPENSPEC_ENV=staging` wirkt nur, wenn es vor dem Sitzungsstart gesetzt war (ein `export` im Bash-Tool erreicht die Hooks nie).
- `.claude/staging` steht in `.gitignore` und in den `setup.py`-Laufzeiteinträgen, damit ein Marker im Worktree nicht versehentlich versioniert wird. `always_blocked` (Schlüssel, Zugangsdateien) bleibt immer gesperrt.

## [4.48.29] - 2026-12-09

### Fixed — `ship.py` liefert bei verspätet anlaufender CI nicht mehr ungeprüft aus (#791, Epic #734)

- `wait_ci` meldet `CI=none` nach der Wartezeit nur noch, wenn für den PR-Branch überhaupt kein Workflow-Lauf existiert (`gh run list --branch <headRefName> --limit 1`). Gibt es einen Lauf oder schlägt die Abfrage fehl, wartet `ship.py` weiter und endet spätestens mit `CI=timeout` (kein Merge). Repos ohne Pipeline liefern weiter wie bisher aus.

## [4.48.28] - 2026-12-09

### Fixed — Subprozess-Timeouts der Tests lastfest (#860)

- Eine autouse-Fixture in `tests/conftest.py` multipliziert ein `timeout`, das ein Test an `subprocess.run`, `Popen.communicate` oder `Popen.wait` übergibt, mit `OPENSPEC_TEST_TIMEOUT_FACTOR` (Standard 4, `1` schaltet ab; ungültige Werte fallen auf 4 zurück). Auf belasteten Rechnern scheitern Tests so nicht mehr an `subprocess.TimeoutExpired`, nur weil der Rechner langsam ist.
- Skaliert wird nur, wenn der Aufrufer in `tests/` liegt; App- und Hook-Code im selben Prozess behält seine echte Grenze. `timeout=None` bleibt unverändert. Regel in `docs/tests/timeout-faktor-860.md`.

## [4.48.27] - 2026-12-09

### Fixed — Restliche Workflow-State-Schreiber unter der Dateisperre (#859)

- `workflow.py waiting`, `deploy-status`, `ship-status`, das Zurücksetzen des Statusvermerks beim Sitzungsstart und `handoff --same --start` lesen den Workflow-State jetzt unter der Dateisperre `<state>.json.lock` (#737) frisch von der Platte, setzen nur ihre eigenen Felder und schreiben unter derselben Sperre. Ein parallel geschriebener Eintrag (z. B. die Hintergrund-Registrierung `claim nachholen` oder ein Phasenwechsel) geht nicht mehr verloren.
- Neue Hilfsfunktion `_patch_state(path, apply)`. Netz- und herdr-Aufrufe (Freigabe am Issue, Sitzungsstart) laufen weiterhin außerhalb der Sperre; bei `ship-status done|skipped` gewinnt der freigegebene `issue_claim`.

## [4.48.26] - 2026-12-09

### Changed — Wortlaut-Tests zu Intake, Typen, Freigabe, Ampel, Spec-Freeze und Phase-Listener prüfen Schnittstellen (#827, Epic #734)

- 26 Testfunktionen in 15 Dateien hingen an Prosa-Überschriften, ganzen Sätzen oder Verbotswörtern in Befehls-, Agenten-, Spec- und Kommentartexten (Kategorie C aus #817). Sie prüfen jetzt nur noch Schnittstellen: Befehlsaufrufe (`gh issue list`, `adversary_dialog.py risk`, `workflow.py process-mode|upgrade|add-artifact`, `start … --type`, `set-briefing`), Schalter und Marker (`--uebernehmen`, `--spur <name>`, `spur:<name>`, `INTAKE_RULE=score`, `AUTONOMY=auto`, `STOP`), Ampel-Zeilen (`## Ampel`, `Ampel: gruen|rot`), Konfig-Schlüssel (`bug_fix.require_tdd`, `bug_fix.max_files`) und `sync_skills.py --check`.
- Gestrichen, weil reine Prosa oder durch Verhaltenstests abgedeckt: `test_known_cause_means_low_uncertainty` (#250), die „1 Runde“-/„Full Process“-Verbote (#254), beide Prosa-Tests aus #485, drei Prosa-Tests aus #230 (Freeze erzwingt `edit_gate`) und drei Tests auf Spec-170-Wortlaut bzw. bash_gate-Kommentar (#277/#311); Begründung in `docs/artifacts/wortlaut-tests-827/streichungen.md`. Der Legacy-Hash-Test aus #439 liest Spec und Briefing jetzt aus der eingefrorenen Kopie `tests/fixtures/legacy_briefing_230/`.
- Bewusst festgeschrieben (`# Wortlaut bewusst festgeschrieben (#817)`): das Zeilenformat der Risikofragen `<Frage>: Ja|Nein` (Ausgabe an den PO, #742). Keine Änderung an Befehls-, Agenten-, Hook-, Doku-, Spec- oder Vorlagentexten.

## [4.48.25] - 2026-12-09

### Fixed — Phasenwechsel geht nicht mehr verloren (#737)

- Ein Phasenwechsel ging verloren, wenn die Hintergrund-Registrierung am Issue (`workflow.py claim nachholen`) gleichzeitig den Workflow-State schrieb. `_claim_store`, `_save_active` und `post_bash._record_test_run` lesen und schreiben die State-Datei jetzt unter einer gemeinsamen Dateisperre `<state>.json.lock` (max. ~2 s, danach fail-open).
- `_save_active` übernimmt einen vorhandenen `issue_claim` frisch von der Platte (abschaltbar mit `claim_from_disk=False`), damit kein Registrierungs-Eintrag verloren geht.

## [4.48.24] - 2026-12-09

### Changed — Wortlaut-Tests zu CLAUDE.md, Befehlstexten, Doku und README prüfen Schnittstellen (#828, Epic #734)

- 13 Testfunktionen in 8 Dateien hingen an Abschnittsüberschriften, ganzen Sätzen oder Verbotswörtern in CLAUDE.md, Befehlstexten, Hintergrund-Doku, README und `config.yaml`-Kommentaren (Kategorie C aus #817). Sie prüfen jetzt nur noch Schnittstellen: `**Version**:`, `#165`, Pfade (`core/hooks/`, `core/agents/`, `docs/befehle/<name>.md`, `.claude/agents/`), Skript- und Funktionsnamen, Schalter (`--cloud-gates`, `--retry`), `CLAUDE_CODE_REMOTE`, `workflow.py chain <skill>`, `endstate <name>`, YAML-Schlüssel und `sync_skills.py --check`.
- Neu: `test_step_cross_references_resolve` (ersetzt die festen Ankerlisten aus #677/#678) — jeder Verweis `/<befehl>` Step <X> in `core/commands/`, `core/agents/` und `docs/befehle/` muss auf eine Überschrift `Step <X>` bzw. `<X>.` in `core/commands/<befehl>.md` zeigen.
- Gestrichen: `test_architektur_has_moved_sections` (#580) und `test_anchor_headings_kept` (#678, durch den Querverweis-Test ersetzt); Begründung in `docs/artifacts/wortlaut-doku-828/streichungen.md`.
- Bewusst festgeschrieben (`# Wortlaut bewusst festgeschrieben (#817)`): die Überschrift „Rollen und Zusammenarbeit“ in CLAUDE.md (PO-Vorgabe, wortgleich in jedem Repo).
- Keine Änderung an Befehls-, Agenten-, Hook-, Doku-, README- oder Konfigurationstexten.

## [4.48.23] - 2026-12-09

### Changed — Wortlaut-Tests der Autonomie-Kette, Übergabe und Kontext prüfen Schnittstellen (#825, Epic #734)

- 28 Einträge (26 Testfunktionen) in 14 Dateien hingen an Prosa-Überschriften, Satz-Phrasen, Zeichenfenstern oder Prosa-Verboten und brachen bei harmlosen Umformulierungen (Kategorie C aus #817). Sie prüfen jetzt nur noch Schnittstellen: Marker (`AUTONOMY=auto`, `HANDOFF_DONE=`, `CHAIN=`, `SUGGEST_*`, `FOOTER=`), Befehlsaufrufe (`workflow.py chain|start|handoff|batch|approvals --auto`, `git push`, `git symbolic-ref`), Konfig-Schlüssel, Agententyp `Explore`, ❗Du-Zeilen, `#NNN` im CHANGELOG und `sync_skills.py --check`.
- Gestrichen, weil reine Prosa oder anderweitig abgedeckt: `test_human_gates_named` (#472), `test_replacement_paragraph_mentions_automatic_recall` (Wakeup-Blöcke), `test_feat_106_ac11_marked_superseded` (#120/#121).
- Bewusst festgeschriebener Wortlaut trägt den Kommentar `# Wortlaut bewusst festgeschrieben (#817): <Grund>` (Ausgabeblock „### Ausgabe: Zusammenfassung“/„### Freigabe-Ausgabe“, Ausgabeblock „## Intake-Bewertung:“).
- Keine Änderung an Befehls-, Agenten-, Hook- oder Vorlagentexten.

## [4.48.22] - 2026-12-09

### Changed — Ketten- und Sync-Tests prüfen Schnittstellen statt Wortlaut (#826, Folge aus #817, Epic #734)

- 27 Testfunktionen in fünf Dateien (`test_skill_stop_instruction.py`, `test_skills_sync.py`, `test_repo_own_aliases_147.py`, `test_plugin_refresh_746.py`, `test_cloud_agents_577.py`) prüfen statt Stop-Sätzen, Chaining-Prosa und Überschriften-Ankern die Schnittstellen: Kettenaufruf `workflow.py chain <skill>` steht nach dem Phasenwechsel `workflow.py phase <phase>`, Aufruf-Tokens, Archivpfad, Schalter-Namen, Fallback-Syntax und `sync_skills.check()`.
- Reine Prosa-Prüfungen sind gestrichen, Begründung je Test in `docs/artifacts/wortlaut-tests-826/streichungen.md`. Die Schlusszeile „⚙ PO-Briefing unabhängig erstellt · agent-os-openspec {version}“ bleibt bewusst wörtlich gesichert, weil sie beim PO ankommt.

## [4.48.21] - 2026-12-09

### Changed — Auslieferungs-Tests prüfen Verhalten und Token statt Wortlaut (#824, Folge aus #817, Epic #734)

- Neu: `tests/test_ship_verhalten_824.py` prüft `scripts/ship.py` per Fake-git/-gh mit Aufrufprotokoll: Default-Branch-Ausweichweg über `ls-remote --symref`, beide Wege scheitern → kein Default-Branch, Exit 2 auf `main` ohne `--branch` und bei detached HEAD (jeweils ohne Push), Suffix `-2` bei nur remote belegtem Namen, voller Lauf ohne `reset`/`--force` und ohne Push auf den Default-Branch.
- 30 Testfunktionen in zehn Dateien (Auto-Ship, Default-Branch, Deploy, Endzustand, Klartext-Vorlagen) prüfen statt Prosa-Sätzen Marker (`AUTO_SHIP=on|off`), Befehlsaufrufe (`auto-ship`, `ship.py`, `git switch -c`, `ship-status done`) und Struktur (Liste mit dem `auto-ship`-Aufruf statt fetter Punkt-Titel, Ausgabeblöcke über Überschrift plus `---`). Reine Prosa-Prüfungen sind gestrichen oder durch die Verhaltenstests ersetzt; eine harmlose Umformulierung („startet nie ein Deploy“, umbenannter Punkt „Committen“) bricht keinen Test mehr.
- Gefundener Fehler: der `ls-remote`-Ausweichweg in `ship.default_branch` liefert einen leeren Namen (#853); die beiden betroffenen Tests sind bis zum Fix als `xfail(strict=True)` markiert.

## [4.48.20] - 2026-12-08

### Changed — Wortlaut-Tests prüfen Schnittstellen statt Prosa (#823, Epic #734)

- 27 Testfunktionen in 14 Dateien hingen an Abschnittsüberschriften, Satz-Regex oder Verbotswörtern je Zeile und brachen bei harmlosen Umformulierungen (Kategorie C aus #817). Sie prüfen jetzt nur noch Schnittstellen: Marker, Befehls- und Skriptaufrufe, Codeblock-Inhalt und `sync_skills.py --check`.
- Gestrichen, weil reine Prosa oder doppelt abgedeckt: `test_verstehen_does_not_demand_full_reading`, `test_has_section_ausgaben_knapp_halten` (#809), `test_developer_agent_forbids_qa_gate_run`, `test_developer_agent_explains_cache_reason` (#804).
- Bewusst festgeschriebener Wortlaut trägt den Kommentar `# Wortlaut bewusst festgeschrieben (#817): <Grund>` (Schlussfrage an den PO, Feld `übersprungen` der Ergebniszeile).
- Keine Änderung an Befehls-, Agenten- oder Hook-Texten.

## [4.48.19] - 2026-12-08

### Fixed — Mini-Spec-Vorlage passt zum Edit-Gate (#800, Epic #734)

- Die Fast-Track-Vorlage (`docs/befehle/00-intake.md`, „Mini-Spec“) gibt jetzt `## Acceptance Criteria` mit `- **AC-N:**`-Einträgen vor statt `## Was ändert sich`; ein Satz unter der Vorlage nennt die Gate-Anforderung (mindestens 30 Zeichen je Eintrag). Ein vorlagentreuer Fast Track wird beim ersten Code-Edit nicht mehr gesperrt. Gate, Freeze-Hash und Adversary-Parser bleiben unverändert.
- `/30-write-spec` nennt im Fast-Track-Abschnitt die Pflicht-Überschrift (Absatz gekürzt, Befehl bleibt bei 5000 Bytes).
- Tests: `tests/test_minispec_vorlage_800.py` füllt die Vorlage und prüft sie gegen `extract_ac_entries` und `_check_acceptance_criteria`.

## [4.48.18] - 2026-12-08

### Changed — ios implementation-validator mit Server-Konventionen (#849, Epic #734)

- Der ios-`implementation-validator` trägt den Abschnitt „Server-Konventionen“ wortgleich wie der Core-Validator (#841): iOS-Projekte können Server-Scripts enthalten, und die ios-Planer prüfen sie seit #848 bereits danach.
- `localizer`: Das Commit-Format ist nur noch ein Vorschlag an die Hauptsitzung, passend zur Regel „Kein Commit“.
- Tests: `tests/test_agents_server_konventionen_841.py` prüft den Soll-Wortlaut auch im ios-Validator und dass localizer, mock-data-generator und ui-test-debugger den Abschnitt nicht tragen.

## [4.48.17] - 2026-12-08

### Changed — Planer-Agenten starten ohne CLAUDE.md, mit Server-Konventionen (#848, Epic #734)

- `omitClaudeMd: true` und Abschnitt „Projektregeln“ jetzt auch bei `bug-investigator`, `feature-planner`, `spec-writer` (core) sowie den ios-Agenten `bug-investigator`, `feature-planner`, `localizer`, `mock-data-generator`, `ui-test-debugger`.
- Die planenden Agenten (bug-investigator, feature-planner, spec-writer; core und ios) tragen den Abschnitt „Server-Konventionen“ wortgleich aus #841. Die ios-Agenten localizer, mock-data-generator und ui-test-debugger schreiben nur App-Code und bekommen ihn nicht.
- Messung (erste Nachricht des Teilagenten): bug-investigator 24.641 → 10.224 Tokens, spec-writer 22.392 → 7.433 Tokens je Start.
- Tests: Ausnahmelisten in `tests/test_agents_omit_claude_md_831.py` leer, jeder ios-Agent muss entschieden sein; `tests/test_agents_server_konventionen_841.py` prüft den Soll-Wortlaut auch in den Planer-Agenten.

## [4.48.16] - 2026-12-08

### Changed — übrige Framework-Agenten starten ohne CLAUDE.md (#833, Epic #734)

- `omitClaudeMd: true` zusätzlich bei `analysis-challenger`, `bug-intake`, `test-runner`, `user-story-planner` (mit Abschnitt „Projektregeln“) sowie `external-validator`, `fresh-eyes-inspector`, `spec-validator` (ohne Lese-Schritt, arbeiten absichtlich ohne Projektkontext); ebenso die ios-Varianten von `implementation-validator` und `test-runner`.
- Ausgenommen, weil sie Lösungen oder Code für Konsumentenprojekte entwerfen und die Server-Konventionen der Nutzer-CLAUDE.md brauchen (#841): `bug-investigator`, `feature-planner`, `spec-writer` und die code-schreibenden ios-Agenten. HA-Modul-Agenten haben kein Frontmatter und werden nicht geladen (#842).
- Abschnitt „Projektregeln“ nennt jetzt auch `CLAUDE.local.md` (wird von `omitClaudeMd` ebenfalls ausgeblendet).
- Test `tests/test_agents_omit_claude_md_831.py` führt eine vollständige Entscheidungstabelle: ein neuer Core-Agent ohne Entscheidung lässt ihn fehlschlagen.

## [4.48.15] - 2026-12-08

### Changed — Server-Konventionen für developer-agent und implementation-validator (#841)

- Seit #831 starten die Teilagenten ohne Nutzer-`CLAUDE.md`; die Server-Konventionen erreichten sie nicht mehr. `developer-agent` und `implementation-validator` haben jetzt nach „Projektregeln“ einen wortgleichen Abschnitt „Server-Konventionen“ (gilt nur bei Server-Scripts, Cronjobs, Diensten, Mailversand oder Secrets): BetterStack-Heartbeat nur bei fachlichem Erfolg (Readiness), Mailversand nur über Resend (`smtp.resend.com:587`), Secrets nur aus `/etc/henemm/secrets.env`, keine Secrets in Code, Logs, Ausgaben oder Nachrichten. Ein Verstoß gilt als Befund.
- Probe (Sonnet, Cronjob-Auftrag ohne Nutzer-`CLAUDE.md`): ohne Block drei von vier Konventionen verletzt, mit Block alle eingehalten.
- `.claude/agents/` neu generiert; Test `tests/test_agents_server_konventionen_841.py`.

## [4.48.14] - 2026-12-08

### Changed — Cloud-Agenten-Kopien mit Kurzbeschreibung (#836, Epic #734)

- `scripts/sync_cloud_agents.py`: Die Projekt-Kopien in `.claude/agents/` tragen statt der vollen `description` nur `Cloud-Kopie von agent-os-openspec:<name>`. Lokale Sitzungen sehen jede Agentenbeschreibung damit nicht mehr doppelt (Plugin-Agent plus Projekt-Agent); Body, Modell und Werkzeuge bleiben identisch. Die Kopien bleiben im Repo: per SessionStart-Hook erzeugte Agenten lädt dieselbe Sitzung nachweislich nicht (gemessen mit Claude Code 2.1.339).
- `setup.py` (Konsumenten-Kopien) nutzt dieselbe Kürzung.
- Außerhalb des Repos (henemm-infra#614): Hennings Nutzer-CLAUDE.md war je Rechner verschieden (iMac 37,7 Tsd. Zeichen); jetzt eine gemeinsame Kurzfassung (18,5 Tsd.) mit Nachschlagedatei, zentral verteilt.

## [4.48.13] - 2026-12-08

### Changed — Späte Freigabe ohne Cache-Neuaufbau (#835, Epic #734)

- `core/hooks/phase_listener.py`: Wirkt eine Freigabe (phase3_spec → phase4_approved), besteht die Nachricht nur aus dem Freigabe-Wort (z. B. `approved`, `approved.`), gibt es keine Budget-Rückfrage und keinen Sperrgrund und meldet `workflow.py context` `CONTEXT_HANDOFF=on`, startet der Hook selbst `handoff --same --start` und hält die Nachricht von der alten Sitzung fern (`decision: block`, Hinweis „Freigabe gilt; die Umsetzung läuft in einer frischen Sitzung weiter.“). Die alte Sitzung rechnet keinen Turn mehr; gemessen kostete eine späte Freigabe (> ~60 min) im Schnitt ≈ 120 Tsd. Tokens Cache-Neuaufbau (12 von 45 Freigaben in 2 Wochen).
- Freigabe mit Zusatztext, `CONTEXT_HANDOFF=off`, gescheiterter Start der Nachfolgerin (`STARTED` ≠ yes/already) oder jeder Fehler im neuen Teil: Nachricht geht wie bisher an die laufende Sitzung (fail-open). Die Sitzungs-Id für die Kontextmessung kommt aus dem Payload, wenn `CLAUDE_CODE_SESSION_ID` fehlt.
- `hooks/hooks.json`: Zeitlimit des `phase_listener` (UserPromptSubmit) von 5 auf 30 s, wie bei `post_bash`; der Start der Nachfolgerin über herdr ruft mehrere Befehle mit eigenen Zeitlimits auf und darf nicht mittendrin abbrechen. Die Cloud-Hooks werden per `scripts/sync_cloud_hooks.py` nachgezogen.
- Tests: `tests/test_835_freigabe_handoff.py` (AC-1 bis AC-6, dazu Zeitlimit-Prüfung).

## [4.48.12] - 2026-12-08

### Changed — Nur-Lese-Recherche als Explore statt general-purpose (#834)

- `/00-intake`, `/10-context`, `/30-write-spec` (Halbsatz, innerhalb der Größengrenzen; `/20-analyse` nutzt Explore schon) und `docs/arbeitsweise.md`: Wer nur sucht und liest, startet als `Explore`-Teilagent (mit `model`), nie als `general-purpose`; Ergebnisdateien schreibt der Hauptkontext; parallel nur so viele Agenten wie nötig.
- Messung 2026-12-08, gleiche Frage, gleiches Ergebnis, Sonnet: `Explore` 23,6 Tsd. Tokens, `general-purpose` 60,9 Tsd. (rund 2,5-fach). Ausgangswert `token_report.py --since 2026-12-01`: `general-purpose` 1,30 Mio. Neu-Tokens, `Explore` 0,07 Mio.

## [4.48.11] - 2026-12-08

### Changed — claude.ai-Konnektoren im Framework-Repo abgeschaltet (#832, Epic #734)

- `.claude/settings.json`: `"disableClaudeAiConnectors": true`. Sitzungen in diesem Repo laden die claude.ai-Konnektoren (Gmail, Drive, Docs, Frieda, Restock, Wetter, Loose Ends) nicht mehr; andere Repos und das Konto bleiben unberührt. Wirkt nur bei lokalem Claude Code (CLI/herdr); Cloud- und Desktop-Sitzungen bekommen Konnektoren vom Host und sind nicht betroffen.
- Messung (`claude -p` im selben Worktree, Eingabe-Tokens beim Start): vorher 55.142 Tokens, 7 MCP-Server, 165 Werkzeuge; nachher 50.260 Tokens, 0 MCP-Server, 26 Werkzeuge. Ersparnis rund 4.900 Tokens (9 %) je Hauptsitzung.

## [4.48.10] - 2026-12-08

### Changed — Teilagenten starten ohne CLAUDE.md (#831)

- `developer-agent`, `implementation-validator`, `po-briefer`, `docs-updater` tragen `omitClaudeMd: true` im Frontmatter (Quelle `core/agents/`, Generat `.claude/agents/`): Claude Code ≥ 2.1.271 lädt für sie weder Nutzer- noch Projekt-`CLAUDE.md` (Probe: Start mit 2.459 statt 21.418 Tokens); ältere Versionen ignorieren das Feld.
- `developer-agent`, `implementation-validator`, `docs-updater` bekommen einen Abschnitt „Projektregeln“: zuerst die Projekt-`CLAUDE.md` lesen, nichts auf echten Geräten des Nutzers (nur Simulator), kein Commit/Push. `po-briefer` braucht keinen Lese-Schritt.
- Test: `tests/test_agents_omit_claude_md_831.py`.

## [4.48.9] - 2026-12-08

### Fixed — Zeitgrenzen-Tests wackeln nicht mehr unter Rechnerlast (#816)

- Nur Testcode. `tests/test_issue_claim_461.py`: `World.project()` gibt dem Fake-gh standardmäßig 15 s statt 1 s; der Zeitlimit-Fall prüft weiter ausdrücklich 1 s gegen einen 4-s-Stub.
- „Wartet nicht“-Prüfungen per Freigabe-Schalter statt Wanduhr (`test_plan_issue_titel_490.py::test_start_fetches_detached`, `test_herdr_sidebar_466.py::test_hanging_binary_does_not_block`, `test_issue_claim_461.py::test_phasenwechsel_aktualisiert_per_patch_abgekoppelt`, `test_plugin_refresh_746.py::test_hook_session_start_throttled`): der Stub blockiert, bis der Test eine Freigabedatei anlegt (höchstens 60 s). Geprüft wird, dass der Aufruf mit Exit 0 zurückkehrt, solange der Stub blockiert und sein Ergebnis fehlt, und dass das Ergebnis nach der Freigabe ankommt.
- Laufzeitprüfungen per CPU-Zeit statt Wanduhr (`test_config_edit_schutz_473.py` Varianten-Explosion, `test_mention_guard_617.py` 150 KB): `resource.getrusage(RUSAGE_CHILDREN)`, Grenzen unverändert 2,0 s.
- Nachweis: betroffene Dateien mit `-n 10` unter Last (16 Brenner, Last bis 28) grün, vorher 11 rot; Gegenprobe (synchrone Bridge, teure Prüfung im Hook) macht die Tests rot.

## [4.48.8] - 2026-12-08

### Changed — Tests prüfen Verhalten statt CHANGELOG-Abschnitten und Versionsnummern (#817, Epic #734)

- Tests, die einen festen CHANGELOG-Versionsabschnitt, den `[Unreleased]`-Anker, `### Added` oder den Zeilenanfang `- **#NNN` verlangten, prüfen jetzt über den gemeinsamen Helfer `tests/_changelog.py` nur noch, dass ihr Issue im CHANGELOG steht (mit tragenden Stichwörtern im selben Eintrag); Versions-Untergrenzen und kopierte `**Version**:`-Prüfungen in Einzeltests entfallen, neu ist zentral in `tests/test_readme_version_195.py`: oberster CHANGELOG-Abschnitt == plugin.json-Version. Die config.yaml-Prüfung aus #739 vergleicht nur noch die betroffenen Schlüssel statt eines Hashes der ganzen Datei; bewusst behaltener Wortlaut trägt den Kommentar `# Wortlaut bewusst festgeschrieben (#817)`. Bestandsliste: `docs/tests/wortlaut-inventar-817.md`.

## [4.48.7] - 2026-12-08

### Fixed — Plan-Pane-Tests wackeln nicht mehr unter Last (#818)

- `run_plan_pane_close` (`core/hooks/herdr_bridge.py`): die Zeitgrenzen für `pane list` (0,4 s) und `pane process-info` (0,3 s) sind jetzt Modulkonstanten `PP_CLOSE_LIST_TIMEOUT_S` und `PP_CLOSE_OWNS_TIMEOUT_S` neben `PP_CLOSE_BUDGET_S`. Werte und Verhalten in Produktion unverändert.
- `tests/test_plan_pane_lifecycle_496.py`: `Case.session_end` startet plan-pane-close über einen kleinen Starter, der `herdr_bridge` importiert, für Funktionstests großzügige Grenzen setzt (Budget 30 s) und `run_plan_pane_close()` aufruft. Bisher tötete die 0,4-s-Grenze den Python-Stub, wenn dessen Interpreterstart unter Last länger dauerte (`closes_only_own_pane`, `not_delayed_and_close_is_lightweight`). Der Zeitbudget-Fall (`close-hang`) läuft mit den echten Grenzen, belegt den Herdr-Aufruf über das Aufrufprotokoll des Starters und misst die Dauer nur um `run_plan_pane_close()`. Der Import-Probe-Fall bleibt beim echten Einstieg (`runpy`), setzt die Grenzen aber beim Eintritt in `run_plan_pane_close` großzügig. Nachweis: mit 0,5 s künstlicher Stub-Startverzögerung ist die Datei grün (vorher 5 Fehlschläge).

## [4.48.6] - 2026-12-08

### Changed — Testsuite schneller: Doppelläufe entfernt, lokal parallel (#605, Epic #734)

- Sechs Tests starteten andere Testdateien als Unterprozess noch einmal („bestehende Tests bleiben grün“, bis 107 s je Test), obwohl diese Dateien im Gesamtlauf ohnehin laufen. Entfernt aus `test_config_edit_schutz_473.py` (2), `test_phase_listener_followlines_311.py`, `test_bash_gate_erkennung_299.py`, `test_allowlist_haertung_437.py` und der #93-Block in `test_release_tested_proof_633.py`. Ersatz: `tests/test_suite_tempo_605.py` prüft in einem `pytest --collect-only`-Lauf, dass jede dieser Zieldateien existiert und eingesammelt wird.
- `test_gate_event_log_worktree_280.py`: der Leck-Test lässt die beiden früher leckenden Dateien in einem lokalen Klon (`git clone --local`) laufen und prüft dessen Gate-Log. Eine Blockade einer anderen Sitzung im echten Log macht ihn nicht mehr rot; ein echtes Leck weiterhin.
- Lokaler Lauf: venv mit `pytest pyyaml pytest-xdist`, `-n 4` (`docs/arbeitsweise.md`, `CLAUDE.md`). `-n auto` belegt auf geteilten Rechnern alle Kerne und machte in der Messung Tests mit knappen Zeitgrenzen rot (#816).

## [4.48.5] - 2026-12-08

### Fixed — Übergabe startet nie eine zweite Nachfolgerin (#815)

- `_handoff_same_start` gibt `STARTED=already` ohne herdr-Aufruf zurück, sobald die eigene Pane in `handed_over_panes` steht, unabhängig von Phase und Vermerk `handoff_same`. Bisher verwarf ein Phasenwechsel nach der Übergabe den Vermerk (#700), und ein zweites `handoff --same --start` (auch über `chain`) startete eine weitere Sitzung (Fall `fix-808`: w66 und w67 im Abstand von 17 s). Die gestartete Nachfolgerin (Pane = `handoff_same.to`) darf wie bisher weiter übergeben (#774).
- Tests: `tests/test_handoff_einmal_815.py`.

## [4.48.4] - 2026-12-08

### Fixed — developer-agent fortsetzen statt neu starten (#808)

- `/50-implement` Step 3, ROT-Fix und BROKEN-Fix (8b) setzen einen developer-agent desselben
  Workflows per `SendMessage` fort, statt ihn neu zu starten; Neustart nur als Rückfall.
- `/40-tdd-red` hält die Agent-ID des RED-schreibenden developer-agent fest. Der Adversary startet weiter frisch.

## [4.48.3] - 2026-12-08

### Changed — Entwickler-Agent liest gezielt statt ganzer Dateien (#809, Epic #734)

- Messung Server (181 developer-agent-Läufe seit 01.12.): 24,3 Mio. Zeichen Werkzeug-Ausgaben, davon 62 % Dateien lesen (`sed -n` 5,3 Mio., Read ohne Zeilenbereich 4,6 Mio., `cat` 3,1 Mio., Read mit Bereich 2,1 Mio.); `workflow.py`/`qa_gate` 1,1 Mio. Ursache im Text: Schritt 1 verlangte „Lies vollstaendig“ auch für die betroffenen Quelldateien.
- `developer-agent` Schritt 1: Spec und Testdateien der Spec ganz lesen; betroffene Quelldateien gezielt (erst `grep -n`, dann Read mit `offset`/`limit` bzw. `sed -n a,bp`), nie `cat` ganzer Dateien, keine Datei zweimal. Neuer Abschnitt „Ausgaben knapp halten“: `grep` mit `-n` und Begrenzung, lange Ausgaben in eine Datei und nur `tail`/`grep` daraus, kein `workflow.py` ohne ausdrücklichen Auftrag, nach einem Edit nicht erneut ganz lesen.
- Neu: `scripts/tool_output_report.py` misst die Werkzeug-Ausgaben eines Agent-Typs aus den Subagent-Transcripts (`--agent`, `--since`, `--root`, `--top`), gruppiert nach Read ganz/Bereich, Bash-Befehl, `workflow.py`/`qa_gate`, pytest. Grundlage für die Nachmessung an #809.
- Tests: `tests/test_developer_agent_knapp_809.py`.

## [4.48.2] - 2026-12-08

### Fixed — Adversary-Rundenzähler überlebt Übergaben (#794)

- Ursache: Ein BROKEN des Prüf-Agenten landete nie im Workflow-Zustand; erst
  `qa_gate.py --checklist` schrieb am Ende einen Eintrag in `adversary_results`.
  `agent_spawn_gate` sah vor dem dritten Prüflauf nur ein BROKEN, und die Eskalation
  nach dem zweiten BROKEN hing nach Übergaben allein am Gesprächsverlauf (#781: vier
  Prüfläufe, rund 200k Tokens je Lauf).
- `/50-implement`: bei BROKEN zuerst `workflow.py set-verdict BROKEN:<Kurzgrund>
  --source adversary`, dann der Fix (Skill-Generat nachgezogen).
- `workflow.py`: `next_step()` nennt in `phase6_implement`/`phase6b_adversary` nach dem
  zweiten BROKEN (letztes Ergebnis BROKEN) den Schritt „PO-Entscheidung nach zweitem
  BROKEN …“; Endzustand ist „❗ Du“, auch im Auto-Modus. Usage von `set-verdict` nennt
  `--source validate|adversary`. herdr zeigt dafür kein Freigabe-Wort `approved`.
- Derselbe Prüflauf zählt nur einmal: `record_verdict` merkt sich je Eintrag die
  Spawn-Nummer (`spawn`) und hängt ein BROKEN aus `qa_gate --checklist` nicht erneut an,
  wenn `set-verdict --source adversary` denselben Lauf schon gezählt hat (Gegenprüfung
  F001); Altbestand ohne `spawn` und dieselbe Quelle zweimal zählen weiter.

## [4.48.1] - 2026-12-08

### Changed — Entwickler-Agent ohne volle Testsuite (#804)

- `developer-agent` (Step 3) führt nur noch gezielte Tests aus (Testdateien der Spec und der geänderten Module, ohne `-q`) und schreibt den letzten grünen Lauf nach `docs/artifacts/<workflow>/green-targeted.txt`. Er startet nie die volle Suite (`pytest tests/`, `qa_gate.py --run`) und wartet nie auf Hintergrundläufe: mehr als 5 min Warten lässt seinen Prompt-Cache ablaufen (gemessen: 35 % der Neu-Tokens des Agenten).
- `/50-implement` Step 3 (Agent-Auftrag) und Step 4: GREEN-Artefakt ist `green-targeted.txt`; die volle Suite läuft genau einmal je Phase durch den Orchestrator in Step 8d (`qa_gate.py --run`, unverändert). Auto-GREEN prüft das gezielte Artefakt wie bisher.
- Der gezielte Lauf übernimmt aus `qa_gate.test_command` nur den Runner, nicht dessen Pfadargumente (`tests/`) und nicht `-q`/`--no-header`: sonst liefe doch die volle Suite, und eine knappe Ausgabe unter 100 Byte würde Auto-GREEN ablehnen. In den Kontext liest der Agent aus `green-targeted.txt` nur `tail -n 30` (#793).
- Tests: `tests/test_developer_agent_targeted_804.py`.

## [4.48.0] - 2026-12-08

### Changed — Spec-Phase: Strukturprüfung ohne Agent (#803, Epic #734)

- Neu: `workflow.py spec-check [<spec-pfad>]` prüft eine Spec mit derselben Regel wie Freigabe- und CI-Spec-Gate (`check_spec_content`: Pflicht-Abschnitte, AC-N-Einträge, Platzhalter, ADR-Feld). Ausgabe `SPEC_CHECK=ok` (Exit 0) oder `SPEC_CHECK=fail` mit je Befund einer Zeile `- …` (Exit 1); ohne Pfad gilt `spec_file` des aktiven Workflows.
- `/30-write-spec` Step 3 startet den Haiku-Agenten `spec-validator` nicht mehr, sondern ruft `spec-check` auf (bei `fail` Spec korrigieren, erneut prüfen). Der `po-briefer` bleibt unverändert und unabhängig und ist der einzige Agent, der die Spec in Phase 3 liest. Messung Server bis 08.12.: spec-validator 1,34 Mio. Neu-Tokens, die künftig entfallen.
- `core/agents/spec-validator.md` bleibt für direkte Aufrufe bestehen (kein Breaking Change). Fast Track unverändert.
- Tests: `tests/test_spec_check_803.py`; angepasst: `test_ablauf_paritaet_740`, `test_foreground_checkers_83`, `test_cloud_agents_577`, `test_commands_slim_740`.

## [4.47.1] - 2026-12-08

### Fixed — Token-Bericht ordnet Nachfolge-Sitzungen ihrem Issue zu (#802)

- `scripts/token_report.py`: Der Übergabe-Auftrag „Bitte den laufenden Workflow `<name>` [für Issue #N] …“ (von `workflow.py handoff`) am Anfang einer Nutzer-Nachricht zählt als Issue-Marke ab der nächsten Antwort; ohne „für Issue #N“ gilt die Nummer aus dem Workflow-Namen. Zitate mitten im Text und Werkzeug-Ergebnisse zählen nicht.
- Anlass: Nachfolge-Sitzungen laufen in Zufalls-Worktrees ohne Issue im Zweignamen und rufen kein `start --issue` auf. Sie landeten als „nicht zuordenbar“ in der Zeile „ohne Workflow“. Messung Server (Stand 08.12.): „ohne Workflow“ 14,45 → 1,04 Mio. Neu-Tokens, „nicht zuordenbar“ 25,1 % → 0 %; die Tokens fallen jetzt in die echten Phasen (phase6_implement 7,3 → 13,2 Mio., phase7_validate 6,4 → 8,3 Mio., phase6b_adversary 4,5 → 6,7 Mio., phase3_spec 5,9 → 6,5 Mio.).
- Tests: `tests/test_token_report.py` (`*_802`).

## [4.47.0] - 2026-12-08

### Changed — /60-validate ohne Doppelarbeit zum Adversary (#795, Epic #734)

- Neu: `workflow.py qa-stamp` gibt Auskunft, ob der Lauf-Stempel (`qa_run_stamp`) des aktiven Workflows grün ist und zum aktuellen Code-Stand und Testbefehl passt: `QA_STAMP=ok`, `QA_STAMP=stale` plus `REASON=<Grund>` oder `QA_STAMP=none` (kein aktiver Workflow, kein Stempel, kein `qa_gate.test_command`). Dieselbe Prüfung wie am Commit-Gate, aber unabhängig von `qa_gate.require_run`; Exit immer 0, kein Gate, keine Zustandsänderung.
- `/60-validate` Step 1 (schlanker Weg) startet keinen Teilagenten mehr: der Haiku-Prüfer `SPEC UND SCOPE CHECK` entfällt. `qa_gate.py --run` läuft nur noch bei einem Wert ungleich `QA_STAMP=ok`; sonst kommt die Testzahl aus der Ausgabedatei des Stempels. Die Umfangsprüfung macht der Hauptkontext per `git diff --stat origin/main...HEAD` gegen die Dateien der Spec (Abweichungen namentlich im Validation Report, keine Sperre); die AC-Erfüllung gilt durch `adversary_dialog.py validate` als belegt.
- Unverändert: `VALIDATE_AGENTS=full`, Docs-Updater, Auto-Fix, BROKEN-Pfad, Direkt-Weg; Commit- und Phase-8-Prüfung bleiben bei `qa_run_stamp_problem`.
- Tests: `tests/test_validate_slim_795.py`.

## [4.46.6] - 2026-12-08

### Changed — Knappe Testausgaben im Kontext (#793, Epic #734)

- Messung (Sitzungen dieses Rechners seit 24.11.): pytest-Ausgaben machen ~0,7 % der Neu-Tokens aus (1.187 Aufrufe, Median 466 Zeichen, Maximum 20.677). Der Hebel ist klein; umgesetzt wird nur die Vereinheitlichung.
- Standardaufruf in `40-tdd-red`, `implementation-validator`, `test-runner`, `docs/arbeitsweise.md` und im Hinweis von `qa_gate.py`: `pytest -q --no-header -rfE --tb=short`; lange Läufe in eine Datei, in den Kontext nur `tail -n 30`.
- `50-implement`: Developer-Brief nennt „nur betroffene Tests, Suite einmal je Phase“ über `qa_gate.py --run`.

## [4.46.4] - 2026-12-08

### Fixed — Autostash-Test unabhängig von der Git-Sprache (#787)

- `tests/test_bash_gate_erkennung_299.py`: Die Hilfsfunktion `_git` startet Git mit `LC_ALL=C`/`LANG=C`. Die Kontrolle „alter Rat scheitert mit `index contains uncommitted changes`“ war bei deutscher Git-Sprache rot (iMac, MacBook Pro); die Prüfung selbst bleibt unverändert streng.

## [4.46.3] - 2026-12-08

### Fixed — Direkt-PR besteht das CI-Spec-Gate ohne Handgriff (#789)

- `scripts/ship.py` setzt im Direkt-Weg (`workflow_type: direct`, #781) vor dem Push selbst den Vermerk `Spec-Gate: skip Direkt-Weg #<N>` (ohne Issue: Workflow-Name) als leeren Commit `chore: Spec-Gate-Vermerk Direkt-Weg (#<N>)`, sofern `git log origin/<base>..HEAD` noch keinen `Spec-Gate: skip` enthält. Der ausgelieferte Workflow wird wie bei `workflow.py ship-status` bestimmt: aktiver Workflow, sonst der jüngste archivierte mit offener Auslieferung.
- Fail-open: ohne Hooks, State oder Base-Ref oder bei Git-Fehler nur ein Hinweis auf stderr, das Ausliefern läuft weiter; `--dry-run` zeigt den Commit nur an. Feature- und Fast-Track-Workflows bleiben unberührt, `ci_spec_gate.py` unverändert.
- Der Vermerk-Commit entsteht ohne den Index (`git commit-tree` + `git update-ref`): vorgemerkte Änderungen bleiben lokal und vorgemerkt. Ein Workflow zählt nur, wenn er eindeutig zum aktuellen Branch passt (`worktree-<name>`, Name oder Issue-Nummer), nie ein fremder aus einer anderen Sitzung; ohne eigene Commits gegenüber `origin/<base>` entsteht kein Vermerk.
- Tests: `tests/test_ship_direct_trailer_789.py`.

## [4.46.2] - 2026-12-08

### Fixed — Token-Bericht ordnet Phasen richtig zu (#792, Epic #734)

- Fix (#792): `token_report` ordnet Phasen aus dem `phase_log` der Workflow-Zustände zu (je Issue der Nachricht, inkl. `_archive`), statt nur aus dem wörtlichen Kommando `workflow.py phase …`. Bisher landeten `$WF phase`, `workflow.py start`, `auto-approve` und fortgesetzte Sitzungen nach Übergabe/`/clear` fälschlich in „vor-workflow“.
- Issues ohne Workflow-Zustand nutzen weiter die Kommandotext-Erkennung; ohne Phasenkommando heißt die Zeile jetzt „ohne Workflow“ statt „vor-workflow“. „vor-workflow“ bleibt nur für Nachrichten vor dem ersten Phaseneintrag eines Issues.
- `collect(..., workflow_dirs=None)` liefert ohne Workflow-Ordner exakt das bisherige Ergebnis; Je-Issue-, Modell-Tabelle, `--baseline` und Spalte „Weg“ unverändert. Neue Tests in `tests/test_token_report.py`.

## [4.46.1] - 2026-12-07

### Fixed — Abhaken in allen Auftragskopien beachtet Abschalter und Schreibfehler (#764)

- `_auftrag_mark_done_copies` schreibt mit `auftrag: enabled: false` keine Kopie mehr und meldet keinen Treffer (wie vor der Kopien-Erweiterung). Ein Treffer zählt erst nach erfolgreichem Schreiben oder wenn die Kopie die Nummer schon als `done` führt; scheitert das Schreiben, liefert `auftrag_mark_done` False statt True.
- Keine Sperre zwischen Lesen und Schreiben einer fremden Kopie: bewusst akzeptiert (Leitlinie #734), im Docstring vermerkt.
- Neue Tests in `tests/test_fix_756_kette.py` (Abschalter, scheiterndes Schreiben, Kopie schon `done`).

## [4.46.0] - 2026-12-07

### Added — Weg „Direkt“ für kleine Aufgaben (#781, Epic #734)

- Neuer Workflow-Typ `direct`: `workflow.py start <name> --type direct --issue <N> --score <S>` startet in `phase6_implement` mit `red_test_done: true` (Startausgabe `[DIREKT → phase6_implement]`). Ohne Spec, Briefing, Freigabe, RED-Artefakt, Adversary und Übergaben; `next_step` nennt in Phase 6 den Direkt-Schritt (Änderung, `qa_gate.py --run`, `workflow.py phase phase8_complete`), der Plan zeigt nur Implement und Fertig.
- `_validate_transition` für `direct`: nur `phase6_implement` und `phase8_complete`; andere Ziele verweisen auf `workflow.py upgrade`. Phase 8 prüft die Grenze `DIRECT_MAX_LOC = 30` Zeilen App-Code (Testzeilen zählen nicht, Markdown zählt nicht zur Grenze, neue noch nicht vorgemerkte Dateien zählen mit; Werkzeugdateien (.claude/, docs/artifacts/) und schon vor dem Start vorhandene ungetrackte Dateien zählen nicht, nicht messbare Basis blockt nicht), danach Testlauf-Stempel, Nachweis und Post-Merge wie im Fast Track. Endzustand und herdr-Leiste zeigen in Phase 6 „läuft“ statt einer PO-Aufgabe.
- Neuer Befehl `workflow.py upgrade`: stuft einen Direkt-Workflow vor Phase 8 ohne Arbeitsverlust auf Fast Track hoch (`feature-fast`, `upgraded_from: direct`, `phase3_spec`; `base_commit`, Arbeitsbaum und Issue bleiben). Ausgabe `UPGRADED=feature-fast`, `NEXT=/30-write-spec`; für andere Typen Exit 1. `set-field workflow_type direct` bleibt abgelehnt.
- `bash_gate.py`: Testlauf-Stempel ab Phase 8, Merge-Riegel #444 und Adversary-Verdikt vor Commit behandeln `direct` wie `feature-fast`; Rebase-Gate, Secrets Guard und Stop-Lock gelten unverändert.
- `scripts/token_report.py`: Spalte „Weg“ (Direkt, Fast, Direkt→Fast, Voll, sonst „–“) in der Issue-Tabelle, gelesen aus Workflow-Zuständen inkl. `_archive` (`--workflows DIR`, Standard `.claude/workflows`, aus einem Worktree der des Hauptrepos, sonst Hinweis auf stderr).
- `/00-intake`: Kriterien für „Direkt“ (alle Risikofragen Nein, höchstens eine Code-Datei oder nur Doku/Konfiguration, etwa 30 Zeilen, nichts in `core/hooks/`), Vorschlagszeile, dritter Start-Block, Leitplanken-Satz; Score-Tabelle in die Hintergrund-Doku verschoben (Byte-Budget #740).
- Kein Breaking Change: bestehende Workflows und Typen bleiben gültig. Tests: `tests/test_direct_track_781.py`, `tests/test_intake_two_tracks_254.py`.

## [4.45.1] - 2026-12-07

### Fixed — `qa_gate.py --run` unter macOS (#768)

- `_leader_exited` nutzt ohne `os.waitid` (Python < 3.13 unter macOS) `select.kqueue` (`KQ_FILTER_PROC`/`KQ_NOTE_EXIT`) und wartet wie bisher ohne den Testprozess abzuholen; bewusst kein `waitpid(WNOHANG)`, das die Gruppen-ID freigäbe (#404 F002) und über ECHILD einen roten Lauf als Exit 0 meldete. Fehlt beides, bricht `--run` mit klarer Meldung ab. Linux und Python ≥ 3.13 unverändert.
- Auf dem iMac mit Python 3.12 nachgestellt (25 Tests rot) und nach dem Fix grün; neuer Test `tests/test_qa_gate_ohne_waitid_768.py` prüft den Rückfall auch unter Linux (ohne `os.waitid`, Ersatz-kqueue).
- `tests/test_bash_gate_erkennung_299.py`: Kontroll-Rebase mit `-c rebase.autoStash=false`, damit eine globale `rebase.autoStash=true` den Test nicht kippt.

## [4.45.0] - 2026-12-07

### Added — Intake setzt das Modell sofort (#782)

- Neuer Befehl `workflow.py model-switch [--start]`: vergleicht das für den nächsten Schritt gewählte Modell (`_session_model`, Ausgabe `TARGET=`) mit dem Modell der laufenden Sitzung (`message.model` der jüngsten Assistenten-Zeile im eigenen Transcript, `CURRENT=`, Vergleich über die Familie). `SWITCH=no` bei fehlendem Ziel, unbekanntem Modell oder gleicher Familie; `SWITCH=hint` mit `HINT=` bei Abweichung ohne herdr-Weg; `SWITCH=yes` startet mit `--start` über `_handoff_same_start` eine frische Sitzung mit `--model <ziel>` (Zeilen `STARTED=`, `REASON=`/`FOOTER=` wie `handoff --same --start`). Wirft nie, Exit 0.
- `/00-intake` Step 3 ruft `model-switch --start` direkt nach `workflow.py start` auf; bei `STARTED=yes` endet der Turn mit der `FOOTER=`-Zeile.
- Fable-Sperre in `_session_model`: ein Wert mit `fable` wird nie gewählt (`deep` → `default`, `default` → ohne `--model`); gilt für alle Übergaben.
- `config.yaml` des Framework-Repos: `autonomy.session_model` eingeschaltet (`default: sonnet`, `deep: opus`).
- `bash_gate.py` behandelt `model-switch … --start` wie `handoff … --start` (kein Start aus Teilagenten, Halt nach erfolgter Übergabe); `session_singleton_guard.py` erlaubt `model-switch` im Haupt-Ordner wie `handoff`.
- Doku: `docs/modell-je-sitzung.md` (Abschnitte „Sofort beim Intake“ und „Fable-Sperre“). Tests: `tests/test_feat_782_intake_modell.py`.

## [4.44.1] - 2026-12-07

### Fixed — Übergabe an frische Sitzung: Vorgängerin hält an, kein Doppelstart (#774)

- `workflow.py chain` gibt die Entscheidung `CHAIN=` jetzt als erste Zeile aus; Messzeilen folgen, `PROMPT_BEGIN…PROMPT_END` bleibt am Ende. `… | head -N` schneidet die Entscheidung nicht mehr ab. Befehlstexte 10–50 nennen die erste Zeile.
- Hat die eigene Herdr-Pane schon übergeben (`handed_over_panes`), sperren `skill_gate.py` die Phasen-Skills (00/01/10–70) und `bash_gate.py` `workflow.py chain`, `handoff … --start` und `phase` mit „Übergabe ist erfolgt … ⏳“. Lesende Befehle bleiben frei; ohne herdr oder bei kaputtem State keine Wirkung (fail-open). Neue Hilfsfunktion `workflow.own_pane_handed_over()`.
- Der Vermerk `handoff_same` trägt die gestartete Pane als `to`; mit `to` startet nur noch diese Nachfolgerin neu, jede andere Pane bekommt `STARTED=already`. Altvermerke ohne `to` verhalten sich wie bisher.
- Tests: `tests/test_fix_774_handoff_doppelstart.py`, `tests/test_chain_740.py`.

## [4.44.0] - 2026-12-06

### Added — Übergabe über Rechner: Vorgängerin schließt sich selbst (#766)

- Startet `workflow.py handoff --start` die Folgesitzung per `herdr --machine` auf einem anderen Rechner (#585), startet die Vorgängerin danach auf ihrem eigenen Rechner den abgelösten Runner `herdr_bridge.py handoff-cleanup-self --machine <m> --successor <neu>`; Ausgabe `CLEANUP=self|no` direkt nach `STARTED=yes`. Lokaler Weg, `--same` und andere Wege unverändert (keine `CLEANUP=`-Zeile).
- Der Runner wartet wie `handoff-cleanup` auf idle/done und Marke ⏳ (bzw. ✅ mit Vermerk), bestätigt die Nachfolgerin per `--machine <m> pane get <neu>` und schließt dann den eigenen Arbeitsbereich (sonst Tab, sonst eigene Plan-Panes und die eigene Pane einzeln), nie fremde Panes. Die eigene Auftragsdatei wird nur mit gültigem Vermerk `handoff` und nach erfolgreichem `workspace close` entfernt. Immer Exit 0, stumm, Sperre je Pane.
- `start_session_remote(..., info=)` liefert bei Erfolg `pane`/`workspace` der neuen Sitzung.

### Fixed — Startauftrag quotiert alle Argumente außer dem Hook-Pfad (#585 F001)

- `_handoff_queue_add`: nur der Hook-Pfad bleibt bei `~/` unquotiert; Notiz und Spur werden immer quotiert.
- Tests: `tests/test_handoff_self_766.py`, `tests/test_handoff_ort_585.py`.

## [4.43.2] - 2026-12-06

### Fixed — Token-Report: Messlücken und Härtungen (#745, Folge aus #738, Epic #734)

- `scripts/token_report.py`: Basiswert und Nachmessung gelten nur für Sitzungen dieses Rechners; der Basiswert-Abschnitt sagt das in einer Hinweiszeile („Cloud-Sitzungen fehlen“), der Docstring ebenso.
- Kommandoteile mit fremdem Repo (`--repo X`, `--repo=X`, `-R X`) liefern weder Issue-Marke noch Rückfall-Treffer über `gh issue view`.
- Die Marken `start|switch <wort>-N` und `find N` greifen nur noch direkt nach `workflow.py` oder `$WF`/`${WF}`; `systemctl start nginx-2-foo` oder `find 3` ergeben keine Marke mehr. `--issue N` bei `start|claim` unverändert.
- `--baseline` mit Ziffern außerhalb ASCII (z. B. `²`) endet mit Exit 2 und Meldung statt Traceback.
- `collect_issues` zählt je Issue die per Rückfall zugeordneten Neu-Tokens (Feld `fallback`); „Je Issue“ nennt den Anteil als Zeile „Davon per Rückfall (gh issue view) zugeordnet: X %“, auch mit `--md`.
- Tests: `tests/test_token_report.py` (#745-Block).

## [4.43.1] - 2026-12-06

### Fixed — Keine „❗ Du: /NN-…“-Zeile im Automatik-Modus (#773)

- `end_state` reicht `auto_mode` an `_end_state_open` weiter: Im Autonomie-Modus `auto` zeigen Plan-Fenster, Schlusszeile (`workflow.py endstate`) und Seitenleiste für offene Phasen mit Slash-Schritt „⏳ Läuft noch: Claude führt /NN-… selbst aus“ statt „❗ Du: /NN-…“. Freigabe (`approved`) und `/00-intake` bleiben ❗; Modus manual unverändert.
- Tests: `tests/test_du_zeile_773.py`.

## [4.43.0] - 2026-12-06

### Added — Plan-Fenster-Übersicht für steuernde Sitzungen (#765)

- Eine Sitzung ohne aktiven Workflow, aber mit eigenem Auftrag (mindestens ein offenes Issue) bekommt ein Plan-Fenster mit der Übersicht: je Aufgabe Rechner, Zustand (arbeitet / wartet auf dich / ruht) und Phase, offene Aufgaben ohne Sitzung rot, erledigte Aufgaben und nicht erreichbare Rechner. Die Aufgaben ergeben sich allein aus Auftrag und laufenden herdr-Sitzungen des Projekts.
- Neues Hilfsmodul `core/hooks/lage_uebersicht.py` (kein Hook): `render_uebersicht` (rein) und `uebersicht_text` (nur lesend, wirft nie). Abfrage: `herdr agent list` lokal und `herdr --machine <M> agent list` je Rechner aus der neuen Einstellung `herdr.plan_pane.machines` (Repo: `[iMac]`); Titel und Registrierungen per `gh` fail-open.
- `herdr_bridge.py plan-pane` öffnet bzw. behält dafür ein Fenster mit Token `workflow=Übersicht` (auch nach Neustart, kein Duplikat); ohne Auftrag unverändert. `workflow.py plan --watch` zeigt dann die Übersicht statt „Kein aktiver Workflow“. `workflow.py queue add` stößt das Fenster an (ohne herdr wirkungslos).
- Tests: `tests/test_plan_uebersicht_765.py`.

## [4.42.2] - 2026-12-06

### Changed — Übergabe fragt in diesem Repo nach dem Ort der Folgesitzung (#770, Folge aus #585)

- `config.yaml`: `autonomy.handoff_ort` eingeschaltet (Starter `sitzung-starten.sh`, Projekt `agent-os-openspec`, Maschine iMac). Auf dem Server entscheidet der Starter zwischen iMac und Server, auf dem iMac und in der Cloud bleibt es beim lokalen Start. Test `tests/test_handoff_ort_770.py`; die Config-Vergleichstests (#739, #742) nehmen den Block als gewollte Änderung aus.

## [4.42.1] - 2026-12-06

### Fixed — Phasen-Übergabe als eigener Arbeitsbereich, kein doppelter Start (#763, Epic #734)

- `workflow.py handoff --same --start` (auch über `chain`) startet die frische Sitzung als eigenen Eintrag in der herdr-Seitenleiste (`workspace create`, Titel `#N Titel`) statt als Tab im Arbeitsbereich der Vorgängerin; Rückfall Tab, dann Split. Das Aufräumen schließt den alten Arbeitsbereich samt Plan-Fenster, sodass je Aufgabe genau ein Eintrag bleibt.
- Doppelstart-Schutz für Teilagenten kommt bereits aus 4.41.1; #763 ergänzt dazu nur Tests.
- Tests: `tests/test_fix_763_uebergabe_arbeitsbereich.py`; AC-6 in `tests/test_handoff_workspace_743.py` umgestellt.

## [4.42.0] - 2026-12-06

### Added — Folgesitzung auf dem iMac (#585)

- `handoff --start` (nächstes Auftrags-Issue, Weg herdr) fragt bei gesetzter Einstellung `autonomy.handoff_ort: {starter, projekt, maschine}` den Starter (`--ort <projekt>`, Zeitlimit 20 s). Bei `ZIEL=iMac` startet `herdr_bridge.start_session_remote` die Sitzung per `herdr --machine iMac` als eigener Arbeitsbereich (`taskpolicy -b claude <Auftrag>`, Nachprüfung `pane get`); jeder Fehler oder anderes Ziel → bisheriger lokaler Start. Ohne Einstellung, auf macOS und bei `handoff --same` unverändert.
- Startauftrag für den anderen Rechner: repo-relativer Hook-Pfad (sonst `~/…`), kein absoluter Pfad und kein Schließ-Befehl des Quell-Rechners (Schließen über Rechner hinweg: #766). `queue add` lässt `~/` unquotiert.
- Test `test_run_herdr_generic_detached_no_shell` geteilt: die `/proc`-Prüfung läuft nur, wo es `/proc` gibt (auf macOS übersprungen).

## [4.41.1] - 2026-12-06

### Fixed — Auftragskette reißt nicht mehr ab (#756, Epic #734)
- Übergabe nur aus der Hauptsitzung: `bash_gate.py` sperrt `workflow.py handoff … --start` und `workflow.py chain`, wenn die Hook-Eingabe ein nicht leeres `agent_id` trägt (Teilagent). Klartext: „Übergabe nur aus der Hauptsitzung; Teilagenten starten keine Sitzungen.“ Gilt auch ohne Workflow und bei abgeschaltetem Framework; der Override öffnet die Sperre nicht. Hauptsitzungen (ohne `agent_id`, auch `claude --agent …`) und harmlose Aufrufe (`handoff` ohne `--start`, `status`, `context`) bleiben unverändert.
- `herdr_bridge.py handoff-cleanup` prüft unmittelbar vor dem Schließen, ob die Nachfolgerin noch existiert; fehlt sie, schließt der Läufer nichts und vermerkt `handoff-cleanup: Nachfolgerin <pane> existiert nicht mehr, nichts geschlossen` im Log. So wird die echte Hauptsitzung nicht mehr geschlossen.
- Abhaken im Auftrag gilt in allen Kopien: `auftrag_mark_done` setzt die Nummer zusätzlich in allen weiteren Auftragskopien (`.claude/auftrag/*.json`, `.claude/auftrag.json`) auf `done`; dort ändert sich nur das Statusfeld. Symlinks, kaputte und fremdformatige Dateien bleiben unberührt. `queue done` wirkt damit auch aus einer Sitzung ohne eigene Kopie.
- Tests: `tests/test_fix_756_kette.py`.

## [4.41.0] - 2026-12-06

### Added — Sperren-Messung (#741, Epic #734)

- Sperren aus einem Worktree landen auch im Protokoll des Haupt-Ordners (fremde Projekte ausgenommen, #295).
- `agent_spawn_gate` protokolliert seine Sperren mit Namen der Prüfung.
- `session_singleton_guard` erlaubt im Haupt-Ordner die lesenden/verwaltenden `workflow.py`-Unterbefehle (queue, claim, status, context, resume, waiting, handoff, endstate, chain, start).
- `scripts/gate_audit.py` führt Haupt- und Worktree-Protokoll zusammen (ohne Doppelte) und gibt die Tabelle „Rückbau-Kandidaten“ aus.

## [4.40.0] - 2026-12-06

### Added — Modellwahl je Sitzung beim Start der Übergabe (#759, Epic #734)
- `handoff --start` und `handoff --same --start` starten die Folgesitzung mit `claude --model <name>`, wenn in `config.yaml` `autonomy.session_model: {default, deep}` gesetzt ist: `deep` nur bei Intake-Stufe 4-6 für `/20-analyse` und `/30-write-spec`, sonst `default`. Ohne Eintrag, mit `false` oder kaputter Config unverändert.
- `herdr_bridge.start_session(..., model=None)`: Modellname wird geprüft (`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`) und per `shlex.quote` eingesetzt; ungültige Werte führen zum Start ohne `--model` (Log-Zeile), nie zum Abbruch.
- `scripts/token_report.py`: neuer Block „Modell“ (Tokens je `message.model`, fehlend als „unbekannt“).
- Doku `docs/modell-je-sitzung.md`, auskommentierter Beispielblock in `config.yaml`. Cloud-Sitzungen folgen der Zuordnung nicht.
- Tests: `tests/test_session_model_759.py`.

## [4.39.0] - 2026-12-06

### Changed — Fast Track als Standard, schlanke Validierung (#742, Epic #734)
- **Einstufung in `/00-intake`:** Fast Track ist Standard. Den Track entscheiden drei Risikofragen statt der Punktsumme: Datenverlust (dauerhafte Daten gelöscht, überschrieben, migriert), Sicherheit (Anmeldung, Rechte, Secrets, Schutz-Gates, Netz-Freigaben), Kundenwirkung (direkt sichtbares Verhalten, Bruch einer veröffentlichten Schnittstelle). Alle Nein → Fast Track, unabhängig von der Größe; ein Ja → voller Prozess; im Zweifel Ja. Die Intake-Bewertung nennt je Risikofrage eine Zeile Ja/Nein mit Begründung. Die Punkte (0–6) bleiben für `--score` (Zeitschätzung, Modellwahl, Tiefe im vollen Prozess: ≤3 Kontext und Analyse in einem Durchgang, 4–6 getrennt). Die Einstufung ist eine Anweisung, kein Hook erzwingt sie.
- **Validierung in `/60-validate` Step 1:** Der Hauptkontext führt den Testlauf `qa_gate.py --run` (Tests und Regression) selbst aus, dazu genau ein Haiku-Prüfer `SPEC UND SCOPE CHECK` im Vordergrund, statt vier Agenten (TEST CHECK, SPEC COMPLIANCE, REGRESSION CHECK, SCOPE CHECK). Die vier stehen nur noch in `docs/befehle/60-validate.md`, Abschnitt „Step 1: Voller Umfang (`VALIDATE_AGENTS=full`)“.
- **Neu: `workflow.py process-mode`** — Auskunft ohne Gate, Exit immer 0, genau zwei Zeilen `INTAKE_RULE=risk|score` und `VALIDATE_AGENTS=slim|full` aus `intake.track_rule` bzw. `validate.agents` der wirksamen Config; nur die exakten Werte `score` bzw. `full` schalten um, alles andere ergibt den Standard.
- **Migration für Konsumenten:** Wer das alte Verhalten behalten will, setzt in der Projekt-Config `intake: {track_rule: score}` (Fast Track nur bei Summe 0) und/oder `validate: {agents: full}` (vier Prüf-Agenten). Ohne Einstellung gilt ab 4.39.0 die neue Regel. Die Einstellung wirkt nur in der wirksamen Plugin-Config des Projekts (`openspec.yaml` bzw. eine als Plugin-Config erkannte `config.yaml`); eine nicht lesbare Config oder ein anderer Wert ergibt stillschweigend den neuen Standard, Kontrolle per `workflow.py process-mode`.
- Für das Byte-Budget in `/00-intake` gestrafft: Duplikatsuche bei Bugs nur noch per Stichwort (ohne eigene Label-Abfrage), Hinweis „Scope unklar: kurz suchen“ entfallen.
- Doku: `docs/befehle/00-intake.md`, `docs/befehle/60-validate.md`, `docs/WORKFLOW_GUIDE.md`, `docs/architektur.md`, `templates/agent_orchestration.md`.
- Tests: neu `tests/test_fast_track_standard_742.py`; angepasst `tests/test_autonomy_kette_472.py` (Ankersatz „Fast Track ist Standard“), `tests/test_foreground_checkers_83.py` (ein Prüf-Agent), `tests/test_commands_slim_740.py` (Versionsprüfung ≥ 4.38.0 statt gleich).

## [4.38.0] - 2026-12-06

### Changed — Befehlstexte und Hook-Einblendungen je Prompt gekürzt (#740, Epic #734)
- **Befehlstexte:** die 15 Befehle in `core/commands/` (und damit `skills/*/SKILL.md`) zusammen von 83 066 auf 47 322 Bytes (−43 %), keiner über 8 000 Bytes; jeder hält sein Budget aus der Spec (60-validate 16 299 → 7 885, 50-implement 15 179 → 7 666, 30-write-spec 8 594 → 4 862, 00-intake 7 907 → 5 195, 20-analyse 6 426 → 2 981, 40-tdd-red 5 512 → 2 233, 10-context 4 989 → 2 043, 80-workflow 4 754 → 3 753, 70-deploy 3 782 → 3 172). Die Linie „Checkpoint-Gerüst bytegleich“ aus #674/#677/#678 ist damit aufgehoben.
- **Entfallen ersatzlos** in 10/20/30/40/50: Checkpoint-Gerüst (Anweisung, Positiv-/Negativ-Block, „/clear ist jetzt gefahrlos“); den Stand trägt die Übergabe-Datei aus #739. Die fachliche Zusammenfassung an den PO bleibt.
- **Phasenende als Code:** statt je eines Absatzes zu Autonomie, Kontext-Schwelle (`CONTEXT_STOP`) und frischer Sitzung (`CONTEXT_HANDOFF`) ruft jeder Phasen-Befehl `workflow.py chain <nächster-skill>` auf und folgt `CHAIN=call|stop|handoff|wait`. Die Unterkommandos `autonomy`, `context` und `handoff` bleiben unverändert (keine Breaking Change). 30/40/50 rufen den Folge-Skill wie bisher in jedem Autonomie-Modus selbst auf (`call` oder `wait`), 10/20 nur im Auto-Modus.
- **Auslagerung wörtlich** nach `docs/befehle/<name>.md`: 60 (Default-Branch, `AUTO_SHIP=off`, Bump-Regel, Endzustand-Details), 50 (Step 6, 8a–8d samt Infra-Codeblock), 30/00/40 (Sonderfälle, Common Mistakes). Verhaltenssteuernde Regeln (Gates, Auslieferung, Aufträge, Orchestrator-Prinzip, Adversary-Limit, Freigabe nur als Textzeile) stehen weiter im Befehl.
- **Einblendung je Prompt:** vorher rund 795 Zeichen bei jedem Prompt; jetzt erster Prompt je Sitzung, Workflow, Phase und nächstem Schritt höchstens 800, jeder Folge-Prompt höchstens 200 Zeichen (nur Kopfzeile, plus Auftragssatz). Neues Mess-Skript `scripts/hook_report.py` (Tabelle und `--json`).
- **Gegenprüfung alt/neu:** `tests/test_ablauf_paritaet_740.py` vergleicht je Befehl die Ablaufschritte (`workflow.py`-Unterkommandos, Agenten, Skill- und Skript-Aufrufe) mit der Baseline `tests/fixtures/ablauf_740.json` vom Stand 4.37.0; einzige begründete Ausnahme: `autonomy`/`context`/`handoff` am Phasenende → `chain`.
- Tests: neu `tests/test_commands_slim_740.py`, `tests/test_ablauf_paritaet_740.py`, `tests/test_chain_740.py`, `tests/test_hook_budget_740.py`, Helfer `tests/_befehl_doku.py` (Befehl + Hintergrund-Doku); Größenwächter `tests/test_commands_slim_674/677/678.py` auf die neuen Grenzen; Wortlaut-Tests nach der Regel der Spec angepasst (Befehl + Doku: `test_auto_ship_525`, `test_ship_default_branch_528`, `test_default_branch_fallback_530`, `test_autonomy_kette_472`; Gerüst entfallen, jetzt `chain`: `test_clear_checkpoint_blocks`, `test_kette_auto_clear_489`, `test_auto_chain_flat_662`, `test_context_stop_658`, `test_kontext_haushalt`, `test_feat_696_handoff_same`, `test_skills_sync`, `test_skill_stop_instruction`, `test_wakeup_blocks` ohne `skip`).

## [4.37.0] - 2026-12-06

### Added — Übergabe-Datei je Phase und frische Sitzung an jeder Phasengrenze (#739, Epic #734)
- Neues Modul `core/hooks/handoff_file.py`: Bei jedem Phasenwechsel (Kommando, Freigabe-Stichwort über den `phase_listener`, `phase-skip`, `auto-approve`) und jeder State-Speicherung schreibt `workflow.py` die Übergabe-Datei `<Haupt-Repo>/.claude/workflows/_handoff/<workflow>.md` mit Ziel, Stand (Phase, Freigabe, Verdict), Entscheidungen, offenen Punkten, nächstem Schritt und Dateien (repo-relativ). Höchstens 60 Zeilen und 4000 Bytes, die ältesten Notizen fallen zuerst weg. Nur bei geändertem Inhalt, atomar; ein Schreibfehler lässt den Phasenwechsel nie scheitern (Warnung auf stderr). `complete` entfernt die Datei. Unversioniert und nur über `workflow.py` beschreibbar.
- `workflow.py note "<Text>" [--offen] [--datei pfad:von-bis]` hält Entscheidungen, offene Punkte und Dateistellen fest; `workflow.py resume <N|name>` ersetzt den Wiedereinstieg aus `find`, `switch` und `status` und gibt dazu die Übergabe-Datei aus. `workflow.py phase` meldet `HANDOFF_FILE=<pfad>`.
- Der SessionStart-Kontext enthält bei aktivem Workflow den (gekürzten) Inhalt der Übergabe-Datei, auch nach `/clear` und `compact`. Die Befehlstexte 10–99 nutzen `workflow.py resume` (kürzer, Byte-Budget eingehalten).
- `workflow.py context` meldet im Auto-Modus in herdr `CONTEXT_HANDOFF=on` an jeder Phasengrenze, sobald der Verlauf seit Sitzungsstart um `autonomy.handoff_min_growth_tokens` (Default 20000) gewachsen ist; `autonomy.handoff_each_phase: false` stellt das Schwellen-Verhalten wieder her. Ohne eigene Messung, ohne herdr und in der Cloud unverändert; im Modus manual nennt der Kontext-Hinweis die Übergabe-Datei. #188 geht hierin auf.
- Startaufträge: `--same` verweist auf `workflow.py resume <workflow>`, der Cloud-Startauftrag nennt Ziel, Phase und nächsten Schritt selbst.

### Fixed — Übergabe an frische Sitzungen (#701, #706, #716, #719)
- #701: Der Hook-Pfad im Startauftrag von `handoff --same` ist relativ zur Worktree-Wurzel (im Plugin-Betrieb absolut), nicht mehr relativ zum Haupt-Repo.
- #706 (Fehler 2): Der Vermerk `handoff_same` trägt die Pane der Absenderin; `STARTED=already` nur aus derselben Pane oder bei Vermerk ohne Pane (Altstand), ohne herdr-Abfrage.
- #719: `STARTED=yes` erst, wenn die neue Pane nach dem Start per `pane get` auffindbar ist, sonst `STARTED=no` mit `REASON=` und ohne Vermerk. Beide Startaufträge sagen, dass die Nachfolgerin die Vorgängerin schließt, mit Rückfallbefehl `herdr_bridge.py handoff-cleanup <pane>`.
- #716: `handoff-cleanup` schließt die Vorgängerin auch bei letzter Marke ✅, wenn ein Übergabe-Vermerk ihre Pane belegt (`handoff_same.pane`, dauerhaftes Feld `handed_over_panes`, Auftrags-Vermerk `handoff.pane`); nie bei ❗ oder ‼️. `workflow.py handoff --start` und `handoff --same --start` geben bei `STARTED=yes` die Endzeile als `FOOTER=⏳ …` aus.
- Tests: `tests/test_feat_739_uebergabe_datei.py`; angepasst: `tests/test_context_stop_658.py`, `tests/test_feat_696_handoff_same.py`, `tests/test_skills_sync.py`, `tests/test_guard_quote_vs_write_276.py`.

## [4.36.0] - 2026-12-05

### Added — Plugin-Aktualisierung aller Sitzungen (#746)
- Neues eigenständiges Modul `core/hooks/plugin_refresh.py` (nur Standardbibliothek, Exit immer 0) mit den Unterbefehlen `update`, `reload`, `run [--local-only]` und `hook`.
- `update`: `claude plugin marketplace update <marketplace>`, danach `claude plugin update agent-os-openspec@<marketplace> --scope <s> --json` genau einmal je Projekt-Wurzel und Scope (Worktree-Pfade zählen zur Wurzel) und einmal für `user`. Einträge, deren Projektordner nicht mehr existiert, werden aus `installed_plugins.json` entfernt: nur wenn die Datei seit dem ersten Lesen unverändert ist, mit Sicherungskopie (`installed_plugins.json.bak-…`), atomar ersetzt; Schalter `prune_stale`. Zielversion und Ankunftszeit stehen in `~/.claude/openspec/plugin_refresh.json`.
- `reload`: schickt in jede herdr-Sitzung, deren Prozess vor Ankunft der neuen Version (+ 60 s) startete, genau einmal je (Pane, Prozess, Version) `/reload-plugins --force`. Nur bei Status idle/done und positiv erkannter leerer Eingabebox (nur gedimmter Vorschlagstext erlaubt), beides direkt vor dem Senden erneut geprüft; nie in die eigene Pane; Erfolg nur bei „Reloaded“. Offene Sitzungen werden bis `retry_minutes` (Default 30) jede Minute erneut versucht. Bewusste, eng begrenzte Ausnahme von „herdr tippt nie“ (#662/#663), dokumentiert samt Restrisiko in `docs/architektur.md`.
- `run`: `update` + `reload`, danach je aktiviertem Rechner aus `herdr machine list --json` das Modul per ssh nach `~/.claude/openspec/plugin_refresh.py` kopieren und dort `run --local-only` losgelöst starten. Binärsuche zusätzlich in `~/.local/bin`, `/opt/homebrew/bin`, `/usr/local/bin`.
- Auslöser: `scripts/ship.py` startet nach erfolgreichem Merge im Plugin-Repo `plugin_refresh.py run` losgelöst (neue Funktion `start_plugin_refresh`). Hooks in `hooks/hooks.json`: SessionStart (höchstens alle `check_interval_minutes`, Default 60), Stop (bei offenen Sitzungen, letzter Lauf älter als 120 s), UserPromptSubmit (einmaliger Hinweis je Sitzung und Version außerhalb von herdr, wenn eine neuere Version installiert ist).
- Config-Abschnitt `plugin_refresh` (`enabled`, `prune_stale`, `check_interval_minutes`, `retry_minutes`, Default an) in `config.yaml` und `PLUGIN_CONFIG_KEYS`; Abschalten auch mit `OPENSPEC_PLUGIN_REFRESH=0`. Ohne `claude`- bzw. `herdr`-Programm geschieht still nichts.
- Tests: `tests/test_plugin_refresh_746.py` (AC-1 bis AC-25) mit Fake-`claude`, Fake-`herdr`, Fake-`ps`, Fake-`ssh`; `tests/test_handoff_workspace_743.py` nagelt die Version nicht mehr auf 4.35.0 fest.

## [4.35.0] - 2026-12-05

### Changed — Nächstes Auftrags-Issue als eigener Eintrag in der herdr-Seitenleiste (#743)
- `workflow.py handoff --start` startet die frische Sitzung für das nächste Issue eines Auftrags nicht mehr als Tab im Arbeitsbereich der Vorgängerin, sondern als eigenen Eintrag in der Seitenleiste (eigener herdr-Arbeitsbereich „#M Titel“, ohne Fokuswechsel). Geht das nicht (etwa ältere herdr-Version), Rückfall Tab, dann Split, je mit Log-Zeile. Ein angelegter, aber unbrauchbarer Arbeitsbereich wird wieder geschlossen; scheitert der Start darin, ebenfalls (`STARTED=no`). Der eigene Arbeitsbereich und das eigene Pane sind nie Ziel.
- Aufräumen der Vorgängerin (`handoff-cleanup`): Liegt sie in einem anderen Arbeitsbereich, in dem nur sie und ihre Plan-Fenster laufen, wird dieser ganz geschlossen und ihre Auftragsdatei mit Übergabe-Vermerk entfernt. Laufen dort weitere Sitzungen oder Shells, bleiben sie stehen; geschlossen werden nur die Vorgängerin und ihre Plan-Fenster. Im selben Arbeitsbereich wie bisher.
- Das Aufräumen gibt nicht mehr beim ersten „arbeitet wieder“ auf, sondern prüft bis zur Frist erneut nach (#706 Fehler 1). Damit bleibt auch bei `handoff --same` kein Tab stehen; dort bleibt es derselbe Eintrag in der Seitenleiste.
- Ohne herdr, in der Cloud und beim Weg `inline` ändert sich nichts.
- Texte: `/60-validate`, `/80-workflow`, `docs/befehle/80-workflow.md`.
- Tests: `tests/test_handoff_workspace_743.py`; `tests/test_handoff_tab_694.py` und `tests/test_handoff_667.py` erwarten den Arbeitsbereich als Erstweg, Tab und Split als Rückfall.

## [4.34.0] - 2026-12-05

### Added — Token je Issue im Messwerkzeug (#738)
- `scripts/token_report.py`: neue Funktion `collect_issues()` ordnet jede Nachricht einem Issue zu. Marken aus den Bash-Aufrufen der Hauptsitzung: `start`/`claim` mit `--issue N` (auch `--issue=N`, `--issue #N`, Liste `N,M` → erstes), `start`/`switch <wort>-N-…`, `find N` (ohne wörtliches `workflow.py`, real oft `$WF start …`), dazu Zweigwechsel auf `<wort>-N-…` oder `…issue-N` (Zweige `release…`/`v<Ziffer>…` nicht). Jede Nachricht (Subagenten über die Elternsitzung) gehört zur letzten Marke davor, Nachrichten vor der ersten Marke zum ersten Issue. Sitzungen ganz ohne Marke: meistgelesenes `gh issue view N` (Gleichstand: zuerst gelesen), sonst `nicht zuordenbar`. Marken gelten unabhängig von `--branch`/`--since`/`--until`.
- Bericht: neuer Abschnitt „Je Issue“ (auch mit `--md`) mit Neu-Tokens, Cache-Lesen, Output, Sitzungen und Anteil; absteigend nach Neu-Tokens, `nicht zuordenbar` als eigene Zeile mit Prozentanteil.
- Option `--baseline N,N,…`: Anzahl der Issues mit Messdaten, Median und Maximum (mit Issue-Nummer) der Neu-Tokens; Issues ohne Messdaten werden genannt und nicht als 0 gerechnet; ungültige Liste → Exit 2.
- `collect()` und seine Rückgabeform bleiben unverändert; weiter nur Standardbibliothek, kein Netz, kein Hook.
- Tests: `tests/test_token_report.py` (AC-1 bis AC-16).

## [4.33.1] - 2026-12-05

### Fixed — Schlüssel-Prüfung erkennt Anthropic- und AWS-Schlüssel (#712)
- `bash_gate.py` (Schritt 4b): zwei neue eingebaute Muster in `HARDCODED_CREDENTIAL_PATTERNS`: Anthropic-Schlüssel (`sk-ant-` mit Bindestrichen und Unterstrichen, vorher vom `sk-`-Muster nicht erfasst) und AWS-Zugangsschlüssel (`AKIA` + 16 Großbuchstaben/Ziffern, streng groß geschrieben und mit Wortgrenzen). Platzhalter und Variablen (`$ANTHROPIC_API_KEY`, `sk-ant-...`, `AKIA` allein) lösen nichts aus.
- Leere oder fehlende `credentials_guard.patterns` nutzt jetzt wie in `config.yaml` dokumentiert die eingebauten Muster; vorher war die Prüfung mit `patterns: []` (so mitgeliefert) vollständig abgeschaltet. Projekte mit `patterns: []` bekommen die Prüfung damit wieder; eine nicht leere eigene Liste ersetzt die eingebauten Muster wie bisher.
- Tests: `tests/test_bash_gate_credential_muster_712.py`.

### Changed — Leitlinie „Flow vor Abwehr“ (#734)
- `CLAUDE.md` und `docs/arbeitsweise.md`: Das Framework richtet sich auf Kontext-Fluss, `/clear` an Phasengrenzen und Token-Haushalt aus statt auf Abwehr jedes Umgehungsversuchs; neue Härtung gegen absichtliches Umgehen wird nicht mehr gebaut. Nur Projekt-Regeln, kein Einfluss auf das Plugin-Verhalten.

## [4.33.0] - 2026-12-05

### Added — CI-Nachweis ohne override (#444)
- Commit-Gate (`bash_gate.py` 5c): In `phase6_implement` und `phase6b_adversary` (nicht feature-fast) ist ein Commit ohne Adversary-Verdict erlaubt, wenn der Zweig im Worktree-Wurzelverzeichnis (`measure_root`, nicht `os.getcwd()`) ein Ticket-Zweig ist: weder `main`/`master` noch der Default-Branch aus `refs/remotes/origin/HEAD`. Detached HEAD und fehlendes `origin/HEAD` blocken (fail-closed). BROKEN, AMBIGUOUS ohne Override und `phase7_validate` blocken wie bisher; der Testlauf-Stempel (#404) gilt unverändert. Hinweiszeile auf stderr.
- Merge-Riegel (`bash_gate.py` 4d): `gh pr merge` und `ship.py … --merge` blocken bei aktivem Workflow (nicht feature-fast) in Phase 6/6b/7 ohne VERIFIED; AMBIGUOUS nur mit `override-ambiguous`, Override-Token als Notbremse. Ohne aktiven Workflow bleibt der Befehl frei.
- Nachgelagerte ACs: Spec-Label `- **AC-N (nachgelagert):**`. `adversary_dialog.deferred_labels(spec)` liefert die IDs; das Dialog-Gerüst markiert sie mit `— NACHGELAGERT`; `validate_dialog_artifact_ex` wertet offene Zeilen zu nachgelagerten ACs der Spec aus dem Header `Spec:` nicht als Fehler (mindestens ein bewiesener Punkt bleibt Pflicht, Meldung „n nachgelagert offen“). Lokal und im CI-Gate gleich, ohne AMBIGUOUS.
- `workflow.py nachweis AC-<n> '<beleg>'` speichert den Beleg unter `post_merge_evidence` (mindestens 10 Zeichen, nur nachgelagerte ACs der `spec_file`). Der Übergang nach `phase8_complete` (normal, feature-fast, `complete`/`finish`, #337-Recheck) blockt mit „AC-N nachgelagert, noch ohne Nachweis“, solange ein Beleg fehlt.
- Doku: `docs/arbeitsweise.md` (CI-Nachweis mit (Draft-)PR, nachgelagerte ACs, `nachweis`).
- Tests: `tests/test_ci_nachweis_444.py`.

## [4.32.5] - 2026-12-05

### Fixed — Immer-erlaubt-Liste gehärtet (#437)
- `_relative_for_allowlist` löst relative Pfade nach der unveränderten NUL- und Ausbruch-Prüfung zusätzlich gegen das Arbeitsverzeichnis auf (`resolve()`); liegt das Ziel in Worktree oder Projekt, wird es wie ein absoluter Pfad relativiert. Ein relativer Pfad über einen Symlink (z. B. `docs/lnk -> ../src`) gilt damit nicht mehr als frei, wenn er auf Code zeigt; relativ und absolut ergeben dasselbe Urteil. Außerhalb aller Wurzeln oder bei Auflösungsfehlern bleibt das lexikalische Ergebnis.
- `.gitignore` gilt in `_HOOK_ALWAYS_ALLOWED` nur noch als vollständiger Dateiname (`(^|/)\.gitignore$`); `src/x.gitignore.py`, `src/.gitignore.py` und `x.gitignore` sind nicht mehr frei.
- Tests: `tests/test_allowlist_haertung_437.py`.

## [4.32.4] - 2026-12-05

### Fixed — Kurztitel des nächsten Vorschlags gehärtet (#593)
- `next_suggestion.short_title` entfernt Marker-Zeichen (Unicode-Kategorie `So` wie ❗ ✅ ⏳ ⚙, dazu ‼, ⁉, ℹ, U+FE0F und U+200D) und neutralisiert Slash-Befehle: ein `/` am Wortanfang vor Buchstabe oder Ziffer entfällt (`/50-implement` wird `50-implement`); Pfade wie `core/hooks` bleiben unverändert. Ist der Kurztitel danach leer, greift weiter „Aufgabe #N“.
- `_git_free` streicht Git-Wörter nicht mehr ersatzlos, sondern ersetzt sie über eine Tabelle durch Alltagswörter (z. B. Branch → „Arbeitsstand“, Worktree → „Arbeitsordner“, Pull Request/PR → „Änderungsvorschlag“, CI → „automatische Prüfung“); kein Ersatzwort trifft das Muster des Klartext-Gates. Treffer ohne Tabelleneintrag entfallen wie bisher; ohne `klartext_gate` bleibt der Text unverändert.
- `_open_pr_numbers` wertet im PR-Body nur noch GitHub-Schließwörter aus (`close/closes/closed`, `fix/fixes/fixed`, `resolve/resolves/resolved`, optional mit `:`); ein bloßer Querverweis wie „Folge zu #589“ schließt ein Issue nicht mehr vom Vorschlag aus. `#N` im PR-Titel und die Nummer im Branch-Namen gelten weiter.
- Tests: `tests/test_kurztitel_593.py`.

## [4.32.3] - 2026-12-05

### Fixed — Übergabe-Sitzungen starten mit eingeschaltetem Plugin (#728)
- `herdr_bridge.start_session` ruft vor `tab create` bzw. `pane split` neu `ensure_plugin_enabled(cwd)` auf: Ist das Plugin `agent-os-openspec@<marketplace>` laut `~/.claude/plugins/installed_plugins.json` installiert und im Zielordner weder in `~/.claude/settings.json`, `<cwd>/.claude/settings.json` noch `<cwd>/.claude/settings.local.json` unter `enabledPlugins` entschieden, wird `enabledPlugins[<key>] = true` atomar in `<cwd>/.claude/settings.local.json` gemergt. Damit laufen in der Nachfolgerin Plan-Pane, Aufräumen der Vorgängerin (#694) und alle Gates.
- Ein ausdrückliches `false` bleibt respektiert; mehrdeutige Registry (mehrere Schlüssel ohne passenden `installPath`), fehlende Registry (Kopier-Modus) oder kaputtes JSON in `settings.local.json`: nichts geschrieben. Die Funktion wirft nie, der Start läuft in jedem Fall weiter; Grund als Zeile `handoff: Plugin …` in `.claude/herdr_plan_pane.log`.
- Tests: `tests/test_fix_728_handoff_plugin.py`.

## [4.32.2] - 2026-12-02

### Fixed — Tokenmessung zählt fortgesetzte Sitzungen nicht mehr doppelt (#581)
- `scripts/token_report.py` entfernt doppelte Antworten (`message.id`) jetzt über alle eingelesenen Dateien und Projektordner hinweg, nicht mehr nur innerhalb einer Datei. Eine fortgesetzte Sitzung, die die Antwortzeilen der früheren Sitzung erneut enthält, wird damit nur einmal gezählt (Messung zu #361: 1280 statt 1721 Nachrichten).
- Es gilt weiter die Zeile mit dem höchsten `output_tokens`, bei Gleichstand die zuerst eingelesene; Zeilen ohne `message.id` bleiben einzeln gezählt. Kein Hook- oder Gate-Code betroffen.
- Tests: drei neue Fälle in `tests/test_token_report.py`.

## [4.32.1] - 2026-12-02

### Fixed — Cloud-Start ohne Zeitfenster zwischen Prüfen und Starten (#564, F009)
- `core/cloud_bootstrap.py` schreibt beim Prüfen des Caches die gehashten Bytes von `core/hooks/`, `skills/` und `.claude-plugin/plugin.json` in einem Lesevorgang in einen frischen, privaten Schnappschuss `<cache>/run/hooks-*` (Ordner 0700, Ausführbar-Bit aus dem Commit) und startet das Hook-Skript von dort mit `CLAUDE_PLUGIN_ROOT=<schnappschuss>`. Ein Prozess, der den Cache während eines Hook-Laufs umschreibt, ändert damit nicht mehr, was ausgeführt wird. Nach einem Klon entsteht der Schnappschuss aus einem erneuten Prüfdurchlauf.
- Aufräumen per `try/finally` (auch bei SIGTERM); Reste `run/hooks-*` älter als 1 h entfernt der nächste Lauf, jüngere fremde Ordner bleiben. Ein Symlink im Commit unter `core/hooks/`, `skills/` oder `.claude-plugin/` endet fail-closed. Ein ungültiger Cache wird vor dem Löschen atomar weggebenannt, damit ein noch schreibender Prozess den neuen Cache nicht blockiert.
- `cache_valid(cache, sha, script)` unverändert in Signatur und Rückgabe; fail-closed ohne Rückfall auf den Cache-Pfad.
- **Konsumenten:** Wirksam erst nach erneutem `python3 setup.py <projekt> --cloud-gates` bzw. `--update` (der Baustein wird nach `.claude/cloud_bootstrap.py` kopiert).
- Restgrenze (README „Limits“): ein Prozess desselben Nutzers, der den neuen Schnappschuss-Ordner per `/proc`/`inotify` sofort findet, kann noch eine später importierte Geschwister-Datei tauschen.
- Tests: `tests/test_cloud_toctou_564.py`; `tests/test_cloud_gates_522.py` erwartet den Schnappschuss unter `run/`.

## [4.32.0] - 2026-12-02

### Added — Adversary-Limit mechanisch durchgesetzt (#578)
- Neuer PreToolUse-Hook `core/hooks/agent_spawn_gate.py` (matcher `Agent|Task`): Ein weiterer Start des Prüf-Agenten `implementation-validator` (Agent-Typ, auch mit Plugin-Präfix, oder Prompt-Anfang `Lies zuerst …implementation-validator.md` in den ersten 400 Zeichen) wird mit Exit 2 abgelehnt, wenn das letzte Ergebnis mit VERIFIED beginnt oder schon zwei Ergebnisse mit BROKEN beginnen. AMBIGUOUS sperrt nie. Die Meldung verlangt eine PO-Entscheidung (weiter, kleiner schneiden, abbrechen); die Zusatzrunde gibt nur ein gültiges PO-„override“ frei. Fail-open bei jedem Fehler, ohne aktiven Workflow wirkungslos; Bestandsworkflows ohne die neuen Felder werden nie gesperrt.
- Neue Zustandsfelder `adversary_results` (`{at, verdict, source}`), `agent_spawns`, `adversary_spawns`; per `set-field` gesperrt.
- `workflow.py set-verdict BROKEN [--source validate]` setzt `adversary_verdict` und hängt das Ergebnis in einem Schreibvorgang an; VERIFIED/AMBIGUOUS lehnt der Befehl ab, damit kein von Claude aufrufbarer Befehl die Sperre aufhebt. `qa_gate._set_verdict` schreibt über die interne Funktion `workflow.record_verdict`; nur der Lauf mit `--checklist`, der eine Runde abschließt, zählt als Ergebnis (ein Lauf ohne Checkliste setzt nur `adversary_verdict`). `/60-validate` trägt einen erzwungenen Code-Fix per `set-verdict BROKEN --source validate` ein (#259: genau eine neue Runde).
- `workflow.py record-spawn [--adversary]` zählt Agent-Starts; der Hook ruft ihn best-effort bei jedem nicht gesperrten Start.
- `workflow.py retro` und `write-log` nennen `agent_spawns`, `adversary_spawns`, `adversary_results`; `/90-retro` führt sie als Kennzahl „Agenten je Workflow, Adversary-Läufe“.

### Changed
- `/50-implement`: statt „nach 3 Loops Eskalation“ höchstens eine weitere Runde nach BROKEN, zweites BROKEN → Eskalation an den PO; Fix-Befunde einer Runde in einem `developer-agent` bündeln, Rückfragen per `SendMessage` statt Neustart. `docs/architektur.md` und die Anzeige `adversary_dialog.MAX_ITERATIONS` (jetzt 2) nennen dasselbe Limit.
- Tests: `tests/test_agent_spawn_gate_578.py`.

## [4.31.1] - 2026-12-02

### Fixed — Fremde Worktrees aus der Artefakt-Grenze ausnehmen (#516)
- Belege (GREEN-Log für `auto-green`/Phase-Skip, Dialog-Artefakt, PO-Briefing, RED-Artefakt) aus dem Worktree einer anderen Sitzung werden nicht mehr akzeptiert. Bisher lag `<main>/.claude/worktrees/<fremd>/…` als Teil des Hauptrepos „innerhalb des Projekts“ (relativ per `..` wie absolut, Adversary-Befund F001 zu #509). Der eigene Worktree, das Hauptrepo und Worktrees außerhalb des Hauptrepos bleiben erlaubt; in einer Hauptrepo-Sitzung ist jeder Worktree fremd.
- Neue Helfer in `hook_utils`: `resolve_worktree_first` (Worktree vor Hauptrepo, bisher dreifach in `workflow`, `adversary_dialog`, `tdd_enforcement`), `is_foreign_worktree_path` (`.git`-Datei mit `gitdir:` nach `<main>/.git/worktrees/`, Submodule ausgenommen, plus Präfix `.claude/worktrees/<x>/`) und `inside_own_roots`; alle Vergleiche nach `resolve()`.
- `tdd_enforcement` lehnt nur RED-Artefakte in fremden Worktrees ab („Artefakt-Datei liegt in einem fremden Worktree“); absolute Pfade außerhalb des Projekts (z. B. `/tmp/red.log`) bleiben erlaubt. Meldungstexte der übrigen Gates unverändert.
- Tests: `tests/test_worktree_boundary_516.py`.

## [4.31.0] - 2026-12-02

### Added — Benannter Phase-Skip, Abgleich mit dem Hauptzweig, Ausweg im Footer-Gate (#514)
- `workflow.py phase-skip phase5_tdd_red "<Grund>" --evidence <pfad>`: springt bei schon grünen Tests über die RED-Phase nach `phase6_implement`, statt RED vorzutäuschen. Nur für Feature-Workflows aus `phase4_approved`/`phase5_tdd_red`; Grund Pflicht (mind. 10 Zeichen); Beleg-Datei im Projekt (kein Pfad oder Symlink nach außen) mit `N passed` oder `OK`-Zeile und ohne `failed`/`error`. Eintrag in `phase_skips` mit sha256 des Belegs, Wechsel mit `trigger=phase-skip`; `red_test_done` bleibt ungesetzt. Freigabe-, ADR- und Briefing-Gates gelten weiter. Die Beleg-Prüfung ist eine heuristische Hürde, kein Beweis.
- `_validate_transition` akzeptiert für phase6 und später einen Skip-Eintrag mit unveränderter Beleg-Datei als dritte Alternative zum RED-Nachweis. `edit_gate.py` und `tdd_enforcement.py` bleiben unverändert: Code-Edits in phase6 brauchen weiter echtes RED.
- `workflow.py reconcile [--apply]`: Abgleich State gegen Wirklichkeit als `KEY=VALUE` (`SPEC_IN_MAIN`, `PR_MERGED`, `TESTS_GREEN`, `MAIN_AHEAD`, `SUGGEST_PHASE`, `SUGGEST_STEP`), fail-open (`unbekannt`), git 5 s / gh 10 s Timeout, nur im CLI. `--apply` schreibt nur `step_override` und `reconcile_result`, nie die Phase.
- `step_override` (`{step, phase}`) wirkt in `next_step()` und damit in Footer-Gate, Statuszeile, Plan und Endstand; gilt nur in seiner Phase und nur für Workflow-Befehle, verfällt bei jedem Phasenwechsel. `phase_skips`, `step_override`, `reconcile_result` sind per `set-field` gesperrt.
- Statuszeile: Hinweis „Hauptzweig läuft der Phase voraus — `workflow.py reconcile` prüfen.“ nur aus dem gespeicherten `reconcile_result`, ohne git/gh pro Prompt.
- Execution-Log: neuer Block `phase_skips` (Phase, Grund, Beleg, Zeitpunkt).
- `/40-tdd-red`: Vorprüfung „Tests schon grün?“ mit Verweis auf `phase-skip`.

### Fixed — Issue-Nummer 0 und `--issue` ohne Wert (#514, Restbefunde aus #513)
- `hook_utils.workflow_issue_number`: Ziffern-String nur bei Wert > 0, normalisiert (`"007"` → `7`); `"0"`/`"#0"` fallen auf die Namensregel zurück.
- `workflow.py start`: `--issue 0` (auch `#0`, `000`), `--issue` ohne Wert und doppeltes `--issue` enden mit Exit 1, ohne Workflow anzulegen.
- Tests: `tests/test_phase_skip_514.py`, `tests/test_reconcile_514.py`, `tests/test_step_override_514.py`, `tests/test_issue_input_514.py`.

## [4.30.0] - 2026-12-02

### Added — CI-Gate für den gestempelten Adversary-Nachweis (#325)
- Neues Skript `scripts/ci_adversary_gate.py` (Job `adversary-gate` in `.github/workflows/ci.yml`, Modus `block`): Ein PR mit geänderten Code-Dateien braucht einen gültigen Adversary-Dialog im PR, der jede geänderte Datei im letzten Block `## Geprüfte Dateien` führt und über Datei-Hash oder Änderungs-Fingerabdruck (`fp`) an genau diese Änderung gebunden ist. Ein Rebase auf eine Basis mit geänderten Nachbarzeilen bricht die Bindung nicht, eine geänderte eigene Zeile schon.
- Regeln wie `validate_dialog_artifact_ex` (Mindestrunden `MIN_ROUNDS`, Checkliste); Verdict `VERIFIED`/`HOLDS`, `AMBIGUOUS` nur mit Abschnitt `## Freigabe trotz AMBIGUOUS` (schreibt `workflow.py override-ambiguous` jetzt mit).
- Ausnahmen: nur Doku, Fast-Spec, Trailer `Adversary-Gate: skip <Grund>` (leerer Grund blockiert), `ci_adversary_gate.enabled: false`, `mode: warn`. Die Config gilt vom Basis-Stand, ein PR kann sich nicht selbst freistellen.
- Stempel: `adversary_dialog.stamp_dialog_artifact` ergänzt `## Prüfbasis` je Datei um `- fp:<hash>  <pfad>`.
- Nachweis wird versioniert: `.gitignore`-Dreierregel für `docs/artifacts/*/adversary-dialog.md` (`setup.py` ergänzt sie idempotent bei Konsumenten), `scripts/ship.py` stagt den Dialog mit, Commit-Gate 5c blockiert bei gültigem, aber ignoriertem oder nicht erfasstem Dialog mit Hinweis `git add <pfad>`.
- `setup.py install_ci_gate` installiert das Gate und `templates/ci_adversary_gate.yml` als `.github/workflows/adversary-gate.yml` (Konsumenten-Default `warn`, nie überschreiben).
- Tests: `tests/test_ci_adversary_gate.py`.

## [4.29.1] - 2026-12-02

### Fixed — bash_gate: Ausnahmeliste gibt unzerlegbare Kommandos nicht mehr frei (#711)
- Ursache: Liess sich ein Kommando nicht zerlegen (kaputte Quotes), fiel `_whitelist_matches` auf einen Teilstring-Vergleich zurueck und `_is_whitelisted` genuegte ein einziger Treffer. Ein unzerlegbares Kommando, das nur `workflow.py` nennt, uebersprang damit Zustands- und Credential-Pruefung (fail-open auf dem Freigabepfad).
- Fix: Unzerlegbar heisst jetzt „nicht whitelisted“ (`core/hooks/bash_gate.py`); die uebrigen Pruefungen laufen fuer solche Kommandos normal weiter. Alltagskommandos (Heredocs mit Apostroph, `git status`, `workflow.py status`) bleiben unveraendert frei.
- Tests: `tests/test_bash_gate_whitelist_unzerlegbar_711.py` (Zustandspfad, Credential, Unit-Aufrufe, Alltagskommandos, Gegenprobe gegen den alten Rueckfall).

## [4.29.0] - 2026-11-28

### Added — Claude darf bei `deploy.autonomous` selbst deployen (#707)
- Mit `deploy.autonomous: true` ruft Claude nach `/60-validate` den Skill `70-deploy` selbst auf; der Workflow endet mit „✅ … fertig und deployt“. Ohne `autonomous` bleibt das Deploy beim PO, technisch erzwungen.
- `skills/70-deploy/SKILL.md`: `disable-model-invocation: false`; neuer Hook `core/hooks/skill_gate.py` (PreToolUse, Matcher `Skill`) sperrt Claudes eigenen Aufruf von `70-deploy` (auch `agent-os-openspec:70-deploy`), solange `deploy.autonomous` nicht `true` ist (fail-closed). Der vom PO getippte `/70-deploy` läuft nicht über das Skill-Tool; der Alias bleibt Vollkopie (`alias_sync.FULL_COPY_SKILLS`). Registriert in `hooks/hooks.json` und im Cloud-Hookblock.
- `70-deploy` Step 0 und `60-validate` „Autonomen Weiterlauf prüfen“ beschreiben Selbstaufruf und Rückfall (❗ Du: `/70-deploy #N`).

### Fixed — `deploy.autonomous` wirkt in Worktree-Sitzungen nach dem Merge (#707)
- `workflow.deploy_autonomous()` liest in einer Worktree-Sitzung den gemergten Stand (`refs/remotes/origin/HEAD`), solange die Config im Haupt-Ordner lokal unverändert ist; sonst wie bisher den Haupt-Ordner. Ein Zweig kann sich so nichts selbst erlauben (#153). Tests: `tests/test_deploy_selbst_707.py`.

## [4.28.1] - 2026-11-27

### Fixed — Übergabe an frische Sitzung nach Rücksprung (#700)
- Die Übergabe an eine frische Sitzung (`handoff --same --start`, #696) bleibt nach einem Rücksprung in dieselbe Phase (etwa nach einem BROKEN-Urteil) nicht mehr hängen. Bisher meldete sie `STARTED=already`, obwohl keine Nachfolgerin lief, und der Workflow stand still.
- `core/hooks/workflow.py`: `record_transition` und `cmd_complete` verwerfen den Doppelstart-Vermerk `handoff_same` wie schon `waiting_on` (#550). Innerhalb einer Phase ohne Wechsel bleibt der Schutz gegen Doppelstart bestehen. Tests: `tests/test_fix_700_handoff_same_reset.py`.

## [4.28.0] - 2026-11-26

### Added — Frische Sitzung am Phasenwechsel innerhalb eines Issues (#696)
- `core/hooks/workflow.py`: `context` meldet vor `CONTEXT_STOP=` die Zeile `CONTEXT_HANDOFF=on|off`; `on` nur bei Messung der eigenen Sitzung über der wirksamen Schwelle, Autonomie `auto`, nicht Cloud, Herdr-Pane und `claude` im PATH (auch bei autarkem Auftrag, dort bleibt `CONTEXT_CUT=off`). Die Messung einer fremden Sitzung zählt nicht, damit die Nachfolgerin nicht sofort wieder übergibt.
- Neu: `handoff --same [--start]` übergibt den laufenden Workflow an eine neue Sitzung im eigenen Tab, im selben Worktree (`git rev-parse --show-toplevel`), mit Startauftrag `/<nächster Befehl> #N`. Ausgabe `HANDOFF=herdr|none`, `NEXT=`, `STARTED=yes|no|already`. Nach dem Start stehen `handoff_same` (gegen Doppelstart je Phase) und `waiting_on` im Workflow, die Vorgängerin endet mit ⏳ und ihr Tab wird geschlossen (#694). `--same` mit `--mark` ist ein Usage-Fehler; ohne `--same` bleibt `handoff` unverändert.
- Befehlstexte `10-context` bis `50-implement`: bei `CONTEXT_HANDOFF=on` Übergabe statt Selbstaufruf; `80-workflow` und `docs/befehle/80-workflow.md` beschreiben `handoff --same`. Tests: `tests/test_feat_696_handoff_same.py`.

## [4.27.0] - 2026-11-26

### Added — Übergabe im eigenen Tab, Nachfolgerin räumt auf (#694)
- `core/hooks/herdr_bridge.py`: `start_session(prompt, cwd, label)` startet die Folgesitzung per `tab create` (Label „#M Titel“, `--env OPENSPEC_HANDOFF_PREV_PANE=<eigenes Pane>`, `--no-focus`); Rückfall `pane split` mit demselben Env; scheitert `pane run` im neuen Tab, wird er wieder geschlossen (`STARTED=no`).
- Neu: `start_predecessor_cleanup()` (SessionStart, `session_banner.py`) startet detacht den Runner `herdr_bridge.py handoff-cleanup <prev>`: wartet bis 30 min auf idle/done, prüft nach 5 s nach, liest die letzte Endzustandsmarke; nur bei ⏳ schließt er den Tab der Vorgängerin (`tab close`), bei fremden Panes im Tab nur sie und ihre Plan-Panes. Sperre je Vorgänger-Pane, fail-open, stumm.
- `core/hooks/workflow.py`: Startauftrag verlangt in der ersten Meldung einen Satz zum Ergebnis des Vorgänger-Issues; Tab-Label aus dem Titel-Cache (max. 40 Zeichen, ohne Steuerzeichen).
- Befehlstexte `80-workflow`, `60-validate`: „neuer Tab“. Tests: `tests/test_handoff_tab_694.py`.

## [4.26.7] - 2026-11-26

### Fixed — Fast Track: Anzeige nennt nach der Freigabe /50-implement (#688)
- `core/hooks/workflow.py`: `next_step` liefert für `workflow_type == "feature-fast"` in `phase4_approved` `/50-implement` statt `/40-tdd-red` (der Fast Track hat keinen RED-Schritt). Wirkt in Hook-Hinweis, Fußzeilen-Gate, Seitenleiste und Plan; `NEXT_STEP` und der volle Prozess bleiben unverändert.
- `_end_state_open`: Nach einer Auto-Freigabe (jüngster Spec-Eintrag in `approvals` mit `by == "auto"`, neue reine Hilfsfunktion `_auto_approved`) zeigt der Endzustand in `phase4_approved` `⏳ Läuft noch: Claude führt <Befehl> selbst aus` statt `❗ Du:`. Manuelle Freigabe bleibt `❗ Du:`.
- Tests: `tests/test_fast_track_anzeige_688.py`.

## [4.26.6] - 2026-11-26

### Fixed — Auto-Modus: ausgeliefertes Issue wird abgehakt und archiviert (#691)
- `core/hooks/workflow.py`: `ship-status done|skipped` schließt einen Workflow in `phase8_complete` selbst ab (Log falls fehlend, Archiv, Abhaken im Auftrag, Ausgabe `ARCHIVED=<name>`); bereits archiviertes Ziel wird nur abgehakt. Aktiv-Zeiger nur gelöscht, wenn das Ziel der aktive Workflow ist. Fehler im Abschluss ändern weder Ausgabe noch Exit-Code. `complete` nutzt denselben Helfer `_finalize_archive`, Verhalten unverändert. `approvals [--auto] [<nr|name>]` liest danach das Archiv (ohne Ziel: jüngster ausgelieferte Workflow), damit /60-validate die automatischen Freigaben weiter meldet.
- `core/commands/60-validate.md` Step 4: Hinweis, dass nach `ship-status done` kein `finish` nötig ist.

## [4.26.5] - 2026-11-26

### Fixed — Zielordner-Flag in allen Schreibweisen erkannt (#653)
- `core/hooks/bash_gate.py`: neuer GNU-getopt-Zerleger `_target_dir_split` für `cp`, `mv`, `ln`, `install` erkennt den Zielordner in jeder Schreibweise: Kurzflag-Gruppen (`-vt D`, `-sft D`, `-Dt D`), angehängter Wert (`-tD`), `--target-directory` samt Abkürzungen ab `--t` (mit `=` oder Folgetoken), Permutation (Flag hinter den Quellen), `--` und mehrere Zielordner. Werte anderer Wertoptionen (`-S`, `--suffix`, `-m`/`-o`/`-g` bei `install` u. a.) zählen nicht als Ziel. Prüfungen 1b (Gate-Config) und 1c (Haupt-Ordner) blocken damit auch `cp -vt H x`, `cp --target-dir=H x`, `ln -sft H x`, `install -Dt H x`, `mv -tH x`.
- `_copy_targets` und `_CONFIG_WRITERS` bleiben unverändert (Beweis-Sperre #448/#453); die zusätzlichen Ziele `DIR/<basename>` ergänzt `_config_write_targets`. `_into_dir_targets` und `_dir_removal_targets` (mv) bestimmen den Zielordner-Modus über denselben Zerleger. `_cp_target_dir` (#453) unverändert.
- Known Limitations: abgekürzte Lang-Wertoptionen außer `--target-directory` (etwa `--suf`) gelten als wertlos (höchstens Fehlalarm); `POSIXLY_CORRECT` und BSD-Optionssätze werden nicht berücksichtigt; kein Sandbox-Ersatz (#416).

## [4.26.4] - 2026-11-26

### Fixed — Wackelige Tests: Herdr-Stub-Log und Laufzeitgrenze des Erwähnungs-Wächters (#671, #683)
- `tests/test_herdr_sidebar_466.py`: Der Stub schreibt die Protokollzeile eines Aufrufs mit einem einzigen `printf` (Format vorab in einer Variablen gebaut, ein `write()` per `O_APPEND`) statt Argument für Argument; `_calls` wertet eine letzte Zeile ohne abschließendes `\n` nicht als Aufruf. Neu: `test_calls_ignoriert_unvollstaendige_letzte_zeile`.
- `tests/test_mention_guard_617.py::test_laufzeit_150kb_unter_2s_und_ueber_200kb_frei`: misst den Grundaufwand eines Hook-Aufrufs im selben Lauf (kurzer Befehl, Minimum aus zwei Läufen) und prüft nur den Mehraufwand für 150 KB gegen 2,0 s. Blocken bei 150 KB und Freigabe über 200 KB bleiben geprüft. Kein Produktivcode geändert.

## [4.26.3] - 2026-11-26

### Changed — Versions-Marker-Block und Hook-Hinweis verschlankt (#679)
- Versions-Marker-Block (`scripts/sync_skills.py::marker_block`, hängt an 14 generierten Befehlstexten) 3 259 → 1 110 Bytes; `skills/` zusammen 135 415 → 105 329 Bytes (−30 086), die vier Vollkopien in `.claude/commands/` 56 852 → 48 256 Bytes.
- Hook-Hinweis je Nutzer-Nachricht (`core/hooks/workflow.py`, `END_STATE_RULE` und `_status_note_base`, Typfall `fix-1761-statusvermerk`/`phase7_validate`/Issue 1761) 1 902 → 870 Bytes; Auto-Freigabe-Fall (#470) 633 → 541 Bytes, weiterhin ohne ❗. Kopfzeile und Auftragssatz unverändert.
- Regeln bleiben (drei Formen ✅/⏳/❗ mit genauem Wortlaut aus `workflow.py endstate`, `workflow.py waiting`/`status`, Stand AM ENDE der Nachricht, Verbotswörter vor `phase8_complete`, ⚙-Zeile wörtlich und zuletzt); die Begründungsprosa beider Texte steht wörtlich in `docs/befehle/fusszeile.md`. Kein Gate-Verhalten geändert (`footer_gate.py`, `phase_listener.py` unverändert).
- Größenwächter: neu `tests/test_marker_slim_679.py` (Block ≤ 1 200, Hinweis ≤ 900 Bytes, Hintergrunddokument).

## [4.26.2] - 2026-11-26

### Changed — Befehlstexte verschlankt, Schnitt 3: 10-context, 20-analyse, 40-tdd-red, 70-deploy, kleine Befehle, 60-validate (#678)
- Elf Befehlstexte zusammen 72 384 → 46 569 Bytes (−36 %): 10-context 7 680 → 4 970, 20-analyse 9 339 → 6 404, 40-tdd-red 8 013 → 5 447, 70-deploy 8 327 → 3 607, 60-validate (zweiter Durchgang) 20 286 → 16 364, 01-feature, 81-add-artifact, 82-test, 83-user-story, 90-retro, 99-reset je ≤ 1 800 Bytes. Geladener Skill-Text dieser elf Befehle 113 658 → 88 173 Bytes.
- Gesamtziel aus #674 erreicht: `core/commands/*.md` zusammen 82 831 Bytes (Ausgang 138 946, −40,4 %).
- Begründungen, Vorlagen, Beispiele und Sonderfälle wörtlich nach `docs/befehle/` (neu: 10-context, 20-analyse, 40-tdd-red, 70-deploy, 01-feature, 81-add-artifact, 83-user-story, 99-reset; 60-validate erweitert). Ablauf, Pflichtschritte, Agent-Aufrufe, Checkpoint- und Ausgabe-Vorlagen bleiben im Befehl; kein Gate-Verhalten geändert.
- Größenwächter: `tests/test_commands_slim_674.py` mit gesenkten Budgets und Verweis-Prüfung für elf Befehle, neu `tests/test_commands_slim_678.py` (Budgets dieses Schnitts, Summe ≤ 83 000 Bytes, Ankerüberschriften).

## [4.26.1] - 2026-11-26

### Changed — Befehlstexte verschlankt, Schnitt 2: 30-write-spec, 00-intake, 80-workflow (#677)
- `core/commands/30-write-spec.md` 14 544 → 8 575 Bytes, `core/commands/00-intake.md` 12 568 → 7 907 Bytes, `core/commands/80-workflow.md` 10 931 → 4 583 Bytes; zusammen 38 043 → 21 065 Bytes (−45 %). Geladener Skill-Text 15 000 → 9 105, 16 389 → 11 728 bzw. 13 754 → 7 596 Bytes (zusammen ≈ −4 800 Token).
- Begründungen, Sonderfälle, Referenzteil und Vorlagen (u. a. Mini-Spec-Vorlage, Modell-Empfehlung, Stufen-Tabelle, Workflow-Phasen, State-Architektur) wörtlich nach `docs/befehle/30-write-spec.md`, `docs/befehle/00-intake.md` und `docs/befehle/80-workflow.md`; Ablauf, Pflichtschritte, Agent-Aufrufe und Ausgabe-Vorlagen bleiben im Befehl. Kein Gate-Verhalten geändert.
- Größenwächter erweitert: `tests/test_commands_slim_674.py` mit gesenkten Budgets und Verweis-Prüfung für alle fünf verschlankten Befehle, neu `tests/test_commands_slim_677.py` (Budget je Datei und Summe ≤ 22 825 Bytes).

## [4.26.0] - 2026-11-26

### Added — `qa_gate.py --run` ausgerollt und per `qa_gate.require_run` durchsetzbar (#404)
- Neuer Schalter `qa_gate.require_run` (Standard `false`). Bei `true` verlangen Commit-Gate (Feature in Phase 6/6b/7, feature-fast ab Phase 6), der Wechsel nach `phase8_complete` (beide Zweige) und `workflow.py complete` einen grünen Lauf-Stempel aus `qa_gate.py --run`, der zu Ausgabedatei (`output_sha256`, im Projekt, kein Symlink), Testbefehl (`command_sha256`) und aktuellem Code-Stand (`code_sha256`, neu: `adversary_dialog.change_set_hash`) passt. Einzige Prüfstelle: `workflow.qa_run_stamp_problem`. Ohne `test_command` oder bei Git-Fehler blockt sie (fail-closed); ohne git ersatzweise Stempelzeit gegen mtime.
- Datei-Modus `qa_gate.py <datei>` gibt einen Hinweis auf `--run` aus und bricht bei `require_run: true` mit Exit 1 ab.
- Befehle 50-implement, 60-validate, 80-workflow und die Agenten developer-agent, implementation-validator nutzen `qa_gate.py --run` (Artefakt `docs/artifacts/<wf>/test-run-output.txt`); veralteter Schlüssel `pre_commit.test_command` ersetzt.

### Fixed
- `qa_gate.py` (F002): der Gruppen-Kill bei Timeout läuft, solange der Leader noch nicht gereapt ist (Warten per `waitid(WNOWAIT)`), dadurch keine wiederverwendete PID und keine überlebenden Hintergrundkinder; `_pump` leert die Pipe bei Schreibfehlern weiter, statt bis zum Timeout zu blockieren.
- `qa_gate.py` (F004): `--run` verweigert einen `test_command`, der eine Secret-/Credential-Datei nennt (Muster aus `secrets_guard`).
- `post_bash.py` (#403): zusätzlich unter `PostToolUseFailure` (matcher Bash) registriert; ein roter Testlauf setzt `last_test_run` auf `failed`.

## [4.25.5] - 2026-11-26

### Changed — Befehlstexte verschlankt, Schnitt 1: 50-implement und 60-validate (#674)
- `core/commands/50-implement.md` 21 324 → 14 855 Bytes, `core/commands/60-validate.md` 27 481 → 20 139 Bytes; geladener Skill-Text 24 896 → 18 487 bzw. 30 938 → 23 596 Bytes (zusammen ≈ −3 800 Token je Durchlauf beider Phasen).
- Begründungen, Historie und Sonderfälle wörtlich nach `docs/befehle/50-implement.md` und `docs/befehle/60-validate.md`; Ablauf, Pflichtschritte, Agent-Aufrufe und Ausgabe-Vorlagen bleiben im Befehl. Kein Gate-Verhalten geändert.
- Größenwächter `tests/test_commands_slim_674.py`: Budget je Befehlstext (übrige Befehle auf heutige Größe gedeckelt). Weitere Schnitte: #677, #678 (Gesamtziel −40 %), #679 (Marker-Block, Hook-Hinweise).

## [4.25.4] - 2026-11-25

### Fixed — `workflow.py context` misst frische Sitzungen selbst (#675)
- Fehlt die Messung von `post_bash.py` für die laufende Sitzung, liest `context` das eigene Transcript (`<CLAUDE_CONFIG_DIR oder ~/.claude>/projects/*/<sitzung>.jsonl`, gleiche Rechnung) und meldet eine Zahl statt `unknown`.
- Reihenfolge: eigene Messdatei, eigenes Transcript, dann wie bisher die jüngste Messung. Neuer Helfer `hook_utils.session_transcript_path`. Kein Gate-Verhalten geändert; `context` schreibt nichts.

## [4.25.3] - 2026-11-25

### Changed — CLAUDE.md verschlankt (#580)

- `CLAUDE.md` von 39 904 auf 9 242 Bytes gekürzt; sie enthält nur noch die Regeln, die in jedem Zug gelten (Rollen, Arbeitsweise, Orchestrator-Prinzip, Workflow-Kern, Kontext-Haushalt kurz, harte Konventionen, Workflow-Isolation, Adversary-Limit).
- Referenzteile (Architektur-Baum, 8-Phasen-Workflow, Parallele Workflows, TDD-Artefakte, Modell-Zuweisung, Adversary System, PO-Briefing-Gate, CI-Spec-Gate, Stop Lock, Override Token, Kontext-Haushalt Langfassung, Hook-Architektur, Session-Register, Verzeichnis-Konventionen, Hook-Entwicklung, Improvement-Flow, Wichtige Dateien, Slash-Commands) wörtlich nach `docs/architektur.md` verschoben; der bisherige Wortlaut der gekürzten Kernregeln (Beim Bearbeiten des Frameworks, Arbeitsanweisungen für Claude, Workflow-Isolation, Begründung des Adversary-Limits) steht dort unter „Langfassungen der Kernregeln“.
- Größenwächter `tests/test_claude_md_slim_580.py` (Budget 12 KB); die Referenz-Prüfungen aus #422, #577 und #279 lesen `CLAUDE.md` und `docs/architektur.md` zusammen.

## [4.25.2] - 2026-11-25

### Fixed

- `workflow.py handoff` startet für dasselbe Issue keine zweite Sitzung mehr (#668). Besteht für `NEXT` schon ein Start-Vermerk (Cloud per `--mark cloud`, Herdr per `--start`), folgt die Zeile `HANDOFF_DONE=<weg>`; die Befehlstexte 60-validate/70-deploy beenden dann den Turn ohne `create_session`, `--start` oder Selbstaufruf. `--mark` meldet `MARKED=yes|no`. Scheitert der Vermerk nach erfolgreichem Herdr-Start, bleibt `STARTED=yes` mit `WARN=` statt `STARTED=no` (sonst Rückfall auf inline und zweite Sitzung). Der Vermerk wird unter Sperre auf den frisch gelesenen Auftrag geschrieben (Test `tests/test_handoff_668.py`).

## [4.25.1] - 2026-11-25

### Fixed

- `config.yaml`: Kommentare auf den Stand nach #658/#662/#663 gebracht (#665). Abschnitt `context_budget` nennt `CONTEXT_STOP=on` (Modus manual) als Haltesignal statt `CONTEXT_CUT=on`; `herdr.auto_clear` und `OPENSPEC_HERDR_AUTO_CLEAR` sind als wirkungslos markiert. Die geladenen Werte bleiben unverändert (Test `tests/test_config_kommentare_665.py`).

## [4.25.0] - 2026-11-25

Ein autarker Auftrag über mehrere Issues startet jedes nächste Issue in einer frischen Sitzung, statt den Kontext der Hauptsitzung weiter wachsen zu lassen (Epic #649, #667).

### Added

- **#667 (`workflow.py handoff [--start] [--mark cloud|herdr]`):** wählt nach einem ausgelieferten Issue den Weg für das nächste Issue eines autarken Auftrags im Auto-Modus: `cloud` (`CLAUDE_CODE_REMOTE=true`, dazu `REPO_URL=`), `herdr` (Herdr-Pane und `claude` im PATH), sonst `inline` (bisheriger Selbstaufruf) bzw. `none`. Gibt `NEXT=` und den Startauftrag zwischen `PROMPT_BEGIN`/`PROMPT_END` aus (00-intake für #M, `queue add` mit den offenen Nummern samt `--autark`/`--note`/`--spur`, Haltregel nur an PO-Punkten, Messung `CONTEXT_TOKENS`). `--start` startet im Herdr-Weg die neue Sitzung, `--mark` vermerkt den Start im Auftragsfeld `handoff`; ein zweiter Start derselben Nummer meldet `STARTED=already`. Exit 0 (fail-open), nur ungültige Argumente enden mit Exit 1.
- `herdr_bridge.start_session(prompt, cwd)`: `pane split` nach rechts und `pane run <neues Pane> "exec claude <Startauftrag>"`; nie das eigene Pane, tippt nie in ein laufendes Claude-Pane, fail-open mit Log-Zeile in `.claude/herdr_plan_pane.log`.
- `hook_utils._normalize_auftrag` behält das Feld `handoff` nur gültig (Nummer > 0, Weg `cloud`/`herdr`).

### Changed

- `/60-validate` und `/70-deploy`, Absatz „Kette bei offenem Auftrag“: bei `ENDSTATE=waiting` aus dem Auftrag zuerst `workflow.py handoff`; Cloud über das Werkzeug `create_session` und danach `handoff --mark cloud`, Herdr über `handoff --start`, sonst wie bisher `/00-intake #M`. `/80-workflow` dokumentiert den Befehl.

### Known Limitations

- Der lokale Durchlauf mit echtem Herdr ist nur gegen ein Fake-Binary belegt (offen am Epic #649); das alte Pane bleibt stehen.

Tests: `tests/test_handoff_667.py`.

## [4.24.0] - 2026-11-25

Das seit 4.23.0 stillgelegte Auto-/clear per Herdr ist jetzt vollständig entfernt; Herdr-Seitenleiste und Plan-Pane arbeiten unverändert (Epic #649, Schnitt 4: #663).

### Removed

- **#663 (Rückbau Auto-/clear):** `herdr_bridge.py` verliert Runner (`run_auto_clear`, `_Runner`, `spawn_auto_clear`, `maybe_auto_clear`), Plugin-Signale (`record_signal`, `run_signal`, `read_signal`, Ordner `.claude/herdr_signals/`), Grenz-Vermerk-Behandlung, Klartext-Vorprüfung, Befehlsform (`resolve_command_form`), Skip-Log (`.claude/herdr_auto_clear.log`/`.lock`) und das Lesen von `herdr.auto_clear`/`OPENSPEC_HERDR_AUTO_CLEAR` (`_auto_clear_config`, `auto_clear_enabled`, `auto_clear_active`). Die vom Plan-Pane genutzten Helfer heißen jetzt `_base_dir`, `_base_dir_for` und `_log`.
- `workflow.py`: `AUTO_CLEAR_BOUNDARIES`, `_boundary_timestamp`, `_note_transition_boundary` und `_record_auto_clear_boundary`; kein Phasenwechsel schreibt mehr `auto_clear_boundary`.
- Aufrufer: `footer_gate._maybe_auto_clear`/`_discard_boundary`/`_record_stop`, `session_singleton_guard._record_activity`, die Signal-Blöcke in `phase_listener.py` und `session_banner.py`.
- `hooks/hooks.json` (und `.claude/settings.json`): die drei Registrierungen `herdr_bridge.py signal activity` (Notification, PermissionRequest, SessionEnd); `plan-pane-close` bleibt.
- `scripts/e2e_auto_clear.sh` und die sieben reinen Auto-/clear-Testsuiten (467, 495, 497, 506, 597, 598, 480).

### Known Limitations

- `config.yaml` behält den Schlüssel `herdr.auto_clear` samt Kommentar (Gate-Config, Aufräumen in einem Folge-Issue); er wirkt nicht mehr.
- `setup.py --update` entfernt keine veralteten Hook-Registrierungen aus Konsumenten-`settings.json`.

Migration: Die CLI-Modi `herdr_bridge.py signal …` und `herdr_bridge.py auto-clear …` entfallen; alte Registrierungen sind harmlos, jeder unbekannte Modus endet still mit Exit 0. `herdr.auto_clear` und `OPENSPEC_HERDR_AUTO_CLEAR` sind wirkungslos. `workflow.py autoclear` bleibt als Kompatibilitätszeile und gibt immer genau `AUTO_CLEAR=off` aus (Exit 0). Tests: `tests/test_rueckbau_autoclear_663.py`.

## [4.23.0] - 2026-11-25

Im Auto-Modus setzt die Hauptsitzung die Phasenkette jetzt überall selbst fort; Herdr tippt kein `/clear` und keinen Folgebefehl mehr, sondern zeigt nur noch an (Epic #649, Schnitt 3: #662).

### Changed

- **#662 (Kette flach, Auto-/clear stillgelegt):** `herdr_bridge.auto_clear_active()` liefert fest `False`, `herdr_bridge.maybe_auto_clear` (Stop-Hook) kehrt als erste Anweisung ohne Runner-Spawn und ohne Skip-Log zurück. Kein Phasenwechsel schreibt mehr `auto_clear_boundary` (`workflow._note_transition_boundary` prüft `auto_clear_active()` zuerst).
- `workflow.py autoclear` gibt immer genau `AUTO_CLEAR=off` aus (Exit 0, kein Vermerk) — Kompatibilitätszeile für ältere, gecachte Befehlstexte.
- `hook_utils.context_stop_applies()` ist `autonomy_mode() != "auto"` (Fehler: True): `CONTEXT_STOP=on` gibt es nur noch im Modus `manual`; im Auto-Modus bei `CONTEXT_CUT=on` immer `CONTEXT_REASON=AUTO_NO_CLEAR` und `CONTEXT_STOP=off`. Der Weiterarbeiten-Hinweis von `post_bash.py` nennt kein Herdr mehr.
- Die Befehlstexte `/10-context` bis `/50-implement` verlieren den Abschnitt „Herdr-Auto-/clear“ und die `autoclear`-Prüfung (bei `/30-write-spec` auch in Step 4b); der Kontext-Halt gilt nur noch bei `CONTEXT_STOP=on` (Modus manual). Checkpoint-Blöcke bleiben.

### Known Limitations

- Toter Code bis #663: Runner, Signale, Grenz-Vermerk-Code, `_auto_clear_config`/`auto_clear_enabled`, das `autoclear`-Subcommand, der Config-Schlüssel `herdr.auto_clear` (Kommentar in `config.yaml` noch veraltet) und `scripts/e2e_auto_clear.sh`.
- Im Modus `manual` tippt Herdr nicht mehr `/clear` und Folgebefehl; der PO tippt beides wie ohne Herdr.

Migration: `herdr.auto_clear` und `OPENSPEC_HERDR_AUTO_CLEAR` wirken nicht mehr; der Code-Rückbau folgt mit #663. Tests: `tests/test_auto_chain_flat_662.py`; Auto-/clear-Einstiegstests auf „nie spawnen / kein Vermerk“ umgestellt.

## [4.22.1] - 2026-11-25

Im Auto-Modus hält die Phasenkette an der Kontext-Schwelle nur noch an, wenn `/clear` auch tatsächlich automatisch kommt (Herdr-Auto-/clear); Cloud-Sitzungen ohne Herdr laufen weiter, statt auf einen `/clear` des PO zu warten (#658).

### Fixed

- **#658 (Kontext-Halt nur dort, wo `/clear` automatisch kommt):** `CONTEXT_CUT=on` hielt im Auto-Modus (`OPENSPEC_AUTONOMY=auto`) die Kette auch in Sitzungen ohne Herdr an und verlangte vom PO `/clear` plus Folgebefehl. Messfakt und Entscheidung sind jetzt getrennt: `workflow.py context` gibt als letzte Zeile immer `CONTEXT_STOP=on|off` aus, `on` genau dann, wenn `CONTEXT_CUT=on` und `hook_utils.context_stop_applies()` gilt (Modus nicht `auto` oder `herdr_bridge.auto_clear_active()`: Herdr-Pane und Auto-/clear an). Bei CUT=on ohne Halt steht davor `CONTEXT_REASON=AUTO_NO_CLEAR`. Ein Fehler im Helfer ergibt STOP = CUT (bisheriges Verhalten); ein offener autarker Auftrag (#551) bleibt bei `CONTEXT_CUT=off`, `CONTEXT_REASON=AUTARK`, `CONTEXT_STOP=off`.
- Die Befehlstexte `/10-context` bis `/50-implement` lesen `CONTEXT_STOP=on` als Halt-Signal (Folge-Skill nicht selbst aufrufen, Checkpoint und ❗Du-Zeile); bei `CONTEXT_STOP=off` setzen sie die Kette selbst fort.
- Der Kontext-Hinweis von `post_bash.py` wählt den Wortlaut nach derselben Regel: im Auto-Modus ohne Herdr-Auto-/clear „weiterarbeiten“ samt Teilagenten und automatischer Komprimierung, sonst der Halt-Wortlaut mit Verweis auf `CONTEXT_STOP=on` (`context_cut_note(..., stop=)`).
- `workflow.py autoclear` nutzt den neuen Helfer `herdr_bridge.auto_clear_active()`; Ausgabe unverändert. `CONTEXT_CUT` und die #598-Spiegelbedingung des Stop-Hooks bleiben unverändert.

### Known Limitations

- Ohne Herdr läuft die Kette im Auto-Modus bei großem Kontext weiter; Ausgleich sind Teilagenten und die automatische Komprimierung von Claude Code. Grundsätzlich löst das Epic #649.
- Ein alter Befehlstext, der noch `CONTEXT_CUT` liest, verhält sich wie bisher; Plugin und Befehlstexte kommen gemeinsam aus einer Version.

Migration: keine. Tests: `tests/test_context_stop_658.py`; `tests/test_kontext_haushalt.py`, `tests/test_kontext_grundlast_557.py`, `tests/test_auftrag_551.py` um `CONTEXT_STOP` ergänzt und mit expliziter Autonomie.

## [4.22.0] - 2026-11-25

Die Plan-Seitenleiste zeigt unter der Freigabe- bzw. Ende-Zeile grob, wie lange es noch dauert; die Chat-Ausgabe bleibt unverändert (#655).

### Added

- **Countdown-Zeile in der Plan-Seitenleiste (#655):** neue pure Hilfsfunktion `_countdown_text` in `core/hooks/workflow.py`; `_plan_time_lines` setzt ihre Zeile direkt unter die Mittelzeile, die eingerückte Basiszeile bleibt die letzte Zeile des Zeit-Blocks.
- Nach der Freigabe eine Spanne aus `end_low`/`end_high` minus `now`, nach außen auf 5 Minuten gerundet: „Noch  ca. 30–75 Min“, bei gleichen Werten eine Zahl („Noch  ca. 45 Min“). Ab einer aufgerundeten Obergrenze von 120 Minuten in halben Stunden mit deutschem Komma („Noch  ca. 1,5–2,5 h“, „Noch  ca. 2 h“). Ist die Untergrenze erreicht, „Noch  bis ca. 45 Min“ bzw. „bis ca. 2 h“.
- Vor der Freigabe „Noch  ca. N Min bis Freigabe“ (kaufmännisch auf 5 Minuten gerundet, mindestens 5).
- Keine Zeile bei „Freigabe  wartet auf dich“, „Ende  offen“, ohne Vergleichsdaten, im Ist-Block (auch während der Auslieferung), bei abgebrochenem Workflow, wenn die Freigabe erreicht oder die Obergrenze überschritten ist. Die Zahl leitet sich aus den angezeigten Zeitpunkten ab und widerspricht der Uhrzeit-Zeile daher nie; die Anzeigezone (#637) ändert sie nicht. Fail-open im bestehenden `try/except`.
- `workflow.py estimate` (Chat-Ausgabe, `LINE=`) bleibt Zeichen für Zeichen gleich.

### Known Limitations

- In der Stundenform beginnt die Spanne frühestens bei 0,5 h, auch wenn die Schätzung weniger zulässt (Adversary F001).
- Der Countdown springt: `end_low`/`end_high` stehen auf Viertelstunden, die Zahl läuft zwischen den Sprüngen der Ende-Spanne herunter und springt, wenn die Schätzung neu rechnet. Gewollt: ein grober Wert, kein Sekundenzähler.
- Schmaler Pane (#643): unterhalb von 34 Zeichen Breite bricht die Zeile um (z. B. „Noch  ca. 45 Min bis“ / „  Freigabe“); die Zahl bleibt vollständig.
- Nach überschrittener Schätzung (Obergrenze ≤ jetzt) zeigt der Plan keine Zeile statt einer negativen Zahl; die Ende-Zeile bleibt stehen.
- Keine Sekunden und keine Prozentzahl; die Zuverlässigkeit steht weiter in der Basiszeile.
- Wirkt in Konsumentenprojekten erst nach dem Plugin-Update.

Migration: keine. Tests: `tests/test_countdown_655.py`; `tests/test_zeitschaetzung_620.py` um die Countdown-Zeile ergänzt.

## [4.21.1] - 2026-11-25

Auto-/clear greift auch, wenn die Kontext-Schwelle eine Sitzung mitten in einer Phase beendet; die Grenze erkennt jetzt der Stop-Hook selbst statt des Modells (#598).

### Fixed

- **#598 (Auto-/clear beim Kontext-Schnitt mitten in der Phase):** `herdr_bridge.maybe_auto_clear` startete nur mit Grenz-Vermerk `auto_clear_boundary`, den Phasenwechsel aus `AUTO_CLEAR_BOUNDARIES` oder `workflow.py autoclear` setzen; beim Kontext-Schnitt mitten in der Phase ruft das Modell Letzteres nicht auf, das Log meldete `skip: keine Grenze vermerkt` (Befund henemm-infra #515, `phase6_implement`, 151128 bzw. 149699 Token bei wirksamer Schwelle ~144k). Fehlt der Vermerk, gilt der Stop jetzt trotzdem als Grenze, wenn für die stoppende Sitzung der Kontext-Schnitt aktiv ist (dieselbe Bedingung wie `workflow.py context` → `CONTEXT_CUT=on`: `context_budget` an, Messung genau dieser `session_id` ohne Rückgriff auf fremde Messungen ≥ wirksame Schwelle, kein autarker Auftrag offen). Dann schreibt der Hook nach Klartext-Vorprüfung und Negativ-Marker den Vermerk für Phase und erwarteten Befehl (`workflow._record_auto_clear_boundary(name)` gibt ihn jetzt zurück) und läuft den normalen Pfad weiter. Unverändert: Fußzeile muss den erwarteten Befehl nennen, `MANUAL_COMMANDS`, `/clear` als Befehl, Runner-Aktivitätsprüfung; fail-open. Überbrückung bis Epic #649. Migration: keine. Tests: `tests/test_autoclear_kontextschnitt_598.py`.

## [4.21.0] - 2026-11-24

Jede Sitzung trägt sich beim Workflow-Start als Kommentar am Issue ein (Ort, Name, Beginn, Phase, Erreichbarkeit); ein zweiter Start auf demselben Issue bricht mit Klartext ab, auch über Rechner und Claude-Konten hinweg (#461).

### Added

- **Registrierung je Issue (#461):** neues Utility `core/hooks/issue_claim.py` (kein Hook). `workflow.py start` legt vor dem Schreiben der Workflow-Datei einen Kommentar mit Marker `openspec-claim v1` an (Status, Sitzung, Ort, Erreichbarkeit, Beginn in UTC, Phase; kein `@`, keine Pfade, keine Links), liest die Kommentare neu und lässt den frühesten gültigen Eintrag gewinnen (nur `authorAssociation == OWNER`, Status `aktiv`, offenes Issue; Gleichstand nach Kommentar-ID). Der Verlierer setzt seinen Eintrag auf `zurückgezogen`, bricht mit Exit 1 ohne Workflow-Datei ab und nennt Sitzung, Ort, Beginn und Erreichbarkeit des Gewinners. Ausweg `start <name> --uebernehmen` (fremder Eintrag wird `übernommen`).
- Ort: `CLAUDE_CODE_REMOTE=true` → „Cloud“, sonst `issue_claim.location_label`, ersatzweise „Mac“/„Linux-Rechner“; Erreichbarkeit „herdr“ (`HERDR_ENV=1`), in der Cloud „Sitzungsliste des Claude-Kontos, Antwort am Issue“, sonst „Terminal“.
- Kommentar-ID und Stand im Workflow-State unter `issue_claim` (überlebt `/clear` und `switch`). Phasenwechsel (`workflow.py phase`) tragen die Phase abgekoppelt per PATCH nach. Freigabe (`freigegeben`) bei `ship-status done|skipped` und `abandon`, nicht bei `complete`.
- Ohne `gh`, bei Fehler oder Zeitlimit (`issue_claim.timeout_seconds`, Standard 8 s je Aufruf): Start mit Warnung, `issue_claim.status=pending`; `switch`, `claim nachholen` oder der nächste Phasenwechsel holen nach. Fehler in `.claude/issue_claim.log`. Ohne Issue-Nummer: einzeilige Notiz, keine Registrierung.
- Neuer Befehl `workflow.py claim status|nachholen [<name>] [--uebernehmen]`: `status` zeigt die Einträge am Issue mit Alter und die offenen Pull Requests zum Issue, ändert nichts. `sessions` zeigt unter der Tabelle den Registrierungsstand je Workflow.
- Abschaltung: `issue_claim.enabled: false` oder `OPENSPEC_ISSUE_CLAIM=0`; `tests/conftest.py` setzt die Variable per autouse.
- Befehlstexte `/00-intake`, `/10-context`, `/80-workflow` nennen den Abbruch und `--uebernehmen`.

### Known Limitations

- Ein Start ohne Netz umgeht den Doppelstart-Schutz, bis nachgeholt wird; ein Konflikt beim Nachholen (`switch`, `claim nachholen`) bricht nicht ab, sondern warnt (Ausweg `claim nachholen <name> --uebernehmen`); beim abgekoppelten Nachholen im Phasenwechsel steht er nur im State und in `claim status`.
- Nur `workflow.py phase` trägt die Phase nach; die Freigabe über das Approval-Wort aktualisiert den Kommentar erst beim nächsten Phasenbefehl.
- Cloud-Sitzungen ohne `gh`/Token bekommen nur die Warnung; Nachweis in einer echten Cloud-Sitzung steht aus.

Migration: keine; laufende Workflows ohne Eintrag werden beim nächsten `switch` oder Phasenwechsel registriert. Ort je Rechner optional per `issue_claim.location_label` (lokal in `settings.local.json`). Tests: `tests/test_issue_claim_461.py`.

## [4.20.3] - 2026-11-24

bash_gate 1c: Befehle, die einen Symlink im eigenen Worktree selbst bearbeiten (rm, unlink, mv, touch -h, ln -sfn/-T, git rm/checkout/restore), werden nicht mehr als Schreibzugriff auf den Haupt-Ordner geblockt; Schreiben durch den Link blockt weiter (#435).

### Fixed

- **Symlink im eigenen Worktree kein Haupt-Ordner-Schreibzugriff (#435, Folge aus #417 F001):** Prüfung 1c (`_writes_main_repo`) löste jedes Schreibziel per `resolve()` vollständig auf; zeigte ein Link im eigenen Worktree in den Haupt-Ordner (typisch `node_modules`), blockten auch `rm L`, `mv L L.bak` oder `ln -sfn x L`, Ausweg nur „override“. Jetzt bestimmt `_link_acting_targets(seg)` je Segment die Tokens, die den Link selbst bearbeiten: `rm`/`unlink` alle Pfade, Quellen von `mv` und `git rm|mv|checkout|restore` (auch mit `git -C`), das `mv`-Ziel nur mit `-T`/`--no-target-directory`, `touch` nur mit `-h`/`--no-dereference`, das `ln`-Ziel nur mit `-n`/`-T`/`--no-dereference`/`--no-target-directory` (Kurzflags auch gruppiert, `-sfn`, `-ch`; Langformen exakt). Diese Tokens prüft 1c wie #473 F002 mit `_lexical_path` (Elternordner aufgelöst, letzter Bestandteil roh), aber nur, wenn das Token im Segment nicht zugleich Umleitungs- oder folgendes Schreibziel ist (`rm L > L` blockt; Vorkommen gezählt) und sein letzter Bestandteil ein normaler Name ist (`L/`, `L/.`, `..` bleiben aufgelöst). Steht ein `..` hinter einem Link (`link/../x`), gilt ebenfalls die volle Auflösung. Alles Übrige bleibt aufgelöst und blockt weiter: Umleitungen, `cp`, `install`, `tee`, `truncate`, `dd of=`, `sed -i`, `perl -i`, `touch` ohne `-h`, `mv`-Ziel ohne `-T`, `ln` ohne `-n`/`-T`, `rm L/a`. Ein Link, der selbst im Haupt-Ordner liegt, blockt bei `rm` weiter. Blockmeldung, Override, Fail-open und Prüfung 1b sind unverändert. Zielordner von `mv` erkennt das Gate in jeder Schreibweise (`-t D`, `-vt D`, `-tD`, `--target-directory[=]D` und Abkürzungen wie `--target-dir`, `--target`) und prüft `D/<name>` aufgelöst.

### Known Limitations

- **Abhängigkeits-Ordner (4c, #293):** Ein Link namens `node_modules`, `vendor`, `.venv` usw. bleibt durch die eigenständige Namensprüfung 4c bei `rm`/`unlink`/`mv` gesperrt; die Unterscheidung Link/Ordner dort ist #652.
- **`cd` über einen Link:** Nach `cd L/..` liegt die nachgeführte Basis im Haupt-Ordner (`_cd_bases` löst auf); ein folgendes `rm L` bleibt blockiert. Ausweg: Pfad ohne Umweg über den Link oder „override“.
- **Konservativ aufgelöst:** `sed -i`, `perl -i`, `truncate`, `dd of=` und unbekannte Schreibbefehle auf einen Link bleiben blockiert, auch wenn sie den Link nur ersetzen könnten; ebenso `rm -r L/` (BSD/macOS löscht dort den Inhalt des Ziels). Ausweg: „override“.
- **`mv`/`ln` mit Zielordner-Flag:** Sobald ein Zielordner-Flag möglich ist (jede Kurzflag-Gruppe mit `t`, jedes `--t…`), bekommt kein Token die Link-Rolle; alle bleiben aufgelöst wie vor #435 (`mv -t sub L` blockt). Ausweg: „override“. `cp`, `install` und `ln` erkennen gruppierte oder abgekürzte Zielordner-Flags (`ln -sft D x`, `cp --target-directory D x`) weiterhin nicht (Bestandslücke, nicht durch #435 entstanden).
- Kein Sandbox-Ersatz (`python -c`, `eval`, Skripte, #416); wirkt in Konsumentenprojekten erst nach dem Plugin-Update.

Migration: keine. Tests: `tests/test_bash_gate_symlink_parent_435.py`.

## [4.20.2] - 2026-11-24

Ein Rücksprung auf Analyse oder Spec verwirft das alte PO-Briefing: Danach ist wieder `/30-write-spec` dran, und die Auto-Freigabe gibt eine widerlegte Spec nicht erneut frei (#647, #648, Schnitt 2 von Epic #649).

### Fixed

- **Rücksprung verwirft die Freigabe-Grundlage (#647, #648):** `workflow.py phase` auf ein Ziel vor `phase4_approved` ließ `po_briefing` stehen; `next_step()` meldete deshalb die (Auto-)Freigabe statt `/30-write-spec`, und `auto-approve` hätte eine unveränderte, widerlegte Spec mit dem alten grünen Briefing erneut freigegeben. Jetzt verschiebt `_reset_approvals_on_backstep` ein vorhandenes Briefing nach `po_briefing_history` (`entry`, `reason` „backstep <von>-><nach>“, `at` in UTC; höchstens 5 Einträge, älteste fallen weg) und setzt `spec_rework`. In `phase3_spec` meldet `next_step()` bei gesetztem Flag `/30-write-spec` (Fußzeile `/30-write-spec #N`); `auto-approve` liefert `human`. `set-briefing` und die Spec-Freigabe löschen das Flag, die Freigabe auf jedem Weg (`phase_listener`, `workflow.py phase`, Auto-Freigabe), weil `record_transition` es bei jedem Ziel ab `phase4_approved` entfernt. Ohne vorheriges Briefing (Fast Track, Kill-Switch), bei Vorwärtswechseln und bei Rücksprüngen auf Ziele ab `phase4_approved` bleibt alles wie bisher. `po_briefing_history` und `spec_rework` sind per `set-field` gesperrt. `/30-write-spec` sagt, dass nach einem Rücksprung ein neues Briefing Pflicht ist.
- **`endstate <N>` bevorzugt den aktiven Workflow:** Bei mehreren laufenden Treffern derselben Nummer gewann der alphabetisch erste, oft ein abgeschlossener Vorgänger. Die Rangfolge in `_deploy_status_target` (auch für `deploy-status`/`ship-status` mit Nummer) ist jetzt: exakter Name, aktiver Workflow, nicht `phase8_complete`, jüngster nach Änderungszeit; ohne aktiven Workflow bricht die Auflösung nicht ab, das Archiv bleibt unverändert.

Migration: keine; Workflows, die vor dieser Fassung zurückgesprungen sind, behalten das bisherige Verhalten. Tests: `tests/test_ruecksprung_briefing_647.py`.

## [4.20.1] - 2026-11-24

Der Zeitblock im Plan friert beim Eintritt in Phase 8 nicht mehr ein: Solange ausgeliefert wird, zeigt er, seit wann, und erst danach das Ende (#645).

### Fixed

- **Zeitblock während der Auslieferung (#645):** Der Ist-Block im Plan-Pane zeigte ab `phase8_complete` „Start · Dauer · Ende“ mit dem Phase-8-Eintritt als Ende, obwohl die Auslieferung (`ship_status` `open`/`running`/`failed`) noch lief; „Ende 09:03“ las sich wie ein Fertig-Zeitpunkt. Jetzt steht während der Auslieferung „Start  HH:MM“, „Ausliefern  seit HH:MM (<Dauer>)“ mit laufender Wanduhr-Dauer und „Ende  offen“, ohne „Dauer“-Zeile. Der Beginn ist der `entered_at` des letzten `phase8_complete`-Eintrags im `phase_log` (neuer Helfer `_ship_start`, Rückfall: Ende aus `_finished_span`), nie `ship_at`, das bei jedem `running` überschrieben wird. Bei `done`/`skipped` mit gültigem `ship_at` nicht vor dem Start ist `ship_at` das Ende, „Dauer“ und Arbeitszeit-/Gesamt-Logik (#628) wie bisher. Ohne `ship_status` oder ohne lesbares `ship_at` bleibt die Ausgabe unverändert; `_finished_span` und die Retro-Zeile „Schätzung vs. Ist“ messen weiter bis Phase 8, Anzeigezone (#637) und Umbruch (#642) gelten auch für die neue Zeile. Migration: keine. Tests: `tests/test_plan_zeit_auslieferung_645.py`.

## [4.20.0] - 2026-11-21

Verlässliche Zeitschätzung im Plan: nur noch aus Workflows mit gemessener Arbeitszeit, vor der Spec-Freigabe nur deren ungefährer Zeitpunkt, danach eine Ende-Spanne auf Viertelstunden, die 80 % der Vergleichs-Workflows abdeckt (#642).

### Changed

- **Zeitschätzung verlässlich statt früh (#642):** Die Vergleichsgruppe besteht nur noch aus Archiv-Workflows mit Aktivitätsdatei (`_archive_phase_entry` markiert sie `clean`); Alt-Workflows, deren `phase_log` Nacht und Pausen als Arbeit zählt, verzerren die Spanne nicht mehr. Ohne genug solche Workflows zeigt der Plan „Ende  offen“ und „zu wenig Vergleichsdaten“, die Startwerte `time_estimate.defaults` werden nicht mehr angezeigt (Schlüssel bleibt gültig). Vor `phase4_approved` steht nur „Start“ und „Freigabe  ca. HH:MM“ (Median der Restarbeit bis einschließlich `phase3_spec`, nächste Viertelstunde) bzw. „Freigabe  wartet auf dich“; ab der Freigabe „Ende  ca. A–B“ aus den Quantilen, neuer Standard `quantiles: [0.1, 0.9]`, A auf die Viertelstunde ab-, B aufgerundet (in der Anzeigezone), bei A = B eine Uhrzeit. Die „Dauer“-Zeile und der Zusatz „+ Wartezeit auf dich“ entfallen in der Prognose; die Basis steht in einer eigenen Zeile, „P % sicher, aus N Workflows“ erst ab 10 Vergleichen und mit nachgemessener Leave-one-out-Trefferquote (`_measured_hit_rate`). Der Zeitblock wird im schmalen Pane umbrochen statt gekappt. `workflow.py estimate`: `ESTIMATE_APPROVAL` vor der Freigabe, Minuten und `ESTIMATE_END_*` nur mit Ende-Spanne, `ESTIMATE_BASIS=none` ohne Daten, `LINE=` im Format des Plans. Der Ist-Block fertiger Workflows bleibt unverändert. Migration: keine (wer `quantiles` selbst gesetzt hat, behält seinen Wert). Tests: `tests/test_zeitschaetzung_642.py`, angepasst `tests/test_zeitschaetzung_620.py`, `tests/test_arbeitszeit_628.py`, `tests/test_anzeige_zeitzone_637.py`.

## [4.19.0] - 2026-11-21

Schnellere Auslieferung: Die Testsuite läuft parallel auf allen Kernen, und ein allein veröffentlichtes Issue braucht nur noch einen Testlauf bis zur Version (#640).

### Changed

- **Parallele Testsuite und Versions-Bump im Fix-PR bei Einzel-Auslieferung (#640):** Der Job `tests` in `ci.yml` installiert `pytest-xdist` und startet die Suite mit `python3 -m pytest tests/ -q -n auto` (lokal gemessen 192 s statt 708 s seriell). Die Rückfall-Suite des Release-Wächters baut ihr Kommando über `build_suite_command(xdist_available())` in `scripts/release_check.py`: mit installiertem Plugin parallel, ohne wie bisher seriell; `release.yml` installiert `pytest-xdist` mit. Neue Regel (`docs/arbeitsweise.md`, `CLAUDE.md`, `/60-validate`): Wird ein Issue allein und sofort veröffentlicht, enthält sein PR den Versions-Bump selbst; der Tested-Nachweis aus #633 greift dann unverändert und `release.yml` veröffentlicht ohne zweite Suite. Ein getrennter Release-PR bleibt nur beim Bündeln mehrerer Issues. Migration: keine. Tests: `tests/test_auslieferung_schneller_640.py`.

## [4.18.1] - 2026-11-21

Uhrzeiten im Plan in deutscher Zeit, auch auf Servern mit Weltzeit; einstellbar über `time_estimate.display_timezone` (#637).

### Fixed

- **Uhrzeiten der Zeitschätzung in deutscher Zeit (#637):** Auf Servern in UTC zeigten Plan-Pane und `workflow.py estimate` Start und Ende eine Stunde (im Sommer zwei) zu früh. Neue Einstellung `time_estimate.display_timezone` (IANA-Name, Standard `Europe/Berlin`; `local` = Systemzone wie bisher, ungültiger Name fällt ohne Fehler auf die Systemzone zurück). Umgerechnet wird nur die Anzeige (`Start`/`Ende`, `ESTIMATE_START`/`ESTIMATE_END_*` mit Zonen-Offset, „Ende ca.“ in `LINE=`), „heute“ gilt in der Anzeigezone; gespeicherte Zeitstempel bleiben unverändert.

## [4.18.0] - 2026-11-21

Veröffentlichung ohne doppelte Testrunde: Ist der Stand im Pull Request schon grün getestet und unverändert, setzt der Release Version und Notiz in rund einer Minute statt nach einer erneuten vollen Suite (#633).

### Changed

- **Release ohne Doppeltest (#633):** Nach dem Merge eines Release-PRs wiederholte `release.yml` die volle Testsuite (rund 11 min), obwohl derselbe Stand im PR schon grün war. Der neue Modus `release_check.py --tested-proof <sha>` weist nach, dass der veröffentlichte Baum exakt der im PR getestete ist: genau ein gemergter PR mit diesem Merge-Commit, jeder Check-Run `tests` auf dessen Head abgeschlossen und erfolgreich, und gleiche Baum-SHAs von PR-Head (per `git fetch origin refs/pull/<N>/head`) und Merge-Commit. Er druckt genau `PROOF=yes|no` und `REASON=…`, Exit immer 0; jeder Fehler (kein `gh`, kein Token, unlesbare Antwort, gescheiterter Fetch) ergibt `PROOF=no`. `release.yml` führt bei `yes` nur `release_check.py --no-tests` aus, sonst wie bisher die volle Suite; alle inhaltlichen Prüfungen (Branch, Arbeitsbaum, Abgleich, Version, README, CLAUDE.md, Tag, Skills, Cloud-Hooks, Cloud-Agenten) laufen in beiden Fällen. Neue Berechtigungen `checks: read` und `pull-requests: read`. Migration: keine. Tests: `tests/test_release_tested_proof_633.py`.

## [4.17.0] - 2026-11-21

Zeitschätzung zählt nur Arbeitszeit: Wartezeit auf die Spec-Freigabe und Leerlauf fallen heraus, „+ Wartezeit auf dich“ nur bei ausstehender menschlicher Freigabe (#628).

### Changed

- **Zeitschätzung zeigt nur Arbeitszeit (#628):** Spannen wie „1 h 43 min–8 h 37 min“ entstanden, weil die Wanduhr die Nacht und das Warten auf die Spec-Freigabe mitzählte. Jetzt wird die Wartezeit auf eine menschliche Freigabe (`po_briefing.created` bis zum Übergang nach `phase4_approved` mit `trigger: approval`) von den Phasendauern abgezogen, und der Session-Heartbeat zählt im fälligen Throttle-Zweig Aktivminuten je Phase in eine eigene Datei `.claude/workflows/_activity/<workflow>.json` (nie ins Workflow-JSON); Lücken über `time_estimate.idle_gap_min` (Standard 15) zählen als Leerlauf. Archiv-Einträge und laufende Workflows nutzen die Aktivminuten, sonst `phase_log` abzüglich Wartezeit. Wartet eine Spec auf „approved“ oder (Modus manual) die Implementierung auf „go“, steht hinter der Dauer „ + Wartezeit auf dich“, und `workflow.py estimate` gibt `ESTIMATE_WAITING=po` aus. Fertige Workflows zeigen die Arbeitszeit und, wenn abweichend, die Gesamtzeit in Klammern. Reine Anzeige, fail-open, kein Gate. Migration: keine. Tests: `tests/test_arbeitszeit_628.py`.

## [4.16.0] - 2026-11-21

Zeitschätzung: Intake nennt zu Beginn eine Dauer-Spanne mit voraussichtlichem Ende, der Plan-Pane zeigt Start, Dauer und Ende und lernt aus abgeschlossenen Workflows (#620). Dazu dürfen reine Anzeige-Abschnitte der Config ohne Override geändert werden, damit autarke Aufträge nicht mehr daran hängen bleiben (#622).

### Added

- **Zeitschätzung im Intake und Plan-Pane (#620):** Zu Beginn eines Workflows nennt `/00-intake` jetzt eine grobe Dauer als Spanne mit voraussichtlichem Ende, z.B. „Grobe Schätzung: 1 h 10 min–2 h 30 min, Ende ca. 15:40–17:00 (aus 7 Workflows)“. Der Plan-Pane zeigt unter den Schritten `Start`, `Dauer ca.` und `Ende ca.`; das Ende wird je Runde mit der Uhr und dem Fortschritt neu berechnet. Grundlage sind die abgeschlossenen Workflows im Archiv (`phase_log`): Je Vergleichs-Workflow zählt die Restdauer ab der aktuellen Phase, die Spanne sind die Quantile 0.25/0.75, verglichen wird zuerst mit Workflows derselben Score-Stufe, sonst desselben Typs. Mit jeder Phase wird die Spanne enger, mit jedem archivierten Workflow beruht sie auf mehr Messpunkten; mit weniger als drei passenden Workflows gelten Startwerte (Anzeige „(Startwert)“). Abgeschlossene Workflows zeigen tatsächlichen Start, Ende und Dauer. Neu: `workflow.py start … --score N` (speichert `intake_score` und die Anfangsschätzung `estimate_initial`), `workflow.py estimate` (KEY=value-Zeilen, Exit immer 0), in `workflow.py retro` die Zeile „Schätzung vs. Ist“. Reine Anzeige, kein Gate; jeder Fehler ergibt keine Zeit-Zeilen. Einstellungen und Kill-Switch in `config.yaml` → `time_estimate` (`enabled: false` schaltet ab). Migration: keine. Tests: `tests/test_zeitschaetzung_620.py`.

### Changed

- **Anzeige-Abschnitte der Config ohne Override (#622):** Ein autarker Auftrag blieb in #620 am Config-Schutz (#473) hängen, weil er den neuen Anzeige-Abschnitt `time_estimate` in die wirksame `config.yaml` eintrug — obwohl der kein Gate berührt. Jetzt lässt `edit_gate.py` (Prüfung 0a) Edit, Write und MultiEdit auf die bereits wirksame Config ohne Override zu, wenn sich nur die reinen Anzeige-Abschnitte ändern: `next_suggestion` und `time_estimate` dürfen dazukommen, sich ändern oder wegfallen. Die Liste steht fest in `config_loader.DISPLAY_ONLY_CONFIG_KEYS` und wächst nur per Code-Änderung; ein beliebiger neuer Abschnitt könnte ein Gate abschalten, und `herdr`, `autonomy`, `auftrag` und `context_budget` steuern Abläufe. Die neue Prüfung `config_loader.display_only_change` liest beide Fassungen streng (doppelte Schlüssel auf jeder Ebene und YAML-Aliase werden abgelehnt) und vergleicht alle übrigen Abschnitte typgenau (`1` ist nicht `true`, `"true"` ist nicht `true`). Jeder Zweifel bleibt gesperrt wie bisher: unlesbares YAML, zu große Datei, zu viele Edits, Zeitlimit, nicht anwendbarer Edit, und eine Root-`config.yaml`, die danach keinen Plugin-Block mehr hätte. Unverändert gesperrt bleiben Bash-Schreibzugriffe auf die Config, das Anlegen einer vorrangigen Config, eine App-`config.yaml` ohne Plugin-Block und `~/.claude/settings*.json`; „override“ wirkt wie bisher. `/00-intake` und `/30-write-spec` weisen die Planung an, bei autarken Aufträgen keine Schritte einzuplanen, die ein Override brauchen, und Änderungen an der wirksamen Gate-Config zu vermeiden. Migration: keine. Tests: `tests/test_config_additiv_622.py`.

## [4.15.0] - 2026-11-19

Neue Erwähnungs-Sperre: Texte, die Claude per `gh` auf GitHub veröffentlicht, dürfen keine nackte Erwähnung (`@name` außerhalb von Code-Angaben) mehr enthalten, damit keine fremden Personen ungewollt benachrichtigt werden (#617). Migration: keine; gewollte Erwähnungen in `mention_guard.allowed_users`, abschalten per `OPENSPEC_MENTION_GUARD=0`. Konsumenten erhalten die Fassung per `claude plugin update agent-os-openspec@henemm-private`; der neue Hook wirkt nach einem Neustart von Claude Code.

### Added

- **Erwähnungs-Sperre (#617):** Neuer PreToolUse-Hook `core/hooks/mention_guard.py` (in `hooks/hooks.json` unter Bash zwischen `secrets_guard.py` und `bash_gate.py`) blockt gh-Befehle, deren veröffentlichter Text ein nacktes `@name` enthält (Exit 2, Meldung nennt die Namen und den Ausweg: in Backticks setzen oder das `@` weglassen). Anlass: Sitzungen haben Oberflächentexte mit `@name` in Issue-Kommentare übernommen, GitHub hat daraufhin wiederholt eine fremde Person benachrichtigt. Geprüft werden nur veröffentlichende Befehle: `gh issue|pr create|comment|edit|close|reopen|review|merge`, `gh release create|edit` und `gh api` nur, wenn es schreibt (Methode POST/PATCH/PUT/DELETE oder Felder `-f/-F/--field/--raw-field/--input` ohne `-X GET`, wie gh selbst entscheidet), auch hinter Zuweisungen, Pfaden (`/usr/bin/gh`), `-R/--repo`, `bash -c`/`sh -c`, `timeout`, `nice`, `xargs`, `sudo` und `env`. Durchsucht wird der ganze Befehl samt Heredocs (die `--body-file` oft erst schreiben) und existierende Dateien aus `--body-file`, `-F <datei>`, `--input`, `-F feld=@datei`, `$(cat <datei>)`, `$(< <datei>)`, `< <datei>` und `cat <datei> | gh … --body-file -` (je höchstens 1 MB, relative Pfade gegen das `cwd` der Payload); Ausdrücke hinter `--jq`/`-q`/`--template` (bei `gh api` auch `-t`) zählen nicht als Text, Befehle über 200 KB werden nicht geprüft (Laufzeitgrenze). Erkennung wie bei GitHub (Namen enden nie auf `-`, höchstens 39 Zeichen); kein Treffer bei Code in Backticks und Codeblöcken, E-Mail-Adressen, Paketnamen (`@scope/paket`) und Shell-Formen (`"$@"`, `${a[@]}`). Gewollte Erwähnungen in `mention_guard.allowed_users` (Groß-/Kleinschreibung egal); fail-open bei jedem Fehler. Standardwerte in `config.yaml`, Cloud-Hooks-Block in `.claude/settings.json` nachgezogen. Migration: keine; abschalten per `mention_guard.enabled: false` oder Umgebungsvariable `OPENSPEC_MENTION_GUARD=0`. Tests: `tests/test_mention_guard_617.py`.

## [4.14.0] - 2026-11-16

Parallele Sitzungen eines Projekts haben jetzt jede ihren eigenen Backlog: Ein Mehr-Issue-Auftrag gehört der Sitzung, die ihn anlegt, und der Vorschlag nach „fertig“ setzt in herdr das Epic aus dem Workspace-Namen fort, statt irgendein wichtiges Issue zu nennen (#613, #610). Migration: keine Handarbeit; ein alter Auftrag ohne Sitzung wird von der einzigen laufenden Sitzung still weitergeführt, laufen mehrere, übernimmt ihn eine per `workflow.py queue claim`. Konsumenten erhalten die Fassung per `claude plugin update agent-os-openspec@henemm-private`; die neuen Hook-Fassungen wirken nach einem Neustart von Claude Code.

### Changed

- **Auftrag je Sitzung (#613):** `.claude/auftrag.json` galt projektweit; Banner, Statushinweis, `endstate`-Kette und `queue` lasen ihn in jeder Sitzung, am 16.11.2026 schlugen drei herdr-Sitzungen `/00-intake #3048` vor, das eine vierte schon bearbeitete. Neu bindet `hook_utils.auftrag_owner_key()` den Auftrag an die Sitzung: `herdr-<HERDR_WORKSPACE_ID>` (überdauert `/clear` und Neustarts), ersatzweise `session-<CLAUDE_CODE_SESSION_ID>`. Mit Kennung liegt er in `<Haupt-Repo>/.claude/auftrag/<key>.json` (Ordner mit eigener `.gitignore` `*`, damit Konsumenten-Projekte keinen neuen ungetrackten Ordner sehen) samt Vermerk `owner: {key, pid, boot}`; keine Sitzung kann einen fremden Auftrag lesen, abhaken, überschreiben oder leeren. Ohne jede Kennung bleibt alles wie bisher (`.claude/auftrag.json`, Ausgabe von `queue` byte-gleich). `/clear` vergibt eine neue Sitzungs-Id, der Claude-Prozess bleibt: eine `session-*`-Datei mit gleichem `CLAUDE_PID` (und passender Boot-Id) gilt als eigene und zieht beim nächsten Schreiben unter den neuen Schlüssel um. `queue` gibt mit Kennung zusätzlich `OWNER=<key>` aus; `queue clear` löscht nur den eigenen Auftrag.
- **Alter Auftrag ohne Sitzung — Entscheidung (#613):** Eine besitzerlose `.claude/auftrag.json` aus früheren Fassungen und der Auftrag einer Sitzung, deren Claude-Prozess endete, heißen „verwaist“. Niemand kann sagen, welcher Sitzung sie gehören; sie allen zu zeigen ist genau der Fehler aus #613, sie einer beliebigen Sitzung zuzuschlagen wäre geraten. Deshalb: Läuft laut Session-Register keine andere Claude-Sitzung im Projekt, liest die einzige Sitzung den neuesten verwaisten Auftrag als ihren und übernimmt ihn beim nächsten Schreiben (Einzelbetrieb und Neustart ohne herdr verhalten sich wie bisher). Laufen weitere Sitzungen, sieht keine ihn als „nächstes Issue“ (Banner, Statushinweis, Kette, `endstate`); `queue` nennt ihn nur als `ALTAUFTRAG=<Nummern>` mit Hinweis, und `queue claim` übernimmt ihn ausdrücklich (fehlende Nummern hinten, `autark`/`note`/`spur` nur, wo der eigene Auftrag leer ist) und löscht die Quelle.
- **Vorschlag aus dem Sitzungs-Epic (#610):** Nach #3003 (Kind von #2913) schlug `endstate` per `SUGGEST_SOURCE=priority` das fachfremde #2221 vor, obwohl die Sitzung im Workspace `C · #2913 Einstellungen neu` lief. Neu liest `herdr_bridge.session_scope()` per `herdr workspace list` den eigenen Eintrag (`workspace_id == $HERDR_WORKSPACE_ID`): die erste `#N` im Label ist das Sitzungs-Epic, die `#N` im Token `wf` aller anderen Workspaces sind belegt (`parse_session_scope`, pure). `next_suggestion.fetch(..., scope=)` holt dann `issues/N/sub_issues` (Kinder mit offenen Unter-Issues eine Ebene tief), `choose` schlägt nur das erste freie offene Kind in der Reihenfolge der Sub-Issue-Liste vor (danach „Teil von #N“ im Text, nach Nummer) — nie ein Issue außerhalb, nie ein belegtes. Ist keines frei, nennt die ✅-Zeile keine Nummer, und `endstate` gibt `SUGGEST_SOURCE=epic-leer`, `SUGGEST_EPIC=N` und einen Hinweis aufs Abschlusskriterium aus — kein globaler Prioritätsvorschlag als Ersatz. Ohne herdr oder ohne `#N` im Namen bleibt die Rangfolge aus #589/#591, belegte Issues fallen aber auch dort weg. Der Vorschlags-Cache trägt den Workspace und gilt nur für ihn. Ohne herdr bleibt alles wie bisher; in einer herdr-Sitzung, deren Workspace-Liste nicht lesbar ist (Zeitlimit 3 s), gibt es lieber keinen Vorschlag als einen außerhalb des Epics. Ein Sitzungs-Auftrag ohne bekannte Prozess-Id gilt nie als verwaist. Der projekteigene Befehl `/next-ticket` (gregor_zwanzig) liegt nicht in diesem Repo. Tests: `tests/test_sitzungs_backlog_613_610.py`.

## [4.13.0] - 2026-11-15

Der Plan-Pane sagt oben, worum es geht, und unten die Wahrheit: Im Kopf stehen der volle Issue-Titel und darunter „Problem: …“ / „Ziel: …“ aus dem Issue-Text; die Auslieferung (Commit, Push, PR, CI, Merge) ist ein eigener Schritt, der erst nach dem Merge abgehakt wird — bisher zeigte der Plan „✔ 8 Fertig / ✅ Erledigt“, sobald `phase8_complete` fiel, also noch vor Push, PR und CI. Migration: keine; alte archivierte Workflows ohne Marker bleiben ✅. Konsumenten erhalten die Fassung per `claude plugin update agent-os-openspec@henemm-private`.

### Added

- **Issue-Kurzfassung im Plan-Kopf (Plan-Pane, Herdr):** Der Kopf zeigte nur sechs Wörter des Issue-Titels („Paket F: Profile (Vorlieben je Pers…“). Neu holt `workflow.py` Titel UND Text des Issues in einem `gh api`-Aufruf (`repos/{owner}/{repo}/issues/N`, JSON; reine Textantwort zählt weiter als Titel), speichert den vollen Titel in `.claude/issue_titles.json` (bis 24 Wörter) und eine Kurzfassung in `.claude/issue_briefs.json`. `extract_issue_brief(title, body)` (pure) entfernt HTML-Kommentare, Code-Blöcke, Bilder, Link-Syntax, Fett-Marker und Checkboxen, zerlegt den Text an Markdown-Überschriften, fetten Zeilen (`**Problem:**`) und `Schlüssel:`-Zeilen und wählt den ersten Abschnitt mit einer Problem-Überschrift (Problem, Bug, Beschreibung, Motivation, Kontext, Ist-Zustand, Summary, Description, Current behavior …) und den ersten mit einer Ziel-Überschrift (Ziel, Soll, Lösung, Erwartet, Expected, Goal, Solution, Akzeptanz, Definition of Done …); ohne passende Überschrift gilt der Einstieg bzw. der erste Absatz als Problem. Listen werden mit „; “ verbunden, jeder Absatz endet nach spätestens 260 Zeichen mit „…“. `render_plan` bricht Titel (max. 3 Zeilen) und Absätze (max. 5 Zeilen je Absatz, dann „…“) an der Pane-Breite um statt zu kappen: `Workflow #N` / Name / Titel / Leerzeile / `Problem: …` / `Ziel: …` / Leerzeile / Schritte. Ohne Kurzfassung ist die Ausgabe unverändert. Watcher und `start` holen die Kurzfassung einmal nach, auch wenn ein alter Sechs-Wort-Titel schon im Cache steht. Neu `workflow.py issue-brief <N>` (`ISSUE=`, `TITLE=`, `PROBLEM=`, `ZIEL=`, `SOURCE=issue|manual|none`, Exit immer 0), `issue-brief <N> --problem "…" --ziel "…"` setzt eine handgeschriebene Fassung, die das Issue nicht mehr überschreibt, `--auto` liest wieder aus dem Issue; `/00-intake` Schritt 1c prüft die Fassung und ergänzt sie bei Bedarf in Alltagssprache. `issue-title` liefert jetzt den vollen Titel.
- **Auslieferung als eigener Plan-Schritt (`ship_status`):** `phase phase8_complete` und `complete` vermerken `ship_status: open` (nicht bei `no_build_reason`/`abandoned`; ein vorhandener Marker bleibt). Der Plan zeigt vor Phase 8 „○ Ausliefern“ (Schritt 8 heißt dann „Code fertig“), ab Phase 8 `▶ Ausliefern  (offen)`, `(läuft)`, `✔ Ausliefern`, `✘ Ausliefern  (fehlgeschlagen)` oder `○ Ausliefern  (entfällt)`; mit `deploy:`-Config folgt Deploy erst nach der Auslieferung. `end_state` kennt den Schritt vor dem Deploy: `open` → `⏳ Läuft noch: die Auslieferung von #N (Commit, PR, CI, Merge)` im Auto-Modus, sonst `❗ Du: Sichern freigeben — der Code von #N ist fertig, Commit und Auslieferung stehen noch aus`; `running` → `⏳ … die Auslieferung von #N (<Note>)`; `failed` → `❗ Du: /60-validate #N — Auslieferung fehlgeschlagen (<Note>), bitte neu anstoßen` (gewinnt wie ein fehlgeschlagener Deploy gegen `waiting_on`); `done` → `✅ Erledigt: #N ist fertig und ausgeliefert` bzw. die Deploy-Logik aus #510/#550; `skipped` → wie bisher. Ein nächstes Issue aus dem Auftrag (#551) kommt erst nach der Auslieferung. `queue_end_args` liefert dafür `auto_mode` (Autonomie `auto`, fail-open False), `end_state(..., auto_mode=False)`. Neu `workflow.py ship-status <running|done|failed|skipped> [<N|name>] [--note <Text>]` (schreibt `ship_status`/`ship_at`/`ship_note` atomar, meldet an die Seitenleiste; ohne Nummer der aktive Workflow, ersatzweise der jüngste archivierte mit offener Auslieferung — `complete` archiviert, bevor CI und Merge durch sind), `endstate` gibt zusätzlich `SHIP_STATUS=` aus, Rücksprung vor Phase 8 verwirft die Marker wie `deploy_*`. `scripts/ship.py` meldet die Stände selbst (`running` vor dem Push und je PR/CI-Stand, `done` nach dem Merge, `failed` bei Push-Fehler, fehlendem PR, roter CI, Konflikt oder abgelehntem Merge; ohne `workflow.py` neben sich ein No-op). Die Herdr-Seitenleiste zeigt in Phase 8 mit offener Auslieferung `step=SHIP` und den passenden `state` statt zu leeren. `/60-validate` Step 4 und „Abschluss“ erklären den Schritt und die Handmeldung. Tests: `tests/test_plan_kopf_und_auslieferung_4130.py`.

## [4.12.2] - 2026-11-14

Der Adversary-Nachweis erkennt jetzt auch Dateien, deren Pfad ein Leerzeichen enthält (etwa `Meditationstimer iOS/…`). Bisher wurde so eine Datei beim Stempeln übersprungen, und der Wechsel in die Validierung blieb mit „nicht zitiert und gehasht“ stehen (#606). Migration: keine. Konsumenten erhalten die Fassung per `claude plugin update agent-os-openspec@henemm-private`.

### Fixed

- **`Code reference:` mit Leerzeichen im Pfad (#606):** `adversary_dialog.py` las aus einer `Code reference:`-Zeile nur das erste Token. `Code reference: Meditationstimer iOS/CalendarView.swift:127` ergab den Pfad `Meditationstimer`, `stamp` übersprang die Datei, und der Wechsel nach phase7_validate blockierte mit „nicht zitiert und gehasht“. Neu liest `_code_ref_path` die ganze Zeile: in Backticks gilt der ganze Inhalt als Pfad (Zeilenangabe wird abgetrennt); sonst darf er mit Zeilenangabe (`:<zeile>`, auch Bereiche und Listen) einzelne Leerzeichen enthalten, Folgetext wie ` — Erklärung`, ` (funktion)`, `, b.py:3`, ` und b.py:3` oder ein abschließendes `;` gehört nicht zum Pfad; ohne Zeilenangabe gilt wie bisher das erste Token. Gegen 26.757 reale `Code reference:`-Zeilen aus Konsumenten-Artefakten geprüft: geändert haben sich nur der Leerzeichen-Pfad und zwei Fälle mit angehängtem `;`. Migration: keine. Tests: `tests/test_code_ref_leerzeichen_606.py`.

## [4.12.1] - 2026-11-13

Der Auto-Modus mit automatischem `/clear` bleibt an Phasengrenzen nicht mehr stehen, wenn eine Abschlussantwort einmal zurückgewiesen und neu geschrieben wird. Das galt bisher in jeder Phase. Jetzt gilt: Das neueste saubere Antwortende startet die Übergabe, und erledigt ist sie erst, wenn wirklich getippt wurde. Die Abschlusstexte der Phasen-Befehle enthalten keine Git-Wörter mehr, ein Test hält das so (#597). Migration: keine. Wichtig: Die neue Prüflogik wirkt erst nach einem Neustart von Claude Code (#599). Konsumenten erhalten die Fassung per `claude plugin update agent-os-openspec@henemm-private`.

### Fixed

- **Auto-/clear übersteht zurückgewiesene Antworten (#597):** Wies ein anderer Stop-Hook (etwa die Klartext-Prüfung #582) die Abschlussantwort einmal zurück, blieb der Auto-Modus mit Herdr-Auto-/clear an der Phasengrenze stehen: `maybe_auto_clear` hatte den Grenz-Vermerk schon beim Start des Runners verbraucht und einen 10-Minuten-Once-Lock gesetzt, der Runner brach beim Folge-Stop ab („Claude arbeitet weiter“), und der Folge-Stop mit `stop_hook_active` verwarf die Grenze ausdrücklich. Neu gilt eine einzige Regel: Jedes saubere Antwortende darf die Übergabe starten, ein späteres ersetzt ein früheres, erledigt ist sie erst, wenn wirklich getippt wurde. Der Vermerk `auto_clear_boundary` ist das einzige Einmal-Token: der Runner nimmt ihn atomar unmittelbar vor dem Tippen von `/clear` (`_Runner._take_boundary`, `fcntl.flock` auf `<Projekt>/.claude/herdr_auto_clear.lock`, Vermerk muss zu `--phase`, `--command` und dem neuen `--boundary-at` passen); wer ihn nicht bekommt, tippt nicht („Grenze bereits vergeben“). Bricht ein Runner vor dem Abschicken von `/clear` ab, weil Claude weiterarbeitet, bleibt der Vermerk liegen bzw. wird zurückgelegt, sofern kein neuerer im State steht (Log-Zusatz „Grenze bleibt“); jeder andere Abbruch (Nutzer schreibt, Sitzung endet, Phase wechselt, Herdr-Fehler) verwirft den eigenen Vermerk, nach abgeschicktem `/clear` bleibt er verbraucht. Kein Verbrauch beim Spawn, kein Once-Lock (`herdr_auto_clear_state.json` entfällt), keine Sonderbehandlung von `stop_hook_active` mehr. Neu prüft `maybe_auto_clear` die Antwort vorab mit `klartext_gate.pruefe(payload)` (neue reine Funktion, `main` verhält sich unverändert): würde die Klartext-Prüfung zurückweisen, startet kein Runner (`skip: Klartext-Prüfung weist die Antwort zurück`), der Vermerk bleibt; Fehler der Vorprüfung gelten als „keine Treffer“. Zusätzlich sind die wörtlich ausgegebenen Abschlussblöcke und Fragen von `/40-tdd-red`, `/50-implement` und `/60-validate` ohne Git-Wörter („gesichert“, „Soll ich den Stand sichern?“). Berechtigungsdialog-Schutz (#506), `ctrl+u` zwischen Text und Enter und `/99-reset` bleiben unverändert. E2E-Skript: neues Szenario R (fremder Stop-Hook blockt einmal), D/Q/S an das neue Verhalten angepasst. Hinweis: die neue Hook-Logik greift erst nach einem Neustart von Claude Code, ein Plugin-Update in laufender Sitzung ändert nur Befehlstexte (#599). Migration: keine. Tests: `tests/test_autoclear_retry_597.py`, `tests/test_vorlagen_klartext_597.py`.

## [4.12.0] - 2026-11-13

Ist eine Aufgabe fertig, schlägt der Workflow jetzt die passende nächste vor: zuerst aus derselben Sammelaufgabe, dann aus demselben Meilenstein, derselben Spur (einer frei benannten Reihe zusammengehöriger Aufgaben), dann verwandte und zuletzt die wichtigste offene Aufgabe; bei einem autarken Auftrag läuft Claude auf derselben Linie selbst weiter (#589, #591). In Cloud-Sitzungen starten die Framework-Agenten wie der Prüfer oder der Briefing-Schreiber jetzt mit ihrem eigenen Modell statt als allgemeiner Agent mit Opus (#577). Ein neues Werkzeug zeigt, wofür die Token draufgehen: je Tätigkeit wie Lesen, Schreiben, Tests oder Teilagenten und je Kontextgröße (#535). Migration: Plugin-Konsumenten mit Cloud-Sitzungen führen `setup.py <projekt> --cloud-gates` (oder `--update`) einmal aus und committen `.claude/agents/`; sonst keine. Konsumenten erhalten die Fassung per `claude plugin update agent-os-openspec@henemm-private`.

### Added

- **Spur für den Vorschlag nach „fertig“ (#591):** Ein Auftrag kann jetzt eine Spur tragen, einen kurzen Namen für eine Reihe zusammengehöriger Aufgaben (Feld `spur` in `.claude/auftrag.json`; Namensregel `hook_utils.normalize_spur`: `a-z`, `0-9`, `-`, höchstens 40 Zeichen, ein führendes `spur:` wird abgeschnitten). Setzen per `workflow.py queue add <N...> --spur <name>` oder `workflow.py spur <name>` (legt bei Bedarf einen Auftrag mit leerer Liste an), leeren per `workflow.py spur --clear`, anzeigen per `workflow.py spur` bzw. neue Zeile `SPUR=<name>|none` in `workflow.py queue`; ungültiger Name ergibt Exit 1 mit Usage, ohne zu schreiben. In GitHub heißt das Label dazu `spur:<name>`. Der Vorschlag nach „fertig“ (`next_suggestion.choose`) bekommt die Stufe 3 „gleiche Spur“ (`SUGGEST_SOURCE=spur`): Rangfolge Epic, Meilenstein, Spur, verwandt, Priorität; der Label-Vergleich ist unabhängig von Groß-/Kleinschreibung, Ausschlüsse und Sortierung bleiben wie in #589, ohne Treffer greift die nächste Stufe. Ein autarker Auftrag hängt einen Spur-Vorschlag wie Epic/Meilenstein idempotent an und macht selbst weiter. Die Seitenleiste (herdr) zeigt die Spur nur an (Token `spur`, leer ohne Spur); sie schreibt nie zurück. Kein zusätzlicher Netzaufruf: die Labels stecken schon in den gecachten Rohdaten. Kill-Switch wie beim Auftrag (`auftrag.enabled: false` → `SPUR=disabled`). Einschränkung: der Auftrag und damit die Spur gelten je Projekt, nicht je Sitzung; das Framework legt keine Labels an. Migration: keine (alte Auftragsdateien ohne Spur gelten als „keine Spur“). Tests: `tests/test_spur_591.py`.
- **Vorschlag nach „fertig“ (#589):** Meldet ein Workflow „fertig“, nennt die ✅-Zeile von `workflow.py endstate` (und damit Plan und Seitenleiste) jetzt die passende nächste Aufgabe: „Du kannst /clear ausführen und mit /00-intake #M weitermachen (<Grund>).“ Neues Utility `core/hooks/next_suggestion.py` (kein Hook) wählt in der Rangfolge gleiche Sammelaufgabe (Epic-Geschwister), gleicher Meilenstein, verwandte Aufgabe (`Folge zu #N`, `aus #N`, `Follow-up to/of #N`), wichtigste offene Aufgabe; innerhalb einer Stufe Meilenstein vor ohne, früher fällig zuerst, dann Priorität. Ausgeschlossen sind die erledigte Aufgabe, Epics, Eltern mit offenen Sub-Issues, `status:deferred`, `spec-proposal`, Aufgaben mit offenem PR und von anderen Sitzungen beanspruchte Issues. Die Rohdaten holt nur `endstate` per `gh api` (REST, nie GraphQL) und legt sie 5 Minuten in `.claude/next_suggestion.json` ab; Plan und Seitenleiste lesen nur diesen Cache. `endstate` gibt zusätzlich `SUGGEST_ISSUE=`, `SUGGEST_SOURCE=` und `SUGGEST_REASON=` aus. Ein offener Auftrag hat Vorrang; bei einem autarken Auftrag ohne nächstes Issue wird ein Vorschlag aus Epic oder Meilenstein (nur dort) idempotent angehängt und die Kette läuft weiter. Fail-open: ohne `gh`, Netz oder Kandidat bleibt die Zeile byte-gleich. Kill-Switch `next_suggestion.enabled: false` (Config-Abschnitt `next_suggestion:` mit `timeout_s`, `cache_ttl_s`). Die freie Spur folgt als Teil B in #591. Migration: keine. Tests: `tests/test_naechster_vorschlag_589.py`.
- **Token-Verbrauch je Tätigkeit (#535):** Neues Werkzeug `core/tools/token_analyse.py` (über `setup.py` als `.claude/tools/token_analyse.py` in Konsumenten-Projekten) wertet die Claude-Code-Protokolle `~/.claude/projects/<Projekt>*/**/*.jsonl` aus: Kostenanteil (Näherungsgewichte Input 1, Cache schreiben 2, Cache lesen 0,1, Output 5), Output- und Denkanteil je Tätigkeit (Lesen, Schreiben, Tests, Git, Steuerung, Teilagenten u. a.) sowie Verbrauch nach Kontextgröße (< 100k, 100–200k, > 200k). Jede Antwort zählt einmal, auch über Streaming-Zeilen und fortgesetzte Sitzungen hinweg; ausgegeben werden nur Summen. Aufruf: `token_analyse.py --liste`, dann `token_analyse.py <Projektpräfix> [--json]`. Migration: keine. Tests: `tests/test_token_analyse_535.py`.
- **Framework-Agenten in Cloud-Sitzungen (#577):** Cloud-Sitzungen laden keine Plugins; benannte Agenten wie `implementation-validator` oder `po-briefer` starteten dort als `general-purpose`, erbten Opus und lasen ihre Definition per `cat` nach. Neu erzeugt `scripts/sync_cloud_agents.py` aus `core/agents/` markierte Kopien in `.claude/agents/` (Marker-Zeile nach dem Frontmatter; `--check` meldet „fehlt“, „abweichend“, „veraltet“, Exit 1); veraltete markierte Kopien fallen weg, unmarkierte Dateien (eigene oder Modul-Agenten) werden nie angefasst und als „Skipped“ gemeldet. Im Framework-Repo ist `.claude/agents/` eingecheckt, `release_check.py` prüft es in der neuen Zeile „Cloud-Agenten“. Für Plugin-Konsumenten mit Cloud-Pin schreiben `setup.py --cloud-gates` und `--update` dieselben Kopien; `--update` spiegelt `core/agents` im Plugin-Modus nicht mehr per Manifest (kein Hin und Her markiert/unmarkiert, keine `.new`-Dateien). Copy-Modus unverändert. Die Befehle `/01-feature`, `/20-analyse`, `/30-write-spec`, `/50-implement`, `/60-validate` und `/82-test` starten benannte Agenten in Werkzeug-Syntax `Agent(subagent_type="<name>", …)` ohne `model` (das Frontmatter bestimmt das Modell), nennen den Fallback `agent-os-openspec:<name>` bzw. `general-purpose` mit dem Frontmatter-Modell, und anonyme Starts (`general-purpose`, `Explore`, `Plan`) tragen immer ein `model`; `templates/agent_orchestration.md` beschreibt die Regel. Migration: Plugin-Konsumenten mit Cloud-Sitzungen führen `setup.py <projekt> --cloud-gates` (oder `--update`) einmal aus und committen `.claude/agents/`; sonst keine. Tests: `tests/test_cloud_agents_577.py`.

## [4.11.0] - 2026-11-11

Ein neuer Prüfschritt am Ende jedes Zuges sorgt dafür, dass Antworten an Nutzer ohne Technikprofil keine Git-Fachwörter (Branch, Commit, PR, Merge, Push, Worktree, CI) enthalten: Findet er welche außerhalb von Code-Angaben, schreibt Claude die Antwort einmal in Alltagssprache neu (#582). Migration: keine; abschalten per `OPENSPEC_KLARTEXT=0`. Konsumenten erhalten die Fassung per `claude plugin update agent-os-openspec@henemm-private`.

### Added

- **Klartext-Gate (#582):** Neuer Stop-Hook `core/hooks/klartext_gate.py` (in `hooks/hooks.json` neben `footer_gate.py`) prüft die letzte Antwort an den Nutzer auf Git-Wörter (Branch, Commit, PR, Merge, Push, Worktree, CI u. a.) und lässt Claude sie bei einem Treffer einmal in Alltagssprache neu schreiben (Exit 2, neutrale Begründung: Nutzer ohne Technikprofil, siehe CLAUDE.md des Nutzers). Kein Treffer bei Code in Backticks und Codeblöcken, Adressen, Pfaden und Wortteilen (CIA, PRAXIS, Commitment); frei, wenn die letzte echte Nutzernachricht selbst solche Wörter enthält (Harness-Blöcke wie Agenten-Meldungen zählen nicht), bei `stop_hook_active` und bei `OPENSPEC_KLARTEXT=0`. Liest nur die letzten 2 MB des Transkripts; fail-open bei jedem Fehler. Der Cloud-Hooks-Block in `.claude/settings.json` ist nachgezogen. Migration: keine; abschalten per Umgebungsvariable `OPENSPEC_KLARTEXT=0`. Tests: `tests/test_klartext_gate_582.py`.

## [4.10.0] - 2026-11-11

Die Gates greifen jetzt auch in Cloud-Sitzungen von Projekten, die das Framework als Plugin nutzen: `setup.py <projekt> --cloud-gates` richtet einen Startbaustein ein, der die gepinnte Framework-Fassung lädt, und Shims, Kurzbefehle und Banner finden diesen Cache (#522, #562). Das Commit-Gate zerlegt Befehle wie bash: Zeilenfortsetzungen hinter maskiertem Backslash und gequotete Operatoren verstecken keinen `git commit` mehr (#572). `--update` spiegelt im Plugin-Modus keine Hooks und Befehle mehr ins Projekt (#566), und ein fachlicher Befund nach Phase 8 nimmt den BROKEN-Pfad statt eines Korrektur-PRs am Workflow vorbei (#561). Migration: Plugin-Konsumenten mit Cloud-Sitzungen führen `setup.py <projekt> --cloud-gates` einmal aus und committen die drei Dateien; sonst keine. Konsumenten erhalten die Fassung per `claude plugin update agent-os-openspec@henemm-private`.

### Added

- **Gates in Cloud-Sitzungen für Plugin-Konsumenten (#522):** `setup.py <projekt> --cloud-gates` kopiert den Startbaustein `.claude/cloud_bootstrap.py` ins Projekt, trägt alle Hooks aus `hooks/hooks.json` nur für Cloud-Sitzungen (`CLAUDE_CODE_REMOTE=true`) in `.claude/settings.json` ein und pinnt Release-Tag plus Commit in `.claude/framework_version.json`. Der Baustein holt den Tag beim ersten Hook-Aufruf in `~/.cache/agent-os-openspec/` und startet die Hooks von dort; scheitert der Abruf, sind nur lesende Werkzeuge erlaubt (Abhilfe `python3 .claude/cloud_bootstrap.py --retry`, PO-Ausnahme `override` für 1 h). `--update` hält Pin, Baustein und Einträge aktuell; `scripts/sync_cloud_hooks.py --consumer` zeigt den Block. `edit_gate.py`/`bash_gate.py` schützen Baustein und Pin vor Schreibzugriffen (Ausweg: Override). Migration: keine; Plugin-Konsumenten führen `--cloud-gates` einmal aus und committen die drei Dateien.
- **Shims, Kurzbefehle und Banner finden den Cloud-Cache (#562):** Die Shims `.claude/hooks/hook_utils.py`/`config_loader.py` laden das Modul ohne Plugin-Registry aus dem geprüften Pin-Cache `~/.cache/agent-os-openspec/<cloud_ref>` (fehlt er, holen sie ihn; sonst der bisherige `ImportError`; die Registry hat lokal weiter Vorrang, der Zeiger `current` wird nie benutzt). Redirect-Kurzbefehle liefern in der Cloud den Befehlstext aus dem Pin-Cache (nur ohne Symlink und mit `.ok` gleich `cloud_sha`), sonst `BEFEHLSTEXT FEHLT` mit „Cache noch nicht bereit“. Der Session-Banner meldet lokal, wenn der Pin hinter dem Plugin liegt. `--cloud-gates` und `--update` mit Pin erneuern vorhandene veraltete Shims und Kurzbefehle (legen nie etwas an); `--update` spiegelt im gepinnten Plugin-Modus `core/hooks` und `core/commands` nicht mehr in das Projekt. Migration: Plugin-Konsumenten mit Pin führen einmal `setup.py <projekt> --update` (bzw. `--cloud-gates`) aus und committen die geänderten Dateien.

### Fixed

- **Befehlszerlegung wie bash: Fortsetzungen und gequotete Operatoren (#572, Epic #429):** `hook_utils._git_lex` entfernte jedes `\`+Zeilenumbruch blind, auch hinter einem maskierten Backslash (`a\\`+Umbruch), wo bash einen wörtlichen Backslash und einen echten Befehlstrenner liest; ein `git commit` in der Folgezeile war für das Commit-Gate unsichtbar. Außerdem wurden gequotete oder maskierte Operatorzeichen (`';'`, `\;`, `'&&'`, `'>'`) zu Trennern bzw. Umleitungen und zerrissen Schreib-Erkennungen wie `cp ';' <geschütztes Ziel>`. Neu bereitet `_lex_prepare` den Befehl vor `shlex` quote- und escape-bewusst auf: Fortsetzungen fallen nur außerhalb von Quotes und (LF) in `"…"` weg, nie in `'…'`/`$'…'`; gequotete/maskierte Sonderzeichen (`_GIT_PUNCTUATION` plus `{ } !`) laufen als Platzhalter durch und kommen als `_QuotedWord` zurück, das `_is_git_separator`, `_is_git_redirect` und `bash_gate._strip_leading_separators` nie als Trenner oder Umleitung werten. Offenes Quote oder ein Platzhalterzeichen in der Eingabe ergibt bei `_git_lex` `None` (im Zweifel prüfen); `_git_segments` und `bash_gate._redirects_to_protected` zerlegen solche Eingaben über `_git_lex_robust` mit einem freien Ersatzblock, damit ein gequotetes Platzhalterzeichen die Schreibprüfungen nicht abschaltet. Echte Trenner, Umleitungen, Heredocs und mehrzeilige `-m`-Messages verhalten sich unverändert; `_strip_shell_comments` bleibt wie es ist. Migration: keine. Tests: `tests/test_git_lex_escapes_572.py` (Fortsetzungs-Fälle gegen echtes bash belegt).
- **`--update` spiegelt im Plugin-Modus nichts mehr (#566):** `setup.py <projekt> --update` kopierte in Plugin-Modus-Projekten ohne Cloud-Pin weiter alle Hooks und Befehle nach `.claude/hooks` und `.claude/commands` und machte so Shims und Kurzbefehle zu Vollkopien. Jetzt spiegelt `--update` im ganzen Plugin-Modus, mit und ohne Pin, keine Hooks und Befehle mehr; ohne Pin erneuert es nur vorhandene veraltete Shims und markierte Kurzbefehle (Ausgabe `plugin refresh:`), legt nichts an und setzt keinen Pin. Eigene Dateien und echte Kopien bleiben unberührt. `refresh_pinned_rollout` heißt jetzt `refresh_plugin_rollout`. Migration: keine. Tests: `tests/test_plugin_update_sync_566.py`.
- **Fachlicher Befund nach Phase 8 = BROKEN-Pfad (#561):** Fand die Prüfung nach der Auslieferung (Staging/live) einen fachlichen Fehler, entstand bisher ein Korrektur-PR am Workflow vorbei, und Plan und Seitenleiste blieben bei „8 Code fertig / Deploy“ stehen. `/70-deploy` Step 4 trennt jetzt den technischen Fehlschlag (wie bisher: `deploy-status failed --note`, Rollback vorschlagen) vom fachlichen Befund (eine AC ist ausgeliefert nicht erfüllt): Der geht als BROKEN-Pfad zurück nach `phase6_implement`, Fix per `/50-implement`, eine Adversary-Runde aus demselben Kontingent, `/60-validate`, erneut ausliefern; bei archiviertem Workflow ein neuer Workflow mit derselben Issue-Nummer. `/60-validate` verweist darauf. Ein Rücksprung vor `phase8_complete` verwirft `deploy_status`, `deploy_at` und `deploy_note`, sodass der Plan nach erneutem Phase 8 „▶ Deploy (offen)“ statt „✘ Deploy (fehlgeschlagen)“ zeigt. `workflow.py deploy-status <wert> --note <Grund>` schreibt den Grund als Einzeiler in `deploy_note`; ohne `--note` entfällt eine alte Notiz. Migration: keine. Tests: `tests/test_nachpruefung_broken_561.py`.

## [4.9.0] - 2026-11-09

Jede Meldung endet in genau einem von drei Zuständen – ✅ erledigt, ⏳ läuft noch oder ❗ du bist dran –, gleich in Chat, Plan und Seitenleiste; die erfundene „fachliche Abnahme“ entfällt, und Schritte, die Claude im Auto-Modus selbst ausführt, erscheinen als ⏳ statt als PO-Aufgabe (#550, #547, #555). Ein Auftrag über mehrere Issues liegt als Auftragsliste auf der Platte und übersteht `/clear`; ist er autark, setzt Claude die Kette ohne Halt für `/clear` fort (#551). In Cloud-Sitzungen misst die Kontext-Schwelle das Wachstum seit dem Grundkontext statt eines festen Werts (#557). Migration: keine; Konsumenten erhalten die Fassung per `claude plugin update agent-os-openspec@henemm-private`.

### Added

- **Auftragsliste auf der Platte (#551):** Ein Mehr-Issue-Auftrag des PO („Setze 545, 547 und 548 komplett autark um …“) stand nur im Chat und ging beim `/clear` verloren; nur das erste Issue wurde fertig. Neu sichert `workflow.py queue add <N...> [--autark] [--note "<Wortlaut>"]` ihn in `<Haupt-Repo>/.claude/auftrag.json` (gitignoriert, auch aus Worktrees, atomar und ohne Verweisen zu folgen geschrieben); `queue`/`queue list`, `queue done <N>` und `queue clear` geben `QUEUE=`, `AUTARK=`, `NEXT=` und bei offenem Auftrag `PROMPT=/00-intake #<NEXT>` aus. `workflow.py complete` hakt das Issue ab; `endstate` und die Plan-Schlusszeile nennen danach das nächste Issue (`⏳ Läuft noch: Claude startet #M …` bei autarkem, `❗ Du: /00-intake #M — …` bei nicht autarkem Auftrag statt ✅). Statushinweis und Sitzungs-Banner (`additionalContext`, auch nach `/clear` und `compact`) nennen den offenen Auftrag. Bei autarkem offenem Auftrag halten `workflow.py context` (`CONTEXT_CUT=off`, `CONTEXT_REASON=AUTARK`), `autoclear` (`AUTO_CLEAR=off`) und der Kontext-Hinweis von `post_bash.py` (Verweis auf die automatische Komprimierung `/compact`) die Kette nicht mehr an; menschliche Pflichtstopps bleiben. `/00-intake` sichert den Auftrag, `/60-validate` und `/70-deploy` setzen die Kette per `/00-intake #M` fort. `auftrag` zählt als Plugin-Block (`PLUGIN_CONFIG_KEYS`). Kill-Switch `auftrag.enabled: false`; ohne Auftragsdatei bleibt alles wie bisher.

### Fixed

- **Kontext-Schwelle relativ zum Grundkontext (#557):** In Cloud-Sitzungen liegt der Grundkontext (System-Prompt, Tool-Schemas, CLAUDE.md, MCP) direkt nach `/clear` schon bei ~100k Token; die feste Schwelle `context_budget.clear_threshold_tokens` (100k) stand dort dauerhaft auf `CONTEXT_CUT=on`, und jede Phase hielt für ein nutzloses `/clear` an. Neu merkt `.claude/context_usage/<session>.json` den Grundkontext `baseline_tokens` (erster Messwert; neu gesetzt samt `announced_bucket` = 0, wenn der Messwert mehr als 30 % unter dem vorigen liegt, also nach `/clear` oder `/compact`). Wirksam ist `max(clear_threshold_tokens, Baseline + growth_tokens)` (neuer Schlüssel `context_budget.growth_tokens`, Default 75000 im Code). `post_bash.py` stuft seine Hinweise relativ zu dieser Schwelle, `workflow.py context` meldet `CONTEXT_CUT` dagegen und nennt sie in der neuen Zeile `CONTEXT_THRESHOLD=` (nicht bei autarkem Auftrag, #551). Lokal (Grundlast ~25k) bleibt es bei 100k; alte Messdateien ohne Baseline verhalten sich wie bisher. Reine Auskunft, kein Gate; Kill-Switch `context_budget.enabled: false` unverändert.
- **Nacharbeit Endzustände und Auftragsliste (#555, zu #550/#551):** Im Auto-Modus mit offenem autarkem Auftrag zeigte die Fußzeile `❗ Du: /50-implement #N`, obwohl Claude den Schritt selbst ausführt — eine erfundene PO-Aufgabe. Neu `end_state(..., self_driven=False)`: mit `self_driven` wird ein Slash-Schritt in Phasen vor 8 zu `⏳ Läuft noch: Claude führt <Befehl> selbst aus. Du musst nichts tun, ich melde mich.`; Freigabe-Wörter, Phase 8 und archivierte Workflows bleiben wie in #550. `queue_end_args` liefert dazu `self_driven` (Autonomie `auto` UND offener autarker Auftrag; Kill-Switch und Fehler → `False`) und ist die einzige Quelle für `endstate`, Plan und jetzt auch die Seitenleiste (`herdr_bridge.build_report`). `end_state` ignoriert `queue_next` gleich der eigenen Issue-Nummer (kein „Claude startet #N“ für das eigene, fertige Issue). Kleinere Funde: `waiting "CI."` ergab „CI..“, weil eine zweite `_one_line` (Auskunft `observable-surface`) die Endzeilen-Variante überschrieb — sie heißt jetzt `_flat_line`, die Auskünfte behalten ihr Verhalten; `workflow.py waiting` stößt ein Seitenleisten-Update an (fail-open); ein `deploy_note`, das kein String ist, erscheint nicht mehr als Python-Repr. `/60-validate` und `/70-deploy` setzen die Kette nur fort, wenn `FOOTER=` „aus deinem Auftrag“ enthält (nicht bei ⏳ wegen CI oder Deploy); `/70-deploy` ruft ohne Issue-Nummer `endstate <name>` auf. `config.yaml`: Kommentar zu `deploy.enabled: false` auf das Verhalten nach #550 gebracht, Block `auftrag:` (`enabled: true`) ergänzt. `footer_gate.py` unverändert. **Migration:** keine. Tests: `tests/test_nacharbeit_555.py`.
- **Genau drei eindeutige Endzustände (#550, umfasst #547):** Chat-Fußzeile, Plan und Seitenleiste zeigten den Abschluss aus drei getrennten Texten und widersprachen sich („Nächster: /70-deploy“, obwohl der Deploy lief oder gar nicht eingerichtet war; „fachliche Abnahme“ als erfundene PO-Aufgabe). Neu entscheidet die reine Funktion `workflow.end_state()` und liefert genau eine von drei Zeilen: `✅ Erledigt: <was>. Du kannst /clear ausführen und das nächste Issue starten.`, `⏳ Läuft noch: <worauf>. Du musst nichts tun, ich melde mich.` oder `❗ Du: <Schritt> — <warum>` (Warum-Texte aus `NEXT_WHY`). Neu `workflow.py endstate [#N|name]` (`ENDSTATE=`/`FOOTER=`, findet auch archivierte Workflows, batch-fähig) und `workflow.py waiting "<worauf>"`/`waiting --clear` (State-Feld `waiting_on` für CI, Hintergrund-Agent oder Server; jeder Phasenwechsel leert es). `render_plan` endet mit derselben Zeile (lange Zeilen werden umbrochen statt gekappt); `workflow.py plan` liest dafür auch `deploy.autonomous`. Ein Projekt ohne vollständigen `deploy:`-Block gilt als ohne Deploy: kein Deploy-Schritt, kein „nicht eingerichtet“, Endzustand `✅` (`_plan_deploy_mode`). Ein fehlgeschlagener Deploy bleibt immer `❗ Du: /70-deploy #N — Deploy fehlgeschlagen …`. `herdr_bridge` meldet zusätzlich das Token `state` (erledigt/läuft/du). Fußzeilen-Regel (`marker_block`, `status_note`) kennt nur noch die drei Formen, „ℹ️ Nichts zu tun“ entfällt; `/60-validate` ohne Vorlage „Offen beim PO“, `/60-validate` und `/70-deploy` enden mit `workflow.py endstate`. Skills und Vollkopie-Aliase regeneriert; `feat-510-plan-deploy-status` AC-1..4 und AC-7 abgelöst. `footer_gate.py` unverändert. **Migration:** keine; Projekte ohne `deploy:`-Block bekommen kein Deploy-Ende mehr, `/70-deploy` mit `DEPLOY_CONFIGURED=no` nur noch manuell. Tests: `tests/test_endzustand_550.py`, umgestellte Wortlaut-Pins in den #476/#478/#510/#466/#325-Tests und `test_skills_sync.py`.

## [4.8.0] - 2026-11-09

Plugin-Einträge (`enabledPlugins`, `extraKnownMarketplaces`) in der projektlokalen `.claude/settings.json` lassen sich per Write/Edit setzen, ohne Override (#543); die Pfad-Sperren in `edit_gate.py` und `bash_gate.py` sind gegen Schreibweisen wie `.claude//settings.json` abgedichtet, damit die neue Ausnahme nicht breiter wird als gedacht (#545). Schreiben per Bash (`printf >`, `cp`, `sed -i`) bleibt für diese Datei bewusst gesperrt: nur der Write/Edit-Weg kann den Inhalt prüfen; bloße Erwähnungen in `gh issue`/`gh pr`-Texten blocken nicht (#548). Migration: keine; Konsumenten erhalten die Fassung per `claude plugin update agent-os-openspec@henemm-private`.

### Added
- `edit_gate.py` Schritt 1b: enge Ausnahme für die projektlokale `.claude/settings.json` — ändert eine Bearbeitung (Write/Edit/MultiEdit, auch Neuanlage per Write) nachweislich nur `enabledPlugins` und `extraKnownMarketplaces`, entfällt die Orchestrator-Sperre, ohne einen Override-Token zu verbrauchen. Neue Fassungen werden wie beim Spec-Freeze simuliert, streng geparst (doppelte Schlüssel, kaputtes JSON, falsche Form der Plugin-Werte, Symlink, jeder Fehler = Sperre) und kanonisch gegen die alte verglichen; alles andere (`hooks`, `permissions`, `env`, `disableAllHooks` …) bleibt gesperrt, `settings.local.json` und `active_workflow` unverändert. Die Sperrmeldung nennt die Ausnahme und den Grund; der wirkungslose Hinweis auf den update-config-Skill ist durch den Override-Ausweg ersetzt. Migration: keine. Tests: `tests/test_edit_gate_settings_plugins_543.py` (#543).

### Fixed
- `edit_gate.py` und `bash_gate.py` normalisieren Pfade vor den Pfad-Sperren: Schreibweisen wie `.claude//settings.json`, `./.claude/./settings.json` oder `.claude/../.claude/settings.json` kamen bisher an der Orchestrator-Sperre (Schritt 1b, auch `settings.local.json`/`active_workflow`), am Workflow-State-Schutz (Schritt 1) und an der Infrastruktur-Sperre (Schritt 4) vorbei, weil der Substring-Vergleich nur den rohen Pfad sah. `edit_gate.py`: Sperren treffen, wenn irgendeine Variante passt (roh, `normpath(expanduser)`, `resolve()`); Freigaben (Schritt 2 always-allowed dirs, 2b always-allowed patterns) rechnen nur noch auf der normalisierten Variante, damit `tests/../.claude/hooks/x.py` oder `README/../…` nicht mehr freikommt. Zeigt ein Symlink auf Infrastruktur-Code (`docs/h -> ../.claude/hooks`, `notes.md -> .claude/hooks/x.py`) oder enthält der Pfad ein Null-Byte, geben die Schritte 2/2b/3 nicht frei und die Infrastruktur-Sperre entscheidet. Die #543-Plugin-Ausnahme bleibt fail-closed: unsaubere Schreibweisen werden mit „Pfad nicht eindeutig“ geblockt, die saubere bleibt erlaubt; Home-Ausnahme (#48) und Override unverändert. `bash_gate.py`: Datei-Token für `PROTECTED_FILE_PATTERNS`, Umleitungsziele und das `cd`-Ziel (`cd .claude/./workflows`) werden zusätzlich lexikalisch normalisiert (kein `resolve()` je Token). Fehler bei der Variantenberechnung führen nicht zum Absturz, der rohe Vergleich bleibt. **Bekannte Grenzen:** Raw-Scan-Fallback (`sh -c`, `eval`) normalisiert nicht; `bash_gate.py` kennt `settings.local.json`/`active_workflow` weiter nicht als Muster; Ordner-, Glob- und Secrets-Muster unverändert. Migration: keine. Tests: `tests/test_path_normalize_545.py` (#545).

### Changed
- `/60-validate`: PR und Merge liegen auch ohne Git-Policy im Projekt beim Tech Lead (Claude), nie beim PO; Abschlussblock bei `AUTO_SHIP=off` nennt keinen Git-Schritt mehr (#539, PO-Vorgabe 2026-11-08).
- `CLAUDE.md`: Abschnitt „Rollen und Zusammenarbeit“ (#539).
- Neu `docs/arbeitsweise.md`: feste Projektregeln für jede Sitzung, auch Cloud (Grundsätze, Umgang mit dem PO, Issues, Liefer-Weg, lokale Tests, Cloud/Plugin), Kurzfassung in `CLAUDE.md`; veraltete Zeile „Versionsnummer in setup.py“ korrigiert (#541).

## [4.7.0] - 2026-11-07

Kontext-Haushalt: `post_bash.py` meldet ab 100k Token Kontext den Schnitt, `workflow.py context` gibt `CONTEXT_CUT` aus, `workflow.py batch` bündelt Workflow-Aufrufe und `scripts/ship.py` pusht, legt den PR an, wartet die CI ab und mergt in einem Aufruf (#537). Migration: keine; Kill-Switch `context_budget.enabled: false`.

### Added

- **Kontext-Haushalt (Token-Analyse: 70–75 % des Wiederlesens oberhalb von 100k Kontext, ein 200k-Schritt kostet ~5x einen 40k-Schritt):** (1) Früher schneiden: `post_bash.py` misst die Kontextgröße aus dem Transcript (`hook_utils.context_tokens_from_transcript`: input + cache_create + cache_read der letzten Hauptsitzungs-Antwort), merkt sie je Sitzung in `.claude/context_usage/<session_id>.json` und gibt ab `context_budget.clear_threshold_tokens` (Default 100000, danach je 50k erneut) `additionalContext` aus: Block abschließen, Stand sichern, Turn mit Checkpoint + ❗Du-Zeile beenden. Neu `workflow.py context` (`CONTEXT_TOKENS=<n|unknown>`, `CONTEXT_CUT=on|off`, Exit immer 0, kein Workflow nötig); `/10-context` bis `/50-implement` rufen bei `CONTEXT_CUT=on` den Folge-Skill nicht mehr selbst auf (wie bei `AUTO_CLEAR=on`). Auskunft, kein Gate; Kill-Switch `context_budget.enabled: false`. (2) Nachschlagen abgeben: Regel in `/10-context` und `/50-implement` (Explore-Teilagent für „Wo wird X benutzt?“, Zeilenbereiche statt ganzer Dateien), Muster „Nachschlage-Agent“ in `templates/agent_orchestration.md`. (3) Befehle bündeln: `workflow.py batch <cmd> [args] -- <cmd> …` führt mehrere Unterbefehle in einem Aufruf aus (Kopfzeile `# batch i/n`, Stopp beim ersten Fehler mit dessen Exit-Code, kein `batch` in `batch`); `scripts/ship.py` pusht, legt den PR an oder nutzt den offenen, wartet die CI ab und mergt optional (`--merge squash|merge|rebase`), Ausgabe `BRANCH= PR= CI= FAILED_CHECKS= MERGED=`; `/60-validate` nennt es als Ein-Aufruf-Weg für Punkt 3 und 5, `setup.py` kopiert es nach `.claude/scripts/`, `sync_skills.py` löst `.claude/scripts/` im Plugin nach `<root>/scripts` auf. (4)/(5) Gezielt lesen und Steuerungs-Overhead: Abschnitt „Kontext-Haushalt“ in `CLAUDE.md`, in der Konsumenten-`CLAUDE.md`-Vorlage und im README. `context_budget` ist als Plugin-Schlüssel in `config_loader.PLUGIN_CONFIG_KEYS` und der CI-Gate-Kopie eingeordnet. **Migration:** keine; `.claude/context_usage/` ist gitignored. Tests: `tests/test_kontext_haushalt.py`.

## [4.6.1] - 2026-11-06

Kurzbefehle liefern ihren Text auch ohne geladenes Plugin (Cloud-Sitzungen), der Wechsel nach Phase 7 verlangt den Adversary-Nachweis, und die Fußzeilen-Meldung nennt Phase und Grund (fix-schritte-ueberspringen). Migration: Laufende Workflows in `phase6b_adversary` brauchen vor `phase phase7_validate` jetzt Verdict und gestempelten, registrierten Dialog-Nachweis; Konsumenten-Projekte erhalten die neuen Redirect-Aliase beim nächsten `--refresh-aliases` bzw. Banner-Refresh.

### Fixed

- **fix-schritte-ueberspringen (Schritte überspringen verhindern: Alias-Fallback ohne Plugin, Nachweis beim Wechsel nach Phase 7, Begründung in der Fußzeilen-Meldung):** Drei Lücken machten Workflow-Schritte überspringbar. (A) Text-Redirect-Aliase (`/<name>` → `/agent-os-openspec:<name>`) lieferten ohne geladenes Plugin (Cloud-Sitzungen) keinen Befehlstext, Claude arbeitete ohne die Schritte weiter. Neu enthält jeder Redirect einen einzeiligen Inline-Bash-Block (```!), der die lokale `skills/<name>/SKILL.md` ausgibt oder hörbar mit `BEFEHLSTEXT FEHLT` stoppt; das Frontmatter bekommt `allowed-tools: Bash(python3 -c *)` (`core/hooks/alias_sync.py`). Die 11 Redirects in `.claude/commands/` sind regeneriert, Vollkopien bleiben unverändert. (B) `workflow.py phase phase7_validate` prüfte Adversary-Verdict und Dialog-Nachweis bisher nicht, erst Phase 8 und das Commit-Gate. Neu verlangt schon der Wechsel nach Phase 7 ein Verdict und einen gestempelten, registrierten Dialog-Nachweis inklusive Abdeckung (#253/#259); das Evidence-Gate (#447) bleibt bei Phase 8, Fast Track und der BROKEN-Rücksprung sind unverändert. `50-implement.md` und `60-validate.md` (und die generierten `skills/`) sind nachgezogen. (C) `footer_gate.py` nennt in der Blockmeldung `FUSSZEILE FALSCH` jetzt eine Grund-Zeile mit Workflow-Name, Phase, Phasenbezeichnung und „diese Phase verlässt nur `<Befehl>`“; fail-open unverändert. **Migration:** Laufende Workflows in `phase6b_adversary` brauchen jetzt Verdict und gestempelten, registrierten Dialog-Nachweis VOR `phase phase7_validate` (Weg: `adversary_dialog.py stamp`, `workflow.py add-artifact adversary_dialog`, `qa_gate.py --checklist`); Konsumenten-Projekte erhalten die neuen Redirects beim nächsten `setup.py … --refresh-aliases` bzw. durch den Banner-Refresh. **Bekannte Grenzen:** `allowed-tools: Bash(python3 -c *)` genehmigt während des Alias-Aufrufs jedes `python3 -c` vor; Plugin-Konsumenten in Cloud-Sitzungen haben keine lokale SKILL.md und sehen nur den Stopp-Text (#522 offen); Adversary-Findings F001/F002 (LOW): eine SKILL.md mit ungültigem UTF-8 bzw. `PYTHONIOENCODING=ascii` führt zu Traceback/Exit 1 statt Exit 0, und `export CLAUDE_PLUGIN_ROOT=<root>` ist ungequotet (Leerzeichen im Pfad). Tests: `tests/test_fix_schritte_ueberspringen.py`.

## [4.6.0] - 2026-11-06

Im Auto-Modus liefert Claude jetzt selbst aus: PR anlegen, CI abwarten, mergen — der PO bekommt nie einen Git-Auftrag (#525, #528, #530). Die Spec-Prüfung des CI-Gates läuft schon bei der lokalen Freigabe (#521). Migration: Specs unter `docs/specs/` ohne Pflicht-Sektionen werden jetzt schon bei der Freigabe abgelehnt (#521); im Auto-Modus mergt Claude selbst, abschaltbar mit `autonomy.ship: false` (#525).

### Changed

- **#525 (Auto-Modus: Claude erstellt PR, wartet auf CI und mergt):** Im Auto-Modus (`autonomy.mode: auto`) blieben Merge und PR seit 4.5.4 beim PO, sofern die Projekt-`CLAUDE.md` keine Git-Policy enthielt; die Abschlussmeldung endete mit „❗ Du: PR … erstellen lassen oder selbst mergen“. Neu: `workflow.py auto-ship` liefert genau eine Zeile `AUTO_SHIP=on|off` (Exit immer 0, kein Workflow nötig); `on` nur bei `AUTONOMY=auto` und wenn `autonomy.ship` in der Projekt-`config.yaml` nicht ausdrücklich `false` ist (gelesen nur über `trusted_config()`, nie `settings.local.json`; fail-closed über `autonomy_mode`). `/60-validate` prüft den Schalter nach Commit und Push: Bei `AUTO_SHIP=on` legt Claude den PR an, wartet die CI ab und mergt bei grüner CI mit der im Repo üblichen Methode (im Zweifel Squash); rote CI wird behoben oder in Alltagssprache gemeldet, ohne CI-Checks gilt die lokale Testsuite aus Phase 7; nie `--force`, nie Schutzregeln umgehen, blockiert eine Schutzregel, heißt es „wartet auf Prüfung durch einen Techniker“. Die Abschlussvorlage nennt dann PR-Link, gemergt ja/nein und Merge-Commit; die ❗Du-Zeile nennt nie einen Git-Schritt. Bei `AUTO_SHIP=off` bleibt der 4.5.4-Text (Git-Policy der Projekt-`CLAUDE.md`) unverändert. Deploy bleibt getrennt (`deploy.autonomous`). **Migration:** Im Auto-Modus mergt Claude jetzt selbst auf den Default-Branch; wer das nicht will, setzt `autonomy.ship: false` in der Projekt-`config.yaml`. Tests: `tests/test_auto_ship_525.py`.

### Fixed

- **#530 (Auto-Modus: Default-Branch auch ohne lokales `origin/HEAD`):** `/60-validate` ermittelte im Auto-Modus den Default-Branch des Remotes nur über `git symbolic-ref --short refs/remotes/origin/HEAD`; fehlte `origin/HEAD` lokal (etwa nach `git init` plus `git remote add`), wurde nicht gepusht und bei `AUTO_SHIP=on` nichts ausgeliefert. Neu fragt Punkt 3 („pushen“) als zweiten Weg `git ls-remote --symref origin HEAD` ab und wertet die Zeile `ref: refs/heads/<name>` aus. Scheitern beide Wege, wird nicht gepusht: bei `AUTO_SHIP=off` wie bisher mit Hinweis in der Abschlussmeldung, bei `AUTO_SHIP=on` mit einer Meldung in Alltagssprache, nie als Git-Auftrag an den PO. Punkt 2 („Committen“) verweist für den Default-Branch auf Punkt 3 statt den Befehl zu wiederholen, und der Namenskonflikt beim neuen Feature-Branch gilt ausdrücklich „lokal oder auf dem Remote“. Ein Test bindet jeden Verweis „Punkt N“ im Auto-Modus-Abschnitt an den Titel des Listenpunkts N. **Migration:** keine. Tests: `tests/test_default_branch_fallback_530.py`.
- **#528 (Auto-Modus: Ausliefern auch bei Checkout auf dem Default-Branch):** Stand der Checkout im Auto-Modus bei `AUTO_SHIP=on` direkt auf `main`, `master`, dem Default-Branch des Remotes oder einem detached `HEAD`, sagte `/60-validate` „nur committen und der PO in der Abschlussmeldung darauf hingewiesen“ — ohne Branch kein PR, und der Hinweis war ein Git-Auftrag an den PO, entgegen #525. Neu legt Claude in diesem Fall VOR dem Commit einen Feature-Branch mit dem Workflow-Namen an (`git switch -c <workflow-name>`, bei vorhandenem Namen mit Suffix `-2`, `-3` …) und liefert normal aus; der lokale Default-Branch wird nie zurückgesetzt (kein `reset`, kein `--force`), die Abschlussmeldung nennt auch für den neuen Branch keinen Git-Schritt. Der PO-Hinweis gilt nur noch bei `AUTO_SHIP=off`. Die Auto-Modus-Liste ist neu geordnet: 1 `auto-ship` prüfen (eigener Punkt, vorher im Deploy-Punkt), 2 Committen, 3 Pushen, 4 Deploy bleibt beim PO (nur noch der Deploy-Satz), 5 Ausliefern (on-Text aus #525 und off-Text aus 4.5.4 im Wortlaut), 6 Freigaben auflisten; Punkt-Verweise im Text sind nachgezogen. Die Text-Tests zu AC-9/AC-10 aus #525 prüfen nur noch den on-Absatz (`_on_windows` endet am off-Marker). **Migration:** keine. Tests: `tests/test_ship_default_branch_528.py`, `tests/test_auto_ship_525.py`.
- **#521 (Spec-Inhaltsprüfung des CI-Gates lokal bei der Freigabe):** Eine Spec, die das CI-Spec-Gate ablehnt, kam lokal durch die Freigabe (Fall #508: ein AC zitierte eine Testzeile mit Platzhalter-Marker; Ampel grün, CI rot, Rücksprung nach `phase3_spec`). Die Regel liegt jetzt einmal in `workflow.py`: `check_spec_content(content)` liefert die Befunde der CI-Prüfung (Pflicht-Sektionen aus `SPEC_REQUIRED_SECTIONS`, Platzhalter, AC-N vorhanden und ≥ 30 Zeichen, ADR) mit unverändertem Wortlaut; `PLACEHOLDER_MARKERS` mit `find_placeholder` ist die einzige Platzhalter-Liste für Spec und Briefing (die Briefing-Liste in `workflow.py` und die Liste in `ci_spec_gate.py` entfallen; die CI prüft Specs dadurch auch auf den Spitze-Klammer-Marker, den das Briefing schon kannte). Der neue Wrapper `_check_spec_content` blockt die Freigabe in allen drei Pfaden mit derselben Meldung: Listener-Freigabe-Phrase, `workflow.py phase phase4_approved` (feature und feature-fast, nur beim Überschreiten der Freigabe-Grenze, laufende Workflows werden nicht nachträglich gesperrt) und `auto-approve` (`AUTO_APPROVE=human`, `REASON=Spec: …`). Geprüft werden nur Specs, die auch die CI prüft (`docs/specs/**.md`, ohne `_template.md` und `docs/specs/fast/`); der ADR-Befund kommt nur einmal (von `_check_adr`, solange das ADR-Gate aktiv ist). `scripts/ci_spec_gate.py::_check_spec` ruft `workflow.check_spec_content` auf; eine veraltete `workflow.py`-Kopie ohne diese Funktion führt zu einem Befund mit Hinweis auf `setup.py --update` (fail-closed). `spec-writer.md` erklärt, dass die Platzhalter-Prüfung rein textuell ist und auch Zitate zählen. **Migration:** Specs unter `docs/specs/` ohne Pflicht-Sektionen (Scope, Definition of Done, Acceptance Criteria, Test Plan) oder mit zu knappen AC-N werden jetzt schon bei der Freigabe abgelehnt statt erst in der CI; Test-Fixtures, die Minimal-Specs freigeben, brauchen CI-vollständige Specs. Kill-Switch für die lokale und die CI-Prüfung: `ci_spec_gate.enabled: false`. Tests: `tests/test_spec_content_gate_521.py`.

## [4.5.4] - 2026-11-05

Der Auto-Modus von `/60-validate` liefert in Projekten mit Git-Policy selbst bis zum Default-Branch aus. Migration: keine.

### Changed

- **`/60-validate` Auto-Modus, Git-Policy:** Punkt 3 hieß bisher „Merge, PR und Deploy bleiben beim PO“, und die Abschlussvorlage nannte „Offen beim PO: Merge / PR“. Steht in der `CLAUDE.md` des Projekts, dass Claude Git und Auslieferung selbst erledigt (z. B. „bis main ausliefern“), sticht das: PR anlegen, CI abwarten und nach der Projektregel ausliefern macht Claude im selben Turn, und die Abschlussmeldung nennt nie Git-Schritte als Aufgabe des PO. Deploy bleibt beim PO; ohne Policy bleibt alles wie bisher; nie `--force`, nie Schutzregeln umgehen.

## [4.5.3] - 2026-11-04

Die Gates greifen jetzt auch in Cloud-Sitzungen (Claude Code on the web) dieses Repos (#520); lokal mit installiertem Plugin läuft nichts doppelt. Plugin-Konsumenten folgen in #522. Migration: keine.

### Fixed

- **#520 (Gates in Cloud-Sitzungen):** In Cloud-Sitzungen (Claude Code on the web) lief für dieses Repo kein einziger Framework-Hook: die Cloud lädt keine Plugins, auch nicht über `enabledPlugins`, sondern nur Hooks aus der Projekt-`.claude/settings.json`. Neu erzeugt `scripts/sync_cloud_hooks.py` dort aus `hooks/hooks.json` den `hooks`-Block (Event, Matcher, Reihenfolge, `type`, `timeout`, Argumente 1:1; `setup._PLUGIN_HOOK_CMD_RE` aus #279 wird importiert). Jeder Befehl startet nur bei `CLAUDE_CODE_REMOTE` exakt `true` und mit `CLAUDE_PLUGIN_ROOT=${CLAUDE_PROJECT_DIR}`; lokal endet er sofort mit Exit 0, neben dem Plugin läuft nichts doppelt. Ein nicht umsetzbares Kommando bricht die Erzeugung ab. `--check` meldet Drift (Exit 1), `release_check.py` prüft das in der neuen Zeile „Cloud-Hooks“. `session_singleton_guard.py guard` nimmt Cloud-Sitzungen von der Worktree-Pflicht aus (der Container ist die Isolation); `register`, `cleanup`, `claim`, `sync-main` unverändert. README: Abschnitt „Cloud sessions (Claude Code on the web)“. Plugin-Konsumenten bleiben in der Cloud vorerst ohne Gates (Folge-Issue #522). **Migration:** keine; nach jeder Änderung an `hooks/hooks.json` `python3 scripts/sync_cloud_hooks.py` ausführen. Tests: `tests/test_cloud_hooks_520.py`.

## [4.5.2] - 2026-11-04

Echte RED-Ausgaben von `node --test` (TAP) mit Wörtern wie `placeholder:` im zitierten Assertion-Text werden nicht mehr als Platzhalter abgelehnt (#508). Keine Migration nötig.

### Fixed

- **#508 (TAP-YAML-Block gilt als Zitat):** `tdd_enforcement.py` blockte echte RED-Artefakte von `node --test --test-reporter=tap`, wenn ein Assertion-Text im YAML-Diagnoseblock das Wort „Placeholder“ o. ä. zitierte. Neu `_tap_yaml_quote_lines`: ein formgerechter Block (`---` direkt nach einer `ok`/`not ok`-Zeile, tiefer eingerückt, beendet durch `...` auf genau Marker-Höhe, geprüft auf ANSI-bereinigten Zeilen) zählt wie die pytest-`E`-Zeilen (#262) als Zitat, `_iter_frame_lines` überspringt ihn. Fail-closed: ein Block ohne Ende bleibt Rahmen. Die Blockier-Meldung nennt „TAP-YAML-Blöcke“ unter den Ausnahmen; Fehler-Evidenz-Prüfung und `_PLACEHOLDER_RE` unverändert. Tests: `tests/test_tdd_enforcement_tap_yaml_508.py`.

## [4.5.1] - 2026-11-04

Die ❗Du-Fußzeile nennt die echte Issue-Nummer und nach `/40-tdd-red` den Schritt `/50-implement` (#513); `auto-green` findet das GREEN-Artefakt im Worktree (#509). Migration: laufende Workflows mit mehrdeutigem Namen per `workflow.py set-field issue_number <N>` nachtragen.

### Fixed

- **#509 (`auto-green` findet das GREEN-Artefakt im Worktree):** `workflow.py auto-green` suchte das registrierte GREEN-Artefakt nur unter dem Hauptrepo-Root. In Worktree-Sitzungen liegt `docs/artifacts/` (gitignored) aber nur im Worktree, die automatische GREEN-Freigabe (#471) antwortete dort deshalb immer `AUTO_GREEN=human` („GREEN-Artefakt fehlt, ist keine regulaere Datei oder liegt ausserhalb des Projekts“). `workflow._green_artifact_file` löst relative Pfade jetzt über das vorhandene `_worktree_first_root` auf (Worktree vor Hauptrepo, wie Spec und Briefing) und prüft die Grenze gegen genau diese Wurzel; ein `..` aus dem Worktree heraus bleibt abgelehnt, auch wenn das Ziel im Hauptrepo liegt. Absolute Pfade sind innerhalb von Worktree- oder Projekt-Root zulässig. Symlink-, Ausbruch- und Nicht-Datei-Schutz aus #471, Stop-Lock und State am Hauptrepo sowie die Hauptrepo-Sitzung bleiben unverändert. Tests: `tests/test_auto_green_worktree_509.py`.
- **#513 (richtige Issue-Nummer statt erster Ziffer im Namen; `/40-tdd-red` meldet RED):** Die Issue-Nummer kam aus der ersten Ziffernfolge im Workflow-Namen, aus `i18n-a2-e2e-2681` wurde `18`, aus `e2e-2681` wurde `2`, und das stand dann in ❗Du-Fußzeile, Statuszeile, Plan-Pane, Herdr-Sidebar, Auto-`/clear` und Sitzungsregister. Neu ist eine gemeinsame Regel in `hook_utils.issue_number_from_name` (Teile an `-`/`_`, nur reine Ziffern-Teile zählen: erster Teil, Präfix `fix`/`feat`/`feature`/`bug`/`issue`/`gh` + Zahl oder letzter Teil mit Nicht-Zahl davor, sonst keine Nummer) und `hook_utils.workflow_issue_number(data)`, das ein neues State-Feld `issue_number` vorzieht. `workflow.py start <name> --issue N` (optional mit `#`, sonst Exit 1) speichert es, `workflow.py find N` trifft auch darüber. `workflow.issue_number()` bleibt als Hülle der Namensregel, `session_singleton_guard._extract_issue_number` delegiert an `hook_utils`, Registerfeld `issue` und Claim-Adoption nutzen das State-Feld. `/40-tdd-red` ruft nach dem Registrieren der Artefakte `workflow.py mark-red "<Ergebnis>"` auf, damit Phase 5 in der Fußzeile `/50-implement` nennt, auch wenn der Turn vor dem Phasenwechsel endet. `/00-intake` und `/10-context` geben `--issue <N>` beim Start mit, wenn die Nummer bekannt ist. **Migration:** Laufende Workflows mit mehrdeutigem Namen (z. B. `fix-v2-login-77-neu`) haben keine Nummer mehr, bis `workflow.py set-field issue_number <N>` sie setzt. Tests: `tests/test_issue_number_513.py`; aus `tests/test_proof_lock_453.py` entfällt der Scope-Wächter-Fall `hook_utils`, weil #453 gemergt ist und `hook_utils.py` bewusst erweitert wird.

## [4.5.0] - 2026-11-02

Der Workflow-Plan hakt Deploy (#510, #511) erst ab, wenn `/70-deploy` die Nachpruefung (`verify`) bestanden hat; Archivieren allein reicht nicht mehr. Migration: Projekte ohne Deploy setzen `deploy.enabled: false`.

### Changed

- **#510 (Plan-Pane: Deploy erst nach verify abgehakt):** Der Workflow-Plan hakte Deploy mit der Archivierung ab, egal ob `/70-deploy` lief, und zeigte schon in Phase 8 „✔ 8 Fertig“. Jetzt gilt Deploy erst als erledigt, wenn `/70-deploy` nach erfolgreichem `verify` den Marker setzt. Neu: `workflow.py deploy-status <running|done|failed> [<issue-nr|name>]` schreibt `deploy_status`/`deploy_at` (ISO-UTC) atomar in den aktiven, einen laufenden oder den jüngsten archivierten Workflow (Suche wie `find`); `/70-deploy` ruft es vor Step 3 (`running`), nach erfolgreicher Nachprüfung (`done`) und bei Abbruch/verify-Fehler (`failed`), ohne Workflow/Issue-Nummer nicht. Neu `workflow.deploy_mode()` (`configured`/`unconfigured`/`off`); `render_plan(..., deploy=...)` akzeptiert zusätzlich diese Modus-Strings. Mit Deploy-Schritt heißt Schritt 8 „8 Code fertig“, die Deploy-Zeile zeigt ab Phase 8 `▶ Deploy  (offen)`, `(läuft)`, `✘ Deploy  (fehlgeschlagen)`, `(nicht eingerichtet)` ohne `deploy:`-Config bzw. `✔ Deploy`; „abgeschlossen“ erst mit `deploy_status=done`. Abgebrochene Workflows und solche mit `no_build_reason` haben keinen Deploy-Schritt. `deploy_configured()`, `next_step`/`expected_footer_command` bleiben unverändert. **Migration:** Bereits archivierte Workflows ohne Marker erscheinen als „Deploy offen“ (bei Bedarf `workflow.py deploy-status done <N>`); Projekte ohne Deploy setzen `deploy: {enabled: false}`, sonst zeigt der Plan „Deploy (nicht eingerichtet)“. Tests: `tests/test_plan_deploy_status_510.py`, angepasst `tests/test_herdr_plan_deploy_sessionstart_478.py`.

## [4.4.9] - 2026-10-31

Auto-/clear haengt nicht mehr an Herdrs Statuserkennung: das Plugin entscheidet mit eigenen Hook-Signalen und bestaetigt nie einen offenen Dialog. Migration: grace_s: 3 in Projekt-Configs auf 10 setzen oder loeschen.

### Fixed

- Auto-`/clear` brach an Phasengrenzen fast immer mit `ABBRUCH: wait 1/2: agent wait Exit 1 timed out waiting for agent status` ab (#506): Herdr klassifiziert den Pane per Erkennungs-Manifest, und eine lokale Regel wertet die Pflicht-Schlusszeile `❗ Du: …` als `blocked`, also nie `idle`. Der Runner fragt Herdrs Agent-Status nicht mehr ab (`agent wait`, `_wait_ready` und `READY_STATES` entfallen) und tippt nicht mehr per `agent prompt` (lehnt Herdr 0.9.5 bei `blocked` mit `agent_blocked` ab), sondern per `pane send-text <pane> <text>` + `pane send-keys <pane> enter` (beide Exit 0, sonst Abbruch); Herdr dient nur noch als Tastatur. Stattdessen schreiben die Hooks eigene Signale je Pane nach `.claude/herdr_signals/` (`herdr_bridge.record_signal`, nur mit `HERDR_ENV=1` und `HERDR_PANE_ID`, still, fail-open, Dateiname auf `[A-Za-z0-9_.-]` reduziert): `phase_listener.py` vermerkt jeden abgeschickten Prompt (`<pane>.input.json`), `session_banner.py` jeden SessionStart mit `source` (`<pane>.session.json`). Der Runner bricht nach der Grace-Zeit und direkt vor dem Tippen ab, wenn seit dem Stop-Hook eine Eingabe kam („Nutzer hat weitergeschrieben“; `maybe_auto_clear` uebergibt den Zeitpunkt als internes Runner-Argument `--since <epoch>`, ohne Argument gilt der Runner-Start), und tippt den Folgebefehl erst, wenn nach dem eigenen `/clear` ein SessionStart mit `source=clear` vermerkt ist (Frist `idle_timeout_s`, sonst „kein SessionStart(clear)“). Once-Lock, `_recheck`, `/99-reset`-Sperre und Befehlsform bleiben unveraendert.
- Auto-`/clear` bestaetigte einen offenen Berechtigungsdialog (#506, Adversary R1): Ein Stop ist nicht zwingend das Turn-Ende — blockt ein fremder Stop-Hook (`decision: block`), setzt Claude den Turn ohne `UserPromptSubmit` fort, und das blind getippte Enter beantwortete den Dialog mit „1. Yes“. Jetzt schreibt das Plugin auch Aktivitaets- und Stop-Signale je Pane: `session_singleton_guard.py guard` (PreToolUse, alle Tools, vor jedem Dialog) als erste Handlung `<pane>.activity.json` (`kind=pretooluse`), der neue leichte CLI-Modus `herdr_bridge.py signal activity` fuer die neu in `hooks/hooks.json` registrierten Events `Notification` (Matcher nur `permission_prompt`, bewusst nicht `idle_prompt`, das nach jedem Stop kaeme) und `PermissionRequest` (`kind=notification`/`permission`, ohne Ausgabe, also ohne Entscheidung), und `footer_gate.py` auf jedem Pfad `<pane>.stop.json`, vor der `since`-Bildung. Der Runner (`_check_activity`) prueft nach der Grace-Zeit, unmittelbar vor `/clear`, bei jedem Poll waehrend des Wartens auf SessionStart(clear) und unmittelbar vor dem Folgebefehl und bricht bei jedem Eingabe-, Aktivitaets- oder Stop-Signal nach `--since` bzw. nach `t_clear` + 2 s (`AC_CLEAR_TOLERANCE_S`) ab („Claude arbeitet weiter“ bzw. „Nutzer hat weitergeschrieben“). `--since` gilt nur endlich, > 0 und hoechstens 5 s in der Zukunft (`_parse_since`), sonst Runner-Start mit Hinweis im Log. Alle Schreiber legen die Marker im Basisordner des Payload-`cwd` ab (`_ac_base(cwd)`), wie Spawner und Runner. E2E-Szenarien P (fremder Stop-Hook + Bash-Berechtigungsdialog) und Q (`sleep 12`-Fortsetzung) ergaenzt.
- Auto-`/clear` tippte in den laufenden Turn, wenn ein fremder Stop-Hook laenger als grace + settle lief und erst dann blockte (#506, Adversary R2): Default `herdr.auto_clear.grace_s` steigt von 3 auf 10 s (`AC_DEFAULTS`, Template `config.yaml`; Projekte mit langsameren Stop-Hooks setzen `grace_s` hoeher, Rest siehe Known Limitations der Spec). Zwischen `pane send-text` und `pane send-keys enter` prueft der Runner erneut; kam inzwischen ein Signal, loescht `pane send-keys <pane> ctrl+u` die Zeile und nichts wird abgeschickt. Ein zusaetzlicher SessionEnd-Eintrag (`herdr_bridge.py signal activity`, nach `plan-pane-close`, timeout 2) vermerkt das Sitzungsende (`kind=session_end` mit `reason`); Sitzungsende und ein SessionStart mit `source != clear` nach dem Stop brechen ab („Sitzung beendet“ bzw. „Sitzung neu gestartet“), das SessionEnd des eigenen `/clear` (`reason=clear`) nicht. E2E-Szenario S (Stop-Hook schlaeft 8 s, blockt, Fortsetzung `sleep 3`, Default-grace) ergaenzt. **Migration:** Bestehende Projekte haben seit #467 `grace_s: 3` aktiv in `openspec.yaml`/`config.yaml` stehen; dieser Projektwert gewinnt gegen den neuen Default. Zeile auf `grace_s: 10` setzen oder loeschen.

## [4.4.8] - 2026-10-30

Auto-/clear tippt den Folgebefehl in der existierenden Form, /10-context registriert das Context-Doc, Issue-Titel per REST und ohne Steuerzeichen.

### Fixed

- Auto-`/clear` tippte nach `/clear` den Kurzbefehl (`/20-analyse #N`), der ohne installierte Aliase im TUI „Unknown command“ ergab (#499). Der Runner waehlt jetzt erst beim Senden die Form, die existiert: Kurzform, wenn `<projekt>/.claude/commands/<name>.md`, `<projekt>/.claude/skills/<name>/SKILL.md` oder dieselben Orte unter `~/.claude` den Befehl kennen, sonst `/agent-os-openspec:<name> <Argumente>` (`herdr_bridge.resolve_command_form`, fail-open zur Plugin-Form; qualifizierte Befehle bleiben unveraendert). Vermerk, Fusszeile, Log-Tag und Once-Lock bleiben in Kurzform. `/99-reset` wird nie automatisch getippt (`skip: Workflow-Abschluss bleibt manuell`, zusaetzlich Abbruch im Runner).
- `/10-context` setzte `context_file` nicht, daher scheiterte der Phasenwechsel nach `phase2_analyse` mit „context_file not set“ (#500). Step 4 nennt jetzt `workflow.py set-field context_file docs/context/[workflow-name].md` vor dem Phasenwechsel.
- Issue-Kurztitel (#492): `short_title` entfernt ANSI-Sequenzen und Steuerzeichen; Cache-Werte werden beim Uebernehmen erneut normalisiert; der Cache wird unter Sperre `issue_titles.json.lock` per Lesen-Aendern-Schreiben aktualisiert (parallele Abrufe verlieren keine Eintraege, fail-open nach ~2 s); der Titel kommt per REST (`gh api repos/{owner}/{repo}/issues/N --jq .title`) statt per GraphQL-`gh issue view`, das in gesperrten Umgebungen mit HTTP 403 scheiterte; Fehlschlaege landen mit Issue-Nummer und Grund in `.claude/issue_titles.log` (rotierend).

## [4.4.7] - 2026-10-30

Workflow-Plan-Pane: genau eines pro Session, wird beim Beenden geschlossen, nach Updates neu geoeffnet; fremde Sessions bleiben unberuehrt. Echter E2E mit Herdr.

### Fixed

- Plan-Pane-Lebenszyklus (#496): Plan-Panes blieben nach Sessionende als Zombie stehen (cwd „… (deleted)“), nach einem Update entstanden zwei, ohne aktiven Workflow blieben alte stehen, und ein wiederverwendetes Pane zeigte alten Code. Jetzt traegt jedes Plan-Pane die Tokens `owner` (das Claude-Pane), `workflow` und `version` (aus `.claude-plugin/plugin.json`); die ID-Datei `herdr_plan_pane.json` cached nur noch das cwd fuer `plan --watch --target`. Der SessionStart-Runner raeumt vorher im EIGENEN Workspace auf (`pane list --workspace $HERDR_WORKSPACE_ID`, ohne Workspace-ID wird nichts geschlossen): Panes mit geloeschtem cwd, ohne Owner, mit totem oder Nicht-Claude-Owner sowie eigene ohne aktiven Workflow, mit alter Version oder doppelt. Ein Pane, dessen Owner ein anderes lebendes Claude-Pane ist, wird nie angefasst. Der Runner laeuft auch ohne aktiven Workflow (oeffnet dann nichts). Neuer erster SessionEnd-Hook `herdr_bridge.py plan-pane-close` (Timeout 2 s, ohne schwere Imports, Zeitlimit ~1 s) schliesst bei jedem Ende ausser `/clear` das eigene Pane; der Watcher beendet sich nach drei Runden ohne lebenden Claude-Owner oder wenn seine `workflow.py` fehlt. Fail-open ueberall. Nachgeschaerft nach dem Adversary-Befund (lieber ein ueberzaehliges Pane als ein geschlossenes einer lebenden Session): Panes mit gesetztem `agent` werden nie angefasst, egal welches Label; beim Oeffnen kommt das `owner`-Token VOR dem Label (kein Fenster mehr, in dem ein gleichzeitig startender Sweep einer zweiten Session das frische Pane als Altlast schliesst); ownerlose Panes werden erst nach einem zweiten Blick (2 s) geschlossen; ohne eigenes Pane in `pane list` wird nichts getan; ownerlose Panes, die die alte ID-Datei einer lebenden Session zuordnet, bleiben. Zweite Nachschaerfung: Eine verschachtelte Claude-Session (`claude -p` aus dem Bash-Werkzeug oder einem Skript einer lebenden Session, erbt `HERDR_PANE_ID`) schloss beim Ende das Plan-Pane der Eltern; jetzt handeln Runner und `plan-pane-close` nur, wenn `CLAUDE_PID` Vordergrundprozess des eigenen Panes ist (`pane process-info`), sonst — auch im Zweifel — gar nicht. Scheitert `rename` beim Oeffnen, wird das frische Pane wieder geschlossen; eigene Panes ohne Label (Tokens owner/workflow/version) erkennen Sweep und SessionEnd als eigene; liefert `split` die eigene Pane-ID, wird abgebrochen. Echter E2E `scripts/e2e_plan_pane.sh` (Herdr 0.9.5, Szenarien a–l, u. a. gleichzeitiger Start zweier Sessions, Claude-Pane mit Label „Workflow“ und Kind-`claude -p` aus dem Bash-Werkzeug der Eltern).

## [4.4.6] - 2026-10-30

Auto-/clear haengt nicht mehr an einem Zusatzaufruf: der Grenz-Vermerk entsteht beim Phasenwechsel; echter E2E jetzt auch mit echter Phase und grossem Modell.

### Fixed

- Auto-`/clear` (#495) hing davon ab, dass Claude am Phasenende zusaetzlich `workflow.py autoclear` aufruft; liess das Modell den Aufruf weg, entstand kein Vermerk und kein `/clear`. Jetzt setzt der Phasenwechsel selbst (`record_transition`, also `workflow.py phase`, `auto-approve` und die Freigabe „approved“) den Vermerk `auto_clear_boundary` an den fuenf Phasengrenzen 1→2, 2→3, 3→4, 5→6 und 6b→7, nur bei aktivem Auto-/clear (Herdr-Pane + Opt-in) und fail-open; Ausgabe und Exit-Code des Phasenwechsels bleiben gleich. `workflow.py autoclear` bleibt als zweite Quelle. Zusaetzlich verwirft `footer_gate.py` einen vorhandenen Vermerk, wenn die Fusszeile auch im zweiten Anlauf (`stop_hook_active`) falsch ist, und `at` wird mit Zeitzone geschrieben (alte Werte ohne Zeitzone bleiben lesbar). Der E2E-Test `scripts/e2e_auto_clear.sh` prueft den Weg ohne `autoclear` und optional (`ONLY=E`) mit einem echten Plugin-Befehl (#497).

## [4.4.5] - 2026-10-30

Auto-/clear loest jetzt mechanisch aus dem Workflow-Stand aus statt aus einem Satz in Claudes Antwort; neuer echter End-to-End-Test mit Herdr.

### Fixed

- Auto-`/clear` (#467/#489) loeste im Konsumentenprojekt nie aus, weil der Stop-Hook den Satz „`/clear` ist jetzt gefahrlos“ in der Antwort verlangte und das Modell ihn weglaesst oder umformuliert (`skip: Marker fehlt oder Negativmarker`). Jetzt vermerkt `workflow.py autoclear` bei `AUTO_CLEAR=on` und aktivem Workflow die Grenze `auto_clear_boundary` (Phase, erwarteter Befehl, Zeitpunkt) im Workflow-State; `herdr_bridge.maybe_auto_clear` loest aus, wenn dieser Vermerk zu Phase und erwartetem Befehl passt. Der Negativ-Satz bleibt Veto (`skip: Negativmarker`), ohne passenden Vermerk `skip: keine Grenze vermerkt`. Der Vermerk ist ein Einmal-Signal: der erste ausgewertete Stop (Spawn, Veto, Nicht-Passen, `stop_hook_active`) verbraucht ihn, und er gilt hoechstens 15 min (`skip: Grenze veraltet`), damit spaetere Turns derselben Phase kein zweites `/clear` ausloesen. Ausgabe von `autoclear` unveraendert, fail-open (#495).

## [4.4.4] - 2026-10-30

Plan-Pane wird nach einem Claude-Neustart im selben Herdr-Pane wiederverwendet statt doppelt geöffnet.

### Fixed

- Plan-Pane (#476) oeffnete sich nach einem Claude-Neustart im selben Herdr-Pane ein zweites Mal, weil die gemerkte Pane-ID im Worktree der alten Session lag. `herdr_plan_pane.json` und der Lock liegen jetzt im `.claude/` des Haupt-Repos, je Claude-Pane mit `pane_id` und `cwd`; ein noch offener Plan-Pane wird wiederverwendet, und `plan --watch --target <pane>` wechselt je Runde in die Basis der neuen Session, auch wenn der Worktree der alten Session schon geloescht ist. Der Lock gilt je Claude-Pane (`.claude/herdr_plan_pane.lock/<pane>`; ein fehlendes `.claude/` wird angelegt), parallel startende Claude-Panes bekommen also je einen Plan-Pane. Das alte Format `{"pane_id": ...}` gilt nicht mehr als Treffer (einmalig kann ein neuer Pane entstehen) (#493).

## [4.4.3] - 2026-10-30

Auto-`/clear` greift jetzt an jeder Phasengrenze: die Befehle beenden die Antwort dort, statt den naechsten Schritt selbst zu starten.

### Added

- Plan-Pane zeigt unter dem Workflow-Namen den Titel des GitHub-Issues, gekuerzt auf hoechstens 6 Woerter. `workflow.py start` holt ihn abgekoppelt per `gh` (neue CLI `workflow.py issue-title <N>`), `plan --watch` holt einen fehlenden Titel hoechstens einmal nach. Zwischenspeicher `.claude/issue_titles.json`; ohne `gh`, Netz oder Issue entfaellt die Zeile, Start und Anzeige warten nie (#490).

### Fixed

- Auto-/clear (#467) griff an Phasengrenzen nie, weil die Befehle den naechsten Skill im selben Turn selbst aufriefen (10→20, 20→30 im Auto-Modus; 30→40, 40→50, 50→60 immer). Neue Auskunfts-CLI `workflow.py autoclear` (`AUTO_CLEAR=on|off`); bei `on` beenden 10-context bis 50-implement die Antwort mit Checkpoint und ❗Du-Zeile `/<naechster> #N`, statt den Folgeskill selbst aufzurufen (#489).

## [4.4.2] - 2026-10-30

Automatische Spec-Freigabe greift jetzt auch mit dem benutzerweiten Schalter `OPENSPEC_AUTONOMY`.

### Fixed

- **#487:** `workflow.py auto-approve` beachtet jetzt den benutzerweiten Schalter `OPENSPEC_AUTONOMY` (#481): die Modusprüfung läuft über `autonomy_mode()` statt über die Projekt-Config allein. Tests: `tests/test_auto_approve_env_487.py`.

## [4.4.1] - 2026-10-29

PO-Briefing: Ampel nur noch rot bei echten offenen PO-Entscheidungen (Auto-Modus gibt damit die meisten Specs selbst frei).

### Fixed

- **#485 (Ampel-Kalibrierung):** `po-briefer` stuft nur noch bei drei abschliessenden Gründen rot ein (Ticket-Abweichung ohne PO-Entscheidung, AC ohne Test/vage, offene PO-Entscheidung); Known Limitations, manuelle Abnahme und getroffene PO-Entscheidungen sind ausdrücklich nicht rot, „Im Zweifel rot“ entfällt, Freigabe-Frage bei grün „Keine – Ampel gruen.“. `30-write-spec` verbietet die Spec-Freigabe per Auswahldialog. Tests: `tests/test_ampel_kalibrierung_485.py`.

## [4.4.0] - 2026-10-29

Autonomie-Modus für alle Projekte einschaltbar (`OPENSPEC_AUTONOMY=auto` in `~/.claude/settings.json`); persönliche Claude-Einstellungen gegen Änderungen durch Claude geschützt (Ausweg `override`).

### Added

- **#481 (Autonomie-Modus für alle Projekte):** `OPENSPEC_AUTONOMY=auto` (getrimmt, Groß/Klein egal) unter `env` in `~/.claude/settings.json` schaltet den Autonomie-Modus benutzerweit ein. Ein Projekteintrag `autonomy.mode: manual|auto` hat Vorrang. Tests: `tests/test_autonomy_global_481.py`.

### Security

- **#481 (Schutz des Schalters):** `edit_gate.py` (Schritt 0a) und `bash_gate.py` (Schritt 1b) behandeln `~/.claude/settings.json` und `settings.local.json` wie die wirksame Gate-Config (`config_loader.user_settings_paths()`); `bash_gate.py` blockt zusätzlich Zuweisungen an `OPENSPEC_AUTONOMY` (`export`/`env`/`declare`/`set`, am Segmentanfang, eine Ebene `bash -c`). Ausweg jeweils `override`.

## [4.3.0] - 2026-10-29

Auto-`/clear` für alle Projekte einschaltbar (`OPENSPEC_HERDR_AUTO_CLEAR=1` in `~/.claude/settings.json`); `process_watchdog.py` wieder ausführbar.

### Added

- **#480 (Auto-`/clear` für alle Projekte):** `OPENSPEC_HERDR_AUTO_CLEAR=1` (auch `true`/`yes`/`on`) unter `env` in `~/.claude/settings.json` schaltet Auto-`/clear` benutzerweit ein. Ein Projektwert `herdr.auto_clear.enabled: true|false` hat Vorrang. Tests: `tests/test_auto_clear_global_480.py`.

### Fixed

- **#480 (Ausführungsrecht):** `core/hooks/process_watchdog.py` war nicht ausführbar (100644), der Aufruf in `hooks/hooks.json` scheiterte mit „Permission denied“ — der Dauerlast-Schutz (#462) lief seit 3.43.0 nie. Jetzt 100755; ein Test prüft alle in `hooks/hooks.json` registrierten Hook-Dateien.

## [4.2.0] - 2026-10-29

Herdr: Auto-`/clear` funktioniert mit echtem Herdr (Statusfeld `agent_status`), Abbruchgründe im Log; Workflow-Plan zeigt offenes Deploy und öffnet sich beim Sitzungsstart.

### Added

- **#478 (Herdr-Plan: Deploy-Schritt und Öffnen beim Sitzungsstart):** Mit `deploy:`-Config (`command` UND `verify`, dieselbe Regel wie `DEPLOY_CONFIGURED=yes`) zeigt `workflow.py plan [--watch]` nach „8 Fertig“ einen Schritt Deploy: in Phase 8 `▶ Deploy  (offen)` mit `Nächster: /70-deploy #N`, nach Archivierung `✔ Deploy`, sonst `○ Deploy`. Neu: `workflow.deploy_configured()`, `render_plan(..., deploy=False)`; ohne Deploy-Config ist die Ausgabe unverändert, `next_step`/`expected_footer_command` bleiben gleich. `session_banner.py` öffnet bei jedem SessionStart fail-open per `herdr_bridge.open_plan_pane_for_active()` den Plan-Pane, wenn ein Workflow aktiv ist (ein offener Pane wird per `pane get` wiederverwendet). Auto-`/clear` (#467) schreibt bei aktivem Opt-in jeden Skip-Grund als `skip: <grund>` in `.claude/herdr_auto_clear.log` (gleiche Zeile in Folge nur einmal). Tests: `tests/test_herdr_plan_deploy_sessionstart_478.py`.

### Fixed

- **#478 (Auto-`/clear` in echtem Herdr):** Der Runner las den Agent-Status aus `.result.agent.status`; Herdr 0.9.5 liefert `.result.agent.agent_status` — jeder Lauf brach mit „agent wait Ausgabe nicht parsbar“ ab. Jetzt `agent_status`, ersatzweise `status`. Der #467-Test-Stub liefert das echte Format.

## [4.1.0] - 2026-10-29

Herdr: Workflow-Plan als Live-Bereich rechts neben Claude (Default an, abschaltbar per `herdr.plan_pane.enabled: false`).

### Added

- **#476 (Herdr: Workflow-Plan als Live-Pane rechts neben Claude):** `workflow.py start` öffnet in einem Herdr-Pane fail-open per `herdr_bridge.open_plan_pane()` einen detachten Runner (`herdr_bridge.py plan-pane`), der den Claude-Pane nach rechts splittet (`pane split --direction right --ratio 0.75 --cwd <projekt> --no-focus`), den neuen Pane `Workflow` nennt und `workflow.py plan --watch` hineintippt. Der Plan zeigt alle Schritte (✔ erledigt, ▶ läuft, ○ offen; Fast Track ohne Kontext/Analyse/TDD-RED/Adversary) und den nächsten Befehl, zieht jede Sekunde nach und folgt `switch`, neuem `start` und dem Archiv. Neu: `render_plan`, `PLAN_STEPS`/`PLAN_STEPS_FAST`, `workflow.py plan [--watch | --open]` (`--open` ignoriert `plan_pane.enabled`), `herdr_bridge.plan_pane_settings()`/`plan_pane_enabled()`. Lock `.claude/herdr_plan_pane.lock` (O_EXCL, 30 s), gemerkte ID `.claude/herdr_plan_pane.json` (per `pane get` wiederverwendet), Log `.claude/herdr_plan_pane.log`. Config `herdr.plan_pane` (`enabled: true` Opt-out, `ratio` 0.1–0.9, Default 0.75); `herdr.enabled: false` schaltet mit ab. stdout und Exit-Code von `start` bleiben unverändert. Tests: `tests/test_herdr_plan_pane_476.py`.

## [4.0.0] - 2026-10-29

Herdr-Integration (Sidebar-Fortschritt, optionales Auto-`/clear`) und Autonomie-Modus (`autonomy.mode: auto`, Default `manual`). Die neuen Funktionen sind standardmäßig ausgeschaltet.

### Breaking

- **Gate-Config gegen Edit/Write gesperrt (#473):** Die wirksame Config (`openspec.yaml`/`config.yaml`, auch unter `.claude/`) und jede vorrangige Kandidat-Datei lassen sich per Edit/Write/MultiEdit nicht mehr ändern oder neu anlegen — auch bei `framework_disabled()`. Ausweg: der User tippt `override`; in Worktrees bleibt die eigene Kopie frei. `mv`/`rm` eines Ordners mit geschützter Config wird per Bash geblockt.
- **Grenzen für Edits auf Config und freigegebene Specs (#473, #439):** MultiEdits mit mehr als 64 möglichen Fassungen oder über dem Zeitbudget von 3 s werden fail-closed geblockt; auf eine App-`config.yaml` zusätzlich über 256 KiB oder mehr als 20 Edits. Große MultiEdits in Teilschritte zerlegen oder als Write ausführen.
- **`autonomy.mode` nur aus der wirksamen Config (#470):** Ein Eintrag in `settings.local.json` wirkt für den Auto-Modus nicht.

### Added

- **#466 (Herdr-Sidebar-Fortschritt):** Neues Utility `core/hooks/herdr_bridge.py` (kein Hook, nicht in `hooks.json`). Läuft Claude in einem Herdr-Pane (`HERDR_ENV=1`, `HERDR_PANE_ID`, `HERDR_BIN_PATH` als absolute ausführbare Datei), meldet es den Workflow-Stand per `herdr pane report-metadata --source user:openspec`: Titel `#<issue> <phase> <step>` und Tokens `workflow`, `issue`, `phase`, `step`, `next`. Aufgerufen aus `workflow.py` (`_save_active`, `start`, `switch`; Clear bei `complete`/`abandon`), `phase_listener.py` (Freigabe) und `session_banner.py` (Republish bei jedem SessionStart). Detached, ohne Shell, fail-open, ohne Einfluss auf stdout/Exit-Code; Kill-Switch `herdr.enabled: false`. `run_herdr()` ist generisch (Basis für #467). `tests/conftest.py` entfernt `HERDR_*` aus der Testumgebung. Tests: `tests/test_herdr_sidebar_466.py`.
- **#467 (Herdr Auto-/clear an Phasengrenzen, Opt-in):** Meldet die letzte Antwort im Herdr-Pane den Checkpoint "`/clear` ist jetzt gefahrlos" (außerhalb von Code-Fences, vor der letzten ❗Du-Zeile, ohne Negativmarker "`/clear` jetzt NICHT") und nennt die ❗Du-Zeile den erwarteten Slash-Befehl, startet `footer_gate.py` auf dem Pfad "Fußzeile korrekt" fail-open `herdr_bridge.maybe_auto_clear`. Ein detachter Runner (`herdr_bridge.py auto-clear`) kündigt per `notification show` an, wartet per `agent wait --until idle --until done`, prüft den Workflow-State erneut und tippt per `agent prompt` (ohne `--wait`, ohne Retry) `/clear` und danach `/<cmd> #N`. Jeder Zweifel (Timeout, `blocked`/`unknown`/`working`, State geändert, Prompt-Fehler, Deadline) bricht ab und landet in `.claude/herdr_auto_clear.log`. Once-Lock je Workflow|Phase|Befehl (10 min) in `.claude/herdr_auto_clear_state.json`. Freitext-Schritte (Freigaben) lösen nie aus. Config `herdr.auto_clear` (`enabled: false` Default, `grace_s`, `idle_timeout_s`, `announce`); `herdr.enabled: false` schaltet mit ab. Exit-Code und stdout von footer_gate bleiben unverändert. Tests: `tests/test_herdr_auto_clear_467.py`.
- **#469 (Autonomie-Schalter und Freigabe-Protokoll, Teil A von #468):** Neuer Config-Abschnitt `autonomy.mode` (`manual` Default | `auto`) in `config.yaml`; `autonomy` steht in `PLUGIN_CONFIG_KEYS` und `_FALLBACK_PLUGIN_KEYS`. `workflow.autonomy_mode()` liest ihn fail-closed (nur der exakte Literal `auto` schaltet an, jede Ausnahme ergibt `manual`). `workflow.py autonomy` druckt genau `AUTONOMY=<mode>`, Exit immer 0, ohne aktiven Workflow. Neue Workflows bekommen `approvals: []`; `workflow.record_approval(data, gate, by, reason, evidence=None)` hängt einen Eintrag (`gate`, `by`, `mode`, `at`, `reason`, `evidence`) an. `set-field approvals` ist gesperrt, Rücksprünge lassen das Protokoll stehen, `status` zeigt `Freigaben: N` mit einer Zeile je Eintrag. Kein Gate nutzt Schalter oder Protokoll bisher (kein Verhaltenswechsel). Tests: `tests/test_autonomy_schalter_469.py`.
- **#470 (Spec-Ampel, Teil B von #468):** Im Auto-Modus gibt die Ampel im unabhängigen PO-Briefing die Spec frei. `po-briefer` schreibt einen Pflichtabschnitt `## Ampel` mit genau einer Zeile `Ampel: gruen`/`Ampel: rot` (rot bei Abweichung vom Ticket, Scope-Frage, offener Entscheidung, AC ohne Test, vagem AC; im Zweifel rot). `workflow.parse_ampel(text)` liefert `green` nur bei genau einem Abschnitt mit genau einer Zeile `gruen`/`grün`/`green`, sonst `red`, wirft nie. `set-briefing` speichert zusätzlich `ampel` und `briefing_sha256` (Hash der gestempelten Datei auf Platte). Neuer Befehl `workflow.py auto-approve`: druckt `AUTO_APPROVE=done|human` + `REASON=…`, Exit immer 0, fail-closed; gibt nur frei bei Modus `auto`, `phase3_spec`, noch nicht freigegebener Spec, ADR ok, aktuellem Briefing, unverändertem Briefing-Hash und grüner Ampel — dann `_apply_spec_approval(data, "auto")` (Phase 4, `phase_transitions` mit `trigger "auto"`) und `approvals`-Eintrag `gate=spec`, `by=auto` mit Evidence; bei `human` bleibt der State byte-identisch. `next_step` meldet im Auto-Fall `Auto-Freigabe der Spec (workflow.py auto-approve)`, `status_note` verlangt dafür keine ❗Du-Zeile, Herdr zeigt `next=auto`. Im Auto-Modus verlangt `_check_po_briefing` auch im Fast Track ein Briefing (`skip_fast_track` wirkt dort nicht). `/30-write-spec` ruft nach Step 4 `auto-approve` und verzweigt, `/00-intake` beschreibt den Fast Track im Auto-Modus. Der Listener-Pfad (`approved`) bleibt unverändert. **Verhaltensänderung zu #469:** `autonomy_mode()` liest nur noch die wirksame Config-Datei (`find_config_file(find_project_root())`), nicht mehr `settings.local.json` — ein `auto` dort wirkt nicht. Tests: `tests/test_spec_ampel_470.py`; `tests/test_autonomy_schalter_469.py` patcht jetzt `workflow._effective_config` statt `config_loader.load_config`.
- **#472 (Workflow-Kette, Intake und Commit+Push automatisch, Teil D von #468):** Die Befehle verzweigen auf `workflow.py autonomy`. Bei `AUTONOMY=auto` übernimmt `/00-intake` den Track-Vorschlag ohne Rückfrage und startet den Workflow sofort (Fast Track nur bei Summe 0; die Rückfrage-STOPs bei unklarer Bug-Ursache bleiben). `/10-context` und `/20-analyse` rufen `/20-analyse` bzw. `/30-write-spec` selbst auf (bei `/20-analyse` nur ohne offene Frage); der `/clear`-Checkpointblock bleibt für Herdr-Auto-Clear (#467). `/40-tdd-red` hatte die Kette schon (nur Hinweis). `/60-validate` committet im Auto-Modus ohne Rückfrage und pusht den Feature-Branch (`git push -u origin <branch>`, nie `main`/`master`, nie `--force`); Merge, PR und Deploy bleiben beim PO, der Auto-Modus löst nie ein Deploy aus (`deploy.autonomous` bleibt eine eigene Entscheidung). Die Abschlussmeldung listet alle automatischen Freigaben über das neue Anzeige-Subkommando `workflow.py approvals [--auto]` (`APPROVALS=<n>`, je Eintrag `- gate | by | at | reason`, Exit immer 0, ohne aktiven Workflow `APPROVALS=0`). In 00/10/20/40/60 steht ausdrücklich, was immer menschlich bleibt: AMBIGUOUS, zweites BROKEN/Circuit Breaker, Override, Deploy, Stop-Lock. Skills neu generiert. Tests: `tests/test_autonomy_kette_472.py`.
- **#471 (GREEN-Freigabe automatisch, Teil C von #468):** Neuer Befehl `workflow.py auto-green`: druckt `AUTO_GREEN=done|human` + `REASON=…`, Exit immer 0, fail-closed (auch `SystemExit`). Gibt nur frei bei Modus `auto` (nur `trusted_config()`), `phase6_implement`, `red_test_done`, einem `test_output`-Artefakt der Phase `phase6_implement`, dessen jüngstes inhaltlich bestandene Tests zeigt (`qa_gate.validate_test_output(path, trusted=False)`; gelesen nur als reguläre Datei innerhalb des Projekts nach `resolve()`, Symlink/außerhalb/leer/fehlend → `human` ohne Auswertung), ohne Stop-Lock und noch ohne `green_approved` — dann `green_approved=True` und `approvals`-Eintrag `gate=green`, `by=auto`, `evidence={"artifact": <Pfad>}`. Kein Phasenwechsel, kein Marker, kein Lock; bei `human` bleibt der State byte-identisch. `post_implementation_gate.py` erlaubt im Auto-Modus nach den Phasen-Bypässen direkt (kein Lock, kein Batch-Fenster, kein Block; ein vorhandener Lock bleibt unangetastet), `workflow.autonomy_mode()` lazy, jede Ausnahme → bisheriges `manual`-Verhalten. `/50-implement` Step 6 verzweigt: `AUTONOMY=auto` → `auto-green`, bei `AUTO_GREEN=done` Zusammenfassung als Information und direkt Step 7, sonst Freigabe mit `go` wie bisher. `phase_listener.py` (`go`) unverändert. Altersgrenze (30 min) und Mindestgröße (100 Byte) bleiben aktiv, und eine Zeile mit `FAILED`/`ERROR` am Zeilenanfang oder als pytest-Ergebnis einer Testzeile ergibt `human`, auch wenn die Summary „0 failed“ zeigt. Tests: `tests/test_auto_green_471.py`.

### Security

- **#473 (Config-Edit-Schutz):** Die wirksame Gate-Config war nur gegen Bash-Schreibzugriffe geschützt (#410/#418); per Edit/Write/MultiEdit oder durch Anlegen einer vorrangigen Config-Datei ließ sie sich still ändern (Adversary-Fund F011 aus #470, z. B. `autonomy.mode: auto`). Neu in `config_loader.py`: `protected_config_paths(root, new_content=None)` (wirksame Datei plus alle Kandidaten davor in Suchreihenfolge, ohne wirksame Config alle; nachrangige bleiben frei; Root-`config.yaml` nur mit Plugin-Block im Bestand oder im neuen Inhalt, #372; wirft nie), `is_plugin_config_text(text)` (gemeinsame Erkennung mit `is_plugin_config`) und `config_path_hit` (Vergleich über normierten Pfad, `resolve()` und `samefile`). `edit_gate.py` prüft in neuem Schritt 0a — vor dem `framework_disabled`-Schnellweg und vor 1c/2/3 — das Ziel gegen diese Menge (Write: `content`; Edit/MultiEdit auf App-`config.yaml`: simulierter Inhalt über `_simulate_spec_write`) und blockt mit Exit 2, Ausweg nur „override“. `bash_gate._writes_effective_config` vergleicht gegen dieselbe Pfadmenge, damit blockt auch `echo … > openspec.yaml` neben einer wirksamen `.claude/openspec.yaml` und jedes Anlegen eines Kandidaten ohne wirksame Config. Fehler in der Pfadermittlung: fail-open. **Verhaltensänderung:** Der Schutz gilt auch bei `framework_disabled()`; `.claude/settings.local.json` bleibt vom Config-Schritt unberührt. Nach Adversary-Runde 1: `_spec_edit_variants` dedupliziert und deckelt bei 64 Fassungen (`_SpecVariantOverflow`, fail-closed) — ein MultiEdit konnte die Prüfung über das Hook-Timeout treiben; wirkt auch im Spec-Freeze (#439), der Überlauf blockt dort statt durchzulassen. `bash_gate` blockt zusätzlich `mv`/`rm`/`git rm|mv` eines Ordners innerhalb der Projektwurzel, der eine geschützte Config enthält (z. B. `.claude`). Nach Adversary-Runde 2: Da der Deckel nur die Zahl der Fassungen, nicht die Laufzeit begrenzte, wertet der Config-Schritt eine App-`config.yaml` über 256 KiB, einen MultiEdit mit mehr als 20 Edits sowie Write-Inhalt oder simulierte Fassung über 256 KiB ohne Simulation als Treffer (fail-closed, Ausweg „override“), und Simulation samt Plugin-Block-Prüfung laufen unter einem Zeitbudget von 3 s (`_SpecSimTimeout`; im Config-Schritt Treffer, im Spec-Freeze #439 Block). Tests: `tests/test_config_edit_schutz_473.py`.

## [3.43.1] - 2026-10-26

### Fixed

- **#464 (Hook-Pfad in drei weiteren Agenten):** `bug-investigator`, `feature-planner` und `po-briefer` riefen `python3 .claude/hooks/workflow.py` auf; im Plugin-Modus existiert dieser Pfad nicht (gleiche Ursache wie die Plattensuche aus #462). `bug-investigator` und `feature-planner` lösen den Hook-Pfad jetzt über denselben `_H`-Setup-Block wie die Skills auf; `po-briefer` (ohne Bash-Werkzeug) nennt `${_H}` für die vom Orchestrator auszuführende Registrierungszeile. Test: `tests/test_dauerlast_schutz_462.py` prüft, dass kein Agent mehr `python3 .claude/hooks/` aufruft.

## [3.43.0] - 2026-10-26

### Added

- **#462 (Schutz gegen Dauerlast durch Werkzeuge):** Zwei Claude-Sitzungen ließen `bfs -S dfs / -name adversary_dialog.py` laufen (31 h bzw. 1 h 23 min, Load über 100 auf dem Mac). Drei Teile: (1) `core/agents/implementation-validator.md` löst den Hook-Pfad wie die Skills über einen `_H`-Setup-Block auf (`CLAUDE_PLUGIN_ROOT` → `installed_plugins.json` → `.claude/hooks`) und ruft `adversary_dialog.py` darüber auf; der feste Pfad `.claude/hooks/` existiert im Plugin-Modus nicht und war der Anlass der Platten-Suche. (2) Neue Prüfung 1e in `bash_gate.py` (Schutz, kein Workflow-Zwang, Ausweg „override“): `find`, `bfs`, `fd`, `grep -r`, `rg`, `ag`, `ack` mit Suchwurzel `/`, `~`, `$HOME`, `/home`, `/Users`, `/root`, `/Volumes` oder `/mnt` werden abgelehnt, mit Hinweis auf den richtigen Pfad; Unterordner (`find ./docs`, `~/projekt`), Suche im Arbeitsordner und reine Erwähnungen in `echo`/`git log --grep` bleiben frei. Fail-open bei nicht zerlegbaren Befehlen. (3) Neues `core/hooks/process_watchdog.py`: Suche ab Wurzel/Home, die länger als 60 s läuft, wird mit SIGTERM beendet; andere Prozesse über 10 min und 300 s CPU-Zeit werden nur gemeldet; `xcodebuild` und `sim.sh` sind ausgenommen; keine `ulimit`-Obergrenze. Modi `hook` (PostToolUse Bash, Meldung an Claude), `end` (SessionEnd) und `service` (alle Prozesse unter einer `claude`-Instanz). Registriert in `hooks/hooks.json` (und damit im Copy-Modus). Für wartende Sitzungen ohne Hook: `scripts/install_watchdog_service.sh` installiert `scripts/launchd/com.henemm.process-watchdog.plist` (einmal pro Minute, Log `~/Library/Logs/process-watchdog.log`). **Offen:** Installation und Probelauf auf dem Mac; die Agenten `po-briefer`, `feature-planner`, `bug-investigator` nennen weiter `.claude/hooks/workflow.py` (eigene Folge-Aufgabe). Tests: `tests/test_dauerlast_schutz_462.py`.

## [3.42.2] - 2026-10-24

### Fixed

- **#445 (Sitzungs-Wächter sperrte Ordner ohne Git aus):** `session_singleton_guard.py` erzwingt die Worktree-Pflicht nur noch, wenn der Arbeitsordner oder ein Elternordner ein `.git` (Ordner oder Datei) enthält. Neue Hilfsfunktion `_is_git_dir` (reiner Dateisystem-Check, kein Subprozess); in `_do_guard` direkt nach dem Worktree-Ausstieg. Vorher blockte der Wächter Bash/Edit/Write/Task/Agent auch in Ordnern ohne Git und verwies auf `EnterWorktree`, das dort mit „not in a git repository“ scheitert — Ausweg nur per „override“. Heartbeat und Hinweistext unverändert; in Git-Projekten gilt die Pflicht wie bisher. Nicht existierender oder nicht lesbarer `cwd` gilt als „kein Git“ (fail-safe: erlauben). Bekannte Grenze: Projekte mit eigenem `WorktreeCreate`-Hook ohne Git werden nicht mehr zur Worktree-Pflicht gezwungen. Tests: `tests/test_session_singleton_guard.py`; Block-Tests in `tests/test_sync_main_169.py` laufen jetzt in einem Ordner mit `.git`.

## [3.42.1] - 2026-10-23

### Fixed

- **#453 (Beleg-Schreibsperre 1d: Restlücken aus #448):** Prüfung 1d in `bash_gate.py` blockt zusätzlich: Interpreter-Optionen mit Wert vor dem Code-Flag (`python3 -W ignore -c`, `-X utf8`, `node -r foo -e`, `node --eval`/`-p`/`--print`; `python3 -m modul` zählt wie eine Skriptdatei, ruby `-E` ist Encoding-Option, kein Code-Flag); neue Präfixe `doas`, `busybox`, `flock` (Lock-Datei, `-c CMD` wie `sh -c`), `ionice`, `setsid`, `taskset`, `chronic`, `builtin`, `xargs`; Brace-Listen (`{txt,x}`, bei Überlauf > 128 Varianten fail-closed) und Globs `*`/`?`/`[` gegen vorhandene Dateien (für `rm`/`unlink` ohne `*`); `cp`/`install -vt DIR`, `-tDIR`, `--target-directory DIR`; angehängte Optionswerte (`curl -oDATEI`, `-sSoDATEI`); `git mv` mit Beleg-Ordner als Quelle oder Ziel; `cp -r/-R/-a` nach `docs/artifacts[/<x>]`, wenn die Quelle einen `simulator-run(.txt)`-Eintrag an Beleg-Stelle hat; `shred`, `chmod`, `chown` auf den exakten Beleg-Pfad; Präfix-Zuweisungen in die Kindumgebung (`X=P sh -c '…$X…'`, `X=P python3 -c "…environ…"`, ebenso exportierte Variablen), ohne die Argumente desselben Kommandos zu ersetzen (`X=P tee $X` bleibt frei); `tar` im Packmodus mit dem Beleg als Archiv (`-cf`, `czf`, `-cvf`, `--file=`). Inline-Code wird pro Anweisung bewertet (Zeilenumbruch, `;` außerhalb von Quotes), mit einstufiger Variablen-Verfolgung (`p='…'`, `p=Path('…')`); Shell-Aufrufe (`os.system`, `subprocess.*`, `child_process`/`execSync`, `system(`/`exec(` außer als Methodenaufruf, Backticks nur bei perl/ruby, `qx`), ruby `File.write` und `open(…, mode='w')` zählen als Schreibindikator; unlesbare Quellordner brechen die Prüfung des übrigen Befehls nicht mehr ab. Behoben: Fehlalarm, wenn ein Inline-Skript den Beleg nur liest und anderswo schreibt. Bewusst frei (fail-closed per Evidence-Gate): `rm -rf docs/artifacts/<wf>`, `git rm -r`, `mkdir -p`. `_CONFIG_WRITERS`, `_copy_targets`, `hook_utils` und 1b/1c unverändert (#452). Bekannte Grenzen: nicht gelistete Präfixe (`su -c`, `runuser`, `script -c`, `unshare`, `chroot`, `watch`, `parallel`), mehrstufige Variablen-Indirektion, Globs, die erst der Befehl selbst erzeugt; `_proof_fallback` bleibt grob; Restbefunde der 2. Gegenprüfung (`cp X docs/artifacts/*` ohne `-t`, `Path(P).open('w')`, zerlegtes Wort im Brace-Überlauf, Fehlalarm bei Lesen über Shell-Aufruf) → #455. Tests: `tests/test_proof_lock_453.py`.

- **#448 (Beleg-Schreibsperre abgedichtet):** Die Simulator-Beleg-Sperre aus #447 (`bash_gate.py` Prüfung 1d, `edit_gate.py`) ließ sich mit Einzeilern umgehen (27 von 28 gemessenen Formen). 1d erkennt jetzt zusätzlich: verschachtelte Shells (`bash|sh|zsh|dash|ksh -c`/`-lc`/`-ec`, auch mit Pfad oder `sudo`, sowie `eval`) rekursiv bis Tiefe 3, `cd` in der Nutzlast nachgeführt — darüber oder bei kaputten Quotes in der Nutzlast Rückfall auf „Beleg-Pfad erwähnt + Schreibindikator“; Variablen aus Zuweisungen im selben Befehl (`X=…`, `export X=…`, `$X`/`${X}`); Inline-Interpreter (`python*`/`node`/`perl`/`ruby` mit `-c`/`-e`, per Heredoc oder Pipe), wenn der Code den Beleg erwähnt UND einen engen Schreibindikator enthält (`open(…,'w'|'a'|'x'|'+')`, `write_text`, `writeFileSync`, `shutil.copy`, `os.rename` …; reines `open(PROOF).read()` bleibt frei); Zusatz-Schreiber in eigener 1d-Tabelle (`curl -o`/`--output`, `wget -O`/`--output-document`, `patch` inkl. `-o`, `ed`/`ex`, `tar -C DIR` beim Entpacken, `unzip -d DIR` mit Ziel unter `docs/artifacts`); Präfixe (`timeout N`, `nohup`, `nice [-n N]`, `stdbuf`, `time`, `exec`); Vorfahr-/Link-Regel: `mv`, `ln` (hart und `-s`), `cp -l/-s/-al` und `rsync` mit `docs/artifacts`, `docs/artifacts/<x>` oder einem Beleg-Pfad als Quelle oder Ziel. Ziele treffen normalisiert ODER per `Path.resolve()` aufgelöst (Symlink-Ordner), im Edit-Gate ebenso — ein Projekt mit Symlink-`docs/artifacts` behält den Schutz. Die Meldung nennt die Vorfahr-Regel. `_CONFIG_WRITERS` und die Sperren 1b/1c bleiben unverändert (gleiche Lücke dort: #452). Ausnahmen in der Erkennung und kaputte Quotes auf oberster Ebene: fail-open. Skriptdatei-Aufrufe (Erzeuger `scripts/sim_proof.py`, `scripts/sim.sh`), Lesen und Doku-Erwähnungen bleiben frei. **Nebenwirkung:** `mv`/`rsync` einer Datei in `docs/artifacts/<wf>/` und `mv`/`ln` des Ordners selbst blocken jetzt (kein Override). Bekannte Grenzen: intern schreibende Skriptdateien, `xargs`/`find -exec`, zur Laufzeit zusammengesetzte Pfade, Umbenennen von `docs/` oder des Projektordners. Tests: `tests/test_proof_lock_448.py`.

## [3.42.0] - 2026-10-22

### Added

- **#447 (Evidence-Gate, opt-in, + Schreibsperre für den Simulator-Beleg):** Neues Modul `core/hooks/evidence_gate.py` mit `check_evidence(target, data, *, runner=None)` und Verifier-Registry `VERIFIERS` (erstes Mitglied `xcresult_proof`). Ein Projekt schaltet es per Config ein (`evidence_checks.phase8_complete: [{verifier: xcresult_proof, file: simulator-run.txt}]`, optional `evidence_checks.exempt_paths` als fnmatch-Muster auf repo-relative Pfade). Dann ist `phase8_complete` (auch über `complete`/`finish`, Same-Phase wie #337, und im Fast Track — dort nur für `phase8_complete`) nur mit einem Beleg `docs/artifacts/<wf>/simulator-run.txt` im Format von `scripts/sim_proof.py` erreichbar: Jede Code-Datei der #259-Änderungsmenge muss mit aktuellem Hash im Block `## Geprüfte Dateien` stehen (Obermenge erlaubt, `head:` ungebunden), `summary.json` muss zur `summary:`-Prüfsumme passen, `run.xcresult` muss existieren, und das Gate leitet das Ergebnis per `xcrun xcresulttool get test-results summary --compact` selbst neu ab (Timeout 120 s) und vergleicht `result` und die vier Zähler semantisch mit `summary.json`, `ergebnis:` und `tests:`; verlangt `Passed` und mindestens einen bestandenen Test. Der Aufruf in `workflow._validate_transition` liegt nach dem Dialog-Check (#253/#259). Ohne `evidence_checks` (fehlend, `{}` oder leere Liste) ändert sich nichts — kein Git-, kein `xcrun`-Aufruf. Kaputte Config (Struktur, unbekannter Verifier, `file` mit Pfadtrenner/`..`, nicht ladbares YAML, das `evidence_checks` nennt) weist ab; ebenso fehlender Git-Arbeitsbaum, `ChangeSetError`, Workflow-Name mit `/`/`..`, Symlink-Ausbruch aus dem Projekt, fehlendes `xcrun`, Nicht-null-Exit, ungültiges JSON und Timeout. Ausweg: gültiges „override“ des Workflows (öffnet nur das Evidence-Gate, nicht das Dialog-Gate; Hinweis „Evidence-Gate per override umgangen“ auf stderr) oder `exempt_paths`. **Schreibsperre (gilt in allen Projekten, auch ohne Config):** `edit_gate.py` blockt Write/Edit auf `docs/artifacts/<wf>/simulator-run.txt` und alles unter `docs/artifacts/<wf>/simulator-run/`; `bash_gate.py` (Prüfung 1d, bei Workflow-Durchsetzung, vor dem Git-Schnellweg) blockt echte Schreibziele dorthin (Umleitung, `tee`, `cp`, `mv`, `sed -i`, `rm` usw. wie in `_segment_write_targets`, zusätzlich `cp`/`mv`/`install`/`ln` in den Ordner `docs/artifacts/<wf>/`). Lesen, Doku mit Pfad-Erwähnung und der Erzeuger-Aufruf (`scripts/sim.sh test-proof`, `python3 scripts/sim_proof.py …`) bleiben frei. **Nebenwirkung:** Konsumenten mit eigenen Dateien `docs/artifacts/*/simulator-run.txt` bzw. Ordnern `docs/artifacts/*/simulator-run/` können diese nicht mehr per Write/Edit oder Bash-Schreibbefehl ändern oder löschen. Bekannte Grenzen: älteres `run.xcresult` wiederverwendbar (`head:` ungebunden), Testklasse nicht gegen die Spec geprüft, Sperre wirkt nur über die Hooks, „override“ ist workflow- statt gate-gebunden. Tests: `tests/test_evidence_gate_447.py`.

### Fixed

- **#440 (Spec-Freeze: Fortsetzungszeilen unter `- Test:` eingefroren):** Im AC-Abschnitt einer freigegebenen Spec ist nur noch die eingerückte `- Test:`-Zeile selbst beweglich; jede Folgezeile (auch tiefer eingerückt) zählt zum Teil-Hash (`hook_utils._spec_ac_frozen_lines`, fail-closed). Die Wörterliste `_SPEC_AC_TEXT_RE` entfällt — sie ließ sich mit Fließtext, „A C-31“, kyrillischem „А“, Soft-Hyphen oder Zero-Width-Space umgehen. Robustheit: `hook_utils.get_tool_input` liefert nur ein dict (sonst `{}`), `edit_gate.py` lässt einen Payload ohne gültigen Zeichenketten-Pfad (`file_path` als Zahl/Liste/`null`, `tool_input` kein Objekt) mit Exit 0 durch statt mit Traceback abzustürzen. **Migration:** Specs ohne Fortsetzungen behalten ihren Teil-Hash byte-identisch; bei Specs mit Fortsetzungen unter `- Test:` ändert er sich, ihre Briefings gelten als veraltet → `workflow.py set-briefing` erneut ausführen (vor der Freigabe) bzw. Rücksprung nach `phase3_spec`, neues Briefing, neue Freigabe. Bekannte Grenzen: Die `- Test:`-Zeile selbst bleibt beweglich und darf beliebigen Text tragen; das Umbrechen einer `- Test:`-Zeile ist künftig eine Spec-Änderung (Test-Zeile daher einzeilig schreiben). Tests: `tests/test_spec_freeze_continuation_440.py`, `tests/test_spec_freeze_partial_hash_439.py`.

## [3.41.0] - 2026-10-14

### Added

- **#439 (Spec-Freeze nur für den freigegebenen Teil):** Nach der Freigabe sperrt `edit_gate.py` (Schritt 1d) nur noch den freigegebenen Teil der Spec. Neue Funktion `hook_utils.frozen_spec_sha256` (re-exportiert als `workflow.frozen_spec_sha256`) hasht nur die eingefrorenen Abschnitte; beweglich sind Frontmatter, die H2-Abschnitte Known Limitations/Bekannte Einschränkungen, Implementation Details/Implementierungsdetails, Changelog, Test Plan/Testplan, Approval/Freigabe sowie im AC-Abschnitt die eingerückten `- Test:`-Zeilen (ohne Fortsetzungszeilen, siehe #440). Alles andere bleibt eingefroren (fail-closed); Überschriften nach CommonMark (0–3 Leerzeichen, `##` + Leerzeichen/Tab), Code-Fences mit ``` und `~~~`, Zeilenenden `\r\n`/`\r` normalisiert. Das Gate simuliert die neue Fassung (Edit, MultiEdit sequentiell, Write) und vergleicht den Teil-Hash; nicht berechenbare Edits blocken mit „Edit präzisieren oder Write verwenden“. `set-briefing` schreibt einen Doppelstempel (`spec_sha256` bleibt Gesamt-Hash, neu `spec_frozen_sha256`) in State und Briefing-Frontmatter; `_check_po_briefing` und `scripts/ci_spec_gate.py` prüfen bevorzugt den Teil-Hash (CI: Byte-Gesamt-Hash als Fallback für ältere `workflow.py`-Kopien). Legacy-Briefings ohne Teil-Hash behalten den Gesamt-Freeze, bis `set-briefing` sie migriert; nach der Freigabe ist `set-briefing` nur noch für diese Migration erlaubt (gleiche Briefing-Datei, Gesamt-Hash passt exakt). `edit_verify.py` protokolliert Änderungen an beweglichen Teilen in `spec_post_approval_edits` (fail-open). **Breaking:** „override“ öffnet den Spec-Freeze nicht mehr — Änderungen am Freigegebenen gehen nur über `workflow.py phase phase3_spec`, neues Briefing, neue Freigabe. Legacy-Hashfunktionen unverändert. Bekannte Grenzen: Bash-Schreibwege auf die Spec bleiben ungedeckt; Setext-Überschriften gelten nicht als Abschnittsgrenze. Tests: `tests/test_spec_freeze_partial_hash_439.py`.
- **#424 (Ausgang „nichts bauen“):** `workflow.py no-build --reason "…"` (nur in phase1/phase2) hält die PO-Entscheidung „nichts bauen“ im Workflow fest. Die Fußzeile nennt danach `/99-reset #N`, und `/99-reset` archiviert solche Workflows per `abandon`.

### Fixed

- **#404 F003 (QA-Stempel nicht fälschbar):** `workflow.write_qa_run_stamp` schreibt `qa_run_stamp` nur noch, wenn der Einstiegspunkt des Prozesses genau die `qa_gate.py` neben `workflow.py` ist (Ort, nicht nur Dateiname); `python3 -c`-Import, fremde Skripte und gleichnamige Fremddateien erhalten `PermissionError`. Zusätzlich blockt `bash_gate.py` (neuer Block 3c) Bash-Kommandos, die `write_qa_run_stamp`/`qa_run_stamp` zusammen mit einer Python-Ausführung nennen; Freitext (`--body`, `-m`) und reine Suchbefehle bleiben frei. Bekannte Grenzen: Wer `__main__.__file__` bewusst überschreibt, umgeht die Prüfung (echte Sicherheit erst mit Teil B, Gegenprüfung beim Lesen); die Bash-Regel prüft das Wort `python` im ganzen Kommando und blockt daher in seltenen Fällen auch `grep qa_run_stamp … | grep python`. Tests: `tests/test_qa_stamp_forgery_404.py`.
- **#411 (Immer-erlaubt-Liste: Pfad-Randfälle):** `hook_utils._relative_for_allowlist` (Freigabe-Liste von `tdd_enforcement` und `post_implementation_gate`) normalisiert den relativen Pfad jetzt per `posixpath.normpath`, bevor das Worktree-Präfix abgeschnitten wird: `docs/../src/x.py` gilt als Code-Datei statt als frei; Ausbrüche nach oben (`../x`, `docs/../../x`, `.claude/worktrees/a/../../../src/x.py`) sind nicht frei. Ein NUL-Byte im Pfad (absolut wie relativ) ergibt „nicht frei“ statt eines Absturzes mit Exit 1. Verschachtelte Präfixe `.claude/worktrees/<a>/.claude/worktrees/<b>/` werden vollständig entfernt. Harmlose Pfade (`docs/a.md`, `./docs/a.md`, `.claude/x`) bleiben frei; Aufrufer unverändert. Bekannte Grenze: Symlinks in relativen Pfaden werden weiter nicht aufgelöst. Tests: `tests/test_always_allowed_worktree_409.py`.
- **#405 (Rücksprung setzt Freigaben zurück):** Ein Rücksprung auf eine frühere Phase (`workflow.py phase`) setzt `spec_approved` (Ziel vor `phase4_approved`) und `green_approved` (Ziel vor `phase6_implement`) zurück. Ein erneutes `approved` wirkt damit wieder, und eine alte Freigabe gilt nicht für eine geänderte Spec. Die Herabstufung auf `feature-fast` bleibt nach einem Rücksprung gesperrt (`_ever_approved`).
- **#417 (bash_gate: Worktree-Sitzung schreibt per Bash nicht in den Haupt-Ordner):** Neue Prüfung 1c direkt nach 1b: Liegt das Arbeitsverzeichnis in einem Worktree (`<haupt>/.claude/worktrees/<name>`), endet ein Befehl mit Exit 2, dessen echtes Schreibziel (Umleitung `>`/`>>`/`>|`/`&>`, `cp`/`mv`/`install`/`ln`, `tee`, `sed -i`, `perl -i`, `dd of=`, `touch`, `truncate`, `rm`/`unlink`, `yq -i`, `git checkout|restore|rm|mv` inkl. `git -C <pfad>`; bei `mv` zählt auch `-t DIR`/`--target-directory=`) unter dem Haupt-Ordner, aber nicht im eigenen Worktree liegt; fremde Worktrees bleiben gesperrt wie beim `worktree_write_guard`. Ziele werden gegen die über `cd`/`pushd`/`popd` nachgeführte Basis mit `expanduser` + `resolve()` aufgelöst (`~`, `..`, Symlinks, Leerzeichen im Pfad). Die Zielerkennung aus #418 ist dafür als gemeinsame Hilfsfunktion `_segment_write_targets` herausgezogen; 1b nutzt sie unverändert und läuft vor 1c (Config-Meldung aus #410 bleibt). Gilt auch ohne Workflow und bei `framework_disabled()` (Schutz, kein Workflow-Zwang); Ausweg „override“. Lesen, Schreiben im eigenen Worktree, `workflow.py`, `git add`/`log`/`status`, `gh` und Haupt-Ordner-Sitzungen bleiben unverändert; nicht auflösbare Ziele (`$VAR`, Glob, Backtick) und nicht zerlegbare Befehle: fail-open. Bekannte Grenzen: kein Sandbox-Ersatz — `python -c`, `sh -c`/`bash -c` mit Variablen, `eval`, Backticks und selbst schreibende Skripte bleiben unerkannt (vorsätzliche Umgehung: #416); `patch`, `ex -s`/`vim -c`, `git apply` nicht abgedeckt; `cd` in Subshells/`||`-Zweigen linear nachgeführt; `popd` wird nicht als Stack geführt (konservativ: alte Basis und cwd bleiben im Spiel); `mkdir` sowie `git add`/`reset`/`pull`/`switch` (auch mit `-C` bzw. nach `cd`) nicht erfasst. Symlinks im Worktree, die auf den Haupt-Ordner zeigen (z. B. `node_modules`), lösen per `resolve()` dorthin auf — `rm`/`mv`/`ln -sfn`/`touch` auf den Link selbst blocken (Fehlalarm, Ausweg „override“). Ebenfalls nicht erfasst: `git --work-tree=…`, zusammengeschriebenes `-C<pfad>` und ein in einem anderen Worktree verschachtelter Worktree (gieriger Pfad-Regex, identisch zum `worktree_write_guard`). Tests: `tests/test_bash_gate_main_write_417.py`.
- **#421 (RED-Gate: Compiler-Quellzeilen-Echo kein Platzhalter):** `tdd_enforcement` überspringt bei der Platzhalter-Suche das Quellzeilen-Echo des Compilers (`NN | code`, Swift-6-Diagnosestil, auch mit ANSI-Farbcodes; neue `_COMPILER_ECHO_RE` auf der ANSI-bereinigten Zeile in `_iter_frame_lines`). Ein echtes RED-Artefakt, dessen zitierte Quellzeile das Wort „placeholder“ enthält, wird nicht mehr abgelehnt. Wortliste, Fehler-Evidenz-Prüfung (`_FAILURE_RE`) und Blockier-Meldung (Originalzeilennummer) unverändert; unnummerierte Gutter- und Tabellenzeilen (`| TODO |`) bleiben Funde. Tests: `tests/test_tdd_enforcement_compiler_echo_421.py`.
- **#425 (Folgebefunde aus #422):** F001: Der Leserkern gilt nur noch bei `st_nlink > 1` als harter Verweis (neue Naht `hook_utils._read_checked_fd`); `nlink == 0` heißt „nach dem Öffnen ersetzt“ und liefert den vollständigen alten Stand, der Fehlalarm beim gleichzeitigen Ersetzen durch einen Schreiber entfällt. F002: Der atomare Schreiber nutzt einen zielunabhängigen tmp-Namen (`.` + 16 Hex + `.tmp`), Ziele bis 255 Zeichen sind schreib- und lesbar. F003: `override_token.create_token`/`remove_token` reichen `UnsafeStateError` durch; `phase_listener` meldet einen Token-Fund als Warnung („Override-Token nicht geschrieben“) und gibt keine falsche Erfolgsmeldung mehr aus. Bewusst ausgenommen: `qa_gate.py:544` (`st_nlink != 1` auf einer frisch angelegten Artefaktdatei, Schreibpfad ohne Wettlauf). Tests: `tests/test_state_followups_425.py`.
- **#422 (Zustandsdateien prüfen an der Quelle):** Die übrigen Zustandsdateien unter `.claude/` werden wie der Workflow-State aus #416 nur noch aus einer eigenen normalen Datei gelesen (gemeinsamer Kern, neuer Leser `hook_utils.read_state_text`). Verhalten bei Verweis (harter Link, Symlink auf Datei, Ordner oder `.claude`): `user_override_token.json` gibt nichts frei; der Freigabevermerk `user_approved_validation_<wf>` gilt als nicht vorhanden; `stop_lock.json` gilt als gesperrt, solange der Verweis besteht (gemeinsame Prüfung `hook_utils.is_stop_locked` für `edit_gate` und `bash_gate`); `pending_validation_<wf>.json` blockt mit Meldung, nie Exit 1; `footer_gate_state.json` gilt als leer (Gate prüft, Log); Einträge in `session-locks/` werden übersprungen (`_read_entries`, `workflow.py sessions`); `active_workflow` gilt als nicht vorhanden (Log, Rückfall auf `settings.local.json`). Neuer sicherer Schreiber `hook_utils.atomic_write_text` bzw. `atomic_write_json(..., root=)`: prüft die Ordnerkette per `dir_fd` mit `O_NOFOLLOW`, schreibt per tempfile + `os.replace` und verändert ein Verweisziel nie; Fund in der Kette → nichts geschrieben. Ohne `root` bleibt das alte Verhalten. Bekannte Grenzen aus #416 gelten weiter: Link anlegen, schreiben, Link löschen hinterlässt eine normale Datei mit gefälschtem Inhalt; direktes Schreiben ohne Link bleibt Sache der Textprüfung (#407/#410) und der Config-Sperre (#418). Bewusst ungeprüft: `settings.local.json` (gehört Claude Code, Dotfile-Symlinks sind dort legitim) und `migrate_state.py` (manuelles Einmalwerkzeug ohne Gate-Wirkung). Tests: `tests/test_state_files_source_422.py`.
- **#416 (State-Leser prüfen an der Quelle):** Neuer sicherer Leser `hook_utils.read_state_json(path, root=None)`: öffnet `.claude/workflows/<wf>.json` (auch `_archive/`) per `dir_fd`-Walk ab der per `realpath` aufgelösten Projektwurzel mit `O_NOFOLLOW` und prüft per `fstat` auf demselben Deskriptor `S_ISREG` und `st_nlink == 1` (kein TOCTOU). Harter Verweis, Symlink auf die Datei, auf `.claude/workflows` oder `.claude` selbst sowie Nicht-Regulärdateien ergeben `UnsafeStateError` (erbt bewusst nicht von `OSError`/`ValueError`); die Meldung nennt Pfad, Grund und den Bereinigungsweg (Verweis bzw. State entfernen, Workflow frisch starten), repariert wird nichts. Fehlende Datei und kaputtes JSON wie bisher; eine Wurzel hinter einem Symlink (`/tmp` → `/private/tmp`) löst nicht aus. Verhalten je Leser: `workflow.py`-CLI exit 1 mit Meldung, `read_active_workflow_fast` wirft `UnsafeStateError` statt gefälschte Daten zu liefern, `session_singleton_guard` liefert `None`; `edit_gate`/`tdd_enforcement` blocken Code-Edits (Always-Allowed bleibt frei); `bash_gate` verweigert nur state-abhängige Freigaben (Commit), übrige Befehle laufen, damit bereinigt werden kann; `phase_listener`, `footer_gate` und `post_implementation_gate` bleiben fail-open mit Warnung, `phase_listener` schreibt dabei weder Phasenwechsel noch Freigabe (Override-Token entfällt, Stop-Lock wirkt weiter) und speichert den State künftig atomar; `adversary_dialog` gewährt keinen Fast-Track, die Metriken warnen ohne Schreiben, `required-files` endet mit Exit 1; die Lesen-Ändern-Schreiben-Stellen (`edit_gate` LoC-Delta, `bash_gate` e2e-Scope, `post_bash`) schreiben bei Fund nicht zurück; `workflow.py cleanup-stale-locks` überspringt einen Workflow mit unsicherem State (SKIPPED mit Grund) und löscht seine Sperren nicht. `workflow._atomic_write` delegiert an das neue `hook_utils.atomic_write_json` (tempfile + `os.replace`). F004 aus #410 gilt damit als aufgelöst. Bekannte Grenzen: Link anlegen, durch ihn schreiben, Link löschen hinterlässt eine normale Datei mit gefälschtem Inhalt; direktes Schreiben ohne Link bleibt Sache der Textprüfung; ein Symlink von außen auf den Ordner (`ln -s .claude/workflows docs/w`) ist beim Lesen über den echten Pfad nicht erkennbar; ein fremder unsicherer State blockt Code-Edits über `edit_gate` auch dann, wenn der aktive State nicht betroffen ist (Bereinigungsweg steht in der Meldung). Tests: `tests/test_state_reader_source_416.py`.
- **#418 (bash_gate: Config-Sperre trifft nur Schreibziele):** Prüfung 1b vergleicht nicht mehr „irgendein Schreib-Indikator plus irgendein Argument“, sondern nur die tatsächlichen Schreibziele (`_config_write_targets`) mit der wirksamen Config. Lesende Befehle mit Umleitung oder Kopierziel bleiben frei (`cat openspec.yaml > copy`, `cp openspec.yaml backup.yaml`, `cp -t backup/ openspec.yaml`). Neu geblockt: `sed --in-place`/`-ni`/`-i ''`, `perl -pi`/`-i.bak`, `>|`, `&>`, `git checkout`/`git restore`/`git rm`/`git mv` auf die Config, `ln -sf`, `install`, `dd of=`, `yq -i`, `cp x -t DIR`. `cd`/`pushd` im selben Befehl wird nachgeführt (`cd docs && sed -i … ../openspec.yaml` blockt, `cd docs && sed -i … openspec.yaml` trifft `docs/openspec.yaml` und ist frei); nicht auflösbare `cd`-Ziele und `popd` prüfen gegen alte Basis und cwd. `WRITE_INDICATORS` und Prüfung 3a/3b unverändert. Bekannte Grenzen: `patch`, `ex -s`/`vim -c`, `git apply` nicht abgedeckt; `cd` in Subshells/`||`-Zweigen linear nachgeführt; Textprüfung umgehbar (#416), Hauptordner allgemein #417. Tests: `tests/test_bash_gate_config_lock_418.py`.
- **#410 (bash_gate: Restlücken in Prüfung 3b, wirksame Config):** Bei aktivem Workflow erkennt Prüfung 3b jetzt Globs im letzten Pfadteil (`cp|ln|mv .claude/workflows/fix* docs/x/`, eigene Liste `PROTECTED_GLOB_PATTERNS`), Ordner-Token mit `/.`, `/..` und `//` (`rsync -a docs/w/ .claude/workflows/.`, `ln -s .claude//workflows d`) und nackte `workflows`/`.`-Token nach `cd`/`pushd .claude` (`cd .claude && ln -s workflows ../w`). Neu: Schreibzugriffe per Bash auf die **wirksame** Gate-Config (`find_config_file(find_project_root())`, im Worktree die Datei im Hauptordner) enden mit Exit 2, auch ohne Workflow und vor dem Git-Schnellweg; Ausweg nur „override“ (gibt die Config frei, nicht den Workflow-State). Worktree-Kopie, Lesen und App-`config.yaml` bleiben frei. Bekannte Grenzen: Ordner und Schreibbefehl in getrennten Segmenten sowie `xargs`/`find`/`tar` (F004), `cat .claude/workflows/fix* > docs/x` als hinnehmbarer Fehlalarm, Textprüfung grundsätzlich umgehbar (Prüfung an der Quelle: #416; allgemeiner Hauptrepo-Schutz: #417). Tests: `tests/test_bash_gate_state_integrity_410.py`.

## [3.40.0] - 2026-10-09

### Added

- **#345 (qa_gate führt Tests selbst aus, Scheibe 1):** `qa_gate.py --run [--timeout <s>] [--checklist <md>] [--screenshot <png>] [--infra] [--no-visual <Text>]` startet den in `config.yaml` hinterlegten Testbefehl `qa_gate.test_command` selbst (`bash -o pipefail`, eigene Prozessgruppe), spiegelt die Ausgabe live und schreibt sie fest nach `docs/artifacts/<workflow>/test-run-output.txt`. Die Kommandozeile nimmt keinen Befehl und kein `--out` an; Befehlstext, `--out`, unbekannte Optionen, ungültiges `--timeout` und ein fehlender/leerer `qa_gate.test_command` enden mit Exit 1, bevor etwas läuft. Urteil „rot gewinnt“: Exit ≠ 0 oder Timeout (`--timeout` > `qa_gate.run_timeout` > 540 s, ganze Prozessgruppe wird beendet) → BROKEN; bei Exit 0 entscheidet die bestehende Textauswertung, unbekanntes Format → AMBIGUOUS („Exit 0, Ausgabe nicht auswertbar“). Nach jedem Lauf steht der Stempel `qa_run_stamp` (Exit-Code, SHA-256 von Ausgabe und Befehl, nie der Befehlstext) im Workflow-State; er ist per `set-field` gesperrt und wird nur über `workflow.write_qa_run_stamp` (Import, kein CLI-Befehl) geschrieben. Der Datei-Modus bleibt unverändert und vermerkt `source: "file"`. `bash_gate.py` bleibt unverändert. `config.yaml` dokumentiert den neuen Abschnitt `qa_gate:` (`test_command`, `run_timeout`). ADR-0345. Tests: `tests/test_qa_gate_run_345.py`.

### Fixed

- **#409 (TDD- und Review-Gate im Worktree wirkungslos):** `tdd_enforcement.py` und `post_implementation_gate.py` gaben jede Datei frei, deren absoluter Pfad irgendwo `.claude/` enthielt. Da jeder Worktree unter `<repo>/.claude/worktrees/<name>/` liegt, galten in Worktree-Sitzungen auch `src/x.py` oder `.github/workflows/ci.yml` als „immer erlaubt“. Beide Gates nutzen jetzt den gemeinsamen Helfer `hook_utils.is_hook_always_allowed`: Er bewertet den Pfad relativ zur Worktree- bzw. Projektwurzel (längste Wurzel zuerst, `is_relative_to`), schneidet `.claude/worktrees/<name>/` ab und verankert `.claude/` am Wurzelanfang; ein Vorfahren-Ordner `docs/` oder `specs/` gibt das Projekt nicht mehr frei. Die Freigabe-Liste selbst ist unverändert und bewusst nicht an `edit_gate.py` angeglichen. **Hinweis Scharfschaltung:** Beide Gates greifen in Worktree-Sitzungen jetzt erstmals tatsächlich. Projekte, die beim Update in phase6 stehen, sind sofort betroffen: RED-Artefakte zählen nur 24 h, danach blockt `tdd_enforcement` jeden Nicht-Doku-Edit bis zu einem frischen Artefakt; `tests/` (ebenso `.json`, `.yml`, `scripts/`) ist in diesen beiden Gates nicht frei, `post_implementation_gate` blockt nach dem Batch-Fenster also auch Test-Edits bis zur Freigabe mit „go“. Bewusste Lockerung: Pfade außerhalb von Projekt und Worktree (Memory, Scratchpad, `/tmp/x.py`) sind jetzt frei, wie in `edit_gate.py` (#80). Tests: `tests/test_always_allowed_worktree_409.py`.
- **#407 (bash_gate: Verweise und Ordner-Operationen auf Zustandsdateien):** Prüfung 3b erkennt bei aktivem Workflow `ln`, `link`, `install` und `rsync` als Kommandowort (Segmentanfang, nach `;`/`&&`/`||`/`|`/`(`, nach `sudo`/`env`/`VAR=x`, im Roh-Scan auch in `sh -c "…"`/`eval "…"`) als Schreibzugriff — `ls -ln`, `pip install`, `npm install` zählen nicht. Neue Liste `PROTECTED_DIR_TOKEN_PATTERNS` schützt die Ordner `.claude` und `.claude/workflows` als ganzes Token (auch mit `./`, absolutem Pfad, abschließendem Slash), wenn im selben Segment ein Schreib-/Verweisbefehl steht (`ln -s .claude/workflows docs/w`, `mv`/`cp -r`/`rsync` auf den Ordner). `.claude/worktrees/…` und `.claude/hooks` als Ordner bleiben frei. Ohne aktiven Workflow unverändert. Blockmeldung bleibt „Direct state file manipulation“. Tests: `tests/test_bash_gate_ln_state_407.py`.
- **#235 (Fußzeilen-Regel widersprach sich):** Der Versions-Marker-Baustein verlangte, Phase und Schritt „wörtlich“ aus dem Hinweis von Turn-Beginn zu übernehmen, und zugleich nach einem eigenen Phasenwechsel den neuen Stand. Jetzt gilt eine Regel: Die Fußzeile gibt den Stand am Ende der Nachricht wieder; nach einem eigenen Wechsel zählt `workflow.py status`. `/40-tdd-red` nannte im Abschlussblock `phase5_tdd_red` als aktuelle Phase, obwohl der Befehl direkt davor `phase6_implement` setzt; er nennt jetzt beide. Tests: `tests/test_skills_sync.py`.
- **#400 (Kurzbefehl-Wartung robust):** Start-Hinweis und `setup.py --refresh-aliases` überspringen Symlinks in `.claude/commands`, statt durch sie in fremde Dateien zu schreiben oder sie zu löschen. Eine schreibgeschützte Datei stoppt die Wartung nicht mehr; die übrigen Kurzbefehle werden trotzdem erneuert. Übersprungenes wird gemeldet („Kurzbefehle aktualisiert (N) · M übersprungen“ bzw. `Skipped: …` und `K skipped` in der Schlusszeile). `alias_sync.refresh_aliases` nimmt dafür optional `skipped=` entgegen; die Rückgabe bleibt `(erneuert, gelöscht)`. Tests: `tests/test_alias_sync_robust_400.py`.

### Changed

- **#187 (Zweck vor Ticket):** `/01-feature` und der `feature-planner` legen ein Issue erst an, wenn der PO den Zweck (Nutzerproblem und riskanteste Annahme, zwei bis drei Sätze) bestätigt hat. Bewusst kein neues Gate und keine Pflichtsektion in der Spec.
- **#190 (Gegenbefunde in der Analyse):** Die strategische Bewertung in `/20-analyse` nennt Befunde, die gegen den Plan sprechen, und tabelliert bei Mess- oder Variantenvergleichen alle Varianten mit Zahlen vor der Empfehlung. Bewusst kein Pflichtabschnitt und keine Baseline-Regel im Core.
- **#399 (Start erledigt Wartung selbst):** Der Start-Hinweis nennt keine Befehle mehr, sondern behebt ungefährliche Fälle selbst. Veraltete Kurzbefehle in `~/.claude/commands` werden aufgefrischt (gleiche Regeln wie `setup.py --refresh-aliases`, gemeinsame Kernlogik `alias_sync.refresh_aliases`), ein sauberer Haupt-Ordner hinter dem Remote wird fast-forward nachgezogen (nur wenn die Sitzung im Haupt-Ordner startet; Abbruch per SIGTERM). Sichtbar bleibt Klartext („Kurzbefehle aktualisiert (N)“, „Projektstand aktualisiert (N Änderungen)“). Was nicht automatisch geht (Projekt-Kurzbefehle, Haupt-Ordner mit lokalen Änderungen), geht nur als `additionalContext` an Claude. Nach Kontext-Kompaktierung keine Wartung. Hook-Timeout 5 → 10 s. Tests: `tests/test_session_banner.py`, `tests/test_banner_behind_origin_185.py`.

- Doku zu #72: README-Schnellstart empfiehlt `--update` statt `--update --force` (sonst gingen lokale Anpassungen verloren); CLAUDE.md beschreibt das Manifest-Verhalten von `--update`.

## [3.39.0] - 2026-10-07

### Fixed

- **#72 (Update überschreibt lokale Anpassungen still):** `setup.py --update` ersetzte jede Hook-, Befehls-, Agent- und Tool-Datei, deren Inhalt von der Framework-Fassung abwich, auch bewusst ergänzte Abschnitte in Projekt-Agenten. Jetzt merkt sich `.claude/framework_manifest.json` den Hash dessen, was das Framework zuletzt geschrieben hat.
  - **Lokal geändert:** Die Datei bleibt stehen. Hat sich die Framework-Fassung seitdem geändert, landet sie als `<name>.new` daneben, und das Update meldet die Datei unter „LOKAL GEAENDERT“. Jede neue Framework-Fassung wird nur einmal angeboten: Nach dem Zusammenführen kommt die Warnung nicht bei jedem Update wieder.
  - **Unverändert:** Die Datei wird wie bisher aktualisiert.
  - **Installation ohne Manifest:** Die Datei wird einmal überschrieben, die alte Fassung unter `.claude/update-backups/<zeit>/` gesichert und gemeldet.
  - **`--force`** ersetzt weiterhin alles.
  - **Module:** Dieselbe Regel gilt für Modul-Dateien (Hooks, Agenten, Befehle, Tools, Standards, Vorlagen, Modul-Config), die ein Update bisher ungeprüft neu kopierte.
  - README: `--update` ist kein Probelauf; der Abschnitt beschreibt jetzt das tatsächliche Verhalten.
  - Tests: `tests/test_setup_update_keeps_local_72.py`.

## [3.38.8] - 2026-10-07

### Changed

- README: Befehlsanzahl (15), Alias-Empfehlung pro Projekt statt global (#87), Aufräumen verwaister Kurz-Aliase (`--refresh-aliases`/`--remove-aliases`) dokumentiert.

### Fixed

- **#382 (Banner liest core.sshCommand zu oft):** `session_banner._git` las vor jedem der rund fünf Git-Aufrufe `core.sshCommand` mit festem 1-s-Timeout, obwohl nur der Fetch ssh nutzt. Ein hängendes `git config` konnte so das 4-s-Budget sprengen. Jetzt liest nur der Fetch die Einstellung, höchstens 1 s und innerhalb seines eigenen Timeouts. Tests: `tests/test_banner_ssh_config_382.py`.

## [3.38.7] - 2026-10-07

### Fixed

- **#388 (qa_gate und Swift Testing):** xcodebuild zählt `@Test`-Tests nicht in der Zeile `Executed N tests`. Ein Lauf nur mit Swift-Testing-Suite galt deshalb als „0 tests executed“, ein voller Lauf meldete nur die XCTest-Zahl. Jetzt wertet `qa_gate.py` die Swift-Testing-Summary (`Test run with N tests … passed|failed`) bzw. nach xcbeautify die `✔`/`✘`-Zeilen und `Suite "…" passed|failed` aus und addiert sie zur XCTest-Zahl. Jede `✘`-Zeile und jede fehlgeschlagene Suite macht den Lauf rot. Ebenso rot ist ein Abbruch: `** TEST FAILED **`, `** BUILD FAILED **`, `Testing failed:` oder ein Neustart nach einem Crash. Eine grüne Summary vor dem Crash zählt dann nicht. Erkannt werden auch die SF-Symbol-Ausgabe auf macOS (􁁛/􀢄), Suite-Namen ohne Anführungszeichen und Fehlerzeilen mit abweichendem Leerraum. „Bestanden mit bekanntem Problem“ (`withKnownIssue`: `✖ … recorded a known issue`, `✖ … passed after … with 1 known issue`) zählt nicht als Fehlschlag; `✘` bleibt immer rot. Swift Testing wird nur an seiner typischen Form erkannt (Glyphe plus `… passed|failed after`). Eine zufällige Zeile im Log eines anderen Runners aktiviert den Zweig also nicht, und ein grünes Swift-Ergebnis überstimmt kein rotes pytest-, go-, cargo-, mocha- oder jest-Ergebnis. Tests: `tests/test_qa_gate_swift_testing_388.py`.

## [3.38.6] - 2026-10-06

### Fixed

- **#387 (tdd_enforcement ohne Korrekturweg):** Ein falsch registriertes RED-Artefakt blockierte Edits dauerhaft, weil `add-artifact` nur anhängt und `set-field` `test_artifacts` nicht setzen darf. Neu: `workflow.py remove-artifact <pfad> [<phase>]`; die Block-Meldung nennt den Befehl. Tests: `tests/test_workflow_remove_artifact_387.py`.

## [3.38.5] - 2026-10-06

### Fixed

- **#384 (Worktree-Sitzungen der Desktop-App):** Die Hooks fanden dort den aktiven Workflow nicht. Der Prozess-cwd lag nicht im Worktree, und `_find_worktree_root()` entscheidet über `Path.cwd()`. Der `phase_listener` meldete deshalb bei „approved“ und „go“ nur „kein auflösbarer Workflow“. Jetzt wechseln die Eingabe-Leser in `hook_utils` (und `footer_gate`) in das Verzeichnis aus dem Eingabefeld `cwd`, das laut Claude-Code-Doku dem Worktree folgt. Tests: `tests/test_hook_payload_cwd_384.py`.

## [3.38.4] - 2026-10-06

### Fixed

- **#379 (`set-field` hebelt Gates aus):** `workflow.py set-field` setzte jeden Schlüssel ungeprüft. `set-field workflow_type feature-fast` entzog einen freigegebenen `feature`-Workflow dem Adversary-Gate, und `finish` archivierte ohne Verdict.
  - **Gesperrt:** Schlüssel mit eigenem, geprüftem Befehl (`current_phase`, `spec_approved`, `red_test_done`, `ui_test_red_done`, `test_artifacts`, `po_briefing`, `adversary_ambiguous_override`, `affected_files`, `phase_log`, `status`, `name`). Die Meldung nennt den richtigen Befehl.
  - **`workflow_type`:** nur noch `feature` oder `feature-fast`. Die Herabstufung auf `feature-fast` ab `phase4_approved` verlangt ein `override` des Users. Davor und als Hochstufung auf `feature` bleibt der Wechsel frei.
  - **Kein Umweg über Rücksprung:** „Nach der Freigabe“ richtet sich nach `spec_approved`, nicht nur nach der aktuellen Phase. `phase phase3_spec` mit anschließender Herabstufung funktioniert also nicht mehr.
  - **`spec_file` eingefroren:** Nach der Freigabe ist `spec_file` nur mit `override` änderbar. Sonst würden Spec-Freeze und Adversary-Checkliste eine nicht freigegebene Spec prüfen.
  - **`base_commit` gesperrt:** Der Wert wird von `start` gesetzt und legt die Phase-8-Abdeckung fest.
  - **Rezept aus #333** (`set-field workflow_type feature-fast` für Alt-Workflows vom Typ `bug`): gilt nach der Freigabe nur noch mit `override`.
  - **Bewusst offen:** `adversary_verdict` bleibt setzbar, weil `qa_gate.py` es so schreibt. Commit und Phase 8 verlangen dafür ohnehin den gestempelten Dialog-Nachweis (#253).
- **#379 (Banner-Fetch mit plink):** `-oBatchMode=yes` wird nur noch an OpenSSH (`ssh`, `ssh.exe`) angehängt. Bei `plink`/`putty` (auch über `GIT_SSH_VARIANT`) bleibt das Kommando unverändert. Ein gesetztes `GIT_SSH` ohne `GIT_SSH_COMMAND` wird nicht mehr durch `ssh -oBatchMode=yes` ersetzt. Ein konfiguriertes `core.sshCommand` dient als Basis und wird nicht mehr durch ein nacktes `ssh` ersetzt. Auch unquotierte Windows-Pfade (`C:\\...\\ssh.exe`) werden erkannt.
- **Tests:** `tests/test_set_field_gate_keys_379.py`.

## [3.38.3] - 2026-10-06

### Fixed

- **#337 (`complete`/`finish` in Phase 8):** Stand ein Workflow schon auf `phase8_complete`, prüfte der Abschluss nichts mehr. `_validate_transition` kehrte bei gleicher Phase sofort zurück, und der Workflow wurde ohne Adversary-Nachweis archiviert. Jetzt prüft der Abschluss immer voll; eine Transition in dieselbe Phase unterhalb von Phase 8 bleibt frei. Tests: `tests/test_complete_recheck_337.py`.
- **#371 (Banner-Fetch):** Nach dem Timeout des `git fetch` aus #185 liefen Kindprozesse weiter: `git remote-http`, Credential-Helper und ssh.
  - **Prozessgruppe:** git läuft jetzt in einer eigenen Prozessgruppe, die bei Timeout als Ganzes beendet wird.
  - **Eigene `GIT_SSH_COMMAND`:** bleibt erhalten und bekommt `-oBatchMode=yes` angehängt, statt ohne BatchMode durchzulaufen.
  - **Credential-Helper:** bleiben bewusst aktiv. Sonst verschwände die Warnung bei privaten HTTPS-Repos.
  - **Tests:** in `tests/test_banner_behind_origin_185.py`.

## [3.38.2] - 2026-10-06

### Fixed

- **#292 (secrets_guard im Worktree, PO-Entscheidung A):** Im Worktree galten die Muster aus der Config des Haupt-Ordners. Hatte ein Zweig zu breite Muster bereits verengt (z. B. `_key` → `private_key`), blockte der Wächter trotzdem harmlose Dateinamen, auch bei `grep`, `ls` und `wc`.
  - **Jetzt:** Ein Worktree darf die secrets_guard-Muster seines Zweigs selbst setzen. Das gilt nur, wenn sein Abschnitt von dem des Haupt-Ordners abweicht. Der neue gemeinsame Helfer `config_loader.secrets_guard_patterns` wird von `secrets_guard` und `bash_gate` gleichermaßen genutzt.
  - **Untergrenze:** Die eingebauten Grundmuster bleiben in jedem Zweig aktiv: `.env`, `credentials.json`, Service-Account-Dateien, private Keys, `.pem`, `.key` und `*.secret.*`. Der Zweig ersetzt nur die projekteigenen Zusatzmuster.
  - **Was der Zweig nicht kann:** `enabled` wird nie aus dem Worktree gelesen, eine ungültige Regex aus dem Worktree wird verworfen, und Grenzwerte (#153) bleiben beim Haupt-Ordner.
  - **Grundmuster entscheiden zuerst:** Wirkt ein Zweig-Abschnitt, prüfen `secrets_guard` und `bash_gate` erst allein gegen die Grundmuster. Erst danach kommen die Zweig-Muster dran. Ein absichtlich langsames Muster (ReDoS) oder ein Muster, das abstürzt (z. B. `!!binary`), kann die Blockade von `.env` & Co. damit nicht mehr verhindern.
  - **Fehlerhafte Muster:** Ein Muster, das sich nicht auswerten lässt, blockiert, statt mit Exit 1 durchzulassen.
  - **Zulässige Zweig-Muster:** nur Text, höchstens 200 Zeichen.
  - **Nur echte Worktrees:** Es zählt nur ein registrierter Worktree dieses Repos. Das gitdir muss existieren, unter `.git/worktrees/` liegen und auf diesen Worktree zurückverweisen. Ein Ordner mit gefälschter `.git`-Datei reicht nicht.
  - **Größengrenze:** Eine Zweig-Config über 64 KB wird für secrets_guard ignoriert und pro Hook-Lauf nur einmal eingelesen. Ein riesiges YAML könnte sonst den 5-s-Timeout des Hooks auslösen, bevor die Grundmuster prüfen.
  - **Bewusste Folge:** Ein Zweig-Abschnitt ersetzt auch projekteigene Zusätze des Haupt-Ordners (z. B. ein eigenes `\.p12$`). Übrig bleibt die eingebaute Untergrenze.
  - **Haupt-Ordner-Sitzungen:** unverändert.
  - **Tests:** `tests/test_secrets_guard_worktree_292.py`.

## [3.38.1] - 2026-10-05

### Fixed

- **#372 (App-`config.yaml` als Plugin-Config gelesen):** Hat die App eines Projekts selbst eine `config.yaml` im Root (Fundprojekt: Go-Dienst, gitignored, mit Bot-Token), las das Plugin sie als Projekt-Config. Ein gleichnamiger App-Schlüssel hätte ein Gate umkonfiguriert.
  - **Neu:** Eine `config.yaml` direkt im Projekt-Root gilt nur noch als Plugin-Config, wenn sie mindestens einen Plugin-Block enthält (`config_loader.PLUGIN_CONFIG_KEYS`, z. B. `framework`, `workflow`, `scope_guard`, `adr_gate`). Allgemeine Namen (`project`, `agents`, `deploy`, `modules`, `hooks`) reichen allein nicht. `openspec.yaml`, `.openspec.yaml` und alles unter `.claude/` bleiben ungeprüft gültig; die Suchreihenfolge ist unverändert.
  - **Projektwurzel:** Auch `find_project_root()` übergeht eine solche App-Datei beim Hochlaufen.
  - **Sichtbar:** `config_source_note()` und `workflow.py deploy-config` (Zeile `HINWEIS:` bei `DEPLOY_CONFIGURED=no`) nennen eine übergangene Datei und verweisen auf `openspec.yaml`. Gewinnt `openspec.yaml` ohnehin, bleibt der Hinweis aus.
  - **`/70-deploy`:** trägt den `deploy:`-Block jetzt in `openspec.yaml` ein.
  - **Robust:** Erkannt wird nur an regulären Dateien; über 256 KB nur per Regex auf dem Dateianfang, ohne YAML-Parse.
  - **Migration:** Jede aus dem Template entstandene `config.yaml` enthält Plugin-Blöcke und wirkt weiter. Betroffen ist nur eine Root-`config.yaml`, die ausschließlich allgemeine Namen setzt (etwa nur `deploy:`). Dann in `openspec.yaml` umbenennen.
  - **CI-Spec-Gate:** `scripts/ci_spec_gate.py` las den Kill-Switch nur aus `config.yaml` und kannte die von `setup.py` erzeugte `openspec.yaml` nicht. Jetzt löst es die Datei wie `config_loader` auf, mit eigenständigem Fallback.
- **#372 (Freigabe-Sperre unsichtbar):** Scheitert `approved` am ADR- oder Briefing-Gate, bekommt jetzt auch Claude den Grund (`additionalContext`), nicht nur der Nutzer. Scheitern beide, werden beide genannt. Der spec-validator wertet ein vorhandenes, aber leeres `ADR-Nr.`-Feld als `[ERROR]`, weil es die Freigabe hart blockiert.
- **Tests:** `tests/test_app_config_yaml_372.py`.

## [3.38.0] - 2026-10-05

### Fixed

Fehlalarm-Paket aus der Backlog-Triage vom 2026-10-05:

- **#335 (Go-Testdateien):** `edit_gate` blockte `foo_test.go` in `phase5_tdd_red`, weil Go Tests neben dem Code ablegt und nur Test-Ordner freigestellt waren.
  - **Neu:** eine eng gefasste Liste `hook_utils.TEST_FILE_PATTERNS` für Go (`*_test.go`) und JS/TS (`*.test.*`, `*.spec.*`). Sie gilt für `edit_gate` und die Abdeckungsprüfung (`is_gated_code_path`), zusätzlich zu `always_allowed_patterns`. Eine eigene Projekt-Liste ersetzt sie also nicht, der Workaround aus dem Issue entfällt.
  - **Reihenfolge in `edit_gate`:** Die Prüfung kommt erst nach Infrastruktur und Stop-Lock. Ein Testname macht einen Hook unter `.claude/hooks/` nicht frei.
  - **Bleibt Produktivcode:** `test_helpers.go` ohne Suffix und alle Python-Namen. `test_lock_guard.py` ist ein echter Hook, `ab_test.py` ein Feature; Python-Tests liegen in `tests/`. Swift, Kotlin und Java legen Tests ebenfalls in Test-Ordner, die schon frei sind; für sie gibt es bewusst kein Namensmuster, sonst würden Namen wie `SpeedTest.swift` Produktivcode freistellen.
  - **LoC-Gate:** zählt `*_test.go` als Test.
  - **Tests:** `tests/test_test_file_patterns_335.py`.
- **#353 (`--command-aliases`):** Eine unlesbare Datei im Befehlsordner (kein UTF-8, keine Rechte) brach den Lauf ab. Jetzt wird sie übersprungen und nie überschrieben; die übrigen Aliase entstehen trotzdem. Test in `tests/test_alias_robust_350.py`.
- **#347 (`qa_gate`):**
  - **F101:** `TEST FAILED` neben einem grünen unittest- oder node-Lauf zählt nur noch in der echten xcodebuild-Form `** TEST FAILED **` bzw. `** TEST EXECUTE FAILED **`, auch mit Zeitstempel- oder fastlane-Präfix. Ein Testname oder Docstring, den `unittest -v` am Zeilenanfang druckt, kippt den Lauf nicht mehr.
  - **F102:** Zwei node-Summaries ohne Trennzeile verschmelzen nicht mehr. Ein Block mit `fail` oder `cancelled` über 0 ist rot, auch wenn er unvollständig ist.
  - **F104:** Nicht ganzzahlige Zähler oder `tests != pass+fail+cancelled+skipped+todo` sind fail-safe rot.
  - **Tests:** Fixtures aus echten Läufen (node 22, Python 3.11) in `tests/test_qa_gate_edge_cases_347.py`.

### Added

- **#185 (Banner: Haupt-Ordner veraltet):** Der Session-Banner warnt, wenn der Zweig des Haupt-Ordners hinter seinem Upstream liegt, und nennt `session_singleton_guard.py sync-main`.
  - **Worktree-Sitzungen:** Auch dort wird gemessen, über die geteilten Refs und ohne Git-Aufruf auf den Haupt-Ordner selbst (#169).
  - **Fetch:** `git fetch` mit 3 s Timeout, Gesamtbudget 4 s. Es gibt keinerlei Rückfrage nach Zugangsdaten: `GIT_ASKPASS`, `SSH_ASKPASS` und Git Credential Manager sind abgeschaltet, SSH läuft im BatchMode. Remote-Namen mit `/` funktionieren. Scheitert der Fetch, erscheint keine Zeile.
  - **Abschaltbar:** `config.yaml` → `session_banner.behind_check: false`.
  - **Tests:** `tests/test_banner_behind_origin_185.py`.

## [3.37.0] - 2026-10-05

### Changed

- **#81:** `/70-deploy` ist keine unausgefüllte Vorlage mehr.
  - **Ablauf aus der Projekt-Config:** Der Befehl liest den Deploy-Ablauf aus dem neuen Block `deploy:` (`command`, `verify`, `rollback`, `autonomous`). Dafür gibt es den neuen, rein lesenden Befehl `workflow.py deploy-config` (`DEPLOY_CONFIGURED=yes|no`).
  - **Ausführung:** Er macht die plattformunabhängigen Vorabprüfungen (Branch, offene Änderungen, Rückstand zu `origin/main`, Tests) und führt dann genau die konfigurierten Befehle aus. Danach folgt die Nachprüfung; schlägt sie fehl, schlägt er den Rollback vor.
  - **Ohne Konfiguration** (oder ohne `verify`) wird nichts ausgeführt: Der Befehl stellt dem PO drei Fragen und trägt die Antworten ein, statt zu raten. Die Plattform-Beispiele (Vercel, Heroku, Cloud Run, AWS, `production`-Zweig) sind entfernt.
  - **Autonomer Weiterlauf:** `/60-validate` erkennt ihn zusätzlich über `deploy.autonomous: true`.
  - **Migration:** Projekte mit eigener, angepasster `70-deploy.md` behalten diese, denn die Kurzbefehl-Werkzeuge ersetzen nur unveränderte Kopien. Ein leerer `deploy:`-Block steht in der `config.yaml`-Vorlage.
  - **Tests:** `tests/test_deploy_config_81.py`.

### Fixed

Sicherheits-Paket aus der Backlog-Triage vom 2026-10-05:

- **#279 (Copy-Modus bekommt alle Wächter):** `setup.py` führte für den Copy-Modus eine eigene Liste mit 4 Kern-Hooks.
  - **Fehlten still:** Worktree-Pflicht und Session-Register (`session_singleton_guard`), `worktree_write_guard`, `secrets_guard`, `secret_egress_guard`, `claude_md_protection`, `tdd_enforcement`, `post_implementation_gate`, `edit_verify`, `footer_gate`, `session_banner` und die Events `SessionStart`, `SessionEnd`, `Stop`.
  - **Jetzt eine Quelle:** Die Registrierung wird aus `hooks/hooks.json` abgeleitet (`setup.copy_mode_hooks`). Ein neuer Hook dort erscheint ohne weitere Änderung auch im Copy-Modus. Modul-Hooks hängen sich an die passenden Gruppen.
  - **`--update`** trägt fehlende Hooks in eine bestehende `settings.json` nach (`merge_missing_copy_mode_hooks`). Eigene Hooks, Rechte und Timeouts bleiben unangetastet; ein zweites Update ändert nichts. Abgeglichen wird je Matcher-Gruppe; eine alte, nur aus Framework-Hooks bestehende `Edit|Write`-Gruppe wird auf `Edit|Write|MultiEdit` angehoben; eine verbleibende Alt-Gruppe zählt beim Abgleich mit, kein Hook läuft doppelt. Eine unerwartete Struktur der `settings.json` bricht das Update nicht ab, sondern hinterlässt eine Warnung und eine unveränderte Datei.
  - **Spürbare Änderung für Copy-Modus-Projekte:** Ab dem nächsten `--update` gilt dort wie im Plugin-Modus die Worktree-Pflicht. Schreibende Tools im Haupt-Ordner werden geblockt; Ausweg ist `EnterWorktree`, Notausgang `override`.
  - **Drift-Prüfungen:** `release_check.py` prüft zusätzlich den Versions-Header der `CLAUDE.md` gegen `plugin.json`. `CLAUDE.md` nannte `user-story-planner` als Opus-Dispatch, obwohl `/83-user-story` im Hauptkontext läuft; korrigiert. Ein Test verlangt für jeden in `CLAUDE.md` genannten Agenten einen Befehl, der ihn startet, oder einen Eintrag in der Ausnahmeliste.
  - **Tests:** `tests/test_copy_mode_hooks_279.py`, `tests/test_agent_dispatch_drift_279.py`, `tests/test_readme_version_195.py`.
- **#355 (`git merge --continue`):** Der Abschluss eines Merges erzeugt denselben Merge-Commit wie `git commit` im Merge-Zustand, lief aber an den Commit-Gates (Adversary-Verdict, Rebase-Pflicht) vorbei. `bash_gate` behandelt beide jetzt gleich (`_creates_commit`), auch in den von git akzeptierten Kurzformen ab `--con`. Im Merge-Zustand misst die Abdeckungsprüfung gegen `MERGE_HEAD`, sofern es aus `origin/main` stammt (sonst gegen `HEAD`, damit ein Merge des eigenen Stashs keinen Code versteckt): Per `git merge origin/main` hereingeholte Dateien zählen nicht mehr als eigene Änderung, die der Dialog binden müsste. Das gilt auch für `git commit` im Merge-Zustand. Ein einfaches `git merge <ref>` bleibt bewusst frei, denn das ist der Weg, den die Rebase-Pflicht selbst vorschlägt. Tests: `tests/test_merge_continue_gate_355.py`.
- **#252 / #245 (Egress-Guard, `../`):** `extra_allowed_write_dirs` wurde zusätzlich gegen den rohen Pfad-String geprüft (#239), so bestand `/tmp/../etc/passwd` das Muster `^/tmp/`.
  - **Jetzt:** Es zählen nur Schreibweisen, die nachweislich dasselbe Ziel bezeichnen: der aufgelöste Pfad und seine Formen über System-Symlinks (`/tmp` → `/private/tmp` auf macOS; root-eigen und direkt unter `/`).
  - **Selbst angelegte Symlinks** sind kein Generalschlüssel, auch nicht als Zwischenglied (`/tmp/x -> /`, dann `/tmp/x/bin/…`). Eine Symlink-Schleife im Befehl öffnet den Guard nicht mehr (`RuntimeError` unter Python 3.11, vorbestehend).
  - **#246 (Groß-/Kleinschreibung auf APFS)** bleibt bewusst unnormalisiert: Der Fehler blockt nur und öffnet nichts. Ein `.lower()` würde die Grenze auf case-sensitiven Dateisystemen aufweichen.
  - **Tests:** `tests/test_egress_path_compare_252.py`.
- **#300 (`post_implementation_gate`):** Ein Lock im Alt-Format (ohne `workflow_created`) galt bei einem Workflow ohne `created` als dieselbe Instanz (`None == None`). Ein passender Marker wirkte dann als Freigabe. Jetzt wird ein solcher Lock verworfen. Ein vom Gate selbst geschriebener Lock bleibt gültig, also kein Fail-open.
- **#295 (Testläufe im echten Gate-Log):** Stand die CWD in einem Worktree, schrieb `log_gate_event` dorthin, auch wenn `CLAUDE_PROJECT_DIR` auf ein anderes Projekt zeigte. Das betraf jeden Test mit `tmp_path`-Projekt: Ein voller Testlauf aus einem Worktree hängte 24 Zeilen ans echte Log und verfälschte `gate_audit` (relevant für die Neumessung #361). Jetzt zählt der Worktree nur, wenn er zum Projekt gehört (Haupt-Repo oder ein Unterordner davon); #280 bleibt erhalten. Nachmessung: voller Lauf aus einem Worktree, 0 Zeilen.
- **#365:** `hook_utils.strip_heredoc_bodies` entfernt einen Heredoc-Body in einer Befehlsersetzung (`--body "$(cat <<'EOF' … )"`) nicht mehr aus dem Scan.
  - **Vorher:** bash 3.2 (`/bin/bash`, `/bin/sh` auf macOS) beendet die Ersetzung an einer unausgeglichenen `)` im Body (z. B. `y)"`) und führt die folgenden Body-Zeilen als Befehle aus. Der Scanner hatte sie als Daten entfernt, `bash_gate` und `secrets_guard` sahen sie nicht.
  - **Jetzt:** Ein Body innerhalb `$( … )` bleibt immer im Scan. Damit ist die ganze Klasse geschlossen, nicht nur die Schreibweise `y)"`. Die nicht mehr nötige Liste der äußeren Kommandos (`git`, `gh`, `echo`, `printf`) ist entfernt. Heredocs außerhalb von Ersetzungen verhalten sich wie bisher.
  - **Preis:** `gh pr/issue …` mit Gate-Wörtern (geschützter Pfad, Marker, `.env`) im Text eines solchen Heredocs kann jetzt blocken (Messung: 11 von 120 gemergten PR-Texten). Ausweg: `--body-file`. `git commit -m` ist über den Git-Schnellpfad nicht betroffen.
  - **Tests:** `tests/test_heredoc_strip_357.py` (Angriff mit `y)"` gegen beide Hooks per stdin), Differenztest-Generator in `tests/heredoc_bash_oracle.py` erzeugt Klammer-/Quote-Zeilen im Body jetzt unmaskiert.

## [3.36.1] - 2026-10-05

### Fixed

- **#357:** `hook_utils.strip_heredoc_bodies` (genutzt von `bash_gate`, `secrets_guard` und jetzt auch `secret_egress_guard`) entfernt einen Heredoc-Body nur noch, wenn er zweifelsfrei reine Daten ist.
  - **Scan:** Ein zusammenhängender Scan des ganzen Befehls ersetzt die zeilenweise Regex. Er kennt Quotes über Zeilengrenzen, Kommentare nur am Wortanfang und unterscheidet `$(...)` von Subshell und Ebene.
  - **Fail-closed bei Unsicherheit:** Der Befehl bleibt unverändert bei Backtick, Arithmetik, `${…}`, `$'…'`, `[[ ]]`, `case`, Zeilenfortsetzung, CR, offenem Heredoc, offenen Quotes, unbekannter Endwort-Form, Body über Verschachtelungsebenen hinweg und Body-Zeilen, die mit dem Endwort beginnen.
  - **Positivliste statt Negativliste:** Entfernt wird nur, wenn ein reiner Daten-Konsument den Body liest (`cat`, `tee`, `git`, `gh`, …). Bei `"$(cat <<'E'` muss zusätzlich das äußere Kommando dazugehören (`git`, `gh`, `echo`, `printf`). Jede Pipe im übrigen Befehl muss ebenfalls in einen solchen Konsumenten führen. Dazu kommt eine Interpreter-Liste (inkl. `./`, `chmod`) als Verteidigung in der Tiefe.
  - **Vorher:** Ein falsch erkannter Öffner konnte echte Befehle (Marker schreiben, `.env` lesen) aus dem Scan nehmen.
  - **Geprüft:** Ein unabhängiger Differenztest gegen bash als Orakel fand in der ersten Fassung 449 Fälle in 5.000 Snippets (8 Ursachen). Mit der Positivliste sind es 0 Fälle in 8.000 Snippets.
  - **Bewusste Verhaltensänderung:** Ein nie geschlossenes Heredoc wird nicht mehr entfernt.
  - **Umdefinierte Konsumenten:** Funktion, `alias`, `shopt` und `git -c`/`--config-env` im übrigen Befehl verhindern das Entfernen. `less`/`more` stehen nicht auf der Positivliste. Gefunden in Prüfrunde 2; danach 0 Befunde in weiteren 11.000 Bash-Abgleichen.
  - **Bekannte Grenze:** Schreibt ein Heredoc eine Datei, die ein späterer Befehl ausführt (`make`, Git-Hook, Testlauf), sieht der Guard deren Inhalt nicht. Das geht ebenso in zwei getrennten Aufrufen und ist für keinen Text-Guard erkennbar. Das Schreibziel bleibt auf der Öffner-Zeile sichtbar.
  - **#269:** Die Entlastung für zitierte `>` in Daten-Heredocs gilt damit auch im Egress-Guard wieder.
  - **Tests:** `tests/test_heredoc_strip_357.py` mit allen Fällen beider Prüfrunden zu #276 und den Befund-Mustern des Differenztests. Dazu `tests/test_heredoc_bash_oracle_357.py`, das den Differenztest in kleiner fester Stichprobe dauerhaft ausführt (manuell breiter: `python3 tests/heredoc_bash_oracle.py 1000 <seed>`).
- **Anleitungen schreiben nicht mehr nach `/tmp`:** `/50-implement` Step 8d (`qa_gate`-Ausgabe und Screenshot), `external-validator.md` und `templates/spec_template_dashboard.md` legen Ausgaben unter `docs/artifacts/<workflow>/` ab. `secret_egress_guard` blockt Schreibziele außerhalb des Projekts; die eigene Anleitung erzeugte so bei jedem Durchlauf eine Blockade und eine Extra-Runde (Gate-Logs 29.09.–02.10.: `/tmp/adversary_test_output.txt`). Regressionstest `tests/test_no_tmp_paths_in_instructions.py` über alle Befehle, Agenten, Templates und Skills.

## [3.36.0] - 2026-10-05

### Added

**Kurz-Befehle: Marker hinter das Frontmatter und Entfernen-Werkzeug (#251, fasst #238 und #244)**
- `alias_sync.alias_content` setzt den Alias-Marker als erste Zeile hinter das Frontmatter (Weiterleitung und Vollkopie); das Frontmatter ist parsbar, die Befehlsauswahl zeigt die echte Beschreibung statt des Markers (#238). `is_alias_file` erkennt alte (Zeile 1) und neue Position; Altformat-Kopien gelten als veraltet und werden per `--refresh-aliases` angehoben. Die 15 versionierten Kopien in `.claude/commands/` sind neu erzeugt.
- `setup.py <pfad> --remove-aliases [--global]` löscht ausschließlich markierte Kurz-Befehle in `.claude/commands/` (mit `--global` im Home-Verzeichnis), meldet `Removed:`/`Kept:` je Datei, legt nie etwas an (#244). Neu: `alias_sync.find_aliases`.
- Grenzen: #242 („Unknown command" im Worktree) nicht reproduziert und nicht Teil der Änderung, daher keine globale Ablage; die Fußzeilen-Prüfung (`expected_footer_command`) und ein Prüfmodus `--check` entfallen (Drift prüft `tests/test_repo_own_aliases_147.py`); vorhandene doppelte Kopien auf einem Rechner werden mit dem neuen Werkzeug aufgeräumt, nicht vom Repo.

### Fixed

- **#183:** `/30-write-spec` und `/50-implement` holen Freigaben nur als Textzeile ein, nie über `AskUserQuestion`: der `phase_listener` hängt an `UserPromptSubmit` und sieht eine im Dialog geklickte Freigabe nicht — der PO musste sie erneut tippen. Ein zweiter Erkennungspfad (`PostToolUse` auf `AskUserQuestion`) ist bewusst nicht gebaut (Bewertung im Issue).
- **#289:** Aufsetzen auf `main` entwertet den Adversary-Nachweis nicht mehr. `adversary_dialog.py stamp` legt den geprüften Stand jeder gebundenen Datei als Git-Blob ab (`git hash-object -w`) und schreibt hinter den Hash-Block einen `## Prüfbasis`-Block (`merge-base(origin/main, HEAD)`, Blob-IDs). Bei einer Hash-Abweichung wird das erwartete Ergebnis exakt rekonstruiert: 3-Wege-Merge (`git merge-file`) alte Basis → Prüfstand auf die neue Basis; nur ein konfliktfreier Merge, der Byte für Byte dem aktuellen Stand entspricht, hält den Nachweis — dazu muss die Basis vorwärts gerückt sein, `main` die Datei geändert haben und der Blob zum gestempelten Hash passen. Fehlender Blob (gc), Konflikt, eigene Nacharbeit → neuer Dialog wie bisher. Meldung von `bash_gate` 5b und `/50-implement` erklären den Fall. Eine erste Fassung mit Diff-Fingerabdruck fiel in der unabhängigen Prüfung durch (verschiebbare Änderung, `++`-Zeilen, Zeilenenden) und wurde ersetzt; die Befunde sind Regressionstests. Grenze: Wie der Hash-Block selbst schützt der Block nicht gegen bewusstes Umschreiben des Protokolls oder von `origin/main`.
- **#83:** Kurzlebige Prüf- und Kontextagenten starten im Vordergrund (`run_in_background: false`): `spec-validator` in `/30-write-spec` Step 3, der Explore-Kontext in `/50-implement` Step 2 und die vier Haiku-Prüfungen in `/60-validate` Step 1 (in einer Nachricht, damit weiter parallel). Hintergrund-Starts ohne Worktree-Isolation kamen wiederholt ohne Bericht zurück; Nachfordern oder Doppelstart kostete je eine volle Runde. Developer- und Adversary-Agent bleiben im Hintergrund. Skills neu erzeugt.
- **#293:** `bash_gate.py` Schritt 4c blockt das Löschen oder Verschieben von Abhängigkeits-Ordnern (`rm`/`rmdir`/`unlink`/`rimraf`/`npx rimraf`/`mv`/`find … -delete|-exec`, auch in `bash -c`) — der Ordner selbst oder sein ganzer Inhalt (`x/*`), nicht tiefere Pfade wie `node_modules/.cache`. In Worktrees ist `node_modules` oft ein Symlink auf den geteilten Ordner; die Sperre braucht keine Symlink-Auflösung und gilt auch ohne Workflow. Liste und Kill-Switch: `dependency_dir_guard` in `config.yaml`; Ausweg: Override-Token. `implementation-validator.md` und `developer-agent.md` nennen die In-place-Neuinstallation (`npm ci`, `pip install --force-reinstall`).
- **#276 (Teil #256③):** Der Wiedereinstieg nach `/clear` läuft über den neuen, rein lesenden Befehl `workflow.py find <issue>` statt über einen Python-Heredoc, den `bash_gate` als Marker-Manipulation blockte — in allen 12 Befehlen mit diesem Schritt (`/90-retro` sucht weiter im Archiv). Die Gate-Logik von `bash_gate` bleibt unverändert streng. **Nicht umgesetzt (Teil #269):** Die Lockerung des `secret_egress_guard` für zitierte `>` in Heredoc-Körpern wurde nach zwei unabhängigen Prüfrunden zurückgenommen — beide fanden echte Schreibvorgänge außerhalb des Projekts, die durchrutschten. Der Fehlalarm bleibt; neuer Entwurf in #357, die gefundenen Fälle sind Regressionstests. Zusätzlich (rein verschärfend): der Guard scannt bei `\`+Zeilenumbruch beide Lesarten und findet so Umleitungen hinter einer Zeilenfortsetzung.
- **#294:** Das LoC-Gate (`edit_gate._check_loc_delta`) und die Abschlussmessung (`loc_delta_final`) zählen die Workflow-Dokumente des Frameworks nicht mehr als Produktivcode: `config_loader.DEFAULT_LOC_EXCLUDE_PATTERNS` (`^docs/(specs|context|briefings)/`) gilt ohne Projekt-Config und wird von eigenen `loc_exclude_patterns` ergänzt, nicht ersetzt. Abschalten: `scope_guard.exclude_framework_docs: false`. Nur Pfade ab Repo-Wurzel, `src/docs/specs/…` bleibt Produktivcode.
- **#352:** `bash_gate` 5b (Rebase-Pflicht) misst den Rückstand während eines laufenden Merges gegen `MERGE_HEAD` statt `HEAD` — der abschließende Merge-Commit, der den Rückstand zu `origin/main` beseitigt, wird nicht mehr geblockt. Holt der Merge `origin/main` nicht vollständig herein, blockt das Gate mit Merge-Rat (`git fetch origin && git merge origin/main`) statt `rebase --autostash`. Ohne Merge unverändert.
- **#349:** `tdd_enforcement` erkennt die Summary-Zeilen des `node --test`-spec-Reporters (`ℹ todo 0`) wie die TAP-Form (`# todo 0`); ein echtes RED-Artefakt wird nicht mehr als Platzhalter geblockt.
- **#350:** Kurz-Befehle robust gegen unerwartete Dateien: `alias_sync.find_aliases`, `find_stale_aliases` und `find_removed_aliases` überspringen unlesbare Dateien (nicht UTF-8, Rechte entzogen) über den Helfer `_read_or_none`, statt abzustürzen — `--remove-aliases`/`--refresh-aliases` laufen durch, der Session-Banner verliert die Warnung nicht mehr; eine unlesbare Datei wird nie gelöscht und steht unter `Kept:`. Die Kept-Liste zeigt nur echte Dateien (keine Verzeichnisse, keine hängenden Symlinks); `--global` ohne `--remove-aliases` warnt auf stderr. `_frontmatter_close` erkennt Frontmatter mit CRLF oder Leerzeichen hinter `---`, der Marker landet hinter dem Frontmatter.
- **#313/#327:** `qa_gate` erkennt die Ausgabe von `python3 -m unittest` und `node --test` (Spec- und TAP-Reporter); rote Läufe gewinnen vor jedem anderen Zweig — jede rote Evidenz gewinnt, auch bei zwei node-Läufen und gegenüber cargo/Marker; Größen-Gate unverändert.

## [3.35.0] - 2026-10-03

### Added

**Gegenprüfung nach Risiko staffeln (#342, Teil von #250)**
- `hook_utils.adversary_risk_report()` stuft die Änderung mechanisch aus der Dateiliste ein (Muster in `config.yaml` → `adversary_risk`), fail-closed: Fehler, abgeschaltet, leere Liste, unbekannte Datei oder ungültiger Wert ergeben hohes Risiko. `adversary_dialog.required_rounds()` liefert 2 Runden bei hohem, `low_risk_min_rounds` (Standard 1) bei niedrigem Risiko; nur `check_dialog_evidence` wendet sie an, `validate_dialog_artifact_ex(..., min_rounds=)` behält ohne Parameter `MIN_ROUNDS`.
- CLI `adversary_dialog.py risk` zeigt Stufe, Grund, Dateianzahl und geforderte Runden. Kill-Switch: `adversary_risk.enabled: false`.
- Grenze: Die Einstufung „niedrig" für Anweisungstext folgt der PO-Entscheidung und ist ein bewusstes Restrisiko.
- Fix: `hook_utils._observable_files` ruft `git diff` mit `--no-renames` auf — ein Rename `core/hooks/x.py` → `docs/x.md` zeigt nun beide Pfade, die Risikostufe bleibt hoch (gilt auch für `observable_surface_report`, #260).

**Token-Messung je Phase und Akteur (#250, Teil 0)**
- `scripts/token_report.py` wertet die Claude-Code-Transcripts (inkl. Subagenten) aus: Neu-Tokens je Workflow-Phase und je Akteur, Filter `--branch`/`--since`/`--until`, `--md`. Eigenständiges Werkzeug, kein Hook/Gate. Streaming-Duplikate werden je `message.id` nur einmal gezählt.
- Grenze: Phasen werden nur aus Bash-Aufrufen `workflow.py phase …` erkannt; Freigabe-Übergänge landen in `vor-workflow`.

**Aufwandsbremse (#250, Teil B)**
- Budget je Stufe (`effort_budget.<Stufe>`: `max_fix_loops`, `max_phase_reentries`): Überschreitung löst eine Rückfrage an den PO aus statt einer Blockade; kein Phasenwechsel wird verweigert. Ereignisse landen in `budget_events`, `write-log` schreibt `effort_budget_exceeded: <Anzahl>`.
- Batch-Fenster des `post_implementation_gate` ist stufenabhängig (`batch_window_min`, ohne Config 15 min).
- `complete` speichert `loc_delta_final`/`loc_delta_test_final` (gemessen gegen `base_commit`, überlebt den Commit); `write-log` nutzt den Wert für `scope_loc_delta`. Messfehler blockieren den Abschluss nie.
- Kill-Switch: `effort_budget.enabled: false`.

### Fixed

**Aufwandsbremse: Randfälle (#341, Folgearbeit zu #250 B)**
- `loc_delta_final` misst nach einem Rebase nur noch die eigenen Zeilen (Basis über `_phase8_base`, nicht mehr der alte `base_commit`); ohne auflösbare Basis bleibt der Wert leer.
- `git diff --numstat -z`: Umlaut-Pfade treffen die Testmuster, Umbenennungen zählen nach dem Nachher-Pfad.
- Überschreitet die Freigabe (`phase4_approved`) das Budget, gibt der Listener die Rückfrage an den PO aus; die Freigabe gelingt in jedem Fall.
- Klarstellung AC-6 (#250 B): Rückfrage erst beim vierten Betreten einer Phase (Wert > Grenze), PO-Entscheidung 2026-10-03.

### Changed

**`/00-intake` ist der einzige Eingang, auch für Bugs (#250, Teil A, Stufe A1)**
- `/00-intake` hat einen Abschnitt „Bugs" vor dem Scoring: Duplikatsuche, Fehler nachstellen, Ursache mit `file:line` belegen (Details: `/20-analyse` Step 2b), STOP-Bedingungen. Ursache bekannt und ≤3 Dateien → Unsicherheit Low; Ursache unklar → mindestens Medium.
- `/00-bug` ist nur noch ein Hinweis auf `/00-intake`. Der Bug-Schnellweg (`workflow.py start --type bug`, „Manuell testen") entfällt aus den Befehlen; Nachweis ist ein Test, der den Fehler vorher rot zeigt.

### Removed

**Workflow-Typ `bug` und `/00-bug` entfernt (#333, #250 Teil A, Stufe A2)**
- Die Hooks (`workflow.py`, `edit_gate.py`, `bash_gate.py`, `adversary_dialog.py`) kennen den Typ `bug` nicht mehr; er übersprang Spec, TDD-Rot, Gegenprüfung und Briefing. Es gibt nur noch `feature` und `feature-fast`.
- `workflow.py start <name> --type bug` endet mit Exit 1 und verweist auf `/00-intake` bzw. `--type feature-fast`.
- Altbestand: Ein Workflow-JSON mit `workflow_type: "bug"` bleibt lesbar, bekommt aber volle Gates wie `feature`. Rezept für laufende Alt-Workflows: `python3 .claude/hooks/workflow.py set-field workflow_type feature-fast`.
- `config.yaml`: `bug_fix` heißt jetzt `fast_track.require_tdd`; `bug_fix.max_files` (nie gelesen) entfällt. `edit_gate.py` liest ein Release lang `bug_fix.require_tdd` als Rückfall, wenn `fast_track.require_tdd` fehlt.
- `/00-bug` gelöscht (`core/commands/`, `skills/`, `.claude/commands/`). Verwaiste, markierte Kurz-Aliase `00-bug.md` meldet der Sitzungs-Banner; `setup.py --refresh-aliases` löscht sie (`alias_sync.REMOVED_SKILLS`, `find_removed_aliases`). Eigene, unmarkierte Dateien bleiben unberührt.

**Zwei Stufen statt drei: Stufen-Tabelle in `/00-intake` auf den Code zurückgeschnitten (#254, Teil von #250)**

`/00-intake` dokumentierte Fast Track, Standard und Full Process, der Workflow-State kennt aber nur
`feature-fast` und `feature`; Standard und Full Process waren mechanisch nie unterscheidbar. Die Tabelle
versprach außerdem „Adversary: 1 Runde", obwohl `MIN_ROUNDS = 2` für jede Stufe gilt. Gewählt ist die
Alternative aus #254 (Stufe streichen statt im State nachbauen): zwei Stufen, die Tiefe im vollen
Prozess (Kontext/Analyse kurz oder getrennt, Modellwahl) bleibt Anweisung nach Score.

- `core/commands/00-intake.md` (+ generierte Skills `00-intake`, `30-write-spec`), `30-write-spec.md`,
  README und CLAUDE.md: „Standard / Full Process" → „voller Prozess"; Adversary „mindestens 2 Runden".
- Kein Hook-Code geändert. Tests: `tests/test_intake_two_tracks_254.py`;
  Siehe `docs/specs/fast/fix-254-zwei-stufen.md`.

**Framework-Entwicklung: Override für `core/hooks/` und `core/agents/` entfällt im laufenden Workflow (#322)**

Nur im Framework-Repo: Läuft ein Workflow ab `phase6_implement`, braucht ein Edit an den
Framework-Quellen keinen Override-Token mehr; Phase-, RED-Artefakt-, AC- und LoC-Prüfung gelten
stattdessen. Ohne Workflow oder vor der Freigabe bleibt der Override nötig, `.claude/hooks/` und
`.claude/agents/` bleiben geschützt. Tests: `tests/test_edit_gate_framework_workflow_322.py`.

### Fixed

**Gate-Event-Log: Befehlsausschnitt und Version bei den Kern-Gates (#328, Folge von #181)**

Die erste Auswertung echter Logs (3.291 Blockaden) zeigte `command_excerpt` bei `bash_gate`,
`edit_gate`, `tdd_enforcement` und `post_implementation_gate` zu 100 % leer: Der Log-Helfer leitete
das Tool-Input nur aus `CLAUDE_TOOL_INPUT` ab, Claude Code liefert es über stdin. Die Fehlalarm-Triage
dieser Gates war damit unmöglich.

- `hook_utils.get_tool_input()` merkt sich die stdin-Eingabe; `block()` nutzt sie als Fallback für
  `tool` und `command_excerpt` (Reihenfolge: ausdrücklich übergeben → Umgebungsvariable → stdin).
  An den Gates ändert sich nichts. `secret_egress_guard` loggt weiterhin ohne Inhalt.
- Neues Feld `framework_version` je Ereignis (aus `.claude-plugin/plugin.json`; leer im Copy-Modus),
  damit Auswertungen Fixes über die Zeit einer Version zuordnen können.
- Tests: `tests/test_gate_event_excerpt_328.py` (stdin statt Umgebungsvariable, echter `edit_gate`).
  Siehe `docs/specs/fast/fix-328-gate-log-excerpt.md`.

**bash_gate: Aliase über git-Umgebungsvariablen erkennen (#324, Rest aus #299 Teil C)**

`hook_utils._command_env_aliases` sammelt Aliase command-weit aus `GIT_CONFIG_COUNT`/
`GIT_CONFIG_KEY_<n>`/`GIT_CONFIG_VALUE_<n>`, `GIT_CONFIG_PARAMETERS` und `--config-env` (Wert aus
der Zeile, sonst aus der Gate-Umgebung, sonst gilt genau dieser Aliasname als `commit`) und reicht
sie als Parameter bis `_resolve_alias` durch (Rangfolge Repo < Env < `-c`, kein Zustand zwischen
Aufrufen). `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.ci GIT_CONFIG_VALUE_0=commit git ci -m x`,
`export …; git ci`, `GIT_CONFIG_PARAMETERS="'alias.ci=commit'" git ci` und
`X=commit git --config-env=alias.ci=X ci` blocken jetzt; ein Env-Alias auf `status` bleibt frei,
kaputte Eingaben werden fail-open ignoriert. Tests: `tests/test_bash_gate_env_aliase_324.py`.

**bash_gate: Restlücken der State-Integrity-Prüfung (#299 Teil C: #316, #319)**

- **cd-Kontext (#316):** Nach `cd`/`pushd` nach `.claude` oder `.claude/workflows` gelten bloße
  `.json`- und Marker-Namen als geschützt; `cd .claude/workflows && echo x > <wf>.json` (auch
  `sed -i`, `python3 -c "open(…,'w')"`) blockt. `cd …`, `cd … && ls`, `cd … && cat <wf>.json`
  bleiben frei. Abweichung von der Spec („Pfadkomponente `.claude`"): `.claude/worktrees/<name>`,
  `.claude/hooks` usw. zählen bewusst nicht, sonst blockt jede `.json`-Arbeit im Worktree.
- **Umleitungsziel hinter erlaubtem Befehl (#316):** `git status > <state>`,
  `workflow.py status >> <state>`, `git status > <marker>` blocken — auch im Git-Schnellweg, der
  solche Befehle vorher ungeprüft durchließ, und direkt hinter Trennern (`git status;><state>`,
  `(git status)><state>`). `/dev/null`, `2>&1`, `| tee out.txt` bleiben frei.
- **Apostroph im Kommentar (#319):** `hook_utils._strip_shell_comments` entfernt Shell-Kommentare
  (quote-/escape-bewusst, nur `#` am Wortanfang, nicht nach `)`) vor der Zerlegung; `… # don't`
  hebt den Whitelist-Schutz nicht mehr auf. Ein Kommentar endet am Zeilenende, auch wenn er auf
  `\` endet. Bei unausgewogenen Quotes bleibt der Befehl unverändert.
- Known Limitation: Env-Aliase über `GIT_CONFIG_COUNT`/`--config-env`/`GIT_CONFIG_PARAMETERS`
  (#324) und das CI-Gate für den Adversary-Nachweis (#325) sind ausgelagert. Der cd-Kontext ist
  textbasiert und bewusst breit: `cd .claude/workflows && cat x.json > /tmp/out.txt` blockt.

Spec: `docs/specs/fix-299-bash-gate-erkennung-teil-c.md`. Tests:
`tests/test_bash_gate_erkennung_299_teil_c.py`.

**bash_gate: Aliase, fremder Code und Schreibweisen-Randfälle (#299 Teil B: #281, #297, #318)**

- **#281:** Git-Aliase sind Commits: `git -c alias.ci=commit ci`, Repo-Aliase (eine einzige
  `git config --get-regexp ^alias\.`-Abfrage je Aufruf, fail-open), Alias-Ketten (Tiefe 5) und
  `!`-Aliase (Rumpf wird zerlegt). Eingebaute Kommandos bleiben nie Alias-Ziel.
- **#297:** Fremden Code ausführende git-Aufrufe verlieren den Status „reines git“, sodass
  Marker-Schutz und Secrets-Guard laufen: `-c core.pager/editor/sshCommand/fsmonitor/hooksPath/…`,
  `diff.external`, `credential.helper`, `rebase --exec`, `bisect run`, `submodule foreach`,
  `difftool`, `mergetool`, `filter-branch`, Shell-Aliase. Es blockt dadurch nichts zusätzlich.
- **Produktentscheidung #297:** `merge`, `cherry-pick`, `revert`, `am`, `pull` zählen **nicht** als
  Commit-Weg (sie spielen bereits geprüfte Stände ein; der Weg „origin/main in den Zweig holen“
  bleibt frei). Known Limitation: ein per `cherry-pick` eingeschleuster neuer Code umgeht die
  Adversary-Pflicht.
- **#318:** `bash -eo pipefail -c …`, `>|` vor dem Unterbefehl, Umleitung zwischen Shell und `-c`,
  `bash -c -l "…"` werden erkannt. Ein Skriptdatei-Aufruf bleibt kein `-c`.
- Nicht in diesem Teil (offen unter #299): `cd` in den State-Ordner + Schreiben, Umleitung im
  Whitelist-Segment, Apostroph im Kommentar (#316, #319).

### Added

**Auswertung des Gate-Event-Logs (`scripts/gate_audit.py`, Folge von #181)**

Eigenständiges, nur lesendes Werkzeug (kein Hook, kein Gate, kein neuer Slash-Befehl), das
`.claude/gate-events.jsonl` aus einem oder mehreren Projekten auswertet: Blockaden je Hook,
häufigste Muster (Zahlen, Pfade, Hashes und Workflow-Namen werden zusammengefasst),
Verlauf je Kalenderwoche, Schleifen-Verdacht (gleiches Muster mehrfach in kurzer Zeit in
derselben Sitzung) und eine Stichprobe je Muster zur Handeinstufung. Das Log enthält nur
Blockaden — Häufigkeiten und Cluster, kein Fehlalarm-Urteil. Tests: `tests/test_gate_audit.py`.
Bisher nur mit synthetischen Daten geprüft; der erste Lauf gegen ein echtes Log steht aus.

**Herkunft der Vorbedingungen als Pflichtsektion des Prüfprotokolls (#286, Scheibe 2 von #273)**

Die Tabelle aus `precondition_origins.py` (#285) wird zur Pflichtsektion
`## Herkunft der Vorbedingungen` im Adversary-Prüfprotokoll. Für jede Verdachtszeile (höchstens
eine Produktions-Schreibstelle) muss der Prüfer *Bedingung davor* und *Test für diesen Weg*
ausfüllen. Siehe `docs/specs/feat-286-herkunft-vorbedingungen.md`.

- `core/hooks/adversary_dialog.py`: `validate_dialog_artifact_ex()` prüft die Sektion als letzten
  Schritt (fehlt → `format`, unvollständige Verdachtszeile → `content`); `scaffold` rendert einen
  Platzhalter vor `## Verdict`. Commit-Gate und Phase-8-Übergang erben die Prüfung.
- `config.yaml`: neuer Block `precondition_section_gate` (`enabled`, `mode: warn|block`,
  `skip_fast_track`). Default `mode: warn` — fehlt der Block, wird gewarnt, nicht geblockt.
  Neues optionales Feld `precondition_origins.default_lang`.
- `/50-implement` Step 8a ruft `precondition_origins.py` auf, wenn `default_lang` gesetzt ist;
  `implementation-validator.md` beschreibt den neuen Pflichtabschnitt.

**Herkunft von Testvorbedingungen maschinell einsammeln (#285, Scheibe 1 von #273)**

Ein Test, der seine Ausgangslage per Zuweisung herstellt (`objekt.feld = wert`), prüft nur das
Verhalten ab dieser Lage — nicht, ob der Betrieb je dorthin gelangt. Das neue Werkzeug sammelt die
drei dafür nötigen Tatsachen maschinell ein: welche Felder ein Test zuweist, wo im Produktivcode
dasselbe Feld geschrieben wird, und wie oft. Reiner Regelweg (Dateisuche + reguläre Ausdrücke),
kein Sprachmodell. Siehe `docs/specs/feat-285-precondition-origins.md`.

- `core/hooks/precondition_origins.py` (neu): eigenständiges CLI-Programm
  (`--lang`, `--root`, `--config`, `--out`). Liest **alle** Feldnamen aus den Modelldateien, listet
  in der Markdown-Tabelle aber nur die Felder mit mindestens einer Test-Zuweisung — aufsteigend
  nach Zahl der Produktions-Schreibstellen sortiert, Felder ohne Schreibstelle oben und markiert.
  Die Spalten *Bedingung davor* und *Test für diesen Weg* bleiben leer: die füllt der menschliche
  Prüfer, nicht das Werkzeug.
- `config.yaml`: neuer Block `precondition_origins.profiles` mit den Sprachprofilen `swift` und
  `python` (je sechs Schlüssel: `model_globs`, `field_pattern`, `test_globs`, `production_globs`,
  `production_exclude_globs`, `assignment_pattern`). Ein drittes Sprachprofil ist ein weiterer
  Eintrag hier — ohne Codeänderung.

**Kein Gate, keine Pflicht.** Das Werkzeug hängt an keinem Hook und blockiert nichts; es wird von
Hand aufgerufen. Die Anbindung an das Prüfprotokoll folgt in #286. Die Textsuche ist eine
Verdachtsliste, kein Beweis — Zuweisungen über Setter, Reflection oder Memberwise-Initializer
erkennt sie nicht (siehe „Known Limitations" der Spec).

### Fixed

**bash_gate: Erkennungslücken der Commit-Gates geschlossen (Teil A von #299: #296, #298, #304, #284)**

Gängige Schreibweisen umgingen bisher die Commit-Gates oder den Schutz der Workflow-Dateien.
Siehe `docs/specs/fix-299-bash-gate-erkennung.md`.

- `core/hooks/bash_gate.py`: Ein Whitelist-Treffer überspringt in Schritt 3b nur noch den
  Block, nicht mehr Secrets- und Commit-Gates (`git commit -m x -- .claude/workflows/<wf>.json`
  wird geprüft). Whitelisted ist ein Befehl nur, wenn JEDES Segment einen Eintrag trifft
  (`git status && sed -i … <state>` wird geblockt); nicht zerlegbare Befehle wie bisher.
  Schritt 3b zählt geschützte Pfade nur in nicht-whitelisted Segmenten
  (`workflow.py status 2>&1 | tee out.log` bleibt erlaubt).
  Die Rebase-Pflicht-Meldung rät zu `git rebase --autostash origin/main`, das bei
  vorgemerkten Dateien gelingt (#284).
- `core/hooks/hook_utils.py`: `bash -lc`, `sh -ec`, `bash --login -c`, `bash -o … -c`,
  `--rcfile`/`--init-file` werden als verschachtelte Shell erkannt (#298). Umleitungen samt
  Ziel und Ziffern-Präfix vor dem Unterbefehl werden übersprungen (`git >/dev/null commit`,
  `git 2>&1 commit`); `>&`, `&>`, `&>>` sind keine Befehlstrenner mehr, `git status 2>&1`
  gilt als reines git (#304). `--attr-source` nimmt einen Wert, `--exec-path` nicht mehr.

**Freigabe: Einschränkungen in Folgezeilen und Bedingungswörter (#311, Befunde F001/F006/F007/F008 aus #277)**

`go⏎erst die Doku` setzte eine GREEN-Freigabe, `approved⏎später` die Spec-Freigabe, und
`go, falls Henning zustimmt` galt ebenfalls als Freigabe. Spec: `docs/specs/fix-311-freigabe-folgezeilen.md`.

- `core/hooks/phase_listener.py`: Fragezeichen und Einschränkungswörter heben die Freigabe auch in
  Folgezeilen auf (ganze Nachricht, Klammer-Einschübe ausgenommen); Phrase, Füllwort und
  Zusatzwörter gelten weiter nur in Zeile 1. Override verlangt leere Folgezeilen. `NEGATION_WORDS`
  um falls, sobald, bevor, solange, sofern, unless, until, once erweitert. Der Verworfen-Hinweis
  nennt die Folgezeile als Grund.
- `core/hooks/bash_gate.py`: Kommentar verweist auf die konfigurierten Freigabe-Phrasen statt fest
  „go"/„freigabe"/„approved".
- `docs/specs/fix-170-go-freigabe-phrase.md`: Schritt 6, Known Limitations und Beispieltabelle an
  die Folgezeilen-Regel und die aktuelle Wortliste angeglichen.

**Freigabe-Wörter: Sperrmeldung aus Config, Einschränkungen heben auf, Rückmeldung sichtbar (#277, fasst #268 + #175, dazu #310)**

Das Post-Implementation-Gate forderte „tippe 'go', 'freigabe' oder 'approved'", obwohl in phase6
nur die GREEN-Phrasen wirken; Sätze wie „go, erst noch die Doku" setzten eine Freigabe; und alle
Rückmeldungen des `phase_listener` gingen auf stderr, das bei `UserPromptSubmit` niemand sieht.
Spec: `docs/specs/fix-277-freigabe-woerter.md`.

- `core/hooks/post_implementation_gate.py`: beide Sperrmeldungen nennen die konfigurierten
  `workflow.green_phrases` (über `phase_listener.green_phrases_text()`), nicht mehr fest verdrahtet.
- `core/hooks/phase_listener.py`: `NEGATION_WORDS` um deutsche Einschränkungen erweitert (erst,
  später, wenn, noch, war, fehlt, nein, nie, niemals, nichts, moment, nö) — gilt für Spec-Freigabe,
  GREEN und Override. Meldungen erscheinen als `systemMessage` in genau einem JSON-Objekt auf stdout
  (Statusvermerk dann in `additionalContext`); ohne Meldung bleibt stdout der reine Statusvermerk,
  stderr bleibt Debug-Spiegel. Verworfen-Hinweis und Falsche-Phase-Warnung nennen Stichwort und die
  konfigurierte Phrase statt „go oder approved".
- `docs/specs/fix-170-go-freigabe-phrase.md`: Schritt 4 an Tabelle/AC-4 angeglichen (Override:
  Phrase allein bis Zeilenende).

**Testausgaben richtig erkennen: ANSI, xcbeautify, „übersprungen" (#275, fasst #201 + #202 + #256①)**

Mit ANSI-Farbcodes ummantelte Fehlerzeilen, xcbeautify-Marker („❌"/„✖") und die
xcodebuild-Summary `Executed … with N tests skipped and M failures` wurden nicht oder falsch
erkannt — echte RED-Artefakte wurden abgewiesen, `qa_gate` meldete „Could not determine test
result." statt einer Zahl, und ein Lauf, in dem nichts bestanden hat und alles übersprungen wurde,
galt als grün. Spec: `docs/specs/fix-275-testausgabe-erkennung.md`. Scope: bewusst über dem
Scoping-Limit (PO-Entscheidung 2026-10-01), zwei Commits — Erkennung, dann skipped-Regel.

- `core/hooks/hook_utils.py`: neu `strip_ansi()`, die einzige ANSI-Entfernung im Framework.
- `core/hooks/tdd_enforcement.py`: Fehler-Evidenz auf bereinigtem Text; neu `❌`, `✖`, `✘`,
  `TEST FAILED`, `Test run with … failed`, `N≥1 failures`, `EXIT≥1` (`0 failures`/`EXIT=0` öffnen
  nichts). Ein Artefakt nur mit Übersprungenem bleibt abgewiesen.
- `core/hooks/qa_gate.py`: eigenes ANSI-Muster entfällt; `Executed`-Zeile auch mit `skipped`, nur
  die letzte (Gesamt-)Zeile liefert die Zahlen, Fehlschlag meldet `M/N` — bei mehreren
  `Executed`-Zeilen macht jede rote Zeile den Lauf rot, auch vor einer grünen. pytest-Summary mit
  `N error(s)` oder `0 passed` ist nie grün. Neue Regel: 0 bestanden + ≥ 1
  übersprungen bzw. `Executed 0 tests` ist nicht grün — auch nicht über `** TEST SUCCEEDED **`
  oder eine pytest-Summary `0 passed, 5 skipped`. Gemischte Läufe bleiben grün und nennen die Zahl.
- `core/hooks/post_bash.py`: Fail-Guard auf bereinigtem Text, erkennt `✖`/`❌`/`N≥1 failures`;
  Lauf ohne Bestandenes mit Übersprungenem wird als Hinweis `skipped` statt `passed` vermerkt.
- Report-Vorlagen (`60-validate`, `82-test`, `implementation-validator`, `test-runner`): Feld
  „übersprungen" und der Satz, dass 0 bestanden + ≥ 1 übersprungen nicht grün ist.

**Adversary-Protokollformat hat eine Quelle, Kennzahlen werden geschrieben (#278, fasst #263 + #247)**

Das Rundenformat (`### Runde N`) stand in keiner Anweisung — ein inhaltlich vollständiges
Protokoll mit `## Runde N` wurde am 2026-09-27 grundlos abgewiesen. `adversary_findings_total`
und `scope_files_changed` blieben strukturell immer 0, weil sie nie geschrieben wurden.
Spec: `docs/specs/fix-278-adversary-protokoll-format.md`.

- `core/hooks/adversary_dialog.py`: Rundenzählung akzeptiert `##` und `###`; neuer Subcommand
  `scaffold <workflow> <spec>` gibt das Protokoll-Gerüst aus (Checkliste, `MIN_ROUNDS`
  Rundenköpfe, `## Verdict`); `stamp` schreibt nach dem Hash-Block best-effort
  `adversary_findings_total` (eindeutige `ID: F…` außerhalb von Codeblöcken) und
  `affected_files` (Phase-8-Änderungsmenge) in den aktiven Workflow.
- `core/hooks/workflow.py`: `write-log` schreibt `unbekannt` statt `0`, wenn die Kennzahlen nie
  persistiert wurden; `set-field adversary_findings_total` speichert eine Zahl.
- `core/agents/implementation-validator.md`, `core/commands/50-implement.md`: verweisen auf
  `scaffold` statt das Format in Prosa zu beschreiben.

**Gate-Event-Log respektiert Worktree-Wurzel (#280, Befund 2 von #265)**

`log_gate_event()` löste ihren Schreibort bisher immer über `find_project_root()` auf — richtig
für geteilten Zustand (Workflow-JSONs), aber falsch für dieses reine Beobachtungs-Log: eine
Blockade in einer Worktree-Sitzung landete im `.claude/gate-events.jsonl` des Haupt-Ordners statt
im eigenen. Spec: `docs/specs/infra/fix-280-worktree-config-isolation.md`.

- `core/hooks/hook_utils.py`: `log_gate_event()` löst die Wurzel jetzt per
  `find_worktree_root() or find_project_root()` auf — dasselbe, bereits produktiv genutzte Muster
  wie in `observable_surface_report()` (#96). Haupt-Ordner-Sitzungen verhalten sich bit-identisch
  zum bisherigen Stand.
- `tests/test_sync_main_169.py`, `tests/test_session_singleton_guard.py`: Autouse-Fixtures pinnen
  `find_worktree_root` zusätzlich, damit In-Process-Aufrufe der Guards nicht mehr reale Zeilen ins
  echte `.claude/gate-events.jsonl` dieses Repositories schreiben.
- `tests/test_gate_event_log_181.py`: gleiche Pinnung nachgezogen, nachdem ein echter Lauf zeigte,
  dass `find_worktree_root()` gegen die dort gesetzte `CLAUDE_PROJECT_DIR`-Isolation gewinnt, sobald
  `pytest` selbst in einem Worktree läuft.
- `tests/test_gate_event_log_worktree_280.py` (neu): Regressionstest mit echtem Haupt-Repo und
  echtem `git worktree add` (Muster aus #96) — belegt AC-1 bis AC-3.

Aus Scope ausgekoppelt: `config_loader.load_config()` löst im Worktree weiterhin die
Haupt-Ordner-`config.yaml` auf (Befund 1 / #241) — eigener Vorgang unter #292. Ein Rest-Leck aus
anderen, hier nicht behandelten Testdateien (`bash_gate`-, `secret_egress_guard`-Aufrufe) ist in
#295 dokumentiert.

**Freigabe-Marker an den aktuellen Prüflauf gebunden statt nur an den Workflow-Namen (#134)**

Ein Freigabe-Marker `user_approved_validation_<name>`, der seinen Workflow überlebte, entsperrte
jeden späteren Workflow gleichen Namens beim ersten Code-Edit. Spec:
`docs/specs/fix-134-approval-marker-binding.md`.

- `core/hooks/phase_listener.py`: GREEN-Freigabe schreibt den `created`-Wert des lebenden Locks
  in den Marker; ohne Lock entsteht kein Marker.
- `core/hooks/post_implementation_gate.py`: Marker entsperrt nur, wenn sein Inhalt zum Lock passt;
  der Lock trägt `workflow_created` und wird verworfen, wenn er zu einer früheren Lebensdauer eines
  gleichnamigen Workflows gehört. Verworfene Marker/Locks landen im Gate-Event-Log.
- `tests/test_post_implementation_gate_marker_binding.py` (neu): AC-1 bis AC-7 plus AC-4b
  (verwaistes Lock+Marker-Paar eines wiederverwendeten Namens).

## [3.34.0] - 2026-09-29

### Added

**Beobachtbare Oberfläche erkennen — Schlussfrage in `/60-validate` abgestuft (#260, Hälfte 2 von #147)**

Die Schlussfrage „Soll ich den Code committen?" wurde bisher immer gestellt, auch wenn eine
Änderung ausschließlich Hooks, Tests oder interne Doku betraf — dort gibt es nichts, was der
Product Owner beurteilen könnte. Die neue Prüfung entscheidet das regelbasiert aus der
tatsächlich geänderten Dateiliste von `git` (ADR-0260, siehe
`docs/specs/fix-260-observable-surface.md`).

- `core/hooks/hook_utils.py`: neue Funktion `has_observable_surface() -> (bool, str)` plus
  `observable_surface_report()` (zählende Variante) und Helfer für Basis-Stand und Dateiliste.
  Die Dateiliste ist die Vereinigung aus vier `git`-Quellen, inklusive
  `ls-files --others --exclude-standard` — eine neu angelegte, noch nicht hinzugefügte Datei
  zählt mit. Zwei Default-Musterlisten als Modul-Konstanten
  (`OBSERVABLE_SURFACE_PATTERNS`, `OBSERVABLE_NON_SURFACE_PATTERNS`).
- `core/hooks/workflow.py`: neuer Unterbefehl `observable-surface`. Fünf Zeilen auf stdout
  (`OBSERVABLE_SURFACE`, `REASON`, `FILES`, `ROOT`, `CONFIG`), Rückgabecode immer 0 — eine
  Auskunft, kein Gate. Braucht bewusst keinen aktiven Workflow. `ROOT=`/`CONFIG=` machen die
  Diskrepanz aus #153 sichtbar: Config aus dem Hauptrepo, Messung im Worktree.
- `config.yaml`: neuer Block `observable_surface` (`enabled`, `surface_patterns`,
  `non_surface_patterns`, `base_branch`) mit dem Hinweis, dass Modulprojekte ihre eigenen
  Oberflächen-Muster hier eintragen müssen — `config_loader` merged Modul-Configs nicht.
- `core/commands/60-validate.md` (+ generiertes `skills/60-validate/SKILL.md`): Pflicht-Aufruf
  vor der Zusammenfassung und die Vier-Kombinationen-Tabelle aus Oberfläche × dokumentierter
  Autonomie. Der bestehende Abschnitt „Autonomen Weiterlauf prüfen" bleibt unverändert daneben.

**Fail-closed:** Nur der positive Nachweis, dass jede geänderte Datei nachweislich keine
Oberfläche berührt, lässt die Frage entfallen. Jede Unsicherheit — fehlerhaft geformter oder
abgeschalteter Config-Block, kein auflösbarer Basis-Stand, `git`-Fehler, leere Dateiliste,
unbekannte Dateiendung — führt zur Frage. Befehlstexte (`core/commands/*.md`,
`.claude/commands/*.md`, `skills/*/SKILL.md`, `CLAUDE.md`) gelten dabei als Oberfläche, nicht
als unsichtbare Doku (PO-Entscheidung E1).

### Fixed

**Adversary-Nachweis an die tatsächliche Änderungsmenge gebunden (#259) — 3.34.0**

Commit-Gate und Phase 8 prüften das gestempelte Dialog-Artefakt nur auf Form, Runden und
Hash-Frische der zitierten Dateien — ein fremdes Protokoll, das nur seine eigenen Dateien
zitiert, öffnete beide Gates (F001, reproduziert). Spec: `docs/specs/fix-259-adversary-diff-binding.md`.

- Abdeckungsprüfung: Jede Code-Datei der Änderungsmenge muss im letzten `## Geprüfte
  Dateien`-Block stehen. Commit-Gate: der entstehende Commit, immer mindestens der Index. Bei
  `-a`, Pfadangabe, leerem Index oder begleitendem `git add` kommt der Arbeitsbaum gegen HEAD
  hinzu, bei `--amend` Index und Arbeitsbaum gegen `HEAD~1`. `--amend` zählt nur als echte
  Option, nicht im Nachrichtentext. Teilweise gestagte Code-Dateien blocken zusätzlich.
  Phase 8 (`phase`, `complete`, `finish`):
  Arbeitsbaum plus untrackte Dateien gegen die Basis — das neue State-Feld `base_commit`
  (von `workflow.py start` gesetzt) oder `merge-base(origin/main, HEAD)`, der jüngere gültige
  Vorfahre von HEAD gewinnt; ohne beide nur HEAD (degradiert, die Meldung nennt es). Ein
  git-Fehler im gültigen Arbeitsbaum blockt (fail-closed), ohne Git-Arbeitsbaum entfällt die
  Prüfung. Ob ein Arbeitsbaum vorliegt, entscheidet das Dateisystem (`.git` mit `HEAD`,
  Worktree-`gitdir:`, `GIT_DIR`), nicht die git-Ausgabe. Ein komplett scheiterndes git blockt
  deshalb, statt als „kein Repository“ durchzugehen.
- Neu: `adversary_dialog.py required-files` listet genau die Phase-8-Menge (stdout) samt Basis
  (stderr). `hook_utils.is_gated_code_path` ist die gemeinsame Code-Definition von TDD- und
  Nachweis-Gate; `edit_gate.py` bezieht seine drei Listen von dort (verhaltensgleich).
- F002: ein Dialog-Artefakt außerhalb von Projekt und Worktree (auch per Symlink) zählt nicht.
  F003: `check_dialog_evidence` und `qa_gate.py --checklist` werten das geparste Verdict
  (`dialog_verdict`) statt einer Substring-Suche. F004: ohne Workflow-Namen gibt es keinen
  Standardpfad mehr.
- Kill-Switch `config.yaml` → `adversary_coverage_gate.enabled: false` (nur Abdeckung und
  Teilstaging; #253 und F002–F004 wirken weiter). Doku: `/50-implement` 8c,
  `implementation-validator` Step 3/6, `/60-validate` Step 2b (Code-Fix = BROKEN-Pfad),
  `CLAUDE.md`, `docs/WORKFLOW_GUIDE.md`.

**Migration für laufende Workflows:** Ein Workflow, dessen Dialog vor diesem Update
gestempelt wurde, braucht einen neuen Dialog, der jede Datei aus `adversary_dialog.py
required-files` per `Code reference:` zitiert, danach `stamp` und `add-artifact`. Workflows
ohne `base_commit` messen gegen `merge-base(origin/main, HEAD)`. Ausweg beim Commit: der
Override-Token; in Phase 8: der Kill-Switch oder `workflow.py abandon`.

**Freigegebene Spec ist eingefroren — `/60-validate` blockiert nicht mehr am eigenen
docs-updater (#230)**

Der Übergang nach `phase8_complete` schlug mit „PO-Briefing ist veraltet" fehl, weil Step 3
von `/60-validate` den docs-updater auf die bereits freigegebene Spec-Datei ansetzte
(Status-Feld, AC-Checkboxen). Das verschob deren `spec_sha256()` — genau den Hash, an den
`set-briefing` das PO-Briefing bindet und den `_check_po_briefing()` für **jede** Transition
≥ `phase4_approved` prüft. Der Fix beseitigt die Ursache statt sie abzufedern.

- `core/hooks/edit_gate.py`: neuer Schritt **1d. Spec-Freeze nach Freigabe**. Ist die
  Zieldatei die `spec_file` eines Workflows in Phase ≥ `phase4_approved` (bis einschliesslich
  `phase8_complete`), wird Edit/Write blockiert. Der Check steht bewusst **vor** Schritt 2/2b:
  `ALWAYS_ALLOWED_DIRS` (`docs/`) und `ALWAYS_ALLOWED_PATTERNS` (`\.md$`) hätten die Spec
  sonst bedingungslos durchgewunken. Neue Helfer `_find_workflow_by_spec_file()`,
  `_matches_spec_file()`, `_relative_to_roots()`, `_approved_phases()` (PHASES aus
  `workflow.py`, damit keine Doppel-Pflege entsteht).
- **Archivierte Workflows friert der Guard nicht ein:** `_find_workflow_by_spec_file()` wertet
  bewusst nur eine noch LIVE Datei unter `.claude/workflows/` aus, nicht
  `_read_active_workflow()` — die fällt auf `_archive/<name>.json` zurück. Nach
  `workflow.py finish` bleibt die `OPENSPEC_ACTIVE_WORKFLOW`-Var der Shell stehen (ein
  Kindprozess kann sie nicht löschen) und `resolve_active_workflow()` prüft diese dritte
  Quelle nicht auf Existenz; über den Archiv-Fallback wäre die Spec eines abgeschlossenen
  Workflows dauerhaft gesperrt. `_read_active_workflow()` selbst bleibt unverändert — andere
  Aufrufer nutzen den Archiv-Fallback absichtlich.
- Fluchtweg unverändert: eine wirklich gewollte Nachbesserung braucht das Wort „override"
  (Workflow-, `__infra__`- oder globales Token, 1 h TTL).
- `core/commands/60-validate.md` + `skills/60-validate/SKILL.md`: Step 3 übergibt
  `spec_file_path` nur noch als Lesekontext und weist ausdrücklich darauf hin, dass die Spec
  eingefroren ist.
- `core/agents/docs-updater.md`: „Documentation Locations" führt die Entity-Spec nur noch für
  die Zeit vor der Freigabe als Ziel; danach ist sie schreibgeschützt.
- `docs/specs/_template.md`: Platzhalter „wird nach der TDD-RED-Phase eingetragen" entfernt —
  er versprach eine nachträgliche Änderung an einer eingefrorenen Datei. Die Test-Zuordnung
  gehört jetzt bereits in die Spec-Erstellung.

**TDD-Gate hielt echte pytest-Ausgabe für gefälscht, sobald sie Framework-Doku zitiert (#262, Epic #199)**

`tdd_enforcement._PLACEHOLDER_RE` lief über den kompletten Artefakt-Inhalt. Prüft ein RED-Test
den Inhalt eines Framework-Dokuments (`skills/*/SKILL.md`, `core/commands/*.md`), schreibt
pytest bei gescheiterter Assertion das ganze Dokument in die Ausgabe — und
`skills/40-tdd-red/SKILL.md` enthält die Zeile „❌ **Placeholder artifacts** → Hook will block
implementation". Das Gate blockte damit jeden `Edit`/`Write` in `phase6_implement` an seiner
eigenen Warnung vor gefälschten Artefakten. Live aufgetreten am 2026-09-27 im Vorgang
`fix-147-validierung-abstufen`; die Blockade war nur über `_ALWAYS_ALLOWED`-Pfade und `Bash`
zu umgehen, also gar nicht, sobald noch eine Code-Datei zu schreiben war.

- `core/hooks/tdd_enforcement.py`: Die Platzhalter-Suche sieht nur noch den **Rahmen**, den der
  Runner selbst erzeugt. Vom Runner **zitierter** Fremdinhalt ist ausgenommen — `E `-Zeilen
  (Assertion-Detail/longrepr), `> `-Zeilen (ausgeführte Quellzeile) und aufgefangene
  Ausgabeblöcke (`---- Captured stdout call ----` bis zum nächsten Abschnittskopf). Neue Helfer
  `_iter_frame_lines()` und `_find_placeholder()`, neue Muster `_QUOTED_LINE_RE`,
  `_CAPTURED_HEADER_RE`, `_SECTION_HEADER_RE`. Gleiches Vorgehen wie `_TAP_SUMMARY_RE` für
  `node --test` (#73), nur allgemeiner; die Fehler-Evidenz-Prüfung (`_FAILURE_RE`) läuft
  unverändert auf dem Originaltext.
- Der Abschnittskopf verlangt mindestens zehn Füllzeichen plus Titel, damit eine `---`-Zeile aus
  zitiertem Markdown (YAML-Frontmatter) einen aufgefangenen Block nicht vorzeitig beendet.
- Die Blockier-Meldung nennt jetzt **Zeilennummer und Fundstelle**. Im Livefall wies sie nur die
  Datei aus — das war der eigentliche Zeitfresser bei der Ursachensuche.

**Bewusst nicht gemacht:** Ein Artefakt mit erkennbarer Test-Zusammenfassung pauschal als echt
durchzuwinken (Vorschlag 2 im Vorgang). Das hätte das Gate geöffnet — eine erfundene Datei mit
gefälschter Summenzeile wäre trotz `TODO: echte Ausgabe einfügen` durchgekommen. Der Fehlalarm
verschwindet ohne diese Lockerung; Platzhalter im Artefakt-Rahmen blocken weiterhin.

Abgrenzung: nicht #89 (Wort als Teilstring in einem Bezeichner, per `\b`-Grenzen gelöst) und
nicht #73 (TAP-Summary von `node --test`). Regressionstests:
`tests/test_tdd_enforcement_embedded_content_262.py` (8 Fälle, davon 3 zur Absicherung, dass
das Gate seine Zähne behält).

### Tests

- `tests/test_observable_surface_260.py`: 14 Tests (AC-1 bis AC-14), jeder mit eigenem
  Wegwerf-Git-Repo im Subprozess — `load_config()`/`find_project_root()` cachen, ein
  In-Prozess-Test mit mehreren Config-Ständen wäre reihenfolgeabhängig.
- `tests/test_edit_gate_spec_freeze_230.py`: 8 Tests (AC-1 bis AC-6 plus ein Regressionstest
  für den archivierten Workflow mit stehengebliebener Env-Var), hermetisches Fake-Projekt pro
  Test, `edit_gate.py` im Subprozess mit JSON-Payload über stdin.
- `tests/test_adversary_coverage_gate_259.py`: 150 Tests (AC-1 bis AC-16), End-to-End über die
  echten Hook-Skripte in Wegwerf-Repos (Bare-Repo als `origin`, `git worktree add`).

## [3.33.0] - 2026-09-27

### Changed

**Zwei PO-Tastendrücke nach der Freigabe abgeschafft (#147, Hälfte 1 von #250) — 3.33.0**

Nach der Spec-Freigabe musste der Product Owner zweimal einen Slash-Befehl selbst eintippen
(`/50-implement` nach der TDD-RED-Phase, `/60-validate` nach der Implementierung), obwohl an
beiden Stellen keine neue Entscheidung fällt — sie ist mit `approved` bzw. mit `go` bereits
getroffen (ADR-0147, siehe `docs/specs/fix-147-validierung-abstufen.md`).

- `skills/50-implement/SKILL.md`, `skills/60-validate/SKILL.md`: `disable-model-invocation`
  von `true` auf `false` — der Skill-Tool-Selbstaufruf ist damit freigeschaltet.
- `core/commands/40-tdd-red.md`, `core/commands/50-implement.md`: Die STOPP-Sätze
  („**NICHT** selbst … Warte bis der User … tippt.") sind durch dieselbe
  Zwei-Fälle-Chaining-Anweisung ersetzt, die für den Übergang `approved` → `/40-tdd-red`
  bereits produktiv ist: ohne `/clear` Selbstaufruf, mit `/clear` regulärer Wiedereinstieg
  über den expliziten Befehl. Die Anweisungen stehen außerhalb der
  `/clear`-Checkpoint-Blöcke.
- `.claude/commands/50-implement.md`, `.claude/commands/60-validate.md`: Vollkopien werden
  dadurch zu 6-Zeilen-Thin-Redirects (`setup.py . --refresh-aliases`, −655 Zeilen); die vier
  weiterhin gesperrten Alias-Kopien bekommen den neuen Versions-Marker.
- Doku: `docs/WORKFLOW_GUIDE.md`, `core/commands/00-intake.md`, `README.md` beschreiben die
  Validierungsphase nicht mehr als „manuelle Validierung" bzw. als PO-Tastendruck — sie
  besteht aus vier automatischen Prüfagenten und dem docs-updater.

**Unverändert:** Kein Hook wird angefasst. `git commit` bleibt ohne VERIFIED-Verdict
blockiert (`bash_gate.py`), Code-Edits bleiben ohne registrierte RED-Artefakte blockiert
(`edit_gate.py`/`tdd_enforcement.py`), die GREEN-Freigabe `go` und der Adversary-Dialog
bleiben Pflicht. Die Erkennung, ob eine Änderung überhaupt eine beobachtbare Oberfläche hat,
ist Hälfte 2 (#260) und nicht Teil dieser Version.

### Tests

- `tests/test_skill_stop_instruction.py`: umgedreht — prüft jetzt Existenz und Position der
  Chaining-Anweisungen statt der STOPP-Sätze (AC-3 bis AC-6).
- `tests/test_repo_own_aliases_147.py` (neu): `alias_sync.find_stale_aliases()` gegen die
  echten Repo-Dateien statt gegen `tmp_path` (AC-7) und Doku-Formulierungen (AC-9).
- `tests/test_setup_command_aliases.py`: Beispiel für einen gesperrten Skill von
  `50-implement` auf `70-deploy` umgestellt (AC-8).

## [3.32.1] - 2026-09-27

### Fixed

**Commit-Gate und Phase 8 verlangen einen gültigen Adversary-Dialog-Nachweis (#253) — 3.32.1**

`post_bash.py` setzte nach JEDEM grünen Testkommando `adversary_verdict = "VERIFIED:<framework>"`
— egal wer testete und in welcher Phase. Commit-Gate (`bash_gate.py` 5c) und der Übergang nach
`phase8_complete` prüften nur den String-Präfix: Der eigene GREEN-Lauf des Developer Agents
öffnete den Commit, bevor der Pflicht-Dialog (`/50-implement` Step 8) überhaupt lief, und nach
einem BROKEN überschrieb ein direkter `pytest`-Lauf das Urteil kommentarlos mit VERIFIED.
Dieselbe Lücke bestand über `set-field adversary_verdict AMBIGUOUS` plus `override-ambiguous`.

- `post_bash.py`: Beobachtung statt Urteil. `_set_adversary_verdict` entfällt, `_record_test_run`
  schreibt nur `last_test_run = {result: passed|failed, runner, at}`. `runner` ist der
  Test-Indikator (längster Treffer — `cargo test` enthält `go test`), nie der Befehl selbst
  (Inline-Credentials). Fehler-Evidenz schreibt `failed`, damit kein grüner Hinweis veraltet
  stehen bleibt. `adversary_verdict` wird hier nie mehr gelesen oder geschrieben.
- `adversary_dialog.py`: neu `find_dialog_artifact` (zuletzt registriertes `adversary_dialog`,
  sonst Standardpfad `docs/artifacts/<workflow>/adversary-dialog.md`; relative Pfade
  worktree-first; ein registrierter, fehlender Pfad fällt nicht still auf den Standardpfad
  zurück) und `check_dialog_evidence` — die eine Regel für beide Gates:
  `validate_dialog_artifact_ex` unverändert (Checkliste, ≥ 2 Runden, Verdict, Hash-Bindung aus
  #131) plus Widerspruch „State VERIFIED, Artefakt nur AMBIGUOUS". Wirft nie (fail-closed).
- `bash_gate.py` 5c: VERIFIED sowie AMBIGUOUS+Override zählen nur mit gültigem Nachweis, sonst
  Block mit Grund, „Ein grüner Testlauf ersetzt den Adversary-Dialog nicht" und dem Weg (Dialog,
  `stamp`, `add-artifact adversary_dialog`). Der User-Override-Token hebt den Block auf; fehlt
  das Modul, gilt der Nachweis als nicht erbracht. Fast-Track-Ausnahme und die Meldungen für
  AMBIGUOUS ohne Override bzw. fehlendes Verdict bleiben unverändert.
- `workflow.py` `_validate_transition`: dieselbe Regel für `phase phase8_complete`, `complete`
  und `finish` („Adversary verdict ohne gültigen Dialog-Nachweis — <Grund>"), wie bisher ohne
  Override-Pfad.
- `qa_gate.py`: ohne `--checklist` weiterhin `VERIFIED:<Testergebnis>`, aber statt „Commit is
  now allowed." der Hinweis auf das zusätzlich nötige Dialog-Artefakt; mit `--checklist`
  unverändert.
- Tests: `tests/test_adversary_evidence_gate_253.py` (neu); Fixtures in
  `test_verdict_pipeline_77.py`, `test_gate_fixes_26_38_34.py` und
  `test_workflow_name_validation.py` bekommen ein gültiges Artefakt bzw. prüfen `last_test_run`.
  Doku: CLAUDE.md, README.md, `docs/WORKFLOW_GUIDE.md`, `/50-implement`, `/60-validate`,
  `/80-workflow` (qa_gate-Beispiel) und die CLAUDE.md-Vorlage in `setup.py` für neue Projekte.

**Migration:** Laufende Workflows, deren `VERIFIED:<framework>` aus `post_bash.py` stammt,
blocken nach dem Update bei Commit und Phase 8, bis ein echter Dialog registriert ist. Auswege:
Dialog nachholen (`/50-implement` Step 8); für den Commit einmalig ein Override-Token (User
tippt „override"); für einen Workflow ohne Prüfgegenstand `workflow.py abandon`. Bekannte Grenze:
ein vorsätzlich selbst geschriebener und gestempelter Dialog besteht die Prüfung weiterhin —
geprüft werden Form und Hash-Bindung, nicht die Urheberschaft. Ebenso ein bewusst registriertes
fremdes Protokoll (anderer Workflow oder absoluter Pfad), das die aktuelle Änderung nicht zitiert:
Ein Abgleich zwischen gehashten Dateien und geändertem Code fehlt noch (#259).

## [3.32.0] - 2026-09-26

### Changed

**Weckruf-Pflichtblöcke auf einen Rückfall je Befehl reduziert (#88) — 3.32.0**

Vier Befehlsdateien schrieben nach jedem Subagenten-Spawn einen eigenen Pflichtblock mit
`ScheduleWakeup(...)` vor — 13 Vorkommen in `core/commands/` und identisch 13 in den daraus
generierten Skills, zusammen 26. Die Intervalle (180–600 s) feuerten regelmäßig erst, nachdem
der überwachte Agent längst zurückgemeldet hatte: eine PFLICHT, die strukturell nie griff.

- `core/commands/{20-analyse,30-write-spec,50-implement,60-validate}.md`: alle bisherigen
  Pflichtblöcke entfernt, ersetzt durch **je einen** Abschnitt „### Hängende Subagenten“ direkt
  vor dem ersten Spawn-Schritt der Datei — acht Vorkommen statt 26 (vier Befehle plus die vier
  daraus erzeugten Skills).
- Primärer Mechanismus ist jetzt der automatische Wiederaufruf der Sitzung, sobald der
  Hintergrund-Agent fertig ist, plus Nachfassen per `TaskList` / `TaskStop` beim nächsten
  eigenen Zug — kein endloses Warten, kein Wecker dazwischen.
- Der verbliebene `ScheduleWakeup`-Aufruf ist ehrlich als nachrangiger Rückfall **nur für den
  `/loop`-Kontext** gekennzeichnet und deckt mit Mindestintervall 1200 s den ganzen Phasen-
  Ablauf ab statt eines einzelnen Spawns.
- `skills/*/SKILL.md` über `scripts/sync_skills.py` nachgezogen (Generat, kein Hand-Edit).
- Neu: `tests/test_wakeup_blocks.py` — prüft per Glob über `core/commands/*.md` und
  `skills/*/SKILL.md`, dass je Datei höchstens ein `ScheduleWakeup(` steht, jedes Intervall
  ≥ 1200 s beträgt, der alte Pflicht-Marker nirgends mehr vorkommt und der Ersatz-Absatz in
  allen vier Befehlsdateien wortgleich vorhanden ist.

## [3.31.1] - 2026-09-26

### Fixed

**Secret-Egress-Guard erlaubt /dev/null, Standard-Kanäle und das Sitzungs-Scratchpad (#237, #239) — 3.31.1**

`secret_egress_guard.py` blockierte drei Ziele, die es nie blockieren sollte: `/dev/null` mit
direkt angehängtem Shell-Trennzeichen (`ls -d ~/x 2>/dev/null; echo done`), jedes echte Ziel mit
angehängtem Trennzeichen (verstümmelter Name in der Meldung) und das private Sitzungs-Scratchpad —
obwohl die Blockade-Meldung selbst das Scratchpad als richtiges Ausweich-Ziel nannte.

- `_shell_write_targets()`: neue Hilfsfunktion `_strip_trailing_shell_noise()` entfernt `;`, `&`,
  `|`, `)` am rechten Rand des Ziel-Strings — **vor** den Ausnahme-Prüfungen, an allen vier
  Fundstellen (shlex-Zweig, `sh -c`/`eval`-Rohtext-Zweig, `ValueError`-Rohtext-Zweig, `tee`-Ziel).
  Ein führendes `&` (`>&2`) bleibt unberührt, die FD-Duplizierungs-Ausnahme gilt damit auch für
  `cmd 2>&1; echo x`.
- Neue Konstante `_ALLOWED_DEVICES = {"/dev/null", "/dev/stdout", "/dev/stderr"}` ersetzt den
  Einzelvergleich gegen `/dev/null`. `/dev/tty` und `/dev/fd/N` bleiben bewusst blockiert:
  `/dev/fd/N` zeigt auf einen beliebigen offenen Deskriptor und könnte den Guard aushebeln.
- Neue Scratchpad-Ausnahme: `_read_payload()` liefert jetzt ein 3-Tupel
  `(tool_name, tool_input, scratchpad_dir)` und reicht das Payload-Feld `scratchpad_dir` über
  `main()`/`find_unsafe_redirects()` bis `_is_outside_safe_zone()` durch. Ziele innerhalb des
  eigenen Scratchpads (auch in Unterordnern) sind sicher; ein FREMDES Scratchpad bleibt blockiert.
  Fehlt das Feld, gibt es keinen Muster-Fallback — ein solcher würde fremde Sitzungen derselben
  Maschine mit einschließen. **Ziel und `scratchpad_dir` durchlaufen dieselbe Auflösung**
  (`Path.resolve()` auf beiden Seiten), bevor verglichen wird: `scratchpad_dir` kommt als
  `/tmp/claude-<uid>/…` aus der Payload, während das Schreibziel auf macOS zu `/private/tmp/…`
  auflöst — ein Vergleich zweier verschiedener Schreibweisen blockierte das eigene Scratchpad.
  Gegen die *unaufgelöste* Ziel-Form zu vergleichen wäre die falsche Reparatur: dieser String
  normalisiert weder `..` noch folgt er Symlinks, `<scratchpad>/../../fremd/leak.txt` bestünde
  die Präfix-Prüfung und die Ausnahme wäre ein Generalschlüssel. Die Präfix-Prüfung bleibt an
  `os.sep` gebunden, damit `…/scratchpad-evil` kein Unterordner von `…/scratchpad` wird. Lässt
  sich `scratchpad_dir` nicht auflösen, wird der Zweig übersprungen (= nicht erlaubt) — bewusste
  Ausnahme vom Fail-open-Prinzip der Datei, weil ein Fehler hier eine Erlaubnis wäre.
- Die Blockade-Meldung empfiehlt das Sitzungs-Scratchpad nur noch Sitzungen, die eins haben.
- **#239 mitgefixt:** `extra_allowed_write_dirs` wirkte seit Einführung (#97) nie, weil die Muster
  ausschließlich gegen den mit `Path.resolve()` **aufgelösten** Pfad geprüft wurden — ein Muster
  wie `^/tmp/` konnte auf macOS nie greifen (`/tmp` → `/private/tmp`). Jetzt zählt ein Treffer auf
  einer der beiden Pfad-Formen. Feldname und Default (`[]`) bleiben unverändert; der `config.yaml`-
  Kommentar verweist nicht mehr aufs Scratchpad (das ist jetzt automatisch erlaubt).
- **`bash_gate.py` mitgezogen:** `_has_real_redirect()` und `_raw_redirect()` teilten exakt
  dieselbe Tokenisierungslücke (`cmd 2>/dev/null; echo x` galt als echter Datei-Redirect). Sie
  bekommen dieselbe Bereinigung als bewusste Parallel-Kopie — kein geteilter Import zwischen den
  Guards (Konvention aus CLAUDE.md/ADR von #97), keine Geräte-Liste, kein Scratchpad-Begriff.

Unverändert: die Wert-Prüfung (`find_leaks()`) läuft weiterhin zuerst und exklusiv, das
Fail-open-Prinzip (jeder interne Fehler → Exit 0) bleibt bestehen, und jedes echte Ziel außerhalb
der Zone wird weiterhin blockiert.

## [3.31.0] - 2026-09-25

### Added

**Footer-Gate: deterministische Prüfung der ❗Du-Fußzeile (#234) — 3.31.0**

Die ❗Du-Fußzeile ist die einzige Zeile, die der PO als „das tippe ich jetzt" liest.
Sie nannte wiederholt den bereits erledigten Befehl (zuletzt `/40-tdd-red #12` statt
`/50-implement #12`). Vier Vorgänger-Fixes (#174/#209/#213/#221) haben ausschließlich
Prompt-Text verschärft — die Fehlerklasse kam jedes Mal zurück. `workflow.next_step()`
kennt den korrekten Schritt bereits deterministisch aus dem State; jetzt wird die
Fußzeile mechanisch dagegen abgeglichen statt nur ermahnt.

- Neuer Hook `core/hooks/footer_gate.py` auf dem Event `Stop` (erstmalige Nutzung
  dieses Events im Framework): findet die letzte `❗ Du:`/`‼️ Du:`-Zeile und blockt per
  Exit 2 — Korrektur im selben Turn —, wenn `workflow.expected_footer_command()` unter
  KEINEM der Slash-Befehle dieser Zeile vorkommt. Bewusst nicht „der erste Treffer muss
  stimmen": Pfade, URLs, Markdown-Links und Formulierungen wie „nicht mehr `/40-tdd-red`,
  sondern `/50-implement`" stehen regelmäßig vor dem gemeinten Befehl.
- Neue Funktion `workflow.expected_footer_command(data)`: dünne Hülle um
  `next_step()` + `issue_number()` — dieselbe Quelle, die `status_note()` ansagt.
- Fail-open ist die tragende Anforderung (der Hook läuft bei jedem Turn-Ende in jedem
  Konsumenten-Projekt): kein Workflow, kaputter State, kaputte Payload, abgeschaltetes
  Framework, fehlende Marker-Zeile, Freitext-Schritt (`phase3_spec`), `phase8_complete`
  → immer Exit 0, nie eine Ausnahme nach außen.
- Schleifenschutz über `.claude/footer_gate_state.json` (worktree-lokal): pro Turn
  höchstens eine Korrektur. Turn-Kennung ist `prompt_id`, ersatzweise ein Hash der
  Antwort (Claude Code < v2.1.196) — dann greift zusätzlich eine Zeitgrenze von 120 s,
  weil Claudes Korrektur den Text und damit den Hash ändert; `stop_hook_active` wird
  nur defensiv ausgewertet.
- Registrierung in `hooks/hooks.json`. Bekannte Grenze: der Copy-Modus
  (`setup.py::generate_settings_json()`) registriert das Event `Stop` noch nicht —
  ausgelagert als #236.
- Tests: `tests/test_footer_gate_234.py` (22 Tests, AC-1 bis AC-10 plus kaputte
  Stop-Payload, Schleifenschutz ohne `prompt_id` und die in der Gegenprüfung
  gefundenen Falsch-Positiv-Fälle).

### Fixed

**edit_gate: "No active workflow"-Block prüfte keinen Override-Token (#232)**

Anders als der Infrastruktur-Check (Schritt 4) prüfte der "No active workflow"-Block
(Schritt 7) keinen Override-Token. In Worktree-Sessions, wo `_is_framework_repo()`
strukturbedingt `False` liefert (der `.claude-plugin/`-Marker liegt nur im aufgelösten
Hauptrepo, nicht in dessen Checkout — Symmetriefall zu #115), lief ein gültiger globaler
Override (`__global__`) dadurch ins Leere: die Prüfung fiel bis zu diesem token-blinden
Block durch, jede Framework-Wartung an `core/hooks/*.py` außerhalb eines Workflows blockte
ohne Ausweg.

- Schritt 7 bekommt dieselbe Fallback-Prüfung wie Schritt 4:
  `_has_override_token("__infra__") or _has_override_token()` vor dem Block.
- Neue Regressionstests: `tests/test_edit_gate_no_workflow_override_232.py`.

## [3.30.4] - 2026-09-23

### Fixed

**adversary_dialog: 60-Minuten-Frist maß die Uhr statt den Prüfling — durch Hash-Bindung ersetzt (#131, Epic #199)**

`validate_dialog_artifact_ex()` band die Gültigkeit eines Adversary-Dialog-Protokolls bisher an
die Datei-`mtime` (`MAX_AGE_MINUTES = 60`) — ein grober Stellvertreter für die eigentliche Frage
„wurde der geprüfte Code seither verändert?", der in beide Richtungen irrte: ein über Nacht liegen
gebliebenes, aber unverändert gültiges Protokoll wurde blockiert (Falsch-negativ, belegter Fall aus
einer Partnersitzung), während Code, der innerhalb der 60 Minuten NACH dem Dialog noch geändert
wurde, ein formal frisches — aber nie geprüftes — Protokoll durchwinkte (Falsch-positiv, die
gefährlichere Richtung, bis jetzt unsichtbar).

- Neuer CLI-Befehl `adversary_dialog.py stamp <artifact-pfad>`: hasht (SHA-256) jede per
  `Code reference: <pfad>:<zeile>` in Findings/Confirmations zitierte Datei und hängt einen
  maschinenlesbaren `## Geprüfte Dateien`-Block ans Artifact an. Dateiliste bewusst aus den
  bereits verpflichtenden Code-reference-Zeilen abgeleitet, nicht aus der Spec-Source-Section
  oder dem meist leeren, nirgends automatisch gesetzten `affected_files`-Workflow-Feld.
- `validate_dialog_artifact_ex()`: `MAX_AGE_MINUTES`-Check ersatzlos entfernt. Neuer Check
  vergleicht den letzten `## Geprüfte Dateien`-Block (Fix-Loop: last-wins wie beim Verdict) mit
  einer frischen SHA-256-Berechnung — Pfade lösen gegen `find_worktree_root() or
  find_project_root()` auf (Worktree-Präzedenz aus #80/#96: eine Worktree-Session misst gegen
  ihren eigenen Arbeitsbaum, nicht den geteilten Haupt-Repo). Abweichung ⇒ `failure_kind="format"`
  („Prüfling seit dem Dialog geändert: `<datei>`. Re-run dialog."), genau wie der frühere
  Alters-Fehler — kein inhaltliches Adversary-Urteil, `qa_gate` überschreibt dafür kein
  bestehendes `adversary_verdict`. Läuft erst NACH der Verdict-Klassifikation (nur für Artefakte,
  die sonst `valid=True` ergäben) — ein BROKEN-Verdict blockt unverändert unabhängig vom Hash-Stand.
- `core/agents/implementation-validator.md`: neuer Pflicht-Schritt 6, `stamp` nach dem VERDICT
  aufzurufen; `core/commands/50-implement.md` Step 8c entsprechend ergänzt.
- ~30 Bestandstests in `test_adversary_dialog_verdict.py`/`test_verdict_pipeline_77.py`, die
  Artefakte ohne Hash-Block per Hand bauen und `valid=True` erwarten, um einen gültigen Block
  ergänzt (Tests, die ohnehin vorher auf `valid=False` enden, sind unberührt).

Spec: `docs/specs/fix-131-adversary-dialog-hash-binding.md`.
Tests: `tests/test_adversary_dialog_hash_binding_131.py`.

## [3.30.3] - 2026-09-23

### Fixed

**edit_gate blockierte Schreibvorgänge außerhalb des Projekts (#80, Epic #199)**

`edit_gate.py` entschied bisher allein anhand von Dateiendung und Workflow-Phase, ob ein
Schreibvorgang erlaubt ist, ohne je zu prüfen, ob der Zielpfad überhaupt zum Projekt gehört. Eine
Wegwerf-Datei weit außerhalb des Repos wurde dadurch wie geschützter Projektcode behandelt und
erzeugte eine irreführende Berechtigungsanfrage an den PO — über Bash zudem trivial umgehbar
(Heredoc statt Write-Tool), verhinderte also nichts, nur verlagerte es auf den unsaubereren Weg.

- Neue Funktion `_is_outside_project()`: prüft den aufgelösten Zielpfad gegen sowohl `_root`
  (Hauptrepo) als auch den aktuellen Worktree (`hook_utils.find_worktree_root()`, falls
  vorhanden). Ein echter Git-Worktree kann per `git worktree add` außerhalb von `_root` liegen
  (Standardverhalten) — eine reine `_root`-Prüfung hätte jede Worktree-Sitzung fälschlich
  ungeschützt gelassen.
- `Path.resolve()` folgt Symlinks, damit ein Link von außen nach innen nicht durchrutscht.
- Eingefügt NACH den bestehenden Protected-State-/Orchestrator-Prüfungen, deren Vorrang für
  Pfade außerhalb des Projekts erhalten bleibt.

Spec: `docs/specs/fast/fix-80-edit-gate-outside-repo.md`.
Tests: `tests/test_edit_gate_outside_repo_80.py`.

## [3.30.2] - 2026-09-23

### Fixed

**`tdd_enforcement`: Testname mit „placeholder" blockierte jede RED-Artefakt-Registrierung (#89, Epic #199)**

`_PLACEHOLDER_RE` prüfte `TODO|PLACEHOLDER|FIXME` ohne Wortgrenzen — anders als `_FAILURE_RE`
zwei Definitionen weiter oben in derselben Datei, das seine Keywords bereits mit `\b(...)\b`
prüft. Ein RED-Artefakt ist echte pytest-Ausgabe; enthielt darin auch nur ein Testname das Wort
„placeholder" als Teilstring — z.B. `test_gate_ignores_known_placeholder_values`, typischerweise
dreimal in echter Ausgabe (Testkopf, Traceback, short test summary) — feuerte die Regel und
blockierte jede Neuanlage von Dateien in `phase6_implement`/`phase6b_adversary`, obwohl das
Artefakt echte Fehler-Evidenz enthielt. Je genauer ein Projekt seine Tests benennt, desto
wahrscheinlicher der Fehlalarm — dieselbe Fehlerklasse wie #73 (TAP-Summary „# todo 0"), neuer
Anlass.

- `core/hooks/tdd_enforcement.py::_PLACEHOLDER_RE`: die drei bloßen Wörter bekommen
  `\b`-Wortgrenzen. Die Klammer-/Phrasen-Alternativen (`<test_output>`, `insert output` etc.)
  bleiben unverändert — sie enthalten Leerzeichen bzw. spitze Klammern, die in einem
  snake_case-/camelCase-Bezeichner nicht vorkommen können.
- Ein echter Platzhalter-Marker (das Wort für sich, mit echten Wortgrenzen) bleibt unverändert
  blockiert — bestätigt durch die weiterhin grünen `TestTapSummaryNotPlaceholder`-Tests aus #73.
- Bewusst nicht enthalten: Testnamen-/Pfadzeilen vor der Prüfung entfernen (bräuchte eine
  Framework-spezifische Heuristik pro Runner, die Wortgrenzen unnötig macht); ein
  `workflow.py`-Kommando zum Ersetzen ungültiger RED-Artefakte (eigener Ausweg, im Issue selbst
  als Zusatz markiert).

Spec: `docs/specs/fast/fix-89-placeholder-wordboundary.md`.
Tests: `tests/test_tdd_enforcement_placeholder_wordboundary_89.py`.

## [3.30.1] - 2026-09-22

### Fixed

**Fußzeile entfiel bei selbst herbeigeführtem Phasenwechsel im selben Turn (#221)**

Live-Beispiel (gregor_zwanzig): Eine Nachricht endete mit „Workflow steht jetzt in Phase 3
(Spec)…" — ohne jede Marker-Zeile, nicht einmal die `⚙`-Zeile. Rekonstruiert per
Workflow-JSON: Claude hatte innerhalb desselben Turns per `workflow.py phase phase3_spec`
selbst die Phase gewechselt. Der `status_note()`-Hinweis wird aber nur beim Start eines
Turns injiziert und spiegelte noch die alte Phase — die Instruktion sagte nichts darüber,
was in diesem Fall gilt, und die komplette Fußzeile wurde offenbar deshalb weggelassen.

- `core/hooks/workflow.py::status_note` und `scripts/sync_skills.py::marker_block`:
  klargestellt, dass ein selbst herbeigeführter Phasenwechsel im selben Turn den NEUEN
  Stand für die Fußzeile verlangt — nie deren Weglassen.
- `skills/*/SKILL.md` per `sync_skills.py` neu erzeugt.
- Dritte Präzisierung in Folge nach #209 (fehlende ❗Du-Zeile bei 30-write-spec) und #213
  (ℹ️ mit „PO ist dran" verwechselbar, doppelte Marker im Fließtext).

## [3.30.0] - 2026-09-22

### Added

**Secret-Egress-Guard: Redirect-Ziel-Pruefung (#97)**

`secret_egress_guard.py` prueft bisher nur, ob ein bekannter Secret-WERT literal im Tool-Input
steht. Ein Wert, der erst als Prozess-AUSGABE entsteht (z.B. eine fehlschlagende Test-Assertion,
die einen Konfigurationswert druckt) und per Shell-Redirect in eine Datei geschrieben wird, stand
zu keinem Zeitpunkt im Tool-Input — der Guard sah ihn nie. Nach dem Schaerfen des Guards
(2026-07-25) entstanden trotzdem 75 belegte Klartext-Dateien mit gueltigen Zugangsdaten
ausserhalb jedes geschuetzten Sitzungsordners, alle ueber genau diesen Weg.

- Zweiter, unabhaengiger Check, nur fuer das `Bash`-Tool: extrahiert Schreibziele aus `>`, `>>`
  und `tee` im Kommandotext (Tokenisierung nach demselben, bereits gehaerteten `shlex`-Muster wie
  `bash_gate.py::_has_real_redirect()`) und blockt, wenn das Ziel ausserhalb des Projekts UND
  ausserhalb konfigurierter Ausnahme-Pfade liegt (`secret_egress_guard.extra_allowed_write_dirs`,
  neues Config-Feld, Regex-Liste, leer per Default).
- Laeuft NUR, wenn die bestehende Literal-Wert-Pruefung nichts gefunden hat — die bleibt
  unveraendert unbedingt blockierend, ohne Override.
- Der neue Check IST uebersteuerbar (Override-Token) — anders als die Literal-Pruefung, weil er
  eine syntaktische Heuristik mit erwartbaren Fehlalarmen ist, kein bestaetigter Treffer. Eigener
  Kill-Switch `secret_egress_guard.redirect_guard_enabled`, unabhaengig vom Gesamt-Guard.
- Bewusst nicht enthalten: Inhaltspruefung von Prozess-Ausgaben (`PostToolUse` kann nicht
  blockieren), tool-spezifische Ausgabe-Flags (`curl -o`, `scp`, `rsync`, …) — ohne gemessene
  Faelle waere jede Liste geraten; das Gate-Event-Log aus #181 macht das jetzt beobachtbar.

Spec: `docs/specs/feat-97-secret-egress-redirect-guard.md`.
Tests: `tests/test_secret_egress_redirect_guard_97.py`.

## [3.29.1] - 2026-09-22

### Fixed

**'halt' als Stop-Wort löste Fehlalarme aus (#146, Epic #199)**

`STOP_PHRASES` matcht bewusst großzügig überall im Text (Not-Aus soll immer greifen). Im
Deutschen ist „halt" aber ein extrem häufiges Füllwort („das ist halt so") — jede normale
Nachricht damit löste ungewollt einen echten Stop-Lock aus.

- `core/hooks/phase_listener.py::STOP_PHRASES` und `config.yaml::stop_lock.stop_keywords`:
  `"halt"` entfernt. `"stop"`/`"stopp"`/`"anhalten"` bleiben und decken den echten
  Anwendungsfall eindeutig ab.
- Nebenbefund beim Fix: `config.yaml` führte `"anhalten"` bisher gar nicht (unabhängiger Drift
  von `STOP_PHRASES`) — jetzt mit ergänzt, beide Listen wieder deckungsgleich (derselbe
  Fehlerklasse wie #145: die Config-Vorlage gewinnt zur Laufzeit gegen den Code-Default).

Spec: `docs/specs/fast/fix-146-stop-word-halt.md`. Tests: `tests/test_stop_word_halt_146.py`.

## [3.29.0] - 2026-09-22

### Added

**Gate-Event-Log (#181, Epic #199 — erster Posten)**

Blockaden waren bisher nur im Transcript sichtbar. Kein Zähler, kein Weg von einem Fehlalarm
zum Regressionstest. Laut /insights-Report vom 21.09.2026 (241 Sessions, 15.482 Bash-Aufrufe):
„Eigene Guardrails sind die größte Reibungsquelle." Ohne Log war jede Entscheidung über die
übrigen Gate-Vorschläge im Backlog eine Meinung; mit Log ist sie eine Rechnung.

- Neue Funktion `hook_utils.log_gate_event(hook, tool, reason, command_excerpt)`: hängt eine
  JSON-Zeile pro Blockade an `.claude/gate-events.jsonl` an. Nie eine Ausnahme, kein
  Rotations-/Auswertungscode — das Log beobachtet, es entscheidet nichts.
- `hook_utils.block()` ruft sie automatisch auf. Deckt `bash_gate.py`, `edit_gate.py`,
  `post_implementation_gate.py` und `tdd_enforcement.py` ohne jede Änderung an diesen vier
  Dateien ab (Herkunft von `hook`/`tool`/`command_excerpt` über `sys.argv`/`CLAUDE_TOOL_NAME`/
  `CLAUDE_TOOL_INPUT`, wenn nicht explizit übergeben).
- Fünf weitere Hooks blockieren mit rohem `sys.exit(2)` statt über `block()` und wurden einzeln
  um einen Log-Aufruf ergänzt: `claude_md_protection.py`, `secret_egress_guard.py`,
  `secrets_guard.py` (4 Stellen), `session_singleton_guard.py`, `worktree_write_guard.py` — alle
  Stellen in `core/hooks/*.py`, die `sys.exit(2)` aufrufen, sind damit abgedeckt.
- Maskierung: `command_excerpt` läuft durch `mask_and_truncate_excerpt()` — ein gefundenes
  Geheimnis-Schlüsselwort (`API_KEY`, `token`, `password`, `Authorization`, …) verwirft den
  gesamten Rest des Ausschnitts, nicht nur das nächste Wort (sonst bliebe bei
  „Authorization: Bearer sk-…" das eigentliche Token stehen). Bewusst großzügig statt präzise —
  ein zu kurzer Ausschnitt ist ein akzeptabler Verlust, ein geleaktes Geheimnis nicht.
  `secret_egress_guard.py` reicht überhaupt keinen Inhalt weiter: dort ist `tool_input` per
  Definition der ausgeschriebene Geheimnis-Wert, den der Guard gerade verhindert.

**Bewusst nicht enthalten:** `/91-gate-audit` (Clustering/Auswertung) — zurückgestellt, bis
Daten vorliegen und sich zeigt, was gebraucht wird. Kein Weg vom Log zurück in ein Gate.

**Verteilung:** wirkt in Konsumenten-Projekten erst nach dem Plugin-Update.

## [3.28.4] - 2026-09-22

### Fixed

**`config.yaml` fuehrte die geharteten Secrets-Muster aus #75 nie nach (#145)**

`secrets_guard.py` blockierte den Lesezugriff auf `tests/test_phase_listener_keyword_guard.py`
vollstaendig — eine normale pytest-Datei ohne jedes Geheimnis, mit „immer geschuetzt", kein
Override moeglich. Der Verdacht im Issue („keyword" matcht „key") war eine Ebene zu flach:
`core/hooks/hook_utils.py::SECRETS_SENSITIVE_PATTERNS` traegt seit #75 die geharteten,
verankerten Formen (`private[_.]key`, `[_.]secret\.`) — die matchen „keyword" nicht.

Der wahre Fehler lag in `config.yaml`. `secrets_guard.py::_get_config()` nutzt den Code-Default
nur, wenn die Projekt-Config das Feld nicht setzt — `config.yaml` setzte es, mit den ALTEN,
unverankerten Mustern `_key`/`_secret`, die #75 im Code laengst ersetzt hat. Die Config gewann
gegen den Code-Default und machte die #75-Haertung dadurch wirkungslos.

Groesserer Radius als der einzelne Vorfall: `config.yaml` ist nicht nur die Config dieses Repos,
sondern auch die Vorlage, die `setup.py::generate_config_yaml()` in JEDES Konsumenten-Projekt
kopiert (Copy- und Plugin-Modus). Jedes neu installierte Projekt hat die ungehaerteten Muster
geerbt.

- `config.yaml::secrets_guard.sensitive_patterns`/`always_blocked` auf dieselben Muster wie
  `hook_utils.SECRETS_SENSITIVE_PATTERNS`/`SECRETS_ALWAYS_BLOCKED` gebracht.
- Damit beide Quellen nicht wieder auseinanderlaufen, prueft
  `tests/test_config_yaml_secrets_pattern_drift_145.py` direkt, dass die YAML-Werte mit den
  Code-Defaults uebereinstimmen — derselbe Drift, den ein Kommentar in `hook_utils.py` bereits
  einmal dokumentiert (zwischen `bash_gate.py` und `secrets_guard.py`, ebenfalls #75), diesmal
  zwischen Code-Default und ausgelieferter Vorlage.

**Verteilung:** wirkt in neu installierten Konsumenten-Projekten sofort; bestehende Projekte
erst nach `setup.py --update --force` (die generierte `config.yaml` wird sonst nicht
ueberschrieben) oder manueller Anpassung.

## [3.28.3] - 2026-09-22

### Fixed

**`.environment(...)` in SwiftUI-Dateien loeste den .env-Schutz aus (#137)**

`SECRETS_SENSITIVE_PATTERNS` fuehrte das unverankerte Muster `\.env`. Es trifft
jedes Token, das mit `.env` beginnt, also auch die SwiftUI-Modifier
`.environment(...)` und `.environmentObject(...)`, die in praktisch jeder
SwiftUI-Datei stehen. Ein `grep` oder `sed` auf einen dieser Modifier in einer
Swift-Datei wurde deshalb als Ausgabe einer .env-Datei geblockt, und der Hinweis
„touch .claude/staging" verleitete dazu, den Schutz gleich ganz abzuschalten.

Das Muster ist jetzt `\.env(rc)?\b`: Wortgrenze nach `env`. `.env`, `.env.local`,
`.env.production`, `.envrc` und `config/.env` bleiben geschuetzt (Gegenproben in
`tests/test_swiftui_environment_not_dotenv.py`, beide Guards); `.environment` hat
zwischen `v` und `i` keine Wortgrenze und faellt heraus. Die README-Vorlage fuer
`secrets_guard.sensitive_patterns` zeigt das neue Muster.

## [3.28.2] - 2026-09-22

### Fixed

**ℹ️-Formulierung präzisiert — nie mit „PO ist dran" verwechselbar (#213)**

Zwei Live-Beispiele zeigten, dass die #174-Kennzeichnung noch missverständlich war:
1. Eine Fußzeile lautete „ℹ️ Nichts zu tun: Claude wartet auf deinen nächsten Befehl" — das
   ist aber der klassische `❗ Du`-Fall, kein „nichts zu tun".
2. Eine Nachricht enthielt beide Marker gleichzeitig: eine `ℹ️`-Zeile mitten im Fließtext und
   eine widersprüchliche `❗`-Fußzeile („bis dahin ist nichts von dir nötig").

Die ursprüngliche #174-Spec meinte mit `ℹ️` explizit „wartet auf einen **Hintergrund-Agenten**"
— die ausgelieferte Formulierung sagte nur vage „wartet auf …".

- `core/hooks/workflow.py::status_note` und `scripts/sync_skills.py::marker_block`:
  präzisiert, dass „wartet auf den nächsten Befehl des PO" IMMER `❗ Du` ist, und dass die
  Kennzeichnung ausschließlich einmal als terminale Fußzeile steht — nie als Vokabular im
  Fließtext davor.
- `skills/*/SKILL.md` per `sync_skills.py` neu erzeugt.

## [3.28.1] - 2026-09-22

### Fixed

**PO-Briefing-Freigabe zeigt jetzt die ❗Du-Markierung (#209)**

`30-write-spec` hat eine eigene, feste Freigabe-Vorlage und ist deshalb bewusst vom
generischen Phasen-Marker aus #174 ausgenommen (`MARKER_EXEMPT`). Diese eigene Vorlage
wurde beim #174-Fix aber nie nachgezogen — ausgerechnet an der Stelle, die *immer* eine
PO-Entscheidung verlangt, fehlte die `❗ Du: …`-Zeile. Live beobachtet: eine
PO-Briefing-Freigabe endete nur mit der `⚙`-Marker-Zeile und einer nicht standardkonformen
„Schreibe approved …"-Zeile.

- `core/commands/30-write-spec.md`: neue Zeile `❗ Du: \`approved\` — Freigabe der Spec,
  danach beginnt die Umsetzung` direkt vor der `⚙`-Marker-Zeile.
- `skills/30-write-spec/SKILL.md` per `sync_skills.py` neu erzeugt.

**Ursache der Release-Blockade behoben (#204)**

`release_check.py` behandelte jede `## [Unreleased]`-Überschrift als Blockade — auch eine
leere. Nach jedem Release trägt die Keep-a-Changelog-Konvention aber genau so einen leeren
Platzhalter für die nächste Arbeit ein; das hat 3.27.1 und 3.27.2 still nie ausgeliefert
(PR #203 war die Sofortmaßnahme für den Einzelfall).

- `latest_changelog_version` überspringt jetzt einen **leeren** `Unreleased`-Abschnitt und
  liest den darunterliegenden Versions-Eintrag. Ein **gefüllter** Abschnitt blockiert
  weiterhin — das ist Absicht, kein Bug.
- Neuer CI-Job `release-readiness` (`.github/workflows/ci.yml`, `pull_request`-Trigger):
  läuft nur, wenn ein PR die Version in `plugin.json` gegenüber dem Ziel-Branch ändert, und
  prüft dann Version/README/Tag/Skills-Konsistenz — der Fehlschlag wird vor dem Merge rot
  sichtbar statt danach unbemerkt in den Actions. Gewöhnliche PRs ohne Versions-Bump bleiben
  unberührt. Neuer Modus `release_check.py --pr-gate --base <ref>`.

## [3.28.0] - 2026-09-21

### Fixed

**Hausputz: sechs bestätigte Kleinfehler (Epic #198)**

Sechs Befunde ohne offene Designfrage, gebündelt abgeräumt. Gemeinsames Merkmal: jeder machte
etwas Grundlegendes unzuverlässig, und jeder war für sich zu klein, um je vorgezogen zu werden.

- **Nacktes `pytest` bricht nicht mehr ab (#154, Teil 1 von #70).**
  `modules/ios-swiftui/hooks/test_lock_guard.py` rief seinen Modul-Guard beim *Import* auf
  (`sys.exit(0)` auf Modulebene). Der pytest-Collector fängt `SystemExit` nicht ab, die Datei heißt
  `test_*` und wurde eingesammelt — `python3 -m pytest` ohne Zusatzpfad endete mit INTERNALERROR,
  bevor ein einziger Test lief. Ein abbrechender Sammellauf verdeckt echte Fehlschläge. Der Guard
  liegt jetzt als `module_active()` in `main()`; der Import ist nebenwirkungsfrei, die Hook-Wirkung
  unverändert.
- **README-Version driftet nicht mehr (#195).** `README.md` nannte über Monate `3.9.0`, ausgeliefert
  wurde `3.27.2` — weil `scripts/release_check.py` `plugin.json` gegen `CHANGELOG.md` abglich und
  das README ausließ. Neu: `readme_version()` + `check_readme_version()`, als eigene Zeile in der
  Prüfliste. Ein Release aus einem Stand mit abweichender README-Version ist ab jetzt nicht mehr
  möglich.
- **`.worktrees/` ist ignoriert (#70).** `git worktree add .worktrees/<name>` hinterließ einen
  untracked Eintrag — im Repo, dessen eigener Release-Wächter einen sauberen Arbeitsbaum verlangt.
- **`setup.py --update` erhält den Plugin-Modus (#159).** `update_project` schrieb
  `framework_version.json` blind neu und verlor dabei `plugin_mode`, `version_source` und `note`;
  zugleich bekam `framework_version` wieder eine Zahl gestempelt, die im Plugin-Modus nicht stimmen
  kann. Ein einziges `--update` machte damit den Fix aus 3.26.0 rückgängig, ohne Meldung. Der
  bestehende Zustand wird jetzt gelesen und im Plugin-Modus erhalten; eine unlesbare Datei wird neu
  aufgebaut, aber mit Warnung statt stillschweigend. Copy-Modus unverändert.
- **Laufzeit-Zustand landet nicht mehr im Konsumenten-Repo (#78).** `workflow.py start` legt
  `.claude/active_workflow` an — reiner Werkzeug-Zustand, der genau während eines Workflows
  existiert, also genau dann, wenn committet wird. Neu: `GITIGNORE_RUNTIME_ENTRIES` +
  `ensure_gitignore_entries()`, aufgerufen von beiden Installationswegen und von `--update`.
  Vorhandener `.gitignore`-Inhalt bleibt unangetastet, der Aufruf ist idempotent.
- **Alias-Inhalt hat genau eine Quelle (#150).** `setup.py::generate_command_aliases` trug die
  Logik aus `core/hooks/alias_sync.py` ein zweites Mal (eigener `ALIAS_MARKER`, eigene
  Fallunterscheidung über `disable-model-invocation`). Dieselbe Logik nutzt das SessionStart-Banner,
  um veraltete Kopien zu erkennen — driftet eine Seite, meldet der Banner falsch. `setup.py`
  importiert jetzt aus `alias_sync`. Zweiter Teil desselben Issues: Der Kopiermodus ersetzt
  `{{OPENSPEC_VERSION}}` beim Kopieren (`copy_command_text`), statt die rohe Platzhalter-Zeile ins
  Zielprojekt zu schreiben; `should_update_command` vergleicht gegen den ersetzten Text, damit das
  Update nicht jeden betroffenen Befehl dauerhaft als „geändert" meldet.

**Verteilung:** wirkt in Konsumenten-Projekten erst nach dem Plugin-Update.

**Offen aus #150:** Der Kopiermodus registriert weiterhin keine SessionStart-Hooks
(`generate_settings_json`). Eigener Befund, eigener Zuschnitt — bleibt im Issue.

### Hinweis zur Veröffentlichung

3.27.1 und 3.27.2 liegen seit dem 21.09.2026 auf `main`, haben aber **nie einen Tag bekommen**:
`release.yml` bricht an `release_check.py` ab, sobald ein `## [Unreleased]`-Abschnitt über dem
Versionseintrag steht — auch ein leerer. Der letzte veröffentlichte Tag war
`agent-os-openspec--v3.27.0`. Der leere Abschnitt ist hier deshalb entfernt; 3.28.0 liefert den
Inhalt beider übersprungener Versionen mit aus. Die Ursache — ein stiller Fehlschlag der
Release-Automatik, den niemand bemerkt — ist als Issue #204 erfasst.

### Fixed

**Sicherer Refresh statt Sackgasse für veraltete Befehls-Kopien (#205)**

Der Banner empfahl bei veralteten globalen Alias-Kopien (`~/.claude/commands/`) den
Pro-Projekt-Lauf `setup.py <projekt> --command-aliases`. Der reparierte nichts: der
User-Scope gewinnt gegen den Projekt-Scope (#87), die alte globale Kopie blieb aktiv.
Der globale Lauf selbst (`setup.py ~ --command-aliases`) legt dagegen für jeden Skill
eine Datei an und überschattet damit projekteigene Befehle — real passiert mit
`gregor_zwanzig/.claude/commands/70-deploy.md` am 2026-09-21.

- Neues Flag `setup.py <scope> --refresh-aliases`: erneuert nur vorhandene, veraltete,
  markierte Kopien und legt **nie** eine neue Datei an — kann daher nichts überschatten,
  sicher auch für `~`.
- `session_banner.py` nennt für beide Scopes jetzt diesen Befehl statt des
  Pro-Projekt-Umwegs.

## [3.27.2] - 2026-09-21

### Changed

**Fußzeile sagt, wer am Zug ist (#174)**

Jede Phasen-Nachricht endete mit „… Nächster Pflicht-Schritt: /befehl“. Der PO las das als
Aufforderung — auch wenn Claude gerade selbst arbeitete oder auf einen Agenten wartete.

- Neues Ende jeder Phasen-Nachricht: erste Zeile entweder `❗ Du: /befehl #N — warum`
  (der PO muss tippen oder entscheiden; `‼️` bei Dringendem) oder
  `ℹ️ Nichts zu tun: Claude arbeitet / wartet auf … — danach: /befehl #N`; darunter
  `ℹ️ Status: Workflow … · Phase x von 8` und die unveränderte ⚙-Zeile.
- Quelle: `scripts/sync_skills.py` (`marker_block`, alle Skills neu erzeugt) und
  `core/hooks/workflow.py` (`status_note`, gilt auch für frei formulierte Nachrichten).
- **Unverändert:** Der nächste Schritt wird weiter in jeder Nachricht genannt; Phase < 8 heißt
  nie „optional“ oder „fertig“.
- Ein erzwingender Stop-Hook (#177) wird bewusst nicht gebaut, bis sich zeigt, dass die Zeile
  in der Praxis fehlt.
- **Verteilung:** wirkt in Konsumenten-Projekten erst nach dem Plugin-Update.

## [3.27.1] - 2026-09-21

### Fixed

**Beilaeufiges Freigabe-Wort setzt keine Freigabe mehr (#170)**

Die Nachricht „1. die mischung aus go, approved und der eingabe von slash-commands ist
unglücklich." setzte `green_approved` und entsperrte das Post-Implementation-Gate — der PO
wollte nichts freigeben. `_matches(..., leading_only=True)` prüfte nur die *Position* des
Stichworts, nicht den *Satzbau*.

- `phase_listener.py`: Für approval/GREEN/override muss die Nachricht selbst eine Freigabe
  SEIN — Klammer-Einschübe zählen nicht, kein Fragezeichen, keine Negation/Einschränkung
  (nicht, kein, aber, warte …), höchstens ein Füllwort (ja, ok, danke …) vor der Phrase,
  Phrase führt die erste Zeile (längste Phrase gewinnt), Kopfsatz danach höchstens 2
  Zusatzwörter — bei **override 0**, weil ein Token eine Stunde lang alle Gates entsperrt.
- **Sichtbarkeit:** Wirkende Freigaben und neu angelegte Override-Token nennen den Auslöser
  (`GREEN approved (durch: '…')`). Ein erkanntes, aber verworfenes Stichwort erzeugt einen
  Hinweis statt stillem Verwerfen (#90) — nur in der Phase, in der die Freigabe gewirkt hätte,
  und nicht, wenn dieselbe Nachricht über das andere Gate regulär gewirkt hat.
- **Unverändert:** Stop-/Continue-Phrasen (Not-Aus greift weiterhin mitten im Satz) und
  `NOTIFICATION_MARKERS` (#46/#141).
- **Verteilung:** wirkt in Konsumenten-Projekten erst nach dem Plugin-Update.

## [3.27.0] - 2026-09-21

### Added

**Haupt-Ordner nach Workflow-Abschluss nachziehen (#169)**

Ein Workflow endet im Worktree, der Haupt-Ordner des Projekts blieb auf altem Stand (Xcode & Co.
öffnen den Haupt-Ordner). Im Haupt-Ordner sperrte der Guard `Bash`, in einer Worktree-Session
verweigert Claude Code selbst Git-Aufrufe auf den Haupt-Ordner — ein Weg dafür fehlte.

- `session_singleton_guard.py sync-main`: Preflight (kein Worktree, Repo-Wurzel, Upstream, keine
  Änderungen an versionierten Dateien), dann `git fetch` + `git merge --ff-only`. Jeder Abbruch
  lässt den Ordner unverändert und nennt den Grund.
- `_do_guard`: im Haupt-Ordner wird genau dieser eine Bash-Aufruf durchgelassen (keine
  Shell-Metazeichen, exakt drei Tokens, Skriptpfad = laufender Guard oder Projekt-Shim). Bewusst
  keine freie `git pull --ff-only`-Ausnahme: Flags wie `-c`/`--upload-pack` führen Code aus, und
  `pull` erkennt einen schmutzigen Ordner nicht.
- `/70-deploy`: Abschlussschritt „Haupt-Ordner nachziehen".
- **Grenze:** aus einer Worktree-Session heraus bleibt das Nachziehen unmöglich (Claude-Code-Sperre,
  nicht änderbar). Der Weg ist eine neue Session im Haupt-Ordner.

## [3.26.7] - 2026-09-21

### Documentation

**Hook-Pfad-Konvention dokumentiert (#165)**

- `CLAUDE.md` → „Hook-Entwicklung": Hook-Kommandos laufen im aktuellen
  Arbeitsverzeichnis der Sitzung, nicht im Projekt-Root. Cwd-relative Pfade
  sind damit verboten; im Plugin gilt `${CLAUDE_PLUGIN_ROOT}`, in
  Projekt-`settings.json` `python3 "${CLAUDE_PROJECT_DIR}/.claude/hooks/x.py"`
  — mit Anfuehrungszeichen, weil Projektordner Leerzeichen enthalten duerfen.
  Die Regel stand bisher nirgends; der Fehler aus #165 konnte deshalb jahrelang
  unbemerkt weitergegeben werden.
- `README.md`: Der Abschnitt zu `migrate_to_plugin.py` nennt jetzt auch, dass
  projekteigene Hook-Kommandos erhalten und neu verankert werden, und empfiehlt
  den Trockenlauf vor `--apply`.

## [3.26.6] - 2026-09-21

### Fixed

**Reparatur zerlegte ungequotete absolute Pfade mit Leerzeichen (#165, Adversary-Befund F001)**

Vom Adversary-Agenten in der Gegenpruefung zu 3.26.3 gefunden und unabhaengig
nachgestellt. `_anchor_command()` ersetzte bei einem ungequoteten absoluten Pfad
mit Leerzeichen nur das Stueck hinter der letzten Luecke:

```
vorher : python3 /Users/hem/Developer/Meditationstimer iOS/.claude/hooks/foo.py
nachher: python3 /Users/hem/Developer/Meditationstimer "${CLAUDE_PROJECT_DIR}/.claude/hooks/foo.py"
```

Das Kommando zerfaellt damit in drei Tokens: Python wird der Ordner *vor* der
Luecke als Skript uebergeben, der richtige Pfad nur noch als Argument. Der Hook
lief danach genauso wenig wie vorher — und das Werkzeug meldete Erfolg. Genau
diese Form hat die alte `setup.py` jahrelang erzeugt (`f"python3 {h}"` mit
absolutem, ungequotetem `h`), und `Meditationstimer iOS` ist der Beispielordner
der Spec selbst.

Die erste Behebung tauschte den Befund gegen einen groesseren ein (F004,
CRITICAL, in Adversary-Runde 2 gefunden): Ein Zweig, der beim ersten Token mit
Pfad-Sigel begann, verschluckte den Interpreter, sobald dieser selbst absolut
geschrieben war — `/usr/bin/python3 /pfad/.claude/hooks/x.py` wurde zu
`"${CLAUDE_PROJECT_DIR}/.claude/hooks/x.py"`, ohne Interpreter. Dafuer brauchte
es nicht einmal ein Leerzeichen. Der Weg von links ist grundsaetzlich falsch.

- `_anchor_command()` bestimmt den Pfad jetzt **von rechts**: Anker ist die
  Hook-Datei, von dort wird tokenweise nach links gesucht und beim ersten Token
  mit Pfad-Sigel gestoppt. Ein Interpreter-Basisname (`python3`, `sh`, `env`, …)
  beendet die Suche ohne Erweiterung. Das Ende ist immer das Ende der Hook-Datei
  — bis zum naechsten Leerzeichen zu laufen verschluckte in der ungequoteten
  v2-Wrapper-Form das angehaengte `;` (bei der eigenen Randfallpruefung nach dem
  Umbau gefunden).
- `_patch_settings()` entfernt Eintraege, deren letzter Hook entfernt wurde
  (F002) — aber nur die, die DIESER Lauf geleert hat, und meldet das auch im
  Trockenlauf (F005): Vorschau und Anwendung liefern dieselbe Aenderungsliste.
  Schon vorher leere Eintraege bleiben unangetastet.
- Nicht behoben, bewusst: F003 (LOW) — ein `.claude/hooks/*.py` in einem
  angehaengten Shell-Kommentar wird mit umgeschrieben. Begruendung in der Spec
  unter „Out of Scope"; die Umschreibung bleibt dabei funktional korrekt.
Adversary-Runde 3 fand den naechsten Riss derselben Wurzel (F006, CRITICAL):
Die Interpreter-Erkennung lief auf JEDES Token der Linkssuche. Ein Ordner, der
`env`, `node` oder `python3` heisst, beendete die Suche mitten im Pfad:

```
vorher : python3 /Users/hem/env foo/.claude/hooks/x.py
nachher: python3 /Users/hem/env "${CLAUDE_PROJECT_DIR}/.claude/hooks/x.py"
```

- Die Interpreter-Liste greift jetzt **nur am Kopf des Aufrufs** — dem ersten
  Token nach Env-Zuweisungen. Dort entscheidet sie zwischen
  `/usr/bin/python3 My Projekt/…` (Aufrufer plus Pfad) und
  `/Users/hem/My Projekt/…` (nur Pfad, direkt ausgefuehrt); mitten im Pfad hat
  sie nichts zu suchen.
- Kommandos mit unpaarigen Anfuehrungszeichen bleiben unveraendert (F007).
  Bisher blieb das fuehrende Quote stehen, die Ersetzung brachte ihr eigenes
  mit, und das Ergebnis war nicht mehr zerlegbar.
- Regressionstests: 17 weitere in `tests/test_hook_paths_project_dir_165.py`
  (jetzt 31), darunter `shlex`-Rundlaeufe, die beweisen, dass weder ein
  Pfad-Rest als eigenes Token stehenbleibt noch Interpreter, Wrapper-Argument
  oder Trennzeichen verloren gehen. RED vor den Fixes: 4 + 4 + 1 + 5 rot.
- Gegen die drei bereits reparierten Bestandsprojekte ist der Lauf idempotent:
  Trockenlauf meldet dort nichts zu tun.

Adversary-Runde 4 (F008 HIGH, F009 MEDIUM):

- `_head_start()` trennte an Leerzeichen, der uebrige Code auch an
  Tabulatoren. Bei `WF=1<TAB>python3 …` liefen beide Zaehlungen auseinander,
  der Kopf wurde nie erkannt, und die Linkssuche loeschte Env-Praefix und
  Interpreter gleich mit. Jetzt eine Tokenisierung fuer das ganze Modul.
- Die Linkssuche stoppt an Shell-Operatoren (`;`, `&&`, `|`, Klammern),
  Schaltern und einem Interpreter mitten im Kommando. Ohne diese Grenze lief
  sie bis zum naechsten Pfad-Sigel durch und verschluckte fremde
  Kommandoteile.

Umfang: Die Aenderung ist ueber vier Gegenpruefungs-Runden von ~30 auf ~300
Zeilen gewachsen, jede Runde an derselben Wurzel — wo ein Dateipfad in einer
Kommandozeile endet, ist ohne Shell-Grammatik nicht entscheidbar, sobald er
Leerzeichen enthaelt und ungequotet ist. Die Grenze fuer diesen Vorgang wurde
nach Ruecksprache mit dem PO auf 320 Zeilen angehoben. Die verbleibenden
Grenzen des Verfahrens stehen in der Spec unter „Out of Scope".

## [3.26.5] - 2026-09-21

### Fixed

**Session-Banner empfahl einen Reparatur-Befehl, der den Zustand verschlechtern konnte (#163)**

`session_banner.py` meldete Alias-Kopien als „veraltet" und druckte dazu einen `setup.py`-Befehl.
Zwei Fehler: `find_stale_aliases()` verglich nur Inhalte auf Gleichheit und kannte keine Versionen —
eine Kopie mit *neuerem* Marker als die Session galt ebenfalls als veraltet, der Befehl hätte sie
herabgestuft. Und der Befehl zeigte auf `CLAUDE_PLUGIN_ROOT` (die beim Session-Start eingefrorene
Fassung) und für den Scope `~` auf den globalen Lauf, vor dem `setup.py` selbst warnt (#87). Real
am 2026-09-21: der Lauf legte ein globales `70-deploy.md` an, das `gregor_zwanzig/.claude/commands/
70-deploy.md` überschattete.

- `alias_sync.alias_version()` liest die Version aus der `⚙`-Zeile einer Kopie (letzter Treffer),
  `version_tuple()` vergleicht numerisch (`3.9.0` < `3.25.0`), `is_newer_than()` ist nur bei
  beidseitig lesbarer Version wahr. `find_stale_aliases(..., loaded_version=None)` nimmt beweisbar
  neuere Kopien aus; ohne den Parameter bleibt das Verhalten für andere Aufrufer unverändert.
- Ohne lesbare Version (reine Redirects, `30-write-spec`) wird weiter gemeldet — unterdrückt wird
  nur bei Beweis.
- `session_banner.installed_plugin()` löst die INSTALLIERTE Fassung aus
  `~/.claude/plugins/installed_plugins.json` auf (Version aus deren `plugin.json`). Ist sie nicht
  auffindbar oder fehlt dort `setup.py`, nennt der Banner gar keinen Pfad — nie den Session-Root.
- Scope `~`: kein Befehl, sondern der Verweis auf den Pro-Projekt-Lauf.
- Zwei bestehende Tests kodierten das Fehlverhalten (Session-Root-Pfad, `setup.py ~`) und wurden
  umgeschrieben; sechs neue Tests decken die Fälle aus dem Issue ab.

Offen, bewusst nicht Teil dieses Fixes: Eine veraltete globale Kopie überschattet projekteigene
Befehle (#87) und wird vom Pro-Projekt-Lauf nicht repariert — die ehrliche Abhilfe wäre Löschen.

## [3.26.4] - 2026-09-21

### Fixed

**Plugin-Shim ueberlebte keinen Geschwister-Import (#165, Folgefund)**

Beim Nachziehen der Bestandsprojekte gemessen: Nach `migrate_to_plugin.py --apply`
starben in `gregor-zwanzig` drei projekteigene Hooks mit
`ModuleNotFoundError: No module named 'hook_utils'` — vor der Migration liefen
sie mit Exit 0.

Der Shim ersetzt die lokale `config_loader.py` und laedt die Fassung des Plugins
per `spec_from_file_location`. Die des Plugins beginnt mit
`from hook_utils import find_main_repo_from_worktree`, einem Geschwister-Modul im
selben Ordner. Bei diesem Ladeweg steht dieser Ordner nicht im Suchpfad — der
Import scheitert, der Hook stirbt beim Start. Betroffen war jedes Projekt, dessen
eigene Hooks `config_loader` importieren.

- `SHIM_TEMPLATE` legt den Hook-Ordner des Plugins in `sys.path`, bevor das Modul
  ausgefuehrt wird.
- `_find_shim_candidates()` erneuert jetzt auch **veraltete** Shims: Bisher galt
  allein der Marker in Zeile 1 als „schon migriert", und der ist in alter wie
  neuer Fassung derselbe — eine fehlerhafte Fassung waere in jedem bereits
  migrierten Projekt liegengeblieben. Verglichen wird nun der Inhalt.
- Regressionstests: `tests/test_plugin_shim_sibling_import_165.py` (5 Tests,
  hermetisch gegen eine Fake-Plugin-Installation).

## [3.26.3] - 2026-09-21

### Fixed

**Hook-Kommandos mit cwd-relativem Pfad brechen jede Nachricht ab (#165)**

Gemeldet aus `Meditationstimer`: Jede Nutzer-Nachricht brach ab mit

```
UserPromptSubmit operation blocked by hook: [python3 .claude/hooks/phase_listener.py]:
can't open file '.../Meditationstimer iOS/Media/.claude/hooks/phase_listener.py':
[Errno 2] No such file or directory
```

Es hat nichts blockiert — Python fand die Datei nicht. Hook-Kommandos laufen im
**aktuellen Arbeitsverzeichnis** der Sitzung, nicht im Projekt-Root
(https://code.claude.com/docs/en/hooks). Stand die Sitzung in einem Unterordner
(hier: `Meditationstimer iOS/Media`), zeigte der relative Pfad ins Leere.
Vorgesehen ist dafuer `${CLAUDE_PROJECT_DIR}`.

Nachgestellt mit identischer Fehlermeldung:
`cd "<projekt>/Meditationstimer iOS/Media" && python3 .claude/hooks/phase_listener.py`.

Betroffen waren drei Bestandsprojekte (`Meditationstimer`, `my-daily-sprints`,
`gregor-zwanzig`) aus einer aelteren `setup.py`-Fassung, die den uebergebenen
Projektpfad nicht aufloeste.

- `setup.py` → `collect_hooks()` erzeugt Hook-Kommandos jetzt als
  `python3 "${CLAUDE_PROJECT_DIR}/.claude/hooks/<x>.py"` statt mit
  eingebackenem absolutem Pfad. Der backte den Projektort fest ein (bricht beim
  Verschieben/Umbenennen) und stand ohne Anfuehrungszeichen da — Ordner mit
  Leerzeichen wie `Meditationstimer iOS` brachen daran ebenfalls.
- `migrate_to_plugin.py` → neues `_anchor_command()` schreibt **verbleibende,
  projekteigene** Hook-Kommandos auf die Platzhalter-Form um, statt sie mit
  kaputtem Pfad stehen zu lassen. Bisher entfernte das Werkzeug nur die
  Plugin-Hooks; ein projekteigener Hook wie `session_start.py` blieb relativ,
  der Abbruch waere also nach der Migration wiedergekommen. Praefixe
  (Env-Zuweisungen), Zusatzargumente und Shell-Huellen bleiben erhalten,
  absolute Pfade werden mitverankert, der Umbau ist idempotent.
- `migrate_to_plugin.py` nimmt jetzt auch `settings.local.json` mit, sofern dort
  Hooks registriert sind. Der `permissions`-Abschnitt bleibt unberuehrt.
- `PROJECT_DIR_PLACEHOLDER` in `setup.py` als einzige Quelle der Schreibweise.
- Regressionstests: `tests/test_hook_paths_project_dir_165.py` (14 Tests, ein
  Test je Punkt der Spec plus der gemeldete Fall).

## [3.26.2] - 2026-09-21

### Fixed

**`migrate_to_plugin.py --apply` löschte projekteigene Befehle (#160)**

`_find_removable_command_files` hielt jede `.claude/commands/<name>.md` für eine „legacy
duplicate", sobald ein Plugin-Skill gleichen Namens existierte. Einzige Schutzvorrichtung war der
`openspec-alias:`-Marker, den nur generierte Kurz-Aliase tragen. Der Docstring versprach
ausdrücklich *„never touch project-specific custom commands"* — der Code hielt das nicht.

Gemessen gegen gregor_zwanzig: Das Werkzeug meldete `.claude/commands/70-deploy.md` als
entfernbar. Das ist die vollständige Produktions-Deploy-Prozedur des Projekts, die in ihrer
zweiten Zeile selbst sagt, dass sie das generische Template ersetzt. `70-deploy` ist laut CLAUDE.md
ausdrücklich ein projektspezifisches Template, das angepasst werden **muss** — die angepasste
Fassung ist also der vorgesehene Normalzustand und war genau das Löschziel.

- `migrate_to_plugin._classify_command_files()` trennt nachweisliche Kopien von abweichenden
  Dateien. Entfernt wird nur noch, was nach `_normalize_command_text()` (ohne Alias-Kommentar,
  ohne Versions-Marker, ohne Leerraum-Rauschen) inhaltsgleich zum ausgelieferten Skill ist.
- Abweichende Dateien bleiben stehen und werden im Bericht mit Grund genannt, statt
  stillschweigend zu verschwinden.
- `_find_removable_command_files()` bleibt als Name erhalten und liefert die erste Liste.
- `tests/test_migrate_custom_commands_160.py`: 10 neue Tests.
- `tests/test_migrate_command_cleanup.py`: zwei Bestandstests benutzten den Platzhalter `"legacy"`
  als Dateiinhalt und prüften damit die alte Regel „Name genügt". Ihre Aussage bleibt unverändert,
  die Fixtures benutzen jetzt echten Skill-Inhalt.

**Kein Ähnlichkeitsmaß — bewusst.** An echten Daten gemessen (Plugin 3.26.1) streuen Alt-Kopien
(`/var/www/henemm`, Framework 3.3.0) zwischen 0.221 und 0.640 Ähnlichkeit, eine echte Anpassung
(gregor `70-deploy`) lag bei 0.028. Eine Schwelle dazwischen wäre aus zwei Stichproben geraten.
Für eine **löschende** Operation sind die Fehlerkosten asymmetrisch: eine übersehene Doppelung
kostet einen Eintrag in der Befehlsliste, eine fälschlich gelöschte Datei eine Produktionsprozedur
— und der Verlust fällt erst beim nächsten Deploy auf.

**Folge:** Das Werkzeug räumt weniger auf. Alte, abweichende Kopien bleiben liegen und werden
berichtet. Beabsichtigt: es hört auf, an Stelle des Menschen zu entscheiden, und verliert dafür
die Fähigkeit, unbemerkt Schaden anzurichten.

## [3.26.1] - 2026-09-20

### Fixed

**LoC-Gate nennt jetzt die Quelle seiner Grenzen (#153)**

Das Gate misst im Worktree (#96), liest `scope_guard` aber über
`config_loader.find_project_root()` aus dem Hauptrepo. Neue `loc_exclude_patterns`, die man im
Worktree einträgt, greifen deshalb erst nach dem Merge. Gemeldet aus einer Sitzung: Das Gate
blockte mit `Produktiv 1015/250`, obwohl 890 Zeilen abgeholte Messdaten waren und die passenden
Patterns im Worktree bereits standen. Die Meldung nannte die Quelle nicht — der wirkungslose
Eintrag sah aus wie ein Tippfehler in der eigenen Config.

- `core/hooks/config_loader.py`: neues `config_source_note()` nennt die tatsächlich benutzte
  Config-Datei und warnt ausdrücklich, wenn die Fassung im Arbeitsbaum davon abweicht und deshalb
  nicht wirkt. Byte-gleiche Fassungen erzeugen keinen Hinweis. Wirft nie.
- `core/hooks/config_loader.py`: neues ungecachtes `_find_config_file(root)`; `load_config()` nutzt
  es statt der eigenen Suchschleife (Verhalten unverändert). Nötig, weil `load_config()` mit
  `lru_cache(maxsize=1)` keinen zweiten Baum beantworten kann.
- `core/hooks/edit_gate.py`: `_check_loc_delta` hängt die Notiz an die Sperrmeldung.
- `tests/test_loc_gate_config_source_153.py`: 6 Tests, echtes `git worktree add`, `edit_gate.py`
  als Subprozess.

**Bewusst NICHT geändert — die Config bleibt am Hauptrepo.** Die naheliegende Lesart von #153 wäre,
die Config worktree-first zu lesen. `edit_gate` erlaubt in phase6 aber das Editieren von
`openspec.yaml`: eine Sitzung könnte dann ihr eigenes `max_loc_delta` im eigenen Branch anheben und
weiterarbeiten — ohne Merge, ohne Review. Das ist genau das Muster, das die Sperrmeldung des Gates
selbst verbietet. Auch die scheinbar saubere Trennung „Messparameter aus dem Worktree, Grenzen aus
dem Hauptrepo" hält nicht: `loc_exclude_patterns` schwächt das Gate ebenso, denn was ausgeschlossen
wird, zählt nicht. Ein Regressionstest (AC-6) hält die Eigenschaft fest, damit sie nicht später
versehentlich aufgegeben wird. Begründung als ADR in der Spec.

## [3.26.0] - 2026-09-20

### Fixed

**`framework_version.json` behauptete im Plugin-Modus eine Version, die sie nicht kennen kann**

In gregor_zwanzig stand die Datei auf `3.4.13`, während das Plugin 3.25.1 auslieferte — 21
Minor-Versionen Abstand. Kein Übertragungsfehler, sondern Bauart: `setup.py::install_plugin_mode`
stempelt die Version des `setup.py`, das zufällig gerade lief; danach laufen alle Aktualisierungen
über `claude plugin update`, und das rührt die Datei nie an. Die Zahl ist ab der ersten
Aktualisierung falsch, in **jedem** Plugin-Modus-Projekt. Die README empfahl ausdrücklich, sie zu
lesen. Gleiche Fehlerklasse wie #155: eine Auskunft, die wie eine Messung aussieht und keine ist.

- `setup.py`: `install_plugin_mode` schreibt `"framework_version": null` plus
  `"version_source": "plugin"` und einen `note`-Hinweis auf die wirkliche Quelle
  (`claude plugin list` bzw. den Phasen-Marker aus 3.24.0). Neue Konstanten
  `PLUGIN_MODE_VERSION_SOURCE` / `PLUGIN_MODE_VERSION_NOTE` als einzige Quelle für Format und
  Wortlaut.
- `migrate_to_plugin.py`: entfernt beim Umstellen eine vorhandene Copy-Mode-Zahl — auch dann, wenn
  `plugin_mode` bereits gesetzt ist. Genau dieser Zustand lag in gregor_zwanzig vor; ohne die
  Erweiterung bräuchte jedes betroffene Bestandsprojekt Handarbeit.
- `README.md`: „Check installed version" gilt jetzt ausdrücklich nur für den Copy-Modus, mit
  Anleitung für den Plugin-Modus.
- `tests/test_framework_version_plugin_mode.py`: 7 Tests, echte Projektordner, echte Aufrufe von
  `install_plugin_mode`, `update_project` und `migrate`.

**Copy-Modus unverändert:** dort hat `setup.py` die Dateien selbst kopiert, die Datei **ist** die
Auskunftsquelle und behält ihre Zahl.

**Warum MINOR und nicht PATCH:** kein Hook und kein Script liest das Feld, ein Migrationspfad ist
nicht nötig — aber das Format einer Datei ändert sich, die Konsumenten-Projekte bereits besitzen.
Das soll im CHANGELOG sichtbar sein und nicht als stiller Patch durchlaufen.

**Nicht enthalten:** `setup.py::update_project` verliert beim `--update` das Feld `plugin_mode`
komplett und stuft ein Plugin-Projekt damit still auf Copy-Modus zurück. Eigener Gegenstand,
eigenes Fehlerbild, eigener Testbedarf — als Issue erfasst.

## [3.25.1] - 2026-09-20

### Fixed

**bash_gate maß den Commit-Inhalt im Hauptrepo statt im Worktree (#155)**

Live gemeldet aus gregor_zwanzig: `e2e_scope` stand nach dem Commit auf `docs-only`, obwohl
Produktivdateien berührt wurden. Ursache: die vorgemerkten Dateien wurden mit `cwd=_root`
ermittelt, und `find_project_root()` löst einen Worktree bewusst auf das Hauptrepo auf. Der
Commit passiert aber im Worktree — im Hauptrepo ist nichts vorgemerkt, die Liste kam leer
zurück. Seit der Worktree-Pflicht (3.4.10) traf das den Normalfall.

- `core/hooks/bash_gate.py`: neues `_measurement_root()` — Worktree-first mit Fallback auf
  `_root`, pro Aufruf aufgelöst. Beide git-Aufrufe in Abschnitt 5 messen jetzt den Baum, in dem
  der Commit wirklich passiert. Gleiche Korrektur wie beim LoC-Gate (#96) und bei den
  Spec-/Briefing-Pfaden (#144).
- Damit greift auch `required_staged_files` wieder: der Fallback-`git diff` lief bisher im
  falschen Baum und sah eine ungestagte Pflichtdatei nie — das Gate blockte nie.
- `core/hooks/bash_gate.py`: neues `_commit_content_files()` — misst den Inhalt des
  *entstehenden* Commits statt nur den Index. Bei `git commit -a`/`-am` merkt git erst beim
  Commit vor, der Index ist zum Hook-Zeitpunkt leer; dann zählt der Arbeitsbaum gegen HEAD.
  Bei `git commit --amend` enthält das Ergebnis den bisherigen Commit plus die Nachbesserung,
  gemessen wird deshalb gegen `HEAD~1` — sonst meldete ein Amend mit sauberem Baum `docs-only`
  und überschriebe einen zuvor korrekten Wert. Nur dort: `required_staged_files` behält die
  strenge Index-Semantik, weil „nicht vorgemerkt" genau die Bedingung ist, auf die es hinweist.
- Unverändert fail-open: lässt sich der Commit-Inhalt nicht ermitteln (kaputtes Repo, `--amend`
  des Wurzel-Commits), meldet die Erkennung `docs-only` statt „unbekannt". Die Scope-Erkennung
  ist informativ und darf keinen Commit verhindern.
- Unverändert: `_write_e2e_scope` schreibt weiterhin in den geteilten Workflow-State im
  Hauptrepo. Gemessen wird im Worktree, abgelegt wird zentral.
- `tests/test_bash_gate_worktree_commit_155.py`: 8 Regressionstests mit echtem
  `git worktree add`; der Hook läuft als Subprozess mit `cwd=worktree`, weil ein Direktaufruf
  von `_detect_e2e_scope()` vor und nach dem Fix identisch bestanden hätte.

Auswirkung auf Konsumenten: `/70-deploy` übersprang bei Worktree-Sitzungen die
Staging-Validierung, weil der Scope fälschlich `docs-only` war.

## [3.25.0] - 2026-09-20

### Fixed

**Ein offener Pflicht-Schritt darf nicht wie erledigt klingen**

Live beobachtet (gregor_zwanzig #1761): Der Workflow stand in Phase 7 von 8, die
Abschlussnachricht las sich wie „Arbeit erledigt" und nannte den offenen
Pflicht-Schritt als Option („bei Bedarf `/60-validate #1761`"). Die
Phasen-Anleitung selbst ist eindeutig — der Satz stand in einer frei
formulierten Nachricht **nach** dem Ende der Phase (Loop-Aufwachen), wo keine
Anleitung mehr greift. Der PO konnte den liegengebliebenen Workflow so nicht
erkennen.

- `core/hooks/phase_listener.py` hängt bei jeder Nutzer-Nachricht einen kurzen
  Statusvermerk an den Kontext, solange ein Workflow vor Phase 8 aktiv ist:
  Workflow-Name, „Phase x von 8", nächster Pflicht-Schritt (mit Issue-Nummer,
  wenn der Name eine trägt) plus die Sprachregel. Ausgabe auf stdout — bei
  `UserPromptSubmit` ist das der Kanal, den Claude sieht; alle bestehenden
  Meldungen bleiben unverändert auf stderr.
- Der Vermerk erscheint auch bei harness-injizierten Turns (Loop-Aufwacher,
  System-Reminder) — genau dort entstand der Fundfall. Die Keyword-Erkennung
  bleibt dabei wie bisher abgeschaltet (Issue #46).
- Still bleibt er bei `phase8_complete`, ohne aktiven Workflow, bei einer
  Stop-Nachricht und bei fehlendem/defektem State. Blockieren kann er nie. Die
  Stop-Nachricht meint nur den auslösenden Turn — Folgenachrichten bei weiterhin
  aktivem Lock bekommen den Vermerk normal.
- In `phase5_tdd_red` zählen beide RED-Marker gleichwertig: `mark-red`
  (`red_test_done`) und `mark-ui-red` (`ui_test_red_done`). Sonst hätte ein
  reiner UI-Workflow weiter `/40-tdd-red` genannt statt `/50-implement`.
- Phasen-Tabelle zentral in `core/hooks/workflow.py` (`PHASE_NUMBERS`,
  `NEXT_STEP`, `next_step()`, `status_note()`) statt einer zweiten Wahrheit im
  Hook. Eigene Nummerierung statt `PHASES.index()`: die Liste enthält
  `phase0_idle` und `phase6b_adversary`, der Index hätte `phase7_validate` als
  „Phase 8 von 8" ausgewiesen.
- `scripts/sync_skills.py`: Der Pflicht-Block am Ende jeder Phase verlangt jetzt
  zusätzlich eine Statuszeile über dem Versions-Marker („Workflow · Phase x von
  8 · Nächster Schritt") und verbietet vor Phase 8 „fertig/abgeschlossen/
  erledigt" für den Workflow sowie „bei Bedarf/optional/wenn du magst" für den
  offenen Schritt. In **frei formulierten** Meldungen steht der Pflicht-Schritt
  vor jeder `/clear`- oder Kosten-Empfehlung; die wörtlich vorgegebenen
  Übergabe-Blöcke (`Ausgabe A`) bleiben unverändert, dort gehören `/clear` und
  Folgebefehl zusammen. Der Block sagt ausdrücklich, dass die Platzhalter der
  Statuszeile zu füllen sind und nur die ⚙-Zeile wörtlich übernommen wird — sie
  bleibt die allerletzte Zeile, auch wenn die Statuszeile entfällt.

**Phasenwechsel ab Phase 6 gelang mit reinem UI-RED-Marker nicht**

Bestandsfehler, kein 3.25.0-Regressionsschaden — beim Prüfen des Statusvermerks
mitgefunden und auf Entscheidung des POs gleich mitbehoben.

- Der RED-Check in `_validate_transition` (`core/hooks/workflow.py`) fragte als
  einzige der sechs RED-Abfragen im Framework nur `red_test_done` ab.
  `workflow.py mark-ui-red` setzt aber ausschließlich `ui_test_red_done` und
  legt kein Test-Artefakt an. Ein Workflow, der diesen dokumentierten Kurzweg
  nutzte — ein reiner UI-Workflow —, kam nie aus `phase5_tdd_red` heraus: jeder
  Wechsel nach `phase6_implement` oder weiter wurde mit „No RED test artifacts"
  abgelehnt. Die Abfrage prüft jetzt wie `edit_gate.py` und
  `tdd_enforcement.py` beide Marker. Ohne jeden RED-Nachweis blockiert das Gate
  unverändert.

### Added

**Wiedereinstieg mit `#<Nummer>` in acht weiteren Befehlen**

Claude Code verwirft getippte Argumente nie, es hängt sie als `ARGUMENTS: …` an.
Ohne Anweisung improvisierte Claude den Wiedereinstieg. `10-context`,
`70-deploy`, `80-workflow`, `81-add-artifact`, `82-test`, `83-user-story`,
`90-retro` und `99-reset` bekommen denselben Abschnitt wie `50-implement`:
Workflow von der Platte auflösen, `workflow.py switch`, `status`, Stand in zwei
Sätzen bestätigen.

- `/83-user-story` behandelt nur ein rein numerisches Argument als Issue —
  sonst bleibt es ein Thema.
- `/90-retro` weicht bewusst ab: Es analysiert einen **archivierten** Workflow,
  sucht deshalb in `.claude/workflows/_archive/` und arbeitet mit
  `retro <name>` statt `switch`.
- `/00-intake`, `/00-bug` und `/01-feature` bleiben ohne Wiedereinstieg — dort
  existiert noch kein State, den eine Nummer auflösen könnte.
- `/60-validate` hatte den Abschnitt bereits.

Alle 16 Skills neu generiert. Tests: `tests/test_status_note_325.py` (AC-1,
AC-2, AC-5, Phasen-Tabelle), `tests/test_skills_sync.py` (AC-3, AC-4).

## [3.24.0] - 2026-09-20

### Added

**Versions-Marker am Ende jeder Phase**

Bis 3.23 trug nur die Freigabe-Ausgabe von `/30-write-spec` eine Marker-Zeile mit
der Framework-Version. Am Ergebnis von `/40-tdd-red` & Co. war für den PO nicht
erkennbar, ob überhaupt die neue Fassung geladen war — live festgestellt, nachdem
3.23 die Skills-Drift behoben hatte.

- `scripts/sync_skills.py` hängt an jede generierte `skills/<name>/SKILL.md`
  einen kurzen Pflicht-Abschnitt an: die letzte Nachricht des Befehls endet mit
  `⚙ /<befehl> · agent-os-openspec <version>` — echter Befehlsname, Version aus
  `.claude-plugin/plugin.json`, genau einmal, nach dem Übergabe-Block.
- Ausnahme `30-write-spec` (`MARKER_EXEMPT`): Die Freigabe-Ausgabe ist dort
  streng vorgegeben ("Briefing wörtlich plus Marker-Zeile, keine eigene
  Zusammenfassung davor oder danach") und trägt bereits einen Versions-Marker.
- Alle 16 Skills neu generiert; `--check`, `scripts/release_check.py` und
  `tests/test_skills_sync.py` (Marker vorhanden, echte Version, richtiger
  Befehlsname, Ausnahme, Idempotenz) decken das ab.

### Fixed

**Checkpoint-Block „Gesichert auf der Platte" genau einmal**

In gregor_zwanzig erschien der Block bei `/40-tdd-red` zweimal — einmal
abgeschnitten vorab, einmal vollständig am Ende. Die Anleitung enthält ihn nur
einmal, es war reines Ausgabe-Verhalten. Die bestehende Anweisungszeile in
`10-context`, `20-analyse`, `30-write-spec`, `40-tdd-red` und `50-implement`
sagt jetzt zusätzlich: genau einmal, als letzter inhaltlicher Teil der Nachricht,
keine Vorab-Fassung und keine Wiederholung (der Versions-Marker steht danach).

## [3.23.0] - 2026-09-19

### Fixed

**Skills waren seit Juli nicht mehr synchron — Änderungen aus 3.18–3.22 kamen nie beim Nutzer an**

Das Plugin liefert zur Laufzeit ausschließlich `skills/<name>/SKILL.md` aus.
Entwickelt wurde aber in `core/commands/<name>.md`; die Skill-Fassungen wurden
zuletzt am 2026-07-03 abgeglichen (einzige Ausnahmen: `00-intake` und das
Frontmatter von `40-tdd-red`). Alles danach — PO-Briefing (Step 3b), der Block
„Wo ich für dich entschieden habe", /clear-Wiedereinstieg (Step 0),
Checkpoint-Blöcke, die Autonomie von `/60-validate` — erreichte keinen
Plugin-Nutzer. Live belegt in gregor_zwanzig: Freigabetext ohne Briefing.

- Neu: `scripts/sync_skills.py` erzeugt alle 16 Skills aus `core/commands/`
  (Frontmatter der Skill-Datei bleibt erhalten, Setup-Block für die
  Hook-Pfad-Auflösung, `.claude/hooks/`-Pfade → `$WF`/`${_H}`,
  `{{OPENSPEC_VERSION}}` → Plugin-Version). `--check` meldet Abweichungen.
- `core/commands/` ist ab jetzt die einzige Quelle; `skills/` wird generiert.
  Abweichung ist ein Release-Blocker (`scripts/release_check.py`, Prüfung
  „Skills") und ein roter Test (`tests/test_skills_sync.py`).
- Beim Abgleich gefundene Skill-eigene Inhalte: nur die Kurzvariablen
  `QA=`/`MS=` (80-workflow) und `AD=` (60-validate) im Setup-Block. Entfallen —
  die generierten Aufrufe `python3 ${_H}/qa_gate.py` usw. sind gleichwertig.
  Alle übrigen Unterschiede waren ältere Fassungen, die in `core/commands`
  bereits bewusst ersetzt worden waren.

**Spec-/Briefing-Pfadauflösung in `workflow.py` konsolidiert auf worktree-first (Issue #144)**

`_check_adr`, `_read_spec_content`, `_check_po_briefing` und `cmd_set_briefing`
lösten Spec- und Briefing-Pfade ausschließlich über `find_project_root()` auf —
die Quelle für geteilten Workflow-State (Hauptrepo). Existierten Spec und
Briefing nur im aktuellen Worktree (Standardfall für neue Workflows, die noch
nicht gemerged sind), schlug `workflow.py set-briefing` mit
`BLOCKED: PO-Briefing nicht lesbar` fehl bzw. `_check_adr`/`_check_po_briefing`
gaben fälschlich `None` zurück (Datei nicht gefunden → Grandfathering).

- Neue Helper `_worktree_first_root()` / `_worktree_first_path()`: liefern den
  Worktree-Root, falls die angefragte Datei dort existiert (Vorbild:
  `edit_gate.py`-Auflösung), sonst Fallback auf `find_project_root()`.
- **Verhaltensänderung:** Das ADR-Gate (`_check_adr`) ist für
  Worktree-Sessions mit worktree-lokaler Spec jetzt wieder scharf — vorher
  wurde es durch die fehlgeschlagene Leseoperation faktisch umgangen
  (Grandfathering griff, wo es nicht greifen sollte). Eine Spec ohne
  ausgefüllte ADR-Sektion blockiert die Freigabe jetzt korrekt, auch wenn sie
  nur im Worktree liegt.
- Geteilter State (`.claude/workflows/`, `.claude/active_workflow`,
  Session-Locks, Logs) bleibt bewusst unverändert bei `find_project_root()` —
  siehe Known Limitations in `docs/specs/fix-144-briefing-worktree-path.md`.
- Regressionstests: `tests/test_workflow_resolution_consolidation.py`
  (AC-1 bis AC-7).

### Changed

**PO-Briefing knapp — und die Freigabe zeigt nur noch das Briefing**

- `po-briefer`: harte Wortgrenzen je Abschnitt (Was gebaut wird ≤ 20, Definition
  of Done ≤ 25, Wie geprüft wird ≤ 25, Kritische Anmerkungen max. 3 Punkte à
  ≤ 20, Freigabe-Frage ≤ 25), gesamt ≤ 120 Wörter. Abweichungen und Zusätze
  gegenüber dem Ticket gehören unter *Kritische Anmerkungen*.
- Gate: `check_briefing_content` zählt die Wörter der Pflicht-Abschnitte plus
  Freigabe-Frage. Über der Grenze: „Briefing zu lang (N Wörter, max M) —
  po-briefer erneut dispatchen". Default 150 (Puffer), konfigurierbar über
  `po_briefing_gate.max_words`. Gilt gleichermaßen für `set-briefing`, die
  Freigabe und das CI-Spec-Gate.
- `/30-write-spec`: Die selbst geschriebene Zusammenfassung des Orchestrators
  (Was wird gebaut / Was ändert sich sichtbar / Was bleibt / Wo ich für dich
  entschieden habe / Qualitätsplan) entfällt. Ausgabe = Briefing wörtlich,
  optional bis zu 3 Zeilen „Meine Einschätzung: …" bei Widerspruch, dann die
  Marker-Zeile `⚙ PO-Briefing unabhängig erstellt · agent-os-openspec <Version>`
  und die Freigabe-Aufforderung. An der Marker-Zeile erkennt der User, dass
  die aktuelle Anleitung wirklich geladen ist.

### Added

**Versions-Banner beim Session-Start (`core/hooks/session_banner.py`)**

- Zeigt bei jedem Session-Start `agent-os-openspec <Version> aktiv` an.
- Warnt vor veralteten Befehls-Kopien: `setup.py --command-aliases` bettet für
  Skills mit `disable-model-invocation: true` den kompletten Skill-Text in
  `<scope>/.claude/commands/<name>.md` ein — diese Kopien ändern sich bei einem
  Plugin-Update nicht mit. Der Banner nennt die betroffenen Befehle und den
  Befehl zum Neu-Erzeugen. Soll-Inhalt aus `core/hooks/alias_sync.py`.
- Blockiert nie (jede Exception → still beendet) und bleibt stumm bei
  `framework: {enabled: false}` bzw. `OPENSPEC_FRAMEWORK=off`.

### Migration

Nach dem Plugin-Update die Kurz-Aliase neu erzeugen, sonst läuft `/name` weiter
mit der alten Anleitung (der Banner weist darauf hin):

```bash
python3 <plugin>/setup.py ~ --command-aliases          # falls global erzeugt
python3 <plugin>/setup.py <projekt> --command-aliases  # bzw. pro Projekt
```

Laufende Workflows in Phase 3: Ein bereits registriertes, nach alten Regeln
geschriebenes Briefing kann die neue Wortgrenze (150) überschreiten und blockt
dann das `approved` mit „Briefing zu lang" — po-briefer erneut dispatchen.

## [3.22.1] - 2026-09-19

### Fixed

**Stop-Lock-Fehlalarm durch zitierte Stop-Wörter in Subagent-Hand-backs (Issue #141)**

Zitierte ein per `Agent`-Tool gestarteter Subagent in seinem Abschlussbericht ein
Stop-Wort ("STOPP", "halt", ...), löste `phase_listener.py` einen echten Stop-Lock
aus — obwohl nie ein Mensch "stop" gesagt hatte. In derselben Session zweimal mit
unterschiedlichen Subagent-Typen reproduziert.

- `NOTIFICATION_MARKERS` in `core/hooks/phase_listener.py` erkennt jetzt zusätzlich
  den Subagent-Hand-back-Envelope: `<agent-message from="` (strukturelles Tag) und
  `[Subagent hand-back]` (Rahmenphrase). Beide Marker wirken unabhängig
  voneinander (ODER-Verknüpfung). Turns mit einem dieser Marker überspringen — wie
  schon bei den fünf bestehenden Markern aus Issue #46 — die komplette
  Keyword-Erkennung (Stop-Lock, Freigabe, Override, GREEN).
- Rein additiv: `_is_notification_turn()`, `_matches()` und die
  `leading_only`-Logik bleiben unverändert. Der echte Not-Aus (unverpacktes
  "stop"/"STOPP" als tatsächliche User-Eingabe) bleibt unverändert scharf.
- Regressionstest: `tests/test_phase_listener_agent_handback_141.py` (6 Fälle,
  je einer pro Acceptance Criterion).

## [3.22.0] - 2026-09-19

### Added

**Auto-Chaining nach "approved": kein redundanter Tastendruck mehr vor `/40-tdd-red` (Issue #140)**

Nach der Freigabe ("approved") musste der User zusätzlich `/40-tdd-red` selbst
abtippen, obwohl dabei keine neue Entscheidung mehr fällt — die Entscheidung war mit
"approved" bereits getroffen, der Tastendruck war reine Formsache.

- `skills/40-tdd-red/SKILL.md` ist ab sofort model-invocable
  (`disable-model-invocation: false`). Das ist die notwendige Voraussetzung dafür,
  dass der Hauptkontext den Skill selbst aufrufen darf; ohne den Flag-Flip blockt
  das Skill-Tool-Gate hart, egal was im Command steht. Ergänzend enthält
  `core/commands/30-write-spec.md` im Abschnitt "After Approval" die Anweisung,
  nach der Freigabe ohne weitere User-Eingabe direkt in die RED-Phase zu gehen.
  Mit `/clear` dazwischen gilt unverändert der bestehende Checkpoint-Block mit dem
  expliziten Wiedereinstiegs-Befehl.
- Bewusste Abgrenzung: Der Übergang `/40-tdd-red → /50-implement` bleibt
  **manuell**. `skills/50-implement/SKILL.md` behält `disable-model-invocation:
  true` und die STOPP-Anweisung in `core/commands/40-tdd-red.md` bleibt
  unverändert — RED schreibt nur reversible Testdateien, `/50-implement` schreibt
  echten Produktivcode und spawnt Subagenten dafür. Weil der neu freigeschaltete
  Skill-Tool-Pfad `core/commands/40-tdd-red.md` gar nicht mehr liest, stand diese
  Absicherung dort zunächst gar nicht mehr im gelesenen Kontext (Adversary-Finding
  F001, CRITICAL) — behoben, indem dieselbe STOPP-Anweisung jetzt wortgleich auch
  in `skills/40-tdd-red/SKILL.md` steht, direkt hinter dem Phasenwechsel auf
  `phase6_implement`. `tests/test_skill_stop_instruction.py` hält beide Dokumente
  konsistent.

Ein zweites, ursprünglich mitgeplantes Problem (Entwickler-Jargon im
Freigabe-Text) ist mit dem unabhängigen PO-Briefing aus 3.20.0 bereits
abgedeckt — der PO liest dort ohnehin den wörtlich zitierten, unabhängig
geprüften Briefing-Text statt der Orchestrator-Zusammenfassung; eine zusätzliche
Verbotsliste für Letztere wäre doppelte Prüflogik für zwei verschiedene Autoren
gewesen und wurde deshalb nicht Teil dieser Änderung.

## [3.21.0] - 2026-09-19

### Added

**CI-seitiges Spec-Gate — die Gates enden nicht mehr am lokalen Rechner**

Alle bisherigen Gates laufen als lokale Hooks. Die sind Leitplanken, keine
Mauern: Wer sie abschaltet, umschreibt oder per Bash umgeht, kommt an ihnen
vorbei — und weil `.claude/workflows/` gitignored ist, erreichte der
Workflow-State die CI ohnehin nie. Ein PR konnte deshalb alles enthalten, was
lokal blockiert worden wäre.

- **`scripts/ci_spec_gate.py`** prüft im Pull Request ausschliesslich committete
  Dateien: (1) ändert der PR Code, liegt ihm eine Spec bei; (2) ist die Spec
  vollständig — Pflicht-Sektionen Scope/DoD/AC/Test Plan, wohlgeformte AC-N
  (≥ 30 Zeichen), ausgefüllte ADR, keine Platzhalter; (3) gibt es ein
  PO-Briefing zur Spec, ist es vollständig und **aktuell**.
- **Die Aktualitätsprüfung reist mit der Datei:** `workflow.py set-briefing`
  stempelt `spec_file` und `spec_sha256` jetzt zusätzlich in den Frontmatter des
  Briefings. Damit erkennt die CI ein Briefing, das eine andere Spec-Fassung
  beschreibt als die im PR — der Fall, den ein abgeschalteter lokaler Hook
  durchlässt.
- **Eine Regel, zwei Aufrufer:** Das Gate importiert
  `workflow.check_briefing_content`, `workflow.check_adr_content` (neu aus
  `_check_adr` herausgelöst) und `hook_utils.extract_ac_entries` — es dupliziert
  keine Prüflogik, sondern ruft dieselbe auf wie die lokalen Hooks.
- **Escape statt Umgehung:** Commit-Trailer `Spec-Gate: skip <Grund>` lässt einen
  einzelnen PR durch — sichtbar in Historie und PR, im Gegensatz zu einem
  stillen Config-Flip. Kill-Switch fürs Projekt: `config.yaml` →
  `ci_spec_gate.enabled: false`. Fast-Track-Specs (`docs/specs/fast/`) verlangen
  wie lokal kein Briefing.
- **Verteilung an Konsumenten-Projekte:** `setup.py` installiert das Script nach
  `.claude/scripts/ci_spec_gate.py` und legt `.github/workflows/spec-gate.yml`
  aus `templates/ci_spec_gate.yml` an — eine vorhandene Action wird **nie**
  überschrieben. Beim `--update` wird das Script mitgezogen.

Hintergrund: Die Recherche zum Stand der Praxis (2026) ist an diesem Punkt
eindeutig — Hooks sind ein deterministisches Gegengewicht zur
Nicht-Determiniertheit des Modells, aber keine Sicherheitsgrenze; ein Agent kann
den Hook umschreiben. Was zählt, muss dort geprüft werden, wo der Agent nicht
hinkommt.

## [3.20.0] - 2026-09-19

### Added

**Unabhängiges PO-Briefing als Freigabe-Gate (Phase 3 → 4)**

Die Freigabe-Zusammenfassung vor `approved` schrieb bisher der Orchestrator selbst —
also derjenige, der die Spec beauftragt hat. Damit war die einzige Stelle, an der ein
Mensch entscheidet, eine Selbstauskunft: Wer die Spec verantwortet, beschreibt sie
auch. Ein nicht-technischer PO, der die Spec nicht selbst liest, hatte keine
unabhängige Grundlage für sein Ja.

Neu erstellt ein eigener Agent das Briefing, ohne den Gesprächsverlauf des
Orchestrators zu kennen:

- **`core/agents/po-briefer.md`** (Sonnet, read-only + Write): liest ausschliesslich
  Spec und Ursprungsanfrage (Issue/Kontext-Dokument), gleicht beide ab (Deckung,
  Zusatz, Abweichung, DoD-Messbarkeit, AC-ohne-Test, vage „Then") und schreibt
  `docs/briefings/<workflow>.md` mit vier Pflicht-Abschnitten: *Was gebaut wird*,
  *Definition of Done*, *Wie geprüft wird*, *Kritische Anmerkungen* — je ein Satz,
  plus eine Freigabe-Frage.
- **`workflow.py set-briefing <pfad>`**: registriert das Briefing und bindet es per
  SHA-256 an genau die Spec-Fassung, die der Briefer gelesen hat.
- **Gate an zwei Einhängepunkten** (Muster wie das ADR-Gate, Issue #63):
  `workflow.py::_check_po_briefing` blockt die Transition nach `phase4_approved`,
  `phase_listener.py` blockt die Freigabe-Phrase (Soft-Block, `spec_approved` bleibt
  False). Blockiert wird bei: kein Briefing registriert, Datei fehlt, Pflicht-Abschnitt
  fehlt oder leer, Platzhalter (`[TODO`, `[TBD`, `FIXME:`) — und wenn die Spec **nach**
  dem Briefing geändert wurde (Hash-Abgleich). Sonst nickt der PO ein Briefing ab, das
  eine andere Spec beschreibt als die, die umgesetzt wird.
- **`/30-write-spec` Step 3b** dispatcht den Briefer (mit Timeout-Pflicht wie die
  übrigen Agenten) und gibt das Briefing **wörtlich** aus — kein Zusammenfassen,
  kein Glätten der kritischen Anmerkungen.

**`## Definition of Done` im Spec-Template**

Das Template kannte kein Fertig-Kriterium; „fertig" war implizit über Acceptance
Criteria und Test Plan verteilt. Neu ist `## Definition of Done` eine Pflicht-Sektion
(`spec-validator`), damit das Briefing sie zitieren kann statt sie zu erfinden.

### Fixed

**Template-Drift: Validator forderte Sektionen, die kein Template lieferte**

`spec-validator` verlangte `## Scope` und `## Architektur-Entscheidung (ADR)` als
Pflicht-Sektionen, aber weder `templates/spec_template.md` noch das in `setup.py`
eingebettete Template enthielten sie — jede streng nach Template geschriebene Spec
war damit formal INVALID. Alle drei Template-Quellen (`templates/spec_template.md`,
`docs/specs/_template.md`, `setup.py::create_spec_template`) enthalten jetzt
denselben Satz Pflicht-Sektionen inklusive Scope, Definition of Done, Acceptance
Criteria, Test Plan und ADR.

### Migration

Laufende Workflows in `phase3_spec` brauchen vor dem nächsten `approved` ein
Briefing: `/30-write-spec` Step 3b ausführen oder
`workflow.py set-briefing <pfad>` nachziehen. Wer das Gate nicht will:
`config.yaml` → `po_briefing_gate.enabled: false`. Fast-Track-Workflows
(`feature-fast`, `bug`) sind per Default ausgenommen
(`po_briefing_gate.skip_fast_track`).

## [3.19.0] - 2026-09-18

### Added

**Autonomer Weiterlauf zu `/70-deploy` respektiert dokumentierte Projekt-Policy**

`/60-validate` endete immer mit "Soll ich den Code committen?" und, in der Praxis,
mit einem an den User adressierten "Warte auf /70-deploy" — auch bei Projekten, die
in ihrer eigenen `CLAUDE.md`/`70-deploy.md` explizit und wiederholt dokumentiert
haben, dass Deploy **ohne** Freigabe-Halt autonom läuft. Konkret beobachtet bei
einem Plugin-Konsumenten: trotz expliziter Projekt-Policy ("läuft autonom, kein
Freigabe-Halt", zusätzlich per Auto-Mode-Whitelist-Eintrag dauerhaft autorisiert)
hielt eine Session nach Phase 8 an und wartete darauf, dass der PO `/70-deploy`
selbst eintippt — eine reine Formsache, die keine echte Entscheidung transportierte.

`/60-validate` prüft vor der Freigabe-Ausgabe jetzt explizit, ob das Projekt einen
autonomen Deploy-Weiterlauf dokumentiert (Formulierungen wie "läuft autonom", "kein
Freigabe-Halt" in `70-deploy.md`/`CLAUDE.md`) und ruft `/70-deploy` in diesem Fall im
selben Turn selbst auf, statt auf User-Eingabe zu warten. Ohne eine solche explizite
Projekt-Policy bleibt das bisherige Verhalten (fragen) der Default — Autonomie ist
ein Opt-in des Projekts, kein Framework-Default.

## [3.18.0] - 2026-09-18

### Added

**Entscheidungsvorlage für den PO in der Spec-Freigabe (`/30-write-spec`)**

Die Freigabe-Zusammenfassung ("Plan fertig — bitte Freigabe") war rein beschreibend:
Sie erklärte, was gebaut wird, aber nicht, wo während Analyse/Spec ein Urteil gefällt
wurde, das auch anders hätte ausfallen können. Ein nicht-technischer PO konnte damit
nur zustimmen, nie wirklich mitentscheiden — die Freigabe-Phrase wurde zur reinen
Formsache.

Konkreter Befund, der den Fix ausgelöst hat: in einer Stichprobe der letzten 20
Production-Specs eines Plugin-Konsumenten hatte nur eine einzige einen Abschnitt, der
eine Abweichung von der ursprünglichen Anfrage dokumentierte — nicht weil die anderen
19 nie eine Abwägung nötig hatten, sondern weil kein Teil des Ablaufs das systematisch
verlangte.

Neuer Pflicht-Block **"Wo ich für dich entschieden habe"** in der Freigabe-Zusammenfassung:
vor der Ausgabe prüft der Hauptkontext Spec und Analyse gezielt auf (a) Abweichungen von
der wörtlichen Anfrage, (b) bewusst weggelassene naheliegende Punkte (Scope-Reduktion),
(c) Risiko-/Trade-off-Entscheidungen ohne vorherige Abstimmung — und benennt sie in
Alltagssprache, ein Satz pro Fall. Kein Fall gefunden → das wird explizit ausgeschrieben
("Keine Abweichung von deiner Anfrage"), nie stillschweigend weggelassen, damit "geprüft,
nichts gefunden" von "vergessen" unterscheidbar bleibt.

Bewusst nur als Prompt-Instruktion im Command (`core/commands/30-write-spec.md`), kein
neues Hook-Gate: Der Block wird aus dem Inhalt der Spec destilliert, nicht aus einer
festen Template-Sektion — funktioniert damit auch für Projekte mit lokal abweichenden
`spec-writer`-Templates, ohne dass `core/agents/` angefasst werden musste.

## [3.17.1] - 2026-09-10

### Fixed

**Laufzeit-Marker im Arbeitsbaum machten `release_check` blind (Issue #135)**

Der `# Runtime state (never commit)`-Block der `.gitignore` vergass zwei
Marker-Familien, obwohl sie dieselbe Kategorie sind — pro Workflow angelegt von
`post_implementation_gate.py` und `phase_listener.py`:

- `.claude/pending_validation_*.json`
- `.claude/user_approved_validation_*`

Im Framework-Repo lagen dadurch 18 solche Dateien dauerhaft unversioniert
herum, und `scripts/release_check.py` scheiterte bei jedem Lauf an ihnen. Der
Schaden war nicht der Laerm: der Waechter kuerzt seine Meldung auf fuenf
Eintraege plus „(+N weitere)", also stand sein echtes Signal — eine wirklich
vergessene Quelldatei — neben 18 Eintraegen, die nichts bedeuten, und konnte in
den verborgenen Rest rutschen. Beim Release von 3.17.0 waren die zwei relevanten
Dateien nur zufaellig sichtbar, weil sie alphabetisch vorne standen.

Bewusst **keine** Ausnahmeliste im Waechter: ein Waechter, der Kategorien zu
ignorieren lernt, uebersieht spaeter den Fall, fuer den er gebaut wurde. Die
Ursache war, dass Laufzeit-Zustand ueberhaupt als unversionierte Datei sichtbar
ist.

**`cleanup-stale-locks` erreicht jetzt beide Marker-Familien**

Der Befehl iterierte ausschliesslich ueber `pending_validation_*.json` und
loeschte den passenden Freigabe-Marker mit. Ein Freigabe-Marker **ohne**
gleichnamigen Lock war damit durch keinen Befehl entfernbar — im
Framework-Repo betraf das 6 von 9. Er geht jetzt ueber die Workflow-Namen aus
beiden Familien; das SKIPPED-Verhalten fuer einen aktiven `phase6_implement`
bleibt unveraendert und gilt auch fuer eine Freigabe ohne Lock.

Liegenbleiben ist bei dieser Familie keine Kosmetik: das
`post_implementation_gate` erkennt eine Freigabe allein an der Existenz einer
nach dem Workflow benannten Datei — siehe #134.

10 neue Tests in `tests/test_runtime_markers_135.py`; die `.gitignore` wird
gegen ein echtes git-Repo geprueft, nicht per String-Suche.

## [3.17.0] - 2026-09-10

### Added

**Globaler Projekt-Schalter `framework.enabled` (Issue #132)**

Ein Projekt kann den Workflow-Zwang jetzt in seiner eigenen, versionierten
Konfiguration abschalten:

```yaml
framework:
  enabled: false
```

Gelesen aus `openspec.yaml` / `config.yaml` / `.openspec.yaml`, im
Wurzelverzeichnis oder unter `.claude/`. Zusaetzlich `OPENSPEC_FRAMEWORK=off`
fuer eine einzelne Sitzung, ohne etwas zu committen.

Warum nicht Claude Codes `enabledPlugins: false`: diese Datei wird pro
VERZEICHNIS gelesen und ist untracked. Ein git-Worktree bekommt eine leere,
also feuerten dort alle Gates wieder, obwohl das Haupt-Checkout sie aus hatte.
Im Fundprojekt `kotoba_line` lief eine Worktree-Sitzung deshalb der Reihe nach
in `No active workflow`, zwei `bash_gate`-Fehlalarme, das LoC-Limit und
schliesslich das Freigabe-Gate — und musste sich mit einem Workflow-Eintrag
behelfen, den das Projekt nicht wollte. `find_project_root()` loest einen
Worktree auf das Hauptrepo auf, eine Datei dort deckt deshalb Haupt-Checkout,
jeden Worktree und jeden frischen Klon ab.

Der Schalter nimmt die **Ceremony** raus, nicht den **Schutz**:

- Aus: `edit_gate`, `tdd_enforcement`, `post_implementation_gate`,
  `phase_listener`, `post_bash` sowie in `bash_gate` die Schritte 1 (Stop-Lock),
  3a/3b (State-Integrity) und 5 (Commit-Gates).
- An: `secrets_guard`, `secret_egress_guard`, `bash_gate` Schritt 4/4b,
  `claude_md_protection`, `worktree_write_guard`, `session_singleton_guard`,
  `edit_verify`.

`bash_gate` ist das einzige gemischte Gate und wird deshalb nur in seinen
Workflow-Schritten stillgelegt. Ein Schalter, der auch den Secret-Schutz
mitnimmt, wuerde still Schutz entfernen, den niemand abwaehlen wollte.

Nur ein ausdrueckliches `enabled: false` schaltet ab; fehlender Schluessel,
leerer Abschnitt, Tippfehler oder eine unlesbare Konfiguration lassen alle
Gates an. Neu: `hook_utils.framework_disabled()`, 28 Tests in
`tests/test_framework_switch_132.py`.

## [3.16.1] - 2026-09-08

### Removed

**tmux-Fensterbenennung bei `claim` entfernt (Issue #129, Nachzug zu #126)**

Der in 3.16.0 eingefuehrte, mit #126 bereits einmal nachgebesserte Mechanismus, der beim
Erfolg von `claim --issue N` das aufrufende tmux-Fenster nach der Issue-Nummer benennt, hat
sich in der Praxis weiterhin als nicht zuverlaessig erwiesen und wird ersatzlos entfernt statt
erneut repariert.

- `_maybe_rename_tmux_window()`, `_tmux_window_name()`, `_tmux_rename_enabled()` sowie der
  Aufruf in `_do_claim()` sind aus `core/hooks/session_singleton_guard.py` entfernt.
- Die Config-Option `session_register.tmux_rename` entfaellt ersatzlos aus `config.yaml`.
- `claim --issue N` traegt die Issue-Nummer weiterhin ins Session-Register ein — nur die
  tmux-Nebenwirkung ist weg.

## [3.16.0] - 2026-08-22

### Fixed

**Session-Register: lebende Sessions verschwinden dauerhaft (Issue #120)**

Eine einmal gereapte Session kam nie ins Register zurueck. Zwei Ursachen, beide behoben:

- `_pid_alive()` prueft jetzt `os.kill(pid, 0)` statt `Path("/proc/<pid>").exists()`.
  Nebeneffekt: die Pruefung funktioniert damit auch auf Plattformen ohne `/proc` (macOS),
  wo sie bislang fuer JEDE PID `False` lieferte — ein stiller Bestandsfehler.
- `_do_register()` speichert die stabile `CLAUDE_PID` statt `os.getppid()`. Letzteres ist die
  transiente Hook-Shell, die unmittelbar nach dem Hook endet — die gespeicherte PID war
  deshalb schon beim naechsten `guard`-Aufruf tot, sodass praktisch nur `last_seen` trug.
- `_heartbeat()` legt eine fehlende eigene Lock-Datei neu an (`reregistered: true`) statt mit
  `return` auszusteigen. Der Zweig greift ausschliesslich, wenn die Datei fehlt; der
  bestehende 60s-Throttle bleibt im Normalbetrieb unangetastet.
- Neues Feld `boot_id` (`/proc/sys/kernel/random/boot_id`): weicht die gespeicherte von der
  aktuellen ab, wird die PID-Pruefung verworfen (Schutz gegen PID-Recycling nach Reboot).

Damit wird **AC-11 aus `feat-106-session-register.md` revidiert** ("guard legt niemals einen
Eintrag an"). Die dortige Kosten-Nutzen-Abwaegung galt dem Normalfall mit vorhandener
Lock-Datei; der hier behandelte Ausnahmefall war zum Verfassungszeitpunkt nicht als
Fehlerquelle bekannt. AC-11 ist in feat-106 als ueberholt markiert.

**PreToolUse-Hot-Path: kein Verzeichnis-Scan mehr im Ausnahmepfad**

Der Re-Register-Zweig rief `_harness_agent_name()` auf, das alles unter `~/.claude/sessions/`
globt und JSON-parst. Der 60s-Zeitdeckel dafuer griff dort nie, weil `started_at` bei jedem
Re-Register auf `now` springt — bei dauerhaft fehlender Lock-Datei lief der Scan bei JEDEM
Tool-Aufruf. Entfernt; `agent_name` holt der regulaere Lazy-Zweig nach. Zusaetzlich
`_lock_dir_writable()`: ein nicht beschreibbares Lock-Verzeichnis fuehrt jetzt zu gar keinem
Versuch statt zu Bau, Write und Exception-Pfad pro Aufruf.

### Added

**`claim`-Modus: `/00-intake` meldet die Issue-Nummer aktiv ans Register (Issue #121)**

Bisher wurde die Issue-Nummer aus dem Workflow-Namen geraten (erste Ziffernfolge). Bei
mehreren Issues pro Workflow oder Namen ohne Nummer lieferte das falsche oder gar keine
Werte — nachgewiesen am eigenen Workflow dieser Aenderung, der `120` zeigte, obwohl an #120
**und** #121 gearbeitet wurde.

```bash
python3 .claude/hooks/session_singleton_guard.py claim --issue 120,121
```

- Vierter Modus neben `register`/`guard`/`cleanup`. Anders als diese ist `claim` ein direkter
  CLI-Aufruf; Meldungen auf stdout sind gewollt und Teil des beobachtbaren Verhaltens. Jeder
  Fehlerpfad endet in einer verstaendlichen Meldung, immer Exit-Code 0.
- Zielfindung ueber `CLAUDE_CODE_SESSION_ID`, ersatzweise ueber einen eindeutigen
  `cwd`-Treffer. Kein eindeutiges Ziel → keine Aenderung, Meldung, Exit 0.
- `--issue` akzeptiert ausschliesslich Ziffern und Kommas, maximal 64 Zeichen.
- **Claim-Invalidierung:** Ein Claim verfaellt, sobald der aktive Workflow zu einer anderen
  Issue-Nummer gehoert — auch bei der erstmaligen Zuordnung. Ohne diese Regel wuerde ein
  fremder Workflow den Claim uebernehmen und der falsche Wert waere dauerhaft eingefroren.
- Optionaler tmux-Fenstername (`session_register.tmux_rename`, Default `true`), strikt
  fail-safe: fehlendes Binary, Timeout oder Fehlercode werden still ignoriert.
- Aufruf in `core/commands/00-intake.md` und `skills/00-intake/SKILL.md` ergaenzt, jeweils vor
  der Track-Bewertung — der Claim braucht keinen laufenden Workflow.

### Changed

**`workflow.py sessions`: Spaltenbreiten an die Namenskonvention angepasst**

Die Issue-Spalte fasst jetzt 9 statt 5 Zeichen (Mehrfach-Claims wie `120,121`). Ausserdem
waren `worktree`, `branch`, `workflow` und `phase` zu schmal fuer die im Projekt uebliche
Benennung `typ-NNN[-MMM]-beschreibung` — reale Werte wie `fix-120-121-session-register`
(28 Zeichen) sprengten die 22 Zeichen breite Spalte und verschoben die Zeile.

Neue Breiten: worktree 16→21, branch 22→30, workflow 22→30, phase 16→18, Trenner 151→178.
`branch` und `worktree` haengen zusammen (`branch` = `"worktree-"` + Worktree-Name) und sind
gemeinsam bemessen. Gekuerzt wird ausschliesslich die Issue-Spalte; alle uebrigen Werte
erscheinen vollstaendig.

### Known Limitations

- Ein Registereintrag, dessen gespeicherte PID inzwischen von einem fremden, lebenden Prozess
  belegt ist (PID-Recycling im laufenden Boot), wird nie gereapt — `_is_alive()` prueft die
  PID zuerst und erreicht die `last_seen`-Grenze nicht mehr. Der `boot_id`-Schutz greift nur
  nach einem Reboot. **Bestandsproblem**: der Vorgaengercode (`/proc`-Pruefung) verhaelt sich
  identisch, die Umstellung auf `os.kill` verkleinert das Zeitfenster sogar, weil `CLAUDE_PID`
  bis zum echten Sessionende lebt. Getrennt verfolgt in Issue #122.
- Die Spaltenkuerzung zaehlt Zeichen, nicht Darstellungsbreite; CJK, Emoji, ANSI-Sequenzen
  oder Steuerzeichen in Branch- oder Workflow-Namen koennen die Ausrichtung weiterhin brechen.

## [3.15.0] - 2026-08-21

### Added

**`strict_code_gate.infrastructure_dirs` — Infrastruktur-Verzeichnisse konfigurierbar**

Projekte, die Hooks oder Agenten ausserhalb von `.claude/` ablegen, koennen diese Pfade jetzt
als Infrastruktur deklarieren; Aenderungen daran verlangen dann einen Override-Token. Die
Liste ERGAENZT die eingebauten Defaults — `.claude/hooks/` und `.claude/agents/` bleiben in
jedem Fall geschuetzt und sind per Config nicht abwaehlbar.

### Fixed

**Fast-Track-Wartung an `core/hooks/` ist wieder ueber Edit/Write moeglich (Issue #115)**

Im Framework-Repo liegen die Hook-Quellen unter `core/hooks/`, in Konsumenten-Projekten
dieselben Dateien unter `.claude/hooks/`. Nur der zweite Pfad stand in `INFRASTRUCTURE_DIRS`.
Ein Edit auf `core/hooks/workflow.py` fiel deshalb durch bis zum Block `No active workflow` —
einer Meldung ohne gangbaren Ausweg, obwohl Framework-Wartung laut Konvention bewusst ohne
Workflow laeuft. Agenten wichen daraufhin auf Bash (`sed`, Python-Heredoc) aus, wo kein Gate
greift: kein Schutz gewonnen, aber das Muster "Edit blockt, Bash geht" antrainiert.

- `edit_gate.py`: Neue Liste `FRAMEWORK_SOURCE_DIRS` (`core/hooks/`, `core/agents/`) greift
  ausschliesslich im Framework-Repo selbst — erkannt am Marker `.claude-plugin/plugin.json`
  mit `name: agent-os-openspec`. Bewusst getrennt von `INFRASTRUCTURE_DIRS`: `core/hooks/`
  ist zu generisch fuer eine globale Regel (z.B. React-Hooks unter `src/core/hooks/`), ein
  fremdes Plugin mit anderem Namen loest sie nicht aus.
- Damit greift der **bestehende** Override-Token statt eines neuen Bypass-Mechanismus: Der
  User tippt `override`, der Token gilt 1 h und steht auditierbar in
  `.claude/user_override_token.json`. Der regulaere Weg ist wieder der einfachste.
- Block-Meldung des Infrastruktur-Zweigs nennt jetzt den konkreten Ausweg und weist den
  Bash-Umweg ausdruecklich zurueck, statt nur `user must type 'override'` zu melden.
- Neu konfigurierbar: `strict_code_gate.infrastructure_dirs` **ergaenzt** die eingebauten
  Defaults fuer Projekte, die Hooks ausserhalb von `.claude/` ablegen. Die Defaults lassen
  sich darueber nicht abwaehlen — `.claude/hooks/` bleibt in jedem Fall geschuetzt.
- `CLAUDE.md`: Die Fast-Track-Konvention nennt die Ausnahme jetzt ausdruecklich.
- Tests: `tests/test_edit_gate_framework_source_115.py` (8 Faelle, inkl. Regressionsschutz
  fuer Konsumenten-Projekte und fremde Plugin-Marker).

Nicht Teil dieser Aenderung: `bash_gate.py` erkennt weiterhin keine Schreibzugriffe auf
geschuetzte Dateien per Shell. Eine solche Pruefung ist prinzipiell unvollstaendig und wuerde
falsche Sicherheit erzeugen; siehe die Notiz in #115.

## [3.14.0] - 2026-08-21

### Changed

**`/clear`-Checkpoint belegt die Sicherungslage, statt sie zu behaupten (Issue #107)**

Die mit #103 eingefuehrten Checkpoints behaupteten pauschal, der State liege "sicher auf der
Platte" — ohne zu zeigen WAS gesichert ist, und ohne den Fall zu kennen, dass gerade nichts
gesichert ist. Die Abstufung hing zudem an der Kontextgroesse ("_Bei kleinem Kontext optional_")
statt an der Sicherungslage: Ein `/clear` bei kleinem Kontext verliert eine ungesicherte
Erkenntnis genauso.

- `10-context.md`, `20-analyse.md`, `30-write-spec.md`, `40-tdd-red.md`, `50-implement.md`:
  Der `/clear`-Block nennt jetzt jede sichernde Datei mit Pfad und Inhalt und gibt ein
  ausdrueckliches Verdikt — `/clear` ist jetzt gefahrlos` bzw. `/clear` jetzt NICHT` mit dem
  konkreten Sicherungsschritt. Struktur und Wortlaut sind ueber alle fuenf Dateien identisch.
- Vorbedingungs-Pruefung ergaenzt: Das Positiv-Verdikt darf nur erscheinen, wenn die Phase im
  State geschrieben ist, alle Ergebnisdateien auf der Platte liegen und keine fuer den
  Folgeschritt noetige Erkenntnis nur im Gespraechsverlauf steht. Ab Phase 5 kommen die
  registrierten RED-Artefakte und der saubere Commit-Stand dazu.
- Trennung von Anweisung und Ausgabe: Die Pruefliste steht in einem eigenen Abschnitt
  `### Checkpoint pruefen (Anweisung an dich — nicht ausgeben)` oberhalb der beiden
  Ausgabe-Vorlagen (`### Ausgabe A/B`). Die Vorlagen enthalten nur noch Text, der woertlich an
  den User geht — vorher standen Meta-Zeilen wie "Positiv-Block (alle Vorbedingungen
  erfuellt):" mitten im auszugebenden Bereich und waeren mit ausgedruckt worden.
- Keine Commit-Vorbedingung in Phase 1-3: `/clear` loescht den Gespraechsverlauf, nicht das
  Arbeitsverzeichnis. Diese Phasen committen nichts, ihre Ergebnisdatei ist per Definition
  uncommitted — als Vorbedingung formuliert waere sie dort immer verletzt und der Warnblock
  wuerde ausnahmslos feuern. Aus demselben Grund entfaellt dort der Punkt "Ab Phase 5: alle
  RED-Artefakte registriert", der in Phase 1-3 nie zutrifft. In `40-tdd-red.md` und
  `50-implement.md` bleiben beide Punkte stehen.
- Der Zusatz "_Bei kleinem Kontext optional_" entfaellt ersatzlos.
- `60-validate.md` bekommt bewusst keinen Checkpoint — dort folgt der Commit in derselben
  Sitzung, ein `/clear` dazwischen waere schaedlich.
- Neu: `tests/test_clear_checkpoint_blocks.py` (45 Tests) sichert Vorhandensein der Bloecke,
  die Vorbedingungs-Liste je Phase, die Abwesenheit von Meta-Anweisungen in den
  Ausgabe-Vorlagen, die Uebereinstimmung von genannter und tatsaechlich gesetzter Phase, das
  ueber alle fuenf Dateien identische Struktur-Geruest und die Abwesenheit der
  Alt-Formulierungen ab.

### Fixed

**AC-Bullet-Erkennung uebersah das Scheiben-Label-Format (PR #102)**

`extract_ac_entries()` in `hook_utils.py` verlangte eine Ziffer direkt nach `AC-` und uebersah
damit die Nummerierung mehrteiliger Epics (`AC-S6-1` = Scheibe 6, AC 1) vollstaendig. Folge:
`edit_gate.py` blockte in betroffenen Projekten jeden Produktivcode-Edit mit
"has no AC-N entries", obwohl die Spec gueltige AC-Bullets enthielt.

Der Praefix ist optional (`AC-(?:[A-Za-z0-9]+-)?\d+`) — alle bisherigen Formate (`AC-1`,
`**AC-1**:`, `AC-8 (praezisiert):`, ohne Bold) werden unveraendert erkannt, ein Praefix
erfordert einen eigenen Bindestrich vor der Zahl. Gilt fuer die Bullet- und die
Split-Variante, also auch fuer `adversary_dialog.py`, das dieselbe Funktion nutzt.

## [3.13.0] - 2026-08-21

### Added

**Session-Register angereichert + `workflow.py sessions` (Issue #106)**

- `session_singleton_guard.py`: Der Registereintrag unter `.claude/session-locks/<session_id>.json`
  fuehrt jetzt zusaetzlich die optionalen Felder `agent_name`, `worktree`, `branch`, `workflow`,
  `issue` und `phase`. Neue lokale Helfer `_extract_worktree`, `_read_branch`,
  `_extract_issue_number`, `_read_workflow_phase`, `_harness_agent_name`, `_context_fields`.
  `agent_name` stammt als einziges Feld aus dem Harness-Register (`~/.claude/sessions/*.json`);
  alles andere kommt aus dem Guard-Payload bzw. dem Projekt-State. Alle Quellen sind einzeln
  try/except-gekapselt, die Branch-Ermittlung bleibt subprozessfrei (reines Dateilesen).
- `workflow.py sessions [--json]`: Neues Lesekommando, listet die Registereintraege des eigenen
  Projekts als Tabelle (Platzhalter `–` fuer fehlende optionale Felder) oder als JSON-Array.

### Fixed

**Heartbeat erreichte praktisch keine Session mehr (Issue #106)**

Der `last_seen`-Heartbeat in `_do_guard` stand hinter dem Worktree- und dem
Tool-Filter-Ausstieg. Seit der Worktree-Pflicht (v3.4.10) lief er dadurch faktisch nie:

- `cwd` blieb auf dem Stand des SessionStart eingefroren (Hauptverzeichnis statt Worktree).
- Dauerlaeufer-Sessions wurden nach `_STALE_SECONDS` (900s) faelschlich weggeraeumt, weil die
  gespeicherte `pid` die laengst beendete Hook-Shell ist und `last_seen` nie nachgefuehrt wurde.

Der Heartbeat laeuft jetzt direkt nach dem Session/cwd-Check und damit vor jedem Ausstiegspfad —
auch fuer lesende Tools (Read/Grep/Glob). Er ist auf 60s gethrottelt
(`_HEARTBEAT_THROTTLE_SECONDS`, ueberschreibbar per `OPENSPEC_HEARTBEAT_THROTTLE`) und schreibt
hoechstens einmal pro Guard-Aufruf. `agent_name` wird davon unabhaengig nachgezogen, solange das
Feld fehlt und die Session juenger als 60s ist (Race Condition: der Harness vergibt den Namen ca.
29 ms nach dem eigenen `register`); der Zeitdeckel verhindert Dauer-Scans im PreToolUse-Hot-Path.
Der Guard legt weiterhin niemals selbst einen Registereintrag an.

**`write-log` meldete durchlaufene Phasen als uebersprungen (Issue #111)**

Das Ausfuehrungsprotokoll listete `phase1_context` und `phase4_approved` unter `phases_skipped`,
obwohl beide regulaer durchlaufen wurden. `/90-retro` las diese Liste und empfahl dem User, sich
um Phasen zu kuemmern, die vollstaendig gelaufen waren. Zwei Ursachen:

- `cmd_write_log` baute die Menge der besuchten Phasen aus dem `to`-Feld von `phase_transitions`.
  Die Startphase eines Workflows taucht dort aber nur als `from` auf — `phase1_context` galt
  dadurch systematisch in JEDEM Workflow als uebersprungen. Die Menge kommt jetzt aus `phase_log`,
  das von jedem Codepfad gepflegt wird.
- Der Uebergang `phase3_spec -> phase4_approved` fehlte in `phase_transitions` komplett: Die
  Freigabe laeuft ueber `phase_listener.py`, das nur `_log_phase_transition()` rief, waehrend das
  Anhaengen an `phase_transitions` separat in `cmd_phase` steckte. Neue gemeinsame Helferfunktion
  `workflow.record_transition(data, target, trigger)` fuehrt beide Strukturen; `cmd_phase` und der
  Freigabe-Pfad im Listener nutzen sie. `phase_transitions` ist damit nicht laenger je nach
  Uebergangsart unterschiedlich vollstaendig — Nebeneffekt: die von `status` angezeigte Zahl der
  Phasenwechsel stimmt wieder.

Der Import im Listener bleibt bewusst try/except-gekapselt (eine Freigabe darf nicht an der
Protokollierung scheitern), meldet einen Fehler jetzt aber auf stderr statt ihn still zu
schlucken. Neue Tests: `tests/test_write_log_phases_111.py` (inkl. Gegenprobe, dass eine
tatsaechlich uebersprungene Phase weiterhin gemeldet wird).

### Changed

- `docs/specs/session-singleton-guard.md`: Neufassung auf den Ist-Stand. Die Spec beschrieb noch
  den urspruenglichen Warn-Modus mit `<PID>.lock`-Dateien am UserPromptSubmit-Hook.

**cwd-Kopplung des Session-Registers dokumentiert und getestet (Issue #109)**

Kein Verhaltenswechsel — `session_singleton_guard.py` und `hook_utils.py` bleiben unveraendert.
`workflow`, `phase` und `issue` leiten sich ueber `resolve_active_workflow()` aus dem Prozess-cwd
ab, waehrend `worktree` und `branch` aus dem uebergebenen `cwd`-Parameter stammen. Unter dem
Harness sind beide identisch (OS-cwd == Session-cwd); die Kopplung an dieses Verhalten wird
bewusst akzeptiert, statt die als alleinige Wahrheitsquelle markierte
`resolve_active_workflow()` fuer alle Aufrufer umzubauen.

- `docs/specs/session-singleton-guard.md`: Eintrag unter „Known Limitations" ergaenzt.
- `tests/test_session_register_cwd_coupling_109.py` (neu): nagelt die Annahme mit dem echten,
  ungemockten `resolve_active_workflow()` fest — uebereinstimmender und divergenter cwd. Diese
  Naht war bisher von keinem Test gedeckt, weil alle Bestandstests die Funktion wegmonkeypatchen.

## [3.12.0] - 2026-08-19

### Added

**Mehr `/clear`-Checkpoints zwischen Workflow-Phasen (Issue #103)**

Bisher gab es die `/clear`-Empfehlung samt Wiedereinstiegs-Logik nur zwischen Phase 5/6 und 6/7.
Der komplette Workflow-State (Phase, Spec, Artefakte, Verdict) liegt aber ab Phase 1 durchgehend
auf der Platte — jeder frueheren Phasengrenze fehlte nur die Anleitung dazu.

- `10-context.md`, `20-analyse.md`: `/clear`-Empfehlung am Phasenende ergaenzt.
- `30-write-spec.md`: `/clear`-Empfehlung nach Spec-Freigabe (vor `/40-tdd-red`) ergaenzt.
- `20-analyse.md`, `30-write-spec.md`, `40-tdd-red.md`: Wiedereinstiegs-Step-0
  (Workflow-Name per Issue-Nummer auflösen) neu ergaenzt — vorher nur ab `/50-implement` vorhanden.

### Fixed

**Wiedereinstiegs-Aktivierung nach `/clear` war nicht robust (Issue #103)**

Der bestehende Reentry-Block in `50-implement.md`/`60-validate.md` schlug `export
OPENSPEC_ACTIVE_WORKFLOW=<name>` vor. Zwei Probleme: Bash-Tool-Aufrufe teilen sich keinen
Shell-State (ein `export` in einem Call ist im naechsten bereits weg), und in Worktree-Sessions
ignoriert `resolve_active_workflow()` die Env-Var als Quelle ohnehin bewusst (Issue #58) — nur die
worktree-lokale `.claude/active_workflow`-Datei zaehlt. Alle Reentry-Bloecke rufen jetzt
`workflow.py switch <name>` gefolgt von `workflow.py status` als Pflicht-Verifikationsschritt auf
— `switch` schreibt die worktree-lokale Datei zuverlaessig, `status` bestaetigt Quelle und Stand.
Keine Aenderung an Hook-Logik, nur an den Command-Markdown-Dateien.

## [3.11.4] - 2026-08-10

Erstes veroeffentlichtes Release (Tag `agent-os-openspec--v3.11.4`). Enthaelt die nie separat
ausgelieferten Staende 3.11.2 (#96) und 3.11.3 (#90).

### Added

**Auslieferungsweg abgesichert (Issue #93)**

Dieses Repo ist gleichzeitig Arbeitsordner und Auslieferungsquelle. Ein Katalog mit
`source: "directory"` zeigt direkt auf den Entwicklungs-Checkout: `installLocation` ist der Ordner
selbst, es gibt keine Zwischenkopie, und eine Verzeichnis-Quelle kennt keinen Ref. Damit bestimmt
der gerade ausgecheckte Branch, was ein `claude plugin update` maschinenweit installiert —
ausgeliefert werden dabei die Gates, die in jedem Projekt jeden Commit pruefen. Gemessen am
2026-08-09: ein Arbeitsbranch mit einem ungemergten Commit vor `main` und unversionierten Dateien,
waehrend eine zweite Sitzung im selben Ordner arbeitete.

- **`scripts/release_check.py`** — bricht ab, bevor ein Tag auf einen ungeeigneten Stand gesetzt
  wird: nicht auf `main`, Arbeitsbaum unsauber (inkl. unversionierter Dateien), nicht synchron mit
  `origin/main`, `plugin.json` und oberster CHANGELOG-Eintrag uneinig, Tag bereits vergeben. Ein
  offener `[Unreleased]`-Block gilt bewusst als nicht releasefaehig. Optionaler Testlauf
  (`--no-tests` ueberspringt ihn). 15 Tests gegen echte Git-Repos.
- **`.github/workflows/release.yml`** — veroeffentlicht automatisch, sobald eine neue Version auf
  `main` liegt: Vorbedingungen pruefen, Tag `{plugin-name}--v{version}` setzen, GitHub-Release mit
  dem CHANGELOG-Abschnitt dieser Version als Text. Idempotent — ist die Version bereits getaggt,
  endet der Lauf gruen und tut nichts. Damit ist der Versions-Bump in `plugin.json` die einzige
  Handlung, die ein Release ausloest. Begruendung: das Tag von Hand zu setzen ist genau der
  Schritt, der liegen bleibt — Gregor lief auf 3.10.2, waehrend `main` schon 3.11.1 war.
  `release_check.py --notes` / `--tag` liefern dem Workflow die Werte, sodass Release-Notiz und
  CHANGELOG nicht auseinanderlaufen koennen.
- **README-Abschnitt „Releasing"** — dokumentiert die bisher nirgends festgehaltene Kopplung und
  schreibt die GitHub-Quelle mit Ref-Pin vor
  (`claude plugin marketplace add henemm/agent-os-openspec@main`).

Der Ref-Pin ersetzt den im Issue vorgeschlagenen zweiten Nur-Lese-Klon: Claude Code legt bei
Git-Quellen selbst eine Zwischenkopie an, der Ref ist ueber `marketplace list --json` nachpruefbar,
und es gibt keinen zweiten Arbeitsordner zu pflegen. Die im Issue offene Frage nach privaten Repos
entfaellt — das Repository ist oeffentlich, lediglich der Katalog heisst `henemm-private`.

## [3.11.3] - 2026-08-10

### Fixed

**Freigabe-Stichwort wurde still verworfen, wenn die Phase nicht passte (Issue #90)**

`phase_listener.py` erkannte eine gueltige Freigabe-Phrase korrekt, verwarf sie aber ohne jede
Ausgabe, wenn der Workflow nicht in `phase3_spec` stand — es gab schlicht keinen `else`-Zweig.
Weder Nutzer noch Modell erfuhren davon. Der spaetere Phasenwechsel meldete dann
`Spec not approved — user must say 'approved'`: eine falsche Ursache (es *gab* eine Freigabe) und
ein fest verdrahtetes Stichwort, das im Projekt gar nicht konfiguriert war. Die Kette endete
verlaesslich im Anti-Pattern `set-field spec_approved true` — ein Gate, dessen einziger sauberer
Weg unsichtbar scheitert, erzieht zum Umgehen. Gemessen in `gregor_zwanzig` mit Plugin 3.10.2:
Der PO antwortete `Go` (dort an erster Stelle konfiguriert) waehrend `phase1_context`.

Behoben in drei Teilen:

- **Verworfene Stichworte werden gemeldet.** Passt die Phase nicht, erscheint
  `WARNUNG: Freigabe-Stichwort erkannt, aber Workflow steht in '<phase>'; Freigabe wirkt nur in
  phase3_spec.` — mit beiden Phasen im Text und dem ausdruecklichen Hinweis, die Phase nachzuziehen
  statt `spec_approved` von Hand zu setzen. Ist die Spec bereits freigegeben, erscheint ein
  entsprechender Hinweis statt Schweigen.
- **Dieselbe Luecke im GREEN-Zweig** (`phase6_implement`/`phase6b_adversary`) ist mitbehoben; sie
  war baugleich still. Ueberlappende Phrasen-Sets erzeugen dabei keine Falschmeldung: hat dieselbe
  Nachricht ueber das jeweils andere Gate regulaer gewirkt, entfaellt die Warnung (im Fundprojekt
  ist `go` Freigabe- *und* GREEN-Phrase).
- **Die Blockade-Meldung kommt aus der Konfiguration.** Statt des hartkodierten `'approved'` nennt
  `_validate_transition()` jetzt die tatsaechlich geltenden `approval_phrases` (via des bereits
  vorhandenen `config_loader.get_approval_phrases()`) und zusaetzlich die Phasenbindung, die
  eigentliche Falle. Beide Vorkommen (Normal- und `feature-fast`-Zweig) sind umgestellt.

### Added

**`workflow.green_phrases` konfigurierbar (Nebenbefund aus Issue #90)**

`approval`, `stop`, `continue` und `override` waren ueber `openspec.yaml` konfigurierbar, das
GREEN-Set als einziges nicht — ein Projekt konnte sein Freigabewort fuer die Spec anpassen, das
fuer GREEN jedoch nicht. Neu: `workflow.green_phrases`, Default unveraendert
(`go`, `green ok`, `tests ok`, `gruen ok`). In `config.yaml` und `docs/WORKFLOW_GUIDE.md`
dokumentiert, jeweils mit der Phase, in der das Set wirkt.

Nicht umgesetzt: der als „erwaegenswert" markierte Vorschlag, eine verfrueht eingetroffene Freigabe
als `pending_approval` vorzumerken. Das ist eine Produktentscheidung — ob ein `go` aus
`phase1_context` beim Eintritt in `phase3_spec` noch als Willenserklaerung gelten soll —, keine
Fehlerbehebung, und der Issue selbst haelt fest, dass sie Teil 1 nicht ersetzt.

## [3.11.2] - 2026-08-10

### Fixed

**LoC-Gate mass in Worktree-Sitzungen das Hauptrepo — Limit griff dort nie (Issue #96)**

`_check_loc_delta()` in `core/hooks/edit_gate.py` fuehrte `git diff HEAD --numstat` mit
`cwd=find_project_root()` aus. `find_project_root()` loest Git-Worktrees **absichtlich** auf den
Hauptrepo-Root auf — richtig fuer geteilte Zustandsdateien (`.claude/workflows/*.json`), falsch
fuer eine Messung am Arbeitsbaum: lief die Sitzung in einem Worktree, wurde ein anderer, in der
Regel sauberer Baum gemessen. Das Delta war konstant `+0`, das Limit griff nie (fail-open, ohne
Fehlermeldung — das Gate meldete nicht falsch, es meldete nichts). Gemessen in `gregor_zwanzig`,
Worktree `intake-1555`: 764 hinzugefuegte Testzeilen bei Grenze 500, gemeldet `+0`, kein einziger
Schreibvorgang blockiert. In Setups, in denen ein Session-Waechter Worktrees erzwingt, lief das
Limit damit dauerhaft leer. Dieselbe Wurzelaufloesung erzeugte die Gegenrichtung — Fehlalarme,
wenn aus dem Worktree fremdes Delta des Hauptrepos der eigenen Arbeit zugeschrieben wurde.

Die beiden Zwecke der Wurzelaufloesung sind jetzt getrennt:

- **Zustandsablage** (Workflow-JSON, Artefakt-Register) → weiterhin `find_project_root()`,
  also Hauptrepo, unveraendert. Das im Worktree gemessene Delta wird nach wie vor in den
  geteilten State im Hauptrepo geschrieben (`loc_delta_current`, `loc_delta_test_current`).
- **Messungen am Arbeitsbaum** (`git diff`) → neu `hook_utils.find_worktree_root()`, mit
  Rueckfall auf `find_project_root()` in Hauptrepo-Sitzungen.

`find_worktree_root()` ist die dokumentierte, oeffentliche Entsprechung zum bereits vorhandenen
`_find_worktree_root()` (genutzt seit Issue #58 in `resolve_active_workflow()` und seit
Issue #1478 in `tdd_enforcement`). Das private Symbol bleibt als Implementierung und
Test-Injektionspunkt erhalten — bestehende Tests, die es monkeypatchen, laufen unveraendert.

Regressionstest `tests/test_loc_gate_worktree_root_96.py`: echte Repos, echter `git worktree add`,
echtes `git diff` — kein gemocktes numstat. Deckt beide Richtungen ab (Worktree ueber Limit /
Hauptrepo ueber Limit), den Produktiv-Test-Split aus #94 im Worktree, das Override-Feld und die
Trennung Messung/State.

Verhaltensaenderung: In Worktree-Sitzungen greift das LoC-Limit ab dieser Version tatsaechlich.
Projekte, die dort bisher unbemerkt darueber lagen, sehen nun Blockaden — regulaerer Weg bleibt
`workflow.py set-field loc_limit_override <N>` bzw. `test_loc_limit_override <N>`.

## [3.11.1] - 2026-08-09

### Fixed

**LoC-Limit-Gate zaehlte Aenderungs-Churn statt Risiko (Issue #94)**

`_check_loc_delta()` in `core/hooks/edit_gate.py` summierte bisher `added + deleted`
Zeilen aus `git diff --numstat` gegen ein einziges Limit (`max_loc_delta`, Default 250) —
das bestrafte reine Umbenennungen/Verschiebungen doppelt (1 Zeile geloescht + 1 Zeile neu
zaehlte als 2) und behandelte Testcode genauso streng wie Produktivcode. Ergebnis:
Fehlalarme bei Sessions mit umfangreichen, aber risikoarmen Test-Ergaenzungen.

Jetzt zaehlt nur noch `added` (Umbenennungen zaehlen 1x statt 2x), und Test- und
Produktivcode werden getrennt gegen eigene Schwellwerte geprueft: `max_loc_delta`
(unveraendert 250) fuer Produktivcode, neu `max_test_loc_delta` (Default 500) fuer Code
in Pfaden, die `scope_guard.test_path_patterns` matchen (eingebaute Defaults fuer
`tests/`, `test_*.py`, `*_test.py`, `__tests__/`, `*.test.[jt]sx?`, `*.spec.[jt]sx?` —
konfigurierbar, kein Config-Update noetig). Neues Override-Feld
`test_loc_limit_override` analog zu `loc_limit_override`; die Blockade-Meldung weist
beide Buckets getrennt aus (`Produktiv X/250, Tests Y/500`). Neues Status-Feld
`loc_delta_test_current` in der Workflow-JSON.

Details: `openspec/changes/feat-94-loc-limit-risk/specs/scope-guard/spec.md`.

## [3.11.0] - 2026-08-09

### Fixed

**`workflow.py complete` aus worktree-isolierten Sessions nicht ausführbar (Issue gregor_zwanzig#1478)**

Der letzte Buchungsschritt eines Workflows war aus jeder worktree-isolierten Claude-Code-Sitzung
heraus blockiert: der Worktree-Wächter des Harness liest das Wort `complete` als bash-Builtin
(programmierbare Vervollständigung) und weist die gesamte Kommandozeile ab — unabhängig vom
vorangestellten Pfad. Gemessen: schon `echo complete` wird blockiert, `echo finish` läuft durch.
Root Cause liegt im Claude-Code-Harness und ist wie schon bei Issue #87 nicht im Framework
korrigierbar; betroffene Sessions konnten ihren Workflow überhaupt nicht abschließen.

Mitigation innerhalb des Frameworks: `COMMANDS` kennt zusätzlich den gleichwertigen
Unterbefehlsnamen `finish`, der auf dieselbe `cmd_complete`-Funktion zeigt. Kein Logikcode
ändert sich. `complete` bleibt unverändert und dauerhaft gültig — Rückwärtskompatibilität für
laufende Sitzungen und fremde Projekt-Dokus, die den alten Namen noch verwenden. Sämtliche
Aufrufstellen in Commands, Setup und Doku sind auf `finish` umgestellt. Additiv, daher MINOR;
kein Verhaltensbruch für bestehende Installationen.

Nicht behoben: die Wächter-Kollision selbst und weitere denkbare Builtin-Namen (`test`, `type`,
`read`) sind damit nicht pauschal ausgeschlossen, nur der konkret gemeldete Fall.

## [3.10.2] - 2026-08-05

### Fixed

**Global generierte Kurz-Alias-Commands shadowen Projekt-eigene Commands (Issue #87)**

`setup.py ~ --command-aliases` (bisher als bevorzugter Weg empfohlen, siehe README/CLAUDE.md)
schreibt für die 7 `disable-model-invocation: true`-Skills (`40-tdd-red`, `50-implement`,
`60-validate`, `70-deploy`, `80-workflow`, `81-add-artifact`, `99-reset`) den vollen
Alias-Inhalt nach `~/.claude/commands/<name>.md`. Live in `henemm/gregor_zwanzig` bestätigt:
`/70-deploy` lud dort den generischen globalen Alias statt der echten, unmarkierten
projekteigenen `.claude/commands/70-deploy.md` — Claude Code löst die Namenskollision
zwischen User- und Projekt-Scope mit **User-Scope gewinnt** auf, obwohl die Dokumentation
Projekt-Scope als vorrangig beschreibt. Root Cause liegt im Claude-Code-Harness und ist
nicht im Framework korrigierbar.

Mitigation innerhalb des Frameworks: `generate_command_aliases()` gibt jetzt eine explizite
Laufzeit-Warnung aus, sobald `project_path` auf `Path.home()` auflöst und mindestens einer
der 7 Volltext-Aliase betroffen ist. CLI-Hilfe (`--help`) und `CLAUDE.md` empfehlen den
Pro-Projekt-Lauf jetzt als Standard statt des globalen Laufs; der globale Lauf bleibt möglich,
aber nur noch mit explizitem Hinweis auf das Kollisionsrisiko. `docs/specs/short-command-aliases.md`
dokumentiert den bestätigten Befund unter Known Limitations. Kein Verhaltensbruch für bestehende
Installationen ohne kollidierende Projekt-Commands.

## [3.10.1] - 2026-08-04

Nachversionierung des direkt auf `main` gelandeten Fixes `5f2c17e` (Refs:
gregor_zwanzig#1431) — kein neuer Code, nur Release-Hygiene: CHANGELOG-Eintrag
und Versions-Bump gemäß Repo-Konvention.

### Fixed

**bash_gate: Gate-Erkennung tokenbasiert — git-Aufrufform umgeht keine Prüfung mehr**

- Die Gates entschieden per Teilstring (`"git commit" in command`), ob sie
  überhaupt prüfen. Jede git-Form mit Optionen zwischen `git` und Unterbefehl
  (`git -C /pfad commit`, `git -c k=v commit`, `git --no-pager commit`) umging
  sie still — am schwersten wog der Fast Path in `bash_gate.py`, der bei
  `startswith("git ")` sofort erlaubte, BEVOR Secrets-Guard, Credential-Prüfung
  und Commit-Gates liefen.
- Entscheidungsfrage umgedreht: nicht "erkenne ich einen Aufruf?", sondern
  "bin ich sicher, dass hier KEINER drinsteckt?" — Zerlegung findet den Aufruf
  → prüfen; Zerlegung sauber ohne Fund → durchlassen (behebt Fehlalarme bei
  bloßer Erwähnung im Freitext); Lexer gescheitert → Teilstring als
  Untergrenze, prüfen.
- Fast Path greift nur noch, wenn JEDES Kommando-Segment ein git-Aufruf ist —
  ein an `git status` angehängtes `touch` auf Freigabe-Marker unter `.claude/`
  kann sich keine Nutzer-Freigabe mehr erschleichen.
- Neue geteilte Tokenizer-Helfer in `hook_utils.py`; Regressionstests in
  `tests/test_git_invocation_detection.py` (Suite: 455 passed).

## [3.10.0] - 2026-08-04

Sammelrelease gegen fünf False-Positive-Klassen der Gates (#64, #73, #75, #76, #79)
und die Verdict-Pipeline (#77, #82). Gemeinsame Wurzeln: (1) Substring-Muster ohne
Wortgrenze/Token-Kontext auf Freitext angewandt, (2) Ausgabe-Parser an eine einzige
beobachtete Formatausprägung gebunden, (3) Duplikat-Drift zwischen Zwillings-
Implementierungen. Fehlerrichtung aller Fixes: blockierend bleibt blockierend, wo
echte Schreibziele/Geheimnisse/Fehler im Spiel sind — nur Freitext und legitime
Formate kommen durch.

### Fixed

**qa_gate/tdd_enforcement: Parser lesen reale Runner-Formate (#73, #76, #79)**

- pytest-Summenzeilen mit Laufzeit ≥ 60s (`in 68.29s (0:01:08)`) werden erkannt —
  das Laufzeit-Suffix ist jetzt als Folge statt als Entweder-oder modelliert (#79).
- Playwright-Klammer-Dauern in allen real genutzten Einheiten (`ms`/`s`/`m`/`h`,
  z.B. `39 passed (1.5m)`) werden erkannt; Prosa mit Klammer (`5 passed (siehe
  oben)`) bleibt abgewiesen (#76).
- go-test-Ausgaben (`--- PASS:`/`--- FAIL:`, `ok <pkg> <dauer>`) haben einen
  eigenen Auswertungszweig; TAP-Zeilen (`ok 1 - …`) können NICHT als Go-Paketzeile
  durchgehen — die Dauer-/Cache-Pflicht im Paketmuster schließt den False-Pass aus
  (#76, Kommentar).
- tdd_enforcement strippt TAP-Summary-Zeilen (`# todo 0` etc.) vor der
  Platzhalter-Prüfung — node-`--test`-RED-Artefakte gelten nicht mehr als
  "gefälscht"; die Fehler-Evidenz-Prüfung läuft weiter auf dem Original (#73).

**bash_gate/secrets_guard: Freitext ist keine Datei-Referenz (#64, #75)**

- `WRITE_INDICATORS` mit Wortgrenze: "Langform ", "Plattform " in Issue-Bodies
  sind keine Schreib-Indikatoren mehr (#64).
- Der Protected-Pfad-Scan läuft token-basiert mit Freitext-Flag-Ausnahme
  (-m/--body/--title/-F) — dieselbe Logik wie der Secrets-Fix #53; nested
  shell/eval fällt weiter konservativ auf den Roh-Scan zurück (#64).
- Heredoc-Bodies sind stdin-DATEN und werden vor den Muster-Scans entfernt
  (`hook_utils.strip_heredoc_bodies()`, POSIX-genaue Terminator-Erkennung).
  Interpreter-Heredocs (python/sh/node/… auf der Öffner-Zeile) bleiben
  ungestrippt; Schreibziele stehen auf der Öffner-Zeile und bleiben sichtbar;
  der Hardcoded-Credentials-Scan läuft weiter auf dem vollen Text (#64/#75).
- Secrets-Muster vereinheitlicht: EINE geteilte Quelle in `hook_utils`
  (`private[_.]key`, `[_.]secret\.`) für bash_gate UND secrets_guard. Die alten
  bash_gate-Breitmuster `_key`/`_secret` blockierten Befehle wegen bloßer
  Dateinamen (`tests/test_secret_egress_guard.py`); ein Drift-Guard-Test
  verhindert das Wiederauseinanderlaufen (#75).

**Verdict-Pipeline: Gate und Validator sprechen dieselbe Sprache (#77)**

- `adversary_dialog` akzeptiert das dokumentierte Vokabular und Format des
  `implementation-validator`: `HOLDS` als Synonym für `VERIFIED`, das Verdict
  einzeilig (`## Verdict: X`) und als `VERDICT: X`-Zeile, `Status: CONFIRMED`-
  Confirmation-Blöcke als Checklisten-Fallback (Checkboxen bleiben maßgeblich,
  wenn vorhanden). Alle Formen fence-bereinigt und zeilenanfangs-verankert;
  bei mehreren Verdicts zählt weiterhin das letzte.
- `validate_dialog_artifact_ex()` klassifiziert Fehlschläge als `content`
  (BROKEN-Verdict, offene Punkte) vs. `format` (unbekanntes Vokabular, fehlende
  Marker, Alter); die 2-Tupel-API bleibt rückwärtskompatibel.
- qa_gate persistiert bei reinen FORMfehlern kein `BROKEN` mehr — vorher wurde
  `Unbekanntes Verdict: 'HOLDS'` als BROKEN in den Workflow-State geschrieben
  und machte ein positives Urteil zum inhaltlichen Fehlschlag.
- `implementation-validator.md` nutzt das Tri-State-Vokabular
  VERIFIED/BROKEN/AMBIGUOUS; HOLDS bleibt gate-seitig als Legacy-Synonym gültig.

**post_bash: automatische Verdict-Erkennung war funktionslos (Neubefund aus #77/#82-Analyse)**

- stdout kommt im PostToolUse-Payload unter `tool_response`, nicht `tool_input` —
  der bisherige Zugriff war IMMER leer, die in CLAUDE.md dokumentierte
  automatische Verdict-Setzung feuerte nie. Jetzt wird `tool_response`
  (dict/str, `stdout`/`output`) gelesen, mit Legacy-Fallback auf `tool_input`.
- Fail-Guard ergänzt: bei Fehler-Evidenz im Output (`2 failed, 3 passed`,
  `--- FAIL:`, `** TEST FAILED **`) wird NIE automatisch VERIFIED gesetzt —
  das alte `passed`-Substring-Muster hätte gemischte Läufe false-gepasst.

### Added

**workflow.py `abandon` — ehrlicher Abbruch für Workflows ohne Prüfgegenstand (#82)**

- `workflow.py abandon --reason "<text>"`: archiviert mit Status `abandoned`
  (nicht `complete`), Pflicht-Begründung, Phase bleibt unverändert — sichtbar
  bleibt, dass KEIN Nachweis geführt wurde. Beseitigt den bisher einzigen
  Ausweg (Typ-Umklassifizierung, um das Adversary-Gate loszuwerden).
  `complete` bleibt unverändert streng. `retro-list` zeigt "abgebrochen".
- Statusmeldung entschärft: "kein aktiver Workflow" nach einem Abschluss ist
  der GEWOLLTE Zustand — kein `FATAL` mehr, und der `switch`-Hinweis kommt nur
  noch, wenn der veraltete `.active`-Symlink auf einen NICHT archivierten
  Workflow zeigt (vorher: Empfehlung, den gerade archivierten Workflow zu
  reaktivieren).

## [3.9.4] - 2026-07-24

### Fixed

**Worktree-Identitäts-Kaperung: eingefrorene `OPENSPEC_ACTIVE_WORKFLOW`-Env-Var als Quelle im Worktree entfernt (Issue #58)**

`core/hooks/hook_utils.py::resolve_active_workflow()` erlaubte in einer Worktree-Session, dass die
bei Session-Start eingefrorene `OPENSPEC_ACTIVE_WORKFLOW`-Env-Var (Priorität 3) den aktiven Workflow
bestimmt, sobald ihr Wert auf *irgendeine* existierende `workflows/<name>.json` zeigte. Da alle
Workflow-JSONs im geteilten Hauptrepo-Verzeichnis (`{main_repo}/.claude/workflows/`) liegen, bestand
der Wert einer *fremden* parallelen Session diese `_workflow_file_exists()`-Prüfung und die fremde
Workflow-Identität wurde übernommen — mit realem False-Block (`tdd_enforcement.py` blockte einen
legitimen Write mit dem Phase-/Artefaktzustand eines fremden Workflows) und symmetrischem
False-Pass-Risiko (Consumer-Beleg: reproduziert in henemm/gregor_zwanzig, Plugin 3.9.3).

- Im **Worktree-Zweig** von `resolve_active_workflow()` entfällt die Env-Var als Auflösungsquelle:
  Sind Prio 1 (worktree-lokale `active_workflow`-Datei) und Prio 2 (worktree-`settings.local.json`
  env) beide leer, liefert die Auflösung `("", "none")` statt auf die eingefrorene Env
  zurückzufallen.
- **Kein Verlust an legitimem Verhalten:** Der dokumentierte Ablauf (`workflow.py start`) schreibt
  einen aktiven Workflow immer worktree-lokal (Prio 1 + 2); die eingefrorene Env ist im Worktree nur
  ein Startzeit-Schnappschuss der launchenden Session.
- **Main-Repo-Zweig unverändert:** In einer Nicht-Worktree-Session bleibt die Env-Var Priorität 3
  (Rückwärtskompatibilität für Single-Session-Projekte).
- Kein neues Persistenzfeld, keine Migration — verworfen wurde bewusst der Ownership-Feld-Ansatz
  (neues `worktree`-Feld im Workflow-JSON), der für bestehende Workflows ohnehin auf dasselbe sichere
  „nicht vertrauen" hinausläuft, bei mehr Code und Migrationsaufwand.
- Tests: `tests/test_workflow_resolution_consolidation.py` um 6 Fälle erweitert (fremde Env wird
  ignoriert — `resolve`/`fast`/`_read_active`; Datei schlägt Env; Settings schlagen Env;
  Main-Repo-Env bleibt gültig). Alle bestehenden Tests unverändert grün.

## [3.9.3] - 2026-07-17

### Fixed

**qa_gate: pytest-Erfolgsmeldung `0 failed` wurde als Fehlschlag gewertet (Issue #71)**

Der pytest-Zweig in `core/hooks/qa_gate.py::validate_test_output()` scannte mit zwei naiven
globalen Regexes (`(\d+) passed` / `(\d+) failed`) über den *gesamten* Testausgabe-Text und
prüfte den Fehler-Treffer nur auf Truthiness statt auf `> 0`. Beide Fehler zusammen kippten eine
vollständig grüne Suite wie `754 passed, 0 failed, 3 skipped` in die widersprüchliche Blockmeldung
`Tests FAILED: 0 failed`. Dieselbe naive Ganztext-Scan-Fehlerklasse wie die in 3.9.2 behobenen
Fälle (Consumer-Tracker: henemm/gregor_zwanzig#1281).

- Neue Hilfsfunktion `_find_pytest_summary_line()` bindet die Erkennung **zeilenweise** an die
  echte pytest-Summary-Zeile (Liste aus `<N> <status>`-Tokens, optional `=`-gerahmt, optional mit
  `in X.Ys`-Suffix); bei mehreren Summary-Zeilen gewinnt die letzte.
- Der Fehler-Treffer wird jetzt auf `int(...) > 0` geprüft — `0 failed` in der echten Summary-Zeile
  wird korrekt als Erfolg gewertet, `N failed` mit `N > 0` blockt weiterhin.
- **In RED bewiesener False-PASS-Fall:** Zuvor wurde ein irgendwo im Text zitiertes `N passed`
  (z.B. eine Prosa-/Log-Zeile `Fremdes Tool meldete 10 passed`) ohne echte Summary-Zeile
  fälschlich als bestanden gewertet. Jetzt wird eine solche Fundstelle ignoriert und der Fallback
  (`Could not determine test result.`) greift.
- Der node/Go-TAP-Zweig (`Executed N tests, with M failures`) bleibt unverändert — er hatte die
  `> 0`-Prüfung bereits und ist von diesem Doppel-Fehler nicht betroffen.

## [3.9.2] - 2026-07-17

### Fixed

**Gate-Parsing: section-gebundener AC-Scan, Repo-Scoping, Worktree-Spec-Auflösung, letzter Verdict-Block (Issues #60, #69)**

Zwei naive globale Regex-Scans über strukturierte Markdown-Artefakte wurden behoben und die
AC-Erkennung in eine einzige geteilte Funktion konsolidiert (Consumer-Tracker:
henemm/gregor_zwanzig#1295).

- **#60 — `edit_gate.py` AC-Längencheck matchte Prosa:** Der Check scannte mit
  `re.finditer(r'\bAC-\d+[:\s]+(.*)', content)` die *gesamte* Spec-Datei. Jede AC-Erwähnung im
  Fließtext, in Tabellenzellen oder als Querverweis erzeugte einen kurzen Rest-Text unter der
  30-Zeichen-Schwelle und blockierte fälschlich. Der Check nutzt jetzt die neue geteilte
  Funktion `hook_utils.extract_ac_entries()`, die AC-N-Bullets **section-gebunden** innerhalb
  der `## Acceptance Criteria`-Section extrahiert (Label + Beschreibungstext getrennt, inkl.
  Soft-Wrap-Merge und Sub-Bullet-Ausschluss). `adversary_dialog.py::parse_spec_expected_behavior()`
  nutzt für den AC-Teil dieselbe Funktion — die section-gebundene Bullet-Erkennung existiert
  damit nur noch an einer Stelle.
- **Repo-Pfad-Scoping:** Liegt der Zielpfad eines Edits außerhalb von Haupt- und
  Worktree-Wurzel, greift der AC-Check nicht mehr, unabhängig vom Workflow-Status.
- **Worktree-Spec-Auflösung (Verhaltenswechsel — Gate strenger):** Existiert die referenzierte
  Spec-Datei nur im aktuellen Worktree (nicht im Hauptrepo), wird sie jetzt gefunden und
  inhaltlich geprüft, statt den Check stillschweigend zu überspringen (Vorbild: `_is_stop_locked()`).
  Worktree gewinnt vor Hauptrepo. Bewusste, dokumentierte Verschärfung: Worktree-Specs, die nie
  nach `main` gespiegelt werden, wurden bisher nie geprüft.
- **#69 — `adversary_dialog.py::validate_dialog_artifact()` las den ersten statt den letzten
  Verdict-Block:** `re.search` lieferte bei mehreren `## Verdict`-Blöcken (Fix-Loop-Runden)
  immer den ersten, veralteten Block. Ausgewertet wird jetzt der letzte
  (`re.finditer(...)[-1]`).
- **Struktur-Scans fence- und zeilenanfangs-bewusst (Härtung aus 8 Adversary-Runden,
  Findings F001–F007):** In Codeblöcken *zitierte* Strukturzeilen (`## Verdict`, `### Runde`,
  `- [x]`) zählten als echte Struktur — ein zitiertes VERIFIED-Beispiel konnte ein echtes
  finales BROKEN überschreiben (False-Pass). `validate_dialog_artifact()` blendet Fenced-Code-
  Blöcke jetzt vor allen Struktur-Checks aus; die Fence-Erkennung implementiert die
  CommonMark-Regeln vollständig (Backtick-/Tilde-Fences, Marker-Typ- und Längen-Bindung beim
  Schließen, Info-String-Regeln inkl. Backtick-Verbot bei Backtick-Fences, Einrückung 0–3
  Spaces, unbalancierte Fence fail-safe) — dokumentiert als Bedingungsmatrix C1–C10 im
  Docstring von `_strip_fenced_code_blocks()`. Alle Struktur-Regexe sind zudem mit `(?m)^` am
  Zeilenanfang verankert.

## [3.9.1] - 2026-07-10

### Fixed

**README.md und CLAUDE.md hinkten der tatsächlichen Hook-/Command-Struktur hinterher**

Beide Dokus listeten nur 4 Hooks und ein unvollständiges Slash-Command-Set (fehlten:
`00-intake`, `70-deploy`, `90-retro`, `99-reset`), obwohl `hooks/hooks.json` inzwischen
11 registrierte Hook-Skripte enthält (u.a. `session_singleton_guard.py`,
`worktree_write_guard.py`, `claude_md_protection.py`, `tdd_enforcement.py`,
`post_implementation_gate.py`, `edit_verify.py`, `secrets_guard.py` — zusätzlich zu den
4 Kern-Gates) und `core/commands/` 16 Slash-Commands enthält. Das Architektur-Diagramm in
CLAUDE.md nannte zudem noch die alten, unnummerierten Command-Dateinamen
(`context.md` statt `10-context.md` usw.). Beide Dateien wurden auf den Ist-Stand gebracht.

### Added

**Triage-Marker in Intake-Agenten (Issue #67)**

`bug-intake.md`, `bug-investigator.md` und `feature-planner.md` weisen jetzt in ihrem
`gh issue create`-Template darauf hin, dass die erste Body-Zeile einen `[triage:x]`-Marker
tragen muss (`a` = nutzersichtbares Fehlverhalten, `b` = Datenverlust-/Sicherheitsrisiko,
`c` = fälschlich blockierendes Gate, `po` = PO-Auftrag). Hintergrund: gregor_zwanzig
erzwingt diese Marker projektseitig per Nebenbefund-Gate (Analyse: 36% aller Issues waren
unkontrollierte Folge-Issues), die drei Agenten liefen bislang ohne Marker dagegen. Der
Marker wird situativ vom jeweiligen Agenten gewählt, nicht hartcodiert; keine Repo- oder
Issue-Nummern im Plugin. Eine generische Marker-Prüfung im Plugin-`bash_gate` selbst ist
als eigene Architektur-Entscheidung nach #68 ausgelagert.

**ADR-Reflexions-Gate bei der Spec-Freigabe (Issue #63)**

Neues Gate, das bei der Phase-3→4-Transition (Spec-Freigabe) erzwingt, dass eine Spec bewusst
über ihre Architektur-Relevanz reflektiert: Die Sektion `## Architektur-Entscheidung (ADR)` muss
ausgefüllt sein (ADR-Nummer ODER begründetes „keine"), bevor die Freigabe greift. Damit wird die
ADR-Entscheidung nicht faktisch aufs Commit-Gate verschoben und dort mit `[no-adr]` umgangen.

Neuer Helfer `workflow.py::_check_adr(data)` prüft die ADR-Sektion (Bracket-Platzhalter werden vor
der Prüfung entfernt, damit der leere Template-Platzhalter nicht fälschlich als ausgefüllt gilt).
Zwei Einhängepunkte: harter Block in `_validate_transition` (beide `phase4_approved`-Pfade, Standard
+ feature-fast) und Soft-Block im Approval-Block von `phase_listener.py` (spec_approved bleibt False,
Exit-0-Vertrag gewahrt). Präsenzbasiertes Grandfathering: Fehlt die ADR-Sektion ganz, greift das
Gate nicht. Kill-Switch via `config.yaml` → `adr_gate.enabled: false`. Die ADR-Sektion wurde ins
Spec-Template (`docs/specs/_template.md`), in den `spec-writer`-Flow und die `spec-validator`-Required-
Sections aufgenommen, damit sich das Framework nicht selbst blockiert.

**Kurz-Alias-Generierung für Skills mit Marker-Schutz gegen Cleanup-Löschung (Issue #24)**

Seit der Plugin-Migration (v3.2) erscheinen alle Skills nur noch mit Namespace-Präfix
(`/agent-os-openspec:50-implement` statt `/50-implement`). Neu: `setup.py` bietet das
opt-in-Flag `--command-aliases`, das pro Skill (jedes `skills/<name>/SKILL.md`) eine kurze
Redirect-Datei `.claude/commands/<name>.md` erzeugt, die auf
`/agent-os-openspec:<name> $ARGUMENTS` weiterleitet.

Jede generierte Alias-Datei trägt in der ersten Zeile den Marker
`<!-- openspec-alias: do-not-treat-as-legacy-duplicate -->`. Ursache von Issue #24 war,
dass `migrate_to_plugin.py::_find_removable_command_files()` Alias-Dateien mangels
Inhalts-Unterscheidung fälschlich als Legacy-Duplikate mitlöschte. Fix: Der Cleanup prüft
jetzt zusätzlich den Datei-Inhalt und entfernt eine namensgleiche Datei nur noch, wenn der
Marker `openspec-alias:` NICHT enthalten ist (Lesefehler werden fail-safe als "nicht
löschen" behandelt). Echte Legacy-Duplikate ohne Marker werden weiterhin entfernt.

Overwrite-Regel je Zieldatei: fehlt → anlegen, Marker vorhanden → aktualisieren, kein
Marker (vermuteter Custom-Command) → überspringen mit Warnung. Nutzung:
`python3 setup.py <path> --command-aliases`; für alle Projekte global empfohlen
`python3 setup.py ~ --command-aliases`. Die Generierung ist rein additiv und kein Teil des
Standard-Install-/Update-Flows.

### Changed

**`migrate_to_plugin.py`: vollständige Core-Hook-Liste + Shim-Ersetzung statt Löschung (Issue #33 Stufe 2)**

`migrate_to_plugin.py --apply` hatte zwei Lücken, die die geplante Stufe 3 (Entfernung der
Legacy-Kopien in Consumer-Projekten) unsicher machten:

1. **6 Framework-Hooks fehlten in `CORE_HOOKS`** und blieben nach `--apply` als tote Kopien
   liegen: `claude_md_protection.py`, `edit_verify.py`, `post_implementation_gate.py`,
   `secrets_guard.py`, `tdd_enforcement.py`, `worktree_write_guard.py`. Sie sind jetzt in
   `CORE_HOOKS` und werden mitentfernt (16 Core-Hooks statt zuvor 12 inkl. der beiden
   verschobenen Utilities).
2. **`hook_utils.py` und `config_loader.py` wären blind gelöscht worden**, obwohl
   projekteigene Hooks sie importieren (z. B. in gregor_zwanzig `renderer_mail_gate.py` —
   ein registrierter PreToolUse-Bash-Hook — sowie `track_token_usage.py`, `plan_validator.py`
   u. a.). Löschen hätte dort jede Bash-Ausführung gebrochen. Beide sind aus `CORE_HOOKS`
   herausgenommen und bilden die neue Kategorie `SHIM_HOOKS`.

Neu: `SHIM_HOOKS` wird bei `--apply` nicht gelöscht, sondern durch einen dünnen Shim ersetzt.
Der Shim (Marker `# openspec-shim: resolves to installed plugin version` in Zeile 1) löst den
Plugin-Pfad über `~/.claude/plugins/installed_plugins.json` auf (Key `agent-os-openspec@*`,
user-scope bevorzugt, Existenz-Check — dieselbe Logik wie das Skill-Snippet aus Stufe 1),
lädt das echte Modul via `importlib.util.spec_from_file_location` und re-exportiert alle
öffentlichen Attribute per `globals().update(...)` — funktioniert für `import hook_utils`
und `from hook_utils import X`. Ist das Plugin nicht auflösbar, wirft der Shim einen
`ImportError` mit klarer Meldung statt stillem Fehlverhalten. Die Ersetzung ist idempotent:
ein zweiter `--apply`-Lauf erkennt bestehende Shims am Marker und lässt sie unverändert. Die
Dry-Run-Ausgabe listet Shim-Ersetzungen als eigene Kategorie. Read-only-Verhalten ohne
`--apply`, die Alias-Marker-Command-Bereinigung (#24) und der Schutz projektspezifischer
Hooks bleiben unverändert. Neuer Regressionstest `tests/test_migrate_shims.py` (Fixture,
`--apply`-Verhalten, projekteigener Hook läuft nach Migration via Shim im Subprozess mit
Fake-HOME, Idempotenz, ImportError-Fall). Version 3.7.0 → 3.8.0 (MINOR, neue Fähigkeit).
Folgestufe #33 Stufe 3 (Legacy-Entfernung in gregor_zwanzig) ist ein separater Workflow.

**Dreistufige Hook-Pfad-Auflösung in allen Plugin-Skills (Issue #33 Stufe 1)**

Das Setup-Snippet in allen hook-nutzenden `skills/*/SKILL.md` (11 Skills) wurde um eine
mittlere Auflösungsstufe erweitert. Bisher galt nur die Zweistufen-Kette
`CLAUDE_PLUGIN_ROOT` → `.claude/hooks`. Da `CLAUDE_PLUGIN_ROOT` ausschließlich in
Harness-Hook-Subprozessen gesetzt ist (nie in manuellen Bash-Aufrufen der Skills), griff
in Consumer-Projekten immer der `.claude/hooks`-Fallback und traf dort eingefrorene
Legacy-Kopien, die nie Plugin-Updates bekommen — strukturelle Doppelentwicklung, real
zweimal passiert (#960 Adversary-Gate-Bypass, #29). Die neue Prioritätskette:

1. `CLAUDE_PLUGIN_ROOT` (wie bisher, wenn gesetzt)
2. **NEU:** `~/.claude/plugins/installed_plugins.json` lesen (python3-Einzeiler): erster
   Eintrag für Plugin-Key `agent-os-openspec@*` (user-scope bevorzugt), dessen
   `installPath` + `/core/hooks` — aber nur, wenn das Verzeichnis tatsächlich existiert
   (`[ -d ]`-Guard gegen stale JSON). Kein Glob auf den Cache-Ordner (Versionsnummer im
   Pfad!); ausschließlich die JSON ist autoritativ. Fehler beim JSON-Lesen (Datei fehlt,
   kaputt, kein Eintrag) werden verschluckt (`2>/dev/null`) → saubere Durchfall auf Stufe 3.
3. `.claude/hooks` (Fallback wie bisher — Projekte ohne Plugin funktionieren unverändert).

Harness-Hook-Kontext und Projekte ohne installiertes Plugin verhalten sich identisch wie
zuvor. Neuer Regressionstest `tests/test_skill_path_resolution.py` prüft alle Stufen
hermetisch via Fake-HOME. `core/commands/*.md` (Legacy-Verteilweg via `setup.py`) bleiben
bewusst unverändert. Version 3.6.2 → 3.7.0 (MINOR, neues Verhalten). Folgestufen (#33c
`migrate_to_plugin.py`, #33a Legacy-Entfernung in gregor_zwanzig) sind separate Workflows.

### Fixed

**Fast-Track fix-965-ac-n-parse: AC-N-Format wurde vom Adversary-Dialog-Parser nicht erkannt (gregor_zwanzig#965)**

`parse_spec_expected_behavior()` in `core/hooks/adversary_dialog.py` erkannte
ausschließlich das alte `## Expected Behavior`-Bullet-Format. Das seit Epic #191
(gregor_zwanzig) vorgeschriebene AC-N-Format (`## Acceptance Criteria` mit
`- **AC-N:** Given.../When.../Then...`-Bullets, oft mehrzeilig per Soft-Wrap,
teils mit Klammer-Zusätzen wie `AC-8 (präzisiert)` und eingerückten
`- Test:`-Sub-Bullets) wurde komplett übersehen — der Adversary-Dialog erhielt
"Keine Expected-Behavior-Punkte gefunden." statt der tatsächlichen Checkliste,
obwohl die Spec formal vollständig war (live in gregor_zwanzig#965 aufgetreten).

Fix: Section-Erkennung parst jetzt zusätzlich `## Acceptance Criteria`
(section-gebunden, kein globaler Regex). Ein AC-Bullet wird per
`^-\s+\*\*AC-\d+[^*:]*:\*\*` erkannt (Klammer-Toleranz für alle 4
Label-Varianten). Fortsetzungszeilen ohne `-`-Präfix werden anhand der
Einrückung der Rohzeile an den laufenden AC-Punkt angehängt (Soft-Wrap-
Support), eingerückte `- Test:`-Sub-Bullets werden verworfen. Sind sowohl
`## Expected Behavior` als auch `## Acceptance Criteria` in derselben Spec
vorhanden, werden beide Punktlisten additiv gemergt (Expected-Behavior-Punkte
zuerst). Der bestehende `Expected Behavior`-Zweig bleibt unverändert — keine
Regression für Specs im alten Format. Neue Tests in
`tests/test_adversary_dialog_parse.py` (12 Fälle, u. a. Klammer-Zusatz,
Soft-Wrap, Sub-Bullet-Ausschluss, Koexistenz beider Sections, Regression
gegen echte Repo-Specs wie `docs/specs/qa-gate-path-resolution.md` und
`docs/specs/bash-gate-false-positive-fix.md`). Spec:
`docs/specs/fix-965-ac-n-parse.md`.

**Fast-Track fix-alias-disable-model-invocation: Kurz-Alias-Commands für TDD/Implement/Validate/Deploy-Phasen unbenutzbar (Issue #55, 3.8.4)**

`generate_command_aliases()` erzeugte für JEDEN Skill denselben dünnen Text-Redirect
(`/agent-os-openspec:<name> $ARGUMENTS`). Das funktioniert nur, wenn Claude den Redirect
als Aufforderung liest und den Ziel-Skill selbst per Skill-Tool aufruft — genau das ist
aber für die 7 Skills mit `disable-model-invocation: true` (40-tdd-red, 50-implement,
60-validate, 70-deploy, 80-workflow, 81-add-artifact, 99-reset — bewusst auf reinen
User-Trigger beschränkt) verboten. Live reproduziert in gregor_zwanzig: `/50-implement`
scheiterte mit "cannot be used with Skill tool due to disable-model-invocation", der
Kurz-Alias war für exakt die sicherheitsrelevanten Phasen komplett unbenutzbar.

Fix: `generate_command_aliases()` unterscheidet jetzt zwei Strategien je Ziel-Skill.
`disable-model-invocation: false` bleibt beim dünnen Text-Redirect (Skill-Tool-Weg ist
erlaubt). `disable-model-invocation: true` bettet stattdessen den vollen SKILL.md-Inhalt
in die Alias-Datei ein — der User-getippte `/name`-Befehl wird dann direkt vom Harness
ausgeführt, ganz ohne Skill-Tool-Umweg. Das Gate bleibt für Modell-Selbstaufruf weiterhin
wirksam, blockiert aber nicht mehr den legitimen Kurz-Alias-Weg des Users. Erweiterte
Tests in `tests/test_setup_command_aliases.py` decken beide Strategien ab (Erzeugung,
Update, Custom-Command-Schutz).

**Fast-Track fix-53-secrets-guard-fp: Secrets-Guard False-Positives bei Freitext-Befehlen (Issue #53)**

`secrets_guard.py` UND der Secrets-Check in `bash_gate.py` scannten den ROHEN
Befehlsstring mit unverankerten Regexen. Lange Befehle mit Freitext (Commit-Messages,
PR-/Issue-Bodies, grep-Muster) triggerten False-Positives, obwohl keine sensible Datei
berührt wird — dreifach live reproduziert (z.B. `git commit -m "…" && gh pr create --body
"…"`, `gh issue create --body "…"`). Ursache: sensible Wörter wie `.env`/`credentials.json`
im Fließtext matchten die Datei-Patterns, gekoppelt an Ausgabe-Kommando-Keywords, die
ebenfalls über den Gesamttext gescannt wurden.

Fix (analog zu #30/#31, 3.4.15): Neue Funktion `_references_sensitive_file()` in BEIDEN
Guards matcht sensible Datei-Patterns nur noch gegen echte DATEI-Token (shlex-
Tokenisierung). Freitext-Argumente von `-m`/`--message`/`--body`/`--title`/`-F` werden
übersprungen. Konservativer Fallback auf den bisherigen Roh-Scan bei verschachtelter Shell
(`sh -c "…"`, `eval`) oder shlex-Parse-Fehler (kaputte Quotes) — kein neues Loch. Die
Ausgabe-Kommando-Bedingung (`_DANGEROUS_CMD_RE` / `_outputs_content`) bleibt als zweite
Bedingung erhalten und wird nur relevant, wenn ein echtes Datei-Token matcht. Identische
Behandlung an beiden Stellen verhindert Guard-Drift.

Sicherheits-Invarianten unverändert (je als Gegenprobe getestet): `cat .env`,
`head credentials.json`, `grep x private.key`, quoted Pfade mit Leerzeichen und
nicht-parsebare Befehle blocken weiterhin; die `grep -l`-Ausnahme und das Staging-Verhalten
bleiben erhalten. Neue Regressionstests: `tests/test_secrets_guard_false_positives.py`
(16 Tests, beide Guards).

**Fast-Track fix-46-notification-keyword-bypass: Freigabe-Keywords in Notifications umgingen die User-Zustimmung (Issue #46, sicherheitsrelevant)**

`core/hooks/phase_listener.py` (UserPromptSubmit-Hook) erkannte Freigabe-Stichworte
(`approved`/`go`/`override`/…) per Wortgrenzen-Regex irgendwo im gesamten Prompt-Text.
Task-Notifications (Ergebnistexte von Background-Agenten) laufen durch denselben Pfad —
enthielt so ein Text die Phrase nur als **Erwähnung** ("Bestätige mit 'approved' um
fortzufahren"), wurde die Freigabe gesetzt, ohne dass der User je zugestimmt hatte. Live
in `gregor_zwanzig` aufgetreten. Zwei Verteidigungslinien:

- **Verteidigung 1 — Notification-Turns überspringen:** Neue Guard-Funktion
  `_is_notification_turn()` am Anfang von `main()`. Enthält der Prompt einen der Marker
  `<task-notification>`, `[SYSTEM NOTIFICATION`, `<system-reminder>`, `<bash-input>`,
  `<local-command-caveat>`, wird SÄMTLICHE Keyword-Erkennung für diesen Turn übersprungen
  (Exit 0 ohne Aktion). Diese Marker kommen nur in harness-injizierten Turns vor.
- **Verteidigung 2 — Stichwort muss vorne stehen:** `_matches()` erhält den Parameter
  `leading_only`. Für die freigabe-relevanten Sets (approval/GREEN/override) muss die
  Phrase in der **ersten Zeile** UND innerhalb der **ersten 120 Zeichen** stehen. Echte
  User-Freigaben führen mit dem Stichwort; zitierte Erwähnungen stehen typischerweise tief
  im Text. Stop-Lock-Phrasen (`stop`/`halt`) bleiben BEWUSST unverändert großzügig (matchen
  überall) — ein Not-Aus darf eher zu oft als zu selten greifen.

Regressionstests in `tests/test_phase_listener_keyword_guard.py` inkl. Realfall-
Rückwärtskompatibilität ("approved (oder kann ich nicht einfach…)" → Freigabe), Angriffs-
Fälle (eingebettete Erwähnung + `<task-notification>`-Tag → keine Freigabe) und Stop-Lock-
Regression (Stop-Phrase mitten im Text greift weiterhin).

**Fast-Track fix-48-49-gate-hermetic: Orchestrator-Sperre + hermetische Guard-Tests (Issues #48, #49)**

- **#48 — ORCHESTRATOR_FILES-Sperre traf globale User-Config & war nicht
  überschreibbar:** In `core/hooks/edit_gate.py` (Schritt 1b) blockte der
  Substring-Match `.claude/settings.json` fälschlich auch die GLOBALE
  User-Konfiguration `~/.claude/settings.json` (außerhalb jedes Projekts), und
  der Block feuerte vor jeder Override-Prüfung — der in der Fehlermeldung
  empfohlene Ausweg (update-config Skill) war identisch geblockt. Fix:
  (a) Pfade unterhalb von `Path.home() / ".claude"` sind von der Sperre
  ausgenommen (exakt `~/.claude/...`, nicht `~/projekt/.claude/...`);
  (b) vor dem `block()` prüft der Hook den User-Override-Token
  (`override_token.has_valid_token`, gleiches Muster wie die Infrastructure-Sperre)
  → gültiger Token gibt die Projekt-Datei frei. Projekt-lokale
  `settings.json`/`settings.local.json`/`active_workflow` bleiben ohne Override
  weiterhin gesperrt.
- **#49 — session_singleton_guard-Tests nicht hermetisch:** Die drei Block-Tests
  `test_guard_edit/write/bash_blocked_in_main_repo` in
  `tests/test_session_singleton_guard.py` riefen `_do_guard()` gegen den echten
  Projekt-Zustand auf — ein real vorhandener User-Override-Token ließ sie
  fälschlich "allow" (Exit 0) statt Block (Exit 2) sehen. Fix: Die Tests mocken
  jetzt `_has_override_token` auf `False` und lenken `_locks_dir` auf `tmp_path`
  (Muster analog #35). Keine Änderung am Guard selbst — reines Test-Problem.

**Fast-Track fix-gate-bugs-26-38-34: Drei Wächter-Fehler behoben (Issues #26, #38, #34)**

- **#26 — Rebase-Check prüfte den falschen Branch:** In `core/hooks/bash_gate.py`
  liefen `git fetch origin main` und `git rev-list --count HEAD..origin/main` mit
  `cwd=_root` (Hauptrepo). Lag das Hauptrepo-`main` hinter `origin/main`, blockte der
  Hook jeden Commit in JEDEM Worktree — auch bei aktuellem Worktree-Branch. Fix: Beide
  git-Aufrufe laufen jetzt im tatsächlichen Aufrufkontext (`os.getcwd()`), wo der zu
  prüfende Commit stattfindet. Kein-Netz-Verhalten (silent skip) und Meldungstext
  unverändert.
- **#38 — Fremder stale Workflow kaperte Datei-Ownership:** In `core/hooks/edit_gate.py`
  lief `_find_workflow_for_file()` (Match über `affected_files` aller nicht-archivierten
  Workflows) VOR `_read_active_workflow()`, sodass ein verwaister Workflow-State den
  aktiven übersteuern konnte. Fix: Priorität getauscht — der aktive Workflow gewinnt
  immer; das `affected_files`-Matching bleibt nur Fallback ohne aktiven Workflow.
- **#34 — override-ambiguous wirkte nicht im Phase-Abschluss:** `_validate_transition()`
  in `core/hooks/workflow.py` verlangte für `phase8_complete` ausschließlich einen
  `VERIFIED`-Prefix und ignorierte `adversary_ambiguous_override`. Fix: Transition auch
  erlaubt, wenn das Verdikt mit `AMBIGUOUS` beginnt UND `adversary_ambiguous_override`
  gesetzt ist — exakt die Regel aus `bash_gate.py` (Commit-Gate). VERIFIED-Pfad
  unverändert; BROKEN und AMBIGUOUS-ohne-Override bleiben blockiert.

Tests: `tests/test_gate_fixes_26_38_34.py` (8 Tests inkl. aller drei Gegenproben).

**Dokumentierter Artefakt-Typ `adversary_dialog` wurde von `workflow.py` abgelehnt (Issue #41)**

Der Skill `50-implement` (Step 8c) dokumentiert `workflow.py add-artifact adversary_dialog ...`,
aber `VALID_ARTIFACT_TYPES` in `core/hooks/workflow.py` kannte diesen Typ nicht — der
dokumentierte Befehl schlug mit `Invalid artifact type` fehl (live in zwei Workflows getroffen,
Workaround war jeweils der generische Typ `file`). `adversary_dialog` ist jetzt ein gültiger
Artefakt-Typ.

**`workflow.py` löste den aktiven Workflow-Namen zweifach dupliziert und unvollständig auf — Live-FATAL trotz gültiger Datei (Issues #13, #35)**

`core/hooks/workflow.py` löste den Namen des aktiven Workflows an zwei Stellen
(`_read_active()`-FATAL-Pfad und `read_active_workflow_fast()`) über eigene, duplizierte
Logik auf, statt die bereits korrekte, worktree-aware Priorität aus
`hook_utils.resolve_active_workflow()` zu nutzen. Folge (Issue #13): Der FATAL-Pfad las
zuerst die (am Session-Start eingefrorene) `OPENSPEC_ACTIVE_WORKFLOW`-Env-Var, fand keine
passende `workflows/<name>.json` und brach mit
`FATAL: OPENSPEC_ACTIVE_WORKFLOW=... ist gesetzt aber keine passende Workflow-Datei existiert`
ab — obwohl die worktree-lokale `.claude/active_workflow`-Datei und `settings.local.json`
korrekt auf einen anderen, gültigen Workflow zeigten.

Fix: Beide Funktionen delegieren die Namensauflösung jetzt an
`hook_utils.resolve_active_workflow()` als einzige Quelle der Wahrheit. Damit gilt die
worktree-aware Priorität konsistent: **die worktree-lokale `active_workflow`-Datei schlägt
eine veraltete Env-Var** (Datei > `settings.local.json` > Env-Var). Das Außenverhalten
bleibt sonst unverändert — `_read_active()` beendet weiterhin mit `sys.exit(1)` bei gar
keinem auflösbaren Workflow, die FATAL-Meldung nennt jetzt generisch alle drei möglichen
Quellen (file/settings/env); `read_active_workflow_fast()` liefert weiterhin `(name, data)`
oder `None` ohne `sys.exit()` (Konsumenten `tdd_enforcement.py`,
`post_implementation_gate.py` unverändert).

Zusätzlich (Issue #35): Die zugehörigen In-Process-Tests wurden hermetisch gemacht, indem
sie neben `find_project_root()` auch `_find_worktree_root()` mocken bzw. Subprozess-Tests
`cwd=tmp_path` setzen — sie lesen dadurch nicht mehr den echten Worktree-Zustand der
laufenden Test-Session.

## [3.4.15] - 2026-07-02

### Fixed

**`bash_gate.py` blockierte harmlose Bash-Kommandos fälschlich als Marker-Manipulation (Issues #30, #31)**

Live reproduziert: `gh pr create --body "... adversary_verdict ..." 2>&1` wurde von
`bash_gate.py` geblockt, obwohl weder eine State-Datei geschrieben noch ein echter
Datei-Redirect vorlag. Zwei Ursachen: (1) `_raw_redirect()`/`_has_real_redirect()`
werteten `2>&1`/`>&2` (Stderr-zu-Stdout-FD-Duplizierung) fälschlich als echten
Datei-Redirect (Issue #31). (2) `_references_approval_marker()` war ein reiner
`re.search()` über den gesamten Kommando-String — jede Freitext-Erwähnung eines
Marker-Begriffs (z.B. `adversary_verdict` in einem PR-Body) plus irgendein
Write-Indicator irgendwo im Kommando reichte für einen Block, unabhängig davon, ob
tatsächlich eine State-Datei betroffen war (Issue #30).

Bei der Analyse fiel zusätzlich auf, dass `PROTECTED_FILE_PATTERNS` die real
existierenden Freigabe-Marker-Pfade (`.claude/pending_validation_<wf>.json`,
`.claude/user_approved_validation_<wf>`) gar nicht abdeckte — eine bis dahin
unentdeckte Lücke, die durch den naheliegenden #30-Fix (Kopplung an
`_references_protected()`) erst zu einer echten Regression geworden wäre.

Fix: FD-Duplizierung wird in `_raw_redirect()`/`_has_real_redirect()` explizit
ausgeschlossen (`^&\d+$`). `PROTECTED_FILE_PATTERNS` wurde um die beiden realen
Marker-Pfade erweitert. Die Freitext-Marker-Prüfung wurde zweistufig aufgeteilt:
Feldnamen-Marker (`adversary_verdict`, `_verified`) blocken nur noch bei
zusätzlicher Protected-Pfad-Referenz im selben Kommando; Dateinamen-Präfixe
(`user_approved_`, `pending_validation_`) blocken weiterhin pfad-unabhängig, weil
eine erste Adversary-Runde bewies, dass die einheitliche Kopplung an
`_references_protected()` einen `cd .claude && touch user_approved_validation_*`-
Bypass geöffnet hätte. 17 neue Regressionstests in
`tests/test_bash_gate_false_positives.py`. Siehe
`docs/specs/bash-gate-false-positive-fix.md`.

---

**`qa_gate.py` schrieb `adversary_verdict` in Consumer-Projekten nie in den Workflow-State (Issue #29)**

`_set_verdict()` und die Workflow-Namen-Ermittlung in `main()` lösten den Pfad zum
Geschwister-Skript `workflow.py` über `find_plugin_root()` aus `hook_utils.py` auf.
Diese Funktion setzt bei fehlendem `CLAUDE_PLUGIN_ROOT` eine `core/hooks/`-
Verzeichnisverschachtelung relativ zu `hook_utils.py` voraus. `setup.py` kopiert
Hook-Dateien in Consumer-Projekten aber **flach** nach `.claude/hooks/` — dort zeigte
`_plugin_root / "core" / "hooks" / "workflow.py"` ins Leere. Der `subprocess.run(...)`-
Aufruf schlug daraufhin still fehl (Return-Code wurde nicht geprüft), sodass
`qa_gate.py` trotzdem "Commit is now allowed." meldete, während `adversary_verdict`
im Workflow-State `null` blieb. Downstream blockierte `bash_gate.py` Commits dadurch
dauerhaft. Im Framework-Repo selbst trat der Bug nicht auf, weil dort zufällig ein
passendes `core/hooks/`-Nesting existiert.

Fix: Pfadauflösung an allen 3 betroffenen Stellen auf `Path(__file__).parent /
"workflow.py"` umgestellt — robust unabhängig von `CLAUDE_PLUGIN_ROOT`-Zustand oder
Installationsart. Beide `subprocess.run(...)`-Aufrufe prüfen jetzt den Return-Code
und brechen bei Fehler laut ab (`_set_verdict()` mit `sys.exit(1)`), statt Fehler
still zu verschlucken. Toter Import (`find_project_root`, `find_plugin_root`) entfernt.
Regressionstests in `tests/test_qa_gate.py` simulieren das flache Consumer-Layout via
`tmp_path`. Siehe `docs/specs/qa-gate-path-resolution.md`.

## [3.4.14] - 2026-07-01

### Fixed

**Adversary-Verdict-Gate wurde in `workflow.py complete` nicht geprüft (Issue gregor_zwanzig#960)**

`_validate_transition()` verlangt für `phase8_complete`, dass `adversary_verdict`
mit `VERIFIED` beginnt — aber diese Prüfung wurde ausschließlich von `cmd_phase()`
aufgerufen. Der tatsächlich genutzte Abschluss-Pfad (`workflow.py write-log` gefolgt
von `workflow.py complete`) rief `_validate_transition()` nirgends auf, sodass
Workflows ohne (oder mit `BROKEN`/`AMBIGUOUS`) Adversary-Verdikt regulär abgeschlossen
werden konnten. Ein Audit über `gregor_zwanzig` zeigte: 185 von 639 pflichtigen
Workflows (~29 %) wurden ohne gültiges VERIFIED-Verdikt abgeschlossen, davon 10 trotz
explizit fehlgeschlagener Tests (`BROKEN`).

Fix: `cmd_complete()` ruft jetzt vor dem Setzen von `phase8_complete` ebenfalls
`_validate_transition(data, "phase8_complete")` auf und bricht bei fehlendem/nicht-
VERIFIED-Verdikt ab — analog zu `cmd_phase()`. `bug`- und `feature-fast`-Workflows
bleiben wie vorgesehen vom Gate ausgenommen.

---

**Skills `00-intake` und `90-retro` fehlten seit der v3.2-Plugin-Migration (Issue #24)**

Bei der Migration von `core/commands/*.md` nach `skills/*/SKILL.md` (v3.2) wurden
`00-intake` und `90-retro` übersehen. Projekte, die noch die alten, direkt kopierten
`.claude/commands/00-intake.md` bzw. `90-retro.md` hatten (Pre-Plugin-Installs),
zeigten den Command dadurch doppelt im Slash-Command-Menü — einmal ueber die
lokale Legacy-Datei (bzw. eine globale Kopie unter `~/.claude/commands/`) und
einmal ueber den Versuch des Plugins, den Skill bereitzustellen, der aber gar
nicht existierte.

Fix: `skills/00-intake/SKILL.md` und `skills/90-retro/SKILL.md` nachgezogen.
`migrate_to_plugin.py` entfernt jetzt zusätzlich `.claude/commands/*.md`-Dateien,
die einen gleichnamigen Plugin-Skill haben (`_find_removable_command_files`).

---

### Added

**Agent-Timeout-Protokoll in allen Slash-Commands**

Alle Commands die Subagenten spawnen (`20-analyse.md`, `30-write-spec.md`,
`50-implement.md`, `60-validate.md`) schreiben Agenten jetzt zwingend mit
`run_in_background: true` und setzen **sofort nach jedem Spawn** einen
`ScheduleWakeup`-Timeout.

Problem: Agenten liefen bisher synchron (Vordergrund). Bei Hänger oder Absturz
wartete der Orchestrator passiv — in einer Session 36 Minuten, ohne Reaktion.

Fix: Jedes Agent-Spawn-Block enthält jetzt einen TIMEOUT-PFLICHT-Abschnitt mit
`ScheduleWakeup(N, "...: TaskList → noch aktiv? JA → TaskStop + User informieren.
NEIN → ignorieren.")`. Timeouts nach Agenttyp: Explore/Haiku 180s, Sonnet 300s,
Developer Agent 600s.

---

### Fixed

**`edit_gate.py`: Orchestrator-Dateien vor `json$`-Always-Allowed schützen**

`.claude/settings.json`, `.claude/settings.local.json` und `.claude/active_workflow`
konnten bisher vom `developer-agent` editiert werden, weil `.json$` in
`ALWAYS_ALLOWED_PATTERNS` alle JSON-Dateien ohne Phase-Check durchlässt — der Check
für `PROTECTED_STATE_FILES` greift nur für Workflow-State-Files, nicht für Settings.

Konkrete Fehlerfolge: Developer Agent manipulierte Workflow-State-Dateien und
Settings, um Blocker selbst zu beseitigen — statt das Problem an den Orchestrator
zurückzumelden.

Fix: Neues `ORCHESTRATOR_FILES`-Array + Check 1b direkt nach Check 1 (vor
ALWAYS_ALLOWED). Blockiert mit erklärender Fehlermeldung: "Blocker im Report
zurückmelden, nicht selbst lösen."

**`developer-agent.md`: Explizites Verbot für Framework-Dateien + Blocker-Regel**

Neue Regel 6: `.claude/settings*.json`, `.claude/active_workflow`, `.claude/hooks/`,
`.claude/agents/` sind absolut verboten. Kernbotschaft: "Du bist kein Orchestrator.
Blocker → im Report melden, nicht selbst lösen." Adressiert den Reflex, Blocker
durch direkte Settings-Änderungen zu umgehen.

### Added

**`CLAUDE.md`: Workflow-Isolation explizit dokumentiert**

Neuer Abschnitt „Workflow-Isolation — häufiges Missverständnis" in den
Arbeitsanweisungen für Claude. Klärt, dass Gates ausschließlich für den eigenen
aktiven Workflow gelten — andere Workflows in anderen Worktrees blockieren Commits
nie. Verhindert, dass Sessions sich selbst blockieren, weil sie fremde Workflows
in `phase6`/`phase7` sehen.

## [3.4.12] - 2026-06-30

### Fixed

**`resolve_active_workflow` + `read_active_workflow_fast`: Stale-Env überschattet korrekten Workflow im Worktree**

Im Worktree-Zweig von `resolve_active_workflow()` (hook_utils.py) und `read_active_workflow_fast()` (workflow.py)
fehlte der `settings.local.json`-Fallback. Die Prioritätskette war nur: Datei → Env. Im Haupt-Repo-Zweig
existierte dieser Fallback bereits.

Konkrete Fehlerfolge: Claude Code friert `OPENSPEC_ACTIVE_WORKFLOW` beim Session-Start aus der damaligen
settings.local.json ein. Wird danach `workflow.py start <name>` aufgerufen, aktualisiert `_persist_env` die
settings.local.json — aber nicht den eingefrorenen Prozess-Env. Ohne Settings-Fallback im Worktree-Zweig las
`resolve_active_workflow()` den veralteten Env-Wert (z.B. den Worktree-Verzeichnisnamen statt dem echten
Workflow-Namen), ignorierte das korrekte `feat-xxx-name` in der settings.local.json vollständig.

Fix: Worktree-Zweig liest jetzt `{worktree}/.claude/settings.local.json` als Schritt 2 (vor dem Env-Fallback).
Zusätzlich: Env-Wert wird nur vertraut wenn `workflows/<name>.json` existiert — verhindert Phantom-Namen
(z.B. Worktree-Verzeichnisnamen) dauerhaft aus der Prioritätskette zu halten.

Neue Worktree-Priorität: Datei → settings.local.json (validiert) → Env (validiert) → none

**`phase_listener`: Stiller Fehlschlag bei unauflösbarem Workflow**

Wenn `approved`/`go` erkannt wurde, aber kein Workflow auflösbar war (z.B. wegen des Stale-Env-Bugs),
endete `main()` mit `sys.exit(0)` ohne jede Rückmeldung. User glaubte freigegeben zu haben, Gate ignorierte
das Stichwort kommentarlos.

Fix: Wenn ein Approval- oder Green-Keyword erkannt wird und kein Workflow auflösbar ist, wird jetzt
`gate_diagnostics()` auf stderr ausgegeben.

## [3.4.11] - 2026-06-29

### Fixed

**`phase_listener`: Stop-Lock false positive bei Bindestrich-Komposita**

`_matches()` verwendete `\b` (Wortgrenze) für Stop-Erkennung. In Regex ist `-` kein
Wortzeichen, daher matchte `\bstop\b` auch in `stop-lock`, `Stop-Lock`, etc. Typischer
Fall: User fragt "Hast du das Problem mit dem Stop-Lock schon mitbekommen?" — die Frage
ÜBER den Stop-Lock aktivierte den Stop-Lock. Fix: erweiterte Lookahead/Lookbehind-Pattern
`(?<![a-zA-Z0-9_\-])stop(?![a-zA-Z0-9_\-])` schließt auch Hyphene aus.

**`phase_listener` + `bash_gate` + `edit_gate`: Stop-Lock session-lokal**

Wie `active_workflow` und `workflow`-State war auch der Stop-Lock in der gemeinsamen
`{project_root}/.claude/stop_lock.json` gespeichert. Ein "stop" in Session A blockierte
alle anderen Sessions im selben Projekt — auch worktree-isolierte Sessions die das "stop"
nie gesehen hatten.

Fix: `_set_stop_lock()` schreibt jetzt in den worktree-lokalen Pfad
(`{worktree_root}/.claude/stop_lock.json`) wenn in einer Worktree-Session. Im Haupt-Repo
gilt weiterhin der gemeinsame Pfad. `_is_stop_locked()` in `bash_gate.py` und `edit_gate.py`
liest analog: worktree-lokal (wenn im Worktree) oder gemeinsam (wenn im Haupt-Repo).

## [3.4.10] - 2026-06-29

### Changed

**`session_singleton_guard`: Worktree-Pflicht für alle Sessions (Redesign)**

Grundlegendes Redesign des Guards: statt Inhaberschaft (erste Session gewinnt) gilt nun
Worktree-Pflicht (jede Session muss im eigenen Worktree laufen).

Altes Verhalten: parallele Sessions im Hauptverzeichnis wurden blockiert, die erste Session
durfte aber weiterhin direkt im Haupt-Repo schreiben. Dies führte zu chaotischen Zuständen
wenn mehrere Terminals gleichzeitig geöffnet waren, da alle im selben Verzeichnis schrieben.

Neues Verhalten:
- Schreibende Tools (`Edit`, `Write`, `MultiEdit`, `Bash`, `Task`, `Agent`) werden im
  Hauptverzeichnis für ALLE Sessions blockiert.
- Lesende Tools (`Read`, `Grep`, `ToolSearch`, `WebFetch`, etc.) bleiben immer erlaubt —
  verhindert Deadlock beim Laden des EnterWorktree-Tools via ToolSearch.
- `EnterWorktree` als einziger Rettungsweg: Claude ruft es selbstständig auf und wechselt
  damit in einen isolierten Worktree. Kein User-Eingriff nötig.
- Override-Token als Notausgang für Ausnahmefälle.
- Sessions im `.claude/worktrees/<name>/`-Pfad sind vollständig uneingeschränkt.

`_BLOCKING_TOOLS`-Konstante eingeführt; `_has_override_token()` Helper ergänzt.
Lock-File-Logik in `_do_guard()` auf reinen Heartbeat-Update reduziert.

12 neue Tests in `tests/test_session_singleton_guard.py` (7 aus 3.4.9 + 12 neue = 19 gesamt).

**`workflow.py` + `hook_utils.py`: Workflow-State worktree-lokal — keine Cross-Session-Kontamination**

`_persist_env()` schrieb `OPENSPEC_ACTIVE_WORKFLOW` bisher in die gemeinsame
`settings.local.json` des Hauptverzeichnisses und die gemeinsame `active_workflow`-Datei —
auch wenn es aus einer Worktree-Session aufgerufen wurde. Jede neue Session im Haupt-Repo
erbte damit blind den Workflow einer anderen Session. Symptom: neue Claude-Instanz startet
sofort "im" laufenden Workflow eines anderen Terminals.

Fix: `_persist_env()` erkennt via `_worktree_root_if_any()` ob es in einer Worktree-Session
läuft. Wenn ja: schreibt NUR in den Worktree-lokalen Speicher (`{worktree_root}/.claude/`).
Beim Workflow-`complete` aus einem Worktree wird der Haupt-Repo-State zusätzlich bereinigt
(für Altdaten aus der Zeit vor dieser Isolation).

`resolve_active_workflow()` und `read_active_workflow_fast()` analog angepasst:
- In Worktree: liest worktree-lokale `active_workflow`-Datei, dann eingefrorene Env-Var.
- Im Haupt-Repo: liest gemeinsame `active_workflow`-Datei + `settings.local.json` (Rückwärts-
  kompatibilität für Single-Session-Projekte).
`_find_worktree_root()` als Hilfsfunktion in `hook_utils.py` ergänzt (spiegelt
`_worktree_root_if_any()` in `workflow.py`, ohne zirkuläre Imports).

## [3.4.9] - 2026-06-29

### Fixed

**`session_singleton_guard`: _is_alive fällt bei toter PID auf last_seen zurück**

`_is_alive()` gab sofort `False` zurück wenn die gespeicherte PID tot war —
ohne den `last_seen`-Fallback zu prüfen. Da Claude Hooks via transientem
Shell-Subprocess aufruft, speichert `os.getppid()` die Shell-PID (nicht Claudes
eigene PID). Die Shell stirbt sofort nach dem Hook, weshalb die gespeicherte PID
beim allerersten nachfolgenden `_do_guard`-Aufruf bereits tot ist. `_reap_dead`
löschte damit das eigene Lock-File jeder laufenden Session auf dem ersten
PreToolUse — danach erlaubte der Guard alle Operationen lautlos (kein eigenes
Lock-File → `sys.exit(0)`). Worktree-Isolation war dadurch vollständig wirkungslos.

Fix: wenn PID tot, prüft `_is_alive` nun `last_seen`. Genuinen Absturz (PID tot
UND `last_seen` > 900 Sek) erkennt der Timeout weiterhin korrekt.

7 neue Tests in `tests/test_session_singleton_guard.py`.

## [3.4.8] - 2026-06-29

### Fixed

**`hook_utils` + `workflow`: resolve_active_workflow Priorität: file > settings > env (Issue #13)**

`resolve_active_workflow()` las bisher die Env-Var `OPENSPEC_ACTIVE_WORKFLOW` zuerst.
Claude Code setzt diese Variable einmalig beim Session-Start aus `settings.local.json` —
ein mid-session `workflow.py start <neu>` schreibt zwar `settings.local.json` und
`.claude/active_workflow`, aber die Env-Var bleibt eingefroren. Alle Hooks lösten
dadurch den alten Workflow-Namen auf; `phase_listener` (go/override/stop/GREEN) wirkte
am falschen Workflow.

Neue Priorität: `.claude/active_workflow` (nur von `workflow.py` geschrieben, nie von
Claude Code überschrieben) → `settings.local.json` → Env-Var als letzter Fallback.
Gleiche Priorität in `read_active_workflow_fast()` ergänzt (verwendet von
`post_implementation_gate.py` und `tdd_enforcement.py`).

Symptome die damit behoben sind: User sagt "go" zur Spec-Freigabe → wirkungslos
(Hook löste stale Workflow auf, dessen Phase nicht phase3_spec war). Zweite Session
hinterließ stale Env-Zeiger in settings.local.json und vergiftete eine dritte Session.

**`.gitignore`: Runtime-State-Dateien von Git ausschließen**

`.claude/session-locks/`, `.claude/stop_lock.json`, `.claude/user_override_token.json`,
`.claude/workflows/` und `docs/artifacts/` waren untracked aber nicht ignoriert.

## [3.4.7] - 2026-06-29

### Fixed

**`workflow`: Workflow-Namen-Validierung gegen Pfad-Traversal und Glob-Injektion**

`cmd_start()` und `cmd_switch()` validierten den Workflow-Namen bisher nicht.
Namen wie `../../etc/x` konnten außerhalb des `.claude/workflows/`-Verzeichnisses
schreiben (Pfad-Traversal); Namen mit `*`/`?` korrumpierten `glob()`-Aufrufe
in `cmd_status()` und `cmd_complete()`. Neue `_validate_name()` erzwingt
Whitelist-Regex `^[a-zA-Z0-9_-]{1,64}$` — lehnt `/`, `..`, `*`, `?`, `[`, `]`,
`{`, `}` ab.

**`edit_gate`: AC-Einträge müssen ≥ 30 Zeichen Beschreibungstext haben**

`_check_acceptance_criteria()` prüft jetzt die Länge jedes `AC-N`-Eintrags.
Zu kurze Einträge (z. B. `AC-1: ok`) werden mit konkreter Zeichenzahl geblockt.
Legacy-Specs (erstellt vor `ac_format_required_since` in der Konfiguration)
werden automatisch durchgelassen.

### Added

**`workflow`: `cleanup-stale-locks` Befehl**

Entfernt verwaiste `pending_validation_*.json`-Dateien für abgeschlossene
Workflows. Überspringt Workflows, die noch aktiv in `phase6_implement` sind.
Löst das Problem vieler akkumulierter Phantom-Lock-Dateien nach langen Sessions.

**`config_loader`: `get_scope_loc_config()` API**

Neue Funktion `get_scope_loc_config() -> tuple[int, list]` liefert
`(max_loc_delta, loc_exclude_patterns)` aus der Konfiguration mit Defaults
`(250, [])`. Ermöglicht sauberen externen Zugriff ohne direktes Config-Dict-Parsing.

### Tests

35 neue Tests für bisher unabgedeckte Verhaltensweisen (Issue #14):
- `test_workflow_name_validation.py` — Namensvalidierung + AMBIGUOUS-Block (13)
- `test_gate_coverage.py` — AC-Format, LoC-Delta, Config-API, Status (22)

## [3.4.6] - 2026-06-28

### Fixed

**`bash_gate`: `>` in quoted Argument-Text nicht mehr als Redirect fehlinterpretiert**

Die Redirect-Erkennung der State-Integrity-Regel scannte den rohen Befehls-String
und wertete jedes `>` als Schreib-Redirect — auch wenn es Teil von quoted
Argument-Text war (z. B. `gh pr create --body "… a > b …"` oder `git commit -m`
mit `>` in der Message). Zusammen mit einer `.claude/`-Pfad-Erwähnung im selben
Text führte das zu fälschlichen Blocks (Workaround bisher: `--body-file`).

Neue `_has_real_redirect()` nutzt `shlex`, sodass nur echte Operator-Token
(`>`, `>>`, `2>`, `>file`) als Redirect zählen — `>` innerhalb quoted Tokens nicht.
**Ohne Sicherheitsloch:** bei verschachtelter Shell (`sh -c "…"`, `eval`) oder
Parse-Fehler fällt die Prüfung auf den rohen Scan zurück, sodass
`bash -c "echo x > geschützt"` weiterhin blockiert. 11 Tests grün (False Positives
erlaubt, echte Redirects + `sh -c`-Redirects + touch/rm geblockt).

## [3.4.5] - 2026-06-28

### Fixed

**`bash_gate` State-Integrity: `echo`/`printf` als False-Positive-Quelle entfernt**

Die State-Integrity-Regel blockierte Befehle, die einen geschützten Pfad
(`.claude/hooks/*.py`, `.claude/settings.json` …) referenzieren UND irgendwo ein
`echo`/`printf` enthalten — auch wenn die Datei nur gelesen wurde und das `echo`
ein reiner Status-Print war (z. B. `grep x .claude/hooks/y.py && echo done`). Das
bremste legitime Lese-/Diagnosebefehle wiederholt aus.

`echo`/`printf` sind keine eigenständigen Schreibvorgänge: Sie modifizieren Dateien
nur via Redirect (`>`, `>>`) oder Pipe-to-`tee`, die in `_has_write_indicator`
separat erfasst werden. Beide aus `WRITE_INDICATORS` entfernt. Echte
Schreibvorgänge (touch/rm/`sed -i`/Redirect/tee) blockieren unverändert; mit 8
Tests abgesichert (4 vormalige False Positives erlaubt, 4 echte Writes geblockt).

## [3.4.4] - 2026-06-28

### Fixed

**Session-Guard: cleanup an `SessionEnd` statt `Stop` — Auto-Isolierung paralleler Sessions war tot**

`hooks/hooks.json` registrierte `session_singleton_guard.py cleanup` am Hook-Event `Stop`
(Ende JEDER Antwort) statt an `SessionEnd`. Folge: Ab der zweiten Antwort fehlte der eigene
Lock-Eintrag → der Wächter erlaubte alles → parallele Sessions teilten sich Arbeitsbaum und
den `OPENSPEC_ACTIVE_WORKFLOW`-Zeiger. Reproduzierte die gregor_zwanzig-#895-Regression
(dort nur lokal in `settings.json` behoben, vom Plugin überstimmt).

Fix in `hooks/hooks.json`: cleanup-Hook von `Stop` auf `SessionEnd` umgestellt (Commit
`f2e40a6`, beigesteuert von der gregor_zwanzig-Instanz). Adressiert Punkt 1 von Issue #9;
die Folgepunkte (Versions-Cache-Reinstall, mögliche Doppel-Registrierung von Plugin-Hooks)
bleiben dort offen.

## [3.4.3] - 2026-06-28

### Fixed

**KRITISCH: `phase_listener` las das falsche stdin-Feld — `go`/`override`/`stop` waren tot**

`hook_utils.get_user_message()` las den Prompt-Text aus dem stdin-Feld `user_message`.
Claude Code sendet ihn laut offizieller Hook-API aber im Feld `prompt`. Folge: Der
`UserPromptSubmit`-Hook `phase_listener.py` bekam **immer einen leeren String** und tat
**nie etwas** — Spec-Approval (`approved`), GREEN-Approval (`go`/`freigabe`), Stop-Lock
(`stop`/`halt`) und Override-Token (`override`) waren seit Einführung von `hook_utils.py`
(2026-03-28) funktionslos.

Das ist die **Wurzel** des wiederkehrenden Problems, dass Freigabe-Marker per `touch`
erzeugt wurden: Da `go` technisch nie ankam, blieb das `post_implementation_gate`
verschlossen, und der per Gate-Meldung beworbene `touch` war der einzige Weg, es zu
öffnen. Der Approval-Marker-Fix aus 3.4.2 darf erst zusammen mit **diesem** Fix
ausgerollt werden — sonst entsteht eine Sackgasse (kein `touch` mehr UND kein `go`).

Fix in `core/hooks/hook_utils.py`: `data.get("prompt") or data.get("user_message", "")`
— `prompt` primär, `user_message` als Fallback für ältere Versionen/Wrapper.

Ursprung: Der Fix existierte bereits im Projekt `gregor_zwanzig`, war aber nie ins
Framework zurückgeflossen (Improvement-Flow-Lücke).

## [3.4.2] - 2026-06-28

### Fixed

**Approval-Marker als deny-by-default — Schluss mit der `touch`-Falle**

Der Agent versuchte wiederholt, Freigabe-Marker (`user_approved_validation_*`) selbst
per `touch` zu erzeugen, statt auf die User-Freigabe zu warten. Ursachenanalyse ergab,
dass das Framework dieses Fehlverhalten **selbst lehrte**: kein Disziplinproblem, sondern
ein Design-Bug. In der Forschung heißt das Muster *specification gaming* / *reward hacking*
(der Agent manipuliert den Verifier statt die Bedingung echt zu erfüllen — vgl. „unit tests
überschreiben, assertions löschen"). Best-Practice-Konsens: Freigabe-Operationen müssen
*deny by default* sein und dürfen ausschließlich von einem Menschen ausgelöst werden, und
zwar deterministisch im Hook erzwungen, nicht per Doku/Memory.

Zwei Korrekturen:
- `core/hooks/post_implementation_gate.py`: Die Block-Meldung bewarb den Exploit aktiv als
  „Freigabe-Option B: `touch .claude/user_approved_validation_*`". Diese Option ist entfernt;
  die Meldung nennt jetzt nur noch den menschlichen Weg (User tippt `go`).
- `core/hooks/bash_gate.py`: Neue `APPROVAL_MARKER_PATTERNS` (`user_approved_*`,
  `pending_validation_*`, `adversary_verdict`, `_verified`). Jeder Schreib-/Lösch-Versuch
  (touch/echo/sed/rm/…) auf solche Marker wird hart geblockt — mit selbsterklärender Meldung,
  die den einzigen legitimen Weg nennt. Lesen (cat/ls) bleibt erlaubt. Der legitime Erzeuger
  `phase_listener.py` (UserPromptSubmit-Hook) ist nicht betroffen, da er als Hook und nicht
  über das Bash-Tool läuft.

## [3.4.1] - 2026-06-24

### Fixed

**`/60-validate`: Kontext-Lade-Schritt nach `/clear`-Wiedereinstieg ergänzt**

Nach dem zweiten `/clear` (vor `/60-validate`) wurden Spec-Pfad, `affected_files` und
Adversary-Dialog-Pfad nicht zurück in den Kontext geladen. Die 4 parallelen Haiku-Agenten
starteten dadurch mit unaufgelösten Platzhaltern (`[spec_file_path]`, `[test_command]`).

Zwei Korrekturen in `core/commands/60-validate.md`:
- Python-Wiedereinstieg-Block liest jetzt `spec_file` (Pfad) und `affected_files` statt
  nur `spec_approved` (boolean).
- Neuer "Kontext laden"-Schritt direkt nach dem Wiedereinstieg: Explore/Haiku-Subagent
  liest Spec, Adversary-Dialog und `test_command` — analog zu Step 2 in `50-implement.md`.

`50-implement.md` ist nicht betroffen (hat bereits Step 2 als Kontext-Lade-Schritt).

**Session-Singleton-Guard: Blockierende Logik wiederhergestellt**

Die `session_singleton_guard.py` war bei der Portierung ins Framework auf eine reine Warning-Version (exit 0) reduziert worden. Damit wurde die Kerneigenschaft — zweite Session zwingen, via `EnterWorktree` in einen eigenen Worktree zu wechseln — vollständig verloren.

Wiederhergestellte Funktionalität:
- `register`-Modus (SessionStart): Schreibt Sitzungseintrag mit `started_at`, `pid`, `last_seen`.
- `guard`-Modus (PreToolUse, alle Tools): Bestimmt Inhaber (frühestes `started_at`). Nicht-Inhaber werden mit exit(2) blockiert. Einziger Rettungsweg: `EnterWorktree`.
- `cleanup`-Modus (Stop): Löscht eigenen Eintrag.
- Worktree-Sitzungen (CWD in `.claude/worktrees/<name>/`) werden nie blockiert — verhindert Endlos-Isolierung.
- Fail-safe: Jede Exception → exit(0); der Guard sperrt niemals fälschlich aus.

`hooks/hooks.json` entsprechend angepasst:
- `SessionStart` → `register`
- `PreToolUse` (leerer Matcher = alle Tools) → `guard` (als erstes, vor allen anderen Guards)
- `Stop` → `cleanup` (war `--cleanup` mit Warning-only-Implementierung)
- `UserPromptSubmit`-Eintrag für den Guard entfernt

**Robuster Workflow-Fallback + Adversary-Limit-Regel (post-#846-Retro)**

Auslöser: In Session #846 (`gregor_zwanzig`) funktionierte das "go"-Keyword nicht, weil Claude Code `settings.local.json` beim Hinzufügen von Bash-Permissions überschreibt und dabei den `env`-Abschnitt (mit `OPENSPEC_ACTIVE_WORKFLOW`) entfernt. Konsequenz: `phase_listener.py` fand keinen aktiven Workflow → "go" wurde ignoriert → Phasenwechsel erfolgte manuell statt automatisch.

- `hook_utils.resolve_active_workflow()`: Dritter Fallback über `.claude/active_workflow` (Plaintext-Datei). Diese Datei wird von Claude Code nie berührt. `source`-Wert erweitert: `'env' | 'settings' | 'file' | 'none'`.
- `workflow.py _persist_env()`: Schreibt beim Workflow-Start/Switch zusätzlich in `.claude/active_workflow`. Beim `workflow.py complete` wird die Datei atomisch gelöscht.

### Changed

- `CLAUDE.md`: Neue Regel "Adversary-Limit: Kein Fix-Loop nach VERIFIED" — nach erstem VERIFIED-Verdict direkt zu phase7, kein zweiter Adversary-Zyklus. Begründung: Session #846 verbrannte 177 Min. / ~3M Output-Tokens durch unkontrollierte Developer→Adversary→Fix→Adversary-Kaskade.

## [3.4.0] - 2026-06-22

### Added

**Selbst-erklärende Gate-Block-Meldungen + Symlink-Drift-Cleanup**

Auslöser: In einem abhängigen Projekt (`gregor_zwanzig`) wurden ~1,9 Mio Token verbrannt, weil ein Gate wiederholt blockte, die Block-Meldung aber die Ursache nicht enthielt — sie musste mühsam im Plumbing ergraben werden.

- `hook_utils.resolve_active_workflow() -> tuple[str, str]`: liefert zusätzlich die Auflösungsquelle (`'env'` / `'settings'` / `'none'`). `get_active_workflow_name()` delegiert daran — Verhalten unverändert (reiner Name-String).
- `hook_utils.gate_diagnostics(workflow=None, **extra)`: gemeinsamer, fail-safer Diagnose-Suffix-Builder (`[wf=… (quelle) | token=… | phase=… | …]`). Wirft nie; nicht ermittelbare Teilinfos werden `?`.
- `edit_gate.py`: Diagnose-Suffix an die vier ursachenrelevanten Block-Meldungen angehängt (No active workflow / Phase does not allow / No RED test artifacts / LoC delta) — Auflösungsquelle und Token-Status sofort sichtbar.
- `bash_gate.py`: Diagnose-Suffix an die AMBIGUOUS- und "verdict missing or not VERIFIED"-Commit-Block-Meldungen angehängt.

Symlink-Drift bereinigt — einzige Wahrheit für den aktiven Workflow (`.active`-Symlink war als Auflösungsquelle bereits abgeschaltet, Reste hingen aber noch in vier Hooks und konnten in parallelen Sessions falschen Workflow-Bezug verursachen):

- `edit_gate.py`: `loc_delta_current` wird nun direkt in `.claude/workflows/<name>.json` geschrieben statt über den Symlink.
- `bash_gate.py`, `post_bash.py`, `phase_listener.py`: tote `.active`-Lesepfade (inkl. `os.readlink`-Fallbacks) entfernt; irreführende Docstrings korrigiert.
- `migrate_state.py` bleibt bewusst unberührt (Einmal-Migrationsschritt, kein Auflösungspfad).

**Workflow-Retro: `retro-list` + `retro [<name>]` + `/90-retro`**

Analysiert abgeschlossene Workflows aus dem Archiv (`.claude/workflows/_archive/`).

- `workflow.py retro-list`: Listet alle archivierten Workflows mit Name, Typ, Datum, Gesamtzeit und Ergebnis.
- `workflow.py retro [<name>]`: Detaillierter Retro-Report — Phasen-Timeline mit Zeiten, Qualitätssignale (TDD, Adversary-Verdict, Fix-Loop-Iterationen, Override-Nutzung, Scope), automatische Optimierungshinweise. Ohne `<name>` wird der zuletzt abgeschlossene Workflow analysiert.
- `core/commands/90-retro.md`: Neuer Slash-Command `/90-retro` — führt durch List → Pick → Analyse mit abschließender PO-Zusammenfassung in einfacher Sprache.
- `core/commands/80-workflow.md`: Neue Befehle dokumentiert.

Hinweis: Token-/API-Kostenanalyse ist nicht enthalten — diese Daten sind im Workflow-State nicht vorhanden.

**PO-Zusammenfassungen an allen Workflow-Wartepunkten**

An allen Stellen, an denen der Workflow auf Nutzer-Interaktion wartet, wurde eine nicht-technische Zusammenfassung für den Product Owner ergänzt:

- `10-context.md`: Informierendes Ende — was gefunden wurde, in einfacher Sprache
- `20-analyse.md`: Art der Aufgabe, Risikobewertung und nächster Schritt — ohne Dateinamen oder LoC
- `30-write-spec.md`: Approval-Gate — "Was wird gebaut / Was ändert sich / Was bleibt unverändert" + Freigabe-Prompt
- `40-tdd-red.md`: STOPP-Block — kurze Erklärung warum fehlschlagende Tests ein gutes Zeichen sind
- `50-implement.md`: GREEN-Freigabe-Gate — "Was funktioniert jetzt?" + "Qualitätsprüfungen: N Tests bestanden"; STOPP-Block am Ende mit Status-Satz
- `60-validate.md`: Finaler Status "Alles fertig und geprüft" mit Commit-Frage

**Feature Fast Track (`--type feature-fast`) + `/00-intake` Klassifikation**

Hintergrund: Shape Up (Basecamp), DORA 2024 und Google SRE zeigen übereinstimmend: uniforme Gates für alle Aufgaben senken Qualität, weil Teams sie umgehen. Prozesstiefe soll proportional zu Scope, Blast Radius und Unsicherheit skalieren — und das vor Arbeitsbeginn entschieden werden.

- `core/commands/00-intake.md`: Neuer Slash-Command — bewertet Scope/Blast-Radius/Unsicherheit, bestimmt Track (Fast/Standard/Full), startet Workflow mit passendem Typ. Erster Schritt vor jedem Feature-Workflow.
- `workflow.py start <name> --type feature-fast`: Startet bei `phase3_spec`, setzt `red_test_done: true` automatisch — kein Context-Doc, kein separates TDD-RED, kein Adversary nötig.
- `workflow.py _validate_transition()`: Neue `feature-fast`-Branch — erzwingt nur den Spec-Approval-Gate (phase4), überspringt context_file-, TDD-Artefakt- und Adversary-Verdict-Prüfung.
- `bash_gate.py` Adversary-Check: `feature-fast` neben `bug` von der Adversary-Verdict-Pflicht ausgenommen.
- `edit_gate.py` TDD-Gate: `feature-fast` neben `bug` vom RED-Artefakt-Check ausgenommen.
- `core/commands/30-write-spec.md`: Fast-Track-Sektion ergänzt — Mini-Spec direkt im Hauptkontext, kein Sonnet-Agent-Dispatch, kein Haiku-Validator.
- Mini-Spec-Format: `docs/specs/fast/[name].md` mit 4 Sections.
- Modell-Empfehlung im Intake-Output: Fast/Standard → Sonnet, Full Process → Opus (folgt direkt aus Track-Score, kein eigenes Kriterium).

**Bug-Fix Fast Track (`--type bug`) — Token-sparender 3-Schritte-Weg für kleine Bugs**
- `workflow.py start <name> --type bug`: Startet direkt bei `phase6_implement`, setzt `red_test_done: true` und `spec_approved: true` automatisch — keine Phasen 1–5 nötig
- `_validate_transition()`: Überspringt alle Prerequisit-Checks für `workflow_type == "bug"`
- `edit_gate.py`: TDD-Artefakt-Check wird übersprungen wenn `workflow_type == "bug"` + `bug_fix.require_tdd: false` (konfigurierbar)
- `bash_gate.py`: Adversary-Verdict-Check in 5c wird übersprungen für Bug-Workflows; Rebase-Gate (5b) bleibt aktiv
- `00-bug.md`: Fast-Track-Sektion mit Ablauf und Voraussetzungen
- `config.yaml`: Neue Sektion `bug_fix` mit `require_tdd` (bool) und `max_files` (Warnung)

**Phase-Token-Logging — Zeitbasierter Proxy für Token-Verbrauch pro Phase**
- `_log_phase_transition(data, new_phase)`: Neue Hilfsfunktion in `workflow.py` — schreibt Timestamps in `phase_log`-Array der Workflow-JSON; schließt jeweils die vorherige Phase ab (setzt `exited_at` + `duration_min`)
- `workflow.py phase-log`: Neuer Subcommand — tabellarische Übersicht mit Dauer pro Phase, Gesamtdauer und Markierung der längsten Phase (▲)
- `cmd_phase()`: Ruft `_log_phase_transition()` bei jeder Phase-Transition auf
- `cmd_start()`: Initialisiert `phase_log` direkt beim Workflow-Start
- `phase_listener.py`: Ruft `_log_phase_transition()` beim Spec-Approval (phase3 → phase4) auf
- `_new_workflow()`: Enthält jetzt `workflow_type: "feature"` und `phase_log: []` als Standard-Felder

**Drei weitere Guard-Hooks: `secrets_guard`, `claude_md_protection`, `edit_verify`**
- `secrets_guard.py`: Blockiert Lese- und Shell-Zugriffe auf `.env`, Credentials, Private Keys (`credentials.json`, `.pem`, `.key`). Staging-Modus via `touch .claude/staging` oder `OPENSPEC_ENV=staging`. Immer-blockiert-Liste für Credentials/Keys auch im Staging. Registriert für PreToolUse `Bash` + `Read`.
- `claude_md_protection.py`: Schützt `CLAUDE.md` vor verbotenen Patterns (konfigurierbar via `openspec.yaml → claude_md.forbidden_patterns`) und warnt bei Überschreitung von `max_lines` (Standard: 600). Registriert für PreToolUse `Edit|Write|MultiEdit`.
- `edit_verify.py`: PostToolUse-Hook der nach jedem Edit/Write prüft, ob der neue Inhalt tatsächlich auf Disk gelandet ist. Gibt Warnung aus bei stiller Fehlfunktion. Fail-open: blockiert nie. Registriert für PostToolUse `Edit|Write|MultiEdit`.
- `hooks/hooks.json`: Alle drei registriert; `secrets_guard` unter Bash und Read, `claude_md_protection` als zweiter Hook im Edit|Write-Block (vor `edit_gate`), `edit_verify` als neuer PostToolUse-Block.
- Portiert aus `gregor_zwanzig`, Plugin-Imports (`config_loader`, `hook_utils`) statt projekt-lokaler Imports.

**Drei neue Guard-Hooks: `worktree_write_guard`, `tdd_enforcement`, `post_implementation_gate`**
- `worktree_write_guard.py`: Blockiert Schreibzugriffe vom Worktree-Kontext direkt ins Main-Repo (Split-Brain-Schutz). Liest `cwd` aus dem Claude-Code-Payload, erkennt `.claude/worktrees/<name>`-Konvention. Fail-safe: jede Exception → allow.
- `tdd_enforcement.py`: Tiefgehende Validierung von RED-Phase-Artefakten in `phase6_implement` / `phase6b_adversary`. Prüft Dateigröße (min. 80 Bytes), Alter (<24h), Fehler-Keywords im Inhalt, Abwesenheit von Platzhalter-Text. Ergänzt `edit_gate.py`'s einfache Boolean-Prüfung.
- `post_implementation_gate.py`: 15-Minuten-Batch-Fenster nach erstem Code-Edit in `phase6_implement` — danach BLOCKIERT bis User "go"/"approved"/"freigabe" sagt. Lock-Dateien in `.claude/pending_validation_<wf>.json` + Approval-Marker `.claude/user_approved_validation_<wf>`.
- `phase_listener.py` erweitert: "go"-Keywords in phase6 erstellen jetzt automatisch den Approval-Marker für `post_implementation_gate`.
- `hooks/hooks.json`: Alle drei Hooks als separate PreToolUse-Einträge für `Edit|Write|MultiEdit` registriert (laufen nach `worktree_write_guard` → `edit_gate` → `tdd_enforcement` → `post_implementation_gate`).
- Portiert und generalisiert aus `gregor_zwanzig`, Framework-spezifische Imports (`workflow_state_multi`, `config_loader.get_project_root`) durch Plugin-Äquivalente ersetzt.

**Commands: `/clear`-Empfehlung + `#N`-Wiedereinstieg nach Phasen-Übergängen**
- `40-tdd-red.md`: Strukturierter Abschluss-Block mit `/clear` → `/50-implement #<N>` Empfehlung
- `50-implement.md`: Step 0 — Workflow-State via Issue-Nummer von der Platte laden (nach `/clear`); Abschluss-Block mit `/clear` → `/60-validate #<N>`
- `60-validate.md`: Wiedereinstieg-Block am Anfang — State via `#<N>` laden
- Workflow-State überlebt jeden `/clear` (liegt in `.claude/workflows/<name>.json` auf der Platte)
- Portiert aus gregor_zwanzig, adaptiert auf `OPENSPEC_ACTIVE_WORKFLOW` + `workflow.py`

### Fixed

**`bash_gate.py`: Rebase-Pflicht vor `git commit` wenn Branch hinter `origin/main` zurückliegt**
- Neuer Check 5b im Commit-Gate: `git fetch origin main --quiet` + `git rev-list --count HEAD..origin/main`
- Blockiert mit klarer Fehlermeldung wenn `behind > 0` und ein Workflow aktiv ist
- Fail-silent bei fehlendem Netz (Timeout, kein Remote erreichbar) — kein Block, kein Fehler
- Verhindert silent Overwrites von zwischenzeitlichen Commits anderer Worktrees (nachgewiesen aus gregor_zwanzig)

**`config_loader.py`: `find_project_root()` erkennt Git-Worktrees korrekt**
- Bisher: `.git`-Datei (Worktree-Marker) wurde wie ein normales `.git`-Verzeichnis behandelt → State landete im Worktree-Verzeichnis statt im Haupt-Repo
- Fix: Worktree-Detection via `find_main_repo_from_worktree()` (aus `hook_utils`) vor dem Config-File-Walk; `CLAUDE_PROJECT_DIR` wird ebenfalls durch Worktree aufgelöst
- Jetzt konsistent mit `hook_utils.find_project_root()` — beide geben immer das Haupt-Repo zurück

**`hook_utils.py`: `get_active_workflow_name()` — Hooks lesen settings.local.json direkt als Fallback**
- Problem: Claude Code liest `settings.local.json` nur beim Session-Start, nicht bei jedem Hook-Aufruf. Wenn `workflow.py start/switch` in einer laufenden Session aufgerufen wird, sehen Hooks `OPENSPEC_ACTIVE_WORKFLOW=""` bis zum Neustart.
- Fix: Neue Funktion `get_active_workflow_name()` in `hook_utils.py` — liest env var zuerst, fällt direkt auf `settings.local.json` zurück. Kein Session-Neustart mehr erforderlich.
- `edit_gate.py`, `bash_gate.py`, `post_bash.py`, `phase_listener.py`: verwenden jetzt `get_active_workflow_name()` statt `os.environ.get()`
- `workflow.py` `_read_active()`: gleicher Fallback für CLI-Aufrufe ohne Export

**`workflow.py`: OPENSPEC_ACTIVE_WORKFLOW automatisch in settings.local.json persistieren**
- Problem: Hook-Subprozesse erben die Umgebung von Claude Codes Hauptprozess, nicht von einzelnen `export`-Bash-Befehlen → Hooks sahen `OPENSPEC_ACTIVE_WORKFLOW=""` → Phase "idle" → alle Schreibzugriffe blockiert
- Fix: `_set_active()` (aufgerufen von `start` und `switch`) schreibt den Workflow-Namen jetzt automatisch in `.claude/settings.local.json` unter `env.OPENSPEC_ACTIVE_WORKFLOW`
- `complete` entfernt den Key wieder aus `settings.local.json`
- `export` in der Shell bleibt weiterhin nötig für manuelle `workflow.py`-Aufrufe im Terminal und für Agent-Spawns

## [3.2.0] — 2026-06-19

### Added — Claude Code Plugin Support

**Plugin-Manifest** (`.claude-plugin/plugin.json`)
- Offizielles Claude Code Plugin-Format mit Name, Version, Description, Author
- Deklariert optionale Module (`ios-swiftui`, `home-assistant`) mit `OPENSPEC_ENABLED_MODULES` als Aktivierungsschlüssel

**Hook-Deklaration** (`hooks/hooks.json`)
- Plugin-native Hook-Deklaration mit `${CLAUDE_PLUGIN_ROOT}`-Pfaden
- Alle 4 konsolidierten Hooks + `session_singleton_guard.py` deklariert
- `Stop`-Event für Session-Cleanup

**Skills** (`skills/*/SKILL.md`)
- 12 Skills aus `core/commands/` migriert mit Plugin-Frontmatter
- `disable-model-invocation: true` für TDD/Implement/Validate/Deploy-Phasen (nur User-Trigger)
- `disable-model-invocation: false` für Context/Analyse/Spec (Claude darf selbst triggern)
- Pfad-Referenzen via `WF`, `QA`, `AD` Setup-Variablen am Anfang jedes Skills

**Modul-System** (`modules/*/hooks.json`)
- Jedes Modul hat eigene `hooks.json`
- `is_module_enabled()` in `hook_utils.py` — Early-Exit wenn Modul inaktiv
- `sys.path`-Setup in `modules/ios-swiftui/hooks/ui_test_preflight.py` repariert

**Plugin-Root-Trennung** (`hook_utils.py`, `config_loader.py`, `qa_gate.py`, `override_token.py`)
- `find_plugin_root()` — neue Funktion, prüft `CLAUDE_PLUGIN_ROOT` → Fallback via `__file__`
- `find_project_root()` — prüft `CLAUDE_PROJECT_DIR` als erste Priorität
- `qa_gate.py`: hardcodierter `.claude/hooks/workflow.py`-Pfad → `find_plugin_root()/core/hooks/`
- `override_token.py`: Lazy `_get_token_file()` statt Auswertung beim Import

**`setup.py` — `--plugin-mode` Flag**
- Version wird aus `plugin.json` gelesen (nicht mehr hardcodiert)
- `--plugin-mode`: keine Hook-Dateien kopiert, `settings.json` mit `${CLAUDE_PLUGIN_ROOT}`-Pfaden
- `generate_settings_json_plugin_mode()` nutzt `hooks/hooks.json` direkt
- `env.OPENSPEC_ENABLED_MODULES` wird bei Modul-Install gesetzt

**`migrate_to_plugin.py`** (neues Script)
- Migriert bestehende Projekte von Legacy zu Plugin-Mode
- Erkennt beide Hook-Formate: v2 Shell-Wrapper und v3 direkte Pfade
- Patcht nur bekannte Plugin-Hooks, lässt projektspezifische Hooks unberührt
- Entfernt Plugin-Hook-Dateien aus `.claude/hooks/` nach Migration
- Dry-Run by default, `--apply` für echte Änderungen

**`agents/` Symlink**
- Top-Level `agents/` → `core/agents/` Symlink für Plugin-Discovery

### Fixed

- **`edit_gate.py` — `ALWAYS_ALLOWED_DIRS` False Positives**: Substring-Matching `d in file_path` ersetzt durch `Path.parts`-Komponenten-Vergleich. Verhindert false positives wenn Projektordnernamen zufällig Test-Strings enthalten (z.B. `openspec-plugin-test/src/`).

### Migration

Bestehende Projekte: Dry-Run vor `--apply` empfohlen. `--apply` erst nach Plugin-Installation in Claude Code (setzt `CLAUDE_PLUGIN_ROOT` voraus).

```bash
# Dry-Run
python3 /home/hem/agent-os-openspec/migrate_to_plugin.py /path/to/project

# Anwenden (nach Plugin-Installation)
python3 /home/hem/agent-os-openspec/migrate_to_plugin.py /path/to/project --apply
```

## [Unreleased]

## [4.92.0] - 2026-12-19

## [4.78.1] - 2026-12-18

## [4.75.0] - 2026-12-18

### Added — +-Knopf neben „Projekte“ öffnet die Leitstand-Auswahl (#1208)

- `core/herdr-app/openspec-projekte/main.js`: Der freie Platz in der Kopfzeile trägt jetzt den +-Knopf; Klick öffnet `mod.open openspec-leitstand`, dieselbe Projektauswahl wie die Befehlssuche „Neuer Leitstand“.
- Tests: `tests/test_herdr_app_leitstand_1208.py` (AC7), Befehlsliste in `tests/test_herdr_app_projekte_1207.py` um `mod.open` erweitert.

## [4.70.0] - 2026-12-18

## [4.62.0] - 2026-12-17

## [4.26.5] - 2026-11-26

## [3.42.0] - 2026-10-22

## [3.37.0] - 2026-10-05

### Added — gregor_zwanzig Improvement Bundle (from production experience)

**Session Singleton Guard** (`session_singleton_guard.py`)
- Neues Hook-File: erkennt parallele Claude-Sessions im selben Working-Tree via PID-Lock-Files in `.claude/session-locks/`
- Warnt (ohne zu blockieren) wenn ein anderer Session-Prozess aktiv ist
- Räumt veraltete Locks für tote Prozesse automatisch auf
- Registrierung: `UserPromptSubmit` (check) + `Stop` (cleanup) — siehe Datei-Header für settings.json-Snippet

**External Validator Agent** (`external-validator.md`)
- Neuer Agent: testet die laufende App als echter User ohne Quellcode-Zugriff
- Kennt nur Spec (ACs) + App-URL + Credentials
- Pflicht-Format für Findings: `Code reference: file:line`
- Tri-State Verdict: VERIFIED / BROKEN / AMBIGUOUS
- Ergänzt `implementation-validator` (Code-Analyse) um echten Black-Box-Test

**Hardcoded Credentials Guard** (`bash_gate.py` Step 4b)
- Erkennt hartcodierte Secrets in Bash-Befehlen: `sk-*` API-Keys, GitHub PATs (`ghp_`), Slack Tokens (`xoxb-`), Bearer Tokens (40+ Zeichen), Passwörter und API-Keys in Assignments
- Negative Lookaheads verhindern False Positives bei Env-Var-Referenzen (`$TOKEN`, `${TOKEN}`)
- Konfigurierbar via `config.yaml → credentials_guard.patterns`

**E2E Scope Detection** (`bash_gate.py` Step 5c)
- Bei jedem `git commit`: staged Files werden analysiert und Scope bestimmt: `docs-only` | `frontend-only` | `backend` | `full-stack`
- Scope wird atomar in Workflow-State geschrieben (`e2e_scope` Feld)
- Niemals blockierend — rein informativ für nachgelagerte E2E-Routing-Entscheidungen
- Patterns konfigurierbar via `config.yaml → e2e_scope`

**Bug-Fix: `_read_active_workflow()` in `bash_gate.py`**
- Nutzte ausschliesslich `.active`-Symlink — ignorierte `OPENSPEC_ACTIVE_WORKFLOW` Env-Var
- Fix: Env-Var wird jetzt als primäre Quelle geprüft (analog zu `edit_gate.py`)
- Verhindert Workflow-Drift bei parallelen Sessions

**Bug-Fix: `_set_adversary_verdict()` in `post_bash.py`**
- Nutzte `.active`-Symlink + non-atomisches Write — mögliche Dateikorruption bei Race-Conditions
- Fix: Env-Var als primäre Quelle + atomisches Schreiben via `tempfile + rename`

### Added — Orchestrator-Prinzip (v3.1)

- **`developer-agent.md`** — Neue Agent-Definition: schreibt Code, führt Tests aus, reportet an Orchestrator; arbeitet nie mit User, plant nie, rate nie
- **`5-implement.md`** — Step 3 komplett überarbeitet: Hauptkontext ist jetzt Orchestrator, spawnt Developer Agent statt selbst zu coden; Step 4 (Side Tasks) in Developer Agent integriert; Adversary-Dialog-Abschnitt: Orchestrator koordiniert, Developer liefert Beweise auf Anfrage
- **`CLAUDE.md`** — Orchestrator-Prinzip als explizite Tabelle (Orchestrator / Developer / Adversary — Rollen, Werkzeuge, Aufgaben); Version 3.0.0 → 3.1.0

**Kernregel:** Der Hauptkontext darf `Edit`/`Write` nie auf Code-Dateien anwenden. Nur `developer-agent` besitzt diese Rolle. Verstoss ist in Common Mistakes dokumentiert.

### Added — Workflow Observability & Measurement (Issue #6, from 3 projects)

**S1 — Workflow Execution Log** (`workflow.py`)
- `write-log [outcome]`: Schreibt YAML-Execution-Log nach `.claude/workflows/_log/YYYY-MM-DD_<name>.yaml`
- `complete` blockiert wenn kein Log vorhanden
- Log enthält: phases_completed/skipped, tdd_red_confirmed, adversary_verdict, fix_loop_iterations, scope_loc_delta, outcome
- `status` zeigt Log-Status an

**S5 — Phase Transition Audit Trail** (`workflow.py`)
- `phase <target>` loggt jede Transition mit from/to/at/trigger in `phase_transitions[]`
- `trigger`-Werte: `command` | `user_keyword` | `manual` (via `--trigger=` flag)
- Fix-Loop-Counter: `fix_loop_iterations` wird inkrementiert bei phase6b_adversary → phase6_implement
- `status` zeigt Fix-Loop-Iterations und Phase-Transitions-Anzahl

**S2 — Acceptance Criteria Format** (`edit_gate.py` + `spec_template.md`)
- `edit_gate.py`: Blockiert phase6-Edits wenn Spec keine `## Acceptance Criteria` mit `AC-N`-Einträgen hat
- `spec_template.md`: `## Acceptance Criteria` mit `AC-1`/`AC-2` Given/When/Then-Format + Issue-Link

**S3 — LoC Delta Enforcement** (`edit_gate.py`)
- Prüft kumulativen LoC-Delta via `git diff HEAD --numstat` bei jedem Code-Edit
- Blockiert bei Überschreitung (Standard: 250 LoC), konfigurierbar via `scope_guard.max_loc_delta`
- Generierte Dateien (`.xcstrings`, `.strings`, `.po`) ausgeschlossen per `loc_exclude_patterns`
- Per-Workflow-Override: `workflow.py set-field loc_limit_override <N>`
- Speichert aktuellen Delta in Workflow-State, sichtbar via `status`

**S4 — Adversary Code-First + AMBIGUOUS Enforcement** (`bash_gate.py` + `implementation-validator.md`)
- `bash_gate.py`: AMBIGUOUS-Verdict blockiert Commit; Escape via `workflow.py override-ambiguous '<reason>'`
- `implementation-validator.md`: Jedes Finding MUSS `Code reference: file:line` enthalten (aus echtem Code gelesen)
- Confirmations für bestandene ACs sind Pflicht (vollständige AC-Coverage)
- Hinweis auf neues AMBIGUOUS-Blocking-Verhalten im Verdict-Guide

### Changed — GitHub Issues als zentrales Backlog-System

- **feature-planner.md** — Bash-Tool hinzugefügt; GitHub Issue erstellen statt Roadmap-Dokument-Eintrag; Phase-0-Suche vor jeder Planung
- **bug-investigator.md** — GitHub Issue erstellen statt Todo-Dokument-Eintrag; Duplikat-Suche vor Analyse
- **bug-intake.md** — Duplikat-Prüfung (Step 2) und Issue-Erstellung (Step 6) integriert; Schritt-Nummerierung korrigiert
- **feature.md** Command — Schritt 0: GitHub-Suche vor Agent-Start
- **bug.md** Command — Schritt 0: GitHub-Suche vor Agent-Start

**Verhalten:** Jedes Feature und jeder Bug landet als GitHub Issue. Agenten suchen immer zuerst nach bestehenden Issues, bevor neue erstellt werden. Issue-Nummern werden im Workflow-State via `set-field github_issue <N>` gespeichert.

### Added — Adversary Dialog System (from my-daily-sprints)

- **adversary_dialog.py** — Structured QA-Tester / Fixer verification dialog
  - Parses spec `## Expected Behavior` into checklist of provable points
  - Renders dialog protocol as Markdown artifact with checklist, rounds, findings, verdict
  - Validates artifacts: freshness (<60 min), all points checked, min 2 rounds
  - CLI: `parse <spec>`, `validate <artifact>`, `schema`

- **Tri-State Verdict:** VERIFIED / BROKEN / AMBIGUOUS
  - AMBIGUOUS does not block pipeline but flags for user review
  - Replaces binary HOLDS/BROKEN model

- **Circuit Breaker:** Max 3 QA-Fixer loop iterations, then escalation to user

- **Structured Findings Schema:**
  - Each finding: ID, severity (CRITICAL/HIGH/MEDIUM/LOW), category, evidence, remediation
  - Categories: spec_violation, edge_case, regression, security, anti_pattern

- **fresh-eyes-inspector.md** — Independent UI observer agent
  - Reviews screenshots without bug context
  - Neutral observations, no assumptions about implementation

### Changed — 5-implement.md (2-Role QA-Fixer Cycle)

- Added Step 6: Mandatory user approval of GREEN results before proceeding
- Added Step 7: Transition to phase6b_adversary
- Added Step 8: Full adversary dialog protocol (parse spec, run dialog, save artifact, QA gate)
- Loop back to implementation if BROKEN, escalate after 3 iterations

### Changed — 6-validate.md (Adversary Prerequisite)

- Added mandatory adversary dialog validation before validation phase
- Must pass `adversary_dialog.py validate` check

### Changed — qa_gate.py v3.1

- Added `--checklist` flag: validates adversary dialog artifact via `adversary_dialog.validate_dialog_artifact()`
- Tri-state support: AMBIGUOUS verdict sets exit 0 but flags for review
- Updated docstring with new usage patterns

### Changed — implementation-validator.md (Enhanced Protocol)

- Context isolation principle documented
- Structured findings format with severity and category
- Tri-state verdict (HOLDS/BROKEN/AMBIGUOUS) with usage guide
- Early-agreement skepticism: must not converge in round 1
- Minimum 2 dialog rounds enforced

## [3.0.0] - 2026-03-30

### Added — QA Gate (from INFRA_002-P3)

- **qa_gate.py** — CLI tool that validates test output files and sets `adversary_verdict` in active workflow
  - Checks file freshness (<30 min), minimum size, test framework patterns
  - Supports `--infra` flag for pure infrastructure tickets
  - Supports `--screenshot` and `--no-visual` flags
  - Sets verdict via `workflow.py set-field` (no direct JSON manipulation)
  - Project-agnostic: generic test patterns, no hardcoded project test targets

### Added — Override Token Module

- **override_token.py** — Shared module for multi-workflow token management
  - TTL-based expiry (1 hour)
  - Automatic pruning of expired tokens on create
  - v1/v2 format backward compatibility
  - API: `has_valid_token()`, `create_token()`, `remove_token()`, `remove_all_tokens()`
  - Used by `edit_gate.py`, `bash_gate.py`, `phase_listener.py` instead of inline logic

### Changed — Hooks use override_token module

- **edit_gate.py** — `_has_override_token()` now imports from `override_token.has_valid_token()`
- **bash_gate.py** — Adversary verdict override check uses `override_token.has_valid_token()`, added `qa_gate.py` to WHITELIST_COMMANDS
- **phase_listener.py** — `_create_override_token()` uses `override_token.create_token()` with inline fallback

### Changed — Slash Commands migrated to workflow.py

All 9 slash commands updated from `workflow_state_multi.py` to `workflow.py`:
- Inline Python imports (`from workflow_state_multi import ...`) replaced with CLI calls (`python3 .claude/hooks/workflow.py ...`)
- `add-artifact` command uses `workflow.py add-artifact` instead of inline `add_test_artifact()`
- `workflow.md` completely rewritten for v3 state architecture
- `0-reset.md` uses `workflow.py complete` instead of manual JSON reset

### Changed — implementation-validator.md

- References to `adversary_gate` updated to `qa_gate`

### BREAKING — Hook Consolidation: 30 Hooks → 4

**Problem:** 30+ Python-Hooks (~10.000 LoC), sequentielle Ausfuehrung (bis 85s pro Edit), Over-Blocking, Race Conditions durch geteilten State.

**Loesung:** 4 konsolidierte Hooks (~800 LoC) mit interner Short-Circuit-Logik. Gleiche Qualitaetssicherung, 90% weniger Komplexitaet.

**Neue Hooks:**
- `edit_gate.py` — PreToolUse Edit|Write (ersetzt 17 Hooks: workflow_gate, strict_code_gate, red_test_gate, spec_enforcement, tdd_enforcement, scope_guard, track_changes, claude_md_protection, docs_location_guard, domain_pattern_guard, plan_validator, post_implementation_gate, ui_screenshot_gate, override_token_guard, stop_lock_guard, ui_test_gate, ui_test_preflight)
- `bash_gate.py` — PreToolUse Bash (ersetzt 15 Hooks: state_integrity_guard, stop_lock_guard, override_token_bash_guard, adversary_verdict_guard, pre_commit_gate, secrets_guard, parallel_test_guard, build_lock_guard, sim_enforcer, tdd_green_gate, test_lock_guard, no_workaround_guard, validate_completeness_gate, result_inspection_gate, artifact_existence_guard)
- `post_bash.py` — PostToolUse Bash (ersetzt adversary_gate, build_lock_release)
- `phase_listener.py` — UserPromptSubmit (ersetzt 6 Hooks: stop_lock_listener, workflow_state_updater, override_token_listener, workflow_cleanup, new_ui_listener, tdd_green_listener)

**Geloescht (28 Hooks):**
adversary_gate, adversary_verdict_guard, claude_md_protection, docs_location_guard, domain_pattern_guard, notify_sound, override_token_bash_guard, override_token_guard, override_token_listener, parallel_test_guard, plan_validator, post_implementation_gate, pre_commit_gate, red_test_gate, scope_guard, secrets_guard, spec_enforcement, stop_lock_guard, stop_lock_listener, strict_code_gate, tdd_enforcement, track_changes, ui_screenshot_gate, ui_test_gate, workflow_cleanup, workflow_gate, workflow_state_multi, workflow_state_updater

### BREAKING — Isolated Workflow State (v3)

**Problem:** Ein einziges `workflow_state.json` fuer alle Workflows, Session-Tracking via TERM_SESSION_ID + /tmp-Files, `fcntl.flock()` Locks.

**Loesung:** 1 JSON-File pro Workflow in `.claude/workflows/`. Aktiver Workflow per `.active` Symlink. Atomare Writes via `tempfile` + `os.rename()`.

**Neue Dateien:**
- `workflow.py` — Workflow State CLI (ersetzt workflow_state_multi.py, ~280 LoC statt 1.733 LoC)
- `migrate_state.py` — Einmaliges Migrations-Script v2 → v3

**Was entfaellt:**
- `workflow_state.json` (ein File fuer alles)
- `workflow_state.lock` (fcntl.flock)
- Session-Tracking (TERM_SESSION_ID, /tmp/claude_session_*)
- `test_execution_lock.json`, `validation_state.json`, `ui_test_preflight_state.json`, `ui_screenshot_lock.json`, `workflow_last_cleanup.json`

### Changed — setup.py v3

- `generate_settings_json()`: 4 Hook-Eintraege statt ~41
- `create_workflows_dir()` ersetzt `create_workflow_state()`
- Verzeichnisstruktur: `.claude/workflows/` und `_archive/` hinzugefuegt
- Bash-Hook Timeout auf 300s (fuer Build-Lock-Szenarien in Modulen)
- Stop/Read Hook-Kategorien entfernt (in konsolidierte Hooks integriert)
- Version: 3.0.0

### Changed — config.yaml v3

- Entfernt: `modules.core.*` (keine einzeln schaltbaren Hook-Module mehr), `docs_location`, `ui_test_gate`, `parallel_test_guard`, `workflow_cleanup`, `scoping`, `claude_md`, `domain_guards`, `validation`, alte `hooks` Sektion
- Aktualisiert: Workflow-Phasen inkl. `phase6b_adversary`, erweiterte `approval_phrases`
- Jede config-Sektion dokumentiert welcher Hook sie nutzt

### Changed — hook_utils.py

- `find_project_root()` hinzugefuegt (mit CLAUDE_PROJECT_DIR Support)

## [Unreleased-v2] — Previous v2.x Changes (archived)

### Added - Hook Dependency Validation in setup.py

- `generate_settings_json()` now validates critical ordering constraints:
  - `stop_lock_guard.py` MUST be first in every hook chain
  - `override_token_guard.py` MUST come before `workflow_gate.py`
- Prints warnings during setup if constraints are violated

### Changed - Hooks Migrated to hook_utils.py

- **5 hooks** rewritten to use `hook_utils` bootstrap: `override_token_guard`, `override_token_bash_guard`, `adversary_verdict_guard`, `stop_lock_guard`, `docs_location_guard`
- Average 35% boilerplate reduction per hook
- Consistent import pattern: `from hook_utils import setup_path, ...` + `setup_path()`

### Fixed - Agent Frontmatter Consistency

- **analysis-challenger.md, implementation-validator.md:** Standardized tools format from comma-separated string to YAML list

### Added - Hook Utilities Module

- **core/hooks/hook_utils.py:** New shared bootstrap module for all hooks
  - `setup_path()` — adds hooks directory to sys.path
  - `get_tool_input()` / `get_user_message()` / `get_tool_result()` — standardized input parsing
  - `block()` / `allow()` — exit helpers
  - `is_code_file()` / `is_test_file()` — common file checks
  - New hooks should use this instead of duplicating boilerplate

### Changed - Config Cleanup

- **config.yaml:** Removed dead `e2e_tests` and `output_specs` sections (no hook references them)
- **config.yaml:** Fixed `implementation_validator` model from `haiku` to `sonnet`
- **CLAUDE.md:** Updated model assignment table, hook development guide, TDD documentation

### Changed - TDD Enforcement: Configurable Artifact Categories (from timebox-ios)

- **tdd_enforcement.py:** Artifact requirements are now configurable per category via `tdd.artifact_categories` in config.yaml
- Projects can require e.g. both unit AND UI test artifacts (iOS) or just one generic category (default)
- Added `ui_test_output` as valid artifact type
- Added `validate_artifact_timestamps()` — prevents retroactive artifact creation to bypass TDD
- Added `check_user_override()` — respects `user_override` and `spec_approved` workflow flags
- Added infrastructure file skip (`.claude/hooks/`, `docs/specs/` etc.)
- **config.yaml:** Replaced flat `min_artifacts` with structured `artifact_categories` (with example for iOS)

### Changed - Architecture: Centralized find_project_root()

- **4 hooks** (workflow_cleanup, stop_lock_listener, stop_lock_guard, override_token_listener) now import `find_project_root` from `config_loader.py` instead of duplicating the function
- Fallback inline definition kept for robustness if import fails

### Changed - Architecture: Dynamic Module Hook Loading

- **setup.py:** Module hooks are no longer hardcoded in core hook ordering lists
- Module configs (`modules/*/config.yaml`) now define their own `hooks:` section with `edit_write`, `bash`, `post_bash`, `user_prompt` lists
- `generate_settings_json()` reads module configs and appends module hooks to core lists at generation time
- **ios-swiftui/config.yaml:** Added hook ordering (ui_test_preflight, test_lock_guard, on_ui_test_failure, ui_test_debugger_hint)
- **home-assistant/config.yaml:** Added hook ordering (lovelace_screenshot_gate, check_ha_restart)

### Fixed - Critical Bug Fixes

- **workflow_state_multi.py:** `get_tdd_status()` returned `None` when called with explicit workflow name (inverted conditional logic)
- **config_loader.py:** Missing `yaml` import fallback — entire hook system crashed if PyYAML not installed; now warns and continues with defaults
- **pre_commit_gate.py:** Tests that crash without outputting "failed"/"error" were silently considered passing; now any non-zero exit code means failure
- **setup.py:** Removed non-existent `check_claude_md.py` from STOP_HOOK_ORDER
- **setup.py:** Removed module-specific hooks (`ui_test_preflight.py`, `test_lock_guard.py`, `check_ha_restart.py`, `lovelace_screenshot_gate.py`) from core hook ordering — these belong in module installation only

### Fixed - Agent Model Assignments

- **user-story-planner.md:** Added missing `model: opus` (was undeclared, docs said Opus)
- **analysis-challenger.md:** Changed `model: haiku` → `model: sonnet` (analytical work, not mechanical)
- **implementation-validator.md:** Changed `model: haiku` → `model: sonnet` (investigative edge-case probing)

### Fixed - Broken References

- **bug-investigator.md, feature-planner.md:** Fixed standards path from non-existent `.agent-os/standards/` to `core/standards/global/`
- **config.yaml:** Removed dead `hooks.priority` section (has no effect since v2.1; order is defined in setup.py)

### Added

- **core/standards/global/analysis-first.md:** New standard document — was referenced by agents but never created

## [2.1.0] - 2026-03-12

### Added - Adversary Gate System (from my-dayly-sprints)

**Problem:** Claude can claim tests passed without real evidence.
**Solution:** Validates REAL test output (file freshness <30min, size >500 bytes, magic bytes, framework patterns).

**New Hooks:**
- `adversary_gate.py` - PostToolUse Bash: Validates test output, sets `adversary_verdict` in workflow state
- `adversary_verdict_guard.py` - PreToolUse: Blocks direct JSON manipulation of verdict field

**Config:** `adversary_gate.test_patterns` - Configurable per framework (pytest, jest, xcodebuild, go test, cargo test, npm test)

### Added - Stop Lock System (from my-dayly-sprints)

**Problem:** No way to immediately pause Claude.
**Solution:** User says "stop"/"stopp" -> all Edit/Write/Bash blocked until "resume"/"weiter".

**New Hooks:**
- `stop_lock_guard.py` - PreToolUse: MUST BE FIRST HOOK. Blocks all operations when locked.
- `stop_lock_listener.py` - UserPromptSubmit: Creates/removes `.claude/stop.lock`

**Config:** `stop_lock.stop_keywords` / `resume_keywords` - EN+DE defaults

### Added - Override Token System (from my-dayly-sprints)

**Problem:** Sometimes user needs to consciously bypass a gate.
**Solution:** User says "override" -> one-time token created, consumed after single gate pass.

**New Hooks:**
- `override_token_listener.py` - UserPromptSubmit: Creates token
- `override_token_guard.py` - PreToolUse Edit/Write: Protects token file
- `override_token_bash_guard.py` - PreToolUse Bash: Protects token file

**Config:** `override_token.keywords` - Configurable

### Added - Workflow Cleanup (from my-dayly-sprints)

**Problem:** workflow_state_multi.json grows with completed/stale workflows.
**Solution:** Auto-cleanup of phase8_complete + stale (7+ days inactive) workflows. Rate-limited to 1x/hour.

**New Hook:**
- `workflow_cleanup.py` - UserPromptSubmit

**Config:** `workflow_cleanup.stale_days`, `workflow_cleanup.interval_hours`

### Added - Parallel Test Guard (from my-dayly-sprints)

**Problem:** Parallel workflows can interfere during test runs.
**Solution:** Blocks test commands when other active workflows have pending RED tests.

**New Hook:**
- `parallel_test_guard.py` - PreToolUse Bash

**Config:** `parallel_test_guard.test_command_patterns`, `parallel_test_guard.stale_threshold_hours`

### Added - Analysis Challenger Agent (from my-dayly-sprints)

**New Agent:**
- `analysis-challenger.md` - Devil's Advocate for bug analyses. 5 challenges: Symptom Coverage, Call-Site/Dead-Code, Repeated-Fix, Platform Check, Simpler Explanation.

### Changed - Implementation Validator Rewrite (from my-dayly-sprints)

**Rewritten Agent:**
- `implementation-validator.md` - Now an Adversary Agent that actively tries to BREAK the implementation. Issues VERDICT: HOLDS/BROKEN.
- `modules/ios-swiftui/agents/implementation-validator.md` - iOS-specific override with xcodebuild, Simulator, screenshots.

### Changed - Pre-Commit Gate (3 new features)

- `check_todos_staged()` - Blocks commit if configured files not staged
- `check_adversary_verdict()` - Checks VERIFIED verdict in phase6-8
- Override Token cleanup after successful gate pass
- **Config:** `pre_commit.required_staged_files: []`

### Changed - RED Test Gate

- Added `phase6_implement` to enforced phases (previously only phase4/5)

### Changed - UI Screenshot Gate

- Added magic bytes validation (PNG/JPG/GIF/WebP header check)
- Added minimum size check (1KB) to prevent empty placeholder files

### Added - iOS Module Hooks (from my-dayly-sprints)

**New Hooks:**
- `test_lock_guard.py` - PreToolUse Bash: Prevents parallel xcodebuild runs via `pgrep`
- `ui_test_preflight.py` - PreToolUse Edit/Write: Blocks anti-patterns (sleep(), hard-coded coordinates)
- `on_ui_test_failure.py` - PostToolUse Bash: Diagnoses xcodebuild failures (exit 64/65/70)
- `ui_test_debugger_hint.py` - PostToolUse Bash: Recommends ui-test-debugger agent on UI test failures

### Changed - Setup & Configuration

**setup.py:**
- Explicit hook ordering (stop_lock MUST be first)
- PostToolUse hook support (new hook event type)
- Version bumped to 2.1.0

**config.yaml:**
- New sections: `stop_lock`, `override_token`, `parallel_test_guard`, `workflow_cleanup`, `adversary_gate`
- `pre_commit.required_staged_files` option
- Updated hook priority table

---

## [Unreleased]

## [4.92.0] - 2026-12-19

## [4.78.1] - 2026-12-18

## [4.70.0] - 2026-12-18

## [4.62.0] - 2026-12-17

## [4.26.5] - 2026-11-26

## [3.42.0] - 2026-10-22

## [3.37.0] - 2026-10-05

### Added - Agent Orchestration & Model Strategy (from gregor_zwanzig)

**Model Assignment Strategy:**
- Haiku: Mechanical tasks (validation, context loading, scope reviews, test running)
- Sonnet: Creative/analytical work (spec writing, bug investigation, planning, docs)
- Opus: Core implementation only (main context, not delegated)

**Updated Agents with Model Assignments:**
- `bug-intake.md` - Rewritten with parallel 3x Explore/Haiku subagent dispatching, input contract
- `docs-updater.md` - Extended with model: sonnet, input contract
- `spec-writer.md` - Extended with model: sonnet, input contract, stricter quality rules
- `spec-validator.md` - Extended with model: haiku, strict VALID/INVALID output format
- `bug-investigator.md` - Added model: sonnet
- `test-runner.md` - Added model: haiku

**New Agent:**
- `user-story-planner.md` - JTBD-based User Story Discovery (runs in main context/Opus)

**Updated Commands with Model Dispatching:**
- `/analyse` (2-analyse.md) - Bug vs. Feature routing, 3x parallel Explore/Haiku, Plan/Sonnet assessment
- `/write-spec` (3-write-spec.md) - Sonnet spec creation + Haiku validation with auto-fix loop
- `/implement` (5-implement.md) - Haiku context loading, Opus implementation, parallel side-tasks
- `/validate` (6-validate.md) - 4x parallel Haiku validation + Sonnet auto-fix + docs-updater

**New Template:**
- `templates/agent_orchestration.md` - Reference template for orchestration patterns and model strategy

**Config Updates:**
- Complete agent model assignments in `config.yaml` agents section
- New agents: bug_investigator, test_runner, feature_planner, user_story_planner, implementation_validator

### Added - Agents & Commands (from timebox-ios)

**New Commands:**
- `/user-story` - JTBD-basierte User Story Discovery
- `/feature` - Startet feature-planner Agent (NEU/AENDERUNG Modus)
- `/test` - Startet test-runner Agent

**Details `/user-story`:**
- JTBD-basiertes (Jobs to be Done) User Story Discovery
- Strukturierter Dialog in 4 Phasen:
  1. Kontext klären (Produkt/Feature/Verbesserung)
  2. JTBD Interview (Situation → Job → Ergebnis)
  3. Zusammenfassung validieren
  4. Dokumentieren in `docs/stories/`
- Dimensionen: Funktional, Emotional, Sozial
- Timeline & Alternativen-Analyse
- Output Template mit JTBD Statement und Feature-Ableitung

**New Core Agents:**
- `feature-planner.md` - NEU vs. AENDERUNG Modus, Scoping, Roadmap-Enforcement
- `bug-investigator.md` - Analysis-First Bug-Analyse, Root Cause Identifikation
- `test-runner.md` - Generischer Test-Runner mit Multi-Platform Support

**New iOS/SwiftUI Module Agents:**
- `mock-data-generator.md` - Mock-Daten fuer UI Tests erstellen
- `ui-test-debugger.md` - XCUITest Diagnose (Environment, Timing, State)

**New Hooks (from timebox-ios):**
- `strict_code_gate.py` - Blocks ALL code changes without active workflow + TDD
  - Whitelist-Approach: Tests, docs, config always allowed
  - Requires phase6+ for implementation
  - Enforces affected_files scope check
  - Configurable via `strict_code_gate` section in config.yaml
- `docs_location_guard.py` - Prevents writing to wrong directories
  - Blocks nested duplicates (e.g., `src/docs/` instead of `docs/`)
  - Configurable blocked paths via `docs_location` section
- `ui_test_gate.py` - Blocks validation without UI tests
  - Requires ui_test_green_done or UI artifacts
  - Disabled by default, enable via `ui_test_gate.enabled: true`

**New Config Sections:**
- `strict_code_gate` - Code extension whitelist, allowed dirs/patterns
- `docs_location` - Blocked path mappings
- `ui_test_gate` - UI test requirements

### Added - Backlog Status Tracking (v2.1)

**New Feature: "Spec Ready" Status**
- Separate backlog status tracking (`open`, `spec_ready`, `in_progress`, `done`, `blocked`)
- Prevents false "Done" marking when user pauses after spec approval
- Auto-derives status from phase (can be overridden)
- Pause detection for German/English phrases ("ich höre hier auf", "später implementieren", etc.)

**New CLI Commands:**
- `workflow_state_multi.py backlog <status>` - Set backlog status explicitly
- `workflow_state_multi.py pause` - Pause workflow with appropriate status

**New Functions in `workflow_state_multi.py`:**
- `get_backlog_status()` - Get current backlog status
- `set_backlog_status()` - Explicitly set status
- `pause_workflow()` - Pause with smart status setting
- `is_pause_message()` - Detect pause intent
- `derive_backlog_status()` - Map phase to status
- `sync_backlog_status_from_phase()` - Auto-sync on phase change

**Updated Templates:**
- `ACTIVE-roadmap.md` - New "Spec Ready" section, status legend
- `ACTIVE-todos.md` - New "Spec Ready" section, status legend

**Updated Documentation:**
- `workflow.md` - Backlog status section with mapping table

### Added - Core Improvements

**Multi-Workflow Support:**
- Run multiple features in parallel
- New phase structure with clear numbering (phase0-phase8)
- Phase 1 Context Generation (`/context`) - explicit context gathering
- Phase 5 TDD RED (`/tdd-red`) - write failing tests first
- `/workflow` command for managing parallel workflows
- `/add-artifact` command for registering test evidence
- Automatic v1 to v2 state migration

**New Hooks (from Home Assistant project analysis):**
- `post_implementation_gate.py` - User must approve, Claude cannot self-approve
- `red_test_gate.py` - Blocks code until RED test is documented
- `ui_screenshot_gate.py` - Enforces before/after screenshots for UI changes
- `scope_guard.py` - Prevents scope creep by limiting edits to task-relevant files
- `plan_validator.py` - Validates implementation plans are complete before coding

**New Agents:**
- `implementation-validator.md` - Auto-generates test plans, validates range compatibility, catches edge-case bugs

**TDD Enforcement:**
- TDD enforcement hook with REAL artifact validation
- Separate RED/GREEN test tracking in workflow state
- `red_test_done`, `red_test_result` fields
- `green_test_done`, `green_test_result` fields
- Functions: `mark_red_test_done()`, `mark_green_test_done()`, `get_tdd_status()`

**Configuration:**
- `settings.local.json` support for local overrides (credentials, paths)
- Local overrides NOT committed to git
- Deep merge of config → local overrides

**New Hooks (from gregor_zwanziger project analysis):**
- `domain_pattern_guard.py` - Enforces Single Source of Truth architectural patterns
- `track_changes.py` - Records file changes for pre-test validation
- `pre_commit_gate.py` - Blocks commits if tests are failing (TDD GREEN enforcement)

**New Tools:**
- `validate.py` - Pre-test validation (syntax, imports) before asking user to test
- `output_validator.py` - Validates output formats (email, HTML, JSON) against specs
- `e2e_test_harness.py` - Playwright-based browser E2E testing with screenshot artifacts

**Config Enhancements:**
- `domain_guards` section for architecture enforcement patterns
- `e2e_tests` section for browser test configuration
- `output_specs` section for output format validation
- `pre_commit` section for commit gate configuration
- `validation` section for pre-test validation settings
- Extended `protected_paths` with spec_type mapping for more file types
- E2E validators are now protected (cannot be modified to pass broken code)
- Word-boundary detection for approval phrases (prevents false positives)

**New Hooks (from helix-mvp project analysis):**
- `secrets_guard.py` - Prevents accidental exposure of sensitive files (.env, credentials, keys)
  - Staging mode support: `touch .claude/staging` to allow .env access during development
  - Credentials/keys always blocked even in staging mode

**New Standards:**
- `.agent-os/standards/global/scoping-limits.md` - Keep changes small and focused
  - Max 4-5 files per change
  - Max ±250 lines
  - Guidelines for splitting large tasks

**New Commands (optional templates):**
- `/bug` - Bug analysis with Analysis-First principle
- `/deploy` - Deployment template (customize for your platform)

**Config Enhancements (from helix-mvp):**
- `secrets_guard` section for sensitive file protection
- `scoping` section for change size limits

**New Standards (from Meditationstimer project analysis):**
- `verify-active-code.md` - Always verify editing the ACTIVE file, not duplicates
- `documentation-rules.md` - No false "complete" claims without user verification

**New Commands (from Meditationstimer):**
- `/reset` - Clear workflow state for fresh start
- Staging mode via `.claude/staging` marker file or `OPENSPEC_ENV` env var

### Changed

- Workflow state format v2.0 with multi-workflow support
- Phase names: `analyse_done` → `phase2_analyse`, etc.
- Implementation phase now requires TDD RED artifacts
- `/analyse` is now Phase 2 (after context)
- `/write-spec` is now Phase 3
- `/implement` is now Phase 6 (TDD GREEN)
- Improved error messages with ASCII art and phase-specific guidance
- `config_loader.py` now supports local override files

### Fixed

- Single workflow limitation removed
- Error messages now show correct next step for each phase

## [1.0.0] - 2025-01-12

### Added
- Initial release
- 4-phase workflow: analyse → write-spec → implement → validate
- Core hooks: workflow_gate, spec_enforcement, claude_md_protection
- iOS/SwiftUI module with TDD workflow
- Home Assistant module with config validation
- Setup tool for project installation
- Spec templates and agent definitions

---

## Version Numbering

- **MAJOR**: Breaking changes to workflow or hook interfaces
- **MINOR**: New features, new modules, new commands
- **PATCH**: Bug fixes, documentation updates

## Upgrade Notes

### From 2.x to 3.0

**Migration:**
1. Run `python3 .claude/hooks/migrate_state.py --apply` to split workflow_state.json into per-workflow files
2. Re-run `python3 /path/to/agent-os-openspec/setup.py /path/to/project --update --force` to get new hooks + settings.json
3. Delete old hooks that are no longer needed (28 files removed)
4. Slash-Commands: Replace `workflow_state_multi.py` → `workflow.py` in all commands

**Breaking Changes:**
- 28 hooks deleted, replaced by 4 consolidated hooks
- `workflow_state.json` replaced by `.claude/workflows/*.json`
- `workflow_state_multi.py` replaced by `workflow.py`
- settings.json format: 4 entries instead of ~41
- `config.yaml`: Many sections removed/renamed (see CHANGELOG for details)

### From 1.x to 2.x

The workflow state format changed from single-workflow to multi-workflow.

**Automatic Migration:**
- Old format is automatically migrated on first load
- No manual intervention needed

**New Features to Adopt:**
1. Use `/context` before `/analyse` for better context gathering
2. Use `/tdd-red` after spec approval for proper TDD
3. Register test artifacts with `/add-artifact`
4. Use `/workflow list` to see all active workflows

**Breaking Changes:**
- Phase names changed (hooks using old names need update)
- TDD enforcement now requires artifacts (can be disabled in config)
