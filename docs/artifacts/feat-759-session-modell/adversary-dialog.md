# Adversary Dialog — feat-759-session-modell
Spec: docs/specs/feat-759-session-modell.md
Datum: 2026-12-06 12:05

## Checkliste
- [x] **Input:** `autonomy.session_model` in `config.yaml`; Auftrag mit nächstem Befehl und `intake_score` des Workflows
- [x] **Output:** `handoff --start` und `handoff --same --start` starten die Folgesitzung mit `claude --model <Modell>`, wenn ein gültiges Modell zugeordnet ist, sonst wie bisher; der Token-Report weist das Modell je Sitzung aus
- [x] **Side effects:** Log-Zeile bei verworfenem (ungültigem) Modellnamen; sonst keine
- [x] **AC-1:** Given `autonomy.session_model.default: sonnet` und ein Fake-herdr / When `handoff --start` läuft / Then enthält die Befehlszeile des `pane run` `exec claude --model sonnet` vor dem Startauftrag und die Ausgabe meldet `STARTED=yes`
- [x] **AC-2:** Given `deep: opus`, `default: sonnet`, Workflow mit `intake_score` Stufe 4-6 / When `handoff --same --start` mit nächstem Befehl `/20-analyse` oder `/30-write-spec` läuft / Then startet die Sitzung mit `--model opus`
- [x] **AC-3:** Given dieselbe Config / When die Stufe 0 oder 1-3 ist oder der nächste Befehl `/00-intake`, `/10-context`, `/40-tdd-red`, `/50-implement`, `/60-validate` lautet, oder `cmd_handoff` das nächste Auftrags-Issue startet / Then startet die Sitzung mit `--model sonnet`
- [x] **AC-4:** Given nur `default` ist gesetzt bzw. nur `deep` / When Start in tiefer bzw. anderer Phase / Then gilt `default` überall, bzw. `deep` nur in den tiefen Phasen und sonst kein `--model`
- [x] **AC-5:** Given Modellwert leer, nur Leerzeichen, Nicht-String (Zahl, Liste, Mapping), zu lang oder mit Sonderzeichen/Shell-Metazeichen (`; rm -rf`, `$(x)`, Leerzeichen, Anführungszeichen) / When ein Start läuft / Then enthält die Befehlszeile kein `--model`, der Start erfolgt trotzdem (`STARTED=yes`, Exit 0), und die Metazeichen werden nie ausgeführt
- [x] **AC-6:** Given `config.yaml` ohne `session_model`, mit `session_model: false`, unlesbar oder kaputt / When ein Start läuft / Then ist die Befehlszeile identisch zu 4.38.0 (ohne `--model`), und `start_session` ohne `model`-Argument baut den alten Befehl
- [x] **AC-7:** Given ein gültiger Name mit Punkt, Bindestrich oder Ziffern (volle Modell-ID) / When der Start läuft / Then wird er unverändert, per `shlex.quote` gesichert, übernommen
- [x] **AC-8:** Given Token-Verlauf mit Assistent-Nachrichten verschiedener `message.model` und eine ohne Modell / When `scripts/token_report.py` läuft / Then weist der Report einen Block „Modell“ mit Tokens je Modell aus (fehlendes Modell als „unbekannt“), und die bisherigen Summen bleiben unverändert
- [x] **AC-9:** Given die Doku `docs/modell-je-sitzung.md` und der Beispielblock in `config.yaml` / When sie gelesen werden / Then nennen sie die Zuordnung (`default`, `deep`, Stufe 4-6, `/20-analyse`, `/30-write-spec`), die Abschaltung, die Aliasse, den Cloud-Hinweis; der Block in `config.yaml` ist auskommentiert, sodass das Standardverhalten unverändert bleibt
- [x] **AC-10:** Given ohne herdr, Cloud oder Weg `inline` / When `handoff --start` läuft / Then wird kein herdr-Aufruf gemacht und die Ausgabe ist gegenüber 4.38.0 unverändert
- [x] **AC-11:** Given die Versionsdateien / When gelesen / Then stehen `.claude-plugin/plugin.json`, die Versionszeile in `CLAUDE.md` und ein CHANGELOG-Eintrag auf 4.39.0

## Dialog

### Runde 1
**Adversary:** Beweise je Punkt gefordert, Gegenprobe per direktem Aufruf von `_model_arg` und `_session_model` (trusted_config gemockt).

