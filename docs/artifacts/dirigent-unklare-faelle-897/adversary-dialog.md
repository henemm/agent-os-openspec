# Adversary Dialog — dirigent-unklare-faelle-897
Spec: docs/specs/fast/dirigent-unklare-faelle-897.md
Datum: 2026-12-14

## Checkliste
- [x] **AC-1:** Fragesitzung genau einmal bei neuer Stoerung, Auftrag nennt Issue, Beleg, Entscheidung; Start protokolliert. PROVEN
- [x] **AC-2:** Keine zweite Fragesitzung bei anhaltender Stoerung (stoerungen.json). PROVEN
- [x] **AC-3:** Eintrag faellt bei gutem Zustand weg, Wiederkehr fragt erneut. PROVEN (Randfall F001)
- [x] **AC-4:** Start-Fehler im Protokoll, nicht gemeldet, Wiederholung, Exit 1. PROVEN
- [x] **AC-5:** klare Arten loesen keine Fragesitzung aus. PROVEN
- [x] **AC-6:** wartet.json (auch leer) und OPENSPEC_DIRIGENT_WARTET. PROVEN
- [x] **AC-7:** melden_rechner unveraendert, keine Fragesitzung. PROVEN

## Dialog

### Runde 1
**Adversary:** Testlauf: `uv run --with pytest python -m pytest tests/ -k dirigent` = 92 passed, 6 skipped (die 6 Skips sind bestehende Tests, nicht aus #897; test_dirigent_stoerung_897.py: 12 Tests gruen). Ausgabe: docs/artifacts/dirigent-unklare-faelle-897/test-run-output.txt. (qa_gate --run nicht moeglich: kein qa_gate.test_command konfiguriert.) Eigene Probelaeufe (Scratchpad test_probe.py, mit Mock von ist_sammeln je Auftrag gefiltert):
- Mehrere Auftraege: 2 Fragen, Lauf 2 keine neue; Auftrag A gut -> nur A-Eintrag geloescht, B bleibt (Praefix `schluessel|`, dirigent_stoerung.py:117-120). Kein Loeschen fremder Eintraege.
- Kaputte stoerungen.json (`{{{`, `[1,2]`, `null`): `_lesen`/`_ablage` (dirigent_stoerung.py:108-110) faellt auf {} zurueck, Frage startet, Exit 0.
- Start-Fehler (Attrappe): Exit 1, Zeile `fragesitzung ... fehler: herdr kaputt`, Eintrag nicht in Ablage, Lauf 2 fragt erneut (dirigent_stoerung.py:97-105,122-128); wartet.json wird trotzdem geschrieben (dienst.py:347-349, 372).
- Shell-Quoting: herdr_bridge nutzt shlex.quote(prompt); Auftrag einzeilig (dirigent_stoerung.py:79). Geheimnisse: Auftrag enthaelt nur Aktion-JSON, Protokollzeilen (Art: Ergebnis), keine Umgebung; Test test_auftrag_ohne_umgebungswerte.
- Ablage nicht schreibbar (OSError): Lauf bricht nicht ab, aber Exit 1 und jede Runde neue Fragesitzung (F002).
- Soll/Ist-Ausfall zwischen zwei Laeufen: Haenger-Eintrag wird geloescht (Ablage nur mit `[fehler]` gefiltert), nach Erholung dritte Frage zum selben Haenger (F001).
**Implementierer:** (keine Antwort, Code unveraendert)

### Runde 2
**Adversary:** Beweis je AC: AC-1 test_ac1_ac2_ac3_einmal_je_stoerung..., test_ac1_auftrag_nennt_issue_beleg_und_entscheidung, test_ac1_fehler_soll_ist_...; AC-2/3 derselbe Test plus mein Mehrauftrags-Probelauf; AC-4 test_ac4_start_fehler_protokolliert_und_wiederholt und test_ac4_ausnahme_...; AC-5/7 test_ac5_ac7_klare_arten_ohne_fragesitzung (melden_rechner startet nur Rechnerwahl-Fallback test_frage_auf_eigenem_rechner_wenn_imac_ausgefallen; kein Telegram-Code im Modul); AC-6 test_ac6_wartet_json_mit_und_ohne_wartende, test_ac6_seitenleiste_bekommt_pfad_in_umgebung. Env wird nur gesetzt, wenn _seitenleiste laeuft (nur bei geaendert), konform mit Spec. `plan()` unveraendert (git diff leer fuer dirigent.py). Fehler der Stoerungsbehandlung: behandeln() faengt alles (dirigent_stoerung.py:131), starten/schliessen laufen vorher (dienst.py:344-346).
**Implementierer:** -

### Runde 3 (Nachpruefung der Behebung)
**Adversary:** Tests: `-k dirigent` = 94 passed, 6 skipped (bestehende Skips), test_dirigent_stoerung_897.py 14 passed.
- F001 behoben: Soll/Ist-Ausfall ruft `behandeln(..., bereinigen=False)` (core/hooks/dirigent_dienst.py:324-326), Filter in core/hooks/dirigent_stoerung.py:~142 behaelt dann alle Eintraege; keine neue Frage nach Erholung. wartet.json wird bei `ausfall` nicht ueberschrieben (dienst.py:349, 373).
- F002 behoben: `_ablage_schreiben` (stoerungen: dirigent_stoerung.py:~124) loggt Fehler, gibt False -> Exit 1, kein Abbruch.
- F003 behoben: Spec enthaelt `senden`.
- Regressionen: Normalpfad unveraendert (bereinigen=True filtert nur eigenen Praefix); `wartend` wird in Liste akkumuliert, Schreiben je Auftrag und am Ende nur ohne Ausfall.
- Restluecke bestaetigt, nicht schwerer: nach Ausfall eines spaeteren Auftrags enthaelt wartet.json nur Teil frueherer Auftraege; bei Ausfall des ersten Auftrags bleibt die Datei komplett alt. Bei dauerhaftem Ausfall bleibt der alte Stand stehen (Anzeige veraltet, kein Datenverlust, keine Fragesitzungen). Seitenleiste ist reine Anzeige; akzeptiert.
**Implementierer:** -

### Runde 4 (frische Pruefung, VERDICT: VERIFIED)
**Adversary:** `-k dirigent` = 94 passed, 6 skipped; test_dirigent_stoerung_897.py 14 passed. Probelauf mit Attrappe: F001 behoben (Code reference: core/hooks/dirigent_stoerung.py:133), F002 behoben (core/hooks/dirigent_stoerung.py:144). AC-1 core/hooks/dirigent_stoerung.py:69; AC-2 :137; AC-3 :133-134; AC-4 core/hooks/dirigent_dienst.py:349; AC-5/7 core/hooks/dirigent_dienst.py:290; AC-6 core/hooks/dirigent_dienst.py:373. Restbefunde nur LOW (Eintraege entfernter Auftraege bleiben; nicht schreibbare Ablage fragt erneut).
**Implementierer:** -

## Befunde
Finding:
  ID: F001
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/dirigent_dienst.py:335
  Description: Faellt Soll/Ist aus (z. B. gh kurz weg), ruft der Dienst `behandeln(auftrag, [fehler], ...)` auf; dirigent_stoerung.py:119-120 loescht dann alle anderen Eintraege dieses Auftrags (z. B. anhaltender `melden_haenger`). wartet.json wird dabei ebenfalls geleert (dienst.py:333-335 kehrt vor dem Sammeln zurueck, run schreibt nur den Rest).
  Spec requirement: AC-2/AC-3 — Eintrag nur loeschen, wenn im aktuellen Lauf "guter Zustand"; Soll/Ist unbekannt ist kein guter Zustand.
  Conflict: Probelauf: Haenger -> Frage 1; gh-Ausfall -> Frage 2 (fehler); Erholung -> Frage 3 zum selben, nie behobenen Haenger. Entprellung wird durch kurze Ausfaelle umgangen.
  Remediation: Im Fehlerpfad nur den eigenen fehler-Eintrag pflegen, fremde Eintraege des Auftrags unveraendert lassen (oder behandeln mit Parameter `nur_hinzufuegen`); wartet.json vom letzten Stand behalten.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_stoerung.py:129
  Description: `_schreiben("stoerungen.json")` wirft bei vollem/schreibgeschuetztem Ordner; `behandeln` liefert False (Zeile 131-132) obwohl die Fragesitzung gestartet wurde.
  Spec requirement: Was darf sich nicht aendern — Stoerungsbehandlung bricht Lauf nie ab.
  Conflict: Lauf bricht nicht ab (ok), aber jede Runde eine neue Frage und Exit 1. Selten, nur Hinweis.
  Remediation: Akzeptieren oder Schreibfehler getrennt protokollieren.

Finding:
  ID: F003
  Severity: LOW
  Category: spec_violation
  Code reference: core/hooks/dirigent_stoerung.py:18
  Description: KLARE_ARTEN enthaelt zusaetzlich `senden` (plan() liefert diese Art, dirigent.py), in der Spec nicht als klar genannt.
  Spec requirement: Begriffe — unbekannte Art ist unklar.
  Conflict: `senden` ist bekannt, daher vertretbar; Spec ungenau.
  Remediation: Spec um `senden` ergaenzen.

## Confirmations
Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_stoerung.py:69
  Evidence: auftrag_text nennt Issue, Beleg (Aktion-JSON, Protokollzeilen), Entscheidung; _fragen protokolliert (Z. 104).
  Status: CONFIRMED

Confirmation:
  AC: AC-2, AC-3, AC-4
  Code reference: core/hooks/dirigent_stoerung.py:113
  Evidence: Ablage je Auftragspraefix gefiltert, nur erfolgreiche Starts eingetragen; Probelaeufe oben.
  Status: CONFIRMED

Confirmation:
  AC: AC-5, AC-6, AC-7
  Code reference: core/hooks/dirigent_dienst.py:347
  Evidence: wartend/wartet_schreiben je Auftrag und am Laufende (Z. 347-349, 372); Env OPENSPEC_DIRIGENT_WARTET Z. 311-312; _ausfuehren Z. 291 loggt melden_* nur.
  Status: CONFIRMED

## Herkunft der Vorbedingungen
kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED
F001-F003 behoben und per Code und Tests bestaetigt. Restluecke (wartet.json teilweise/veraltet nach Soll/Ist-Ausfall) akzeptiert, LOW. 94 passed, 0 failed, 6 skipped (bestehend).

## Geprüfte Dateien

- sha256:310eb166b8a24b6a594ee52fe4f4b8af12f49660ba275ebe741bd2fb1cb543c3  core/hooks/dirigent_dienst.py
- sha256:366a97fc94bd6ec1c9cb515ca60de423540b9ab408e162af7bca6ae85a978d47  core/hooks/dirigent_stoerung.py

## Prüfbasis

- base: cb82e4aec95e5b73ad131cfcac3457c165656bb8
- blob:79d85ec8c14cd54ef801eb3d6b3d2841419645da  core/hooks/dirigent_dienst.py
- blob:fb64a8387e1d83b1b5178631e0aa42fe49e3c875  core/hooks/dirigent_stoerung.py
- fp:f4727fbc990d5a4770579a073cc577132055ec10c6a31e9c445676100f6b55c0  core/hooks/dirigent_dienst.py
- fp:4ca2dbd6358040a4bc2eba519645d0c99eb63a9a94ffafb4149012a8d9627caf  core/hooks/dirigent_stoerung.py

## Geprüfte Dateien

- sha256:310eb166b8a24b6a594ee52fe4f4b8af12f49660ba275ebe741bd2fb1cb543c3  core/hooks/dirigent_dienst.py
- sha256:366a97fc94bd6ec1c9cb515ca60de423540b9ab408e162af7bca6ae85a978d47  core/hooks/dirigent_stoerung.py

## Prüfbasis

- base: cb82e4aec95e5b73ad131cfcac3457c165656bb8
- blob:79d85ec8c14cd54ef801eb3d6b3d2841419645da  core/hooks/dirigent_dienst.py
- blob:fb64a8387e1d83b1b5178631e0aa42fe49e3c875  core/hooks/dirigent_stoerung.py
- fp:f4727fbc990d5a4770579a073cc577132055ec10c6a31e9c445676100f6b55c0  core/hooks/dirigent_dienst.py
- fp:4ca2dbd6358040a4bc2eba519645d0c99eb63a9a94ffafb4149012a8d9627caf  core/hooks/dirigent_stoerung.py
