# Adversary Dialog — feat-1176-herdr-needs-you
Spec: docs/specs/fast/herdr-needs-you.md
Datum: 2026-12-17 22:51

## Checkliste
- [x] **AC-1:** Given eine interaktive Sitzung in der neuen Herdr-App / When die letzte Antwort eine Zeile „❗ Du: approved — …“ enthält / Then meldet der Nachsender nach Claudes `done` den Zustand `blocked` mit Kurztext aus dieser Zeile (höchstens 100 Zeichen, ohne Steuerzeichen).
- [x] **AC-2:** Given eine letzte Antwort mit „⏳ Läuft noch“ oder „✅ Erledigt“ ohne ❗-Zeile (auch „❗ Du:“ nur im Zitat oder Codeblock) / When der Zug endet / Then wird nichts gemeldet.
- [x] **AC-3:** Given Claude arbeitet nach dem Zugende weiter (anderer Zugende-Hook blockiert) oder ein neuer Zug hat begonnen / When der ältere Nachsender prüft / Then sendet er nichts.
- [x] **AC-4:** Given altes herdr, keine Herdr-App, kein Terminal, nicht interaktive Sitzung oder abgeschaltetes Framework / When der Zug endet / Then endet der Hook mit Exit 0 ohne Ausgabe, Nachsender und Schreibzugriff.
- [x] **AC-5:** Given Auto-Modus, Spec mit grüner Ampel und `auto-approve` antwortet `human` / When der Stand gemeldet wird / Then ist `openspec.turn=du` und `openspec.next=approved`; ein neu registriertes Briefing hebt den Vermerk auf.
- [x] **AC-6:** Given ein gemeldeter Wartezustand oder ein noch wartender Nachsender / When die Sitzung endet oder `/clear` läuft (`SessionEnd`) / Then sendet der Hook `state=clear`, und kein Nachsender meldet danach noch `blocked`.
- [x] **AC-7:** Given ein gemeldeter Wartezustand / When der PO antwortet (`UserPromptSubmit`) / Then sendet kein älterer Nachsender erneut `blocked`; Claudes eigenes `working` ersetzt den Eintrag.

## Dialog

### Runde 1
**Adversary:** BROKEN. F001 (HIGH): UserPromptSubmit ohne Modell-Zug (Freigabe-Übergabe) räumt den Eintrag nicht. F002/F004 (MEDIUM): Codeblock-Erkennung (~~~, eingerückt, ``` mitten im Satz). F003 (MEDIUM): `-p` im Start-Prompt gilt als Druckmodus. F005 (LOW): nicht letzte Fußzeile zählt. F006/F007 (LOW) bewusst offen. Gegenproben ohne Befund: Wettlauf Nachsender gegen SessionEnd (0 von 300), `hc get`-Format, Gerätesuche, `herdr.enabled`.
Code reference: core/hooks/herdr_needs_you.py:194
Code reference: core/hooks/workflow.py:227
**Implementierer:** F001 bis F005 behoben (Status blocked beim Prompt: clear; zeilenweiser Zaun-Parser; echte argv via herdr_resume; letzte Fußzeile entscheidet), je mit rotem Test zuerst.

### Runde 2
**Adversary:** BROKEN. F001, F003, F005 behoben, F002/F004 bis auf F008 (MEDIUM): Zaun direkt hinter Listenzeichen (`- ```` / `1. ```bash`) wird nicht als Öffner erkannt. Übrige AC-1 bis AC-7 CONFIRMED.
Code reference: core/hooks/herdr_needs_you.py:41
Code reference: core/hooks/workflow.py:8938
**Implementierer:** F008 behoben (Öffner-Muster mit optionalem Listenzeichen, Schließer ohne), drei Fälle als Test (`test_f008_fence_after_list_marker`), gezielter Lauf 697 grün. PO hat nach zweitem BROKEN entschieden: „Beheben, dann ausliefern“, keine dritte Runde. Die Nachprüfung von F008 ist daher nur der gezielte Test.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: AMBIGUOUS — Zweimal BROKEN, F008 per Test behoben, PO-Entscheidung „Beheben, dann ausliefern“ (keine dritte Runde).

## Geprüfte Dateien

- sha256:46a60b5e91ed51c3414df288c27362ffccd554a870516a3536de7ddfa33df506  core/hooks/herdr_needs_you.py
- sha256:16072ca526b9205adcf1cdd26213246052c8caebc8fe3a83fb680314cb6c8086  core/hooks/workflow.py

## Prüfbasis

- base: 11f27d37e4680152b29323cb7121dc8407854bef
- blob:6a2b189cf3a358289012431b9677426d654fa575  core/hooks/herdr_needs_you.py
- blob:5f271f31a58221a87c3bea122357632c689072c5  core/hooks/workflow.py
- fp:4610e198083fa07591ca907f0f25bdb85a739518bb4cbe1bc6365cd396367cd1  core/hooks/herdr_needs_you.py
- fp:1d365d21eb40d488ba24547082406e8ad70f71d4850480c94b1ad4148ab68a04  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:46a60b5e91ed51c3414df288c27362ffccd554a870516a3536de7ddfa33df506  core/hooks/herdr_needs_you.py
- sha256:16072ca526b9205adcf1cdd26213246052c8caebc8fe3a83fb680314cb6c8086  core/hooks/workflow.py

## Prüfbasis

- base: 11f27d37e4680152b29323cb7121dc8407854bef
- blob:6a2b189cf3a358289012431b9677426d654fa575  core/hooks/herdr_needs_you.py
- blob:5f271f31a58221a87c3bea122357632c689072c5  core/hooks/workflow.py
- fp:4610e198083fa07591ca907f0f25bdb85a739518bb4cbe1bc6365cd396367cd1  core/hooks/herdr_needs_you.py
- fp:1d365d21eb40d488ba24547082406e8ad70f71d4850480c94b1ad4148ab68a04  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:46a60b5e91ed51c3414df288c27362ffccd554a870516a3536de7ddfa33df506  core/hooks/herdr_needs_you.py
- sha256:16072ca526b9205adcf1cdd26213246052c8caebc8fe3a83fb680314cb6c8086  core/hooks/workflow.py

## Prüfbasis

- base: f234740d07a3af5fb7b90627f848d829db49d950
- blob:6a2b189cf3a358289012431b9677426d654fa575  core/hooks/herdr_needs_you.py
- blob:5f271f31a58221a87c3bea122357632c689072c5  core/hooks/workflow.py
- fp:4610e198083fa07591ca907f0f25bdb85a739518bb4cbe1bc6365cd396367cd1  core/hooks/herdr_needs_you.py
- fp:1d365d21eb40d488ba24547082406e8ad70f71d4850480c94b1ad4148ab68a04  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:46a60b5e91ed51c3414df288c27362ffccd554a870516a3536de7ddfa33df506  core/hooks/herdr_needs_you.py
- sha256:16072ca526b9205adcf1cdd26213246052c8caebc8fe3a83fb680314cb6c8086  core/hooks/workflow.py

## Prüfbasis

- base: f234740d07a3af5fb7b90627f848d829db49d950
- blob:6a2b189cf3a358289012431b9677426d654fa575  core/hooks/herdr_needs_you.py
- blob:5f271f31a58221a87c3bea122357632c689072c5  core/hooks/workflow.py
- fp:4610e198083fa07591ca907f0f25bdb85a739518bb4cbe1bc6365cd396367cd1  core/hooks/herdr_needs_you.py
- fp:1d365d21eb40d488ba24547082406e8ad70f71d4850480c94b1ad4148ab68a04  core/hooks/workflow.py
