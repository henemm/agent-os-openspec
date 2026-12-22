# Mini-Spec: fix-1480-cockpit-entscheidungen (Issue #1480)

Das Cockpit zählte am 22.12.2026 um 22:30 MEZ sechs Entscheidungen, obwohl der PO alles beantwortet hatte.
Der Zustand von damals ist nicht mehr vollständig da (Sitzungen weitergelaufen oder neu geladen); nachgestellt am
echten Zustand aller Rechner (`hc ls`/`hc get`/`hc read` über das MacBook Pro, 22.12. ca. 23:30 MEZ) mit dem
unveränderten `stapel()` aus `entscheidungen.js`: heute bleibt eine Karte (iMac-Leitstand), die übrigen folgen aus
den Mechanismen unten.

## Ursachen (Root Cause mit Codestelle)

Alle drei liegen in `core/herdr-app/openspec-cockpit/entscheidungen.js`, `fusszeile()` bzw. `eintrag()`.

1. **Leitstand verweist auf eine andere Sitzung** (echter Restfall, Leitstand auf dem iMac): Seine letzte Zeile
   „❗ Du: Tippe „approved“ in die Arbeitssitzung zu #NNNN …“ wird als eigene Rückfrage gezählt (`eintrag`, Zweig
   `fuss.du`). Die genannte Arbeitssitzung mit demselben Ticket läuft längst weiter; fragt sie wirklich, hat sie ihre
   eigene Karte. Die Karte des Leitstands ist also doppelt oder überholt und verschwindet nie.
2. **Freigabe vom Hook angenommen** (Sitzung auf dem MacBook Pro): Der PO tippt `approved`, `phase_listener.py`
   nimmt es an und blockt die Nachricht mit „Freigabe gilt; die Umsetzung läuft in einer frischen Sitzung weiter.“
   (`HANDOFF_BLOCK_REASON`). Es beginnt kein neuer Zug, Status und Zugnummer bleiben gleich, die alte Fußzeile
   „❗ Du: approved“ steht weiter unten auf dem Bildschirm bzw. das Label `openspec.turn=du` bleibt stehen. Die Karte
   bleibt, bis dieselbe Sitzung ihren Kontext leert.
3. **Lokaler Kurzbefehl nach der Fußzeile** (Sitzungen auf wild-server): `fusszeile()` sucht nur nach der letzten
   Eingabe `❯ …`. Ein Kurzbefehl wie `/reload-plugins --force` ist so eine Eingabe, erzeugt aber keine Antwort
   (nur eine Zeile `⎿ …`). Danach gibt es keine Fußzeile, `eintrag()` fällt auf das Label `openspec.turn` zurück.
   Das Label folgt dem Workflow-Zustand (`herdr_bridge._app_turn`: alles außer „wartet“ heißt `du`) und erzeugt eine
   Freigabe-Karte, obwohl die echte letzte Zeile „⏳ Warte auf GO vom Leitstand“ oder „✅ Erledigt“ lautet.

Schließt sich die Sitzung nach der Übergabe nicht (zweite Frage im Issue): gewollt. In der neuen App leert dieselbe
Sitzung ihren Kontext und arbeitet im selben Terminal weiter (#1178, `SCHLIESSEN_KEIN` aus #1312); sie war um 23:30
MEZ wieder arbeitend am selben Ticket. Nichts zu beheben.

## Scope

- In: `core/herdr-app/openspec-cockpit/entscheidungen.js`; neue Tests `tests/test_herdr_app_cockpit_1480.py`; Notizdatei `changes/1480-cockpit-entscheidungen.md`.
- Out: fremde Projekte, `phase_listener.py`, die Übergabe selbst, Labels der Hooks.
- Schätzung: rund 20 Zeilen App-Code.

## Regel

- **R1:** Eine Karte aus der Fußzeile oder dem Label eines Leitstands (`openspec.rolle=leitstand`) entfällt, wenn sie
  Tickets nennt und jedes genannte Ticket einer anderen Sitzung gehört, die kein Leitstand ist. Abgelegte Fragen
  (`openspec.frage.*`), Dialoge und Hook-Freigaben (`blocked`, App `openspec`) des Leitstands bleiben.
- **R2:** Steht nach der letzten Fußzeile „❗ Du“ der Satz „Freigabe gilt; die Umsetzung läuft in einer frischen
  Sitzung weiter.“, ist die Frage beantwortet: keine Karte, auch nicht aus dem Label.
- **R3:** Eine Eingabe `❯ /<befehl>`, auf die als nächste nichtleere Zeile eine Ausgabezeile `⎿` folgt, zählt nicht als
  Eingabe des PO; die Fußzeile davor gilt weiter.

## Acceptance Criteria

- **AC-1:** Leitstand mit „❗ Du: Tippe „approved“ in die Arbeitssitzung zu #77 …“, daneben eine arbeitende Sitzung mit
  Ticket 77 → keine Karte. Ohne diese Sitzung → eine Karte (Frage nicht verloren).
- **AC-2:** Ruhende Sitzung, Bildschirm „❗ Du: approved“ gefolgt vom Block-Satz, Label `turn=du` → keine Karte; mit
  der Eingabe `❯ approved` zwischen Fußzeile und Block-Satz ebenfalls keine.
- **AC-3:** Ruhende Sitzung mit „⏳ Warte auf GO vom Leitstand“, danach zweimal `❯ /reload-plugins --force` mit
  `⎿ Reloaded …`, Label `turn=du`, `next=approved` → keine Karte. Ist die Zeile davor „❗ Du: approved“ → eine Karte.
- **AC-4:** Eine Eingabe `❯ /50-implement #5` mit Antwort der Sitzung zählt weiter als Eingabe (Fußzeile davor gilt nicht).
- **AC-5:** Nachbild der sechs Fälle aus dem Issue (erfundene Daten) ergibt zusammen genau die wirklich offenen Fragen;
  die bestehenden Cockpit-Tests bleiben grün.
- **AC-6:** Auf dem MacBook Pro ist die neue Version eingerichtet; derselbe Nachstell-Lauf gegen den echten Zustand
  zeigt keine Karte des iMac-Leitstands mehr.
