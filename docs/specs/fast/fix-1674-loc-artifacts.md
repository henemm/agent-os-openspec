# Mini-Spec: fix-1674-loc-artifacts (Issue #1674)

Die Zeilengrenze (`edit_gate._check_loc_delta`, Abschlussmessung `loc_delta_final`) zählt vom Workflow
selbst erzeugte Nachweise unter `docs/artifacts/` und Architektur-Entscheidungen unter `docs/adr/` als
Produktivcode. In henemm/buha#173 meldete das Gate 474/250, obwohl nur rund 305 Zeilen App-Code waren;
die Sitzung stand zwei Stunden. Die PO-Regel meint „±250 Zeilen App-Code“.

## Scope

- In: `core/hooks/config_loader.py` (`DEFAULT_LOC_EXCLUDE_PATTERNS` um `^docs/artifacts/` und
  `^docs/adr/`), ein Test, Notizdatei `changes/1674-loc-artifacts.md`, kurzer Satz in der Doku zur Zeilengrenze.
- Out: übrige Doku (`docs/*.md` außerhalb der genannten Ordner) zählt wie bisher; keine Änderung der Grenze
  selbst; kein neuer Schalter (Abschalten bleibt `scope_guard.exclude_framework_docs: false`).

## Acceptance Criteria

- **AC-1:** Dateien unter `docs/artifacts/` (z. B. `adversary-dialog.md`, `test-run-output.txt`) gehen ohne Projekt-Config nicht in `prod_total` ein.
- **AC-2:** Dateien unter `docs/adr/` gehen ohne Projekt-Config nicht in `prod_total` ein.
- **AC-3:** App-Code über der Grenze blockt unverändert (Gegenprobe: 300 Zeilen Code neben Nachweisen → `Produktiv 301/250`).
- **AC-4:** Übrige Doku (z. B. `docs/foo.md`) und gleichnamige Ordner tiefer im Baum (`src/docs/artifacts/…`) zählen weiter als Produktivcode.
- **AC-5:** `scope_guard.exclude_framework_docs: false` zählt Nachweise und ADRs wieder mit.

## Definition of Done

- AC-1 bis AC-5 durch Tests belegt, Tests laufen grün; betroffene Tests (`test_loc_*`, `test_gate_coverage`) grün.
- Notizdatei `changes/1674-loc-artifacts.md` vorhanden.

## Test Plan

Neue Datei `tests/test_loc_artifacts_adr_1674.py` nach dem Muster von `test_loc_framework_docs_294.py`
(`_run_split_loc_check`): numstat mit `docs/artifacts/…` und `docs/adr/…` bleibt unter der Grenze; Code
daneben blockt; `docs/foo.md` und `src/docs/artifacts/x` zählen; Opt-out zählt wieder mit.
