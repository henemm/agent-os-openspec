# Mini-Spec: dirigent-ortsregel (Issue #888)

`/dirigent` übernimmt feste Plätze (`PLAETZE`: iMac 5, Server 2, MacBook Pro 4, MacBook Air 0),
egal welches Repo. henemm-infra wurde so auf den iMac gelegt, obwohl es nur auf dem Server
laufen darf. Der Dirigent soll die Plätze auf die erlaubten Rechner begrenzen.

## Entscheidung

Quelle ist die Projekttabelle `PROJEKTE` in `henemm-infra/scripts/sitzung-starten.sh`
(Server `~/henemm-infra`, Macs `~/Developer/henemm-infra`), Format `schluessel|Name|iMac-Ordner|Server-Ordner`.
Alternative „eigene Ortsliste im Framework“ verworfen: zweite Wahrheit, die auseinanderläuft.

## Scope

- In: reine Funktion `ortsplaetze(repo, plaetze, tabelle_text) -> dict` in `core/hooks/dirigent.py`
  plus Lesen der Tabelle; Anwendung in `_runde` (wirkt jede Runde, also auch für laufende Dirigenten);
  Ausnahme je Issue per Label `ort:imac` in `plan()` (Tech-Lead-Entscheidung im Issue, 2026-12-13:
  Ort gilt je Issue, Repo-Standard laut Tabelle, ohne Label gilt der Standard);
  `core/commands/dirigent.md` angepasst; Test, CHANGELOG, Version.
- Out: `_gestartet` bleibt unverändert (Plan ist die Schranke, das Label ist dort nicht bekannt);
  Ergänzung der globalen CLAUDE.md in henemm-infra (eigener PR dort); `sitzung-starten.sh` selbst, andere Hooks, Dirigent-Zustandsformat.

## Regel

Repo = Ordner-Basisname (`basename` des Pfads). Alle Einträge, deren iMac- oder Server-Ordner diesen Basisnamen haben, zählen.
- iMac- und Server-Ordner vorhanden: Plätze unverändert (alle Rechner).
- Nur Server-Ordner: Mac-Plätze (iMac, MacBook Pro, MacBook Air) = 0.
- Nur iMac-Ordner: nur der iMac behält seine Plätze; Server, MacBook Pro und MacBook Air = 0.
- Mehrere Einträge mit demselben Basisnamen (Meditationstimer): Hat einer einen iMac-Ordner, entfallen reine Server-Einträge; unter den übrigen gilt die Schnittmenge (Healthy Habits → nur iMac).
- Repo nicht in der Tabelle oder Tabelle nicht lesbar/fehlt: Plätze unverändert.

## Acceptance Criteria

- **AC-1:** `ortsplaetze("henemm-infra", PLAETZE, tabelle)` liefert iMac, MacBook Pro und MacBook Air gleich 0 und Server unverändert 2; ein Repo mit beiden Ordnern (gregor_zwanzig) behält alle Plätze.
- **AC-2:** `ortsplaetze("Meditationstimer", …)` mit den zwei Tabelleneinträgen (nur Server und nur iMac) ergibt nur iMac mit 5 Plätzen, alle anderen 0 (Schnittmenge).
- **AC-3:** Unbekanntes Repo, leere Tabelle oder fehlende Tabellendatei liefern die Plätze unverändert und werfen keinen Fehler.
- **AC-4:** `_runde` wendet die Regel auf die Plätze des Auftrags an (auch bei bereits gespeicherten Plätzen), sodass für henemm-infra kein Start auf dem iMac geplant wird.
- **AC-6:** Ein Issue mit Label `ort:imac` darf in `plan()` auch auf Rechnern starten, die der Repo-Standard sperrt (iMac); ohne Label bleibt der Standard. Pro Runde bekommt jeder Rechner höchstens einen Start, belegte Plätze zählen gemeinsam.
- **AC-5:** `core/commands/dirigent.md` beschreibt die Ortsregel und nennt die Quelle; Befehlstext und Generat `skills/` sind gleich.

## Test Plan

`tests/test_dirigent_ortsregel_888.py`: reine Funktion mit Tabellentext (AC-1 bis AC-3), `_runde` mit
Fixture-Auftrag (AC-4), `plan()` mit Label (AC-6), Befehlstext (AC-5). Zuerst rot, dann grün; Suite grün.

## Definition of Done

AC-1 bis AC-6, Suite und CI grün, Version veröffentlicht. Danach #891 als neue iMac-Sitzung starten und eigenen Bereich schließen.
