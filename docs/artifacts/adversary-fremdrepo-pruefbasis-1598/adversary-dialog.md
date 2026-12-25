# Adversary Dialog — adversary-fremdrepo-pruefbasis-1598
Spec: docs/specs/fix-1598-pruefbasis-fremdrepo.md
Datum: 2026-12-25 08:12

## Checkliste
- [x] AC-1: Der Stempel schreibt für eine Datei im Fremdrepo Blob, Fingerabdruck und (bei abweichender Basis) `- fbase:<sha>  <pfad>` in `## Prüfbasis`; Bau-Repo-Dateien und das Format ohne Fremdrepo bleiben unverändert.
- [x] AC-2: Setzt das Fremdrepo konfliktfrei auf main auf, gilt der Nachweis weiter (#289).
- [x] AC-3: Ändert main die Fremdrepo-Datei und der Nachweis überlebt nicht, ist `recheck_due` wahr (Nachprüfung ohne `override`).
- [x] AC-4: Eigene Nacharbeit an der Fremdrepo-Datei entwertet den Nachweis und öffnet bei zwei VERIFIED nichts.
- [x] AC-5: Bestehende Tests #289, #1006, #1081 bleiben grün; unbekannte Basis, ungelöster Merge: weiter fail-closed.

## Dialog

### Runde 1
**Adversary:** Behauptung: Stempel/validate/recheck_due rechnen je Datei im eigenen Repo. Angriffe: (a) Stempel-Inhalt im Fremdrepo, (b) Altdialog ohne fbase-Zeilen, (c) gelöschte Fremdrepo-Datei, (d) Symlink-Pfad und Datei in keinem Repo, (e) CI-Gate-Kompatibilität (`fps`).
**Implementierer:** (Belege durch eigene Läufe des Prüfers)
- (a) Eigener Probelauf zeigt in `## Prüfbasis`: `- base:` (Bau-Repo), `- fbase:<sha>  <kb/..befehle.yaml>`, `blob:` und `fp:` für die Fremddatei; Bau-Repo-Dateien (alpha.py, gate.py, other.py) tragen keine fbase-Zeile, Format unverändert. Code reference: core/hooks/adversary_dialog.py:1109
- (b) Altdialog (fbase-Zeilen entfernt), Fremdrepo konfliktfrei aufgesetzt: validate = False, Gate bleibt gesperrt (fail-closed); `_file_old_base` fällt auf Bau-Basis zurück, die im Fremdrepo unbekannt ist, `_blob_at`/`cat-file -e` liefern None/False. Code reference: core/hooks/adversary_dialog.py:900
- (c) Gelöschte Fremddatei: validate = False "nicht mehr lesbar", Gate gesperrt, kein Absturz. Code reference: core/hooks/adversary_dialog.py:963
- (d) `_file_top`: Symlink auf Fremdrepo ergibt dasselbe Toplevel wie der echte Pfad; Datei ohne Repo = None; nicht existierende Unterordner/Wurzel = Toplevel des nächsten vorhandenen Elternordners bzw. None. Code reference: core/hooks/adversary_dialog.py:886
- (e) `scripts/ci_adversary_gate.py:183` liest nur `fps` (unverändert geparst, `fbases` ist ein zusätzlicher Schlüssel); Bau-Repo-fp wird mit fbase == Bau-Basis gerechnet, identisch zu vorher. Code reference: core/hooks/adversary_dialog.py:927

### Runde 2
**Adversary:** Rest: Bau-Repo ohne Basis; Abdeckung von AC-1 im Test; Last-Flakes; Schwäche in `_recheck_due`.
**Implementierer:**
- Bau-Repo ohne Basis: `base` wird zur ersten Fremdbasis; `_recheck_due` prüft `rebase['base']` aber im Bau-Repo (Zeile 1073) und liefert dann False. Das ist fail-closed (AC-5 erlaubt es), lässt aber diese Konstellation ohne Nachprüfung. Befund F001 (LOW). Code reference: core/hooks/adversary_dialog.py:1058
- Test `test_stempel_schreibt_pruefbasis_fuer_fremdrepo_datei` prüft nur, dass der Pfad im Block steht, nicht explizit `fbase:`/`blob:`/`fp:`; mein Probelauf bestätigt den Inhalt. Befund F002 (LOW, Testlücke). Code reference: tests/test_adversary_fremdrepo_1598.py:85
- RED-Nachweis: `red.txt` (gegen main) 3 failed, 1 passed (Nacharbeit-Test war schon auf main grün, erwartet); Gate-Lauf mit Standard-Timeout 540 s brach wegen Rechnerlast (Load über 200) ab, Einzelfehler waren Last-Flakes: Volllauf `pytest -n 6 tests/` = 10022 passed, 40 skipped, 0 failed; gezielt #1598/#289/#1006/#1081/CI-Gate = 97 passed.
- Spec-Klarstellung nötig (LOW): Soll `recheck_due` auch bei Bau-Repo ohne Basis öffnen (F001)?

## Confirmations
Confirmation: AC: AC-1 — Code reference: core/hooks/adversary_dialog.py:1109 — Evidence: Probelauf zeigt fbase/blob/fp je Fremddatei, Bau-Repo-Format unverändert. Status: CONFIRMED
Confirmation: AC: AC-2 — Code reference: core/hooks/adversary_dialog.py:963 — Evidence: test_konfliktfreies_aufsetzen_im_fremdrepo_gilt_weiter grün, RED auf main. Status: CONFIRMED
Confirmation: AC: AC-3 — Code reference: core/hooks/adversary_dialog.py:1082 — Evidence: test_konflikt_im_fremdrepo_oeffnet_nachpruefung grün (recheck öffnet, Gate offen). Status: CONFIRMED
Confirmation: AC: AC-4 — Code reference: tests/test_adversary_fremdrepo_1598.py:110 — Evidence: Nacharbeit bleibt gesperrt, bei zwei VERIFIED öffnet nichts. Status: CONFIRMED
Confirmation: AC: AC-5 — Code reference: core/hooks/adversary_dialog.py:900 — Evidence: 97 gezielte und 10022 Tests gesamt grün; Altdialog, gelöschte Datei, unbekannte Basis fail-closed. Status: CONFIRMED

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/adversary_dialog.py:1058
  Description: `_recheck_due` prüft Basis und `_unresolved` nur im Bau-Repo; hat das Bau-Repo keine Basis, steht eine Fremdbasis im Kopf und der Check scheitert (False).
  Spec requirement: AC-5 — unbekannte Basis fail-closed
  Conflict: Kein Verstoß, aber Sackgasse bleibt in dieser seltenen Konstellation.
  Remediation: Optional: Basis-Check je Datei (nur `_main_due_file`).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: tests/test_adversary_fremdrepo_1598.py:85
  Description: Stempel-Test belegt `fbase:`-Zeile nicht ausdrücklich.
  Spec requirement: AC-1
  Conflict: Testlücke, Verhalten selbst bewiesen.
  Remediation: assert "fbase:" im Abschnitt ergänzen.

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`); keine Tabelle angehängt.

## Verdict

VERDICT: VERIFIED

Keine Befunde mit Bruch; F001/F002 sind LOW (optional).

## Geprüfte Dateien

- sha256:d8215cfa224ba4e9e70ee65fd79907150d2fd2920cfde8762209c32d68a88a08  core/hooks/adversary_dialog.py
- sha256:cd81e1c199bef46d0a7649a738ab147e97d5be4b2343cb2d8f79d5719203aabb  tests/test_adversary_fremdrepo_1598.py

## Prüfbasis

- base: c91367268dcacbf32f9cdd5d926be53ed8f2eb01
- blob:ae293b2a44dfd2944feea8be776a2509a8f08ea1  core/hooks/adversary_dialog.py
- blob:ba1a606b2d83bf9e409325c9b4899465fa00e828  tests/test_adversary_fremdrepo_1598.py
- fp:fe7f4015650b98219afbdf57b0bba7906ebace0429a18f678bf1beaf09f6b691  core/hooks/adversary_dialog.py
- fp:1604a90f91be28df9ac28a64c4ec9f3b75a61de0b6bf5a0eb99f8b5551ec916d  tests/test_adversary_fremdrepo_1598.py
