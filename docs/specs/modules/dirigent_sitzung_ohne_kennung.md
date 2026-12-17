---
entity_id: dirigent_sitzung_ohne_kennung
type: module
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
tags: [dirigent, herdr, "1061"]
workflow: sitzung-anmelden
---

# Dirigent: Sitzung ohne Kennung erkennen und melden (#1061, Schritt 1)

## Approval

- [ ] Approved

## Purpose

Der Dirigent erkennt die Aufgabennummer einer Sitzung ohne Workflow auch dann, wenn sie am Ende des
Bereichsnamens steht, und startet die Aufgabe nicht ein zweites Mal. Hält eine solche Sitzung eine
sonst startbereite Aufgabe besetzt, sagt er das einmal, statt stillschweigend nichts zu tun.

## Source

- **File:** `core/hooks/lage_uebersicht.py` : **Identifier:** `def _ersatz_nummer`, `def parse_agents`
- **File:** `core/hooks/dirigent.py` : **Identifier:** `def plan`, `def _ist`, neu `def _ohne_kennung`
- **File:** `core/hooks/dirigent_dienst.py` : **Identifier:** `def _ausfuehren`, `def _zustand_lesen`, `def _vorbereiten`
- **File:** `core/hooks/dirigent_stoerung.py` : **Identifier:** `KLARE_ARTEN`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `docs/specs/fast/dirigent-doppelstart-938.md` | spec | Besetzt-Erkennung ohne Token (bleibt) |
| `docs/specs/fast/dirigent-doppelstart-938-nachtrag.md` | spec | AC-1 "Nummer im Label nur am Anfang" wird bewusst geändert |
| `dirigent_kandidaten` (`dirigent._kandidaten`, `_bereit`) | function | Bestimmt, ob die Aufgabe sonst bereit wäre |
| `zustand.json` | data | Merker, damit nur einmal gemeldet wird |
| `core/hooks/dirigent_fenster.py` | module | Bleibt unverändert; schliesst weiter nur nach `#N` am Namensanfang |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/lage_uebersicht.py` | MODIFY | Marke `· #N` und `#N` am Label-Ende erkennen; Feld `angemeldet` |
| `core/hooks/dirigent.py` | MODIFY | Aktion `melden_ohne_kennung` mit festem Text |
| `core/hooks/dirigent_dienst.py` | MODIFY | Merker `ohne_kennung` schreiben, lesen, an `plan` geben |
| `core/hooks/dirigent_stoerung.py` | MODIFY | `melden_ohne_kennung` in `KLARE_ARTEN` |
| `tests/test_dirigent_ohne_kennung_1061.py` | CREATE | Tests zu allen AC |
| `tests/test_dirigent_doppelstart_938.py` | MODIFY | Eine Erwartung an die neue Regel anpassen |
| `docs/dirigent.md` | MODIFY | Neue Meldung erklären |
| `CHANGELOG.md`, `.claude-plugin/plugin.json` und übrige Versionsstellen | MODIFY | Nächste freie Minor-Version (Stand heute 4.55.0) |

### Estimated Changes

- App-Code: 4 Dateien, ca. 40 bis 50 Zeilen; jede Funktion höchstens 50 Zeilen.

## Implementation Details

### 1. Nummer erkennen (`lage_uebersicht`)

Rangfolge in `_ersatz_nummer`, der erste Treffer gewinnt:

1. Marke `· #N` am Ende des Bereichs-Labels (neu)
2. Arbeitsordner endet auf `issue-<N>` (wie bisher)
3. `#N` am Titelanfang (wie bisher)
4. `#N` am Label-Anfang (wie bisher)
5. `#N` am Label-Ende, z. B. "Fundament #85" (neu)

`parse_agents` liefert zusätzlich `angemeldet` (wahr, wenn das Label mit der Marke `· #N` endet).
Die Anzeige (`render_uebersicht`) nutzt weiter nur das Token und ändert sich nicht.

**Bewusste Änderung an #938 (Nachtrag AC-1):** Bisher zählte im Label nur `#N` am Anfang. Künftig
zählt auch das Ende. Titel werden weiterhin nur am Anfang ausgewertet.

**Betroffene bestehende Tests:** `tests/test_dirigent_doppelstart_938.py::test_n_ac1_label_nur_am_anfang_und_nachrangig`
erwartet für das Label "Etwas #938" heute keine Nummer; künftig 938. Die übrigen Erwartungen dieses
Tests (Pfad vor Label, Titel vor Label, Anfang des Labels) bleiben. Weitere Tests mit dieser
Erwartung wurden beim Lesen nicht gefunden; den Nachweis liefert der Regressionslauf.

### 2. Melden (`dirigent`, `dirigent_dienst`)

