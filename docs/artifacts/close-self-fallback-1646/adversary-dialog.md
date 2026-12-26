# Adversary Dialog — close-self-fallback-1646
Spec: docs/specs/fast/close-self-fallback-1646.md
Datum: 2026-12-26 00:48

## Checkliste
- [x] **AC-1:** Scheitert `space.close` (Ausgabe `no space`, Exit 1), führt die Shell-Zeile `hc kill <Terminal>` aus.
- [x] **AC-2:** Der Fehlschlag steht samt Befehl und Fehlerausgabe in der Logdatei, nicht nur in `/dev/null`.
- [x] **AC-3:** Gelingt `space.close` (Exit 0), wird `hc kill` nicht aufgerufen und nichts geloggt.
- [x] **AC-4:** Die bestehenden Tests zu close-self (#1574, #1382, #1214) bleiben grün.

## Dialog

### Runde 1
**Adversary:** Versucht zu brechen: Terminal mit Anführungszeichen, Leerzeichen, `;` und `$(touch PWN)`; Fehlerausgabe mit `%s`, `"q"`, `$HOME`, Backtick; Log unschreibbar; art != space-close. Suite 78 passed (AC-4, tests/test_close_self_1574.py:95 und :112).
**Implementierer:** Beweise: AC-1 `hc kill` erhält das Terminal unverändert, keine Injektion. AC-2 Logzeile mit Zeit, Befehl, Fehlerausgabe wörtlich, Rückfall. AC-3 bei Exit 0 weder `hc kill` noch Log. Unschreibbares Log: `hc kill` läuft trotzdem.

Code reference: core/hooks/selbst_schliessen.py:58
Code reference: core/hooks/selbst_schliessen.py:55
Code reference: core/hooks/selbst_schliessen.py:83
Code reference: tests/test_close_self_1574.py:95

### Runde 2
**Adversary:** Neue Winkel: (a) main() ohne --dry-run Ende-zu-Ende mit Fake-herdr-app/hc und eigenem HOME, (b) --same, (c) herdr-app fehlt (Exit 127), (d) mehrzeilige Fehlerausgabe.
**Implementierer:** Alle Winkel halten: Log unter HOME/.claude/close-self.log, Verzögerung und Abkopplung funktionieren, --same ohne Log und ohne herdr-app, Exit 127 führt zu hc kill plus Log, mehrzeilige Ausgabe wörtlich im Log.

Code reference: core/hooks/selbst_schliessen.py:82
Code reference: core/hooks/selbst_schliessen.py:83

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

VERDICT: VERIFIED — 2 Runden, niedriges Restrisiko (Risiko-Einstufung hoch wegen Hook-Datei; alle Punkte mit laufenden Befehlen belegt).

## Geprüfte Dateien

- sha256:ea4c9773192e77eb051e53e000ad504bf4db9095d2b7f5bf6e7a28c2f43e8d21  core/hooks/selbst_schliessen.py
- sha256:a8530c6661e233306df69d9573dfd448b411eb166d44fa58bafb2950f816ba5f  tests/test_close_self_1574.py

## Prüfbasis

- base: b615c6924d4c8551e31a25b81bce7f74f293496a
- blob:56dc70578d82aab803f31999488d6ac4eb38956a  core/hooks/selbst_schliessen.py
- blob:8ecd3137c77b5a801669f6baf98aa6804408546f  tests/test_close_self_1574.py
- fp:fd46612b5e543a720a22966cc339d12e45f5dce857bf80251487cfe969d8cad1  core/hooks/selbst_schliessen.py
- fp:d28f684504b1d24318b12da5ca3d15c5265ee2d0b1dd185bfa9aa7d6723f3f09  tests/test_close_self_1574.py

## Geprüfte Dateien

- sha256:ea4c9773192e77eb051e53e000ad504bf4db9095d2b7f5bf6e7a28c2f43e8d21  core/hooks/selbst_schliessen.py
- sha256:a8530c6661e233306df69d9573dfd448b411eb166d44fa58bafb2950f816ba5f  tests/test_close_self_1574.py

## Prüfbasis

- base: b615c6924d4c8551e31a25b81bce7f74f293496a
- blob:56dc70578d82aab803f31999488d6ac4eb38956a  core/hooks/selbst_schliessen.py
- blob:8ecd3137c77b5a801669f6baf98aa6804408546f  tests/test_close_self_1574.py
- fp:fd46612b5e543a720a22966cc339d12e45f5dce857bf80251487cfe969d8cad1  core/hooks/selbst_schliessen.py
- fp:d28f684504b1d24318b12da5ca3d15c5265ee2d0b1dd185bfa9aa7d6723f3f09  tests/test_close_self_1574.py

## Geprüfte Dateien

- sha256:ea4c9773192e77eb051e53e000ad504bf4db9095d2b7f5bf6e7a28c2f43e8d21  core/hooks/selbst_schliessen.py
- sha256:a8530c6661e233306df69d9573dfd448b411eb166d44fa58bafb2950f816ba5f  tests/test_close_self_1574.py

## Prüfbasis

- base: b615c6924d4c8551e31a25b81bce7f74f293496a
- blob:56dc70578d82aab803f31999488d6ac4eb38956a  core/hooks/selbst_schliessen.py
- blob:8ecd3137c77b5a801669f6baf98aa6804408546f  tests/test_close_self_1574.py
- fp:fd46612b5e543a720a22966cc339d12e45f5dce857bf80251487cfe969d8cad1  core/hooks/selbst_schliessen.py
- fp:d28f684504b1d24318b12da5ca3d15c5265ee2d0b1dd185bfa9aa7d6723f3f09  tests/test_close_self_1574.py

## Geprüfte Dateien

- sha256:f0d07b10ba60784e5bb2025a24b477cb0fe01ad61eabe370384d43c3d0161418  core/hooks/selbst_schliessen.py
- sha256:a8530c6661e233306df69d9573dfd448b411eb166d44fa58bafb2950f816ba5f  tests/test_close_self_1574.py

## Prüfbasis

- base: b615c6924d4c8551e31a25b81bce7f74f293496a
- blob:146b8d05b12d88618e65044a6330280a3916ea4e  core/hooks/selbst_schliessen.py
- blob:8ecd3137c77b5a801669f6baf98aa6804408546f  tests/test_close_self_1574.py
- fp:727357b68c4108a9589eb3747fb01b0defe927122a89febe105fbc9bdb338e0d  core/hooks/selbst_schliessen.py
- fp:d28f684504b1d24318b12da5ca3d15c5265ee2d0b1dd185bfa9aa7d6723f3f09  tests/test_close_self_1574.py
