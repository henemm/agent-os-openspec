# Adversary Dialog — fix-1038-eskalation-nach-auslieferung
Spec: docs/specs/modules/eskalation-nach-auslieferung.md
Datum: 2026-12-16 20:18

## Checkliste
- [x] **Input:** Workflow-Stände mit `ship_status: done`; Auskünfte aus gh, git und Sitzungs-Locks.
- [x] **Output:** `endstate` nennt nach der Auslieferung keine PO-Entscheidung mehr; abgeschlossene
- [x] **Side effects:** Archivierung, Log `shipped-unverified`, Issue im Auftrag abgehakt,
- [x] **AC-1:** Given ein Workflow in phase7 mit zwei BROKEN (letztes Ergebnis BROKEN, davor ein VERIFIED) und `ship_status: done` / When `endstate` und die Planansicht laufen / Then nennen beide `/60-validate #N` mit dem Hinweis "ausgeliefert" und keine "PO-Entscheidung nach zweitem BROKEN".
- [x] **AC-2:** Given derselbe ausgelieferte Stand mit zwei BROKEN in phase6 oder phase6b / When `endstate` läuft / Then erscheint keine Eskalation, sondern die #1015-Zeile "ausgeliefert, nicht abgeschlossen".
- [x] **AC-3:** Given zwei BROKEN ohne Auslieferung oder mit `ship_status` `open`, `running`, `failed` oder `skipped` in phase6 / When `endstate` läuft / Then bleibt die Ausgabe wie vor dieser Änderung; ohne Auslieferung steht dort die Eskalation (#794 unverändert).
- [x] **AC-4:** Given ein ausgelieferter Stand mit zwei BROKEN, der in eine frühere Phase zurückgesetzt wird / When `endstate` läuft / Then erscheint die Eskalation wieder.
- [x] **AC-5:** Given ein nicht aktiver Workflow in phase7, `done`, alle Zeiten älter als 24 h, ohne Lock, Issue geschlossen und der in `ship_note` genannte PR gemergt / When `ship-sweep` läuft / Then liegt der Stand im Archiv, die Arbeitsdatei ist weg, `current_phase` bleibt `phase7_validate`, ein alter Wartevermerk ist geleert und das Log nennt `outcome: shipped-unverified`, auch wenn vorher ein `success`-Log desselben Tages existierte.
- [x] **AC-6:** Given derselbe Stand ohne PR-Nummer in `ship_note`, mit gemergtem PR zur Issue-Nummer und ohne `#N`-Commits außerhalb `origin/main` / When `ship-sweep` läuft / Then wird er ebenso abgeschlossen.
- [x] **AC-7:** Given sonst abschließbare Stände, bei denen `ship_at`, `last_updated` oder `waiting_at` jeweils jünger als 24 h, unlesbar oder gar keine Zeit vorhanden ist / When `ship-sweep` läuft / Then bleibt jeder unverändert.
- [x] **AC-8:** Given ein sonst abschließbarer Stand mit offenem Issue, fehlgeschlagener Issue-Abfrage oder ohne Issue-Nummer / When `ship-sweep` läuft / Then bleibt er unverändert.
- [x] **AC-9:** Given ein Stand mit PR-Nummer, deren PR offen, ungemergt geschlossen oder nicht abfragbar ist, obwohl ein anderer PR zum Issue gemergt ist / When `ship-sweep` läuft / Then bleibt er unverändert.
- [x] **AC-10:** Given ein Stand ohne PR-Nummer, bei dem kein gemergter PR existiert, die PR- oder Git-Abfrage scheitert oder ein `#N`-Commit außerhalb `origin/main` liegt / When `ship-sweep` läuft / Then bleibt er unverändert.
- [x] **AC-11:** Given ein sonst abschließbarer Stand, der der aktive Workflow ist, zu dessen Name oder Issue-Nummer ein lebender Sitzungs-Lock besteht oder neben dem eine unlesbare Lock-Datei liegt / When `ship-sweep` läuft / Then bleibt er unverändert; ein toter Lock verhindert den Abschluss dagegen nicht.
- [x] **AC-12:** Given Stände in einer anderen Phase als `phase7_validate` oder mit `ship_status` ungleich `done` / When `ship-sweep` läuft / Then schließt die neue Regel keinen davon ab.
- [x] **AC-13:** Given ein abschließbarer Stand / When `endstate` für diesen Workflow läuft / Then wird er nicht archiviert; erst `ship-sweep` schließt ihn ab, und ein zweiter Lauf ändert nichts mehr.

## Dialog

### Runde 1
**Adversary:** Spec gegen Diff gelesen, sechs Testdateien gezielt ausgeführt (138 bestanden), danach über die echte CLI in Wegwerf-Repos angegriffen (Wettlauf, Locks, Zeiger in anderen Worktrees, Zeitzonen, ship_note-Varianten). Ergebnis BROKEN.

Finding:
  ID: F001
  Severity: CRITICAL
  Category: spec_violation
  Code reference: core/hooks/workflow.py:6670
  Description: Lokale Bedingungen wurden nur vor den gh-/git-Abfragen geprüft; danach wurde die alte Kopie archiviert und die Arbeitsdatei gelöscht. Änderungen während der Abfragen (phase, ship-status running/failed, waiting) gingen verloren.
  Spec requirement: AC-12, AC-11, AC-7
  Conflict: Abschluss, obwohl die Bedingungen beim Abschluss nicht mehr galten.
  Remediation: Unter Sperre neu lesen und erneut prüfen.

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:6628
  Description: PR-Nummer in anderer Schreibweise (Raute, Nachtrag, klein, Leerzeichen davor) fiel auf die Ersatzprüfung zurück.
  Spec requirement: AC-9
  Conflict: Ein älterer gemergter PR konnte den offenen eigenen PR verdecken.
  Remediation: Unklare Schreibweise nicht raten.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:6578
  Description: Unlesbarer Lock-Ordner galt als "kein Lock".
  Spec requirement: AC-11
  Conflict: "unbekannt" führte zum Abschluss.
  Remediation: Ordner mit Fehlermeldung auflisten.

**Implementierer:** F001 bis F003 nachgebessert, neue Regressionstests in tests/test_ship_sweep_1038.py.

### Runde 2
**Adversary:** Alle Angriffe aus Runde 1 wiederholt und die neue Sperr- und Nachprüflogik angegriffen. Gezielte Tests: 148 bestanden, 0 fehlgeschlagen, 0 übersprungen. Eigene Proben: 38 Fälle, ausgewertet nach beobachtetem Verhalten.

- F001 behoben: ship-status running, ship-status failed, phase phase6_implement und waiting während der Netzabfrage lassen den Stand liegen (done=0). Bei zwei Ständen bleibt der geänderte zweite liegen (core/hooks/workflow.py:6650).
- Sperre: Hält ein anderer Schreiber sie 1 s und ändert den Stand, wartet der Sweep, liest neu und tut nichts. Ohne Änderung schliesst er ab. Sechs parallele Sweeps: genau ein done=1, ein Log, alle Exit 0. Ein Abschluss dauert rund 0,2 s, also kein Selbstblockieren der nicht reentranten Sperre.
- Grenze der Sperre: Hält jemand sie länger als 2 s, läuft der Sweep ohne Sperre weiter (bestehendes fail-open-Verhalten von _state_lock, #737). Ein Schreiber, der ohne Sperre liest und erst nach dem Abschluss schreibt, legt die Arbeitsdatei neu an; die neue Arbeit bleibt erhalten, die Archivkopie ist dann überholt. Kein Befund.
- F002 behoben für die vier gemeldeten Schreibweisen, auch "PR43" und "Pr  #  43". Rest siehe F004.
- F003 behoben: unlesbarer Ordner, Ordner als Datei, Lock-Eintrag als Ordner, Verweis und JSON-Liste lassen den Stand liegen.
- Zeitzonen (Los Angeles, Kiritimati, UTC, mit und ohne Zone): 23 h bleibt, 25 h wird geschlossen.
- Aktiv-Zeiger eines anderen Worktrees ohne lebenden Lock: Stand wird archiviert, der Zeiger dort bleibt stehen. Die Spec nennt nur den aktiven Workflow; Hinweis, kein Befund.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:6628
  Description: Schreibweisen "PR-43", "PR: 43", "PR Nr. 43", "Pull Request 43" und "#43" werden nicht als PR-Nummer erkannt und gehen in die Ersatzprüfung.
  Spec requirement: AC-9 (Form `PR <N>`)
  Conflict: Keiner mit dem Wortlaut der Spec; Restrisiko nur bei handgeschriebener Notiz. In der Ersatzprüfung schützen zusätzlich Commits mit der Issue-Nummer ausserhalb origin/main. scripts/ship.py schreibt das erkannte Format.
  Remediation: Optional, nicht blockierend.

**Implementierer:** keine Antwort erforderlich (F004 nicht blockierend).

## Bestätigungen

Confirmation:
  AC: Input
  Code reference: core/hooks/workflow.py:6615
  Evidence: Nur ship_status done; Auskünfte aus gh, git (6622 bis 6631) und Sitzungs-Locks (6578).
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/workflow.py:350
  Evidence: Keine Eskalation nach Auslieferung; Plan und Seitenleiste nutzen next_step.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/workflow.py:6641
  Evidence: Probe über die CLI: Archiv, Übergabe-Datei entfernt, Issue im Auftrag auf done; Log in Zeile 6640.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:350
  Evidence: test_1038_shipped_phase7_has_no_escalation prüft endstate und Plan.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:350
  Evidence: Test für phase6 und phase6b grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:350
  Evidence: Nur done ausgenommen; übrige Werte grün, test_adversary_eskalation_794 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:350
  Evidence: test_1038_phase_reset_restores_escalation grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:6640
  Evidence: Log shipped-unverified ersetzt success desselben Tages, Wartevermerk geleert, Phase bleibt.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:6630
  Evidence: test_closes_without_pr_number grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/workflow.py:6568
  Evidence: Jung, unlesbar, keine Zeit bleibt; Zeitzonenprobe 23 h und 25 h.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/workflow.py:6622
  Evidence: Offen, gh-Fehler, ohne Nummer unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/workflow.py:6627
  Evidence: OPEN, CLOSED, Fehler unverändert trotz anderem gemergtem PR.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/workflow.py:6631
  Evidence: Kein PR, Abfragefehler, Git-Fehler, offener Commit unverändert.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/workflow.py:6587
  Evidence: Name, Issue, Komma-Liste, unlesbar schützen; toter Lock nicht. Lock während der Abfrage wird durch 6652 erkannt.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/workflow.py:6652
  Evidence: Andere Phase oder anderer Status bleibt, auch wenn die Änderung während der Netzabfrage passiert (6649 bis 6652).
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/workflow.py:6694
  Evidence: Nur der Sweep wendet die Regel an; zweiter Lauf ändert nichts.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

Tests: 148 passed, 0 failed, 0 übersprungen (gezielter Lauf; die ganze Suite war vom Auftrag ausgenommen).
Checkliste: 16/16 Punkte belegt. F001 bis F003 behoben, F004 (LOW) offen und nicht blockierend.

## Geprüfte Dateien

- sha256:cc0a628af57e714f2879acdded3f6b2e3b7f16bf2e4d646b6edae541365b607c  core/hooks/workflow.py

## Prüfbasis

- base: 3461c9e35d991990bc176087ad314ed43569d2b9
- blob:2cb37fb23e7ce04dfc0610b5eacd6754d2352575  core/hooks/workflow.py
- fp:c8fe5b6975e0c72434bcdb9c3025484bcaa553ef95e8c85eaa2c130f7fcd45c5  core/hooks/workflow.py
