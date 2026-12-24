# Adversary Dialog — fix-1560-leitstand-auslasten
Spec: docs/specs/fast/leitstand-auslasten-1560.md
Datum: 2026-12-24 23:30

## Checkliste
- [x] **AC-1:** Zählung bauend, `turn` nur für working und nur bei Meldung oder fälliger Prüfung. Code reference: core/hooks/leitstand_warten.py:376
- [x] **AC-2:** Auslastungszeile in jeder Wartemeldung, Soll aus Datei, Env oder 3. Code reference: core/hooks/leitstand_warten.py:342
- [x] **AC-3:** Auslastungsprüfung nach Frist, erster Lauf (SessionStart) sofort, bei vollem Soll still. Code reference: core/hooks/leitstand_warten.py:481
- [x] **AC-4:** Abschnitt „Auslasten“ in leitstand.md. Code reference: core/agents/leitstand.md:184
- [x] **AC-5:** Tests grün, bedienung.md nennt Soll und Takt. Code reference: docs/bedienung.md:147

## Dialog

### Runde 1
**Adversary:** AC-1: Wird `turn` für nicht-working-Sitzungen oder in jeder 20-s-Runde gelesen? `hc get` schlägt fehl? AC-2: Soll 0/negativ/Text/kaputte Datei? AC-3: Prüfzeit-Datei kaputt, Neustart, Stop gegen SessionStart?
**Implementierer:** `bauend_zaehlen` überspringt alles außer working (core/hooks/leitstand_warten.py:376), Aufruf nur bei Meldung oder abgelaufener Frist (:515). Fehler bei `hc get` zählt als bauend (:379-385). `soll()` fällt in allen Fehlerfällen auf 3 (:340-352). Kaputte Prüfzeit-Datei: Frist beginnt jetzt, außer SessionStart; Schreiben atomar. Test test_ac1_turn_nur_bei_meldung_und_nur_fuer_working belegt es.

