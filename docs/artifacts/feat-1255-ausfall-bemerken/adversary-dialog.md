# Adversary Dialog — feat-1255-ausfall-bemerken
Spec: docs/specs/framework/ausfall-bemerken-1255.md
Datum: 2026-12-19 10:15

## Checkliste
- [x] **Input:** SIGTERM, SIGHUP, Strg-C oder reguläres Ende des Dirigenten; `/exit`, `/clear` oder anderes Ende einer Leitstand-Sitzung.
- [x] **Output:** Labels nach der Tabelle im Label-Vertrag.
- [x] **Side effects:** höchstens ein `hc label`-Aufruf je Ereignis; keine Ausgabe der Hooks.
- [x] **AC-1:** Given ein Dirigent führt `<Repo>#<Epic>` und Label `openspec.dirigent` steht / When das Programm per SIGTERM oder SIGHUP beendet wird / Then bleibt `openspec.dirigent` am Terminal stehen
- [x] **AC-2:** Given ein Dirigent führt `<Repo>#<Epic>` / When er regulär endet (Epic fertig) oder per Strg-C unterbrochen wird / Then ist `openspec.dirigent` entfernt
- [x] **AC-3:** Given ein Terminal trägt `openspec.dirigent` ohne laufendes `dirigent_herdr.py` (Vordergrund ist eine Shell) / When ein neuer Dirigent für dasselbe Epic prüft / Then sperrt das alte Label ihn nicht aus
- [x] **AC-4:** Given SessionEnd mit `reason` gleich `prompt_input_exit`, gesetztem `HC_TERMINAL_ID` und vorhandenem `hc` / When der Hook läuft / Then ruft er genau `hc label <Terminal> openspec.rolle=` auf
- [x] **AC-5:** Given SessionEnd mit `reason` gleich `clear` oder einem anderen Grund außer `prompt_input_exit` / When der Hook läuft / Then ruft er `hc` nicht auf und `openspec.rolle` bleibt
- [x] **AC-6:** Given `hc` fehlt, `HC_TERMINAL_ID` ist leer, die Payload ist kaputt oder `hc` schlägt fehl / When der Hook läuft / Then endet er mit Exit 0 ohne Ausgabe
- [x] **AC-7:** Given `hooks/hooks.json` / When man den Block `SessionEnd` liest / Then enthält er `leitstand_ende.py` als weiteren Eintrag neben den bestehenden vier Hooks, und die Datei bleibt gültiges JSON
- [x] **AC-8:** Given `core/agents/leitstand.md` / When man die Rolle liest / Then verlangt sie `openspec.stand=<N>` statt `openspec.epic` und das Leeren von `openspec.rolle` vor dem bewussten Selbstbeenden, und die Cloud-Agent-Kopien sind synchron

## Dialog

### Runde 1
**Adversary:** Dirigent-ACs (AC-1..3) mit Sonde um `main()` (`_hc`/`_schleife` ersetzt, Signal per `os.kill`): normales Ende → setzen+leeren; SIGTERM (SystemExit 143) und SIGHUP (129) → nur setzen; SIGINT → setzen+leeren; Handler danach zurückgesetzt.
Code reference: core/hooks/dirigent_herdr.py:374-393 AC-1/2/3 PROVEN. Findings LOW: F001 unbehandelte Exception lässt Label stehen (passt zur Absturz-Semantik, in Doku erwähnen); F002 Strg-C genau im ersten `_hc`-Aufruf 
Code reference: core/hooks/dirigent_herdr.py:381-382
, sehr schmales Fenster. Verdict: VERIFIED
**Implementierer:** F001/F002 akzeptiert, kein Fix (Absturz-Spur ist gewollt). 

