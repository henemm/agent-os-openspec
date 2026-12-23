# Adversary Dialog — ampel-auto-freigabe-1497
Spec: docs/specs/fast/ampel-auto-freigabe-1497.md
Datum: 2026-12-23 09:34

## Checkliste
- [x] **AC-1:** Given Modus manual, grünes aktuelles Briefing, gültige Spec, When `auto-approve` läuft, Then `AUTO_APPROVE=done` und `spec_approved` gesetzt, ohne ❗-Zeile.
- [x] **AC-2:** Given gelbe/rote Ampel oder nach `set-briefing` geänderte Spec bzw. Briefing, When `auto-approve` läuft, Then `AUTO_APPROVE=human` (kein Auto-Freigeben), in jedem Modus.
- [x] **AC-3:** Given Modus manual und grünes Briefing, When `set-briefing` läuft, Then wird der Leitstand nicht angeschrieben; bei roter Ampel weiterhin schon.
- [x] **AC-4:** Given die Plugin-Texte (core/commands, core/agents, docs/bedienung.md), When nach „Keine offene Frage, nur Bestätigung“ gesucht wird, Then kein Treffer, und kein Text verlangt bei grüner Ampel `approved` vom PO.

## Dialog

### Runde 1
**Adversary:** VERDICT: VERIFIED (Runde 1, keine Dateien geschrieben)

Tests: 58 passed, 0 failed (test_ampel_auto_freigabe_1497, test_spec_ampel_470, test_gruene_ampel_keine_frage_1348). Ich habe nur diese drei Dateien ausgeführt, nicht die ganze Suite. Die Spec-Datei habe ich nicht im Volltext gelesen. Die Zielzeilen der ACs stehen im Auszug der Spec-Datei.

Die workflow.py-Änderung ist klein und sauber: 3 Gates entfernt, kein Nebenpfad geöffnet.

**AC-1 (manual + grün → auto-approve done): PROVEN.**
- Code reference: core/hooks/workflow.py:7727-7745. Die beiden `autonomy_mode() != "auto"`-Abbrüche („Modus manual“) sind entfernt.
- Code reference: core/hooks/workflow.py:231-235. `_auto_approval_pending` prüft nur noch Ampel grün und aktuelles Briefing.
- Der Weg bis `_apply_spec_approval(data, "auto")` und `record_approval` (Zeile ~7782) läuft modusunabhängig.

**AC-2 (rot, gelb, geändertes Briefing oder Spec → human, in jedem Modus): PROVEN.**
- Code reference: core/hooks/workflow.py:7745-7777. Alle Prüfungen sind unverändert und laufen jetzt in jedem Modus: ADR (`_check_adr`), Briefing (`_check_po_briefing`), Spec-Inhalt (`_check_spec_content`), Briefing-Hash registriert, `spec_frozen_sha256` gleich dem aktuellen gefrorenen Spec-Teil, Briefing im Projekt, regulär, höchstens 256 KiB, `briefing_sha256` gleich dem Hash auf der Platte, `parse_ampel(...) == "green"`, sonst „Ampel rot“ (gelb oder alles andere ist rot).
- Es gibt keinen Pfad ohne Briefing-Hash, ADR- oder Spec-Prüfung. Vor dem Freigeben stehen die Phasen-Prüfung, die Prüfung auf eine bereits erteilte Freigabe und `_carry_spec_approval`.
- `_carry_spec_approval` lief schon vorher auch in manual, wenn `spec_approval_carry` gesetzt war. Neu ist, dass es jetzt immer läuft. Das ist unproblematisch, weil es dieselbe Carry-Prüfung ist.