Confirmation:
  AC: Input
  Code reference: core/hooks/workflow.py:6961
  Evidence: `_session_model` liest `autonomy.session_model` ueber `trusted_config()`, nutzt `_score_stage(intake_score)` und den ersten Token von `nxt`.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/herdr_bridge.py:901
  Evidence: Befehl `exec claude {_model_arg(model)}{quote(prompt)}`; beide Aufrufer reichen `model=` durch (core/hooks/workflow.py:7008, core/hooks/workflow.py:7138). Token-Report-Block siehe AC-8.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/herdr_bridge.py:861
  Evidence: `_model_arg` ruft `_pp_log` (herdr_bridge.py:473) nur im Verwerfungsfall und loggt nur den Typ, nie den Wert (kein Log-Injection/Secret-Leck).
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/herdr_bridge.py:901
  Evidence: Probe `_model_arg("sonnet")` = `--model sonnet `; Test test_start_passes_model_to_claude gruen.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:6975
  Evidence: Probe: Score 5, `/20-analyse` und `/30-write-spec foo` -> opus; Stufe 2 -> sonnet.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:7138
  Evidence: `cmd_handoff` ruft `_session_model(None, None)` -> Stufe None, Befehl "" -> default; Probe `/50-implement` bei Score 5 -> sonnet; data=None/{} -> sonnet.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:6976
  Evidence: `"deep" in mapping` nur in tiefer Phase; sonst `mapping.get("default")` (None wenn nur deep gesetzt) -> kein `--model`.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/herdr_bridge.py:866
  Evidence: `re.fullmatch` auf `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`. Probe verworfen: "sonnet\n", "", "a;b", "$(x)", 5, ["a"], 65 Zeichen, "-rf", "a b". Ein Name kann nie mit `-` beginnen (keine Option-Injection), `shlex.quote` zusaetzlich.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:6968
  Evidence: Probe: Block fehlt/`false`/Liste/`autonomy: None`/Config None -> None; gesamter Rumpf in try/except; Default `model=None` ergibt exakt den alten Befehl.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/herdr_bridge.py:867
  Evidence: `claude-opus-4.5` -> `--model claude-opus-4.5 ` (Quote ist No-op fuer gueltige Zeichen).
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: scripts/token_report.py:165
  Evidence: `collect_models` aggregiert je `message.model`, fehlend -> "unbekannt" (scripts/token_report.py:60, scripts/token_report.py:83); `collect` ist nur in `_filtered` refaktoriert, Zaehllogik unveraendert; Test gruen, Block erscheint nur wenn `models` nicht leer (scripts/token_report.py:332).
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: config.yaml:462
  Evidence: Beispielblock auskommentiert; docs/modell-je-sitzung.md nennt default/deep, Stufe 4-6, Befehle, Abschaltung, Aliasse, Cloud.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/workflow.py:7134
  Evidence: Der Modellparameter wird nur im herdr-Zweig (`route == "herdr"`) gebildet; inline/Cloud ruft `start_session` nicht auf. Tests 743/694/696 gruen (89 passed).
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: .claude-plugin/plugin.json:3
  Evidence: plugin.json, CLAUDE.md:5 und CHANGELOG.md:10 stehen auf 4.39.0.
  Status: CONFIRMED

**Implementierer:** (nicht beteiligt, Kontextisolation)

### Runde 2
**Adversary:** Gezielter Bruchversuch an Randfaellen.

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:6976
  Description: Ist `deep` gesetzt, aber leer/ungueltig (`deep:` ohne Wert = None), liefert `_session_model` in tiefer Phase `mapping.get("deep")` = None, also gar kein `--model`, obwohl `default` gesetzt ist (Probe: deep None -> None).
  Spec requirement: AC-5/AC-4 — ungueltiger Wert fuehrt zu Start ohne `--model`; Spec schweigt, ob auf `default` zurueckgefallen wird.
  Conflict: Spec-konform lesbar (ungueltig = kein --model), aber ein Tippfehler in `deep` laesst die teure Spec-Sitzung auf dem Konto-Standardmodell laufen statt auf `default`. Kein Abbruch, kein Sicherheitsproblem.
  Remediation: Optional bei ungueltigem `deep` auf `default` zurueckfallen. Nicht blockierend.

Finding:
  ID: F002
  Severity: LOW
  Category: spec_violation
  Code reference: scripts/token_report.py:333
  Description: Block "Modell" ist ein globaler Aggregat je Modell, nicht je Sitzung/Issue gruppiert.
  Spec requirement: Spec Abschnitt 4 — "je Sitzung/Issue wo der Report schon gruppiert"; AC-8 fordert nur "Tokens je Modell".
  Conflict: Nur Abweichung von der weicheren Formulierung im Abschnitt; AC-8 ist erfuellt.
  Remediation: Optional spaeter je Issue aufschluesseln.

Weitere Versuche ohne Befund: Shell-Injection (alle Metazeichen verworfen, kein Newline-Bypass durch fullmatch), Option-Injection (`-rf`), Rueckwaertskompatibilitaet (`start_session` ohne model, Tests 743/694/696 gruen), `_session_model(None, None)` und `_score_stage` mit None/String-Score, kaputte Config (try/except), py_compile ok.

**Implementierer:** (nicht beteiligt)

## Herkunft der Vorbedingungen

