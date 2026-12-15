# Adversary Dialog — dirigent-doppelstart
Spec: docs/specs/fast/dirigent-doppelstart-938.md
Datum: 2026-12-15 19:32

## Checkliste
- [x] **AC-1:** Sitzung ohne Token, Pfad `issue-<N>` -> besetzt, kein `starten`; ohne Sitzung startet N weiter.
- [x] **AC-2:** `#<N>`-Titel ersatzweise; Token geht vor; andere Repos zählen nicht.
- [x] **AC-3:** Dritter Start gesperrt (`gesperrt`), Störung `wiederholung`.
- [x] **AC-4:** Vorgänger extern/`repo#N`/`owner/repo#N` offen blockiert, geschlossen nicht; gh-Fehler blockiert nicht.
- [x] **AC-5:** Bestehende Dirigent-Tests grün.

## Dialog

### Runde 1
**Adversary:** Testlauf `uv run --python 3.12 --with pytest python -m pytest tests/test_dirigent*.py tests/test_dirigent_doppelstart_938.py`: 246 passed, 6 skipped, 0 failed (Systempython hat kein pytest). Direkte Proben von `_ersatz_nummer`: `.../issue-91` -> 91, `/a/issue-919` -> 919 (keine Präfix-Verwechslung, Regex ist am Ende verankert), `issue-919/` -> 919, `xissue-5` -> None, `issue-0` -> None, `issue-5-x` -> None, Titel `#42 foo` -> 42, `  #7` -> 7, Pfad `issue-3` + Titel `#9` -> 3 (Pfad geht vor). Regex `_VORGAENGER_RE`: `#5`, `o/r#5`, `r#5`, `owner/re.po-x#12` korrekt; `wartet auf Phase #3` ergibt nichts. gh-Fehler (returncode != 0, kaputtes JSON, Timeout) -> `_extern_offen` False -> blockiert nicht.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/lage_uebersicht.py:45
  Description: `_PFAD_ISSUE_RE` verlangt, dass das cwd auf `issue-<N>` ENDET. Steht der Agent in einem Unterordner des Worktrees (`.../issue-919/core`), wird er nicht erkannt (Probe -> None) und das Issue gälte nach 5 min wieder als unbesetzt.
  Spec requirement: AC-1 — "Pfad ... endet auf `issue-<N>`" (wörtlich erfüllt)
  Conflict: Die Spec-Formulierung ist erfüllt; die Lücke liegt in der Spec selbst. Die Zweitsperre AC-3 fängt den Fall ab.
  Remediation: Optional `(?:^|/)issue-(\d+)(?:/|$)`.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_wiederholung.py:104
  Description: Die Protokollzeile `gesperrt` wird von `schluessel()` (ignoriert `ergebnis`) mitgezählt; `zaehlen` setzt `zuletzt` neu. Schlägt `plan` das Issue jeden Lauf wieder vor, verfällt die Sperre nie (rollierend), bis `plan` 60 min lang nicht mehr `starten` vorschlägt. Die Störung bleibt bestehen, ein manuelles Zurücksetzen gibt es nur über Löschen von `wiederholungen.json`.
  Spec requirement: AC-3 — "höchstens einen weiteren Start innerhalb der Zählfrist"
  Conflict: Kein Verstoß (Fail-safe plus Störung für den Menschen), aber das Docstring-Versprechen "bis die Zählung verfällt" ist faktisch "solange geplant wird".
  Remediation: Im Betriebshinweis festhalten oder `gesperrt` nicht zählen.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/dirigent_wiederholung.py:43
  Description: Schlüssel `starten|<issue>` enthält kein Repo; bei Epics mit Sub-Issues aus mehreren Repos und gleicher Nummer teilen sie Zählung und Sperre. `plan` und `belegt` sind aber schon vorher nur nach Nummer geschlüsselt (Aktion `starten` trägt kein Repo, dirigent.py:225), also keine neue Klasse von Fehler.
  Spec requirement: AC-3
  Conflict: Theoretische Falschsperre, vorbestehende Modellgrenze.
  Remediation: Keine in diesem Ticket.

**Implementierer:** (nicht beteiligt, Kontextisolation)

