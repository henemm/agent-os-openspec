# Context: 1104-sitzungen-eigenes-projekt

## Request Summary
Eine Sitzung bekommt Auskunft über andere Sitzungen nur für ihr eigenes Projekt und die Vorhaben,
die sie führt (Issue #1104, Epic #1060). Eine Sperre vor Bash lehnt fremde Zugriffe und
ungefilterte Listen ab (`herdr pane read`, `agent prompt`, `send-text`, `send-keys`, `close`,
ebenso `hc` und `herdr-app do`) und nennt den richtigen Befehl. Ausnahmen: der PO nennt die
Sitzung oder das Projekt selbst; Projekt-Einstellung für projektübergreifende Sitzungen.

## Related Files
| File | Relevance |
|------|-----------|
| `core/hooks/bash_gate.py` | Ort der Sperre; bisher kein herdr-/hc-Bezug. `main()` ab Z. 2339, `block()`, Muster `_handed_over_halt` (Z. 2326) |
| `core/hooks/hook_utils.py` | Tokenisierung `_git_segments` (Z. 625), `strip_heredoc_bodies`, `get_user_message` (Z. 1025) |
| `core/hooks/phase_listener.py` | Sieht die PO-Nachricht (UserPromptSubmit); dort kann „PO nennt Sitzung/Projekt“ vermerkt werden |
| `core/hooks/override_token.py` | Vorbild für einen befristeten Vermerk (Datei, Ablauf 1 h) |
| `core/hooks/lage_uebersicht.py` | `repo_from_path` (Z. 175), Arbeitsordner-Auflösung (Z. 343) |
| `core/hooks/dirigent_rechner.py` | `arbeitsordner_zuordnung()` (Z. 247): zusätzliche Arbeitsordner aus #1046 (`rechner.json`) |
| `core/hooks/dirigent_sitzung.py` | Leitstand-Sitzung an `HERDR_WORKSPACE_ID` und Auftrag (`bereich`) erkennbar |
| `core/hooks/herdr_env.py` | `start_hinweis()` nennt Claude die Befehle (`herdr agent list`, `hc ls`, `hc send`, `herdr-app do`) und muss zur Sperre passen |
| `docs/bedienung.md` | Anpassung ist Abnahmekriterium |

## Existing Patterns
- Neue Bash-Prüfung = Helferfunktion in `bash_gate.py` plus Aufruf in `main()`; kein neuer Hook.
- Abschalter je Projekt: `<name>.enabled` in `config.yaml`, teils zusätzlich Umgebungsvariable.
- Aufrufe von `herdr`/`hc` aus `workflow.py`, `herdr_bridge.py`, `herdr_app.py` und dem Dirigent-Dienst
  laufen als Python-Unterprozess. Eine Prüfung des Bash-Befehlstexts trifft sie nicht.
- Slash-Commands weisen Claude nicht direkt zu `herdr pane read` oder `agent prompt` an.

## Dependencies
- Upstream: Ausgaben von `herdr agent list`/`pane get` und `hc get`/`hc ls` (Ordner der Zielsitzung),
  Lagebild (#1095/#1097), Arbeitsordner (#1046).
- Downstream: Nachfolger-Schließen (`handoff --close-prev`, Unterprozess), Benachrichtigen der
  Auftraggeberin, Aufräumen eigener Untersitzungen, Dirigent-Arbeit über Projektgrenzen.

## Existing Specs
- `docs/specs/fast/feat-1095-lagebild-quelle.md`, `feat-1097-lagebild-sitzung.md`
- `docs/specs/fast/fix-1046-arbeitsordner.md`, `feat-1114-herdr-app-labels.md`, `feat-1116-herdr-app-uebergabe.md`

## Risks & Considerations
- #1064 läuft parallel (Sitzung `sperren-benennen-1064`): Name, Schalter und Meldungstext der neuen
  Sperre nach dessen Schema, nicht doppelt bauen.
- Offener PR #1147 (#1118) baut an der Herdr-App; vor der Umsetzung Hauptstand prüfen.
- Die Sperre muss billig sein: nur Befehle mit `herdr`, `hc`, `herdr-app` dürfen überhaupt
  Zusatzaufrufe auslösen.
- Zielsitzung nicht bestimmbar (anderer Rechner, `--machine`, Variable als Ziel): Verhalten in der
  Analyse festlegen. Leitlinie #734: Schutz vor Versehen, keine Abwehr gegen Umgehung.
- Eigene Untersitzungen in fremden Repos (Auftrag über Projektgrenzen) dürfen nicht gesperrt werden.

## Analysis

### Type
Feature (Leitplanke gegen Versehen, Leitlinie #734; keine Härtung gegen Umgehung).

### Varianten
| | A: alles in einem Schritt, jede Randlage | B: schlanke Sperre mit allen Ausnahmen des Issues | C: nur Start-Hinweis ändern |
|---|---|---|---|
| App-Code (Schätzung) | ~325 Zeilen, 6 Dateien | ~240 Zeilen, 5 Dateien | ~15 Zeilen, 2 Dateien |
| Abnahmekriterien | erfüllt | erfüllt | nicht erfüllt |
| Risiko | mittel | niedrig bis mittel | keins, aber ohne Wirkung |

**Empfehlung: B.** Keine ADR muss dafür kippen. C entspräche dem heutigen Vorsatz des Modells, der laut Issue nicht reicht.

### Affected Files
| File | Change | Description |
|------|--------|-------------|
| `core/hooks/sitzungs_sperre.py` | CREATE | Befehl erkennen, Ziel auflösen, Projekt vergleichen, Vermerk lesen/schreiben (~150) |
| `core/hooks/bash_gate.py` | MODIFY | Aufruf nach `_handed_over_halt`, nur wenn `herdr`/`hc`/`herdr-app` im Befehl steht, fail-open (~15) |
| `core/hooks/phase_listener.py` | MODIFY | Vermerk „in der Nachricht genannt“, nach der Prüfung `_is_notification_turn` (~15) |
| `core/hooks/herdr_env.py` | MODIFY | `start_hinweis()` nennt nur noch gefilterte Listen (max. 600 Zeichen) (~10) |
| `config.yaml` | MODIFY | Schalter mit Vorgabe an (~5) |
| `docs/bedienung.md`, `tests/test_sitzungs_sperre_1104.py`, CHANGELOG, Version | MODIFY/CREATE | zählt nicht als App-Code |

### Technische Festlegungen
1. **Geprüfte Befehle:** `herdr pane read|send-text|send-keys|run|close`, `herdr agent read|prompt|send-keys`,
   `herdr workspace close`, `herdr tab close`; `hc read|send|keys|interrupt|kill`; `herdr-app do` mit Ziel
   (Schließen, Tasten senden). Listen: `herdr agent|pane|workspace list`, `hc ls`, `herdr-app ls`.
   Einzelabfragen (`get`) bleiben frei. Nur an der Befehlsposition, über `_git_segments`.
2. **Eigenes Projekt:** `repo_from_path` plus `arbeitsordner_zuordnung()` (#1046) auf eigenen Ordner und
   Ordner des Ziels (`pane get`, `agent get`, `hc get`). Dazu die Repos geführter Vorhaben
   (`auftraege.json`, `bereich == HERDR_WORKSPACE_ID`).
3. **Ziel nicht bestimmbar** (Variable, `--machine`, herdr antwortet nicht, kein Projektordner): erlauben.
   Kurzes Zeitlimit für die Auflösung.
4. **Gefilterte Liste:** Befehlszeile enthält den Namen des eigenen Projekts, eines geführten Projekts oder
   eines genannten Ziels, die eigene Bereichs-ID oder `HERDR_WORKSPACE_ID`. Sonst ablehnen; die Meldung
   enthält den fertigen gefilterten Befehl und verweist auf das Lagebild.
5. **Vom PO genannt:** steht das Ziel (ID, Agentname) oder der Projektname des Ziels in einer
   echten Nutzernachricht, ist der Zugriff frei. Gilt je `session_id` für die Sitzung, nicht befristet auf
   1 h: auch der Startauftrag zählt, sonst wäre die dort genannte Auftraggeberin nach einer Stunde gesperrt.
   Eingespeiste Nachrichten (`_is_notification_turn`) zählen nicht.
6. **Selbst gestartete Untersitzungen** (auch in fremden Repos): beim erlaubten Start
   (`herdr agent start <name> --pane <id>`, `hc run --name`, `herdr-app do space.new --name`) wandern Name,
   Pane und Bereich in denselben Vermerk.
7. **Schalter:** ein Schalter je Projekt; „aus“ und „projektübergreifend“ wirken gleich. Name, Schalter und
   Meldungstext als Konstanten, Schema von #1064 übernehmen. Kein Warten auf #1064.

### Abweichung von der strategischen Bewertung
Der Plan-Agent wollte Listenfilter, Untersitzungen und Auftraggeberin in ein Folgeticket verschieben. Verworfen:
ohne sie lehnt die Sperre auch die vorgeschriebenen gefilterten Listen und laufende Arbeit über Projektgrenzen ab.
Seine Annahme, gestartete Untersitzungen stünden in `auftraege.json`, trifft nicht zu (dort stehen nur Vorhaben), daher Punkt 6.

### Scope Assessment
- Files: 5 App-Dateien; Estimated LoC: ~+200 bis +240; knapp an der Grenze von 250.
- Risk Level: MEDIUM (Hook läuft vor jedem Bash-Befehl; begrenzt durch Vorfilter und fail-open).

### Reihenfolge
Tests rot → Modul → Gate-Aufruf → Vermerk → Start-Hinweis → Doku. Vor der Umsetzung Hauptstand prüfen (#1064, PR #1147).

### Open Questions
- Keine an den PO.