Kein Sprachprofil konfiguriert (`precondition_origins.default_lang`). Kein Feld mit einer Schreibstelle betroffen; `intake_score` wird nur gelesen (Schreibstelle `start --score`, #620).

## Verdict

VERDICT: VERIFIED
Alle 14 Punkte belegt; zwei LOW-Befunde (F001 deep-Fallback, F002 Report nicht je Issue) sind nicht blockierend. Tests: Zielgruppe 89 passed, 0 failed.

## Geprüfte Dateien

- sha256:1b6b806bcab220e708999701836c84b3996c71230ed0b8dd3bfd2774aa5331fb  .claude-plugin/plugin.json
- sha256:92bfd93ec7398a69d98387d902bb5206e95c3c9c406ef46d79328aa92596538b  config.yaml
- sha256:5e2a55e4f432776e5b637f52016d52b6bed8ef3dace55b3505589ec84737ff8a  core/hooks/herdr_bridge.py
- sha256:090b0f91b9141da175490cc31bf43024b1be64276fa4ba36ae4254490178e0a6  core/hooks/workflow.py
- sha256:32fefbe362f507791f87e0b4eccd500cade89b87468845f20dda4aa0d45879e5  scripts/token_report.py

## Prüfbasis

- base: 3b1e501567da1d653b3ca5529093baff8c3b3c6d
- blob:cb9ff643d2832e39c762d2977fa194084d68829c  .claude-plugin/plugin.json
- blob:24d38c0260ebe4ee40ce573d34f0bf37cd871c73  config.yaml
- blob:a94a1fe8c796622a4ab276ecdb329372c5a855f7  core/hooks/herdr_bridge.py
- blob:7fd8bf9bcdc99a5245ce7ba371d75e0d4b13eb54  core/hooks/workflow.py
- blob:d0b9fcc9e56bdaaf3e9efc095dd2c7c82ddebd0f  scripts/token_report.py
- fp:2b2cdb4ea0ed2b127e166e10dacf9a45446d4805fb0f8ea5783d4a47aef7f070  .claude-plugin/plugin.json
- fp:e9613481eb65e8fd8387f7d7eb833c7e32c2e355e23193faf6f1df47a76fa2d0  config.yaml
- fp:4077fc2ca866f61144e2532bf2315cb8e906e387844800c73cafb0cd441d6c1b  core/hooks/herdr_bridge.py
- fp:a2d6a1f5422cf625a2345d74399233a691890c4197e75ac155eb78b562d36105  core/hooks/workflow.py
- fp:e75422d2f3837517e9b51f58fb1710bd1d3bd97c55010c2ae1bee2c9921a4620  scripts/token_report.py

## Geprüfte Dateien

- sha256:1b6b806bcab220e708999701836c84b3996c71230ed0b8dd3bfd2774aa5331fb  .claude-plugin/plugin.json
- sha256:92bfd93ec7398a69d98387d902bb5206e95c3c9c406ef46d79328aa92596538b  config.yaml
- sha256:5e2a55e4f432776e5b637f52016d52b6bed8ef3dace55b3505589ec84737ff8a  core/hooks/herdr_bridge.py
- sha256:090b0f91b9141da175490cc31bf43024b1be64276fa4ba36ae4254490178e0a6  core/hooks/workflow.py
- sha256:32fefbe362f507791f87e0b4eccd500cade89b87468845f20dda4aa0d45879e5  scripts/token_report.py

## Prüfbasis

- base: 3b1e501567da1d653b3ca5529093baff8c3b3c6d
- blob:cb9ff643d2832e39c762d2977fa194084d68829c  .claude-plugin/plugin.json
- blob:24d38c0260ebe4ee40ce573d34f0bf37cd871c73  config.yaml
- blob:a94a1fe8c796622a4ab276ecdb329372c5a855f7  core/hooks/herdr_bridge.py
- blob:7fd8bf9bcdc99a5245ce7ba371d75e0d4b13eb54  core/hooks/workflow.py
- blob:d0b9fcc9e56bdaaf3e9efc095dd2c7c82ddebd0f  scripts/token_report.py
- fp:2b2cdb4ea0ed2b127e166e10dacf9a45446d4805fb0f8ea5783d4a47aef7f070  .claude-plugin/plugin.json
- fp:e9613481eb65e8fd8387f7d7eb833c7e32c2e355e23193faf6f1df47a76fa2d0  config.yaml
- fp:4077fc2ca866f61144e2532bf2315cb8e906e387844800c73cafb0cd441d6c1b  core/hooks/herdr_bridge.py
- fp:a2d6a1f5422cf625a2345d74399233a691890c4197e75ac155eb78b562d36105  core/hooks/workflow.py
- fp:e75422d2f3837517e9b51f58fb1710bd1d3bd97c55010c2ae1bee2c9921a4620  scripts/token_report.py