### Runde 2
**Adversary:** Bewertung der Änderung an `test_ac14_drittes_starten_unter_60_min_stoerung` (tests/test_dirigent_wiederholung_916.py:133-141): Drittes und viertes Starten bleiben bei 2 Umsetzungen, Störung `wiederholung` entsteht weiterhin genau einmal. Das ist die direkte Folge von AC-3 (dritter Versuch nicht ausgeführt) und kollidiert nicht mit dem #916-Kern (Zählung, Schwelle 3, Störung); die Anpassung ist konsistent und minimal. Nicht-`starten`-Aktionen (Schwelle 10, "Aktion nicht unterdrückt") bleiben ungeändert (dirigent_dienst.py:329 sperrt nur `art == "starten"`). Grenzfall Zählung: Start 1 -> anzahl 1 (frei), Start 2 -> anzahl 2 (frei, `>= SCHWELLE_STARTEN-1` greift erst danach), Start 3 -> gesperrt; ein Lesefehler der Ablage sperrt nicht (dirigent_dienst.py:344-350), Dienst bleibt lauffähig. `gesperrt` liefert `(True, False)`: kein Startvermerk, keine Dienststörung. `_ohne_fragesitzungen` filtert `besetzt` nach Pane (dirigent_dienst.py:491), `ist_sammeln` reicht es durch (dirigent_dienst.py:159-165), `plan` nutzt es (dirigent.py:215). Fremdes Repo: `collect_sessions` filtert `s.get("repo") == repo` (lage_uebersicht.py:254). Kein weiterer Bruch gefunden.
**Implementierer:** (nicht beteiligt)

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent.py:215
  Evidence: `belegt` enthält die `issue`-Nummern aus `ist["besetzt"]`; `_ist` (dirigent.py:336) legt tokenlose Sitzungen dort ab; Tests test_ac1_* grün; ohne Sitzung startet N weiter (test_ac1_ohne_lebende_sitzung_startet_weiter).
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/lage_uebersicht.py:171
  Evidence: `_ersatz_nummer` Pfad zuerst, dann Titel `#<N>`; Token-Sitzungen laufen über `_issue_of` unverändert (test_ac2_token_geht_vor_pfad); Repo-Filter in collect_sessions (lage_uebersicht.py:254).
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_dienst.py:329
  Evidence: `_start_gesperrt` -> `dirigent_wiederholung.start_gesperrt` (dirigent_wiederholung.py:104) sperrt ab anzahl >= 2 innerhalb 60 min; Protokoll `gesperrt` wird gezählt, Störung entsteht (test_ac3_dritter_start_gesperrt_mit_stoerung, test_ac14 angepasst).
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent.py:283
  Evidence: `_extern_offen` fragt `gh api repos/<ref>/issues/<n>` bzw. `{owner}/{repo}`; `vorgaenger_extern_offen` wird in `_bereit` (dirigent.py:171) ausgewertet; Fehler -> False; Tests test_ac4_* (7 Fälle inkl. gh-Fehler) grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/dirigent_wiederholung.py:104
  Evidence: 246 passed, 6 skipped, 0 failed über tests/test_dirigent*.py; bestehende Tests unverändert bis auf den begründeten #916-Test.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**
Offene Punkte: 0 / 5
Tests: 246 passed, 0 failed, 6 übersprungen (gezielter Lauf; Gesamtlauf nicht ausgeführt, qa_gate.test_command leer)
Findings: F001-F003 LOW, nicht blockierend.

## Geprüfte Dateien

- sha256:3b8afeee9cc6fbd2da5d69ed70411c64dce3c35c4cc29ecd11ed4524b3ae5968  core/hooks/dirigent.py
- sha256:3da918ecb0f2e0db03379a0f06ad75d329ab98659c2329e0a6859079dd4164a6  core/hooks/dirigent_dienst.py
- sha256:c91ac4a69aee8a7b9812581c36ebca4fc6cc97dc10d842fe8b171e3b20587a1f  core/hooks/dirigent_wiederholung.py
- sha256:51d00322b64a9a737ffd8d2d8a763fe7a32a33c36fc4e9a7dba8359b93ddd9e6  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 95dbff0fb9389bac9865abff0fc1e35cc6e3157e
- blob:9e2ee80927fd4f6facd0377ec8bafa308697f3b4  core/hooks/dirigent.py
- blob:b59cfc33718fcd2457faed05092e73ff1c45d0dc  core/hooks/dirigent_dienst.py
- blob:e008447b5ebd2f364570c7cc1c17591fd48d3931  core/hooks/dirigent_wiederholung.py
- blob:2a8bd57f36560af9b5cdc2a11cd46f8ba25a1d7f  core/hooks/lage_uebersicht.py
- fp:0ac210d473d2fefa7fd7947f90dc4745bcce4c7194b04caa153632a8a45f01bd  core/hooks/dirigent.py
- fp:47c1ac2730dd54784bc58f313344d1543b9bdeec201beb4fb85638a53f793ade  core/hooks/dirigent_dienst.py
- fp:408f7ad84e7a613e6e025bb2407039250ae1e378a76b9c5358f7534dd18a1e21  core/hooks/dirigent_wiederholung.py
- fp:db4268e8f40e872f279b35a9e7e5c04880efadc0cfc344608a38b4280b7ea064  core/hooks/lage_uebersicht.py

## Geprüfte Dateien

- sha256:3b8afeee9cc6fbd2da5d69ed70411c64dce3c35c4cc29ecd11ed4524b3ae5968  core/hooks/dirigent.py
- sha256:3da918ecb0f2e0db03379a0f06ad75d329ab98659c2329e0a6859079dd4164a6  core/hooks/dirigent_dienst.py
- sha256:c91ac4a69aee8a7b9812581c36ebca4fc6cc97dc10d842fe8b171e3b20587a1f  core/hooks/dirigent_wiederholung.py
- sha256:51d00322b64a9a737ffd8d2d8a763fe7a32a33c36fc4e9a7dba8359b93ddd9e6  core/hooks/lage_uebersicht.py

## Prüfbasis

- base: 95dbff0fb9389bac9865abff0fc1e35cc6e3157e
- blob:9e2ee80927fd4f6facd0377ec8bafa308697f3b4  core/hooks/dirigent.py
- blob:b59cfc33718fcd2457faed05092e73ff1c45d0dc  core/hooks/dirigent_dienst.py
- blob:e008447b5ebd2f364570c7cc1c17591fd48d3931  core/hooks/dirigent_wiederholung.py
- blob:2a8bd57f36560af9b5cdc2a11cd46f8ba25a1d7f  core/hooks/lage_uebersicht.py
- fp:0ac210d473d2fefa7fd7947f90dc4745bcce4c7194b04caa153632a8a45f01bd  core/hooks/dirigent.py
- fp:47c1ac2730dd54784bc58f313344d1543b9bdeec201beb4fb85638a53f793ade  core/hooks/dirigent_dienst.py
- fp:408f7ad84e7a613e6e025bb2407039250ae1e378a76b9c5358f7534dd18a1e21  core/hooks/dirigent_wiederholung.py
- fp:db4268e8f40e872f279b35a9e7e5c04880efadc0cfc344608a38b4280b7ea064  core/hooks/lage_uebersicht.py
