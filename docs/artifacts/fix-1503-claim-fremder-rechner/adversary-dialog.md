# Adversary Dialog — fix-1503-claim-fremder-rechner
Spec: docs/specs/fast/fix-1503-claim-fremder-rechner.md
Datum: 2026-12-23 10:06

## Checkliste
- [x] **AC-1:** Neues Hilfsmodul `core/hooks/claim_inhaber.py` (kein Hook, nur Standardbibliothek, wirft nie): `terminals()` liefert die Terminals aller erreichbaren Rechner (lokal `hc ls --json`, dazu je ssh-Alias aus `issue_claim.rechner`, Standard `mbp`, `mba`, `imac`, `henemm`, per `ssh <alias> ~/.local/bin/hc ls --json`, parallel, Zeitlimit) und die Namen der nicht erreichbaren Rechner. Ein Alias, den die ssh-Konfiguration dieses Rechners nicht kennt (`ssh -G` liefert den Alias selbst als `hostname`), wird übersprungen und zählt nicht als unerreichbar.
- [x] **AC-2:** `claim_inhaber.lage(eintrag, terminals, unerreichbar)` beurteilt einen fremden aktiven Eintrag: `lebt`, wenn ein Terminal mit der ID aus „Herdr-App <ID>“ auf irgendeinem Rechner läuft (Status nicht `ended`); `unklar`, wenn es nirgends läuft, aber ein Rechner nicht erreichbar war oder der lokale `hc ls` nicht lesbar ist; `tot`, wenn es auf allen Rechnern fehlt bzw. beendet ist. Einträge ohne „Herdr-App <ID>“ (Cloud, Terminal, altes herdr) sind nicht prüfbar und ergeben `ungeprueft`. Ist die ID die der eigenen Sitzung (`HC_TERMINAL_ID`), ergibt das `eigen`.
- [x] **AC-3:** `workflow.py start … --uebernehmen` (und `claim nachholen … --uebernehmen`) übernimmt einen fremden Eintrag nur bei `tot`, `eigen` oder `ungeprueft` mit Eintrag älter als 12 Stunden (letzte Aktualisierung). Bei `lebt`, `unklar` oder `ungeprueft` jünger als 12 Stunden (Meldung nennt dann das Alter) bleibt der fremde Eintrag aktiv, der eigene wird zurückgezogen, kein Workflow entsteht (Exit 1), und die Meldung sagt in Klartext, dass die Sitzung `<ID>` noch läuft bzw. welcher Rechner nicht erreichbar war und dass deshalb nicht übernommen wird; sie bietet `--uebernehmen` nicht erneut an.
- [x] **AC-4:** `workflow.py handoff` überspringt beim Wählen des nächsten Auftrags-Issues jedes Issue, das ein fremder aktiver Eintrag mit `lebt`, `unklar` oder `ungeprueft` hält, oder dessen Nummer ein anderes Terminal dieses Repos als Label `openspec.ticket` trägt. Übersprungene Nummern stehen in einer Zeile `BELEGT=<n>[,<m>…]` direkt nach `NEXT=`. Sind alle belegt, gilt `NEXT=none` und `HANDOFF=none`. Lesefehler bei `gh` lassen das Issue wählbar (der Start-Schutz greift dann weiterhin).
- [x] **AC-5:** `core/commands/00-intake.md` sagt, dass `--uebernehmen` eine laufende Sitzung auf jedem Rechner ablehnt; `skills/` neu generiert; Notizdatei `changes/1503-claim-fremder-rechner.md` liegt bei (Version und CHANGELOG setzt `release.yml`, #1326).

## Dialog

### Runde 1
**Adversary:** (Bericht des implementation-validator, wörtlich)
Tests: 36 passed, 0 failed, 0 übersprungen (test_claim_fremder_rechner_1503.py und test_issue_claim_461.py).

AC-1 PROVEN: `claim_inhaber.py:104-127` holt lokal `hc ls --json` und per ssh je Alias, parallel mit Zeitlimit. `_bekannt` (83-90) überspringt einen Alias, dessen `ssh -G`-hostname dem Alias selbst entspricht; `_fern` gibt dann None zurück (95-96). Ein ssh-Fehler liefert `(alias, None)` und kommt in `weg` (121-122).
Code reference: core/hooks/claim_inhaber.py:104

AC-2 PROVEN: `lage` (149-162) liefert `eigen`, `ungeprueft`, `lebt`, `unklar`, `tot`; `_laeuft` (137-146) behandelt `ended` als nicht laufend.
Code reference: core/hooks/claim_inhaber.py:149

AC-3 PROVEN: `sperre` (188-198) gibt frei nur bei tot, eigen oder ungeprüft mit mindestens 12 h Alter. `issue_claim._take_over` patcht nur freigegebene Einträge; gesperrte bleiben in `foreign`, `pick_winner` ergibt `conflict`. `_conflict_tail` ersetzt das Angebot „--uebernehmen“ durch „Keine Übernahme: …“. Der Kill-Switch gilt über `settings()["enabled"]`.
Code reference: core/hooks/issue_claim.py:295

AC-4 PROVEN: `_handoff_belegt` prüft Label `openspec.ticket` und fremde Einträge mit lebt/unklar/ungeprueft; gh-Lesefehler gibt False (wählbar); `cmd_handoff` druckt `BELEGT=` direkt nach `NEXT=`; alle belegt ergibt `NEXT=none` und `HANDOFF=none`.
Code reference: core/hooks/workflow.py:8473

AC-5 PROVEN: Der Satz in `core/commands/00-intake.md` und `skills/00-intake/SKILL.md` ist identisch, Generat synchron; `changes/1503-claim-fremder-rechner.md` liegt vor.

Funktionen über 50 Zeilen: keine neu.

F001 (MEDIUM, edge_case, nicht blockierend): Der eigene Rechner steht in `issue_claim.rechner` und wird per ssh über seinen eigenen Alias angefragt. Scheitert das, landet der Alias in `weg`, `lage` ergibt `unklar` statt `tot`; eine tote Sitzung ist dann nicht übernehmbar. Fail-safe, kein Datenverlust.
Code reference: core/hooks/claim_inhaber.py:104

F002 (LOW, nicht blockierend): Pro Alias laufen `ssh -G` und `ssh` nacheinander, jeweils mit 8 s Zeitlimit, im Schlimmsten Fall 16 s je Rechner.
Code reference: core/hooks/claim_inhaber.py:93

**Implementierer:** Kein Fix; beide Befunde sind nicht blockierend (Folge-Issue).

### Runde 2
Nicht nötig (VERIFIED in Runde 1).

## Herkunft der Vorbedingungen

Keine.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:760425c9793c68ec9d70b32f6f15100fa004cc17656b1ff4889f6aaa87989750  core/hooks/claim_inhaber.py
- sha256:5b628bd2df5ed73b59cbd41e11c6c6091bc242ea9c906592d3ce8f9d122f8ddb  core/hooks/issue_claim.py
- sha256:89ab733fa9f650ca575eea4407058e0032c0a06f39d72b21d3f8468fc9e20aaa  core/hooks/workflow.py

## Prüfbasis

- base: 911a3707eef35eeccad674889799c1be9d09f507
- blob:c7756c0442c01a35b55f0de4d79e0b4c5cb93635  core/hooks/claim_inhaber.py
- blob:ba4ba2d0351d5b8ee5324c3e8423ed86526034ba  core/hooks/issue_claim.py
- blob:6d33f7b8856f6f31c665de32caf6f6109a6a5e26  core/hooks/workflow.py
- fp:cd3fc8f97b78f83af492c1d6efd4f13fb16f58968d048d275ac66e84dc872cd7  core/hooks/claim_inhaber.py
- fp:f9b82be2439fef8e176f90413f0c2cd5ce9011030467d893bf8222924e9e6bcb  core/hooks/issue_claim.py
- fp:7dd11b64e51eaa799978f87a85ade5bd0788270a79e0e4337cd7cd6cf32d3b1d  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:760425c9793c68ec9d70b32f6f15100fa004cc17656b1ff4889f6aaa87989750  core/hooks/claim_inhaber.py
- sha256:5b628bd2df5ed73b59cbd41e11c6c6091bc242ea9c906592d3ce8f9d122f8ddb  core/hooks/issue_claim.py
- sha256:89ab733fa9f650ca575eea4407058e0032c0a06f39d72b21d3f8468fc9e20aaa  core/hooks/workflow.py

## Prüfbasis

- base: 911a3707eef35eeccad674889799c1be9d09f507
- blob:c7756c0442c01a35b55f0de4d79e0b4c5cb93635  core/hooks/claim_inhaber.py
- blob:ba4ba2d0351d5b8ee5324c3e8423ed86526034ba  core/hooks/issue_claim.py
- blob:6d33f7b8856f6f31c665de32caf6f6109a6a5e26  core/hooks/workflow.py
- fp:cd3fc8f97b78f83af492c1d6efd4f13fb16f58968d048d275ac66e84dc872cd7  core/hooks/claim_inhaber.py
- fp:f9b82be2439fef8e176f90413f0c2cd5ce9011030467d893bf8222924e9e6bcb  core/hooks/issue_claim.py
- fp:7dd11b64e51eaa799978f87a85ade5bd0788270a79e0e4337cd7cd6cf32d3b1d  core/hooks/workflow.py
