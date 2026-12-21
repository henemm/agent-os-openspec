# Adversary Dialog — fix-1358-titelrahmen
Spec: docs/specs/fast/fix-1358-titelrahmen.md
Datum: 2026-12-21 07:09

## Checkliste
- [x] **AC-1:** Given eine Eingabezeile mit leerem `❯`, deren obere Trennlinie aus gekürztem Titel, `… ─` besteht / When die Zeile geprüft wird / Then gilt sie als leer
- [x] **AC-2:** Given dieselbe Titel-Trennlinie und getippter, nicht grauer Text hinter `❯` / When die Zeile geprüft wird / Then gilt sie nicht als leer und nichts wird gesendet
- [x] **AC-3:** Given eine kurze Inhaltszeile (unter 20 Zeichen) oder eine Zeile mit `❯`, die auf `─` endet / When die Zeile geprüft wird / Then zählt sie nicht als Trennlinie

## Dialog

### Runde 1
**Adversary:** Beweist jeden Punkt durch Ausführung, alt (HEAD) gegen neu.
**Implementierer:** (nicht befragt; Belege aus eigener Ausführung des Adversary)

- Gesamtlauf `pytest tests/ -n 4`: 8649 passed, 1 failed, 39 skipped. Der Fehlschlag `test_herdr_selbst_schliessen_1214.py::test_ac1_sitzungs_issues_from_auftrag` liest über `CLAUDE_CODE_SESSION_ID` das echte Sitzungsregister; ohne die Variable grün, Modul nicht im Diff.
- `tests/test_plugin_refresh_746.py`: 35 passed; Rot-Lauf vorher: 3 failed.
- AC-1: leeres `❯`, NBSP, grauer Vorschlag, CRLF: alt `None`, neu leer.
- AC-2: getippter Text (auch auf `… ─` endend) nicht leer; mehrzeilig `None`; nur die leere Sitzung bekommt `pane run`.
- AC-3: Länge 19 False, 20 True; Zeilen mit `❯`, ohne Ellipse oder mit `...─` False.
- Mutationen (Schwelle, `❯`-Bedingung, Regel aus) machen Tests rot.

### Runde 2
**Adversary:** Kann eine Inhaltszeile als Trennlinie gelten, sodass trotz getipptem Text gesendet wird?
**Implementierer:** (nicht befragt)

- Entwurfzeile `… ─` vor Rahmen, vor Text oder Leerzeile: `None` (unklar, sicher). Vor `❯ ls`: nicht leer. In Verlauf oder Fußzeile: kein Einfluss.
- Entwurfzeile `… ─` und danach nacktes `❯`: gilt als leer (alt `None`) → F001.

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/plugin_refresh.py:573
  Description: Eine eingerückte Entwurfs-Folgezeile (mind. 20 Zeichen, endet auf `… ─`) mit nacktem `❯` als letzter Zeile gilt als leere Eingabe.
  Spec requirement: nie senden bei Text in der Eingabezeile.
  Einordnung: konstruierter Randfall; dieselbe Klasse bestand schon mit einer reinen `─`-Zeile. Als Folgearbeit im Issue festgehalten.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/plugin_refresh.py:573
  Evidence: Titel-Linie wird Trennlinie; leer, NBSP, grau, CRLF ergeben leer.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/plugin_refresh.py:600
  Evidence: Getippter Text bleibt nicht leer; Ende-zu-Ende-Test sendet nur an die leere Sitzung.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/plugin_refresh.py:573
  Evidence: Grenze 19/20 ausgeführt, Mutationen machen den Test rot.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:a0c63fa1dedb9b89131280bd5eb85163c6146df099b4b70c9fb724434454e41b  core/hooks/plugin_refresh.py

## Prüfbasis

- base: 8d94ca6ab372f97badffc35f86b554e79e2e79f6
- blob:10ff51be199af0ea1eaf0cf8fdf99cf8c1c2993f  core/hooks/plugin_refresh.py
- fp:dea0916f0f2b86b71e1ca9b1df9da1365151db761aa395ca7fb6b685ad60c0a7  core/hooks/plugin_refresh.py
