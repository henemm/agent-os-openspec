# Adversary Dialog — dirigent-stand-wartet-po
Spec: docs/specs/fast/dirigent-stand-wartet-po-958.md
Datum: 2026-12-16

## Checkliste
- [x] **AC-1:** wartender Teil steht genau einmal in `wartet_auf_po` jedes zugehoerigen Auftrags
- [x] **AC-2:** Epic selbst wartend: `repo#Epic` im Epic-Auftrag
- [x] **AC-3:** fremdes wartendes Issue in keinem Auftrag
- [x] **AC-4:** `wartet.json` einmal je Lauf, bei Soll/Ist-Ausfall letzter Stand
- [x] **AC-5:** `stand.json` auch bei scheiterndem Schritt, erledigter Auftrag bleibt abgemeldet

## Dialog

### Runde 1
**Adversary:** Ein Issue in zwei Auftraegen? Soll/Ist-Ausfall? Ausnahme in einem Schritt? Epic-Eintrag? Reihenfolge stand.json vor po_lauf? Alle Schreibstellen von wartet.json? Format `repo#n` gleich?
**Implementierer:** Code reference: core/hooks/dirigent_dienst.py:602 (teile je Auftrag), :457-463 (_stand_wartet, dict.fromkeys), :595-601 (Ausfall kehrt vor teile zurueck), :670-676 (try/finally), :680-681 (einziger wartet_schreiben), core/hooks/dirigent_stoerung.py:66-73 (_issue_text) = `repo#n`, core/hooks/dirigent_epic.py:309 (epic_po-Key).

### Runde 2
**Adversary:** Beweis je AC.
**Implementierer:** AC-1 :457-463; AC-2 :449-454 + dirigent_epic.py:309; AC-3 :461 (nur Teile des Auftrags); AC-4 :680-681; AC-5 :670-676 und Abmeldung :509-513. Tests: 9 neue + 260 Dirigent-Tests gruen.

## Belege
Code reference: core/hooks/dirigent_dienst.py:602
Code reference: core/hooks/dirigent_dienst.py:457
Code reference: core/hooks/dirigent_dienst.py:670
Code reference: core/hooks/dirigent_dienst.py:681
Code reference: core/hooks/dirigent_epic.py:309

## Herkunft der Vorbedingungen

Keine UI-/Sprachvorbedingungen; reine Dienstlogik.

## Findings
- F001, LOW, edge_case: core/hooks/dirigent_dienst.py:670-681. Bei BaseException liefen po_lauf und wartet.json nicht; die `*_lauf` fangen Exception selbst. Kein Blocker.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:5feebb39f025c6f03472e05e5ea6ff38f85257d3faa64deaa0ce19b5a3b6fe7b  core/hooks/dirigent_dienst.py
- sha256:73222213945ab1de1ec3d038c55471f734d31bcdf69e714156e8be287bff23a3  core/hooks/dirigent_epic.py

## Prüfbasis

- base: 650433c86a1fe9d4b8a70fe4352c6bf3e6e0f6c7
- blob:662defd4bbd14c34e7f55b34d967b51c223abbd4  core/hooks/dirigent_dienst.py
- blob:ca89e59473433683278dc73981e8e52edc6c1fc3  core/hooks/dirigent_epic.py
- fp:aa34bbf70d328cb21714c21c10fc8cb82c21a1817f929cfbd3144ce679ec3e57  core/hooks/dirigent_dienst.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/dirigent_epic.py
