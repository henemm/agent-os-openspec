# Adversary Dialog — fix-981-dirigent-start-angenommen
Spec: docs/specs/fast/fix-981-dirigent-start-angenommen.md
Datum: 2026-12-16 09:56

## Checkliste
- [x] **AC-1:** Given ein Fernstart mit eindeutigem Plugin-Schlüssel / When der Startbefehl gebaut wird / Then schaltet er das Plugin über `--settings` für die Sitzung ein und übergibt den Auftrag unverändert.
- [x] **AC-2:** Given eine vom Dirigenten gestartete Sitzung ohne Token und ohne Registrierung, die nach 5 Minuten ruht / When der Dienst läuft / Then steht `fehler` im Protokoll, der Bereich wird geschlossen und das Issue darf neu starten.
- [x] **AC-3:** Given derselbe Start ist ein zweites Mal nicht angenommen worden / When der Dienst läuft / Then entsteht eine Störung mit Bildschirmauszug und es folgt auch nach Tagen kein dritter Start, bis die Sperre aufgehoben ist.
- [x] **AC-4:** Given eine Sitzung, die früher ein Token trug und jetzt ohne Token ruht / When der Dienst läuft / Then wird sie weder geschlossen noch als Fehlstart gemeldet.
- [x] **AC-5:** Given eine frisch gestartete Sitzung innerhalb der Frist, arbeitend, wartend oder mit Registrierung / When der Dienst läuft / Then bleibt sie unberührt.

## Dialog

### Runde 1
**Adversary:** Verdict BROKEN. F001 (HIGH): gesperrtes Issue belegt den Start seines Rechners, andere Issues starten nie. F002 (HIGH): Token-Sitzung hebt die Sperre nicht auf. F003 (MEDIUM): fremde Sitzung in gleicher Pane-ID wird geschlossen. F004 (MEDIUM): Aufheben-Befehl ohne Angabe des Rechners. F005 (MEDIUM): gh-Fehler gilt als keine Registrierung. F006 (LOW): Nebenwirkungen von `--settings`.
**Implementierer:** F001 bis F005 nachgebessert, F006 bewusst nicht.

### Runde 2
**Adversary:** Sonden ueber `dirigent_dienst.run()` wiederholt und neue Wege geprueft. Tests: `pytest -n 4 tests/test_dirigent*.py tests/test_handoff_ort_585.py tests/test_herdr*.py` = 494 passed, 7 skipped (`adversary-test-output.txt`).

