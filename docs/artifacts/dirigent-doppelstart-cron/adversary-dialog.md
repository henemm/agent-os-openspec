# Adversary Dialog — dirigent-doppelstart-cron
Spec: docs/specs/fast/dirigent-doppelstart-938-nachtrag.md
Datum: 2026-12-15 22:30

## Checkliste
- [x] **AC-1:** Eine lebende Sitzung ohne Token, ohne Nummer in Pfad und Titel, deren Bereich ein Label mit `#<N>` am Anfang trägt, macht Issue N im Plan „besetzt“ (kein `starten`).
- [x] **AC-2:** Fällt `workspace list` aus oder liefert Unlesbares, bleibt `agent list` nutzbar (Sitzungen ohne Label-Ersatz), der Rechner gilt nicht als nicht erreichbar; Sitzungen mit Token oder Pfad-Nummer verhalten sich unverändert.
- [x] **AC-3:** Ein Ketten-Glied, dessen Issue-Text `wartet auf <Ref>` auf ein offenes Issue nennt, startet nicht; ist es geschlossen oder nicht abfragbar, startet das Glied.
- [x] **AC-4:** Alle bisherigen Dirigent-Tests bleiben grün.

## Dialog

### Runde 1
**Adversary:** Suite gelaufen (tests/test_dirigent*.py, -n 4): 283 passed, 6 skipped, 0 failed. Diff gelesen, Randfaelle probiert (Skript im Scratchpad).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/lage_uebersicht.py:171
  Evidence: `_ersatz_nummer` prueft Pfad, dann Titel, dann Label (`_WF_ISSUE_RE` = `^\s*#(\d+)`, nur Anfang); Zuordnung ueber workspace_id in parse_agents (Zeile 209, labels.get). Tests test_n_ac1_* (Anfang/Nachrang, plan blockiert starten).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/lage_uebersicht.py:224
  Evidence: `_workspace_labels` faengt Exit!=0, Timeout, Unlesbares, falsche Form per `except Exception` -> {}; ein Aufruf je Rechner aus `_herdr_agents` (Zeile 220); agent list wird vorher gelesen und ist unabhaengig. Tests test_n_ac2_workspace_list_* und test_n_ac2_rechner_bleibt_erreichbar gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_dienst.py:258
  Evidence: `_vorgaenger_offen` nutzt `_VORGAENGER_RE` + `_extern_offen` (offen -> True, Fehler/Exit!=0/FileNotFoundError bei fehlendem gh -> False); in `_soll_von` (Zeile 252) nur fuer status open, geschlossenes Glied braucht keinen Check. `dirigent.py:171` blockiert bei vorgaenger_extern_offen. Tests test_n_ac3_kette_* gruen (offen, blocked by, geschlossen, gh-Fehler).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_dienst.py:132
  Evidence: issue_status erweitert nur um additiven Schluessel `text`; Vollauf 283 passed, 0 failed.
  Status: CONFIRMED

### Runde 2
**Adversary:** Gezielte Randfaelle.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/lage_uebersicht.py:209
  Description: `labels.get(a.get("workspace_id"))` wirft TypeError bei unhashbarer workspace_id (Liste/Dict; reproduziert), parse_agents faengt nur den JSON-Teil als ValueError. Vorher wurde workspace_id nicht als Schluessel benutzt. herdr liefert real Strings, daher praktisch nicht erreichbar.
  Spec requirement: AC-2 — unlesbare Zusatzdaten duerfen den Rechner nicht unerreichbar machen
  Conflict: Nur bei kaputter agent-list-Antwort; dann ohnehin Fehlerfall.
  Remediation: `wid if isinstance(wid, str) else None` vor dem get.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_dienst.py:252
  Description: Selbstverweis (`wartet auf #<eigene Nr>` im eigenen Text, offen) blockiert das Glied dauerhaft; ebenso Treffer "unblocked by #N" durch den Regex (dirigent.py:39, reproduziert). Gleiches Verhalten wie bisher beim Epic, spec-konform (Spec nennt keine Ausnahme).
  Spec requirement: AC-3 — wartet auf offenes Issue -> startet nicht
  Conflict: Kein Widerspruch, nur Haertefall.
  Remediation: Optional eigene Nummer ausfiltern.

**Implementierer:** Beide nicht spec-relevant; als Hinweis akzeptiert.
**Adversary:** Mehrfach-Refs: findall + any() -> ein offenes reicht (verifiziert: Regex liefert alle Refs). Fehlendes gh: shutil.which-Fallback "gh", FileNotFoundError wird in _extern_offen gefangen -> startet. Keine blockierenden Befunde.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

Neue Felder: `vorgaenger_extern_offen` (dirigent_dienst.py:253, Bedingung davor: Glied open und offener Verweis; Test: test_n_ac3_kette_vorgaenger_offen_startet_nicht), `issue_ersatz` aus Label (lage_uebersicht.py:210, Bedingung: Pfad und Titel ohne Nummer; Test: test_n_ac1_label_ersatz_blockiert_start_im_plan).

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:35a43cbc6650d308becc34627f69cd9916f2bf2dbcb3569e7418761106b056c7  core/hooks/dirigent_dienst.py
- sha256:e70a4c87eab06059461bf9fa10d6beb3f8435fa737c53dc08e006fd9c28b285b  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 00ba64e2361a63f755513f239f2f3fd72c4185be
- blob:672c72213540d2b731ca372af56d3f579781e9ed  core/hooks/dirigent_dienst.py
- blob:195baf1774d91c497df49812ea355cfefcc9ee3f  core/hooks/lage_uebersicht.py
- fp:310721b6dcfa69a3431e8cc1ad94406f4d99d0a06a1a4eb6cf9f4a23ce68ca10  core/hooks/dirigent_dienst.py
- fp:75e8355fd8f740b4099835fd863914e222426204501654b8bae510c4d538a51f  core/hooks/lage_uebersicht.py

## Geprüfte Dateien

- sha256:35a43cbc6650d308becc34627f69cd9916f2bf2dbcb3569e7418761106b056c7  core/hooks/dirigent_dienst.py
- sha256:e70a4c87eab06059461bf9fa10d6beb3f8435fa737c53dc08e006fd9c28b285b  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 00ba64e2361a63f755513f239f2f3fd72c4185be
- blob:672c72213540d2b731ca372af56d3f579781e9ed  core/hooks/dirigent_dienst.py
- blob:195baf1774d91c497df49812ea355cfefcc9ee3f  core/hooks/lage_uebersicht.py
- fp:310721b6dcfa69a3431e8cc1ad94406f4d99d0a06a1a4eb6cf9f4a23ce68ca10  core/hooks/dirigent_dienst.py
- fp:75e8355fd8f740b4099835fd863914e222426204501654b8bae510c4d538a51f  core/hooks/lage_uebersicht.py