### Runde 2
**Adversary:** Bestehende Wartemeldungen, Entprellung, Erledigt-Erkennung? AC-4/AC-5? Funktionslänge?
**Implementierer:** `abgleich`, `_speichern`, `themen_erledigen` unverändert; Funktionen ≤ 45 Zeilen (main aufgeteilt). Abschnitt und Doku vorhanden; 450 Leitstand-Tests grün, 1 übersprungen (nicht #1560).

Code reference: core/hooks/leitstand_warten.py:376
Code reference: core/agents/leitstand.md:184
Code reference: docs/bedienung.md:147
Code reference: tests/test_leitstand_auslasten_1560.py:91

## Herkunft der Vorbedingungen

Keine neuen Vorbedingungen aus Fremdquellen.

## Verdict
**VERIFIED**

Befunde LOW (kein Bruch): F001 nicht erreichbarer Rechner zählt zu niedrig, Meldung nennt „nicht erreichbar“; F002 Spec-Klarstellung: soll≤0 → 3, Wartemeldung setzt Prüffrist zurück.

## Geprüfte Dateien

- sha256:df55d9137e383ff3aa730efc4600a92aff0e89dee110fb9126cbf4e67769ee03  core/agents/leitstand.md
- sha256:5639c1345cb9ea6d7b6b48448770e73be1c749270ee719fb47623efc218f303b  core/hooks/leitstand_warten.py
- sha256:878af4322b00e778df36671fd8929af13f81237440b85f048988c5465d409d5f  docs/bedienung.md
- sha256:2e7590ebe528dd99d99704de833e5a5d9fc0bd1f42e5e3450370677b6d280329  tests/test_leitstand_auslasten_1560.py

## Prüfbasis

- base: 44ed70d32320fddfdfc17408053bf8b3ea874ff0
- blob:aa8f461fd02e1b2523b5333b12126da9f329c130  core/agents/leitstand.md
- blob:6142ee0cc39e74fe89ce1c89c8fc9e52c2cccf2e  core/hooks/leitstand_warten.py
- blob:03d059d420f0f318160cf40b0d2cdd011863a868  docs/bedienung.md
- blob:cf9e85eb21a631252afb6b74abd7f9ee8c0696d8  tests/test_leitstand_auslasten_1560.py
- fp:30c6fb56813adac3b13779fbb88296beae5a2f2d26634841599abc3de8d68674  core/agents/leitstand.md
- fp:135a6d5bdc07e5ce27b286561adfac66a4e70f4037f647d3174432cf17dc3d8b  core/hooks/leitstand_warten.py
- fp:516c64069c883f0d800a65735cfd5fe2426cd0a9679ca652eda38f4221942948  docs/bedienung.md
- fp:4cd289ca7e216bf4b6f8e7bfa23e98535a185796541bacf080107e817e1e9e3a  tests/test_leitstand_auslasten_1560.py

## Geprüfte Dateien

- sha256:df55d9137e383ff3aa730efc4600a92aff0e89dee110fb9126cbf4e67769ee03  core/agents/leitstand.md
- sha256:5639c1345cb9ea6d7b6b48448770e73be1c749270ee719fb47623efc218f303b  core/hooks/leitstand_warten.py
- sha256:878af4322b00e778df36671fd8929af13f81237440b85f048988c5465d409d5f  docs/bedienung.md
- sha256:2e7590ebe528dd99d99704de833e5a5d9fc0bd1f42e5e3450370677b6d280329  tests/test_leitstand_auslasten_1560.py

## Prüfbasis

- base: 44ed70d32320fddfdfc17408053bf8b3ea874ff0
- blob:aa8f461fd02e1b2523b5333b12126da9f329c130  core/agents/leitstand.md
- blob:6142ee0cc39e74fe89ce1c89c8fc9e52c2cccf2e  core/hooks/leitstand_warten.py
- blob:03d059d420f0f318160cf40b0d2cdd011863a868  docs/bedienung.md
- blob:cf9e85eb21a631252afb6b74abd7f9ee8c0696d8  tests/test_leitstand_auslasten_1560.py
- fp:30c6fb56813adac3b13779fbb88296beae5a2f2d26634841599abc3de8d68674  core/agents/leitstand.md
- fp:135a6d5bdc07e5ce27b286561adfac66a4e70f4037f647d3174432cf17dc3d8b  core/hooks/leitstand_warten.py
- fp:516c64069c883f0d800a65735cfd5fe2426cd0a9679ca652eda38f4221942948  docs/bedienung.md
- fp:4cd289ca7e216bf4b6f8e7bfa23e98535a185796541bacf080107e817e1e9e3a  tests/test_leitstand_auslasten_1560.py

## Geprüfte Dateien

- sha256:df55d9137e383ff3aa730efc4600a92aff0e89dee110fb9126cbf4e67769ee03  core/agents/leitstand.md
- sha256:5639c1345cb9ea6d7b6b48448770e73be1c749270ee719fb47623efc218f303b  core/hooks/leitstand_warten.py
- sha256:878af4322b00e778df36671fd8929af13f81237440b85f048988c5465d409d5f  docs/bedienung.md
- sha256:2e7590ebe528dd99d99704de833e5a5d9fc0bd1f42e5e3450370677b6d280329  tests/test_leitstand_auslasten_1560.py

## Prüfbasis

- base: 44ed70d32320fddfdfc17408053bf8b3ea874ff0
- blob:aa8f461fd02e1b2523b5333b12126da9f329c130  core/agents/leitstand.md
- blob:6142ee0cc39e74fe89ce1c89c8fc9e52c2cccf2e  core/hooks/leitstand_warten.py
- blob:03d059d420f0f318160cf40b0d2cdd011863a868  docs/bedienung.md
- blob:cf9e85eb21a631252afb6b74abd7f9ee8c0696d8  tests/test_leitstand_auslasten_1560.py
- fp:30c6fb56813adac3b13779fbb88296beae5a2f2d26634841599abc3de8d68674  core/agents/leitstand.md
- fp:135a6d5bdc07e5ce27b286561adfac66a4e70f4037f647d3174432cf17dc3d8b  core/hooks/leitstand_warten.py
- fp:516c64069c883f0d800a65735cfd5fe2426cd0a9679ca652eda38f4221942948  docs/bedienung.md
- fp:4cd289ca7e216bf4b6f8e7bfa23e98535a185796541bacf080107e817e1e9e3a  tests/test_leitstand_auslasten_1560.py
