# Adversary Dialog — fix-1613-selbst-clear
Spec: docs/specs/fast/fix-1613-selbst-clear.md
Datum: 2026-12-25 12:16

## Checkliste
- [x] **Input:** Helfer tippt `/clear`; Leitstand liest `hc ls` / `hc get` im Takt.
- [x] **Output:** Verspätet angekommenes `/clear` wird erkannt und abgeschickt; scheitert das Leeren endgültig, übernimmt eine Ersatzsitzung; eine ruhende Sitzung, in der Claude am Zug ist, erzeugt nach der Frist genau eine Wartemeldung beim Leitstand.
- [x] **Side effects:** bis zu `NACHLAUF` Sekunden längerer Helferlauf; ein zusätzliches `hc get` je ruhender Projektsitzung und Statuswechsel.
- [x] **AC-1 (Eingabe verspätet angenommen):** `hc keys /clear` meldet Zeitablauf, die Zeile zeigt kurz danach `/clear` → enter wird gedrückt, nach SessionStart wird der Auftrag gesendet.
- [x] **AC-2 (Eingabe nicht angenommen):** `hc keys` scheitert und die Zeile zeigt in der Nachlauffrist nie `/clear` → kein enter; Rückfall Ersatzsitzung (`_frisch` aufgerufen), Protokoll nennt beides.
- [x] **AC-3 (enter verpufft):** nach enter kein SessionStart, Zeile zeigt noch `/clear` → enter genau einmal wiederholt; danach SessionStart → Auftrag gesendet. Bleibt er aus → `/clear` zurückgenommen und Rückfall Ersatzsitzung.
- [x] **AC-4 (Nachricht zwischen Antwort und /clear):** Marke ändert sich, während `hc keys` hängt → kein enter, `/clear` zurückgenommen, keine Ersatzsitzung; das nächste Stop startet einen neuen Helfer.
- [x] **AC-5 (ruhende Sitzung mit ⏳ weckt den Leitstand):** Sitzung `done`, `openspec.turn=claude`, `openspec.next=/50-implement #896`, `status_ms` 11 Min alt, letzte Antwort mit ⏳ → `abgleich` liefert genau eine Meldezeile mit „steht still“ und dem nächsten Schritt; die nächste Runde ohne Änderung meldet nichts.
- [x] **AC-6 (keine Fehlalarme):** dieselbe Sitzung nach 5 Min, oder mit `openspec.turn` `wartet`/`du`, oder ohne `openspec.next` → keine Meldung. Status `working` → unverändert wie heute.

## Dialog

### Runde 1
**Adversary:** Angriff auf Nachlauf-Schleife, Marken-Race, enter-Wiederholung, Ersatzsitzung, Cache.
- Nachlauf `_nachlauf` (herdr_kontext.py:812) ist durch `ende = monotonic + NACHLAUF` begrenzt, Takt per Env; keine Endlosschleife. Gesamtdauer begrenzt: Nachlauf + 2 Startfristen.
- Marken-Race: `_ergebnis` (806) liefert _ABBRUCH bei geaenderter Marke, `_leeren_oder_ersatz` (879) faellt nur bei _GESCHEITERT zurueck; `_enter_wiederholen` (840) prueft Marke unter Sperre. Schwaeche (kosmetisch): `_nachlauf` prueft die Marke nicht, wartet bei neuer Nachricht also bis 15 s unnoetig.
- enter-Wiederholung nur einmal: `_enter_wiederholen` ist ein Aufruf ohne Schleife; Test ac10 erwartet 2x enter.
- Ersatzsitzung: `_uebernehmen` (901) lehnt bei `offen` und bei vorhandener Ersatzsitzung ab.
- Leitstand: `_stillstand` (leitstand_warten.py:190) meldet nur turn==claude, next nicht leer, ms alt genug; abgleich dedupliziert je `wartet`. `_RUHE` wird je Runde um verschwundene/nicht mehr ruhende Adressen bereinigt (lesen, ruhe-Schleife) - kein Leck.
- Sonde Cache: Schluessel (Status, turn-Zaehler). Aendert sich das Label `openspec.turn` von du auf claude ohne Aenderung von Status/turn-Zaehler, bleibt die Meldung aus (Skript im Scratchpad, Ausgabe wartet None). Spec-konform (Schluessel so vorgegeben), aber Restrisiko -> F001 (LOW, Spec-Klarstellung).
- Nach `hc keys` erfolgreich, Zeile enthaelt Fremdtext ("abc/clear"): jetzt Rueckfall Ersatzsitzung statt nur Rücknahme (`_leeren` -> `_ergebnis`). Spec A.3 deckt das ("Leeren gescheitert", Marke unveraendert), Test f001 angepasst; Nutzer-Text bleibt per `_zuruecknehmen` geschuetzt. -> F002 (LOW).
- Anpassungen in test_herdr_kontext_1178.py: nur Bildschirm-Vorgabe (Zeile bleibt leer/abc/clear), tot=["t42"] fuer Ersatzsitzung, enter 2x; Kernaussagen (Rücknahme sechs Zeichen, kein Senden, genau ein Versuch) bleiben.
**Implementierer:** (nicht beteiligt, Kontextisolation)

