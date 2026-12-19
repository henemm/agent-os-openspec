# Mini-Spec: feat-1290-backlog-auswahl (Issue #1290)

Im Backlog des Cockpits (Herdr-App) folgt die Auswertung oben der Auswahl, und jede Epic-Zeile zeigt
ihren Fortschritt als Balken mit eindeutigem Text („4 von 10 fertig“). Gewählt vom PO am 19.12.2026:
**Entwurf A**, Projektzeile **ohne** Balken (bleibt „<n> offen“). Bilder und Wortlaut: Issue-Kommentar
„Entwurf: Auswertung folgt der Auswahl, Fortschritt in der Liste“ (Quelle: Zweig
`entwurf-1290-backlog-auswahl`, `docs/artifacts/backlog-auswahl-1290/`). Entwurf B ist verworfen.

## Scope

- In: Auswahl-Logik und Auswertung in `backlog.js`; Zeichnen (Zeile oben, Knopf, Kacheln, Epic-Zeile,
  Hinweise) in `main.js`; neuer gemeinsamer Balken-Baustein `balken.js` (rein) samt Eintrag in
  `scripts/herdr_app_cockpit.py` (`DATEIEN`); Tests; CHANGELOG, Version, `docs/bedienung.md`.
- Out: Umbau von `modell.js` (Cockpit-Strecke, Wechsel bei 24 Schritten `EINZELN`) und die Ticket-Leiste:
  das stellt #1282 auf `balken.js` um; hier bleibt `modell.js` unverändert. Verschieben/Zuordnen (#1266).
- Nebenwirkungen: keine neue Berechtigung, keine neue Abhängigkeit, kein neuer gespeicherter Schlüssel
  (Auswahl lebt im Speicher der Ansicht wie `bl.wahl`/`bl.projekt`).