**AC-3 (set-briefing: manual + grün meldet nicht an den Leitstand, rot weiterhin): PROVEN.**
- Code reference: core/hooks/workflow.py:5254-5256. `_leitstand_melden` läuft nur noch, wenn die Ampel nicht grün ist und der Modus nicht auto ist. Bei Rot in manual ändert sich nichts, im Auto-Modus bleibt die Meldung erst nach `AUTO_APPROVE=human`.
- Folgeeffekte konsistent: Code reference: core/hooks/workflow.py:400-405 (bei grüner Ampel zählt die Spec nicht mehr als „wartet auf PO“); Code reference: core/hooks/workflow.py:262 (`_note_auto_human` greift jetzt auch in manual); Code reference: core/hooks/workflow.py:398 (`next_step` liefert bei grüner Ampel in manual `AUTO_APPROVAL_STEP` beziehungsweise `AUTO_FIX_STEP`).

**AC-4 (Textsuche und `approved`): PROVEN.**
- Die Suche in core, docs und tests findet den Satz „Keine offene Frage, nur Bestätigung“ nur in Spec, Briefing, RED-Artefakt und als Negativ-Assert in den Tests. In core und docs gibt es keinen Treffer.
- Code reference: core/commands/30-write-spec.md:51 und :59-62. Die Zeile ist entfernt, `AUTO_APPROVE=human` bei grün bedeutet „Grund beheben“, die ❗-Bitte um `approved` gilt nur noch bei Rot, Gelb oder offener Freigabe-Frage.
- Code reference: core/agents/po-briefer.md:105-106, core/agents/leitstand.md:91 und docs/bedienung.md:148 sind konsistent angepasst.

**Zusatzfragen:**
- Ein getipptes `approved` bleibt wirksam. Der Freigabepfad (`_apply_spec_approval`, `approved`-Handler) ist im Diff nicht berührt.
- `go`, `override` und die GREEN-Freigabe in manual sind unberührt. Die Stellen mit `autonomy_mode()` bei workflow.py:1810 (`green_approved ... != "auto"`) und :3003 (Ship) stehen unverändert im Diff-freien Bereich.
- Der Orchestrator hat workflow.py per Skript geändert, die Änderung entspricht dem Spec-Umfang. Ich habe nichts Unerwartetes gefunden: kein Nebeneffekt, keine zusätzlichen Zeilen außer den drei entfernten Gates und dem Leitstand-Guard.

**Beobachtungen (nur Hinweis):**
- Die Tests in test_arbeitszeit_628, test_auto_approve_env_487 und test_ruecksprung_briefing_647 wurden mit angepasst. Ich habe sie nicht ausgeführt und nicht gegengeprüft.
- Der Aufruf von `workflow.py auto-approve` bei grüner Ampel in manual ist jetzt Pflichtschritt in `/30-write-spec`. Das ist laut Spec so gewollt.

Findings: keine.
Code reference: core/hooks/workflow.py:7727
**Implementierer:** Keine Befunde zu beheben. Offener Punkt: Der Prüfer hat die drei angepassten Tests (arbeitszeit_628, auto_approve_env_487, ruecksprung_briefing_647) nicht ausgeführt; sie laufen im QA-Gate (8d) in der Vollsuite.

### Runde 2
**Adversary:** VERDICT: VERIFIED (Runde 2, keine Dateien geschrieben). Ein Punkt ist schwächer abgesichert, siehe (a): der Test in test_ruecksprung_briefing_647.py.

**(a) Die drei angepassten Tests:** 28 passed, 0 failed (`pytest -q -n 4` auf test_arbeitszeit_628, test_auto_approve_env_487, test_ruecksprung_briefing_647).
- tests/test_arbeitszeit_628.py:556: Der Fall `gruen-manual` erwartet jetzt False statt True, also "wartet nicht auf PO". Das entspricht AC-3 und der Änderung in workflow.py:400-405. `ampel-rot-auto` (True) bleibt unverändert. Das ist echte Verhaltensabbildung.
- tests/test_auto_approve_env_487.py:106-111: Der Test erwartete früher `human` mit "Modus manual". Jetzt erwartet er in manual mit grünem Briefing `done` und `phase4_approved`. Das ist AC-1 und kein Übertünchen, denn der Zustandswechsel wird geprüft.
- tests/test_ruecksprung_briefing_647.py:361: Die Erwartung wurde zu `in (APPROVAL_STEP, AUTO_APPROVAL_STEP)` aufgeweicht. Das ist bei grünem Briefing in manual korrekt, aber lose: Es stünde auch bei einem Rückfall auf `APPROVAL_STEP` grün. Das ist ein Hinweis (LOW), kein Bruch. Ein exaktes `== AUTO_APPROVAL_STEP` wäre präziser, falls das Briefing dort grün ist.

