---
entity_id: dirigent-auslastung-selbst-messen
type: module
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
tags: [dirigent, issue-1066]
---

# Dirigent misst die Auslastung selbst (#1066)

## Approval

- [ ] Approved

## Purpose

Der Dirigent misst Speicherdruck, Last und Kerne der Rechner selbst, statt `lage.py --kapazitaet`
aus `henemm-infra` aufzurufen. Damit wirkt die Auslastungssperre auch ohne dieses Repo.

## Source

- **File:** `core/hooks/dirigent_messung.py` (neu)
- **Identifier:** `messen`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `dirigent_rechner.kapazitaet_holen` | function | ruft die neue Messung |
| `rechner.json` (#1049) | config | Rechner, `plaetze`, `ssh`, `zugang` |

## Scope

- **Affected Files:** `core/hooks/dirigent_messung.py`, `core/hooks/dirigent_rechner.py`,
  `core/hooks/dirigent_dienst.py`, `core/commands/dirigent.md` (+ generierter Skill),
  `docs/dirigent.md`, `CHANGELOG.md`, Version, Tests
- **Estimated Changes:** ~110 LoC App-Code

## Implementation Details

```
Ein Messskript (sh) für beide Systeme: /proc/meminfo lesbar -> Linux (meminfo, loadavg,
Kernzahl), sonst macOS (sysctl: Druckstufe, hw.ncpu, vm.loadavg). Erste Zeile nennt das System.
Eigener Rechner (dirigent_rechner.eigener()): sh -c <Skript>.
Anderer Rechner mit `ssh`: ssh -o BatchMode=yes -o ConnectTimeout=5 -- <ssh> <Skript>.
Anderer Rechner ohne `ssh`: keine Messung. Rechner ohne Plätze: keine Messung.
Ergebnis: {Rechner: {erreichbar, druck, load, kerne}}; kein Rechner messbar -> None.
```

## Expected Behavior

- **Input:** Rechnerliste aus `laden()`
- **Output:** Messwerte je Rechner für das unveränderte `sperren()`
- **Side effects:** höchstens ein `ssh`-Aufruf je weiterem Rechner und Lauf, nur lesend

## Known Limitations

- Fällt nur ein einzelner Rechner aus der Messung, entsteht wie bisher keine Protokollzeile.
- Ein anderer Rechner ohne `ssh`-Eintrag wird nie gesperrt.

## Definition of Done

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Auslastungssperre wirkt ohne `henemm-infra`; am laufenden Stand liefern alte und neue Messung dieselbe Sperre
- [ ] Regressionslauf grün

## Acceptance Criteria

- **AC-1:** Given ein eigener Linux-Rechner mit weniger als 5 % verfügbarem Speicher / When die Messung läuft / Then steht er ohne `ssh` und ohne `henemm-infra` in der Sperre
  - Test: tests/test_dirigent_messung_1066.py::test_ac1_eigener_linux_kritisch
- **AC-2:** Given ein macOS-Rechner mit Druckstufe 4 oder höher / When er lokal oder per `ssh` gemessen wird / Then ist er gesperrt, Stufe 1 und 2 sperren nicht
  - Test: tests/test_dirigent_messung_1066.py::test_ac2_mac_druckstufen
- **AC-3:** Given ein Rechner mit Load gleich oder über der Kernzahl / When die Messung läuft / Then ist er gesperrt, darunter nicht (Linux und macOS)
  - Test: tests/test_dirigent_messung_1066.py::test_ac3_load_gegen_kerne
- **AC-4:** Given eine Einstellungsdatei mit weiteren Rechnern / When gemessen wird / Then gehen `ssh`-Aufrufe nur an Rechner mit `ssh` und Plätzen, der eigene wird direkt gemessen
  - Test: tests/test_dirigent_messung_1066.py::test_ac4_wege_je_rechner
- **AC-5:** Given ein nicht erreichbarer oder unlesbar antwortender Rechner / When gemessen wird / Then ist er nicht gesperrt und die übrigen werden trotzdem gemessen
  - Test: tests/test_dirigent_messung_1066.py::test_ac5_ausfall_einzeln
- **AC-6:** Given keine einzige Messung gelingt / When der Dienst läuft / Then entsteht eine Protokollzeile `kapazitaet` ohne Hinweis auf `lage.py` und nichts wird gesperrt
  - Test: tests/test_dirigent_messung_1066.py::test_ac6_alles_gescheitert
- **AC-7:** Given der Schalter `OPENSPEC_KAPAZITAET=0` ohne eingesetzten Lauf / When gemessen werden soll / Then startet kein Prozess; der Plugin-Code ruft `lage.py` nirgends mehr auf
  - Test: tests/test_dirigent_messung_1066.py::test_ac7_schalter_und_kein_lage

## Test Plan

- `pytest tests/test_dirigent_messung_1066.py tests/test_dirigent_rechner_963.py`
  (die AC-9-Tests in `_963` hängen am alten Aufruf und werden angepasst)

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Ablösung eines externen Aufrufs ohne neue Abhängigkeit, Schwellen unverändert.

## Changelog

- 2026-12-17: Initial spec created
