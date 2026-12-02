# Context: fix-564-cache-toctou

## Request Summary
Issue #564 (F009 aus der dritten Gegenprüfung zu #522): `core/cloud_bootstrap.py` prüft den
gepinnten Framework-Stand im Cache (`~/.cache/agent-os-openspec/<cloud_ref>`) per selbst
berechnetem Blob-Hash (`cache_valid`) und startet danach das Hook-Skript aus demselben Pfad
(`forward`). Zwischen Prüfung und Start kann ein vom Modell gestarteter Hintergrundprozess eine
Cache-Datei austauschen; im Versuch lief nach 19 Hook-Läufen der manipulierte Inhalt.
DoD: Test, in dem eine parallel laufende Austauschschleife in N = 200 Hook-Läufen keinen
manipulierten Inhalt zur Ausführung bringt; README-Grenze („Cloud sessions“) anpassen.

## Related Files
| Datei | Relevanz |
|-------|----------|
| `core/cloud_bootstrap.py` | `_tree_matches` (Z. 153), `cache_valid` (191), `fetch` (258), `resolve_script` (287), `forward` (296), `main` (437) — Ort des Rennens |
| `tests/test_cloud_gates_522.py` | 26 bestehende Tests des Bausteins (Cache-Prüfung, F003/F007/F008, fail-closed) |
| `README.md` Z. ~346 | „Limits“-Absatz nennt die Restgrenze und verweist auf #564 |
| `docs/specs/feat-522-cloud-plugin-gates.md` | Spec des Bausteins |
| `docs/artifacts/feat-522-cloud-plugin-gates/adversary-dialog-run3.md` | Befund F009 mit Nachstellung |
| `setup.py --cloud-gates` | kopiert den Baustein nach `<projekt>/.claude/cloud_bootstrap.py` (Verteilweg) |

## Existing Patterns
- Prüfung liest jede Datei vollständig (`fh.read()`) und vergleicht `_blob_sha` mit `git ls-tree`.
  Die Bytes sind also schon im Speicher; heute werden sie verworfen und das Kind liest neu von der Platte.
- Kind-Start: `sys.executable -E -s -B <script>` mit `CLAUDE_PLUGIN_ROOT=<cache>`; Hooks importieren
  Geschwister aus `core/hooks/` (Skriptverzeichnis auf `sys.path`), einige rufen weitere Skripte
  per `Path(__file__)` auf (z. B. `workflow.py`, `qa_gate.py`), `hook_utils.py:1132` liest
  `.claude-plugin/plugin.json` relativ zu `__file__`, `session_banner.py` nutzt `CLAUDE_PLUGIN_ROOT`.
- Atomare Umbenennung + `fcntl`-Sperre beim Neu-Holen (`fetch`).

## Dependencies
- Nur Standardbibliothek, Python ≥ 3.8 (Vorgabe des Bausteins).
- Umfang des Stands: 1098 Dateien im Repo, `core/hooks/` 32 Dateien ≈ 1,1 MB.

## Dependents
- Jede Cloud-Sitzung eines Plugin-Konsumenten mit `--cloud-gates` (jeder Hook-Aufruf läuft durch den Baustein).
- Hooks, die per `Path(__file__)` oder `CLAUDE_PLUGIN_ROOT` Dateien außerhalb von `core/hooks/` lesen.

## Existing Specs
- `docs/specs/feat-522-cloud-plugin-gates.md` (Output: „Gates aus dem gepinnten Tag“).

## Lösungsrichtungen (aus dem Issue)
1. Geprüfte Bytes in einen frischen, privaten Ordner je Aufruf schreiben und von dort starten
   (Prüfen und Kopieren in einem Lesevorgang → kein Rennen zwischen Prüfung und Kopie). Kosten messen.
2. Cache-Pfad in `edit_gate`/`bash_gate` als Schreibziel sperren (heuristisch, umgehbar).
3. Hintergrundprozesse begrenzen (breit, unscharf).

## Risks
- Gleicher Benutzer: ein privater Ordner (`mkdtemp`, 0700) schützt nicht gegen einen Prozess
  desselben Nutzers, der neue Ordner sucht — verkleinert das Fenster aber auf einen unbekannten,
  kurzlebigen Pfad; Restgrenze ehrlich in README benennen.
- Laufzeitkosten je Hook-Aufruf (Kopie von ~1 MB oder des ganzen Stands); Messung nötig.
- Hooks, die Dateien außerhalb `core/hooks/` relativ zu `__file__`/`CLAUDE_PLUGIN_ROOT` lesen, brauchen
  diese auch im Schnappschuss (oder Rückfall auf den geprüften Cache für reine Daten).
- Aufräumen der Schnappschüsse (auch bei Abbruch), keine Reste in `/tmp`.
- Der Baustein wird in Konsumenten kopiert: Änderung wirkt erst nach erneutem `setup.py --cloud-gates`.

## Analysis

**Type:** Bugfix (Sicherheit, F009). Ursache belegt: `core/cloud_bootstrap.py` `cache_valid` (Z. 191) liest/hasht, `forward` (Z. 296) startet das Kind auf demselben, beschreibbaren Pfad → TOCTOU. Reproduktion im Adversary-Lauf (19 Läufe bis EVIL).