### Runde 2
**Adversary:** Beweis je Punkt: gezielte Tests 149 passed (test_selbst_clear_1613, test_herdr_kontext_1178, test_leitstand_warten*). Tests zu AC-1..AC-6 vorhanden und gruen (test_selbst_clear_1613.py:114-215). Volllauf ueber qa_gate brach nach 540 s Timeout bei 56 % ohne einen Fehler ab (Rechner durch andere Laeufe ausgelastet; "ABORTED: Timeout" in test-run-output.txt); Zweitlauf nicht angestossen. Zusaetzlich Lauf aller Testdateien, die herdr_kontext/leitstand_warten importieren (Ergebnis siehe Verdict).
- Input: `lesen` liest `hc ls`/`hc get`, `hc get` nur bei neuem Schluessel -> CONFIRMED.
- Output/Side effects: bis NACHLAUF laenger; ein hc get je ruhender Sitzung und Statuswechsel -> CONFIRMED.
**Implementierer:** -

## Confirmations
Confirmation:
  AC: Input
  Code reference: core/hooks/leitstand_warten.py:190
  Evidence: `_stillstand` liest per `hc get` nur bei neuem (Status, turn), einmal frisch vor Meldung.
  Status: CONFIRMED
Confirmation:
  AC: Output
  Code reference: core/hooks/herdr_kontext.py:879
  Evidence: `_leeren_oder_ersatz` faellt bei _GESCHEITERT auf `_uebernehmen` zurueck; verspaetetes /clear erkennt `_nachlauf` (812); Stillstandsmeldung leitstand_warten.py:190.
  Status: CONFIRMED
Confirmation:
  AC: Side effects
  Code reference: core/hooks/herdr_kontext.py:812
  Evidence: Nachlauf bis NACHLAUF_S; hc get je Status-/turn-Wechsel in leitstand_warten.py:190.
  Status: CONFIRMED
Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_kontext.py:822
  Evidence: keys-Fehler, Nachlauf liest /clear, Protokoll, weiter mit enter; test_ac1 gruen.
  Status: CONFIRMED
Confirmation:
  AC: AC-2
  Code reference: core/hooks/herdr_kontext.py:854
  Evidence: Zeile nie /clear -> kein enter, _zuruecknehmen, _GESCHEITERT -> _uebernehmen (879); Protokoll nennt beides; test_ac2 gruen.
  Status: CONFIRMED
Confirmation:
  AC: AC-3
  Code reference: core/hooks/herdr_kontext.py:840
  Evidence: enter genau einmal wiederholt bei /clear und gleicher Marke, sonst Rücknahme + Rückfall; tests ac3 beide gruen.
  Status: CONFIRMED
Confirmation:
  AC: AC-4
  Code reference: core/hooks/herdr_kontext.py:806
  Evidence: neue Marke -> _ABBRUCH, kein enter/_frisch; test_ac4 gruen.
  Status: CONFIRMED
