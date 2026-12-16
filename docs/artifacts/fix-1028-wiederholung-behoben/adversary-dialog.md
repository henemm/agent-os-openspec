# Adversary Dialog — fix-1028-wiederholung-behoben
Spec: docs/specs/fast/fix-1028-wiederholung-behoben.md
Datum: 2026-12-16

## Checkliste
- [x] **AC-1:** 10 Minuten ohne Startversuch: keine Störung `wiederholung` mehr, offene Fragesitzung wie bei jeder behobenen Störung.
- [x] **AC-2:** Fragesitzung zu, kein Versuch im Lauf: keine neue Fragesitzung, kein Anlauf gezählt.
- [x] **AC-3:** In jedem Lauf gesperrt: Störung bleibt, Folgeanläufe wie bisher.
- [x] **AC-4:** Neuer gesperrter Versuch in der Sperrfrist: Start gesperrt, Störung gilt wieder.
- [x] **AC-5:** Altwert `gesperrt: true`: kein Fehler, erst beim nächsten gesperrten Versuch wieder Störung.

## Dialog

### Runde 1
**Adversary:** Belege je AC, Zeitgrenze, andere Aufrufer.
**Implementierer:** 5 neue Tests (laut red.txt vorher 4 rot, 1 grün: AC-3). `stoerungen()` hat als Produktionsaufrufer nur `lauf`. Grenze geprüft: t0+10min-1s noch Störung, t0+10min behoben. `start_gesperrt` ist im Diff unberührt.

### Runde 2
**Adversary:** Offene Sitzung working/blocked bei behobener Störung, zwei Repos mit gleicher Issue-Nummer, Anzahl-Störung, gescheiterter Sitzungsstart, pendelnde Versuche, Lauf ohne Auftrag.
**Implementierer:** working/blocked: Sitzung bleibt offen, erneute Sperre startet keine zweite, idle schließt sie. Zwei Repos zählen getrennt. Anzahl-Störung (anstoßen, 12 Läufe) samt Folgeanlauf 2 ohne neuen Versuch unverändert. Die übrigen Angriffe stehen unter F001 bis F003.

## Findings

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_wiederholung.py:127
  Description: Pausieren die Startversuche 10 Minuten oder länger, obwohl das Problem besteht, fällt der Eintrag samt Anlauf-Zähler weg; der nächste gesperrte Versuch beginnt wieder bei Anlauf 1.
  Spec requirement: AC-1, AC-4
  Conflict: Kein Verstoß, folgt der Spec wörtlich.
  Remediation: Nur falls im Betrieb beobachtet: Anlauf-Zähler behalten, solange die 60-Minuten-Zählung lebt.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_dienst.py:792
  Description: Ohne angemeldeten Auftrag bleibt eine offene Fragesitzung stehen (nur gelesen, nicht ausgeführt).
  Spec requirement: AC-1
  Conflict: Bestand, durch diesen Diff nicht verändert.
  Remediation: Bei Bedarf eigenes Issue.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_stoerung.py:248
  Description: Scheitert der Start des Folgeanlaufs und kommt danach kein Versuch mehr, wird nicht nachgeholt.
  Spec requirement: AC-2
  Conflict: Keiner, so verlangt.
  Remediation: keine.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_wiederholung.py:128
  Evidence: `frisch` nur bei `jetzt - seit < RUHE_S`; test_ac1 und Grenzprobe (599 s / 600 s).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_stoerung.py:248
  Evidence: `ruhend` überspringt `_anlauf` und `_fragen`; test_ac2.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_wiederholung.py:102
  Evidence: Jeder gesperrte Versuch setzt `gesperrt = jetzt`; test_ac3 über 19 Läufe.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_wiederholung.py:148
  Evidence: `start_gesperrt` liest unverändert nur `zuletzt` und `anzahl`; test_ac4.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_wiederholung.py:119
  Evidence: `bool` ist ausgeschlossen, `true` ergibt None; test_ac5.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED
Tests: 6343 passed, 0 failed, 13 übersprungen (Nachlauf auf neuem Hauptstand nach #981)
Checklist: 5/5 Punkte belegt
Regressions: keine gefunden

## Geprüfte Dateien

- sha256:bc45f85e79441656c43b84a4b9ba04e3d86d01f8b902b7e8b4e85a2af131fc6e  core/hooks/dirigent_dienst.py
- sha256:60ab446e1d52dabce18d202b99e132add5bc832660676843df5e8cca6372523f  core/hooks/dirigent_stoerung.py
- sha256:74489f5b144567740ab16ddd4e06745423e22d38b3f18f8049a3b9d81d3c28de  core/hooks/dirigent_wiederholung.py

## Prüfbasis

- base: c67c02783cfec7a329241ac3f8a36f02429e7db2
- blob:49421416f8f3b000ed7fd0624be470e80c27cba2  core/hooks/dirigent_dienst.py
- blob:1174757a01b7508a27d2b3610fe977f88912c829  core/hooks/dirigent_stoerung.py
- blob:593a917e360678720615abeee53bcbede46706f9  core/hooks/dirigent_wiederholung.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/dirigent_dienst.py
- fp:fee4cc6e5e742f69ede5ee733de8029e8cda333e0195b64962600b2cb064dbb6  core/hooks/dirigent_stoerung.py
- fp:89827ee56c57dbbee45380e73da94d26c52fe9eb3493291f077e51d974a4e381  core/hooks/dirigent_wiederholung.py
