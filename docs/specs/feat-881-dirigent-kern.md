---
entity_id: feat-881-dirigent-kern
type: module
created: 2026-12-13
updated: 2026-12-13
status: draft
version: "1.0"
tags: [dirigent, epic, auslastung, plugin]
workflow: dirigent-modus
---

# Dirigentenmodus, Schritt 1: Plugin-Kern und Befehl /dirigent

## Approval

- [ ] Approved

## Purpose

Eine Sitzung wird per `/dirigent <Repo> #<Epic>` zum Dirigenten eines Epics. Sie gleicht regelbasiert (ohne Modell) Soll (offene Epic-Kinder in Plan-Reihenfolge) mit Ist (herdr-Sitzungen aller Rechner, Claims, frisch Gestartetes) ab, füllt freie Plätze, schließt Fertiges und meldet Wartestellen und Hänger. Hauptziel des PO: alle Rechner möglichst ausgelastet, ohne dass der Dirigent das Nachsehen vergisst.

## Source

- **File:** `core/hooks/dirigent.py` (neu), `core/commands/dirigent.md` (neu)
- **Identifier:** `plan(soll, ist, plaetze, jetzt)`, CLI `dirigent.py plan|warten`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `core/hooks/lage_uebersicht.py` (`collect_sessions`) | module | Ist-Quelle: Sitzungen aller Rechner, Zustand, Phase, nicht erreichbare Rechner |
| `core/hooks/next_suggestion.py` (`_fetch_session`, `_session_choice`) | module | Soll-Quelle: Epic-Kinder in Plan-Reihenfolge, Filter belegt/offener PR |
| `core/hooks/hook_utils.py` (`auftrag_*`) | module | Dirigenten-Zustand je Sitzung (Epic, Repo, Plätze, `gestartet_um`, Sperre), überlebt `/clear` |
| `core/hooks/herdr_bridge.py` (`start_session`, `start_session_remote`) | module | Start frischer Sitzungen, lokal und per `--machine` |
| `core/workflow.py claim` | script | Claim vor Start (gegen Doppelstart) |
| `close_predecessor` / `_hc_close` | function | Schließen fertiger Sitzungen; `herdr-aufraeumer.py` bleibt Rückfall |
| `unteraufgaben-seitenleiste.sh --epic` (henemm-infra) | script | Seitenleiste für den PO, unverändert genutzt |
| `scripts/sync_skills.py` | script | Erzeugt `skills/` aus `core/commands/` |

## Scope

- **Affected Files:**
  - `core/hooks/dirigent.py` (CREATE, ca. 200 Z.)
  - `core/hooks/hook_utils.py` (MODIFY, Auftrag-Felder Epic/Repo/Plätze/`gestartet_um`/Sperre, ca. 30 Z.)
  - `core/commands/dirigent.md` (CREATE, Befehlstext, ca. 60 Z.)
  - `tests/test_dirigent.py` (CREATE)
  - `skills/dirigent/SKILL.md` (generiert per `scripts/sync_skills.py`, zählt nicht als App-Code)
- **Estimated Changes:** höchstens 250 Z. App-Code, höchstens 5 Dateien; jede Funktion in `plan()`-Nähe höchstens 50 Z.

## Implementation Details

Zwei Schichten, getrennt nach I/O:

1. **Reine Funktion** `plan(soll, ist, plaetze, jetzt) -> list[Aktion]`, ohne I/O. Eingaben sind einfache Datenstrukturen (Soll: Epic-Kinder in Plan-Reihenfolge mit Status, Labels, Vorgängern; Ist: Sitzungen mit Rechner, Issue, Zustand, Phase, „unverändert seit“, Claims, `gestartet_um`; Plätze: Rechner auf Anzahl, nicht erreichbar = 0). Aktionsarten: `starten`, `schliessen`, `melden_wartet`, `melden_steht`, `melden_haenger`.
2. **CLI-Hülle** mit Unterbefehlen. `plan` sammelt Ist/Soll über die Bausteine und gibt die Aktionen zeilenweise aus. `warten` ruft den Plan wiederholt auf (injizierbare Uhr und Quelle), blockiert bis sich der Plan ändert, höchstens 20 min, Entprellen 60 s, gibt das Ereignis aus und endet mit Exit 0.

Verbindliche Regeln:

