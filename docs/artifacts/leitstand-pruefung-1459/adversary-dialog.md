# Adversary Dialog — leitstand-pruefung-1459
Spec: docs/specs/fast/leitstand-pruefung-1459.md
Datum: 2026-12-22 21:23

## Checkliste
- [x] **AC-1:** Given eine Leitstand-Antwort, die ein Terminal als wartend nennt / When dessen Status nicht mehr wartend ist / Then hält der Stop-Hook die Antwort mit „wartet nicht mehr“ an.
- [x] **AC-2:** Given dieselbe Antwort / When das Terminal noch wartet, der Status unlesbar ist oder die Rolle nicht `leitstand` ist / Then passiert nichts.

## Dialog

### Runde 1
**Adversary:** AC-1 prüfen: Ein lesbarer Status außerhalb von {blocked, waiting} muss die Antwort anhalten. F001 (LOW, edge_case): `wartend_genannt` nimmt alle Adressen einer Warte-Zeile; „❗ Du: t13m wartet; t5x ist fertig“ kann für t5x einen Fehlalarm auslösen.
**Implementierer:** Nicht wartender Status führt über `block()` zu Exit 2 mit „wartet nicht mehr, Hinweis streichen“ (Code reference: core/hooks/leitstand_warte_hinweis.py:99); Tests `test_ac1_*` grün (11 passed). F001: Schaden begrenzt, die Antwort wird einmal angehalten, `stop_hook_active` gibt sie danach frei; widerspricht dem Spec-Wortlaut nicht, kein Fix nötig.

### Runde 2
**Adversary:** AC-2 und Fail-open: noch wartend, Status unlesbar, hc hängt oder scheitert, Rolle nicht leitstand, stop_hook_active, Registrierung.
**Implementierer:** (noch wartend: keine Blockade), :36-43 (timeout 3 s, Ausnahme ergibt None, fail-open), :55-60 (Rolle/Umgebung), :90 (stop_hook_active), :105-111 (Fehler außerhalb main). 
Code reference: core/hooks/leitstand_warte_hinweis.py:94
Code reference: core/hooks/leitstand_warte_hinweis.py:99
Randfälle direkt geprüft: `host/t13m` erkannt, „test1“ trifft nicht. Registriert in hooks/hooks.json und .claude/settings.json (timeout 15).

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`).

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:15c3f2db2486ddcf9502fb05a94440af0232f2ba06a7848fcca5ae8cc74553cf  core/hooks/leitstand_warte_hinweis.py

## Prüfbasis

- base: 2ce41173a715ab1774deb4adedf5a7fc957aff90
- blob:d040559d134f460573d7d2ee3a053b69885d21b0  core/hooks/leitstand_warte_hinweis.py
- fp:f16ce8aa8c690cec6d4887001b6ed18a600d0d41e2f476ec83bec2d837fbdfa3  core/hooks/leitstand_warte_hinweis.py