`_ist` reicht `angemeldet` in den Eintrag unter `besetzt` weiter. `plan` erzeugt je Sitzung eine
Aktion `{"art": "melden_ohne_kennung", "issue", "rechner", "pane", "text"}`, wenn alles gilt:

- Die Sitzung trägt kein Token, hat ein Fenster (`pane`) und eine Ersatznummer N.
- Die Sitzung ist nicht `angemeldet` (Marke `· #N`).
- N wäre ohne diese Sitzungen bereit: offen und startbar laut `_bereit`, kein frischer Start
  (5 Minuten), keine Registrierung (`claims`), keine Sitzung mit Token für N.
- N ist nicht durch zwei Fehlstarts gesperrt (Eintrag `fehlstart`).
- Für dieses Fenster und N gibt es noch keinen Merker.

Freie Plätze spielen keine Rolle: Die Meldung betrifft die Zuordnung, nicht die Auslastung.
Bei mehreren Aufträgen meldet nur der zuständige (`_eigene_meldung`, wie bei allen `melden_*`).

Der Dienst schreibt die Aktion wie jede `melden_*`-Art als Zeile nach `dirigent.log` und merkt in
`zustand.json` unter `ohne_kennung`: `"rechner|pane" -> {"issue", "ts"}` (Muster von `angestossen`).
`_zustand_lesen` muss den Schlüssel durchreichen, sonst geht er beim nächsten Lauf verloren.
Die Art steht in `KLARE_ARTEN`, es startet also keine Fragesitzung.

### 3. Wortlaut der Meldung (wörtlich, `{rechner}` und `{n}` werden ersetzt)

> Sitzung ohne Kennung auf {rechner}: Sie gehört offenbar zu Aufgabe #{n}, ist dafür aber nicht angemeldet. Der Dirigent startet die Aufgabe deshalb nicht noch einmal. Stimmt das, ergänze am Ende des Bereichsnamens „· #{n}“. Stimmt es nicht, schließe die Sitzung.

### Nicht Teil

Befehl `/anmelden` (Schritt 2), Schliessen von Fenstern (`dirigent_fenster.py` bleibt unverändert),
herdr-Token, Seitenleiste.

## Expected Behavior

- **Input:** `agent list` und `workspace list` von herdr, Soll aus den Issues, `zustand.json`.
- **Output:** Kein zweiter Start; einmalige Meldung "Sitzung ohne Kennung".
- **Side effects:** Neuer Schlüssel `ohne_kennung` in `zustand.json`. Fehlt er, gilt er als leer
  (keine Migration nötig).

## Known Limitations

