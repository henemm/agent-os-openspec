# Mini-Spec: Cockpit zählt arbeitende Sitzungen wie sitzung-starten.sh (#1521)

## Ausgangslage (Messung 24.12.2026, MacBook Pro)

- Cockpit und `sitzung-starten.sh --ort` lesen denselben Status (OSC-Meldung der Sitzung an hc).
- Das Cockpit zählt nur Sitzungen aus dem eigenen Fenster (`agents()`); fensterlose Sitzungen eines
  anderen Rechners fehlen. Außerdem gilt dort „voll“, sobald alle Sitzungen (auch ruhende) die Plätze füllen.
- Beide Seiten zählen eine Sitzung als arbeitend, deren Turn vorbei ist und die nur noch auf eine
  Hintergrund-Shell oder einen Teilagenten wartet: `hc get <t>` meldet dann `state=working` mit
  `msg` = „1 shell still running“ bzw. „1 local agent still running“. `hc ls --json` trägt kein `msg`.

## Gemeinsame Regel (mit henemm-infra#617 abgestimmt, dort wörtlich übernommen)

- **zählt:** Terminal `live`, Adresse ohne `/`, `agent` in (fehlt, `claude-code`, `claude`), `status` gesetzt.
- **arbeitend:** `status == "working"` und `hc get <Adresse>` → `.status.msg` passt **nicht** auf
  `\bstill running\s*$`. Fehlt oder scheitert `hc get`, zählt `working` als arbeitend (vorsichtig).
- **wartet:** `status == "blocked"`. **ruht:** alle übrigen gezählten.
- **voll:** arbeitend >= Plätze (Sperre durch Speicher/Load bleibt vorrangig „ausgelastet“).

## Scope

Drei Dateien App-Code (`core/hooks/dirigent_messung.py`, `core/hooks/dirigent_auslastung.py`, `core/herdr-app/openspec-cockpit/auslastung.js`), geschätzt 60 Zeilen; Tests in `tests/`. Nicht dabei: Platzzahlen und `sitzung-starten.sh` (henemm-infra#617).

## Umsetzung

- `core/hooks/dirigent_messung.py`: `SKRIPT` zählt zusätzlich auf dem gemessenen Rechner selbst
  (eigenes `hc`, `~/.local/bin/hc`, sonst `PATH`) nach der Regel und gibt `sitzungen=<arbeitend> <gesamt> <wartet>`
  aus; `auswerten` liest daraus `arbeitend`, `gesamt`, `wartet` (nur wenn die Zeile lesbar ist, sonst fehlen
  die Schlüssel, die übrige Messung bleibt gültig).
- `core/hooks/dirigent_auslastung.py`: reicht `arbeitend`, `gesamt`, `wartet` je erreichbarem Rechner durch.
- `core/herdr-app/openspec-cockpit/auslastung.js`: Mit gemessener Zählung gelten deren Zahlen
  (arbeiten = arbeitend, wartet, ruht = gesamt − arbeitend − wartet). Ohne gemessene Zählung zählt es wie
  bisher die Sitzungen im Fenster, aber `working` mit Meldung „… still running“ (`terminal.report.msg`) als ruhend.
  `belegt` = arbeitende; Zustand „voll“ bei arbeitend >= Plätze. Hinweis bei „voll“ mit ruhenden:
  „<N> ruhen zusätzlich“.

## Acceptance Criteria

- **AC-1:** Given ein Rechner mit 6 Plätzen, 6 Sitzungen, davon 4 arbeitend / When das Cockpit die Zeile berechnet / Then Marke „<Name> 4/6 frei“, Sitzungen „4 arbeiten“, „2 ruhen“; gleich für iMac, MacBook Pro und Server.
- **AC-2:** Given `hc ls --json` mit 6 gezählten Sitzungen, 5 davon `working`, eine mit `hc get`-Meldung „1 shell still running“ / When das Messskript auf dem Rechner zählt / Then Ausgabe `sitzungen=4 6 0` bzw. die richtigen Zahlen; ein Terminal mit `/` in der Adresse, ein `finished` und eine Shell zählen nicht.
- **AC-3:** Given `hc get` scheitert für eine `working`-Sitzung oder hat kein `msg` / When gezählt wird / Then zählt sie als arbeitend.
- **AC-4:** Given kein `hc` auf dem Rechner oder `hc ls` scheitert / When gemessen wird / Then fehlt die Zeile `sitzungen=`, Druck, Load und Kerne bleiben gültig, und das Cockpit zählt aus dem Fenster (mit derselben „still running“-Regel).
- **AC-5:** Given 6 von 6 Plätzen mit arbeitenden Sitzungen und 2 ruhenden / When das Cockpit die Zeile berechnet / Then Zustand „voll“, Hinweis „2 ruhen zusätzlich“.
- **AC-6:** Given Speicher kritisch oder Load >= Kerne / When das Cockpit die Zeile berechnet / Then „ausgelastet“ wie bisher, unabhängig von der Zählung.

## Was darf sich nicht ändern

- Sperre (`dirigent_rechner.sperren`) und die Messwerte Druck, Load, Kerne.
- Reihenfolge, Farben, Klick-Filter, Tabelle und Marken-Kurznamen des Cockpits (#1370).
- Der Dirigent startet nichts anders (Zählung ist nur Anzeige im Cockpit).

## Test Plan

- `tests/test_issue_1521_zaehlregel.py`: Messskript mit nachgebautem `hc` auf dem PATH (AC-2 bis AC-4), `auswerten` für Linux und macOS, Cockpit-Zeilen über node für iMac, MacBook Pro, Server (AC-1, AC-5, AC-6).
- Bestehende Tests #1262/#1370, die die alte Regel (ruhende belegen Plätze) festhalten, werden auf die neue Regel umgestellt.
- Echtlauf: `dirigent_auslastung.py` auf dem MacBook Pro gegen iMac und Server, Zahlen mit `hc get` je Sitzung abgleichen.

## Definition of Done

- Alle betroffenen Tests grün, Echtlauf-Zahlen stimmen mit der Regel überein, Cockpit neu geladen.
- Ergebnis im Issue, Meldung an t15h.

## Inline-Test

- [ ] Messskript mit nachgebautem `hc` auf dem PATH (AC-2, AC-3, AC-4)
- [ ] `auswerten` liest `sitzungen=` für Linux- und macOS-Ausgabe
- [ ] Cockpit-Zeilen für iMac, MacBook Pro, Server (AC-1, AC-5, AC-6) und Fenster-Rückfall (AC-4)
