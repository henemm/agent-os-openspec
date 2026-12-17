---
entity_id: sitzungs-sperre-1104
type: module
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
workflow: 1104-sitzungen-eigenes-projekt
tags: [hooks, bash-gate, herdr, epic-1060]
---

# Sitzungs-Sperre: Sitzungen sehen nur Sitzungen des eigenen Projekts

## Approval

- [ ] Approved

## Purpose

Eine Sitzung bekommt Auskunft über andere Sitzungen und darf sie anschreiben, lesen oder schließen nur im eigenen Projekt und in den Vorhaben, die sie führt. Heute liefern `herdr`, `hc` und `herdr-app` jeder Sitzung alles von allen Rechnern; die Regel des PO war bisher nur ein Vorsatz des Modells (Issue #1104, Epic #1060). Die Sperre ist eine Leitplanke gegen Versehen, keine Abwehr gegen absichtliche Umgehung (Leitlinie #734).

## Source

- **File:** `core/hooks/sitzungs_sperre.py` (neu), Aufruf in `core/hooks/bash_gate.py`
- **Identifier:** `sitzungs_sperre.pruefe(command)`, Aufruf in `bash_gate.main()` nach `_handed_over_halt`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `bash_gate.main()`, `block()` | function | Ort der Sperre, Ablehnung |
| `hook_utils._git_segments`, `strip_heredoc_bodies` | function | Befehlsposition erkennen, Heredoc-Text und Zeichenketten ausschließen |
| `hook_utils.get_user_message` | function | Echte Nutzernachricht |
| `phase_listener._is_notification_turn`, `main()` | function | Eingespeiste Nachrichten geben nichts frei; Stelle für den Vermerk |
| `lage_uebersicht.repo_from_path` | function | Projekt eines Ordners |
| `dirigent_rechner.arbeitsordner_zuordnung` | function | Zusätzliche Arbeitsordner (#1046) |
| `dirigent_sitzung` / `auftraege.json` | module/Datei | Vom Leitstand geführte Vorhaben (`bereich == HERDR_WORKSPACE_ID`) |
| `herdr_env.start_hinweis` | function | Start-Hinweis muss zur Sperre passen |
| `override_token.py` | module | Vorbild für Vermerk-Datei (hier ohne Ablauf) |
| `config.yaml` | Datei | Schalter `sitzungs_sperre.enabled` |
| Issue #1064 | extern, offen | Benennungs-Schema; Name, Schalter, Text liegen als Konstanten, damit #1064 sie übernehmen kann |

## Scope

- **Affected Files:**
  - `core/hooks/sitzungs_sperre.py` (CREATE, ~150 LoC)
  - `core/hooks/bash_gate.py` (MODIFY, ~15 LoC)
  - `core/hooks/phase_listener.py` (MODIFY, ~15 LoC)
  - `core/hooks/herdr_env.py` (MODIFY, ~10 LoC)
  - `config.yaml` (MODIFY, ~5 LoC)
  - Nicht als App-Code gezählt: `docs/bedienung.md`, `tests/test_sitzungs_sperre_1104.py`, CHANGELOG, Version
- **Estimated Changes:** 5 App-Dateien, ~+200 bis +240 LoC (Obergrenze 250)

## Implementation Details

Festlegungen aus der Analyse (`docs/context/1104-sitzungen-eigenes-projekt.md`, Variante B), alle entschieden:

1. **Geprüfte Befehle** (nur an der Befehlsposition, Zerlegung über `_git_segments`, Heredoc-Bodies entfernt): `herdr pane read|send-text|send-keys|run|close`, `herdr agent read|prompt|send-keys`, `herdr workspace close`, `herdr tab close`; `hc read|send|keys|interrupt|kill`; `herdr-app do` mit Ziel (Schließen, Tasten senden). Listen: `herdr agent|pane|workspace list`, `hc ls`, `herdr-app ls`. Einzelabfragen (`get`) bleiben frei.
2. **Eigenes Projekt:** `repo_from_path` plus `arbeitsordner_zuordnung()` (#1046), angewendet auf den eigenen Ordner und den Ordner des Ziels (`pane get`, `agent get`, `hc get`). Dazu die Repos geführter Vorhaben (`auftraege.json`, `bereich == HERDR_WORKSPACE_ID`).
3. **Ziel nicht bestimmbar** (Variable als Ziel, `--machine`, herdr antwortet nicht, kein Projektordner): erlaubt. Die Auflösung hat ein kurzes Zeitlimit.
4. **Gefilterte Liste:** Die Befehlszeile enthält den Namen des eigenen oder eines geführten Projekts, eines genannten Ziels, die eigene Bereichs-ID oder `HERDR_WORKSPACE_ID`. Sonst abgelehnt; die Meldung enthält den fertigen gefilterten Befehl und verweist auf das Lagebild.
5. **Vom PO genannt:** Steht das Ziel (ID, Agentname) oder der Projektname des Ziels in einer echten Nutzernachricht, ist der Zugriff frei. Der Vermerk gilt je `session_id` für die ganze Sitzung, nicht befristet; auch der Startauftrag zählt. `phase_listener.main()` schreibt ihn vor dem Ausstieg bei `framework_disabled()`, weil die Sperre auch dort gilt, und vor der Stichwort-Verarbeitung; eingespeiste Nachrichten (`_is_notification_turn`) zählen nicht. Ein Fehler beim Schreiben bleibt folgenlos für den übrigen Ablauf.
6. **Selbst gestartete Untersitzungen** (auch in fremden Repos): Beim erlaubten Start (`herdr agent start <name> --pane <id>`, `hc run --name`, `herdr-app do space.new --name`) wandern Name, Pane und Bereich in denselben Vermerk.
7. **Schalter:** `sitzungs_sperre.enabled: true` in `config.yaml` (Vorgabe an). `false` steht auch für Sitzungen, die alle Projekte betreuen. Name („Sitzungs-Sperre“), Schalter und Meldungstext sind Konstanten an einer Stelle. Die Meldung nennt Namen, Schalter und den richtigen Befehl.

Weitere Regeln:

- Die Sperre ist kein Workflow-Zwang und gilt auch ohne aktiven Workflow; sie hängt nicht an `framework_disabled()`.
- Fehler im Prüfmodul führen immer zu „erlaubt“. Befehle ohne `herdr`, `hc` oder `herdr-app` lösen keinen Zusatzaufruf aus (Vorfilter auf den Befehlstext).
- `start_hinweis()` nennt nur noch gefilterte Listen und bleibt ≤ 600 Zeichen.
- Out of Scope: Dirigent-Dienst, `ListAgents`/`SendMessage`, Abwehr absichtlicher Umgehung, das Benennungs-Schema und „Einstellungen zeigen“ aus #1064.

## Expected Behavior

- **Input:** Bash-Befehl einer Sitzung (PreToolUse), Nutzernachrichten (UserPromptSubmit).
- **Output:** Erlaubt oder Ablehnung mit Meldung („Sitzungs-Sperre“, Schalter, richtiger Befehl).
- **Side effects:** Vermerk je `session_id` (genannte Ziele, selbst gestartete Untersitzungen); höchstens ein kurzer `get`-Aufruf zur Zielauflösung.

## Known Limitations

- Keine Abwehr gegen Umgehung (Unterprozess aus Skripten, Variablen, `--machine`): dort gilt „erlaubt“.
- Aufrufe aus `workflow.py`, `herdr_bridge.py`, `herdr_app.py` und dem Dirigent-Dienst laufen als Unterprozess und werden nicht geprüft.
- Nach `/clear` beginnt eine neue `session_id`: Genannte Ziele und selbst gestartete Untersitzungen in fremden Repos müssen dann erneut genannt werden.
- Name, Schalter und Text folgen #1064 erst, wenn dessen Schema steht.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Eine Sitzung kann das Fenster einer fremden Sitzung weder lesen noch anschreiben noch schließen, und die Meldung nennt den richtigen Befehl
- [ ] Eigenes Projekt, vom PO genannte Ziele und selbst gestartete Untersitzungen bleiben ohne Hürde erreichbar
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

Tests laufen gegen den echten `core/hooks/bash_gate.py` als Unterprozess, mit nachgestellten `herdr`/`hc`-Programmen im PATH.

- **AC-1:** Given eine Sitzung in Projekt A und ein Fenster in Projekt B / When sie `herdr pane read <Fenster-B>` ausführt / Then lehnt das Gate ab; die Meldung nennt „Sitzungs-Sperre“, den Schalter `sitzungs_sperre.enabled` und den richtigen Befehl (Lagebild bzw. gefilterte Liste)
  - Test: tests/test_sitzungs_sperre_1104.py::test_fremdes_fenster_lesen_abgelehnt_mit_meldung
- **AC-2:** Given eine Sitzung in Projekt A und ein Fenster in Projekt A / When sie `herdr pane read <Fenster-A>` ausführt / Then ist der Befehl erlaubt
  - Test: tests/test_sitzungs_sperre_1104.py::test_eigenes_fenster_erlaubt
- **AC-3:** Given der PO nennt in einer Nutzernachricht das Fenster oder den Projektnamen von Projekt B / When die Sitzung danach `herdr pane read <Fenster-B>` ausführt / Then ist der Befehl erlaubt, auch in einem Projekt mit abgeschaltetem Framework (`framework_disabled()`)
  - Test: tests/test_sitzungs_sperre_1104.py::test_vom_po_genanntes_ziel_erlaubt
- **AC-4:** Given das Fenster von Projekt B steht nur in einer eingespeisten Benachrichtigung (`_is_notification_turn`) / When die Sitzung darauf zugreift / Then bleibt die Ablehnung bestehen
  - Test: tests/test_sitzungs_sperre_1104.py::test_benachrichtigung_gibt_nichts_frei
- **AC-5:** Given ein zusätzlicher Arbeitsordner aus #1046 verweist auf Projekt B in `rechner.json` / When die Sitzung ein Fenster in diesem Ordner liest / Then gilt es als eigenes Projekt und ist erlaubt
  - Test: tests/test_sitzungs_sperre_1104.py::test_zusaetzlicher_arbeitsordner_zaehlt_als_eigenes_projekt
- **AC-6:** Given die Sitzung führt ein Vorhaben in einem anderen Repo (`auftraege.json`, `bereich == HERDR_WORKSPACE_ID`) / When sie dessen Fenster liest oder anschreibt / Then ist der Befehl erlaubt
  - Test: tests/test_sitzungs_sperre_1104.py::test_gefuehrtes_vorhaben_in_anderem_repo_erlaubt
- **AC-7:** Given ein Fenster in Projekt B / When die Sitzung `herdr pane send-text`, `herdr pane send-keys`, `herdr agent prompt` oder `herdr pane close` darauf ausführt / Then lehnt das Gate jeden dieser Befehle ab
  - Test: tests/test_sitzungs_sperre_1104.py::test_weitere_herdr_befehle_abgelehnt
- **AC-8:** Given ein Terminal in Projekt B / When die Sitzung `hc read|send|keys|interrupt|kill` oder `herdr-app do` mit Ziel (Schließen, Tasten) darauf ausführt / Then lehnt das Gate ab
  - Test: tests/test_sitzungs_sperre_1104.py::test_hc_und_herdr_app_befehle_abgelehnt
- **AC-9:** Given eine Sitzung / When sie `herdr agent list` oder `hc ls` ohne Filter ausführt / Then lehnt das Gate ab und nennt den fertigen gefilterten Befehl; mit Namen des eigenen Projekts in der Befehlszeile ist derselbe Befehl erlaubt (altes herdr und Herdr-App)
  - Test: tests/test_sitzungs_sperre_1104.py::test_ungefilterte_liste_abgelehnt_gefilterte_erlaubt
- **AC-10:** Given die Sitzung startet selbst eine Untersitzung in einem fremden Repo (`herdr agent start`, `hc run --name` oder `herdr-app do space.new --name`) / When sie diese danach liest oder anschreibt / Then ist der Zugriff erlaubt
  - Test: tests/test_sitzungs_sperre_1104.py::test_selbst_gestartete_untersitzung_in_fremdem_repo_erlaubt
- **AC-11:** Given das Ziel ist nicht bestimmbar (Variable als Ziel, `--machine`, herdr antwortet nicht, kein Projektordner) / When die Sitzung den Befehl ausführt / Then ist er erlaubt
  - Test: tests/test_sitzungs_sperre_1104.py::test_ziel_nicht_bestimmbar_erlaubt
- **AC-12:** Given `sitzungs_sperre.enabled: false` in `config.yaml` / When die Sitzung fremde Fenster liest oder ungefilterte Listen abfragt / Then ist alles erlaubt
  - Test: tests/test_sitzungs_sperre_1104.py::test_schalter_aus_erlaubt_alles
- **AC-13:** Given der Befehlstext enthält `herdr pane read …` nur als Zeichenkette (etwa `echo`) oder im Heredoc-Body / When das Gate prüft / Then wird nichts abgelehnt und kein Zusatzaufruf ausgelöst
  - Test: tests/test_sitzungs_sperre_1104.py::test_befehlstext_nur_als_zeichenkette_loest_nichts_aus
- **AC-14:** Given kein aktiver Workflow und ein Fehler im Prüfmodul / When ein Befehl geprüft wird / Then gilt die Sperre ohne Workflow, und ein Modulfehler führt zu „erlaubt“
  - Test: tests/test_sitzungs_sperre_1104.py::test_ohne_workflow_aktiv_und_fehler_fuehrt_zu_erlaubt
- **AC-15:** Given `herdr_env.start_hinweis()` in allen drei Umgebungen (hc, herdr, Terminal) / When der Hinweis erzeugt wird / Then nennt er gefilterte Listen statt ungefilterter und hat höchstens 600 Zeichen
  - Test: tests/test_sitzungs_sperre_1104.py::test_start_hinweis_nennt_gefilterte_listen_und_bleibt_kurz
- **AC-16:** Given `docs/bedienung.md` / When man den Abschnitt zur Sitzungs-Sperre liest / Then erklärt er Sperre, Ausnahme (PO nennt Ziel) und Schalter `sitzungs_sperre.enabled`
  - Test: tests/test_sitzungs_sperre_1104.py::test_bedienung_erklaert_sperre_ausnahme_und_schalter

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):
- `pytest tests/test_sitzungs_sperre_1104.py`
- Aufbau: `bash_gate.py` als Unterprozess, Hook-Eingabe über stdin, nachgestellte `herdr`/`hc`-Programme in einem temporären PATH-Ordner, temporäre Projekt-Ordner und `config.yaml`.
- Regression: bestehende Tests zu `bash_gate`, `phase_listener` und `herdr_env`.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Sperre folgt dem bestehenden Muster einer Bash-Prüfung als Helfer in `bash_gate.py` mit Schalter in `config.yaml`. Es entsteht kein neuer Hook und keine neue Architektur; keine bestehende ADR muss geändert werden.

## Changelog

- 2026-12-17: Initial spec created