- Ein Label mit Epic-Nummer ("Fundament #60" bei Arbeit an #85) wird nicht erkannt (#1088). Abhilfe
  von Hand: Marke "· #85" anhängen.
- Warten und Hängen wird für Sitzungen ohne Token nicht gemeldet (#1075).
- Die Seitenleiste liegt in henemm-infra und erkennt `(#|-)N` bereits selbst.
- Die Meldung steht nur in `dirigent.log` (und in der Ausgabe von `dirigent.py plan`); sie wird nicht
  aktiv zugestellt. Das Protokoll behält 5000 Zeilen (rund 26 Stunden), die einmalige Meldung fällt
  danach heraus.
- Jede Zahl mit `#` am Label-Ende zählt als Aufgabennummer, auch wenn anderes gemeint ist
  (z. B. "Prüfung PR #12"). Folge: Die Aufgabe startet nicht, und ihre Registrierung wird nicht
  freigegeben, solange die Sitzung lebt; die Meldung macht den Fall sichtbar.
- Eine vom Dirigenten gestartete Sitzung, die nach 5 Minuten noch keinen Workflow hat, wird
  ebenfalls einmal gemeldet.
- Der Merker hat keinen Ablauf. Vergibt herdr dieselbe Fensterkennung später erneut für dieselbe
  Aufgabe, bleibt die Meldung aus.
- `dirigent.py plan` und `warten` kennen den Merker nicht (wie bei `anstossen`) und zeigen die
  Aktion bei jedem Aufruf.
- Die Stillstands-Regel (#943) zählt Sitzungen ohne Token unverändert nicht als arbeitend.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Läuft eine Sitzung im Bereich "Fundament #85", startet der Dirigent #85 nicht und meldet einmal "Sitzung ohne Kennung"
- [ ] `docs/dirigent.md` erklärt die Meldung, CHANGELOG und Version sind aktualisiert
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given eine Sitzung ohne Token mit Bereichs-Label "#60 Fundament · #85", Arbeitsordner auf `issue-12` und Titel "#13 X" / When die Sitzungsliste gelesen wird / Then gilt die Ersatznummer 85.
  - Test: `tests/test_dirigent_ohne_kennung_1061.py::test_ac1_marke_am_label_ende_geht_vor`
- **AC-2:** Given Sitzungen mit den Labels "Fundament #85" und "#60 Teil von #85" und eine mit Label "Fundament #85" im Ordner `issue-12` / When die Sitzungsliste gelesen wird / Then gelten in dieser Reihenfolge 85, 60 und 12; ein Titel "Etwas #78" ohne Label liefert keine Nummer.
  - Test: `tests/test_dirigent_ohne_kennung_1061.py::test_ac2_nummer_am_label_ende_nachrangig`
- **AC-3:** Given #85 ist offen und bereit und eine Sitzung ohne Token läuft im Bereich "Fundament #85" / When der Plan berechnet wird / Then gibt es keine Aktion `starten` für #85 und genau eine Aktion `melden_ohne_kennung` mit Rechner, Fenster und dem oben wörtlich festgelegten Text.
  - Test: `tests/test_dirigent_ohne_kennung_1061.py::test_ac3_meldung_mit_wortlaut_statt_start`
- **AC-4:** Given eine Sitzung ohne Token mit Ersatznummer N, und N ist frisch gestartet, registriert, durch eine Sitzung mit Token belegt, geschlossen, zurückgestellt, wartet auf einen Vorgänger oder ist nach Fehlstarts gesperrt (je ein Fall) / When der Plan berechnet wird / Then gibt es keine Aktion `melden_ohne_kennung`.
  - Test: `tests/test_dirigent_ohne_kennung_1061.py::test_ac4_keine_meldung_wenn_nicht_sonst_bereit`
- **AC-5:** Given eine Sitzung ohne Token mit Bereichs-Label "Fundament · #85" / When der Plan für das bereite #85 berechnet wird / Then gibt es weder `starten` noch `melden_ohne_kennung`.
  - Test: `tests/test_dirigent_ohne_kennung_1061.py::test_ac5_angemeldete_sitzung_wird_nicht_gemeldet`
- **AC-6:** Given eine Sitzung ohne Kennung bleibt über mehrere Dienstläufe bestehen / When der Dienst zweimal läuft / Then steht genau eine Meldungszeile in `dirigent.log` und `zustand.json` führt Fenster und Aufgabe unter `ohne_kennung`; ein zweites Fenster oder eine andere Aufgabe im selben Fenster erzeugt je eine weitere Zeile.
  - Test: `tests/test_dirigent_ohne_kennung_1061.py::test_ac6_einmal_je_fenster_und_aufgabe`
- **AC-7:** Given eine neue Meldung "Sitzung ohne Kennung" / When der Dienstlauf sie verarbeitet / Then wird keine Fragesitzung gestartet und kein Störungseintrag angelegt.
  - Test: `tests/test_dirigent_ohne_kennung_1061.py::test_ac7_keine_fragesitzung`
- **AC-8:** Given eine ruhende Sitzung ohne Token im Bereich "Fundament #41" bzw. "Fundament · #41" in einem bekannten Projekt und #41 ist geschlossen / When der Schliesslauf länger als 10 Minuten beobachtet / Then wird kein Fenster geschlossen.
  - Test: `tests/test_dirigent_ohne_kennung_1061.py::test_ac8_nummer_am_ende_schliesst_kein_fenster`
- **AC-9:** Given eine Sitzung ohne Token im Bereich "Fundament #85" / When die Plan-Fenster-Übersicht erzeugt wird / Then erscheint dort keine Aufgabe #85.
  - Test: `tests/test_dirigent_ohne_kennung_1061.py::test_ac9_uebersicht_unveraendert`
- **AC-10:** Given die Anleitung / When der Nutzer in `docs/dirigent.md` nachliest / Then findet er "Sitzung ohne Kennung" samt der Abhilfe (Marke "· #N" anhängen oder Sitzung schliessen).
  - Test: `tests/test_dirigent_ohne_kennung_1061.py::test_ac10_anleitung_erklaert_die_meldung`

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden), mit erfundenen Daten, ohne echtes herdr und gh:

- `pytest tests/test_dirigent_ohne_kennung_1061.py`
- Regression: `tests/test_dirigent_doppelstart_938.py`, `tests/test_dirigent_fenster_1071.py`,
  `tests/test_herdr_sidebar_466.py`, `tests/test_dirigent.py` und die übrigen Dirigent-Tests

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Erweiterung der bestehenden Ersatznummer (#938) um eine Namensregel und eine
  Meldungsart nach vorhandenem Muster; keine neue Ablage, keine neue Schnittstelle. Die Variantenwahl
  (Label-Zusatz statt Token oder Register) steht in `docs/context/sitzung-anmelden.md`.

## Changelog

- 2026-12-17: Initial spec created