- **Bau erst**, wenn der Leitstand imac/t6p die Cockpit-Dateien freigibt (bis dahin arbeitet #1205, PR 1296).

## Was ändert sich

**1. Auswahl (`backlog.js`, neue reine Funktion `auswahl(projekte, projekt, wahl)`).**
Ergebnis `{ art, projekt, epic, issue, menge }`; `menge` sind die Issues, für die oben gerechnet wird:
- nichts gewählt: alle Projekte;
- Projekt gewählt: Issues dieses Projekts (Epics samt Unter-Epics und „Ohne Epic“);
- Epic gewählt: dessen Issues samt Unter-Epics, rekursiv, das Epic selbst nicht mitgezählt;
- Issue gewählt: mit Epic → Auswertung dieses (direkten) Epics; ohne Epic → sein Projekt.
Verglichen wird immer Repo + Nummer. Ein gewähltes Issue/Epic, das nach einem Neuladen nicht mehr
existiert, fällt auf „nichts gewählt“ zurück.
Die **Liste bleibt unverändert** (alle Projekte). Ein Klick auf eine Projektzeile wählt das Projekt aus,
filtert die Liste aber nicht mehr (bisher schon, `bl.projekt`); ein zweiter Klick hebt die Wahl auf.
Der **Filter bleibt beim Wechsel der Auswahl gesetzt**; er wirkt auf die Liste, die Kacheln zeigen die
Verteilung der Auswahl.

**2. Weg zurück.** Knopf „← Alle Projekte“ (nur bei Auswahl), Taste Esc (hebt Projekt-, Epic- und
Issue-Wahl auf; der bestehende Esc-Weg für Filter bleibt), jedes Glied der Zeile oben ist anklickbar.

**3. Zeile oben und Kacheln (`main.js`).** Über den Kacheln „Alle Projekte › <Projekt> › <Epic>“
(Issue: „… › #<Nr>“, Issue ohne Epic: „… › Ohne Epic › #<Nr>“); das Glied, für das gerechnet wird, ist
unterstrichen. Daneben die Erklärung je Auswahl (Texte unten). Erste Kachel: Name, „<n> offen“, bei Epic
zusätzlich „<f> von <g> fertig“ mit Balken, sonst „<n> ohne Epic“. Die vier Verteilungen (Priorität, Art,
Alter, Stand) zählen nur die `menge`. Ist ein Issue gewählt, trägt die Epic-Zeile links einen Strich.
Ist ein Epic ganz fertig, aber offen („12 von 12“): „0 offen“ und der Satz „Nichts mehr offen: …“ statt
leerer Balken.

**4. Epic-Zeile.** Statt „4 von 10“ zeigt jede Epic-Zeile den Balken (volle Breite des Platzes rechts)
und „<f> von <g> fertig“; ohne Teile: „noch keine Teile“ mit leerem Balken, nie „0 von 0“; alles fertig,
Epic offen: „<g> von <g> fertig“ in Grün plus „alles fertig, Epic noch offen“. Mit Filter zeigt die Zeile
weiter „x von y“ (Treffer), ohne Balken. Projektzeile unverändert „<n> offen“ / „nichts offen“.

**5. Zählung je Epic (`backlog.js`, neu `fortschritt(epic)` → `{ fertig, inArbeit, offen, gesamt }`).**
- Quelle `fertig`/`gesamt`: `subIssuesSummary` von GitHub (heute schon in `summen`), es zählt je Teil,
  **nicht** je Issue-Zeile (geschlossene Teile sind nicht geladen, nur offene).
- Unter-Epics zählen mit, rekursiv über die Blätter: von `gesamt` wird jedes geladene offene Unter-Epic als
  ein Teil abgezogen und durch dessen eigene `fortschritt`-Zahlen ersetzt; ein Unter-Epic ohne Teile zählt
  als ein offenes Teil. Zyklen werden wie in `gliedern` aufgebrochen (jeder Knoten höchstens einmal).
- **„In Arbeit“ (Entscheidung dieser Spec):** offene Teile (keine Epics), deren `stand` „läuft“ oder
  „braucht dich“ ist, also eine Sitzung `working` bzw. eine offene Frage mit Repo + Nummer. Quelle sind
  die schon vorhandenen Sitzungen und der Entscheidungsstapel, keine neue Abfrage. Unter- Epics
  werden nur über ihre Blätter gezählt. Begrenzt auf `gesamt − fertig`, nie negativ.
  „Offen“ = `gesamt − fertig − inArbeit`. Nicht geladene Teile (Repo unvollständig) sind „offen“.
- Fehlt `summen` für ein Epic (Label `epic`, aber keine Kinder), gilt `gesamt` = Zahl seiner geladenen Teile.

**6. Gemeinsamer Balken (`balken.js`, rein, auch für #1282).**
`balken({ fertig, inArbeit, gesamt })` → `{ teile: [{ art: "fertig"|"arbeit"|"offen", n }], text, hilfe }`:
- **ein durchgehender Balken**, nie je Schritt einzeln (der Wechsel bei 24 Schritten in `modell.js` gilt
  hier nicht); Anteile nur für `n > 0`;
- grün = fertig, **gestreift** = in Arbeit, grau = offen; Farbe ist nie die einzige Auskunft:
  immer der Text „<f> von <g> fertig“ daneben, der Streifen unterscheidet „in Arbeit“ ohne Farbe;
- `hilfe` (beim Darüberfahren): „4 fertig, 1 in Arbeit, 5 offen“ und „grün = fertig · gestreift = in Arbeit ·
  grau = offen“; `gesamt` 0 → leerer Balken, Text „noch keine Teile“.
Zeichnen (Streifen) bleibt in `main.js` bzw. beim Aufrufer; `balken.js` rechnet nur.

**7. Unvollständig geladen.** Der Hinweis erscheint nur, wenn die gezeigte Auswahl betroffen ist: bei
„Alle Projekte“ je betroffenem Projekt, bei einem Projekt nur dieses, bei einem Epic oder Issue nur wenn
das Projekt des Epics nicht vollständig geladen ist („… können unvollständig sein“, weil der Fortschritt
von GitHub kommt, die Verteilungen aber aus den geladenen Issues). „Rest laden“ bleibt.

## Neue Texte, wörtlich (aus dem Entwurfskommentar)

- Zeile oben: „Alle Projekte › <Projekt> › <Epic>“ (Issue: „… › #<Nr>“; ohne Epic: „… › Ohne Epic › #<Nr>“)
- Erklärung: Alle: „Auswertung für alle <n> Projekte“ · Projekt: „Auswertung nur für dieses Projekt, mit
  „Ohne Epic““ · Epic: „Auswertung nur für dieses Epic“, mit Unter-Epic: „Auswertung nur für dieses Epic,
  das Unter-Epic „<Name>“ zählt mit“ · Issue mit Epic: „Auswertung für das Epic des gewählten Issues“ ·
  Issue ohne Epic: „Auswertung für das Projekt des gewählten Issues (es hat kein Epic)“
- Knopf: „← Alle Projekte“ (Taste „esc“)
- Kachel: „<Name>“, „<n> offen“, Epic: „<f> von <g> fertig“, sonst „<n> ohne Epic“
- Epic-Zeile: „<f> von <g> fertig“ · „alles fertig, Epic noch offen“ · „noch keine Teile“
- Darüberfahren: „4 fertig, 1 in Arbeit, 5 offen“ · „grün = fertig · gestreift = in Arbeit · grau = offen“
- Hinweis: „Klick auf eine Zeile wählt sie aus, die Auswertung oben folgt.“
- Epic fertig: „Nichts mehr offen: alle <g> Teile sind fertig. Das Epic selbst ist noch offen.“
- Unvollständig: „foto-buch: 7 von 9 Issues geladen. Die Zahlen sind unvollständig.“ / „… Die Zahlen für
  dieses Projekt sind unvollständig.“ / „… Die Zahlen für dieses Epic können unvollständig sein.“
- Filter: „Kein Issue in „<Epic>“ passt zum Filter.“ (Knopf „Filter aufheben“) · „1 von 6 Issues in
  „Bezahlen“ · 7 von 27 in der Liste“ · „Der Filter bleibt, wenn du etwas anderes auswählst.“

## Acceptance Criteria

- **AC-1:** `auswahl()` liefert für nichts, Projekt, Epic, Epic mit Unter-Epic, Issue mit Epic, Issue ohne
  Epic („Ohne Epic“ → Projekt) und ein nicht mehr vorhandenes Issue genau die oben beschriebene `menge`;
  gleiche Nummer in anderem Repo wird nie verwechselt.
- **AC-2:** Die vier Verteilungen oben rechnen nur über die `menge` der Auswahl; ihre Summe ist je
  Verteilung gleich der Zahl der Issues der `menge`; der Filter bleibt beim Wechsel der Auswahl gesetzt.
- **AC-3:** `fortschritt()` liefert `fertig`/`gesamt` aus GitHub, zählt Unter-Epics über ihre Blätter mit
  (4 von 10 im Beispiel „Bezahlen“ mit „Rückgaben“), zählt „in Arbeit“ nur aus Sitzung `working` oder
  offener Frage mit Repo + Nummer, nie über `gesamt − fertig`, leeres Epic → `gesamt` 0, alles fertig → `offen` 0.
- **AC-4:** `balken()` liefert immer einen durchgehenden Balken (auch bei mehr als 24 Teilen), Anteile
  nur für `n > 0`, Text „<f> von <g> fertig“ bzw. „noch keine Teile“, Hilfetext wörtlich wie oben.
- **AC-5:** In der Ansicht zeigt jede Epic-Zeile Balken und Text, die Projektzeile bleibt ohne Balken;
  die Zeile oben, die Erklärung und die erste Kachel folgen der Auswahl wörtlich nach den Texten oben;
  „← Alle Projekte“, Esc und die Glieder der Zeile heben die Auswahl auf; die Liste filtert nicht mehr
  nach Projektwahl.
- **AC-6:** Hinweise „unvollständig“ erscheinen nur für die gezeigte Auswahl, in der Wortwahl der drei
  Fälle; Epic fertig und noch offen und Filter ohne Treffer zeigen die Meldungen wörtlich.
- **AC-7:** `balken.js` steht in `DATEIEN` der Installation; der bestehende Cockpit-Test
  (`test_herdr_app_cockpit_1229.py`, `test_backlog_ansicht_1265.py`) bleibt grün.
- **AC-8 (Nachweis):** Vor der Auslieferung im echten Herdr-Fenster auf dem iMac angesehen (hell und
  dunkel; erfundene Daten für die Bilder); Zahlen mit GitHub verglichen für ein Projekt, ein Epic, ein
  Epic mit Unter-Epic und „Ohne Epic“; das leere Epic nur mit erfundenen Daten, weil es im echten
  Bestand keins gibt. Im Fenster ausdrücklich nicht geprüft: Klick, Esc und Zurück per Bedienung,
  Streifen „in Arbeit“, Filter bleibt gesetzt (nur durch die Tests belegt). Belege als Kommentar im Issue.

## Dateien

`core/herdr-app/openspec-cockpit/backlog.js`, `main.js`, `balken.js` (neu), `scripts/herdr_app_cockpit.py`,
`tests/test_backlog_auswahl_1290.py` (neu), `docs/bedienung.md`, `CHANGELOG.md`, `.claude-plugin/plugin.json`
(Version erst kurz vor der Auslieferung gegen den Hauptstand wählen; #1205 liefert 4.93.0).

## Test Plan

- Unit (node über pytest, Muster `test_backlog_ansicht_1265.py`): `auswahl`, `fortschritt`, `balken`,
  Hinweis-Auswahl; zuerst rot (Funktionen und `balken.js` fehlen), dann grün.
- Bestehende Cockpit-/Backlog-Tests laufen grün.
- Sicht: Ansicht mit erfundenen Daten hell und dunkel in der Vorschau, danach echtes Fenster (AC-8).
- Alternative zum Zählen von „in Arbeit“ aus Sitzungen: eigenes Label/Feld auf GitHub; verworfen, weil
  es eine neue Abfrage und Pflege bräuchte, die Sitzungsdaten liegen schon vor.

## Definition of Done

Alle AC grün, Tests grün, Version und CHANGELOG im selben PR, veröffentlicht, Beleg im echten Fenster
im Issue, Fertigmeldung per `hc send` an imac/t6p.