F001 behoben (P1b: gesperrt #4711, iMac voll: #4712 startet, #4711 nicht). F002 behoben (P3: Vermerk weg, spaeter wieder Start). F003 behoben (P2: Bereich `#5000` in gleicher Pane bleibt; Label `#4711` wird weiter erkannt, P9; Vermerk ohne Sperre verfaellt nach 24 h, gesperrter nicht). F004 behoben (Beleg nennt den Rechner des Dienstes). F005 behoben (P5: bei gh-Fehler bleibt die Sitzung offen).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:1015
  Evidence: `--settings`-JSON und Auftrag kommen durch sh/zsh/bash unveraendert an (P7); ohne Schluessel wie bisher. Echter ssh/herdr-Transport nicht ausgefuehrt.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_dienst.py:345
  Evidence: merken beim Start, pruefen vor der Planung (:680); Dienstlauf-Test: fehler, geschlossen, neuer Start.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_stoerung.py:49
  Evidence: 29 weitere Laeufe: genau eine Fragesitzung zu start_gescheitert, kein dritter Start (P6); nach `frei` wieder Start (P10).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_fehlstart.py:109
  Evidence: Token an der Pane oder fuer (repo, issue) loescht den Vermerk; Test nach getaner Arbeit gruen. Rest: ein zwischen zwei Laeufen gesetztes und entferntes Token sieht der Dienst nie.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_fehlstart.py:99
  Evidence: Frist, working, blocked bleiben unberuehrt; Registrierung wird vor dem Schliessen einzeln gelesen (:162), unbekannt heisst abwarten. Test AC-5 und F005 gruen.
  Status: CONFIRMED

Confirmation:
  AC: Befehl fehlstart frei
  Code reference: core/hooks/dirigent.py:546
  Evidence: frei ueber CLI Exit 0, danach Start (P10).
  Status: CONFIRMED

Finding:
  ID: F006
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_bridge.py:1015
  Description: `--settings` ueberstimmt ein bewusstes `enabledPlugins: false` im Zielrepo; Schluessel stammt vom Server (bewusst offen).
  Spec requirement: AC-1
  Conflict: Keiner mit dem Wortlaut.
  Remediation: Dokumentieren.

Finding:
  ID: F007
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_fehlstart.py:172
  Description: Ist das gesperrte Issue das einzige offene, entsteht nach 15 min zusaetzlich die Stoerung `stillstand` mit zweiter Fragesitzung `Frage Dirigent` (P8, je einmal).
  Spec requirement: AC-3 (eine Stoerung zum Fehlstart)
  Conflict: Doppelte Klaerung derselben Ursache, kein falsches Verhalten an Sitzungen.
  Remediation: stillstand unterdruecken, solange start_gescheitert besteht.

Finding:
  ID: F008
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/dirigent_fehlstart.py:172
  Description: `stand.json` fuehrt das gesperrte Issue unter `als_naechstes`, weil `_stand_eintrag` `besetzt` nicht liest (Anzeige).
  Spec requirement: Loesung 3
  Conflict: Anzeige nennt ein Issue, das nicht startet.
  Remediation: Gesperrte Nummern aus `als_naechstes` nehmen.

**Implementierer:** (nicht beteiligt)

### Runde 3
**Adversary:** Zusatzrunde. Volle Suite im Worktree (4.48.94): 6162 passed, 13 skipped (`test-run-output.txt`). Dirigent-Auswahl: 599 passed, 7 skipped (`adversary-test-output.txt`). origin/main ist inzwischen 7 Commits weiter (4.48.100, u. a. #983, #1012); Aenderung in einer Scratch-Kopie davon angewendet (konfliktfrei), Dirigent-Auswahl dort 708 passed, 7 skipped. Sonden ueber `dirigent_dienst.run()`: zwei Auftraege mit demselben Issue ergeben genau eine Stoerung (#968 haelt); voller Befehlsname und `started_issue` beide Formen belegt; F007 und F008 bestehen weiter.

Finding:
  ID: F009
  Severity: HIGH
  Category: regression
  Code reference: core/hooks/dirigent_fehlstart.py:99
  Description: Zusammenspiel mit #1012 (origin/main). Eine frisch gestartete Sitzung, die am Nutzungslimit ruht, hat kein Token und gilt als faellig. Sonde auf origin/main plus Aenderung: `limit.json` nennt den iMac als gesperrt, trotzdem schliesst `pruefen` die Sitzung; der zweite Start auf dem Server endet ebenso; `fehlstart.json` hat `fehl: 2, gesperrt: true`, Auszug ist die Limit-Meldung; 24 h spaeter kein Start mehr.
  Spec requirement: Loesung 2/3 (Fehlstart = nicht angenommener Start); Grenzen (Warten zaehlt nicht)
  Conflict: Eine voruebergehende Kontopause wird zur Sperre ohne Zeitablauf; #1012 will solche Sitzungen stehen lassen.
  Remediation: Auf origin/main rebasen; in `pruefen` vor dem Schliessen den Bildschirm mit `dirigent_limit.auswerten` pruefen (oder pausierte Panes/gesperrte Rechner ausnehmen), kein Zaehlen; Test dafuer.

Finding:
  ID: F010
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_dienst.py:392
  Description: Wird `fehlstart frei` innerhalb von 60 min nach dem zweiten Start ausgefuehrt, blockt die #938-Startsperre den naechsten Start (Sonde: frei nach 12 min, Start erst bei Minute 68) und erzeugt zusaetzlich die Stoerung `wiederholung`.
  Spec requirement: AC-3 / Loesung 4 (die Klaerung hebt die Sperre auf)
  Conflict: Der Befehl meldet Erfolg, der Start folgt aber erst rund eine Stunde spaeter. Bestand schon in Runde 2, dort nicht bemerkt.
  Remediation: `frei` loescht auch den Zaehler `starten|<repo>#<n>` in `wiederholungen.json`.

Finding:
  ID: F011
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_dienst.py:324
  Description: Der volle Name richtet sich nach der Registry des Dienst-Rechners. Ein Zielrechner ohne installiertes Plugin, aber mit kopierten Projektbefehlen, kennt nur die Kurzform.
  Spec requirement: AC-1
  Conflict: Nur bei reinem Kopier-Modus auf dem Ziel; die echte Annahme des vollen Namens durch Claude wurde nicht ausgefuehrt.
  Remediation: Dokumentieren; Nachweis im Betrieb auf dem iMac.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:1015
  Evidence: `--settings` wie Runde 2; `_INTAKE_ISSUE_RE` erkennt Kurz- und Vollform; Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_dienst.py:324
  Evidence: Start mit vollem Namen, Vermerk und Fehlstart-Pruefung; Tests gruen (Wortlaut erfuellt, siehe F009).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_stoerung.py:49
  Evidence: Eine Stoerung, auch bei zwei Auftraegen; kein dritter Start ohne `frei`.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_fehlstart.py:99
  Evidence: Unveraendert, Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_fehlstart.py:99
  Evidence: Frist, working, blocked, Registrierung geschuetzt; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: Befehl fehlstart frei
  Code reference: core/hooks/dirigent.py:648
  Evidence: CLI Exit 0, Vermerk weg (Einschraenkung F010).
  Status: CONFIRMED

**Implementierer:** (nicht beteiligt)

### Runde 4
**Adversary:** Nachbesserung zu F009 und F010 geprueft. Volle Suite im Worktree: 6313 passed, 13 skipped (`test-run-output.txt`; direkt per pytest, da `qa_gate.test_command` fehlt). Dirigent-Auswahl: 710 passed, 7 skipped (`adversary-test-output.txt`). origin/main ist einen Commit weiter (#1027, 4.49.1, andere Dateien): in einer Scratch-Kopie konfliktfrei angewendet, Auswahl 727 passed, 7 skipped. Gegenprobe per Mutation: ohne `_am_limit` faellt nur test_f009, ohne `_zaehler_frei` nur test_f010.

F009 behoben: vor dem Schliessen wird der Bildschirm roh gelesen; pausierte Pane, gesperrter Rechner oder Limit-Meldung setzen nur die Frist neu, unlesbar heisst abwarten; auch der zweite Fehlstart laeuft ueber denselben Weg. Die Limit-Fortsetzung erfasst die tokenlose Sitzung (Test belegt `fortsetzen` ok). F010 behoben: `frei` loescht `starten|<repo>#<n>`, der Start folgt im naechsten Lauf, keine Stoerung `wiederholung`. F006, F007, F008, F011 bestehen als LOW.

Finding:
  ID: F012
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_fehlstart.py:141
  Description: Jede Limit-Zeile ohne Antwort danach zaehlt, auch eine alte. Bleibt sie stehen (Fortsetzen ohne Wirkung), wird die Frist immer neu gesetzt: keine Stoerung zum Fehlstart, das Issue bleibt besetzt.
  Spec requirement: Grenzen (Warten zaehlt nicht)
  Conflict: Keiner; entspricht dem Verhalten ohne diese Aenderung und ist im Test so gewollt.
  Remediation: Optional nach laengerer Zeit eine Meldung erzeugen.

Finding:
  ID: F013
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_fehlstart.py:81
  Description: `fehlstart frei` schreibt ohne die Sperre des Dienstlaufs. Faellt der Aufruf genau in `pruefen` oder die Zaehlung, kann der Lauf den alten Stand zurueckschreiben.
  Spec requirement: Loesung 4
  Conflict: Nur in einem Fenster von Sekunden; erneuter Aufruf hilft.
  Remediation: Optional Laufsperre nutzen.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:1015
  Evidence: Unveraendert seit Runde 3, Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_dienst.py:337
  Evidence: merken beim Start, Pruefung vor der Planung; Test gruen, Limit-Fall ausgenommen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_stoerung.py:49
  Evidence: Eine Stoerung mit Auszug, kein dritter Start ohne `frei`; Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_fehlstart.py:128
  Evidence: `_angenommen` mit Token unveraendert; Test gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_fehlstart.py:155
  Evidence: Frist, working, blocked, Registrierung geschuetzt, zusaetzlich Limit-Pause; Tests gruen.
  Status: CONFIRMED

Confirmation:
  AC: Befehl fehlstart frei
  Code reference: core/hooks/dirigent.py:673
  Evidence: CLI hebt Vermerk und Start-Zaehler auf; Test F010 gruen.
  Status: CONFIRMED

**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

F009 und F010 sind behoben. Offen sind nur LOW-Funde (F006 bis F008, F011 bis F013). Der Nachweis im Betrieb (iMac) steht noch aus.
Tests: 6313 passed, 0 failed, 13 uebersprungen
Checklist: 5/5

## Geprüfte Dateien

- sha256:a3ae118f9e4d7b304fee32cc8a69e386d3087b24ac0cce195b56c8d60beb30da  core/hooks/dirigent.py
- sha256:bc45f85e79441656c43b84a4b9ba04e3d86d01f8b902b7e8b4e85a2af131fc6e  core/hooks/dirigent_dienst.py
- sha256:f86657196754333439ffcf42175a2a10be311e5d4a248bc7bc4272575ecdefd5  core/hooks/dirigent_fehlstart.py
- sha256:af8639990e40530d619b969267dd63aea45b3cc57b0736a0796a4cf8659df4be  core/hooks/dirigent_stoerung.py
- sha256:94948c24283c6a2bb93ba1e9e1f98176433ea29745abc6d950190e6a81adb631  core/hooks/herdr_bridge.py

## Prüfbasis

- base: 0bc4ac7f4bd85db8babf8653d8cfed764c94a7b4
- blob:f9b150d98cff8dce05843f55d0646081621e119d  core/hooks/dirigent.py
- blob:49421416f8f3b000ed7fd0624be470e80c27cba2  core/hooks/dirigent_dienst.py
- blob:bc96afe7f977d9ea43e2e274603ffb2d01afb63c  core/hooks/dirigent_fehlstart.py
- blob:79752c55fd857e992f4cba76f11bd799fecd666d  core/hooks/dirigent_stoerung.py
- blob:fa6170fed0e2d9bde8a2272bce9e84f3207ef711  core/hooks/herdr_bridge.py
- fp:59acad4085a3e18b58159a7f274defd6f8cbf4d6a666999912a3cad764c93b27  core/hooks/dirigent.py
- fp:113a7ee0bb1334077840f1e0384d8fca5179362e94773ad70068fdd0b78fcaf2  core/hooks/dirigent_dienst.py
- fp:590536b6c4a15214d7aab6994abb0eb33ac40c89f151cce9faf24b005fb3ae11  core/hooks/dirigent_fehlstart.py
- fp:1d58fb42325776e9c41715b832b4fe292cac28248b041ea6e042e85eea153270  core/hooks/dirigent_stoerung.py
- fp:8df3f673b42df69a044fbc4bbeb177c422182cd8910116e672b8a5e0f17d1e2c  core/hooks/herdr_bridge.py
