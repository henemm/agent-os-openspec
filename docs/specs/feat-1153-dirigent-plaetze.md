---
entity_id: feat-1153-dirigent-plaetze
type: feature
created: 2026-12-18
updated: 2026-12-18
status: draft
version: "1.0"
tags: [dirigent, herdr, plaetze, rechner, nutzungslimit]
workflow: dirigent-herdr-plaetze
---

# Neuer Dirigent 4/6: Plätze, weitere Rechner und Nutzungslimit (#1153)

## Approval

- [ ] Approved

## Purpose

Der neue Dirigent (`dirigent_herdr.py`) hat heute genau einen Platz je Epic und startet nur auf dem eigenen Rechner. Nach dieser Änderung laufen mehrere Sitzungen nebeneinander, so viele, wie die Rechner Plätze haben, auch auf anderen Rechnern (`hc run --on`); mehrere Dirigenten überbelegen keinen Rechner, und beim Nutzungslimit pausiert er bis zur Rücksetzzeit und setzt die eigenen Sitzungen dann selbst fort.

## Source

- **Files:** `core/hooks/dirigent_herdr_plaetze.py` (neu), `core/hooks/dirigent_herdr_limit.py` (neu), `core/hooks/dirigent_herdr.py`, `core/hooks/dirigent_herdr_abnahme.py`, `tests/test_dirigent_herdr_1153.py` (neu), `docs/dirigent.md`
- **Identifier:** `dirigent_herdr_plaetze.frei`, `.waehlen`, `.starten`; `dirigent_herdr_limit.beobachten`, `.fortsetzen`; `dirigent_herdr.runde`, `_planen`, `start_befehl`, `_eigene_pruefen`; `dha.schritt`
- **Wiederverwendet (unverändert):** `dirigent._bereit` (Reihenfolge, „wartet auf #N“), `dirigent_rechner` (`laden`, `eigener`, `repo_plaetze`, `ordner`, `ort_label`, `sperren`, `kapazitaet_holen`), `dirigent_limit` (`auswerten`, `erkennen`, `NACHLAUF_S`, `RUHE_S`, `FORTSETZEN`, `RUHEND`), `dirigent_messung.messen` (über `kapazitaet_holen`), `dirigent_meldung.gruende`, `dirigent_dienst.ordner`. `dirigent.py` und der alte Dirigent bleiben unverändert.

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `dirigent_rechner` | module | Rechner in Ortswahl-Reihenfolge, Plätze je Repo, Ordner je Rechner, Ortslabel, Sperre durch Auslastung |
| `dirigent_limit` | module | Limit-Meldung im Bildschirmtext erkennen, Rücksetzzeit, Fortsetzen-Text und Fristen |
| `dirigent_messung` | module | Auslastung messen (nur über `dirigent_rechner.kapazitaet_holen`) |
| `dirigent` | module | `_bereit` (Bereitschaft, Reihenfolge, Abhängigkeiten) |
| `dirigent_dienst` | module | Dirigent-Ordner (`ordner()`) für Dateisperre und `lagebild.json` (`_lesen`) |
| `dirigent_herdr_abnahme` | module | Prüfsitzung; nur die Platzfrage ändert sich |
| `dirigent_meldung` | module | Gründe für „Needs you“; ein Grund für festgehaltene Aufgaben nach dem Limit |
| `hc` | extern | `ls`, `get`, `run --on`, `kill`, `send` (Terminals auch anderer Rechner mit Adresse `<hc-Rechner>/t<N>`) |

## Scope

### Affected Files
| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/dirigent_herdr_plaetze.py | CREATE | Rechner-Zuordnung, Belegung, Ortswahl, Start unter Dateisperre, Verbindungsabriss |
| core/hooks/dirigent_herdr_limit.py | CREATE | Limit je eigener Sitzung lesen, Rechner sperren, einmal fortsetzen |
| core/hooks/dirigent_herdr.py | MODIFY | `_planen` (mehrere Starts), `start_befehl` (Rechner, Ordner), `_eigene_pruefen` (remote), `runde` (Einbindung), Gründe |
| core/hooks/dirigent_herdr_abnahme.py | MODIFY | `schritt`: Platzfrage als „lokal frei?“ statt Bool `platz` |
| tests/test_dirigent_herdr_1153.py | CREATE | Ersatz-`hc` (erweitert um Rechner), Ersatz-Messung, Tests zuerst rot |
| docs/dirigent.md | MODIFY | Abschnitt „Neuer Dirigent in der Herdr-App“: Plätze, Rechner, Limit; Satz „er tippt nie in eine Sitzung“ |

### Estimated Changes
- Files: 6
- LoC: App-Code ehrlich geschätzt ~270 (siehe „Grenzen“): `dirigent_herdr_plaetze.py` ~120, `dirigent_herdr_limit.py` ~80, `dirigent_herdr.py` ~60, `dirigent_herdr_abnahme.py` ~10; Tests und Doku zählen nicht dazu. Das Ziel von ~250 Zeilen wird damit voraussichtlich überschritten; Aufteilungsvorschlag unter „Grenzen“.

## Implementation Details

### Rechner und Zuordnung

Rechner sind die Einträge von `dirigent_rechner.laden()` in Dateireihenfolge (`rechner.json`). Der hc-Name eines Rechners R ist das optionale Feld `hc`, sonst der Wert von `ssh`. Der eigene Rechner (`dirigent_rechner.eigener`) ist immer lokal: Start ohne `--on`, seine Terminals haben keine Vorsilbe. Ein anderer Rechner ohne erkennbaren hc-Namen nimmt nichts auf (kein Raten, Zeile im Protokoll). Die Vorsilbe einer Terminaladresse (`rennwienix/t8`) wird über diese Zuordnung zu R; Terminals mit unbekannter Vorsilbe zählen auf keinem Rechner.

Ohne `rechner.json` (und ohne alte Datei) liefert `laden()` nur den eigenen Rechner mit 1 Platz: das ist das Verhalten von `_1150` bis `_1152`, ein Test sichert es.

### Plätze je Rechner

Frei auf R = `dirigent_rechner.repo_plaetze(repo, cfg)[R]` (berücksichtigt `ordner`, `ohne_repos`) minus belegt. Belegt auf R ist die Summe, jedes Terminal nur einmal (nach Adresse):

- (a) lebende Terminals auf R mit Label `openspec.dirigent_ticket` oder `openspec.dirigent_pruefung`: jeder Dirigent, auch ein anderes Epic. Eigene Sitzungen halten den Platz wie bisher, bis sie fertig oder stumm beendet sind.
- (b) sonstige lebende Claude-Terminals auf R, solange ihr Status nicht `idle`, `done` oder `blocked` ist (arbeitend oder startend). Sie werden weder übernommen noch geschlossen, nur mitgezählt. Welches Feld einer Sitzung als „Claude“ gilt (`agent` in `hc ls` oder `status.app` in `hc get`): zu prüfen im Bau.
- (c) `plaetze − frei` des alten Dirigenten für R aus `lagebild.json` (`rechner: [{name, erreichbar, plaetze, frei}]`), soweit sichtbar: nur bei `erreichbar`, und nur wenn `name` dem Namen in `rechner.json` entspricht (zu prüfen im Bau). Diese Sitzungen stammen aus der alten Herdr-Welt, die der neue Dirigent nicht sieht; sie stehen deshalb nie schon in (a) oder (b). Das Lagebild muss nach `_sperre` ohnehin frisch sein (≤15 min).

### Wahl und Start

- Erste Wahl ist der erste Rechner in Dateireihenfolge mit freiem Platz (Vorgabe PO aus #585: kein größerer Server, Entwicklungssitzungen bevorzugt auf dem iMac, Server nur als Ersatz). Das Label `ort:<Rechner>` an der Aufgabe (`ort_label`) erlaubt nur diesen Rechner. Passt keiner, startet die Aufgabe nirgends, und eine Zeile im Protokoll sagt warum. `zustand["ort"][n] = R` merkt den Ort im Prozess; ein Ort gilt bis zum Ende der Aufgabe (Issue-Kommentar aus #585).
- Remote nur, wenn `dirigent_rechner.ordner(repo, R, cfg)` einen Pfad liefert; `start_befehl` bekommt Rechner und Ordner (`--on <hc-Name> --cwd <Ordner>`), lokal bleibt `dd.repo_ordner(repo)`. Fehlt der Pfad, startet dort nichts.
- Sperre durch Auslastung: `dirigent_rechner.sperren(kapazitaet_holen())` schließt Rechner mit kritischem Druck oder voller Last für neue Starts aus, laufende bleiben. Ist keine Messung möglich, sperrt nichts (wie beim alten Dirigenten). Die Messung selbst ändert dieses Teilstück nicht (siehe „Grenzen“).
- Mehrere Aufgaben starten in derselben Runde, solange Plätze frei sind; Reihenfolge und Abhängigkeiten bleiben `_bereit`. Die Regel aus #1150 bleibt: Ist eine bereite Aufgabe fremd belegt, startet keine andere.
- Das Bild der Terminals kommt wie bisher aus `_terminals()` (`hc ls` plus `hc get` je Terminal, auch anderer Rechner). Ob `_terminals()` ohne Änderung mit Adressen mit Vorsilbe, `_traeger` und `_im_repo` mit fremden Pfaden zurechtkommt, ist zu prüfen im Bau.

### Mehrere Dirigenten überbelegen nicht

Unmittelbar vor jedem Start zählt `starten` neu (frisches `hc ls`/`hc get`) unter einer Dateisperre `fcntl.flock` auf `<dirigent-Ordner>/plaetze.lock`; die Sperre umfasst auch den `hc run`-Aufruf. Ist danach kein Platz mehr, folgt kein Start. In derselben Runde gestartete Sitzungen werden zusätzlich per Adresse gemerkt und zählen, solange ihre Adresse in der Antwort noch fehlt (kein Doppelzählen, sobald sie dort stehen); so überbelegt auch eine unveränderte `hc ls`-Antwort zwischen zwei Starts nicht.

Bekannte Grenze: Dirigenten auf verschiedenen Steuerrechnern teilen die Sperre nicht. Nachträgliches Zurücknehmen einer Überbelegung ist nicht Teil (siehe Alternativen).

### Verbindungsabriss

Ein Rechner gilt als lesbar, wenn `hc ls` ihn mit `state: connected` führt (`machines`). Rechner mit `mobil: true` sind ausgenommen: Fehlen ist dort normal, sie gelten als nicht belegt und nicht gesperrt, solange sie fehlen. Der Dirigent schreibt `zustand["ort"][n] = R` vor dem `hc run --on`-Aufruf; auch bei „Start unklar“ bleibt der Eintrag stehen. Solange ein nicht-mobiler R nicht lesbar ist:

- Aufgaben mit bekanntem Ort R gelten als belegt (kein Neustart, der Platz hält).
- Aufgaben mit unbekanntem Ort (zum Beispiel nach einem Neustart des Dirigenten) starten nirgends, solange irgendein nicht-mobiler Rechner, der sie aufnehmen könnte, nicht lesbar ist.
- Auf R wird weder gestartet noch beendet.

Nach der Rückkehr findet er die Sitzungen über ihre Labels (`hc get <R>/tN`) und macht ohne Doppelstart weiter. Sitzungen auf R, die in der Zeit selbst fertig wurden, beendet er erst nach der Rückkehr durch die normalen Regeln (`fertig`, `_stumm`).

### Prüfsitzungen (#1152)

Prüfsitzungen bleiben lokal auf dem Steuerrechner, belegen dort aber einen Platz, nicht mehr den „Platz des Epics“; fehlt dort ein Platz, startet die Prüfung nicht. `dha.schritt` bekommt statt des Bool `platz` einen Ausdruck, ob lokal ein Platz frei ist (kein Verhaltensunterschied bei einem Platz). `_eigene_pruefen` bleibt und beendet fertige und stumme eigene Sitzungen jetzt auch auf anderen Rechnern per `hc kill <R>/tN`.

### Nutzungslimit (`dirigent_herdr_limit.py`)

Quelle ist `info["screen"]` aus `hc get`, es gibt keinen Bildschirm-Nachbau. Pro Runde je **eigene** Sitzung (nicht fremde), die ruht (`idle` oder `done`) und deren Issue offen ist: `auswerten(screen, jetzt)`.

- **`bis` liegt in der Zukunft:** Rechner R ist gesperrt (`zustand["limit"][R] = bis`; bei mehreren Sitzungen gilt die größte Zeit). Dort starten keine neuen Sitzungen, auch keine Prüfsitzung; andere Rechner laufen weiter.
- **Ab `bis + NACHLAUF_S`:** `hc send <adresse>` mit `FORTSETZEN` einmal je Sitzung. Danach bleibt `RUHE_S` lang jeder weitere Anstoß aus (`zustand["fort"][adresse]`), der Rechner ist wieder frei. Die genaue Form des Aufrufs (zum Beispiel ob ein Zeilenende nötig ist): zu prüfen im Bau.
- **`bis` schon beim ersten Sehen vergangen** (`auswerten` liefert dann keine Zeit, aber die Meldungszeile): kein Sperren (#1020; Test mit Meldung von gestern). Die Sitzung bekommt trotzdem einmal `FORTSETZEN`, wenn sie ruht und die Meldung das Letzte auf dem Bildschirm ist (Neustart des Dirigenten nach der Rücksetzzeit).
- **Ohne Prozesszustand** (Neustart) liest er alles aus den Bildschirmen neu.
- **Ausnahme von „er tippt nie in eine Sitzung“:** nur dieses `FORTSETZEN`, nur an eigene Sitzungen. `docs/dirigent.md` passt den Satz entsprechend an.
- **Needs you:** Die Sperre allein ist kein Grund, nur eine Zeile im Protokoll. Hält sie eine Aufgabe mehr als 15 Minuten nach `bis` fest, gibt es einen Grund (Alltagssprache, Nummer und Rechner).

### Einbindung in `runde`

Nach `_belegung` und `_eigene_pruefen`: Limit beobachten, Rechner lesbar/gesperrt bestimmen, `dha.schritt` mit der lokalen Platzfrage, dann `_planen` mit mehreren Starts. `_planen` setzt `zustand["fertig"]` weiter nur, wenn nichts Eigenes mehr läuft (auch nicht auf einem nicht lesbaren Rechner).

## Nebenwirkungen

- Neue Datei `<dirigent-Ordner>/plaetze.lock` (leer, nur zum Sperren); `fcntl` gibt es nur auf macOS und Linux (kein Windows, wie der Rest des Dirigenten).
- Mehr `hc`-Aufrufe je Runde: ein `hc get` je Terminal auch anderer Rechner und ein zusätzliches `hc ls` für `machines`; kurz vor jedem Start eine frische Zählung. Wie lange das bei vielen Terminals dauert, ist zu prüfen im Bau.
- `hc send` ist die einzige neue schreibende Wirkung auf eine Sitzung; sonst nur `hc run`, `hc kill` wie bisher, jetzt auch auf anderen Rechnern.
- Der alte Dirigent liest weiter nur seine eigenen Dateien; er sieht Sitzungen des neuen nicht und zählt sie nicht in seine Plätze. Die Überbelegung in dieser Richtung bleibt (siehe „Grenzen“).
- Die Messung der Auslastung geschieht über `dirigent_rechner.kapazitaet_holen()`, per `ssh` auf den Rechnern mit `ssh`-Eintrag, einmal je Runde.

## Alternativen

- **Limit: Sitzung beenden und neu starten statt `FORTSETZEN`.** Geht ohne Tippen in eine Sitzung, verliert aber den Gesprächsverlauf und zählt als Start (`STARTS_MAX`). Würde gelten, wenn die Entscheidung „er tippt nie in eine Sitzung“ (#1150/#1151) Vorrang vor dem Erhalt des Gesprächs bekäme.
- **Überbelegung nachträglich zurücknehmen** (die jüngste Sitzung auf einem überbelegten Rechner beenden). Würde laufende Arbeit zerstören und widerspricht „fremde Terminals beendet er nie“ (#1150); deshalb nur Vorbeugen durch die Sperre. Kippt, wenn der PO Überbelegung über Steuerrechner hinweg lieber durch Abbruch löst.
- **Gemeinsame Platzverwaltung in einer Datei** (Plätze buchen statt aus `hc` zählen). Wäre über mehrere Steuerrechner nicht besser, würde aber die Entscheidung kippen, dass die Wahrheit in `hc` und GitHub liegt und keine zweite Ablage entsteht (#1150).
- **Rechnername ohne `hc`-Feld ableiten** (Namensvergleich nach Raten). Verworfen: kein Raten, ohne `hc`/`ssh` startet dort nichts.

## Test Plan

### Automated Tests (TDD RED)
`tests/test_dirigent_herdr_1153.py` mit dem Ersatz-`hc` aus `tests/test_dirigent_herdr_1150.py` (Hilfen `FakeHc`, `Liste`, `aufgabe`, `lagebild`, wie in `_1151`/`_1152`), als Unterklasse erweitert um `hc ls`-Antwort mit `machines` (`state`), Adressen `<Rechner>/tN`, `--on` in `run` und `send`; Ersatz-Messung und `rechner.json` in `tmp_path`. Tests zuerst rot, dann grün.

- [ ] Test 1: GIVEN keine `rechner.json` WHEN `_1150`/`_1151`/`_1152` laufen THEN grün, und es gilt nur der eigene Rechner mit 1 Platz.
- [ ] Test 2: GIVEN iMac mit 2 Plätzen vor Server mit 1 WHEN drei Aufgaben bereit sind THEN starten zwei auf dem iMac (`--on`), die dritte auf dem Server, in Dateireihenfolge.
- [ ] Test 3: GIVEN zwei Läufe (zwei Dirigenten) mit derselben Sicht WHEN beide starten wollen THEN entsteht keine Überbelegung; auch bei unveränderter `hc ls`-Antwort zwischen zwei Starts in einer Runde.
- [ ] Test 4: GIVEN Aufgabe mit Label `ort:server` WHEN der iMac frei ist THEN startet sie nur auf dem Server; ist der Server voll, startet sie nirgends, mit Zeile im Protokoll.
- [ ] Test 5: GIVEN `ordner` fehlt für das Repo auf Rechner R WHEN gestartet wird THEN startet dort nichts, und `repo_plaetze` gibt 0.
- [ ] Test 6: GIVEN `ohne_repos` enthält das Repo WHEN gestartet wird THEN keine Plätze auf R.
- [ ] Test 7: GIVEN ein Terminal mit Label `openspec.dirigent_ticket` eines anderen Epics, ein arbeitendes Claude-Terminal ohne Label und ein ruhendes WHEN die Plätze gezählt werden THEN zählen die ersten zwei, das ruhende nicht; fremde Sitzungen werden nicht beendet.
- [ ] Test 8: GIVEN `lagebild.json` mit `plaetze − frei` für R WHEN gezählt wird THEN zählt es mit, und eigene Sitzungen zählen nicht doppelt.
- [ ] Test 9: GIVEN Messung kritisch für R WHEN geplant wird THEN kein Start auf R, laufende Sitzungen bleiben; ohne Messung sperrt nichts.
- [ ] Test 10: GIVEN R fehlt oder ist nicht `connected` WHEN Aufgabe mit bekanntem Ort R geplant wird THEN kein Neustart und der Platz hält; nach der Rückkehr (Labels über `hc get <R>/tN`) geht es weiter ohne Doppelstart.
- [ ] Test 11: GIVEN Aufgabe mit unbekanntem Ort (Neustart des Dirigenten) und ein nicht-mobiler Rechner nicht lesbar WHEN geplant wird THEN startet sie nirgends.
- [ ] Test 12: GIVEN Rechner mit `mobil: true` fehlt WHEN geplant wird THEN gilt das als normal und blockiert nichts.
- [ ] Test 13: GIVEN `hc run --on R` liefert „Start unklar“ WHEN die Runde endet THEN steht `zustand["ort"][n] = R`, und nach der Rückkehr gibt es keinen zweiten Start.
- [ ] Test 14: GIVEN R nicht lesbar und eine dort fertige Sitzung WHEN geplant wird THEN wird dort nichts beendet; nach der Rückkehr beendet die normale Regel sie per `hc kill <R>/tN`.
- [ ] Test 15: GIVEN die Prüfsitzung WHEN geplant wird THEN startet sie lokal und belegt dort einen Platz; fehlt dort ein Platz, startet sie nicht.
- [ ] Test 16: GIVEN eine eigene ruhende Sitzung mit Limit-Meldung und `bis` in der Zukunft WHEN geplant wird THEN ist R gesperrt (auch für die Prüfsitzung) und ein anderer Rechner startet weiter.
- [ ] Test 17: GIVEN `jetzt ≥ bis + NACHLAUF_S` WHEN geplant wird THEN genau ein `hc send` mit `FORTSETZEN` je Sitzung, innerhalb von `RUHE_S` kein zweiter, R wieder frei.
- [ ] Test 18: GIVEN eine Meldung von gestern beim ersten Sehen WHEN geplant wird THEN sperrt R nicht (#1020), die ruhende Sitzung bekommt einmal `FORTSETZEN`.
- [ ] Test 19: GIVEN Limit-Meldung auf einer fremden Sitzung WHEN geplant wird THEN weder Sperre noch `hc send`.
- [ ] Test 20: GIVEN Sperre hält eine Aufgabe mehr als 15 Minuten nach `bis` fest WHEN die Gründe berechnet werden THEN erscheint ein Grund; vorher nur eine Protokollzeile.

## Acceptance Criteria

- **AC-1:** Given Rechner mit Plätzen in `rechner.json` und mehrere bereite Aufgaben / When die Runde läuft / Then starten so viele Sitzungen nebeneinander, wie freie Plätze da sind, in Dateireihenfolge der Rechner und in der Reihenfolge von `_bereit`.
- **AC-2:** Given eine Aufgabe mit Label `ort:<Rechner>` oder ein Repo ohne `ordner`-Eintrag oder mit `ohne_repos` auf einem Rechner / When die Runde läuft / Then startet sie nur auf dem erlaubten Rechner und sonst nirgends, mit Zeile im Protokoll.
- **AC-3:** Given Sitzungen anderer Dirigenten, sonstige arbeitende Claude-Terminals und Sitzungen des alten Dirigenten laut Lagebild / When Plätze gezählt werden / Then zählen sie mit, ohne doppelt, und fremde Sitzungen werden nie übernommen oder beendet.
- **AC-4:** Given zwei Dirigenten oder zwei Starts mit unveränderter `hc ls`-Antwort / When beide auf denselben Rechner starten wollen / Then überbelegt keiner ihn, weil jeder Start unter `plaetze.lock` frisch zählt.
- **AC-5:** Given ein Rechner führt `hc ls` nicht als `connected` / When die Runde läuft / Then startet und beendet dort nichts, Aufgaben mit bekanntem Ort starten nicht doppelt und nach der Rückkehr geht es ohne Doppelstart weiter.
- **AC-6:** Given der Aufruf `hc run --on R` endet unklar / When der Rechner zurückkehrt / Then bleibt `zustand["ort"][n] = R` erhalten und die Aufgabe wird über ihr Label wiedergefunden statt neu gestartet.
- **AC-7:** Given Messung kritisch oder voller Last für Rechner R / When die Runde läuft / Then starten dort keine neuen Sitzungen, laufende bleiben, und ohne mögliche Messung sperrt nichts.
- **AC-8:** Given eine eigene ruhende Sitzung mit Limit-Meldung und Rücksetzzeit in der Zukunft / When die Runde läuft / Then startet auf diesem Rechner nichts Neues (auch keine Prüfsitzung), andere Rechner laufen weiter.
- **AC-9:** Given die Rücksetzzeit ist plus `NACHLAUF_S` vorbei / When die Runde läuft / Then bekommt jede betroffene eigene Sitzung genau einmal `FORTSETZEN`, danach `RUHE_S` lang nichts, und der Rechner ist wieder frei.
- **AC-10:** Given eine beim ersten Sehen schon abgelaufene Limit-Meldung / When die Runde läuft / Then wird der Rechner nicht gesperrt, und die ruhende Sitzung bekommt einmal `FORTSETZEN`.
- **AC-11:** Given die Prüfsitzung aus #1152 / When die Runde läuft / Then läuft sie lokal und belegt dort einen Platz; fehlt er, startet sie nicht.
- **AC-12:** Given keine `rechner.json` und die bestehenden Tests `_1150`, `_1151`, `_1152` / When die Suite läuft / Then bleiben alle grün (eigener Rechner, 1 Platz), und `dirigent.py` samt altem Dirigenten sind unverändert.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Kein neues Muster: Die Wahrheit bleibt in `hc` und GitHub (wie #1150); die Dateisperre ist ein lokales Hilfsmittel, keine zweite Ablage. Die Ausnahme „FORTSETZEN tippen“ ist eng gefasst und wird in `docs/dirigent.md` benannt.

## Definition of Done

Neue Tests erst rot, dann grün; volle Testsuite (`pytest -n 4`) grün; CHANGELOG und Version erhöht; `docs/dirigent.md` angepasst (Plätze, Rechner, Limit, geänderter Satz zum Tippen); Lauf mit Ersatz-`hc` belegt mehrere Starts, Ort, Abriss und Limit; Issue-Kommentar mit Ergebnis; Version veröffentlicht.

## Grenzen

- **Größe:** Ziel ≤ ~250 Zeilen App-Code, Schätzung ~270 (Plätze ~120, Limit ~80, `dirigent_herdr.py` ~60, Abnahme ~10). Liegt die Summe im Bau darüber, ist das zu entscheiden, nicht stillschweigend hinzunehmen. Aufteilungsvorschlag: Das Nutzungslimit (`dirigent_herdr_limit.py`, ~80 Zeilen, AC-8 bis AC-10) als eigenes Teilstück nach Plätzen und Rechnern; es hängt nur an `runde` (gesperrte Rechner) und ändert die Plätze nicht.
- **Messung:** Das Verhalten (Suchpfad `/usr/sbin:/sbin`, 15 s je Rechner, `LC_ALL=C`) wurde im Code von `dirigent_messung.py` nicht belegt: dort stehen `MESS_TIMEOUT_S = 30`, kein `LC_ALL` und kein gesetzter Suchpfad. Ob `messen` das schon tut oder angepasst werden muss: zu prüfen im Bau; nur wiederverwenden, wo es stimmt.
- **iMac und `hc`:** Dass `hc exec --on imac hc ls` läuft, ist belegt; dass der Suchpfad dort in allen Fällen reicht, ist zu prüfen im Bau.
- **Mehrere Steuerrechner:** Die Dateisperre gilt nur auf einem Rechner; Dirigenten auf verschiedenen Steuerrechnern können überbelegen. Eine Überbelegung wird nicht zurückgenommen.
- **Alter Dirigent:** Er sieht Sitzungen des neuen nicht; der neue zählt seine nur laut Lagebild (höchstens 15 min alt, nur erreichbare Rechner).
- **Nicht belegt:** `hc send`-Syntax, Feld für „Claude“ (`agent` oder `status.app`), Verhalten von `hc get` für Terminals anderer Rechner bei Abriss (Fehlerart), `repo_from_path` für fremde Pfade, Name des Rechners im Lagebild gegen `rechner.json`; alle zu prüfen im Bau.
- **Limit:** Eine Meldung ohne lesbare Zeit zählt wie eine alte Meldung; eine gelesene, aber über 5 h entfernte Zeit beim 5-Stunden-Limit ebenfalls (Regel von `dirigent_limit`). Ruht eine Sitzung mit Meldung am Bildschirmende, wird sie fortgesetzt, auch wenn das Limit in Wahrheit noch gilt; der nächste Versuch kommt frühestens nach `RUHE_S`.
- **Nicht Teil:** Startstufe auto/vorschlagen/beobachten, Epic-Ende und Vorstellung (#1188), Umstellung von Server und iMac (#1155), Seitenleiste; der alte Dirigent bleibt unverändert.

## Changelog

- 2026-12-18: Initial spec created (#1153, Teil 4/6)
