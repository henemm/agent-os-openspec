# Adversary Dialog — fix-1006-nachpruefung-neuer-hauptstand
Spec: docs/specs/fix-1006-nachpruefung-neuer-hauptstand.md
Datum: 2026-12-16 16:06

## Checkliste
- [x] **AC-1:** Given letztes Ergebnis VERIFIED und ein gestempelter Dialog, main hat eine geprüfte Datei an derselben Stelle geändert und der Konflikt ist gelöst / When der Prüf-Agent gestartet wird / Then lässt das Gate den Start ohne Override-Token durch (Exit 0).
- [x] **AC-2:** Given VERIFIED und eigene Nacharbeit nur an einer Datei, die main nicht geändert hat (mit und ohne vorgerückte Basis) / When der Prüf-Agent gestartet wird / Then bleibt er gesperrt (Exit 2).
- [x] **AC-3:** Given VERIFIED und ein Aufsetzen, nach dem der Nachweis laut #289 weiter gilt / When der Prüf-Agent gestartet wird / Then bleibt er gesperrt.
- [x] **AC-4:** Given main hat eine geprüfte Datei gelöscht oder umbenannt, oder die erste abweichende Datei ist reine Nacharbeit und erst eine spätere wurde von main geändert / When `recheck_due` fragt / Then ist die Nachprüfung fällig.
- [x] **AC-5:** Given ein Merge mit ungelösten Dateien oder ein laufender Rebase / When `recheck_due` fragt / Then ist die Nachprüfung noch nicht fällig.
- [x] **AC-6:** Given ein gelöster, noch nicht committeter Merge aus dem Basiszweig / When `recheck_due` fragt, neu gestempelt und dann committet wird / Then ist sie vor dem Stempel fällig, der Stempel nennt MERGE_HEAD als Basis, und nach dem Commit ist der Nachweis gültig und nichts fällig.
- [x] **AC-7:** Given ein offener Merge, dessen MERGE_HEAD nicht aus dem Basiszweig stammt / When die Prüfbasis bestimmt wird / Then bleibt sie `merge-base(Basiszweig, HEAD)` und es öffnet sich keine Nachprüfung.
- [x] **AC-8:** Given eine fällige Nachprüfung / When das Gerüst in die neue Datei geschrieben wird / Then lässt das Gate weiter durch; und When die neue Datei den alten Dialog ersetzt und gestempelt ist / Then sperrt es wieder.
- [x] **AC-9:** Given eine nach diesem Ablauf abgeschlossene Nachprüfung im Commit / When `ci_adversary_gate.py` läuft / Then findet es genau einen Dialog und gibt Exit 0.
- [x] **AC-10:** Given eine fällige Nachprüfung bei zwei BROKEN und danach VERIFIED / When der Prüf-Agent gestartet oder der nächste Schritt gefragt wird / Then ist der Start gesperrt und es wird keine Auto-Nachprüfung angezeigt.
- [x] **AC-11:** Given ein Workflow, der nicht der eigene aktive ist, ein Dialog ohne Prüfbasis oder ein Git-Fehler / When `recheck_due` oder das Gate fragt / Then ist nichts fällig und die VERIFIED-Sperre bleibt.
- [x] **AC-12:** Given alle Hashes passen oder das letzte Ergebnis ist nicht VERIFIED / When Gate oder `next_step` laufen / Then startet `recheck_due` keinen Git-Aufruf.
- [x] **AC-13:** Given eine fällige Nachprüfung in phase6, 6b oder 7, auch mit `step_override` `/50-implement` / When `next_step` fragt / Then liefert es `RECHECK_STEP`; mit `no_build_reason` bleibt es bei `/99-reset`.
- [x] **AC-14:** Given eine fällige Nachprüfung, mit und ohne Auto-Modus / When `workflow.py endstate` läuft und der Statusvermerk erzeugt wird / Then steht dort ⏳ mit „Nachprüfung“, ohne „❗ Du“, ohne `/50-implement` und ohne „override“, und das Herdr-Token `next` ist `auto`.
- [x] **AC-15:** Given phase8 mit fälliger Nachprüfung und `ship_status` `open` oder `failed` / When `endstate` läuft / Then zeigt es ⏳ Nachprüfung; bei anderem oder fehlendem `ship_status` und bei archiviertem Workflow bleibt die Zeile wie bisher.
- [x] **AC-16:** Given phase7 mit der Historie BROKEN, VERIFIED, BROKEN / When `next_step` fragt / Then liefert es `ESCALATION_STEP`; mit BROKEN, BROKEN ohne VERIFIED bleibt es `/60-validate`.
- [x] **AC-17:** Given die geänderten Quellen von `50-implement` und `implementation-validator` / When die Sync-Skripte im Prüfmodus laufen / Then sind die Generate aktuell, und beide Quellen erlauben den abweichenden Dialog-Pfad der Nachprüfung.

## Dialog