### Varianten (gemessen, Klon 1062 Dateien/15,5 MB, Median 10 Läufe)
| Variante | Zusatz je Hook | Gesamt | Bewertung |
|---|---|---|---|
| A Ist | 0 | 32 ms | verwundbar |
| B Schnappschuss nur `core/hooks` | 3,6 ms | ~36 ms | bricht Version (`plugin.json`) und Alias-Auffrischung (`skills/`) |
| **C `core/hooks` + `.claude-plugin/plugin.json` + `skills/`** | **7,3 ms** | **~40 ms** | **gewählt** |
| D ganzer Stand | 116 ms | ~150 ms | unnötig teuer |
| F In-Memory-Importer per Pipe | ~5 ms | ~37 ms | bricht `Path(__file__)`-Starts, ~150 LoC, abgelehnt |
| Pfad-Sperre in edit/bash_gate | – | – | Heuristik, per Glob/`python -c` umgehbar; allein ungenügend |

### Technical Approach (Variante C, verify-while-copy)
- Volle Baumprüfung `_tree_matches` bleibt unverändert in Semantik (`.ok`, HEAD, alle Dateien). Neu: optionaler Schnappschuss-Ordner; Dateien unter den drei Präfixen werden mit **genau den gehashten Bytes** (ein Lesevorgang) dorthin geschrieben (Modus 100755 erhalten).
- Ort: `<cache_base>/run/` (0700), darin `mkdtemp(prefix="hooks-")`. Nach Klon in `fetch` Schnappschuss erneut aus einem Prüfdurchlauf erzeugen (kein Fenster Klon→Kopie); teilweise geschriebenen Schnappschuss bei ungültigem Durchlauf verwerfen.
- `forward` startet `<snap>/core/hooks/<script>` mit `CLAUDE_PLUGIN_ROOT=<snap>`; `try/finally` + SIGTERM→SystemExit räumt auf; Sweep entfernt `run/hooks-*` älter als 1 h (SIGKILL-Reste).
- `cache_valid(cache, sha, script)` behält Signatur/Rückgabe (Test #562 nutzt sie).

### Affected Files
| Datei | Change |
|---|---|
| `core/cloud_bootstrap.py` | MODIFY (+70–90 LoC) |
| `tests/test_cloud_toctou_564.py` | CREATE (deterministischer Rot-Test über `_blob_sha`-Seam, 200-Läufe-Stresstest mit Austausch-Prozess, Aufräum-/Sweep-Test) |
| `tests/test_cloud_gates_522.py` | MODIFY (Asserts `root == cache` Z. ~279/~1060 → Schnappschuss unter `run/`) |
| `README.md` | MODIFY (Limits-Satz) |
| `CHANGELOG.md`, `.claude-plugin/plugin.json` | MODIFY (Version) |

**Scope/Risk:** ~90 LoC Produktivcode, ~150 LoC Tests. Risiko hoch (Gate-Ladepfad jeder Cloud-Sitzung) → 2 Adversary-Runden.

### Befunde gegen den Plan (geprüft)
- Abgekoppelte Kinder per `Path(__file__)` (`workflow.py` `_spawn_issue_title_fetch`/`_spawn_claim_sync`) entstehen nur aus CLI-Aufrufen (`cmd_phase`, `start`), die das Modell direkt aus dem Cache-Pfad startet, nicht über den Baustein; `herdr_bridge` läuft in der Cloud nicht. Kein Hook-Pfad verliert dadurch Funktion.
- Restgrenze: Pfad-Geheimhaltung ist kein Schutz; der Gewinn kommt aus „gestartete Bytes = gehashte Bytes“. Ein gleich-berechtigter Prozess, der den neuen Ordner per `/proc`/`inotify` in Millisekunden findet, könnte noch eine lazy importierte Geschwister-Datei tauschen → in README als Restgrenze benennen.
- Konsumenten erhalten den Baustein erst mit `setup.py --cloud-gates`/`--update` → in CHANGELOG nennen.

### Open Questions
Keine Produktentscheidung offen.

## Hinweise aus TDD RED (für /50-implement)
- RED-Stand: 10 rot, 57 grün; AC-2 gegen alten Code: EVIL in 77/200 Läufen. Tests: `tests/test_cloud_toctou_564.py`, angepasste Asserts in `tests/test_cloud_gates_522.py`.
- AC-1/AC-2 rufen `main()` in-process auf; ein SIGTERM-Handler, der `SystemExit` wirft, wird im Test abgefangen — Handler nach dem Lauf wiederherstellen.
- AC-7b: Symlink im Commit unter einem der drei Präfixe → rc 2 mit `BLOCKED` in stderr, probe läuft nicht, kein `run/hooks-*` übrig.
- AC-7a: 100644-Datei im Schnappschuss nicht ausführbar, 100755 ausführbar.
- AC-3: `run/` mit Rechten ohne Gruppe/Andere (`& 0o077 == 0`), je Lauf ein neuer Schnappschuss.
- `run/` erst nach erfolgreicher Prüfung anlegen bzw. Sweep nur, wenn `run/` existiert: sonst brechen `test_sha_mismatch_fails_closed_and_leaves_no_cache` (`_subdirs(ctx.base) == []`) und `test_exception_allows_writes_only_for_same_session_within_one_hour`.
