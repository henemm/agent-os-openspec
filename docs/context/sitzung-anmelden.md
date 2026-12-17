# Kontext: Sitzung ohne Workflow an einem Issue anmelden (#1061, Epic #1060)

## Anfrage
Sitzungen ohne Workflow sind für Dirigent und Seitenleiste unsichtbar (Doppelstart-Gefahr). Gewünscht:
Anmelde-Befehl (z. B. `/anmelden #85`) und kein Start, wenn ein Bereich mit `#N` im selben Arbeitsordner läuft,
stattdessen Meldung „Sitzung ohne Kennung“.

## Stand im Code (4.54.0)
| Stelle | Befund |
|---|---|
| `core/hooks/herdr_bridge.py:268-365` | Token `issue` setzt nur ein aktiver Workflow; `report_active()` beim Sitzungsstart räumt ohne Workflow alle Tokens |
| `core/hooks/lage_uebersicht.py:44,190-233` | `_ersatz_nummer`: Pfad `issue-<N>`, Titel/Label nur mit `#N` am Anfang |
| `core/hooks/dirigent.py:353,500-536` | tokenlose Sitzungen mit Ersatznummer sind `besetzt` (kein Doppelstart, #938), ohne Meldung |
| `core/hooks/dirigent_fenster.py:106-121` | „tokenlos“ = weder `issue` noch `phase`; Ruheregel zum Schließen (#1071) |
| `core/hooks/session_singleton_guard.py:871-936` | `claim --issue` schreibt nur ins Register, kein herdr-Token |
| Seitenleiste | Skript liegt in henemm-infra, liest die herdr-Tokens |

## Ähnliche Lösungen und Specs
`docs/specs/fast/dirigent-doppelstart-938.md` samt Nachtrag (Nummer nur am Anfang; sonst unbesetzt),
`docs/specs/modules/dirigent_fenster_ohne_workflow.md` (#1071).

## Abhängigkeiten
Tests: `tests/test_dirigent_doppelstart_938.py`, `test_dirigent_fenster_1071.py`, `test_herdr_sidebar_466.py`,
`test_session_singleton_guard.py`, `test_dirigent.py`. Neuer Befehl: `core/commands/*.md` +
`scripts/sync_skills.py`, `docs/bedienung.md`, `docs/dirigent.md`.

## Risiken
- Eingriff in automatisches Starten und Schließen von Fenstern.
- Mit Token `issue` gilt eine angemeldete Sitzung nicht mehr als tokenlos: bei geschlossenem Issue sofort
  `schliessen`, auch während sie arbeitet (#1074). Angemeldete Sitzungen brauchen die Ruheregel.
- Die Anmeldung muss den Sitzungsstart (`report_active`) überleben.
- Labels können die Epic-Nummer tragen („Fundament #60“ bei Arbeit an #85); das löst nur die Anmeldung.
- #1076 ist am Dirigenten in Arbeit (Überschneidung möglich). Abgrenzung: #1075, #1084.
- Vorbedingungen des Issues: #1050 (prüfen), #1071 (erledigt).

## Analysis

**Art:** Feature mit Fehleranteil (Doppelstart-Gefahr).

**Korrektur zum Stand oben:** Die Seitenleiste liest das Token `issue` nicht. `henemm-infra/scripts/seitenleiste.py::passt`
sucht `(#|-)N( |-|$)` in Token `wf`, Arbeitsordner und Bereichs-Label.

| Variante | Zeilen | Eigene Ablage | Leiste sofort | übersteht Sitzungsstart | Haken |
|---|---|---|---|---|---|
| A Token `issue`, `clear()` verschont es | 90-140 | nein | nein | nur mit Umbau | kippt #466 AC-11, #1074 |
| B eigenes Token `anmeld` | 40-70 | nein | nein | ja | Leiste braucht Umbau in henemm-infra |
| **C Label-Zusatz ` · #N`** | 60-90 | nein | ja | ja | kippt #938 Nachtrag AC-1 |
| D Register rechnerübergreifend | 150+ | ja | nein | ja | zweite Wahrheit neben herdr |

**Entscheidung (Tech Lead): C, in zwei Schritten.**
- Schritt 1 (dieser Workflow, #1061): `lage_uebersicht._ersatz_nummer` erkennt zuerst die Marke `· #N` am Label-Ende,
  dann wie bisher, zuletzt `#N` am Label-Ende. `dirigent.py` meldet „Sitzung ohne Kennung“, nur wenn die Aufgabe
  sonst bereit wäre, nicht frisch gestartet und nicht angemeldet. Art in `dirigent_stoerung.KLARE_ARTEN`,
  einmal je Fenster und Aufgabe (Merker in `zustand.json`).
- Schritt 2 (eigenes Issue): `/anmelden #N` hängt die Marke ans Label (`herdr workspace rename`);
  `dirigent_fenster` schließt angemeldete Fenster nicht über den Namen.
- Anhängen statt voranstellen: `#N` am Label-Anfang gilt als Epic-Nummer bzw. gibt das Fenster zum Schließen frei.

**Grenzen:** Angemeldete Sitzungen gelten als besetzt und stehen in der Leiste, Warten/Hängen wird nicht gemeldet (#1075).
**Reihenfolge:** `dirigent.py` erst nach Merge von #1076 anfassen (dort in Arbeit), vorher `origin/main` prüfen.
**Umfang Schritt 1:** 3-4 Code-Dateien, ca. 40-50 Zeilen. Risiko mittel (automatisches Starten).