- **Plätze** (PO-Entscheidung 2026-12-13): iMac 5, Server 2, MacBook Pro 4, MacBook Air 0. Nicht erreichbarer Rechner = 0 Plätze und eine Meldung an den PO, kein Telegram.
- **Belegt** = herdr-Sitzung am Issue ODER aktiver Claim ODER Start vor weniger als 5 min (`gestartet_um`). Gestartet-aber-unsichtbar zählt damit als belegt.
- **Bereit** = offenes Epic-Kind ohne Sitzung, Claim und offenen PR, nicht `status:deferred`, Vorgänger („wartet auf #X“ / „blocked by #X“) erledigt.
- **Reihenfolge** = Plan-Reihenfolge des Epics; höchstens ein Start je Runde und Rechner; Ortswahl iMac vor Server vor MacBook Pro.
- **„steht“** = Zustand unverändert länger als Schwelle je Phase: Analyse/Spec 20, RED 20, Implementierung 30, Validierung/Gegenprüfung 25, unbekannt 10 min. 2× Schwelle = `melden_haenger`. „wartet auf dich“ löst sofort `melden_wartet` aus.
- **Idempotenz**: zweimal `plan` auf gleichem Ist liefert gleiche Aktionen.
- **Sperre**: ein Dirigent je Epic (Feld im Auftrag); ein zweiter Start desselben Epics wird abgelehnt.
- Telegram wird in diesem Schritt nicht angebunden.

**Befehl** `core/commands/dirigent.md` (Quelle; `skills/` wird per `scripts/sync_skills.py` erzeugt): Schleife plan, Aktionen ausführen (Start über `herdr_bridge.start_session` bzw. `start_session_remote` plus `workflow.py claim`; Schließen über `close_predecessor`/`_hc_close`, „schon weg“ gilt als Erfolg; Meldungen an den PO), danach `dirigent.py warten` im Hintergrund neu scharf schalten. Das Neu-Scharfschalten ist in jeder Runde Pflicht. Die Seitenleiste kommt aus dem bestehenden Skript `unteraufgaben-seitenleiste.sh --epic`.

## Expected Behavior

- **Input:** Epic-Nummer und Repo (Befehl), Soll/Ist/Plätze/Zeit (`plan`).
- **Output:** Liste von Aktionen, zeilenweise per CLI; `warten` gibt das auslösende Ereignis aus und endet mit Exit 0.
- **Side effects:** Nur die Befehlsschleife startet, schließt und meldet. `dirigent.py` selbst startet nichts; Start bleibt Sache der Claude-Sitzung.

## Known Limitations

- Leiste bleibt unverändert: kein Einklappen Fertiger, kein „Braucht dich“-Block, kein „steht seit“, keine freien Plätze (Folge-Issue 2).
- Plätze sind fest hinterlegt; Kapazität als JSON aus `lage.py` fehlt (Folge-Issue 3). `MAX_SITZUNGEN=4` in infra passt nicht zu iMac 5.
- Abstimmung mit `herdr-aufraeumer`, Telegram bei Rechner-Ausfall und Regeltext in CLAUDE.md folgen später (Folge-Issue 4).

## Out of Scope (eigene Folge-Issues)

1. Leisten-Umbau in henemm-infra (Fertige einklappen, Block „Braucht dich“, „steht seit“, Titel statt Nummer, freie Plätze).
2. Kapazität je Rechner als JSON aus `lage.py`.
3. Abstimmung mit `herdr-aufraeumer`, Telegram nur bei Rechner-Ausfall, Umstellen des Regeltexts auf `/dirigent`.

## Alternativen

- **B, Dienst in infra `lage.py`: verworfen.** Ein Dienst, der selbst startet, kippt die Festlegung „Start nur durch Claude-Sitzung“ und „herdr tippt nie“ (`docs/architektur.md`, #662/#663). Dazu kämen ca. 300 Z. in eine schon 836 Z. große Datei.
- **C, nur Befehlstext: verworfen.** Löst das Vergessen nicht: Ohne regelbasierte Schleife und Wecker hängt die Auslastung am Gedächtnis der Sitzung.
- **A, Plugin-Kern mit `/dirigent`: gewählt.** Regelbasiert, idempotent, praktisch ohne Token im Ruhezustand.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] `/dirigent <Repo> #<Epic>` füllt in einer Runde freie Plätze, ohne Plätze zu überschreiten und ohne Doppelstart, und meldet Wartestellen und Hänger
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given iMac 5, Server 2, MacBook Pro 4, MacBook Air 0 Plätze und genug bereite Issues / When `plan` läuft / Then enthält das Ergebnis keine Start-Aktion für MacBook Air und je Rechner höchstens einen Start.
  - Test: tests/test_dirigent.py::test_plaetze_und_ein_start_je_rechner
- **AC-2:** Given ein Rechner ist nicht erreichbar / When `plan` läuft / Then zählt er mit 0 Plätzen, es gibt keinen Start dorthin und eine Meldung, aber keinen Telegram-Aufruf.
  - Test: tests/test_dirigent.py::test_nicht_erreichbar_null_plaetze_meldung
- **AC-3:** Given ein Issue hat eine herdr-Sitzung, einen aktiven Claim oder einen Start vor weniger als 5 min / When `plan` läuft / Then wird es nicht erneut gestartet; bei Start vor 5 min oder mehr ohne Sitzung und Claim ist es wieder bereit.
  - Test: tests/test_dirigent.py::test_belegt_durch_sitzung_claim_oder_frischen_start
- **AC-4:** Given offene Epic-Kinder, davon eines `status:deferred`, eines mit offenem PR und eines mit unerledigtem Vorgänger („wartet auf #X“ oder „blocked by #X“) / When `plan` läuft / Then wird keines davon gestartet, nach Erledigung des Vorgängers aber das dritte.
  - Test: tests/test_dirigent.py::test_bereit_filter_und_vorgaenger
- **AC-5:** Given mehrere bereite Issues und mehr freie Plätze als Starts je Runde / When `plan` läuft / Then folgen die Starts der Plan-Reihenfolge des Epics und der Ortswahl iMac vor Server vor MacBook Pro.
  - Test: tests/test_dirigent.py::test_reihenfolge_und_ortswahl
- **AC-6:** Given eine Sitzung in einer Phase bleibt länger als deren Schwelle (Analyse/Spec 20, RED 20, Implementierung 30, Validierung/Gegenprüfung 25, unbekannt 10 min) unverändert / When `plan` läuft / Then enthält das Ergebnis `melden_steht`, und ab 2× Schwelle `melden_haenger`.
  - Test: tests/test_dirigent.py::test_steht_und_haenger_schwellen_je_phase
- **AC-7:** Given eine Sitzung im Zustand „wartet auf dich“ / When `plan` läuft / Then enthält das Ergebnis sofort `melden_wartet`, ohne Wartezeit.
  - Test: tests/test_dirigent.py::test_wartet_auf_dich_sofort
- **AC-8:** Given ein fertiges Issue mit noch offener Sitzung / When `plan` läuft / Then enthält das Ergebnis eine `schliessen`-Aktion für diese Sitzung.
  - Test: tests/test_dirigent.py::test_fertige_sitzung_schliessen
- **AC-9:** Given identische Eingaben (Soll, Ist, Plätze, Zeit) / When `plan` zweimal läuft / Then sind beide Aktionslisten gleich, und ein gestartet-aber-unsichtbares Issue löst keinen zweiten Start aus.
  - Test: tests/test_dirigent.py::test_plan_idempotent
- **AC-10:** Given eine injizierte Uhr und Quelle, deren Plan sich nach einer Weile ändert / When `warten` läuft / Then gibt es das Ereignis aus und endet mit Exit 0, nach Entprellen von 60 s und spätestens nach 20 min, auch ohne Änderung.
  - Test: tests/test_dirigent.py::test_warten_aendert_entprellt_und_zeitlimit
- **AC-11:** Given für ein Epic läuft schon ein Dirigent (Sperre im Auftrag) / When eine zweite Sitzung denselben Epic übernehmen will / Then wird das abgelehnt, und die Auftrag-Felder Epic, Repo, Plätze, `gestartet_um` je Issue bleiben nach `/clear` lesbar.
  - Test: tests/test_dirigent.py::test_sperre_ein_dirigent_je_epic
- **AC-12:** Given `core/commands/dirigent.md` als Quelle / When `scripts/sync_skills.py` läuft / Then entsteht `skills/dirigent/SKILL.md`, und der Befehlstext enthält die Schritte plan, Ausführen und `dirigent.py warten` im Hintergrund.
  - Test: tests/test_dirigent.py::test_befehl_und_skill_vorhanden

> Die Test-Zuordnung steht bereits hier. Nach der Freigabe ist diese Datei eingefroren (#230); Korrekturen gehören in die TDD-RED-Artefakte.

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):

- `pytest tests/test_dirigent.py` (`plan` vollständig mit erfundenen Daten ohne I/O; `warten` mit injizierter Uhr und Quelle)
- Regressionslauf der bestehenden Tests zu `lage_uebersicht`, `next_suggestion`, `hook_utils` (Auftrag)

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Entscheidung folgt den bestehenden Festlegungen (Start nur durch Claude-Sitzung, herdr tippt nie; `docs/architektur.md`, #662/#663). Eine neue ADR ist nicht nötig. Variante B würde diese Festlegung kippen und bräuchte eine eigene ADR.

## Changelog

- 2026-12-13: Initial spec created
