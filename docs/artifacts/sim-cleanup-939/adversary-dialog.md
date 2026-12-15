# Adversary Dialog — sim-cleanup-939
Spec: docs/specs/fast/sim-cleanup-939.md
Datum: 2026-12-15 18:51

## Checkliste
- [x] **AC-1:** Given ein Workflow mit Issue-Nummer N legte Simulator-Geräte mit eigenem Namen an (Name enthält Workflow-Name oder `issue<N>`/`feat<N>`) / When der Workflow auf phase8_complete wechselt / Then werden diese Geräte per `xcrun simctl delete` gelöscht, sofern sie nicht gebootet sind und ihr Name nicht auch zu einem anderen aktiven Workflow gehört (dann bleibt das Gerät stehen).
- [x] **AC-2:** Given Standardgeräte (Name gleich Gerätetyp-Name, z. B. "iPhone 17 Pro") und gebootete Geräte / When aufgeräumt wird / Then bleiben sie unangetastet, auch bei passendem Namen.
- [x] **AC-3:** Given ein Gerät mit eigenem Namen, das seit mehr als 3 Tagen nicht benutzt wurde (maßgeblich ist die letzte Nutzung `lastUsedAt` laut simctl; fehlt sie, wird nie gelöscht), nicht gebootet ist und zu keinem aktiven Workflow gehört / When aufgeräumt wird / Then wird es gelöscht; jüngere oder aktiven Workflows zugeordnete Geräte bleiben.
- [x] **AC-4:** Given kein `xcrun` (Linux, Cloud) oder ein Fehler im Aufräumen / When phase8_complete erreicht wird / Then wird der Abschluss nie blockiert (Meldung höchstens als Hinweis).

## Dialog

### Runde 1
**Adversary:** Namensabgrenzung, Status, Zeitparsing, Standardgeraete geprueft (pure Funktion select_deletions mit echten simctl-Daten dieses Rechners, nur lesend).

Finding:
  ID: F001
  Severity: HIGH
  Category: spec_violation
  Code reference: core/hooks/sim_cleanup.py:32
  Description: _is_standard vergleicht normalisierten Namen mit dem Rest der deviceTypeIdentifier. Fuer "iPad Pro 11-inch (M5)" lautet die Kennung "iPad-Pro-11-inch-M5-12GB" (Speicher-Suffix), also ungleich; _is_standard liefert False (lokal verifiziert, ebenso "iPad Pro 13-inch (M5)").
  Spec requirement: AC-2 — Standardgeraete bleiben unangetastet.
  Conflict: Ein Standard-iPad-Pro mit lastUsedAt aelter als 3 Tage und Shutdown wird ueber sim_cleanup.py:66 (Altersast) geloescht; Reproduktion: select_deletions([ipad_pro_m5, lastUsedAt 2026-12-01], "issue-939", [], now=2026-12-15) -> ['A'].
  Remediation: Standard ueber Praefix-Vergleich erkennen (Kennung beginnt mit normalisiertem Namen oder umgekehrt) oder simctl list devicetypes (name) nutzen und Name gegen Typnamen vergleichen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/sim_cleanup.py:40
  Description: Teilstring-Test wf_name in device_name: Workflow "issue28" (ohne Bindestrich) loescht Geraet "issue285-x" sofort (Ergebnis ['B']); mit "issue-28" nicht. Greift nur bei bereits abgeschlossenem/inaktivem issue285.
  Spec requirement: AC-1 — Zuordnung ueber Workflow-Name oder issue<N>.
  Conflict: Uneindeutige Abgrenzung bei Namen ohne Trenner; Spec nennt Teilstring selbst, daher nur LOW.
  Remediation: Wortgrenze (?![0-9a-z]) nach dem Namen fordern.