### Runde 1
**Adversary:** Zusammenspiel #1006 / #1015 / #1021 mit eigener Probe (recheck_due=True, Matrix Phase x ship_status x Autonomie): Phase 6/6b/7 zeigt ⏳ Nachprüfung bei fehlend/open/running/failed/skipped; bei done die #1015-Zeile (F001, bekannt). Phase 8: open/failed ⏳ Nachprüfung, running/done/skipped/fehlend unverändert, archiviert unverändert, Wartevermerk gewinnt.
**Implementierer:** keine Antwort (Nachprüfung ohne Implementierer-Runde).

### Runde 2
**Adversary:** Rücksprung von Phase 8 verwirft die Auslieferungsfelder (#1021), danach normale Nachprüfungs-Zeile; `upgrade` landet in phase3_spec außerhalb der Nachprüfungs-Phasen; Plan zeigt bei done vor Phase 8 „✔ Ausliefern“. Testlauf: 218 bestanden, 0 übersprungen.
**Implementierer:** keine Antwort.

## Findings und Confirmations

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:666
  Description: Vor Phase 8 mit ship_status done und fälliger Nachprüfung ersetzt die #1015-Regel die ⏳-Zeile durch „❗ Du: /00-intake #N“; der Statusvermerk verlangt zugleich die ⏳-Zeile.
  Spec requirement: AC-14 (kein „❗ Du“ bei fälliger Nachprüfung)
  Conflict: nur in diesem Randfall; vom Auftraggeber als bewusst offen benannt, nicht blockierend.
  Remediation: in _end_state_open den Schritt RECHECK_STEP von der #1015-Regel ausnehmen (eigene Entscheidung).

Confirmation:
  AC: AC-1
  Code reference: core/hooks/agent_spawn_gate.py:66
  Evidence: Test konflikt_in_gepruefter_datei grün
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/adversary_dialog.py:1008
  Evidence: Test reine_nacharbeit_bleibt_gesperrt grün
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/adversary_dialog.py:1008
  Evidence: Test konfliktfreies_aufsetzen grün
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/adversary_dialog.py:1008
  Evidence: Test loeschung_und_spaeterer_eintrag grün
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/adversary_dialog.py:1008
  Evidence: Test ungeloester_zustand grün
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/adversary_dialog.py:845
  Evidence: Test offener_merge grün
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/adversary_dialog.py:845
  Evidence: Test fremder_merge_head grün
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/adversary_dialog.py:959
  Evidence: Test neue_datei_haelt_offen grün
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/adversary_dialog.py:1029
  Evidence: Test ci_gate_akzeptiert grün
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/workflow.py:366
  Evidence: Test zwei_broken grün
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/adversary_dialog.py:1008
  Evidence: Test zweifel_und_fremder_workflow grün
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/adversary_dialog.py:1008
  Evidence: Test ohne_abweichung grün
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/workflow.py:311
  Evidence: Test next_step_nennt grün
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: core/hooks/workflow.py:648
  Evidence: Test endstate_zeigt + eigene Probe grün (Randfall F001 ausgenommen)
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: core/hooks/workflow.py:763
  Evidence: Test phase8_nur + eigene Probe grün
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: core/hooks/workflow.py:348
  Evidence: Test phase7_zweites_broken grün
  Status: CONFIRMED

Confirmation:
  AC: AC-17
  Code reference: core/hooks/workflow.py:208
  Evidence: Test anleitung_und_generate grün
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Tests: 218 passed, 0 failed, 0 übersprungen (gezielter Lauf, kein Volllauf). Offen: F001 (LOW, bekannt).

## Geprüfte Dateien

- sha256:d92f4aff7238be67263db73dda035f5f2e32e55b6fd01a43aba774cd4cc7770e  core/hooks/adversary_dialog.py
- sha256:620bfff4667c8d5a6e62355339a9ef17e6d7db7ca002566a39b653d7b2508107  core/hooks/agent_spawn_gate.py
- sha256:7ea0bc7f7579d2085374f4d15964467d8e5eb4309f7002491eb89ebb6f81ea2a  core/hooks/workflow.py

## Prüfbasis

- base: 02b917e7381e9811faed50d68f8ca1fdafb19c4b
- blob:9cbfd0b7082b17f56246c2e79fe8dbd065ea418a  core/hooks/adversary_dialog.py
- blob:ca5d6f283bc2d664a3e706ddc84edf8ab4dba905  core/hooks/agent_spawn_gate.py
- blob:adba768077b7766f24e41b5def6681b587ebf312  core/hooks/workflow.py
- fp:75113231f1b907884a80723724470dd82c8cc372474184aa7b9599e19094e057  core/hooks/adversary_dialog.py
- fp:310500003633d821745aa54f38d37d10d7f1c64738ca3b153af1e736eb53e5d5  core/hooks/agent_spawn_gate.py
- fp:72aa429c9456b8761aa80c91236e451aecf28ad60de0678752c39ae42403bbf0  core/hooks/workflow.py
