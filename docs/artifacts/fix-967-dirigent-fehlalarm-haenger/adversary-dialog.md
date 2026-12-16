# Adversary Dialog — fix-967-dirigent-fehlalarm-haenger
Spec: docs/specs/fast/dirigent-fehlalarm-haenger-967.md
Datum: 2026-12-16

## Checkliste
- [x] **AC-1:** Given eine arbeitende Sitzung mit unbekannter Phase seit 21 Minuten oder Phase 6 seit 61 Minuten mit Wartevermerk / When `plan` läuft / Then gibt es kein `melden_haenger`.
- [x] **AC-2:** Given eine arbeitende Sitzung, seit mehr als 180 Minuten unverändert / When `plan` läuft / Then gibt es `melden_haenger`.
- [x] **AC-3:** Given eine ruhende Sitzung mit Hintergrundlauf und nächstem Befehl, unter 180 Minuten / When `plan` läuft / Then gibt es weder `anstossen` noch `melden_haenger`.
- [x] **AC-4:** Given eine ruhende Sitzung mit Hintergrundlauf seit mehr als 180 Minuten / When `plan` läuft / Then gibt es `melden_haenger`.
- [x] **AC-5:** Given eine ruhende Sitzung ohne Hintergrundlauf über der Schwelle / When `plan` läuft / Then wird wie bisher angestoßen beziehungsweise `melden_haenger` geliefert.
- [x] **AC-6:** Given eine Sitzung war lange arbeitend und wird ruhend / When der Dienst die Uhren fortschreibt / Then beginnen `seit` neu, und nach Ende eines Hintergrundlaufs beginnt auch `steht_seit` neu.
- [x] **AC-7:** Given Bildschirmausgaben mit Fußleiste „· 1 shell ·“, mit „1 shell still running“, nur mit „Ran 2 shell commands“ oder ein Lesefehler / When der Hintergrundlauf erkannt wird / Then gilt er nur in den ersten beiden Fällen als laufend.

## Dialog

### Runde 1
**Adversary:** Erste Fassung gegen echte Bildschirme (lokal und per `--machine`) und per Attrappen geprüft. BROKEN: F001 (laufender Teilagent nicht erkannt), F002 (Fenster von 6 Zeilen zu schmal), F003 („still running“ über der Eingabebox nicht gelesen), F004 (Hänger sofort nach Hintergrundlauf), F005 (Frist-Pfad ignoriert Hintergrundlauf), F006 (Fließtext trifft).
**Implementierer:** F001 bis F006 nachgebessert.

### Runde 2
**Adversary:** Nachbesserung live und per Attrappen geprüft. Teilagent, Fußleisten-Zähler und ruhende Sitzungen werden richtig eingeordnet. „← N agent“ nicht als laufend zu werten ist richtig. BROKEN: F007 (zweiter Anstoß nach `done` zu `idle` oder nach kurzer Unsichtbarkeit).
**Implementierer:** Vergleich mit `steht_seit` entfernt; der Dienst verwirft den Vermerk bei erkanntem Hintergrundlauf.

### Runde 3 (vom PO freigegeben)
**Adversary:** Gezielt F007, F004, AC-5 und AC-6 über `_seit`, `_anstoss_verfall` und `_sitzung_aktion` in Folge geprüft.
- `done` angestoßen, dann `idle`: `melden_haenger`, kein zweiter Anstoß.
- Angestoßen, eine Runde unsichtbar, wieder `idle`: `melden_haenger`, kein zweiter Anstoß.
- Angestoßen, Hintergrundlauf, Ende bei t=101: t=101 nichts, t=106 `anstossen`, t=111 `melden_haenger`.
- Einmaliger Lesefehler während eines Laufs: keine Aktion.
**Implementierer:** nicht befragt.

## Findings

**F001, CRITICAL: behoben**
Code reference: core/hooks/lage_uebersicht.py:232

**F002, HIGH: behoben**
Code reference: core/hooks/lage_uebersicht.py:228

**F003, HIGH: behoben**
Code reference: core/hooks/lage_uebersicht.py:229

**F004, MEDIUM: behoben**
Code reference: core/hooks/dirigent_dienst.py:439

**F005, MEDIUM: behoben**
Code reference: core/hooks/dirigent.py:158

**F006, LOW: behoben**
Code reference: core/hooks/lage_uebersicht.py:51

**F007, HIGH: behoben**
Code reference: core/hooks/dirigent.py:129

**F008, LOW: offen**
Code reference: core/hooks/dirigent.py:158
Geweckt, Hintergrundlauf, Ende: sofort `melden_haenger`, falls der Dienst die Sitzung danach nicht als `working` gesehen hat.

**F009, LOW: offen**
Code reference: core/hooks/lage_uebersicht.py:52
Nur per Probe: bei benannter oberer Eingabebox-Linie oder mehr als 3 Zeilen zwischen `✻`-Zeile und Box wird „still running“ nicht gelesen; Zähler und `◯`-Zeilen decken die üblichen Fälle ab.

## Confirmations

**AC-1: CONFIRMED**
Code reference: core/hooks/dirigent.py:187

**AC-2: CONFIRMED**
Code reference: core/hooks/dirigent.py:188

**AC-3: CONFIRMED**
Code reference: core/hooks/dirigent.py:126

**AC-4: CONFIRMED**
Code reference: core/hooks/dirigent.py:188

**AC-5: CONFIRMED**
Code reference: core/hooks/dirigent.py:129

**AC-6: CONFIRMED**
Code reference: core/hooks/dirigent.py:371

**AC-6 (Dienst): CONFIRMED**
Code reference: core/hooks/dirigent_dienst.py:439

**AC-7: CONFIRMED**
Code reference: core/hooks/lage_uebersicht.py:233

## Hinweise ohne Befund
- Spec-Punkt 4 nennt nur die Fußleiste; der Code wertet zusätzlich `◯`-Zeilen und die `✻`-Zeile über der Box aus.

## Herkunft der Vorbedingungen

Keine Tabelle: kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict
VERDICT: VERIFIED
Tests: 510 bestanden, 0 rot, 6 übersprungen (gezielte Auswahl). Checkliste 7/7. Offen nur F008 und F009 (LOW).

## Geprüfte Dateien

- sha256:a67dd249a95947709c5abecff83d9f2ae956655d1923086f6ad028e6955e0ac0  core/hooks/dirigent.py
- sha256:6673e941c39080c7540269d05477c20604475b1f5bf549bec567aedbf7def0cb  core/hooks/dirigent_dienst.py
- sha256:a0f154bb8b056fa652c2fd9f12b008e00deb593189d7dfc2eb51af8567749cd1  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 1f45de051b2d6a9c72edae3e98202e1e8e5f95ce
- blob:f08edeed23d5fb95d28994ec79c154b49c4cc684  core/hooks/dirigent.py
- blob:0cad89f4f4171615563cc4c14e06440f2ebd7e2a  core/hooks/dirigent_dienst.py
- blob:feed691558146547f2f50b0d187124fef67b1e36  core/hooks/lage_uebersicht.py
- fp:4088e34d02610f6fdb4f0315a7cbe42528b38c4a6376423dd0dc8d836eb7eb76  core/hooks/dirigent.py
- fp:9856c5f22e89874c44290e5c2ffbea6cb869dc1872864556c46982ccc01b6b35  core/hooks/dirigent_dienst.py
- fp:f57973508f100b07095f057a38ee7280bfd4803b7a580c0e18ffcc187a4a3297  core/hooks/lage_uebersicht.py
