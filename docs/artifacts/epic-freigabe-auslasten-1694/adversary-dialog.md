# Adversary Dialog — epic-freigabe-auslasten-1694
Spec: docs/specs/fast/epic-freigabe-auslasten-1694.md
Datum: 2026-12-27 13:52

## Checkliste
- [x] **AC-1:** `startbar_signatur` liefert nur offene Nicht-Epic-Issues ohne Sitzung und ohne Label `ruht`, deren Epic das Label `epic:freigegeben` trägt; ohne freigegebenes Epic ist das Ergebnis leer. — Beleg: Confirmation: AC-1
- [x] **AC-2:** Fällige Auslastungsprüfung unter Soll mit startbaren Teilen weckt den Leitstand; ohne freigegebenes Epic (leere Menge) weckt sie nicht. — Beleg: Confirmation: AC-2
- [x] **AC-3:** Die Auslastungszeile jeder Wartemeldung nennt die startbaren Teile freigegebener Epics bzw. dass keiner startbar ist; das Präfix „Auslastung: bauend x von y“ bleibt. — Beleg: Confirmation: AC-3
- [x] **AC-4:** `leitstand.md` Abschnitt „Auslasten“ nennt `epic:freigegeben`, die Ausnahmen direkter PO-Auftrag und laufender Ausfall, die Ruhe-Regel (`ruht`) und „kein Teil eines freigegebenen Epics“. Zusätzlich: der Leitstand ordnet jedes neue Issue beim Anlegen einem Epic zu; ein Teil, das Claude nach der Freigabe selbst an ein freigegebenes Epic hängt, bekommt sofort das Label `ruht`, das erst nach dem Ja des PO entfernt wird (Wortlaut des Ja als Kommentar am Teil festhalten). Das Label `ruht` existiert im Repo. — Beleg: Confirmation: AC-4
- [x] **AC-5:** Die Anleitung `docs/bedienung.md` beschreibt die Regel für den Wecktext der Auslastungsprüfung. — Beleg: Confirmation: AC-5

## Dialog

### Runde 1
Befund F001 (LOW, anti_pattern): _warten umfasst 51 Zeilen (core/hooks/leitstand_warten.py:663-713), Vorgabe 50; kein Test erzwingt das.
Confirmation: AC-1 Code reference: core/hooks/leitstand_warten.py:534 frei = Epics mit Label epic:freigegeben, offen = ohne epic/ruht mit parent in frei; Sitzungen abgezogen; parent null -> isinstance-Pruefung; gh-Fehler -> None.
Confirmation: AC-2 Code reference: core/hooks/leitstand_warten.py:686 leere Menge bei faelliger Pruefung bleibt stumm (not sig).
Confirmation: AC-3 Code reference: core/hooks/leitstand_warten.py:562 startbar_zeile, angehaengt nach auslastung() in :706.
Runde 1: Tests tests/test_leitstand_*.py 464 passed, 1 skipped. gh issue list --json parent liefert parent.number, Labels ruht und epic:freigegeben existieren.

### Runde 2
Runde 2 Randfaelle: Epic geschlossen (nicht in offener Liste) -> Teile nicht startbar, korrekt. gh-Fehler -> None -> weckt (konservativ, wie #1642). Wartemeldung mit zeilen: sig wird berechnet, aber sig_alt nicht ueberschrieben, damit Pruefung nicht verschluckt wird. Doppelter Aufruf startbar_zeile ist rein kosmetisch.
Confirmation: AC-4 Code reference: core/agents/leitstand.md:203 Abschnitt Nur freigegebene Epics: epic:freigegeben, PO-Auftrag, laufender Ausfall, Ruhe-Regel ruht, Epic-Zuordnung, Ja-Kommentar.
Confirmation: AC-5 Code reference: docs/bedienung.md:1 Wecktext-Regel angepasst (Diff vorhanden).

### Runde 3
Zitate der geaenderten Dateien:
Code reference: core/hooks/leitstand_warten.py:534
Code reference: core/agents/leitstand.md:203
Code reference: docs/bedienung.md:1

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

Kein Sprachprofil konfiguriert (precondition_origins.default_lang).

## Verdict
**VERIFIED**

F001 LOW (_warten 51 statt 50 Zeilen) nicht blockierend; 464 passed, 1 skipped; alle 5 ACs belegt.

## Geprüfte Dateien

- sha256:e2a7d72f536859342884091ddec2b669550302485b4f13e45cfb6f6ecf0ac6d8  core/agents/leitstand.md
- sha256:b811a719957c10783e0d3049773edd7ae496e0d67131e77b3da810107dc8bb47  core/hooks/leitstand_warten.py
- sha256:f348a0764605d7e26c99ce67d1d8289b3f0f2e77c291d0957c4954c88df05033  docs/bedienung.md

## Prüfbasis

- base: d705a2299386d278470632807cac6cd03e65f119
- blob:fcf45a8177b0543ee4219e32cdc030094903bf4a  core/agents/leitstand.md
- blob:86f5fcd021bcdf773231082258495b4f52c5f776  core/hooks/leitstand_warten.py
- blob:4b2c4825ca1a77e45241d2c5a30a4db882501baf  docs/bedienung.md
- fp:b65a53dbcdf405222db4a37a6b8f1353a9484c857b67d743bb1d8a4932c940dd  core/agents/leitstand.md
- fp:4509901a8545b426d956d8df00882ab0f2079e51a95d5caa696d58feb75c8d3d  core/hooks/leitstand_warten.py
- fp:66713b637c09d80fab39c20339f35ab857131ef633055879b7d736dddcd9c36d  docs/bedienung.md
