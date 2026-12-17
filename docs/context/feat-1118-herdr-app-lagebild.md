# Context: #1118 Lagebild als Feld in der neuen Herdr-App

## Request Summary
Feld in der Herdr-App zeichnet nur das Lagebild des Dirigent-Dienstes (keine eigene Erhebung), liest die Datei auch von einem anderen Rechner, zeigt „VERALTET“/„Dienst steht“ wie #1070, je Sitzung nur eigene Vorhaben. Fertig: Feld und Datei nennen denselben Stand. Epic #1112 (Probe nur MacBook; Server, iMac, Dirigent unverändert).

## Related Files
| Datei | Relevanz |
|---|---|
| core/herdr-app/openspec-tickets/main.js, modell.js | vorhandene Spalte rechts (#1117), nur Live-API der App |
| scripts/herdr_app_leiste.py | Layout/Installation der Spalte (268 px, rechts), einrichten/entfernen |
| core/hooks/dirigent_lagebild.py | schreiben():323, hinweis():384 (VERALTET 6 min, steht 15 min), verteilen():353 |
| core/hooks/dirigent_dienst.py:84-96 | `bereich` = HERDR_WORKSPACE_ID der führenden Sitzung |
| core/hooks/dirigent.py:438 | `lage [--json]` liest nur die Datei |
| docs/specs/fast/feat-1095-lagebild-quelle.md | Format, AC „keine eigenen Abfragen“ |
| docs/specs/modules/herdr-app-ticketspalte.md | Spec der Spalte |
| tests/test_herdr_app_ticketspalte_1117.py | verbietet im Mod fetch/exec/writeTextFile/hc u. a. |

## Datenlage
- `~/.openspec/dirigent/lagebild.json`, alle 2 Minuten; vorhaben[] {titel, bereich, zeilen[] {kennung, repo, n, titel, zustand, phase, modell, rechner, seit, grund, wartet_auf}}, rechner[], ereignisse[].
- Der Dienst schiebt Kopien per ssh an Rechner mit `ssh`-Eintrag in seiner rechner.json; in Kopien ist `bereich` = null.

## Existing Patterns
Mod = reine Zeichnung + reine Modellfunktion (`gruppen`), Farben nur aus theme(), Installation umkehrbar, mitgelieferte Mods/Layouts unverändert.

## Dependencies
Upstream: #1095 (Datei, ausgeliefert), #1117 (Spalte). Downstream: #1119 (Auswertung).

## Risks & Considerations
1. Ob die Mod-API der App Dateien lesen darf, ist offen (in der Analyse an `herdr-app --skill` prüfen); der bestehende Test schließt es derzeit per eigener Regel nicht ein.
2. Erhält das MacBook die Kopie überhaupt? Nur mit ssh-Eintrag beim Dienst (am Server nur lesen).
3. „Eigene Vorhaben“: Kopie ohne `bereich`, neue App ohne HERDR_WORKSPACE_ID. Braucht andere Zuordnung (z. B. Repo der Sitzung).
4. Alter wird mit der Uhr des Lesers gerechnet.
5. Gehört das Feld in die vorhandene Spalte (Abschnitt) statt daneben?
6. Repo öffentlich: Bilder nur mit erfundenen Daten.

## Auftrag (von der Steuerung t1 formuliert, nicht Hennings Wortlaut; bei Übergabe weitergeben)
Zuerst Analyse und Vorschau (heute neben Entwurf, hell und dunkel, mind. eine Alternative, Bilder in den Issue-Kommentar), Wahl per AskUserQuestion, dann Spec und Bau. Prüfen, ob das Feld in die vorhandene Spalte gehört. Server nur lesen; iMac/Dirigent nicht anfassen, Epic nicht anmelden. An Phasengrenzen `workflow.py handoff --same --start` mit diesem Auftrag. Nach Abschluss Ergebnis ins Issue, Kurzmeldung `hc send t1`, nur das eigene Fenster schließen.

## Analysis (Step 3 erledigt, Vorschau im Issue; PO-Wahl 2026-12-17: A, Abschnitt unter den Karten)

### Geklärte Fragen
1. **Datei lesen geht:** `readTextFile(path, {on})` aus `herdr` (`~/.config/herdr-app/herdr.d.ts:27-29`, bis 1 MiB, `on` = Maschinenname aus `hc machine ls`, null/weggelassen = hier). Kein `exec`, `hc`, ssh nötig. Datei am Server: 42 KB.
2. **Direkt vom Server lesen statt Kopie:** `on: "rennwienix"`, Pfad `.openspec/dirigent/lagebild.json` im Home dort (relativen bzw. `~`-Pfad noch am laufenden Mod prüfen). Grund: Die Kopie auf MacBook und iMac wird gerade laufend durch Testdaten überschrieben (zeitpunkt 1000000, eigenes Issue #1134); die Datei am Server ist echt. Maschinenname nicht fest einbauen (öffentliches Repo): Einstellung beim Einrichten (`scripts/herdr_app_leiste.py`), Standard = eigener Rechner.
3. **Eigene Vorhaben:** `bereich` ist eine Kennung des alten herdr, in der neuen App nicht vergleichbar. Vorschlag: Projekt der fokussierten Sitzung (`focused().cwd`, Worktree-Anteil ab, wie `projekt()` in modell.js) = Repo im `schluessel` des Vorhabens (`epic:<repo>#N`, `kette:<repo>#N>…`). Deckt die PO-Vorgabe in #1070 (13:45) „Was in anderen Projekten wartet … erscheint hier nicht“. Grenze: Ordnername muss dem Repo-Namen gleichen.
4. **Schwellen:** 6 Min „VERALTET, Stand vor N Min“, 15 Min „Dienst steht, Stand vor N Min“, sonst „Kein Lagebild vorhanden“ / „Lagebild nicht lesbar“ (`dirigent_lagebild.py:384-394`). Rechner nicht erreichbar: readTextFile lehnt ab, eigener Text nötig; letzter Stand bleibt nur mit Alter sichtbar.
5. **Test 1117 (Zeilen 145-152)** verbietet exec/hc/fetch/writeTextFile, nicht readTextFile: bleibt bestehen.
6. Neue JS-Datei muss in `DATEIEN` (`herdr_app_leiste.py:15`), sonst wird sie nicht kopiert.

### Varianten für die Vorschau
| | A (Empfehlung): Abschnitt „Lagebild“ in der vorhandenen Spalte, unter den Karten | B: eigene Spalte/eigener Block |
|---|---|---|
| Breite | 0 px zusätzlich (268 px bleiben) | rund 268 px weniger Gespräch |
| Einrichtung | Layout unverändert, auch bei von Hand geändertem Layout wirksam | Layout neu ableiten |
| Nachteil | lange Vorhaben brauchen Scrollen; fertige Zeilen einklappen | zwei Spalten rechts |

Inhalt je Vorhaben: Titel, Zeilen mit Kennung, #N, Titel, Zustand, darunter Phase · Modell · Rechner · seit; Fertiges nur als Zahl; Wartendes zusammengefasst. Kopf „LAGEBILD · Stand hh:mm“ (Text aus #1070). Reihenfolge: braucht dich, hängt fest/steht, läuft, als Nächstes, wartet.

### Betroffene Dateien (Schätzung 150 bis 200 Zeilen App-Code)
MODIFY main.js, scripts/herdr_app_leiste.py; CREATE core/herdr-app/openspec-tickets/lagebild.js (reine Funktionen), tests/test_herdr_app_lagebild_1118.py; Doku: bedienung.md:81, dirigent.md:118/133, architektur.md:563, Spec herdr-app-ticketspalte.md, CHANGELOG, Version (nächste frei nach 4.64.0). Dienst (`dirigent_*.py`) bleibt unverändert.

### Nachweis „Fertig, wenn“
Serverdatei und `herdr-app shot` zum selben Zeitpunkt vergleichen; Bild nicht veröffentlichen (private Sitzungen). Bilder fürs Issue mit erfundenen Daten in einer abgetrennten App (`HERDR_APP_HOME`), Vorlage `docs/artifacts/feat-1117-herdr-app-seitenleiste/bau.py`.

### Strategische Bewertung (Step 3)
- A trägt: rund 120 bis 150 neue Zeilen App-Code (Grenze 250 gilt je Änderung, nicht für den Bestand). B rund 170 und Layout neu ableiten.
- Laden im vorhandenen 30-s-Takt (`cx.timer.every`, `cx.spawn`, `cx.notify`), keine zweite Uhr, keine überlappenden Lesungen, `checking()`-Schutz bleibt.
- `readTextFile`: `null` = fehlt, JSON/zeitpunkt ungültig = nicht lesbar, Ablehnung = Rechner nicht erreichbar. Am laufenden Mod zu prüfen: `~`/relativer Pfad am fernen Rechner; `null` oder Ablehnung bei fehlender Datei dort. `home()` ist nur das lokale Home.
- Rechnername: Layout-Optionen taugen nicht (nur Auswahl/Schalter); möglich `content.props` am Block (`props()`), das greift aber bei von Hand geändertem Layout nicht. Alternative: Einstellungsdatei im Mod-Ordner. In der Spec festlegen.
- `zeitpunkt` in Sekunden, App rechnet in ms. `repo` kann null sein; ohne Treffer „Kein Vorhaben für <Projekt>“, nie alles zeigen.
- Test 1117 prüft Verbote nur in main.js und modell.js: auf lagebild.js erweitern.

### Verworfen
Kopie auf dem eigenen Rechner lesen: wird durch Testdaten überschrieben (#1134). Kein ADR gekippt.

### PO-Vorgabe nach der Wahl (2026-12-17, wörtlich; geht allem oben vor)
„Aber: Es geht immer um einen Epic, nicht um alle Sessions“
- Das Lagebild zeigt genau ein Epic, das der fokussierten Sitzung, nicht alle Vorhaben des Projekts (Punkt 3 oben ist überholt).
- Zuordnung technisch zu klären: z. B. Label `openspec.ticket` + Repo der fokussierten Sitzung gegen `zeilen[].repo/n`; für die führende Sitzung ohne eigenes Ticket das Epic selbst. Text für „kein Epic“ anpassen.
- Offen, vor der Spec: Vorschau anpassen und per AskUserQuestion klären, ob auch die Karten darüber (#1117) nur Sitzungen dieses Epics zeigen.

### PO-Wahl Karten (2026-12-17)
Variante 1: Auch die Karten zeigen nur Sitzungen des Epics der fokussierten Sitzung; übrige in einer aufklappbaren Zeile „N weitere Sitzungen“ + „N wartet auf dich“. Ohne Epic: alle Karten, Texte „Kein Epic für #58“ / „Kein Epic für diese Sitzung“. Bilder: epic-hell.png, epic-dunkel.png.

## Festlegungen für die Spec (2026-12-17, gehen allem oben vor)

**Quelle.** Datei `.openspec/dirigent/lagebild.json` im Benutzerordner des eingestellten Rechners, gelesen mit `readTextFile(pfad, {on})`. Einstellung als Schlüssel `dirigent` in der vorhandenen `mods/openspec-tickets/installation.json`: `{rechner, pfad}`. Gesetzt über `herdr_app_leiste.py einrichten --dirigent <Maschinenname>`; ohne Option bleibt ein früherer Wert, sonst eigener Rechner. Kein Maschinenname im Repo. Der Mod liest die Einstellung über `appHome()`. Ob ein relativer Pfad am fernen Rechner im Benutzerordner landet, ist am laufenden Mod zu prüfen (`herdr-app check` wartet asynchrone Aufgaben nicht ab); falls nicht, schreibt das Skript den absoluten Pfad in `pfad`.

**Laden.** Beim Start und im vorhandenen 30-s-Takt bei sichtbarem Fenster; nie zwei Lesungen zugleich; nach 60 s ohne Antwort gilt der Rechner als nicht erreichbar, und eine neue Lesung darf beginnen, verspätete Antworten der alten werden verworfen. Nicht bei `checking()`.

**Meldungen.** Reihenfolge wie `dirigent_lagebild.hinweis`: null → „Kein Lagebild vorhanden“; kein JSON-Objekt, `zeitpunkt` keine Zahl oder `vorhaben` keine Liste → „Lagebild nicht lesbar“; Ablehnung/Zeitablauf → „Rechner des Dirigenten nicht erreichbar“; Alter ab 15 Min „Dienst steht, Stand vor N Min“, ab 6 Min „VERALTET, Stand vor N Min“ (N abgerundet, Uhr des Lesers, `zeitpunkt` in Sekunden). Nicht erreichbar mit früher gelesenem Stand: Meldung, darunter der letzte Stand mit seiner Uhrzeit; ab 6 Min zusätzlich die Altersmeldung. Veraltete Zeilen blass. Fehlt die Datei oder ist sie unlesbar, wird kein früherer Stand gezeigt.

**Welches Epic.** Bezug ist die Karte der fokussierten Sitzung (Helfer zählen zur obersten Elternsitzung, `kartenSitzung`). Liegt der Fokus nicht auf einer Claude-Sitzung, gilt die zuletzt fokussierte weiter, solange es ihre Karte gibt. Nummer = Label `openspec.ticket`, sonst „#N“ am Anfang des Sitzungsnamens; Repo = Projektname der Karte. Treffer: Vorhaben mit `art` epic, dessen `schluessel` `epic:<repo>#<n>` ist oder das eine Zeile mit diesem `repo` und `n` hat. Mehrere Treffer: das Epic selbst, dann eines mit offener Zeile, dann das erste. Kein Treffer: „Kein Epic für #58“, ohne Nummer „Kein Epic für diese Sitzung“; nie ein anderes Epic zeigen.

**Karten.** Mit Epic: nur Karten, die nach derselben Regel zu diesem Epic gehören, in den bisherigen Gruppen. Darunter eine Zeile „4 weitere Sitzungen“ (Einzahl „1 weitere Sitzung“), bei Bedarf rot „1 wartet auf dich“ (Mehrzahl „2 warten auf dich“, gezählt werden die Karten unter „Du bist dran“); Klick klappt die übrigen Karten in ihren Gruppen auf und wieder zu. Ohne weitere Sitzungen keine Zeile. Ohne Epic (auch bei fehlendem Lagebild): alle Karten wie heute.

**Abschnitt Lagebild** unter den Karten, getrennt durch eine Linie, im selben Scrollbereich. Kopf „LAGEBILD · Stand 14:32“. Dann „Epic #200“ + Repo-Name und rechts „3 fertig“ (nur Zustand `fertig`, 0 entfällt). **Abweichung von der Vorschau:** Der Name des Epics („Belege teilen“) steht nicht in der Datei; der Dienst bleibt unverändert, also „Epic #200 kassenbuch“. Bei `ausfall` zusätzlich „Ausfall, Stand 14:02“ (Wortlaut wie `dirigent.py lage`).
Zeilen: Symbol, „#N“ + Titel, rechts die Kennung aus der Datei (z. B. A61); darunter der Text. Reihenfolge: wartet_auf_po, haengt_fest, steht, arbeitet, ausgeliefert, als_naechstes, wartet, unbekannte; innerhalb wie in der Datei.
Text: wartet_auf_po „wartet auf dich · Phase · Dauer“; haengt_fest „hängt fest · wartet auf #x“ (`fremde_vorgaenger`, sonst `wartet_auf`); steht „steht · Phase · Modell · Rechner · Dauer“, ohne Phase mit `grund`; arbeitet „Phase · Modell · Rechner · Dauer“, ohne Phase beginnt der Text mit „arbeitet“; ausgeliefert „ausgeliefert“; als_naechstes „als Nächstes“; wartet „wartet auf #221, #223“ (anderes Repo: „repo#n“), ohne Vorgänger „wartet“ + `grund`; unbekannter Zustand unverändert. Fehlende Teile entfallen. Phasennamen aus `SCHRITTE` (phase1_context Kontext, phase2_analyse Analyse, phase3_spec Spezifikation, phase4_approved Freigegeben, phase5_tdd_red Tests, phase6_implement Umsetzung, phase6b_adversary Gegenprüfung, phase7_validate Abnahme, phase8_complete Auslieferung), unbekannte entfallen.
Symbole: rot (wartet_auf_po, haengt_fest, steht), Ring drehend (arbeitet), leerer Ring (ausgeliefert, als_naechstes), Uhr (wartet). Farben nur aus theme(). Kein Klick auf Lagebild-Zeilen.

**Robustheit.** Einzelne kaputte Vorhaben/Zeilen (kein Objekt) werden übersprungen, die Spalte fällt nie aus.

**Grenzen.** Nur Epics, keine Ketten (PO: „immer ein Epic“). Nur beim Dirigenten angemeldete Epics. Ordnername muss dem Repo-Namen gleichen. Dienst und Server unverändert.

**Dateien.** CREATE `core/herdr-app/openspec-tickets/lagebild.js` (reine Funktionen, kein Import), `tests/test_herdr_app_lagebild_1118.py`; MODIFY `main.js`, `modell.js`, `scripts/herdr_app_leiste.py` (DATEIEN, `--dirigent`), Test 1117 (Verbote auch für lagebild.js), Doku `docs/bedienung.md`, `docs/dirigent.md`, `docs/architektur.md`, CHANGELOG, Version. Schätzung 200 Zeilen App-Code, Grenze 250.

**Nachweis „Fertig, wenn“.** In der echten App: Serverdatei und `herdr-app shot` zum selben Zeitpunkt vergleichen (Stand-Uhrzeit, Zeilen, Zustände); Bild nicht veröffentlichen. Öffentliche Bilder nur mit erfundenen Daten.

## Stand nach Phase 6b (2026-12-17, für /60-validate)

- Gegenprüfung VERIFIED (2 Runden). Gesamtlauf 7071 grün ohne test_evidence_gate_447 und test_volllauf_sperre_1033: deren 58 Fehler stehen identisch auf unverändertem origin/main (nur Mac), Issue #1139.
- Laufzeitbeleg in der echten App erbracht: Mod aus diesem Stand eingerichtet (`--dirigent rennwienix`), relativer Pfad am fernen Rechner funktioniert, Stand-Uhrzeit, Zeilen und Zustände gleich der Serverdatei (Epic #1060 per vorübergehend erzwungenem Bezug in der installierten Kopie, danach wiederhergestellt). Bilder mit echten Daten nicht veröffentlichen.
- Randnotiz verdecktes Fenster: Issue #1140.
- Nach der Auslieferung: aus der installierten Version neu einrichten, Ergebnis ins Issue, `hc send t1`.
- Hennings Frage, ob der Workflow zu schwer ist, ist in dieser Sitzung beantwortet (Empfehlung: erst messen, Aufwand innerhalb der Phasen kürzen).