Confirmation:
  AC: AC-1
  Code reference: core/hooks/sim_cleanup.py:43
  Evidence: issue<N>/feat<N> mit (?!\d) -> issue28 trifft nicht issue285; andere aktive Workflows (sim_cleanup.py:63, :71-82) schuetzen; Aufruf in core/hooks/workflow.py:4560 und :5558.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/sim_cleanup.py:47
  Evidence: lastUsedAt fehlend/ungueltig/mit Millisekunden -> None -> nie geloescht; UTC-Parsing konsistent mit now (UTC); cutoff Zeile 57/66.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:5832
  Evidence: _sim_cleanup_hint faengt alles; cleanup (sim_cleanup.py:94-108) wirft nie, ohne xcrun/mit OPENSPEC_SIM_CLEANUP=0 leer; Tests 23 passed.
  Status: CONFIRMED

### Runde 2
**Adversary:** Booted/Booting/ShuttingDown/Creating: state != "Shutdown" ueberspringt alle (verifiziert, sim_cleanup.py:61). Fixture OPENSPEC_SIM_CLEANUP=0 in conftest schuetzt Tests; keine echten Loeschungen ausgefuehrt. AC-2 gebootet: CONFIRMED (sim_cleanup.py:61); AC-2 Standard: DISPROVEN (F001).
**Implementierer:** (nicht beteiligt)

### Runde 3 (zweite Adversary-Sitzung, Re-Pruefung der Fixes)
**Adversary:** Echte Geraete aus `simctl list devices -j` (33 Stueck, nur lesend) mit lastUsedAt=2000-01-01 gegen select_deletions: alle Standardgeraete (iPhone 18/17/Air/e, iPad Pro/Air/mini/A16 inkl. `iPad-Pro-11-inch-M5-12GB`, Watch) -> nicht in Loeschliste; alle 5 Eigengeraete (feat229-frisch, feat229-nachtrag, feat286, issue287-de, issue287-en) -> in Loeschliste. Synthetik: feat939/issue939-ipad/feat9390 (Workflow ...-939) -> feat939, issue939-ipad geloescht, feat9390 nur ueber Alter (Ziffern-Abgrenzung greift). Praefix-Vergleich haelt nur zu viel (Name "i", leer, "iPhone 17 Pro" auf Typ ...Pro-Max bleiben) -> konservativ, nur LOW. Tests: 26 passed.

Confirmation:
  AC: AC-2
  Code reference: core/hooks/sim_cleanup.py:39
  Evidence: F001 behoben: _norm(tail).startswith(_norm(name)); alle 33 echten Standardgeraete erkannt, keines in der Loeschliste.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/sim_cleanup.py:44
  Evidence: F002 behoben: wf_name mit (?!\d); eigene Geraete (feat/issue) werden trotz Praefix-Check geloescht, da deren Name nicht Praefix der Kennung ist.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:5832
  Evidence: _sim_cleanup_hint faengt alles ab; Aufrufe workflow.py:4560 und :5558 unveraendert.
  Status: CONFIRMED

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/sim_cleanup.py:39
  Description: Praefix-Vergleich behaelt Geraete mit leerem oder sehr kurzem Namen (z. B. "i") auf beliebigem Typ dauerhaft.
  Spec requirement: AC-3 — verwaiste benannte Geraete nach 3 Tagen loeschen
  Conflict: Nur Unterloeschung (sicher), keine Fehl-Loeschung; praktisch irrelevant.
  Remediation: Optional Mindestlaenge/Wortgrenze beim Praefix.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED (Tests 26 passed, 0 failed; F001/F002 behoben; F003 LOW, akzeptiert)

## Geprüfte Dateien

- sha256:352aee2a5259269ae5871e0208a3b45d871e2ebe04138713889c2e4111b488ba  core/hooks/sim_cleanup.py
- sha256:15dc7d2d18b28a5ed15b18691d1f2cf63ef5bbce592a48337e281b1e44b84d07  core/hooks/workflow.py

## Prüfbasis

- base: 331c421ccd362f8dee26a933352d967550d956a3
- blob:1a8de35760b8eb2939b4ac6ee417934880c281b8  core/hooks/sim_cleanup.py
- blob:982952edd381a227f831312e07482a1fc47f9207  core/hooks/workflow.py
- fp:70700700610cb51380f06c6b44e51e89a7b8011ed97725705c46aaf75dd0e31e  core/hooks/sim_cleanup.py
- fp:c18eb2c33dbf6a40c488f0b5eb58365a6bd5a7c31a469029f8c5ddae69448480  core/hooks/workflow.py
