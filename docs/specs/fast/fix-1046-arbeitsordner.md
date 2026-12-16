---
entity_id: fix-1046-arbeitsordner
type: feature
created: 2026-12-16
updated: 2026-12-16
status: draft
version: "1.0"
tags: [dirigent, fast-track]
---

# Dirigent erkennt Sitzungen in anderen Arbeitsordnern

## Approval

- [ ] Approved

## Purpose

Der Dirigent und die Übersicht ordnen Sitzungen heute nur zu, wenn sie im Ordner des Repos laufen,
in dem die Aufgaben liegen. Wird in einem anderen Ordner gebaut, hält er das Projekt für stehend
und startet Aufgaben doppelt (Issue #1046).

## Source

- **File:** `core/hooks/lage_uebersicht.py`
- **Identifier:** `collect_sessions`
- **File:** `core/hooks/dirigent_po.py`
- **Identifier:** `_steht`
- **File:** `core/commands/dirigent.md` (Beschreibung; Skill wird daraus erzeugt)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `dirigent_rechner.laden` | Funktion | liest `rechner.json` |

## Expected Behavior

- **Input:** optionaler Eintrag je Rechner in der Einstellungsdatei des Plugins
  `~/.openspec/dirigent/rechner.json` (bzw. `$OPENSPEC_DIRIGENT_DIR`):
  `"arbeitsordner": {"<issue-repo>": ["<ordnername>", ...]}`. Ordnername = Basisname des Projektordners.
- **Output:** Sitzungen aus diesen Ordnern zählen wie Sitzungen des Issue-Repos.
- **Side effects:** keine; Starts erfolgen weiter im Ordner des Issue-Repos.

## Acceptance Criteria

- **AC-1:** Eine Sitzung in `~/flash-u_ontologie/.claude/worktrees/x` mit Issue-Angabe 88 zählt bei
  passendem Eintrag des Rechners als Sitzung für `playground-wild-poc#88`, auch mit Ersatznummer.
- **AC-2:** Der Eintrag gilt nur für den Rechner, unter dem er steht; dieselbe Sitzung auf einem
  anderen Rechner ohne Eintrag wird wie bisher nicht zugeordnet.
- **AC-3:** Sind alle offenen, nicht zurückgestellten Teile eines Repos mit `arbeitsordner`-Eintrag
  als „in Arbeit“ registriert und keine Sitzung erkannt, entsteht keine Störung `stillstand`.
- **AC-4:** Ist mindestens ein offener, nicht zurückgestellter Teil nicht registriert, wird
  Stillstand weiterhin wie bisher gemeldet, auch mit `arbeitsordner`-Eintrag.
- **AC-5:** Ohne `arbeitsordner`-Eintrag bleiben Sitzungszuordnung und Stillstand-Erkennung
  unverändert; ein fehlerhafter Eintrag (falscher Typ) wird ignoriert und führt nicht zum Abbruch.
- **AC-6:** Steht derselbe Ordnername auf einem Rechner unter zwei Repos, wird er keinem zugeordnet,
  damit keine Sitzung unter einer falschen Aufgabennummer geschlossen wird.
- **AC-7:** `arbeitsordner` kommt aus der Einstellungsdatei des Plugins; `henemm-infra` ist dafür
  nicht nötig. Die übrigen Einstellungen (Plätze, Ordner) bleiben dabei unverändert. Fehlt die Datei
  oder ist sie unlesbar, gilt für `arbeitsordner` der bisherige Pfad.

## Scope

Zuordnung in `collect_sessions`, Stillstand-Regel in `_steht`, Beschreibung im Dirigent-Befehl.
Nicht enthalten: Seitenleiste (henemm-infra), eigener Start-Ordner, Änderung der Platzzählung.

## Test Plan

- Automatisierte Tests zuerst rot, dann grün, je Kriterium AC-1 bis AC-7, mit erfundenen
  `agent list`-Antworten und Rechner-Konfigurationen.
- AC-7: Plugin-Datei in einem leeren Benutzerordner ohne `henemm-infra` wirkt; Plätze bleiben
  unverändert; fehlende oder unlesbare Plugin-Datei fällt auf den bisherigen Pfad zurück.
- Bestehende Dirigent- und Übersichtstests bleiben grün.

## Definition of Done

- Alle Kriterien durch Tests belegt, Gesamtlauf grün, Version und CHANGELOG nachgeführt,
  ausgeliefert. Der Umzug der übrigen Einstellungen folgt in #1049, Taktgeber und
  Seitenleiste in #1050.

## Known Limitations

- Wer einen Ordner einträgt, legt fest, dass Aufgabennummern dortiger Sitzungen das Issue-Repo meinen.
- Die Seitenleiste in henemm-infra nutzt die Zuordnung erst nach einem eigenen Issue dort.
- Kein eigener `start_ordner`: Starts bleiben im Ordner des Issue-Repos.

## Changelog

- 2026-12-16: Initial spec created
- 2026-12-16: Vorgabe aus dem Issue: Einstellung aus der Plugin-Datei (AC-7)
