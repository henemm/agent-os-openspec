---
entity_id: anzeige-auto-modus-fehlschlag
type: bugfix
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
workflow: fix-1072-anzeige-auto-modus
tags: [anzeige, endzustand, auto-modus, dirigent]
---

# Auto-Modus verlangt vom PO keinen Befehl, den Claude selbst ausführt (Issue #1072, Epic #1060)

## Approval

- [ ] Approved

## Purpose

Im Autonomie-Modus `auto` fordert keine ❗-Zeile den PO zu einem Slash-Befehl auf, den Claude selbst ausführen kann. Eine gescheiterte Auslieferung oder ein gescheitertes Deploy meldet Claude als eigene Arbeit (⏳), und eine ruhende Sitzung stößt der Dirigent an. Der Modus `manual` bleibt unverändert.

## Source

- **File:** `core/hooks/workflow.py`
- **Identifier:** `end_state`, `_end_state_ship`, `_end_state_final`, `_end_state_shipped`, `_end_state_steps`, `_end_state_queue`, `cmd_deploy_status`
- **File:** `core/hooks/herdr_bridge.py`
- **Identifier:** `build_report`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `workflow.waiting_note` | function | Gültiger Wartevermerk (#1011), bleibt unverändert |
| `workflow.end_state_kwargs` | function | Deploy-Modus, `deploy.autonomous`, `auto_mode` für die Seitenleiste |
| `workflow._parse_time` | function | Vergleich `waiting_at` mit `ship_at` bzw. `deploy_at` |
| `dirigent.stehend`, `dirigent._anstoss_aktion` | function | Anstoßen (#913), bleibt unverändert |
| `dirigent.phase_schluessel` | function | `8/8 SHIP` und `8/8 DEPLOY` gelten nicht als fertig, bleibt unverändert |
| `dirigent_wiederholung` | module | Bremse bei wiederholtem Anstoßen (#916), bleibt unverändert |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/workflow.py` | MODIFY | Zeilen im Auto-Modus, Altersregel für den Vermerk, Meldung aus `deploy-status` |
| `core/hooks/herdr_bridge.py` | MODIFY | `next` aus `cmd`, Stand `DEPLOY` |
| `core/commands/60-validate.md` | MODIFY | Fehlschlag selbst beheben, Vermerk setzen |
| `core/commands/70-deploy.md` | MODIFY | Fehlschlag bei `deploy.autonomous` selbst beheben |
| `skills/` | MODIFY | Generat aus `scripts/sync_skills.py` |
| `docs/bedienung.md`, `docs/dirigent.md` | MODIFY | Verhalten im Auto-Modus beschreiben |
| `CHANGELOG.md`, `.claude-plugin/plugin.json` | MODIFY | Eintrag und Patch-Version 4.52.3 |
| `tests/test_anzeige_auto_modus_1072.py` | CREATE | Tests zu allen ACs |
| `tests/test_plan_kopf_und_auslieferung_612.py` | MODIFY | Fall `failed` im Auto-Modus |
| `tests/test_du_zeile_773.py` | MODIFY | `/00-intake` im Auto-Modus als Frage |
| `tests/test_ship_endstate_1015.py` | MODIFY | Ausgeliefert, nicht abgeschlossen: ⏳ statt ❗ |
| `tests/test_ship_upgrade_plan_1021.py` | MODIFY | Direkt-Weg nach Auslieferung: ⏳ statt ❗ |
| `tests/test_endzustand_550.py` | MODIFY nur bei Bedarf | Ruft ohne `auto_mode` auf, sollte unverändert grün sein |

### Estimated Changes

- Files: etwa 14 (ohne Generat), davon 2 mit Programmcode
- LoC: etwa +120/-20 im Programmcode

## Implementation Details

„Auto-Modus“ heißt `auto_mode is True`. Ohne ihn bleibt jeder Zweig wörtlich wie heute.

### 1. Alltagssprache für den Grund

Eine reine Funktion ordnet `ship_note` bzw. `deploy_note` per fester Textsuche einem Satz zu (erster Treffer gewinnt, keine Modellübersetzung):

| Die Notiz enthält | Grund in der Zeile |
|---|---|
| `CI rot` | `eine automatische Prüfung ist fehlgeschlagen` |
| `Push fehlgeschlagen` | `das Hochladen ist fehlgeschlagen` |
| `PR konnte nicht angelegt` | `die Änderung ließ sich nicht zur Prüfung einreichen` |
| `Merge-Konflikt` | `die Änderung passt nicht mehr zum aktuellen Hauptstand` |
| `Schließ-Vermerk fehlt` | `der Verweis auf die Aufgabe fehlt` |
| `Merge nicht möglich` | `das Zusammenführen wurde abgelehnt` |
| `AC-` gefolgt von einer Ziffer | `eine Anforderung ist live nicht erfüllt` |

Ohne Treffer, ohne Notiz oder ohne `str` entfällt der Grund samt Doppelpunkt. Technischer Rohtext erscheint im Auto-Modus in keiner dieser Zeilen; er bleibt im Workflow-Stand.

### 2. Wortlaut der Zeilen im Auto-Modus

`#N` ist die Issue-Nummer (ohne Nummer der Workflow-Name), `<Grund>` stammt aus der Tabelle oben. Jede ⏳-Zeile endet wie gewohnt mit `. Du musst nichts tun, ich melde mich.`

| Fall | Zeile | `cmd` |
|---|---|---|
| Auslieferung gescheitert | `⏳ Läuft noch: Claude behebt die Auslieferung von #N: <Grund>. Du musst nichts tun, ich melde mich.` | `/60-validate #N` |
| Deploy gescheitert, `autonomous` | `⏳ Läuft noch: Claude behebt das Deploy von #N: <Grund>. Du musst nichts tun, ich melde mich.` | `/70-deploy #N` |
| Deploy offen oder gescheitert, nicht `autonomous` | unverändert wie heute (`❗ Du: /70-deploy #N — …`): das Deploy ist dort für Claude gesperrt (#707), nur der PO kann es starten | wie heute |
| Ausgeliefert, nicht abgeschlossen | `⏳ Läuft noch: Claude schließt #N ab (ausgeliefert, aber noch nicht abgeschlossen). Du musst nichts tun, ich melde mich.` | wie heute (nächster Schritt, sonst `/00-intake #N`) |
| Nächstes Issue, Auftrag nicht autark | `❗ Du: Soll ich mit #M weitermachen? — nächstes Issue aus deinem Auftrag` | keiner |
| Schritt `/00-intake` mit Nummer | `❗ Du: Soll ich #N jetzt angehen? — die Aufgabe muss zuerst eingeordnet werden` | keiner |
| Schritt `/00-intake` ohne Nummer | `❗ Du: Welche Aufgabe soll ich angehen? — die Aufgabe muss zuerst eingeordnet werden` | keiner |

Beim Fall „kein nächster Schritt bekannt“ (Rückfall in `_end_state_steps`) gilt die `/00-intake`-Frage mit dem Warum `der nächste Schritt liegt bei dir`. Ohne Issue-Nummer heißen die Befehle `/60-validate` und `/70-deploy`. Unverändert bleiben `Claude führt … selbst aus`, `Claude deployt #N`, Freigabe, Eskalation nach zweitem BROKEN, `Claude startet #M` und die ✅-Zeilen.

### 3. Wartevermerk und Fehlschlag

Nur im Auto-Modus gilt: Ein Vermerk geht der Fehlschlag-Zeile vor, wenn `waiting_at >= ship_at` (Auslieferung) bzw. `waiting_at >= deploy_at` (Deploy). Die Zeile ist dann `⏳ Läuft noch: <Vermerk>. Du musst nichts tun, ich melde mich.` ohne `cmd`. Ein Vermerk ohne `waiting_at`, mit unlesbarem `waiting_at` oder älter als der Fehlschlag gilt als alt. Fehlt `ship_at` bzw. `deploy_at`, zählt jeder Vermerk mit lesbarem `waiting_at`. Die ❗-Zeile zum nicht autonomen Deploy bleibt wie heute, auch gegenüber Vermerken. `waiting_note` selbst und der Nachprüfungs-Zweig (#1006) bleiben unverändert.

### 4. Seitenleiste (`build_report`)

- Ist der Endzustand `waiting` und trägt er ein `cmd`: Token `next = cmd`, `wartet` und `wartet_bis` leer. So bleibt ein alter Vermerk ohne Wirkung auf den Dirigenten.
- Ein gescheitertes Deploy wird gemeldet: In Phase 8 ohne offene Auslieferung, bei Auto-Modus, `deploy.autonomous`, konfiguriertem Deploy, `deploy_status` `failed` oder `running` und Endzustand `waiting` liefert `build_report` den Stand `DEPLOY` (Titel `#N 8/8 DEPLOY`) statt `None`. Die Berechnung nutzt dafür `end_state_kwargs(data)`. Bei `failed` steht `next = /70-deploy #N` bzw. der neuere Vermerk in `wartet`; bei `running` ist `next` leer.
- `cmd_deploy_status` meldet nach dem Schreiben an die Seitenleiste (wie `ship-status`, fail-open), aber nur bei Auto-Modus mit `deploy.autonomous` und nur, wenn kein anderer Workflow aktiv ist. `done` räumt die Leiste.
- `dirigent.py` und `dirigent_dienst.py` bleiben unverändert.

### 5. Befehlstexte (kurz halten)

- `60-validate`: Im Auto-Modus behebt Claude eine gescheiterte Auslieferung selbst und liefert erneut aus; wartet er dabei, setzt er `waiting`. Die ❗-Zeile bleibt Entscheidung, Freigabe und `override` vorbehalten. Der Satz zum Deploy wird präzisiert: ohne `deploy.autonomous` bleibt es beim PO.
- `70-deploy`: Bei Auto-Modus und `deploy.autonomous` behebt Claude einen technischen Fehlschlag und startet das Deploy erneut; ein `rollback` bleibt Vorschlag an den PO.
- Danach `scripts/sync_skills.py`.

## Expected Behavior

- **Input:** Workflow-Stand, Autonomie, Deploy-Einstellungen, Auftrag.
- **Output:** Eine Endzeile für Chat, Plan und Seitenleiste; Token `next` und `wartet`.
- **Side effects:** `deploy-status` aktualisiert im autonomen Auto-Modus die Seitenleiste.

## Test Plan

Alle Tests liegen in `tests/test_anzeige_auto_modus_1072.py`, mit erfundenen Namen und Nummern, ohne Netz und ohne echtes herdr.

### Automated Tests (TDD RED)

- [ ] GIVEN Auto-Modus und alle Phasen und Fehlschlag-Zustände WHEN `end_state` rechnet THEN enthält keine ❗-Zeile einen Slash-Befehl.
- [ ] GIVEN gescheiterte Auslieferung mit neuerem Vermerk WHEN `end_state` rechnet THEN erscheint ⏳ mit dem Vermerk.
- [ ] GIVEN gescheiterte Auslieferung und ruhende Sitzung WHEN der Dirigent plant THEN entsteht genau eine Aktion `anstossen`.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Im Auto-Modus liest der PO bei einer gescheiterten Auslieferung „Claude behebt …“ statt eines Befehls zum Abtippen
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given Auto-Modus und eine Matrix aus allen Phasen, `ship_status`- und `deploy_status`-Werten, `autonomous` an und aus, Auftrag mit nächstem Issue, `/00-intake` und Rückfall / When `end_state` rechnet / Then enthält keine ❗-Zeile ein Muster `/NN-`, mit der einzigen Ausnahme `/70-deploy` ohne `autonomous` (für Claude gesperrt).
  - Test: `tests/test_anzeige_auto_modus_1072.py::test_ac1_keine_du_zeile_mit_slash_befehl`
- **AC-2:** Given Auto-Modus, Phase 8, `ship_status: failed` mit jeder Notiz aus der Tabelle, einer unbekannten und keiner Notiz / When `end_state` und `render_plan` rechnen / Then steht wörtlich die ⏳-Zeile aus Abschnitt 2 mit dem zugeordneten bzw. ohne Grund, ohne Rohtext, mit `cmd` `/60-validate #N`.
  - Test: `tests/test_anzeige_auto_modus_1072.py::test_ac2_auslieferung_rot_claude_behebt`
- **AC-3:** Given Auto-Modus, `ship_status: failed` und ein Vermerk mit `waiting_at >= ship_at` / When `end_state` rechnet / Then erscheint ⏳ mit dem Vermerk (Fall „Auslieferung rot, Sitzung wartet auf Wiederholung“).
  - Test: `tests/test_anzeige_auto_modus_1072.py::test_ac3_neuer_vermerk_geht_vor`
- **AC-4:** Given Auto-Modus, gescheiterte Auslieferung bzw. gescheitertes Deploy und ein Vermerk ohne `waiting_at` oder älter als der Fehlschlag / When `end_state` und `build_report` rechnen / Then erscheint „Claude behebt …“, `next` trägt den Befehl, `wartet` und `wartet_bis` sind leer.
  - Test: `tests/test_anzeige_auto_modus_1072.py::test_ac4_alter_vermerk_verdeckt_nichts`
- **AC-5:** Given Auto-Modus, `deploy.autonomous`, `deploy_status: failed` / When `end_state` rechnet / Then steht die ⏳-Deploy-Zeile mit `cmd` `/70-deploy #N`; ein neuerer Vermerk geht vor.
  - Test: `tests/test_anzeige_auto_modus_1072.py::test_ac5_deploy_rot_claude_behebt`
- **AC-6:** Given Auto-Modus ohne `autonomous`, Deploy offen bzw. gescheitert / When `end_state` und `build_report` rechnen / Then entsprechen Zeile, Art und `cmd` dem heutigen Stand (`❗ Du: /70-deploy #N`), und `build_report` liefert `None`, sodass der Dirigent nichts anstößt.
  - Test: `tests/test_anzeige_auto_modus_1072.py::test_ac6_deploy_ohne_autonomous_fragt`
- **AC-7:** Given ausgeliefert, nicht abgeschlossen; nächstes Issue ohne Autarkie; Schritt `/00-intake` mit und ohne Nummer / When `end_state` im Auto-Modus rechnet / Then stehen wörtlich die Zeilen aus Abschnitt 2.
  - Test: `tests/test_anzeige_auto_modus_1072.py::test_ac7_uebrige_zeilen_im_auto_modus`
- **AC-8:** Given Modus `manual` und dieselben Fälle wie AC-2 bis AC-7, auch mit Vermerk / When `end_state`, `build_report` und `deploy-status` laufen / Then entsprechen Zeilen, Art, `cmd` und Tokens dem heutigen Stand, und `deploy-status` meldet nichts an die Seitenleiste.
  - Test: `tests/test_anzeige_auto_modus_1072.py::test_ac8_manual_unveraendert`
- **AC-9:** Given eine ruhende Sitzung mit den Tokens aus `build_report` nach gescheiterter Auslieferung / When der Dirigent über mehrere Takte plant / Then stößt er nach fünf Minuten genau einmal `/60-validate #N` an, danach nur `melden_haenger`.
  - Test: `tests/test_anzeige_auto_modus_1072.py::test_ac9_dirigent_stoesst_auslieferung_einmal_an`
- **AC-10:** Given Auto-Modus, `autonomous`, archivierter Workflow in Phase 8 / When `deploy-status failed` läuft / Then wird an die Seitenleiste gemeldet, der Stand ist `DEPLOY` mit `next` `/70-deploy #N`, `phase_schluessel` wertet ihn nicht als fertig, und der Dirigent stößt genau einmal an; `running` leert `next`, `done` räumt die Leiste; bei anderem aktiven Workflow wird nichts gemeldet.
  - Test: `tests/test_anzeige_auto_modus_1072.py::test_ac10_deploy_rot_sichtbar_und_einmal_angestossen`
- **AC-11:** Given eine ruhende Sitzung mit gescheiterter Auslieferung und neuerem Vermerk / When der Dirigent plant / Then entsteht keine Aktion `anstossen`.
  - Test: `tests/test_anzeige_auto_modus_1072.py::test_ac11_vermerk_verhindert_anstoss`
- **AC-12:** Given die geänderten Befehlstexte und die Anleitungen / When sie gelesen werden / Then beschreiben `60-validate` und `70-deploy` samt Skills das Selbstbeheben, und `docs/bedienung.md` sowie `docs/dirigent.md` nennen das Verhalten im Auto-Modus.
  - Test: `tests/test_anzeige_auto_modus_1072.py::test_ac12_befehlstexte_und_anleitung`

## Known Limitations

- Jeder neue Fehlschlag nach einem neuen Versuch kann erneut angestoßen werden (höchstens einmal je Ruhephase). Ein dauerhaft rotes Ergebnis bremst erst die Regel aus #916 (ab zehn Anstößen eine Fragesitzung); sie unterdrückt die Aktion nicht. Ein eigener Zähler wäre ein neuer Dirigent-Zustand und ist nicht Teil dieser Änderung.
- Ohne laufenden Dirigenten bleibt eine tote Sitzung bei ⏳ stehen.
- Sitzungen geschlossener Issues schließt der Dirigent zuerst; ein Deploy-Fehlschlag wird dort über die Abnahme sichtbar, nicht über das Anstoßen.
- Nach `/clear` kennt ein archivierter Workflow keinen aktiven Zeiger mehr; die Leiste wird geleert.
- Ohne `deploy.autonomous` bleibt die ❗-Zeile mit `/70-deploy #N`: Claude kann diesen Befehl dort nicht selbst ausführen (#707).
- #1038 ist nicht berührt.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Keine neue Architektur, `end_state` bleibt die eine Quelle. Diese Spec kippt zwei frühere Festlegungen für den Auto-Modus: die Ausnahme in `docs/specs/fast/fix-773-du-zeile.md` („Out of Scope“: gescheiterte Auslieferung und Deploy als echter PO-Punkt, `/00-intake` bleibt ❗ mit Befehl) und die ❗-Zeile für „ausgeliefert, nicht abgeschlossen“ aus #1015. Für #1015 bleibt der Zweck erhalten, weil `next` den Befehl für den Dirigenten weiter trägt. Im Modus `manual` gelten beide Festlegungen fort.

## Changelog

- 2026-12-17: Initial spec created