### Runde 2
**Adversary:** Hook (AC-4..8) mit Wegwerf-`hc`, `env -i`: prompt_input_exit → genau `label t1 openspec.rolle=`; clear, leer, `[1]`, `{"reason":5}`, `null`, Müll, ID `-rf`/mit Leerzeichen/Zeilenumbruch → kein Aufruf, Exit 0; 50-MB-Payload ein Aufruf; hängendes `hc` bricht nach 3 s ab (Timeout 5).
Code reference: core/hooks/leitstand_ende.py:26-41
Code reference: core/hooks/herdr_env.py:14 hooks.json gültig, 5 SessionEnd-Einträge (hooks/hooks.json:256-263); leitstand.md nennt openspec.stand und Leeren der Rolle (core/agents/leitstand.md:17-25). AC-4..8 PROVEN. F003 LOW: ohne PyYAML Warnung auf stderr, wie bei Nachbar-Hooks. Verdict: VERIFIED
**Implementierer:** F003 akzeptiert (Umgebungsabhängigkeit, stdout leer, Exit 0).

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`); keine Vorbedingungstabelle.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:37db2a18ab09883a0bb80db5331fe6515ede89a5e991597418b395d0ccaf3fea  core/hooks/dirigent_herdr.py
- sha256:87f14e09fea441a9d628e6cd536e30283f581c4f9afa65e7da6a26c8fbca5d0e  core/hooks/herdr_env.py
- sha256:6f40d45a60dafa8bfc483fdaa49ee6f73e7c412a44ccd470adc3fff779996f7a  core/hooks/leitstand_ende.py

## Prüfbasis

- base: 1b06b79063b44639fe0b884070f02f1cab2b4544
- blob:aec5ab6f28eea60acacdb825652b54b39742c5b1  core/hooks/dirigent_herdr.py
- blob:7db376281dba9c927ccce19161fe144a04ce571a  core/hooks/herdr_env.py
- blob:52241b051d20bb739d0aab6f1a96585cbc1c73fe  core/hooks/leitstand_ende.py
- fp:e27ea435cc87e3882a6d826ae0ac89ead4de6d5abba5ccf5027903c153034b60  core/hooks/dirigent_herdr.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/herdr_env.py
- fp:d4d67cfad78446629680522f30aa7b8b070fe0fcb6526889f8e57771c7d0b0f7  core/hooks/leitstand_ende.py

## Geprüfte Dateien

- sha256:37db2a18ab09883a0bb80db5331fe6515ede89a5e991597418b395d0ccaf3fea  core/hooks/dirigent_herdr.py
- sha256:87f14e09fea441a9d628e6cd536e30283f581c4f9afa65e7da6a26c8fbca5d0e  core/hooks/herdr_env.py
- sha256:6f40d45a60dafa8bfc483fdaa49ee6f73e7c412a44ccd470adc3fff779996f7a  core/hooks/leitstand_ende.py

## Prüfbasis

- base: 1b06b79063b44639fe0b884070f02f1cab2b4544
- blob:aec5ab6f28eea60acacdb825652b54b39742c5b1  core/hooks/dirigent_herdr.py
- blob:7db376281dba9c927ccce19161fe144a04ce571a  core/hooks/herdr_env.py
- blob:52241b051d20bb739d0aab6f1a96585cbc1c73fe  core/hooks/leitstand_ende.py
- fp:e27ea435cc87e3882a6d826ae0ac89ead4de6d5abba5ccf5027903c153034b60  core/hooks/dirigent_herdr.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/herdr_env.py
- fp:d4d67cfad78446629680522f30aa7b8b070fe0fcb6526889f8e57771c7d0b0f7  core/hooks/leitstand_ende.py

## Geprüfte Dateien

- sha256:37db2a18ab09883a0bb80db5331fe6515ede89a5e991597418b395d0ccaf3fea  core/hooks/dirigent_herdr.py
- sha256:87f14e09fea441a9d628e6cd536e30283f581c4f9afa65e7da6a26c8fbca5d0e  core/hooks/herdr_env.py
- sha256:6f40d45a60dafa8bfc483fdaa49ee6f73e7c412a44ccd470adc3fff779996f7a  core/hooks/leitstand_ende.py

## Prüfbasis

- base: 1b06b79063b44639fe0b884070f02f1cab2b4544
- blob:aec5ab6f28eea60acacdb825652b54b39742c5b1  core/hooks/dirigent_herdr.py
- blob:7db376281dba9c927ccce19161fe144a04ce571a  core/hooks/herdr_env.py
- blob:52241b051d20bb739d0aab6f1a96585cbc1c73fe  core/hooks/leitstand_ende.py
- fp:e27ea435cc87e3882a6d826ae0ac89ead4de6d5abba5ccf5027903c153034b60  core/hooks/dirigent_herdr.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/herdr_env.py
- fp:d4d67cfad78446629680522f30aa7b8b070fe0fcb6526889f8e57771c7d0b0f7  core/hooks/leitstand_ende.py
