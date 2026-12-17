---
entity_id: dirigent_probe
type: module
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
tags: [dirigent, probelauf, "1062", "1060"]
workflow: dirigent-probelauf-startstufe
---

# Dirigent: Probelauf `dirigent.py probe <Repo> #<Epic>` (#1062, Epic #1060)

## Approval

- [ ] Approved

## Purpose

Vor dem Einschalten des Dirigenten zeigt der Probelauf in Alltagssprache, was der Dienst im
nächsten Lauf täte: Aufgaben, erkannte Sitzungen, freie Plätze und die geplanten Aktionen. Er
braucht keinen angemeldeten Auftrag, führt nichts aus und schreibt keine Datei.

## Source

- **File:** `core/hooks/dirigent_probe.py` (neu) : **Identifier:** `def probe`, `def _lauf`, `def _text`
- **File:** `core/hooks/dirigent.py` : **Identifier:** `def main`, `def _ist`, `def _seit`, `def _freie_rechner`
- **File:** `core/hooks/dirigent_dienst.py` : **Identifier:** `def ist_sammeln`, `def _anstoss_verfall`
- **File:** `core/hooks/dirigent_abnahme.py` : **Identifier:** `def markieren`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `dirigent_dienst._neuer_auftrag` | function | Auftrag nur im Speicher aus Repo und Epic (nicht `auftrag_add`) |
| `dirigent_dienst._soll_von`, `ist_sammeln`, `_vorbereiten`, `_ohne_fragesitzungen`, `_eigene` | function | Dieselbe Lagebestimmung wie der Dienstlauf (`_auftrag_lauf`) |
| `dirigent.plan`, `dirigent._kandidaten` | function | Einzige Entscheidungsstelle für Aktionen und startbereite Aufgaben |
| `dirigent_abnahme.markieren` | function | Abnahme-Status ins Soll; bekommt den Schalter `nur_lesen` |
| `dirigent_fehlstart.gesperrt` | function | Nur lesen, welche Aufgaben nach zwei Fehlstarts gesperrt sind (`pruefen` nicht aufrufen, es schreibt und schließt Fenster) |
| `dirigent_wiederholung.start_gesperrt` | function | Lesen, ob `_ausfuehren` einen Start auslassen würde |
| `dirigent_limit.beobachten`, `kandidaten`, `gesperrt` | function | Nutzungslimit auf einer Kopie des Zustands |
| `dirigent_rechner.fehler`, `laden`, `kapazitaet_holen`, `sperren`, `anwenden` | function | Rechnerdatei prüfen (ohne Protokoll), Auslastung messen |
| `zustand.json`, `fehlstart.json`, `wiederholungen.json` | data | Nur gelesen |
| `docs/specs/modules/dirigent_sitzung_ohne_kennung.md` | spec | Wortlaut `melden_ohne_kennung` (#1061) wird übernommen |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/dirigent_probe.py` | CREATE | Probelauf: Lage lesen, `plan` rechnen, Text ausgeben |
| `core/hooks/dirigent.py` | MODIFY | `main` leitet `probe` weiter; `_ist` und `_seit` mit Schalter `nur_lesen`; Belegung je Rechner als eigene Funktion aus `_freie_rechner` (Verhalten gleich) |
| `core/hooks/dirigent_dienst.py` | MODIFY | `ist_sammeln` mit Schalter `nur_lesen`; reiner Teil aus `_anstoss_verfall` herausgelöst |
| `core/hooks/dirigent_abnahme.py` | MODIFY | `markieren` mit Schalter `nur_lesen` (weder speichern noch protokollieren) |
| `tests/test_dirigent_probe_1062.py` | CREATE | Tests zu allen AC |
| `docs/dirigent.md` | MODIFY | Zeile in der Tabelle „Benutzen“ samt Hinweis auf Anführungszeichen um `'#<Epic>'` |
| `core/commands/dirigent.md` | MODIFY | Probelauf in der Anleitung des Befehls |
| `skills/dirigent/SKILL.md` | MODIFY | Generat aus `core/commands/dirigent.md`, erzeugt mit `scripts/sync_skills.py` |
| `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md`, `README.md` und alle übrigen Stellen mit „4.56.0“ (Skills und Befehle, per `sync_skills.py`) | MODIFY | Nächste freie Minor-Version (Stand heute 4.56.0, also 4.57.0) |

Neue Hook-Dateien stehen in keiner Liste außerhalb von `core/hooks` und `docs` (geprüft am Beispiel
`dirigent_fenster.py`: nur im CHANGELOG erwähnt); eine Registrierung entfällt.

### Estimated Changes

- App-Code: 4 Dateien, ca. 105 bis 150 Zeilen (Probe ca. 85 bis 100, übrige zusammen ca. 25 bis 40); jede Funktion höchstens 50 Zeilen.

## Implementation Details

### 1. Aufruf und Fehler (`main`, `probe`)

`dirigent.py probe <Repo> '#<Epic>'` (die Anführungszeichen schützen `#` vor der Shell). Genau zwei
Argumente, das zweite `#<N>`; sonst druckt `probe` eine Hilfezeile mit der Form und endet mit Exit 1.
Nur die Epic-Form, keine Kette. Der Auftrag entsteht mit `_neuer_auftrag(repo, [epic])` nur im
Speicher; `auftraege.json` wird weder gelesen noch geschrieben.

Eine kaputte Rechnerdatei (`dirigent_rechner.fehler()`, nicht `_rechner_pruefen`, das protokolliert)
und ein Fehler bei Soll oder Ist (`gh`, herdr) ergeben je eine verständliche Zeile ohne Rohtext
(`Probelauf nicht möglich: <Grund>`) und Exit 1. Es wird dabei nichts geschrieben. Gelingt der Lauf,
ist der Exit 0, auch wenn keine Aktion geplant ist. Der Probelauf nimmt die Sperrdatei des Dienstes
nicht und läuft daher auch, während der Dienst läuft, und bei schon angemeldetem Epic.

### 2. Lage bestimmen, dieselbe Reihenfolge wie `_auftrag_lauf`

1. Soll (`_soll_von`), Ist (`ist_sammeln(..., nur_lesen=True)`). Im Probelauf blendet `_ist` die
   eigene Pane (`HERDR_PANE_ID`) nicht aus, damit die Lage der des Cron-Dienstes entspricht, der die
   Variable nicht hat.
2. Abnahme-Status: `dirigent_abnahme.markieren(soll, jetzt, nur_lesen=True)`.
3. `_ohne_fragesitzungen(ist)`.
4. Limit: `zustand` aus `_zustand_lesen` nur als tiefe Kopie; `dirigent_limit.beobachten` auf der
   Kopie, wie `_limit_vorab` vor den Fehlstarts; kein `_limit_ist`, kein `_zustand_sichern`.
5. Fehlstarts: `dirigent_fehlstart.vorschau(soll, ist, jetzt, limit)` mit den Limit-Einträgen der
   Kopie urteilt über denselben reinen Teil `entscheiden` wie `pruefen`, aber ohne Schreiben und ohne
   Schließen. Angenommene und verfallene Vermerke fallen weg; je gesperrter Aufgabe ein Eintrag
   `{"issue", "rechner": None, "pane": None, "fehlstart": True}` in `besetzt`. Ein fälliger Fehlstart
   (Fenster ruht nach der Frist, kein Nutzungslimit, keine Registrierung) gibt sein Fenster frei wie
   im Dienst; beim zweiten ist die Aufgabe danach gesperrt. Ist `fehlstart.json` unlesbar, gilt wie in
   `pruefen` keine Sperre im Plan, und die Startzeilen prüfen `gesperrt` wie `_ausfuehren`.
6. Der herausgelöste reine Teil von `_anstoss_verfall` ändert die Kopie und schreibt nicht
   (`_anstoss_verfall` ruft ihn auf und schreibt danach wie bisher). `_vorbereiten` ist rein und wird
   unverändert genutzt. Danach `dirigent_limit.gesperrt` auf der Kopie.
7. Auslastung: `dirigent_rechner.kapazitaet_holen` und `sperren` (nicht `_gesperrt`, das protokolliert).
   Misslingt die Messung, gilt keine Sperre, wie im Dienst.
8. `dirigent.plan(soll, dict(ist_plan, eigene=eigene), begrenzt, jetzt, frei=frei)`; `eigene` aus
   `_eigene(auftrag, soll, {})`. `plan` bleibt die einzige Entscheidungsstelle, die Probe entscheidet
   nichts selbst.

### 3. Schreibfrei

Der Probelauf legt nichts an: kein Dirigent-Ordner, keine Sperrdatei, kein Protokoll, keine
Abnahme-Ablage, kein `dirigent-seit.state` im Repo. Die Schreibstellen und ihre Umgehung:

| Schreibstelle | Umgehung |
|---|---|
| `_seit` (über `_ist`, `ist_sammeln`) | Schalter `nur_lesen` (Standard `False`) in `_seit`, `_ist`, `ist_sammeln`; `seit` wird gerechnet, die Datei nicht geschrieben. Der Schalter wird nur durchgereicht, wenn er wahr ist, damit Aufrufer und Test-Attrappen mit alter Signatur weitergehen |
| `dirigent_abnahme.markieren` | Schalter `nur_lesen`: weder `_speichern` noch `_log` |
| `dirigent_fehlstart.pruefen` | nicht aufgerufen; `vorschau` urteilt lesend über `entscheiden` (`_am_limit` nur auf einer Kopie des Vermerks) |
| `_anstoss_verfall`, `_limit_beobachten`, `_limit_ist` | reine Teile auf der Kopie des Zustands |
| `_gesperrt` | `kapazitaet_holen` und `sperren` ohne Protokollzeile |
| `run`, `_ausfuehren`, `_starten`, `_log`, `_schreiben` | nicht aufgerufen |

`run` und `_auftrag_lauf` bleiben im Verhalten unverändert (Standard `nur_lesen=False`).

### 4. Sperren beim Start (`_ausfuehren`)

`_ausfuehren` lässt einen `starten` aus, wenn `dirigent_fehlstart.gesperrt` oder
`dirigent_wiederholung.start_gesperrt` gilt. Die Probe prüft beides lesend (Aktion mit `repo` aus dem
Soll ergänzt, wie `_ausfuehren`; die Fehlstart-Sperre aus Schritt 2.5) und zeigt solche Starts als
„würde nicht starten“. Eine nach zwei Fehlstarts gesperrte Aufgabe taucht im Plan nicht als Start auf
(Schritt 2.5), erscheint aber in den Aufgaben als gesperrt und bei den Aktionen mit dem Grund.

### 5. Ausgabe (Wortlaut wörtlich; `{…}` wird ersetzt)

Abschnitte in dieser Reihenfolge, Überschriften genau so:

1. `Probelauf für {repo} #{epic}` und eine Leerzeile.
2. `Aufgaben` — je Aufgabe `  #{n}  {zustand}`, Zustand einer von: `offen`, `erledigt`, `zurückgestellt`,
   `wartet auf Vorgänger`, `offener PR`, `in Arbeit`, `geschlossen, Abnahme offen`, `gesperrt nach zwei Fehlstarts`,
   `aus anderem Repo (zählt mit)`. Rangfolge: fremd, geschlossen (erledigt oder Abnahme offen),
   zurückgestellt (Label `status:deferred`), offener PR, wartet auf Vorgänger,
   gesperrt, in Arbeit (Sitzung, Registrierung am Issue oder frischer Start), sonst offen.
3. `Erkannte Sitzungen` — je Sitzung `  #{n} auf {rechner}: {zustand}` (Zustand: `arbeitet`, `wartet auf
   dich`, `ruht`); ohne Kennung `  Fenster {pane} auf {rechner} ohne Kennung (gehört offenbar zu #{n}): {zustand}`
   bzw. `ohne erkennbare Aufgabe`; keine: `  keine`.
4. `Plätze` — je Rechner `  {rechner}: {frei} von {gesamt} frei`, `  {rechner}: gesperrt ({grund})` mit Grund
   `Auslastung zu hoch` oder `Nutzungslimit erreicht`, `  {rechner}: nicht erreichbar`.
5. `Geplant im nächsten Lauf` — je Aktion eine Zeile (Tabelle unten); keine: `  keine`.
6. `Danach an der Reihe` — je Aufgabe `  #{n} (folgt in einem der nächsten Läufe, sobald ein Platz frei ist)`;
   keine: Abschnitt entfällt. `plan` startet je Rechner höchstens eine Sitzung pro Lauf; deshalb stehen
   hier auch Aufgaben, die trotz freier Plätze erst im nächsten oder übernächsten Lauf starten.
7. Fester Schlusshinweis (eine Zeile, vorangestellt eine Leerzeile): 
   > Nichts wurde ausgeführt oder geändert. Nicht gezeigt werden: Abnahmen, die Epic-Abnahme, der Abschluss, Fragesitzungen bei Störungen, das Schließen von Fenstern ohne Kennung und die Wirkung anderer Aufträge.

Aktionszeilen (alle Arten aus `plan`; `  ` Einrückung davor):

| Art | Zeile |
|---|---|
| `starten` | `würde #{issue} auf {rechner} starten` |
| `starten`, gesperrt | `würde #{issue} nicht starten ({grund})`, Grund `zwei Fehlstarts, Start gesperrt` oder `zu viele Starts kurz hintereinander, Start gesperrt` |
| `schliessen` | `würde das Fenster von #{issue} auf {rechner} schließen (Aufgabe erledigt)` |
| fälliger Fehlstart (Schritt 2.5, vor den Aktionen aus `plan`) | `würde das Fenster von #{issue} auf {rechner} schließen (Start nicht angenommen, neuer Versuch)`, beim zweiten Fehlstart `(Start nicht angenommen, danach gesperrt)` |
| `anstossen` | `würde die ruhende Sitzung zu #{issue} auf {rechner} anstoßen` |
| `wecken` | `würde die Sitzung zu #{issue} auf {rechner} wecken (Frist {bis} ist um)` |
| `melden_rechner` | `würde melden: Rechner {rechner} ist nicht erreichbar` |
| `melden_wartet` | `würde melden: Sitzung zu #{issue} auf {rechner} wartet auf dich` |
| `melden_geplant` | `würde melden: Sitzung zu #{issue} auf {rechner} wartet planmäßig bis {bis}` |
| `melden_steht` | `würde melden: Sitzung zu #{issue} auf {rechner} steht seit {minuten} Minuten` |
| `melden_haenger` | `würde melden: Sitzung zu #{issue} auf {rechner} hängt seit {minuten} Minuten` |
| `melden_pausiert` | `würde nichts tun: Sitzung zu #{issue} auf {rechner} pausiert wegen Nutzungslimit bis {bis}` |
| `melden_ohne_kennung` | `würde melden: ` und der Text der Aktion (Wortlaut aus #1061) |
| unbekannte Art | `würde etwas tun, das der Probelauf nicht kennt: {art}` |

Die Plätze rechnet die Probe über die aus `_freie_rechner` herausgelöste Belegung je Rechner (arbeitende
Sitzungen plus frische, noch nicht erkennbare Starts); die Entscheidung über Starts bleibt in `plan`.
„Danach an der Reihe“ sind die Nummern aus `dirigent._kandidaten` ohne die Aufgaben, für die `plan`
einen Start liefert.

### Nicht Teil

Startstufe (`auto`, `vorschlagen`, `beobachten`), Grenzen je Stunde oder Tag und Label-Filter
(Issue #1109); Kettenaufträge; Abnahmen, Epic-Abnahme, Abschluss, Störungs-Fragesitzungen, Schließen
von Fenstern ohne Kennung (`dirigent_fenster`) und die Wirkung anderer Aufträge im Dienstlauf.

## Expected Behavior

- **Input:** `<Repo>` und `'#<Epic>'`; Soll von GitHub, Sitzungen von herdr, vorhandene Dateien im Dirigent-Ordner (nur lesend), Rechnerdatei.
- **Output:** Der Text aus Abschnitt 5 auf der Standardausgabe, Exit 0; bei Fehlern eine Zeile und Exit 1.
- **Side effects:** Keine. Kein Start, kein Schließen, kein Anstoßen, kein Wecken, kein Issue-Kommentar, keine Datei.

## Known Limitations

- Die Probe zeigt den Plan eines Auftrags. Ein anderer angemeldeter Auftrag kann im Dienstlauf dieselbe Aufgabe oder denselben Platz zuerst bekommen (`_eigene`, frische Starts anderer Aufträge); das zeigt der Probelauf nicht, der Schlusshinweis sagt es.
- Zwischen Probelauf und Dienstlauf kann sich die Lage ändern (Sitzungen, Auslastung, Issues); gezeigt ist die Lage zum Zeitpunkt des Aufrufs.
- Merker des Dienstes (`ohne_kennung`, `angestossen`, `geweckt`) werden gelesen; die Probe zeigt eine Meldung nicht erneut, die der Dienst schon gemeldet hat. Wiederholt sich eine Aktion nur im Plan-Weg (`dirigent.py plan`), zeigt sie die Probe wie der Dienst.
- Wie lange eine Sitzung schon steht, weiß die Probe nur aus `dirigent-seit.state` eines früheren Dienstlaufs. Lief der Dienst noch nie, beginnen die Uhren mit dem Aufruf; Anstöße und „steht“- oder „hängt“-Meldungen erscheinen dann nicht, obwohl der Dienst sie nach einigen Minuten auslösen würde.
- `dirigent.log` und `stand.json` bleiben unberührt; ein Probelauf erscheint nirgends im Protokoll.
- Abfragen von `gh` und herdr sind lesend, dauern aber wie im Dienstlauf.
- Einen fälligen zweiten Fehlstart, dessen Bildschirm der Dienst nicht lesen kann, schließt der Dienst erst im nächsten Lauf; die Probe zeigt das Schließen schon jetzt.
- Die Limit-Prüfung beobachtet nur Sitzungen des Auftrags-Repos und der übrigen Projekte aus dem Ist, nicht die eigenen Sondersitzungen des Dienstes (Fragen, Abnahmen, Abschluss).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] `dirigent.py probe <Repo> '#<Epic>'` zeigt ohne angemeldeten Auftrag, was der Dienst täte, und ändert danach keine Datei
- [ ] `docs/dirigent.md` und `core/commands/dirigent.md` erklären den Probelauf; CHANGELOG und Version sind aktualisiert
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given ein Dirigent-Ordner mit `auftraege.json`, `zustand.json`, `fehlstart.json`, `wiederholungen.json` und ein Repo mit `.claude/auftrag/dirigent-seit.state`, und eine Lage mit laufender Sitzung / When `probe <Repo> '#<Epic>'` läuft / Then sind alle Dateien im Dirigent-Ordner (auch versteckte und temporäre) Byte-gleich und `dirigent-seit.state` ist unverändert.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac1_kein_schreiben`
- **AC-2:** Given der Dirigent-Ordner existiert nicht / When `probe` läuft / Then wird er nicht angelegt (auch keine Sperrdatei, kein Protokoll) und der Exit ist 0.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac2_ordner_wird_nicht_angelegt`
- **AC-3:** Given eine Lage, in der der Dienst starten, ein Fenster schließen, anstoßen, wecken und melden würde / When `probe` läuft / Then wird kein Fernstart, kein Schließen, kein Anstoßen, kein Wecken und kein `gh`-Kommentar aufgerufen (Attrappen in `herdr_bridge` und `issue_kommentar` schlagen bei jedem Aufruf fehl) und `_ausfuehren` wird nicht aufgerufen.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac3_nichts_wird_ausgefuehrt`
- **AC-4:** Given dieselbe Lage (Soll, Sitzungen, Plätze, Zustand) / When `probe` und danach ein Dienstlauf mit denselben Attrappen laufen / Then nennt die Probe genau die Starts (Aufgabe und Rechner), die der Dienstlauf ausführt; mit Fehlstart-Sperre, Ortsregel `ort:`, vollem Rechner und Auslastungssperre je ein Fall.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac4_gleiche_startentscheidung_wie_dienstlauf`
- **AC-5:** Given eine Lage mit Aufgaben (offen, in Arbeit, erledigt, zurückgestellt, wartet auf Vorgänger, offener PR), einer erkannten Sitzung, einer Sitzung ohne Kennung, einem freien, einem vollen, einem gesperrten und einem nicht erreichbaren Rechner / When `probe` läuft / Then enthält die Ausgabe die Abschnitte `Aufgaben`, `Erkannte Sitzungen`, `Plätze`, `Geplant im nächsten Lauf` in dieser Reihenfolge mit den Zuständen und Zeilen aus Abschnitt 5; eine Lage ohne Aktion zeigt unter `Geplant im nächsten Lauf` die Zeile `  keine`.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac5_abschnitte_und_zustaende`
- **AC-6:** Given drei bereite Aufgaben und ein Rechner mit drei freien Plätzen, und als zweiter Fall eine bereite Aufgabe ohne freien Platz / When `probe` läuft / Then steht im ersten Fall eine Aufgabe unter `Geplant im nächsten Lauf` und zwei unter `Danach an der Reihe` mit dem festen Zusatz, im zweiten Fall die Aufgabe nur unter `Danach an der Reihe`; ohne solche Aufgabe fehlt der Abschnitt.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac6_nachrueckende_aufgaben`
- **AC-7:** Given eine Aufgabe mit Startsperre nach zwei Fehlstarts, eine mit Wiederholungssperre (`start_gesperrt`) / When `probe` läuft / Then steht je `würde #N nicht starten (zwei Fehlstarts, Start gesperrt)` bzw. `würde #N nicht starten (zu viele Starts kurz hintereinander, Start gesperrt)`, und keine `starten`-Zeile für sie; `fehlstart.json` und `wiederholungen.json` sind unverändert.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac7_gesperrte_starts_mit_grund`
- **AC-8:** Given kein angemeldeter Auftrag (`auftraege.json` fehlt) / When `probe <Repo> '#<Epic>'` läuft / Then zeigt sie die Lage wie bei einem angemeldeten Epic und legt keinen Auftrag an; ist dasselbe Epic schon angemeldet und der Dienst-Lauf aktiv (Sperre gehalten), läuft sie ebenfalls und `auftraege.json` bleibt gleich.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac8_ohne_auftrag_und_bei_laufendem_dienst`
- **AC-9:** Given falsche Argumente (keines, nur Repo, zwei Epics, Kettenform, `85` ohne `#`), ein Soll/Ist-Fehler und eine kaputte Rechnerdatei / When `probe` läuft / Then ist der Exit je 1 mit einer verständlichen Zeile (ohne Traceback) und es wurde keine Datei geschrieben, auch kein Protokoll.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac9_fehlerfaelle_exit_1_ohne_schreiben`
- **AC-10:** Given Aktionen aller Arten aus `plan` (`starten`, `schliessen`, `anstossen`, `wecken`, `melden_rechner`, `melden_wartet`, `melden_geplant`, `melden_steht`, `melden_haenger`, `melden_pausiert`, `melden_ohne_kennung`) und eine erfundene Art `xyz` / When die Ausgabe gebildet wird / Then steht für jede bekannte Art der Wortlaut aus Abschnitt 5 und für `xyz` `würde etwas tun, das der Probelauf nicht kennt: xyz`, ohne Absturz.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac10_alle_aktionsarten_und_unbekannte_art`
- **AC-11:** Given jede Ausgabe des Probelaufs / When sie endet / Then ist die letzte Zeile genau der Schlusshinweis aus Abschnitt 5.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac11_schlusshinweis_wortlaut`
- **AC-12:** Given ein Rechner mit pausierter Sitzung am Nutzungslimit und einer mit zu hoher Auslastung / When `probe` läuft / Then steht jeder Rechner als `gesperrt (Nutzungslimit erreicht)` bzw. `gesperrt (Auslastung zu hoch)`, es startet nichts dorthin, und `zustand.json` und `limit.json` sind unverändert.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac12_limit_und_auslastung_ohne_schreiben`
- **AC-13:** Given der Standardaufruf von `_seit`, `markieren`, `ist_sammeln` und ein Dienstlauf (`run`) wie bisher / When sie laufen / Then schreiben sie weiter `dirigent-seit.state`, die Abnahme-Ablage samt Protokollzeile und das Protokoll des Dienstes, und eine Attrappe von `_ist` oder `ist_sammeln` mit alter Signatur wird ohne den neuen Parameter aufgerufen.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac13_run_und_standardaufrufe_unveraendert`
- **AC-14:** Given die Anleitung / When der Nutzer in `docs/dirigent.md` (Tabelle „Benutzen“) und `core/commands/dirigent.md` nachliest / Then steht dort `dirigent.py probe <Repo> '#<Epic>'` mit dem Hinweis, dass nichts ausgeführt oder geändert wird; das Generat `skills/dirigent/SKILL.md` stimmt mit der Quelle überein.
  - Test: `tests/test_dirigent_probe_1062.py::test_ac14_anleitung_erklaert_den_probelauf`

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden), nur mit erfundenen Daten (Repo „demo“, Rechner
„alpha“, „beta“), ohne echtes herdr und `gh`, Dirigent-Ordner und Repo unter `tmp_path`:

- `pytest tests/test_dirigent_probe_1062.py`
- Dateibaum-Vergleich (Pfad, Inhalt, Änderungszeit) vor und nach dem Aufruf für AC-1, AC-2, AC-7, AC-9, AC-12.
- Regression: `tests/test_dirigent.py` und die übrigen `tests/test_dirigent*.py` (insbesondere
  `test_dirigent_ohne_kennung_1061.py`, `test_dirigent_doppelstart_938.py`, Abnahme- und Fehlstart-Tests)
  sowie `scripts/sync_skills.py --check`, falls vorhanden.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Neue Hilfsbefehl-Stufe nach vorhandenem Muster (`dirigent.py`-Unterbefehl, reine
  `plan`-Funktion, Schalter `nur_lesen`); keine neue Ablage, keine neue Schnittstelle. Verworfen: den
  Dienstlauf mit einem Trockenlauf-Schalter aufrufen. Ein vergessener Schreibzweig (heute `_seit`,
  `markieren`, `pruefen`, `_limit_ist`, `_log`) würde dann handeln oder schreiben; die Probe ruft
  stattdessen nur reine oder lesende Teile auf und hat keinen Weg zu `_ausfuehren`.

## Changelog

- 2026-12-17: Initial spec created
- 2026-12-17: Nach Gegenprüfung (F002 bis F007): eigene Pane, Fehlstart-Vorschau über `entscheiden`/`vorschau`, Limit vor den Fehlstarts, Ausgabezeile für fällige Fehlstarts, Version 4.60.0 (4.58.0 und 4.59.0 inzwischen vergeben)
