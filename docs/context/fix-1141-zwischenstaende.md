# Kontext fix-1141-zwischenstaende (Issue #1141, Folgearbeit)

## Problem
`main_folder_heal._remnant_kind` vergleicht jede geänderte Datei nur mit dem Blob an der Spitze von `origin/main` (`_tree(folder, upstream, …)`). Der echte Server-Rest stammt von einem Zwischenstand (9b2296f7, 129 Commits hinter Spitze): alle 7 Dateien gelten gegen die Spitze als „abweichend“, der Hauptordner bleibt blockiert. Akzeptanz verlangt: gleich mit *einer Fassung aus HEAD..origin/main* oder deren 4096er-Anfang.

## Betroffene Stellen
- core/hooks/main_folder_heal.py: `_tree` (Z.82), `_remnant_kind` (Z.234), `_classify_remnants` (Z.257; Kandidaten = Diff HEAD..upstream, schon korrekt).
- tests/test_reste_nachziehen_1141.py (354 Z., AC-1..13, nur Spitzenfall), docs/specs/fix-1141-reste-nachziehen.md (AC-1 „Upstream-Blob“ zu eng).

## Ansatz
Je Pfad alle Fassungen aus `git log HEAD..upstream -- <pfad>` (Blob per `rev-parse <commit>:<pfad>`, Modus per ls-tree) einsammeln; Datei ist „voll“, wenn gleich einer Fassung, „anfang“, wenn 4096er-Vielfaches und Präfix einer Fassung. Mindestens ein „voll“ bleibt Pflicht. Neuer Test: Rest von Commit 2, Upstream auf Commit 3.

## Risiken
Laufzeit bei vielen Commits/Dateien (Deadline vorhanden, Pfade in Chunks); gelöschte/umbenannte Pfade (fehlende Fassung → abweichend); Modus-Vergleich je Fassung.

## Analysis

**Art:** Bugfix (Lücke zwischen Akzeptanz und Umsetzung). **Root Cause:** `_classify_remnants` ruft `_tree(folder, upstream, changed)` und vergleicht nur mit dem Blob an der Spitze (`main_folder_heal.py:272`, `_remnant_kind` Z.234–251). Beleg: Server-Zustand 2026-12-18, alle 7 Dateien „voll/anfang @9b2296f7“, gegen Spitze „abweichend“.

**Variante A (empfohlen):** je geänderter Datei die Fassungen aus `git log --format=%H HEAD..upstream -- <pfad>` einsammeln (Blob via `ls-tree <commit> -- <pfad>`, Modus je Fassung), Datei „voll“ bei Gleichheit mit irgendeiner, „anfang“ bei 4096er-Vielfachem und Präfix irgendeiner; Rest der Logik (≥1 „voll“, sonst Block) unverändert. Änderung ~25 Zeilen in einer Datei plus Test mit Zwischen-Commit.
**Variante B:** nur die Fassung vom ältesten Commit je Pfad prüfen: weniger Aufrufe, verfehlt aber Reste von mittleren Ständen (Akzeptanz „eine Fassung“) – verworfen.
**Variante C:** Reste gegen `ORIG_HEAD`-Stand prüfen: im Befund nachweislich vorhanden, aber nicht verlässlich (wird von anderen Befehlen überschrieben) – verworfen. Würde kippen, wenn Git ORIG_HEAD garantierte.

**Mehrdeutigkeit:** Datei passt zu zwei Fassungen (voll in A, Anfang in B) → voll gewinnt. Pfad in HEAD..upstream gelöscht/neu → keine Fassung → abweichend.
**Aufwand:** 1 Quelldatei, ~25 Zeilen App-Code, im Limit. **Risiko:** Niedrig–Mittel (Heilung verschiebt Dateien; Sicherung nach agentos-reste bleibt, Fail-Safe: jeder Zweifel blockiert).
**Außerhalb Scope:** iMac-Hauptordner auf fremdem Zweig (#1034, eigenes Issue); Betriebsnachweis erst nach Release.
