# Adversary Dialog — fix-1031-fremder-workflow-im-hauptordner
Spec: docs/specs/fix-1031-fremder-workflow-im-hauptordner.md
Datum: 2026-12-16 19:19

## Checkliste
- [x] **Input:** Zwei Sitzungen im selben Haupt-Ordner, eine führt einen Workflow.
- [x] **Output:** Die führende Sitzung und ihre Nachfolgerin lösen den Workflow auf, jede andere Sitzung löst ihn nicht auf (`("", "none")`).
- [x] **Side effects:** Neue Dateien in `.claude/active_workflows/`, vom Git ausgeschlossen und vom Edit-Gate geschützt.
- [x] **AC-1:** Given ein laufender Workflow der Sitzung A im Haupt-Ordner / When eine neue Sitzung B startet (Pflicht-Schritt-Einblendung per `session_banner.py`, `phase_listener.py`, herdr-Attrappe als echte Hook-Prozesse) / Then B bekommt weder den Pflicht-Schritt noch die Übergabe-Datei, und die herdr-Attrappe erhält nicht das Issue von A.
- [x] **AC-2:** Given der Name von A steht nur in `settings.local.json` oder nur in der eingefrorenen Env-Variable `OPENSPEC_ACTIVE_WORKFLOW` / When B die Auflösung ruft / Then B bekommt `("", "none")`.
- [x] **AC-3:** Given Sitzung A führt Workflow X und Sitzung B startet Workflow Y im selben Haupt-Ordner / When beide auflösen / Then A erhält X, B erhält Y, und keine nimmt der anderen den Workflow.
- [x] **AC-4:** Given Sitzung A führt einen Workflow / When `/clear` die Sitzungs-ID wechselt, mit herdr (gleiche Kennung) und ohne herdr (gleicher `CLAUDE_PID`) / Then die Nachfolgerin löst denselben Workflow auf.
- [x] **AC-5:** Given `handoff --same --start` startet eine Nachfolgerin in einem anderen Arbeitsbereich, deren SessionStart vor dem Ende des Befehls läuft / When die Nachfolgerin auflöst / Then sie bekommt den Workflow der Vorgängerin (Vermerk steht vor dem Start).
- [x] **AC-6:** Given `handoff --same --start` scheitert beim Start / When der Befehl endet / Then der Weitergabe-Vermerk ist zurückgenommen und eine Sitzung mit `OPENSPEC_HANDOFF_PREV_PANE` bekommt den Workflow nicht.
- [x] **AC-7:** Given ein normales `handoff` für ein anderes Issue (setzt `OPENSPEC_HANDOFF_PREV_PANE`, aber keinen Weitergabe-Vermerk) / When die neue Sitzung auflöst / Then sie bekommt den Workflow der Vorgängerin nicht.
- [x] **AC-8:** Given zwei Sitzungen mit eigenen Zeigern / When Sitzung A ihren Workflow abschließt oder abbricht (auch mit `clear_active=False`) / Then der Zeiger von B bleibt stehen, und kein Zeiger auf den archivierten Namen bleibt zurück; der gemeinsame Zeiger wird nur gelöscht, wenn er diesen Namen trägt.
- [x] **AC-9:** Given Sitzung B ist keine Besitzerin von Workflow X / When B `resume X` oder `switch X` ausführt / Then B löst X auf und ist Besitzerin.
- [x] **AC-10:** Given Neustart ohne herdr (neue Sitzungs- und Prozess-ID) bei einer anderen lebenden Sitzung / When die neue Sitzung auflöst / Then sie bekommt keinen automatischen Workflow; nach `resume` bekommt sie ihn.
- [x] **AC-11:** Given Altbestand ohne Besitzer, eine Sitzung ohne Kennung, oder ein Einzelsitzungs-Projekt / When aufgelöst wird / Then das Ergebnis ist wie vor dem Fix (Kette Datei, settings, env; Besitzer tot ohne andere lebende Sitzung gilt).
- [x] **AC-12:** Given eine Sitzung in einer Arbeitskopie (#58) / When aufgelöst wird / Then das Ergebnis ist unverändert (nur worktree-lokale Quellen, Env nicht).

## Dialog

### Runde 1
**Adversary:** Proben mit echter CLI in Wegwerf-Repos, start_session ersetzt, keine herdr-Sitzung. Urteil BROKEN mit vier Befunden: F001 (Abschluss durch Nicht-Besitzerin hinterlaesst gemeinsamen Zeiger, FATAL; Gegenprobe gegen HEAD belegt Regression), F002 (/clear ohne herdr waehlt Zeiger nach Dateiname), F003 (abgebrochener Start sperrt die Uebergabe), F004 (Zeigerordner nicht ignoriert). 331 gezielte Tests bestanden.
**Implementierer:** Nachbesserung im Arbeitsstand: gemeinsame Ablagen namensgebunden in `_drop_pointers` geraeumt, Zeiger desselben Prozesses beim Schreiben entfernt, vorlaeufiger Vermerk `handover_pending` mit Verfall, eigene .gitignore im Zeigerordner plus Repo-Eintrag; vier Tests dazu.

### Runde 2
**Adversary:** Dieselben Proben erneut.
- F001 behoben: nach Fremdabschluss ist der gemeinsame Zeiger leer, neue Sitzung loest ('', 'none') auf; traegt er einen anderen Namen, bleibt er stehen.
- F002 behoben: beide Sitzungs-ID-Reihenfolgen und mehrfaches clear/switch liefern den zuletzt gesetzten Workflow; Zeiger zweier Prozesse bleiben getrennt.
- F003 behoben: Rueckgabe False, Ausnahme, KeyboardInterrupt hinterlassen nichts. Nach SIGTERM/SIGKILL bleibt `handover_pending`, sperrt die Wiederholung nicht und verfaellt nach 600 s (bis dahin gilt er fuer eine Sitzung mit passender Vorgaenger-Pane; hingenommen). Schreibt die Nachfolgerin waehrend des Starts in den State (resume, note), bleibt das bei Erfolg und Fehlstart erhalten.
- F004 behoben: Zeiger erscheinen nicht in `git status`.
- 798 gezielte Tests bestanden (neue Datei, Aufloesung, Hook-Budget, handoff, singleton, ship, deploy, Abschluss, Auftrag, Worktree, Setup, Edit-Gate). Kein neuer Befund.
- Beobachtungen ohne Befund: in einer Kette A, B, C erhaelt C den Workflow nur, wenn B `resume` ausfuehrt (der Startauftrag verlangt es). Nur aus dem Code gelesen, nicht ausgefuehrt: der dauerhafte Vermerk aus `handoff --same` gilt auch fuer ein spaeteres normales `handoff` aus derselben Pane, solange deren Zeiger besteht.
**Implementierer:** (nicht befragt)

## Confirmations

Confirmation:
  AC: Input
  Code reference: core/hooks/hook_utils.py:2064
  Evidence: Zwei Kennungen im selben Ordner, Proben mit echter CLI.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/hook_utils.py:2062
  Evidence: Fuehrende Sitzung und Nachfolgerin loesen auf, fremde erhaelt none.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/workflow.py:2568
  Evidence: Zeigerordner mit eigener .gitignore, nicht in git status; Edit und Write gesperrt (Exit 2).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/hook_utils.py:2170
  Evidence: Test mit echten Hook-Prozessen bestanden; B loest none auf.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/hook_utils.py:2170
  Evidence: Fremder Name aus Env und settings wird uebersprungen.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:2568
  Evidence: A behaelt X, B behaelt Y; abandon von A laesst B unberuehrt.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/hook_utils.py:2100
  Evidence: Nach mehrfachem /clear gilt der zuletzt gesetzte Workflow.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/hook_utils.py:2120
  Evidence: Nachfolgerin loest waehrend und nach dem Start auf.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:8285
  Evidence: Fehlstart und Ausnahme nehmen den Vermerk zurueck; Wiederholung startet.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/hook_utils.py:2120
  Evidence: Ohne Vermerk kein Treffer (Test).
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/workflow.py:2597
  Evidence: Kein Zeiger auf den archivierten Namen; fremder Name bleibt.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/workflow.py:2568
  Evidence: resume legt den eigenen Zeiger an.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/hook_utils.py:2170
  Evidence: Test bestanden.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/hook_utils.py:2064
  Evidence: Ohne Kennung kein Zeiger, Kette wie bisher.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/hook_utils.py:2062
  Evidence: Worktree-Zweig unveraendert, Test bestanden.
  Status: CONFIRMED

Confirmation:
  AC: Edit-Gate
  Code reference: core/hooks/edit_gate.py:61
  Evidence: Schutzeintrag wirkt.
  Status: CONFIRMED

Confirmation:
  AC: Ignorierliste
  Code reference: setup.py:81
  Evidence: Eintrag fuer neue Setups.
  Status: CONFIRMED

Confirmation:
  AC: Repo-Ignorierliste
  Code reference: .gitignore:35
  Evidence: Eintrag in diesem Repo.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

| Probe | Vorbedingung | Herkunft |
|-------|--------------|----------|
| Fremdabschluss | Workflow in phase8_complete | Testhelfer `_write_workflow` (kuenstlich); im Betrieb ueber die Phasenkette |
| Fremdabschluss | Zeiger auf X und Y | echte CLI `start`/`switch`, Abschluss per `ship-status done` |
| /clear | mehrere Sitzungs-IDs, gleiche PID | echte CLI `start`/`switch` mit gesetzter Env |
| Abbruch beim Start | Ausnahme, Signal | echte `_handoff_same_start`, start_session ersetzt |
| Ignorierliste | Zeigerdatei vorhanden | echte CLI `start` im frischen Repo |
| alle | Identitaeten, lebende PIDs, Register | gesetzte Env, `sleep`-Prozesse, Testhelfer `_register` |

## Verdict

VERDICT: VERIFIED
Gezielte Tests: 798 bestanden, 0 fehlgeschlagen, 0 uebersprungen; kein Gesamtlauf (Auftrag). Checkliste 15/15.

## Geprüfte Dateien

- sha256:fd7a735eadbee58d6486871b194333cf991dbea20ed6dfb832f42f3a2bbe729f  .gitignore
- sha256:061220d0382a083a16fd8b05895ff22e46bf44c1d12c1cc17cd0e3395641b02c  core/hooks/edit_gate.py
- sha256:77f5f3f97ebab032d488a1428ed8e8888e115505fa6c7f0cf68720b0ee0e97f1  core/hooks/hook_utils.py
- sha256:eb0d4fac4573136fe7adc39336bb915f21e91faa83ddda5904355ddc23742a10  core/hooks/workflow.py
- sha256:bf8452252262d87669e29e47fd90a16857a256648b946c4f54d6b3c5575e2dad  setup.py

## Prüfbasis

- base: c67c02783cfec7a329241ac3f8a36f02429e7db2
- blob:229b72de608c745f512736a8031495171de81ddf  .gitignore
- blob:53cee03ddbe32ee86828430eb5610096d5e0a307  core/hooks/edit_gate.py
- blob:204023d47c2fe2af6a277edc0a942393486f8297  core/hooks/hook_utils.py
- blob:1fd9cb74ca0928fc080d63f6a4e8f09adb0808dc  core/hooks/workflow.py
- blob:8a9b475950336bf810ca654cbad31b55812ed75f  setup.py
- fp:67aa5fa705557d96143b7e10c16f7ca8fe920d88d2a55348b31ad5cbb1a2eb30  .gitignore
- fp:6eb10dcbda7e2e5dbff7fae04c031a0f3bb31ede9c4ea63864cefaf05e188a6a  core/hooks/edit_gate.py
- fp:0f29b98da884f107c4e33d00aacfb1bbf55deb16a190c0c18df1be9c1263a188  core/hooks/hook_utils.py
- fp:25e36c6c7a6b6e6f63027c409f656586735ba2ecf30229e34ec5562e2c2b77b5  core/hooks/workflow.py
- fp:6eb10dcbda7e2e5dbff7fae04c031a0f3bb31ede9c4ea63864cefaf05e188a6a  setup.py

## Geprüfte Dateien

- sha256:fd7a735eadbee58d6486871b194333cf991dbea20ed6dfb832f42f3a2bbe729f  .gitignore
- sha256:061220d0382a083a16fd8b05895ff22e46bf44c1d12c1cc17cd0e3395641b02c  core/hooks/edit_gate.py
- sha256:77f5f3f97ebab032d488a1428ed8e8888e115505fa6c7f0cf68720b0ee0e97f1  core/hooks/hook_utils.py
- sha256:eb0d4fac4573136fe7adc39336bb915f21e91faa83ddda5904355ddc23742a10  core/hooks/workflow.py
- sha256:bf8452252262d87669e29e47fd90a16857a256648b946c4f54d6b3c5575e2dad  setup.py

## Prüfbasis

- base: c67c02783cfec7a329241ac3f8a36f02429e7db2
- blob:229b72de608c745f512736a8031495171de81ddf  .gitignore
- blob:53cee03ddbe32ee86828430eb5610096d5e0a307  core/hooks/edit_gate.py
- blob:204023d47c2fe2af6a277edc0a942393486f8297  core/hooks/hook_utils.py
- blob:1fd9cb74ca0928fc080d63f6a4e8f09adb0808dc  core/hooks/workflow.py
- blob:8a9b475950336bf810ca654cbad31b55812ed75f  setup.py
- fp:67aa5fa705557d96143b7e10c16f7ca8fe920d88d2a55348b31ad5cbb1a2eb30  .gitignore
- fp:6eb10dcbda7e2e5dbff7fae04c031a0f3bb31ede9c4ea63864cefaf05e188a6a  core/hooks/edit_gate.py
- fp:0f29b98da884f107c4e33d00aacfb1bbf55deb16a190c0c18df1be9c1263a188  core/hooks/hook_utils.py
- fp:25e36c6c7a6b6e6f63027c409f656586735ba2ecf30229e34ec5562e2c2b77b5  core/hooks/workflow.py
- fp:6eb10dcbda7e2e5dbff7fae04c031a0f3bb31ede9c4ea63864cefaf05e188a6a  setup.py