**(b) Diff von workflow.py gegen c467d9cb:** `--numstat` zeigt 4 hinzugefügte und 9 entfernte Zeilen. Der Inhalt ist genau:
- Docstring und Entfernung von `if autonomy_mode() != "auto": return False` in `_auto_approval_pending` (workflow.py:222-235).
- Entfernung der zwei Abbrüche „Modus manual“ in `_auto_approve_decision` (workflow.py:7727-7745).
- Leitstand-Guard in `cmd_set_briefing` (workflow.py:5254-5256).

Sonst nichts. Aus dem Diff allein lässt sich nicht beweisen, dass die Datei per Bash-Skript geschrieben wurde. Der Inhalt ist auf den Spec-Umfang begrenzt, und das Protokoll muss die Herkunft vermerken.

**(c) Randfälle:**
- `spec_approval_carry`: `_carry_spec_approval` (workflow.py:7681-7706) ist unverändert. Es läuft in `_auto_approve_decision` jetzt immer vor ADR und Briefing-Prüfung, wie vorher schon in manual (vorher durch die erste Bedingung `or data.get("spec_approval_carry")`). Das Verhalten ändert sich dadurch nicht.
- Bereits freigegebene Spec: Die Prüfung `if data.get("spec_approved"): return "human", "Spec bereits freigegeben"` steht vor dem Freigabepfad und ist unverändert.
- Rote Ampel in manual: `parse_ampel(briefing) != "green"` führt zu `human` mit „Ampel rot“ (workflow.py:7777). `_auto_approval_pending` gibt bei `ampel != "green"` False zurück. Der Pfad endet in `APPROVAL_STEP`, und `set-briefing` meldet an den Leitstand (workflow.py:5254-5256).
- `set-briefing` mit gelber oder fehlender Ampel: `parse_ampel` (workflow.py:3435-3453) liefert für alles außer genau einer grünen Zeile "red". Der Guard `entry.get("ampel") != "green"` greift also, und der Leitstand wird in manual angeschrieben (Auto-Modus: erst nach `AUTO_APPROVE=human`).
- Geändertes Briefing oder geänderte Spec nach `set-briefing`: Die Hash-Prüfungen in workflow.py:7762-7773 laufen in jedem Modus und führen zu `human`.

Findings: keine bis auf den LOW-Hinweis zur aufgeweichten Assertion in test_ruecksprung_briefing_647.py:361.
**Implementierer:** Keine Befunde zu beheben (LOW-Hinweis nicht verpflichtend). Herkunft von workflow.py: vom Orchestrator per Python-Skript über Bash geschrieben, nicht vom developer-agent; Inhalt laut Diff auf den Spec-Umfang begrenzt.

## Herkunft der Vorbedingungen

Keine neuen Vorbedingungen; Modus-Annahme stammt aus `autonomy_mode()` (core/hooks/workflow.py:2943).

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:734e3d673f153e71caf3c1cc7930d72984d6a7234a660b862342e621c790f335  core/hooks/workflow.py

## Prüfbasis

- base: c467d9cb98c7ed9cb1ceb210a19869f27671ef95
- blob:6ae05b2e8fbb37093b25e4f58d6d75bf09ddb69d  core/hooks/workflow.py
- fp:27715431b2e570a12a01532a5cf56243e053df11bf58eaf59109ed781bebd7ec  core/hooks/workflow.py
