# Adversary Dialog — dirigent-ortsregel
Spec: docs/specs/fast/dirigent-ortsregel-888.md
Datum: 2026-12-13 23:15

## Checkliste
- [x] **AC-1:** `ortsplaetze("henemm-infra", PLAETZE, tabelle)` liefert iMac, MacBook Pro und MacBook Air gleich 0 und Server unverändert 2; ein Repo mit beiden Ordnern (gregor_zwanzig) behält alle Plätze.
- [x] **AC-2:** `ortsplaetze("Meditationstimer", …)` mit den zwei Tabelleneinträgen (nur Server und nur iMac) ergibt nur iMac mit 5 Plätzen, alle anderen 0 (Schnittmenge).
- [x] **AC-3:** Unbekanntes Repo, leere Tabelle oder fehlende Tabellendatei liefern die Plätze unverändert und werfen keinen Fehler.
- [x] **AC-4:** `_runde` wendet die Regel auf die Plätze des Auftrags an (auch bei bereits gespeicherten Plätzen), sodass für henemm-infra kein Start auf dem iMac geplant wird.
- [x] **AC-6:** Ein Issue mit Label `ort:imac` darf in `plan()` auch auf Rechnern starten, die der Repo-Standard sperrt (iMac); ohne Label bleibt der Standard. Pro Runde bekommt jeder Rechner höchstens einen Start, belegte Plätze zählen gemeinsam.
- [x] **AC-5:** `core/commands/dirigent.md` beschreibt die Ortsregel und nennt die Quelle; Befehlstext und Generat `skills/` sind gleich.

## Dialog

### Runde 1
**Adversary:** Suite `pytest tests/test_dirigent_ortsregel_888.py tests/ -k dirigent`: 49 passed, 0 failed. Echte Tabelle (sitzung-starten.sh) gelesen: henemm-infra -> nur Server (0/2/0/0); gregor_zwanzig und frieda-reist -> alle Plätze; Meditationstimer -> nur iMac 5; unbekanntes Repo, "", None, bytes -> unverändert; Eingabedict nicht mutiert. Kommentarzeilen der Tabelle werden vom Regex verworfen.
**Implementierer:** n/a (Erstprüfung).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:78
  Evidence: ortsplaetze + _erlaubt (Zeile 66-95) liefert für henemm-infra Server 2, Rest 0; gregor_zwanzig unverändert (Live-Lauf gegen echte Tabelle).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent.py:93
  Evidence: Zeile 93 `[t for t in treffer if t[0]] or treffer` entfernt reine Server-Einträge, Ergebnis Meditationstimer nur iMac 5 (Live-Lauf).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent.py:56
  Evidence: _tabelle_text fängt OSError/UnicodeDecodeError; ortsplaetze gibt bei Nichttreffer dict(plaetze) zurück (Zeile 91); None/""/bytes geprüft ohne Fehler.
  Status: CONFIRMED

### Runde 2
**Adversary:** Randfälle: Basename mit Slash (`rstrip("/")`, Zeile 85 und 267) ok; _runde nutzt `d.get("plaetze") or PLAETZE` und begrenzt immer neu (Zeile 266-272), also auch bei gespeicherten Plätzen; pro Runde je Rechner höchstens ein Start (`verwendet`, Zeile 162-169), belegte Plätze zählen über _freie_rechner. Befehlstext enthält Abschnitt Ortsregel mit Quelle; skills/dirigent/SKILL.md ist Generat (Differenz nur Frontmatter/Kopf, Tests grün).

Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent.py:164
  Description: Ein Issue mit Label `ort:imac` bekommt die ungekürzten Plätze `frei` (alle Rechner). Live: henemm-infra, drei offene Issues (#1 ort:imac, #2 ohne, #3 ort:imac) -> #3 startet auf MacBook Pro, obwohl der Standard Mac-Plätze sperrt und das Label nur den iMac erlauben soll.
  Spec requirement: AC-6 — darf auch auf Rechnern starten, die der Standard sperrt (iMac)
  Conflict: Wortlaut erlaubt "Rechnern ... (iMac)", Text der Entscheidung nur iMac; Umsetzung öffnet MacBook Pro/Air und bei vollem iMac auch Server-Fallback. Spec mehrdeutig.
  Remediation: Für Label-Issues nur `{iMac: frei[iMac]}` als Quelle verwenden, oder Spec auf "alle ungekürzten Rechner" präzisieren.

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:267
  Evidence: _runde ruft ortsplaetze auf d["plaetze"], plan bekommt begrenzte Plätze; Live: henemm-infra ohne Label -> kein iMac-Start.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent.py:164
  Evidence: core/commands/dirigent.md Abschnitt "## Ortsregel" nennt PROJEKTE und ort:imac; Tests grün. AC-6 ohne Label bleibt Standard, Einmal-Start je Rechner bestätigt (Zeile 164-169).
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict
VERDICT: AMBIGUOUS
F001: Label ort:imac öffnet auch MacBook Pro/Air (Spec-Wortlaut mehrdeutig). Tests: 49 passed, 0 failed.

## Geprüfte Dateien

- sha256:4ded5b1d94286118d3043d46499135912e7c4d8629aa2da4ab9d589ed8b2851d  core/hooks/dirigent.py

## Prüfbasis

- base: a08efa714187958ec62521d918d154715ffd9232
- blob:d9c900db66e94b496e0e1669652fff3e28b7ace2  core/hooks/dirigent.py
- fp:b6e7f826109f648b20d9a952828bd4f53f13e275b53b0bfdd22048f7e3082929  core/hooks/dirigent.py

## Geprüfte Dateien

- sha256:43d3a06d40ff6dc48090bc508fb21201e894da0ebaa9155b81c3dec99d6d8ac9  core/hooks/dirigent.py

## Prüfbasis

- base: a08efa714187958ec62521d918d154715ffd9232
- blob:0a0db4f4a6428115258966a7f603363600cebbfc  core/hooks/dirigent.py
- fp:33c13668e42861a69263c55496ac975f5726bf2c8bcd680ee2bcda3865381b78  core/hooks/dirigent.py
