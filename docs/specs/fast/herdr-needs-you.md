# Mini-Spec: Warten auf den PO erscheint in der Herdr-App unter „Needs you“ (#1176)

## Befund (belegt am 17.12.2026, Claude Code 2.1.345, eigene Wegwerf-Sitzung)

- Meldeformat: `ESC ]7501;state=blocked:app=openspec:kind=question:msg=<base64 UTF-8> ESC \`; Trenner `:`, `msg` base64.
- Ein Hook hat kein steuerndes Terminal und `terminalSequence` lässt 7501 nicht zu. Schreiben auf das Gerät `/dev/ttysNNN` des Elternprozesses `claude` wirkt.
- Claude Code meldet `done` erst nach den Zugende-Hooks und überschreibt eine direkte Meldung. Eine losgelöst nachgesendete Meldung bleibt stehen (beim Ansehen per `hc attach` und nach 75 s), `hc ls` zeigt `blocked`.
- `state=clear` entfernt den Eintrag (eigenes Terminal). Die nächste Eingabe setzt Claude selbst auf `working`. `hc send` ohne `--force` wird bei `blocked` abgewiesen (Exit 9).
- Labels: `auto-approve` liefert `human` ohne Zustandsänderung, `_auto_approval_pending` bleibt wahr, daher `next=auto`, `turn=claude`.

## Lösung

1. Neuer Zugende-Hook `core/hooks/herdr_needs_you.py`. Quelle ist allein die Fußzeile „❗ Du: …“ der letzten Antwort (dieselbe, die #1172 liest); damit zählen Freigabe, override, go, Gerätetest und Fragen, mit und ohne Workflow.
2. Der Hook startet einen losgelösten Nachsender mit dem Gerätepfad. Der wartet per `hc get` auf `done`/`idle` (höchstens 60 s) und sendet dann. Ein neuerer Zug macht ältere Nachsender ungültig.
3. Räumen: Beim nächsten Zug setzt Claude selbst `working`. Bei Sitzungsende und `/clear` sendet derselbe Hook im Ereignis `SessionEnd` `state=clear` an das Gerät und macht wartende Nachsender ungültig.
4. `workflow.py auto-approve` vermerkt ein `human` zur aktuellen Briefing-Prüfsumme; `next_step` nennt dann die PO-Freigabe.

Verworfen: nur Labels und eigene Liste (#1172), weil „Needs you“ dann leer bleibt.

## Scope

- **Affected Files:** `core/hooks/herdr_needs_you.py` (neu), `hooks/hooks.json`, `core/hooks/workflow.py`, `docs/bedienung.md`; Tests `tests/test_herdr_needs_you_1176.py`
- **Estimated Changes:** ~150 LoC App-Code

## Acceptance Criteria

- **AC-1:** Given eine interaktive Sitzung in der neuen Herdr-App / When die letzte Antwort eine Zeile „❗ Du: approved — …“ enthält / Then meldet der Nachsender nach Claudes `done` den Zustand `blocked` mit Kurztext aus dieser Zeile (höchstens 100 Zeichen, ohne Steuerzeichen).
- **AC-2:** Given eine letzte Antwort mit „⏳ Läuft noch“ oder „✅ Erledigt“ ohne ❗-Zeile (auch „❗ Du:“ nur im Zitat oder Codeblock) / When der Zug endet / Then wird nichts gemeldet.
- **AC-3:** Given Claude arbeitet nach dem Zugende weiter (anderer Zugende-Hook blockiert) oder ein neuer Zug hat begonnen / When der ältere Nachsender prüft / Then sendet er nichts.
- **AC-4:** Given altes herdr, keine Herdr-App, kein Terminal, nicht interaktive Sitzung oder abgeschaltetes Framework / When der Zug endet / Then endet der Hook mit Exit 0 ohne Ausgabe, Nachsender und Schreibzugriff.
- **AC-5:** Given Auto-Modus, Spec mit grüner Ampel und `auto-approve` antwortet `human` / When der Stand gemeldet wird / Then ist `openspec.turn=du` und `openspec.next=approved`; ein neu registriertes Briefing hebt den Vermerk auf.
- **AC-6:** Given ein gemeldeter Wartezustand oder ein noch wartender Nachsender / When die Sitzung endet oder `/clear` läuft (`SessionEnd`) / Then sendet der Hook `state=clear`, und kein Nachsender meldet danach noch `blocked`.
- **AC-7:** Given ein gemeldeter Wartezustand / When der PO antwortet (`UserPromptSubmit`) / Then sendet kein älterer Nachsender erneut `blocked`; Claudes eigenes `working` ersetzt den Eintrag.

## Was darf sich nicht ändern

- Altes herdr, die fünf Labels und ihre Namen, `footer_gate.py`, `klartext_gate.py`.
- Freigaben zählen nur vom PO; der Hook tippt nichts.
- Dateien der Sitzungen zu #1172 und #1150.

## Bekannte Folge

Eine wartende Sitzung nimmt `hc send` anderer Sitzungen nur mit `--force` an (auch Rückmeldungen von Hilfssitzungen). Das Plugin selbst startet in der neuen App per Startbefehl und ist nicht betroffen. Anleitung `docs/bedienung.md` nennt das.

## Manuelle Test-Schritte

Führt Claude selbst aus: Wegwerf-Sitzung mit installiertem Stand; ❗-Antwort erscheint als `blocked`, Antwort räumt den Eintrag, Sitzungsende räumt ihn, `/clear` räumt ihn, ⏳-Antwort erscheint nicht.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_herdr_needs_you_1176.py` (AC-1 bis AC-7)

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Eine wartende Sitzung steht in der App unter „Needs you“, eine auf einen Testlauf wartende nicht
- [ ] Regressionslauf grün

## Test Plan

- `pytest -n 4 tests/test_herdr_needs_you_1176.py`, danach die ganze Suite