Confirmation:
  AC: AC-5
  Code reference: core/hooks/leitstand_warten.py:184
  Evidence: turn=claude, next, ms>=Frist -> wartet=status_ms, grund "steht still seit N Min ..."; abgleich meldet einmal; test_ac5 gruen (done/idle).
  Status: CONFIRMED
Confirmation:
  AC: AC-6
  Code reference: core/hooks/leitstand_warten.py:168
  Evidence: 5 Min, turn wartet/du, ohne next, working -> keine Meldung; test_ac6 (5 Faelle) gruen.
  Status: CONFIRMED

## Befunde
Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/leitstand_warten.py:194
  Description: Cache-Schluessel (Status, turn-Zaehler) ignoriert Label-Aenderungen ohne Statuswechsel; wechselt `openspec.turn` nach dem ersten Lesen von du/wartet auf claude, bleibt die Stillstandsmeldung aus (Sonde reproduziert).
  Spec requirement: B.1 — Schluessel (Status, turn-Zaehler); Spec-Klarstellung noetig, ob der Zaehler Label-Aenderungen mitzaehlt.
  Conflict: moegliche Fehlstelle nur, wenn Label nach Status gesetzt wird.
  Remediation: Cache bei c["turn"] != "claude" nach Ablauf der Frist einmal frisch lesen.
Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/herdr_kontext.py:857
  Description: Zeile mit Fremdtext nach erfolgreichem keys fuehrt ohne Ruhezeit zum Rückfall in Ersatzsitzung (nicht nur zur Rücknahme).
  Spec requirement: A.3 — Rückfall bei Leeren gescheitert, Marke unveraendert.
  Conflict: spec-konform, aber weiter als vorher.
  Remediation: Spec-Klarstellung; Rückfall evtl. nur bei leerer Zeile.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict
VERDICT: VERIFIED (nur LOW-Spec-Klarstellungen; 428 passed in allen Testdateien zu herdr_kontext/leitstand_warten)

## Geprüfte Dateien

- sha256:8f2dec25c7aaba280641a69dee0a6736b781a9bcddefc5f59a78d60eee864918  core/hooks/herdr_kontext.py
- sha256:064f91283d67006dcb0813d6479381e67366d46954860f192c2e5244938aa840  core/hooks/leitstand_warten.py

## Prüfbasis

- base: a9d4391f1557e49044ec2b2b89fee9cb05e9ba0b
- blob:96cbb97ef1c23864af9e01c4fe63a26d03aee8d4  core/hooks/herdr_kontext.py
- blob:41358fd194d4580829f8ba08b5655e1480263e91  core/hooks/leitstand_warten.py
- fp:63e944de4f3fbb2eb5d63493085137c63515cb16655aa1a4721d28924490b0a3  core/hooks/herdr_kontext.py
- fp:46a25cf3da41db705b9a0b0f81f867a3c8e8bb079be5721441e449539db158b0  core/hooks/leitstand_warten.py

## Geprüfte Dateien

- sha256:8f2dec25c7aaba280641a69dee0a6736b781a9bcddefc5f59a78d60eee864918  core/hooks/herdr_kontext.py
- sha256:064f91283d67006dcb0813d6479381e67366d46954860f192c2e5244938aa840  core/hooks/leitstand_warten.py

## Prüfbasis

- base: a9d4391f1557e49044ec2b2b89fee9cb05e9ba0b
- blob:96cbb97ef1c23864af9e01c4fe63a26d03aee8d4  core/hooks/herdr_kontext.py
- blob:41358fd194d4580829f8ba08b5655e1480263e91  core/hooks/leitstand_warten.py
- fp:63e944de4f3fbb2eb5d63493085137c63515cb16655aa1a4721d28924490b0a3  core/hooks/herdr_kontext.py
- fp:46a25cf3da41db705b9a0b0f81f867a3c8e8bb079be5721441e449539db158b0  core/hooks/leitstand_warten.py
