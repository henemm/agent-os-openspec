# Context: feat-759-session-modell (#759)

## Request Summary
Der Sitzungsstart der Übergabe (`handoff --start`, `handoff --same --start`) soll das Modell
der frischen Hauptsitzung wählen (`claude --model …`): Sonnet als Standard, größeres Modell
nur für Analyse/Spec bei voller Prozess-Stufe. Einstellbar und abschaltbar in `config.yaml`
(`autonomy.session_model`); ohne Einstellung wie bisher. Token-Report weist das Modell aus.

## Related Files
- `core/hooks/herdr_bridge.py:858` `start_session(prompt, cwd, label, workspace, info)`:
  Befehl `exec claude <prompt>` (Zeile ~884), einzige Stelle für herdr-Starts.
- `core/hooks/workflow.py`: Aufrufer `_handoff_same_start` (~6985, hat `data` mit
  `intake_score`, `nxt`) und `cmd_handoff` (~7113, nächstes Auftrags-Issue, kein Score bekannt).
  `_score_stage()` (882) liefert "0" / "1-3" / "4-6" aus `data["intake_score"]` (von `/00-intake`
  per `start --score` bereits gestempelt, #620) — "Intake vermerkt die Einstufung" ist also
  schon erfüllt, kein neuer Vermerk nötig.
- `_handoff_growth_reached` (6345): Muster für Config-Lesen über `trusted_config()`.
- `config.yaml` Abschnitt `autonomy:` (455) — dort kommt `session_model` hinein.
- `scripts/token_report.py`: `_read_file` liest je Assistent-Nachricht `message.usage`;
  `message.model` wird bisher nicht ausgewertet.
- Tests: `tests/test_handoff_workspace_743.py`, `test_handoff_tab_694.py`,
  `test_feat_696_handoff_same.py` (Fake-herdr protokolliert Aufrufe als JSON-Zeilen).

## Existing Patterns
Config-Schalter nur über `trusted_config()`, fail-open, Wirkung nur bei exaktem Literal.
`start_session` wirft nie; Rückgabe (ok, Grund).

## Dependencies / Dependents
`start_session` wird nur von `workflow.py` (2 Stellen) aufgerufen; neuer Parameter optional
(Default None = alter Befehl) → keine Breaking Changes. Cloud-Weg (`create_session` der
Claude-Konto-Cloud) lässt sich vom Hook aus nicht steuern → nur dokumentieren.

## Existing Specs
`docs/specs/feat-743-uebergabe-seitenleiste.md`, `feat-696*` (Übergabe).

## Risks
- Parallel #756 (handoff-cleanup in herdr_bridge.py/workflow.py) und #740 (core/commands):
  Änderung klein halten, andere Funktionen nicht anfassen; vor Commit origin/main prüfen.
- Modellname kommt aus Config und landet in einer Shell-Zeile → strikt validieren
  (`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`, dann `shlex.quote`); ungültig → ohne `--model`.
- Hook-Code = hohes Risiko laut Adversary-Regel.

## Analysis

**Art:** Feature, Hook-Code (hohes Risiko laut Adversary-Regel), aber klein und rückwärtskompatibel.

**Betroffene Dateien**
- MODIFY `core/hooks/herdr_bridge.py` — `start_session(..., model=None)`: validiert (`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`), baut `exec claude --model <q> <prompt>`; ungültig/None → alter Befehl.
- MODIFY `core/hooks/workflow.py` — neue Funktion `_session_model(nxt, data)` (liest `autonomy.session_model` über `trusted_config()`, fail-open, wirft nie); Aufruf an beiden Startstellen (`_handoff_same_start` ~6985, `cmd_handoff` ~7113).
- MODIFY `scripts/token_report.py` — `message.model` je Nachricht mitlesen, Block „Modell“ (Tokens je Modell) ausweisen.
- MODIFY `config.yaml` (auskommentierter Beispielblock), `docs/` (neue Doku der Zuordnung), CHANGELOG, plugin.json (4.39.0).
- CREATE `tests/test_session_model_759.py`.

**Zuordnung (Empfehlung, begründet)**
Config: `autonomy.session_model: {default: <modell>, deep: <modell>}`; Abschnitt fehlt/leer → kein `--model` (Verhalten wie bisher).
- `deep` nur wenn Stufe = `4-6` (volle Prozess-Stufe laut `_score_stage`, aus `intake_score`) UND nächster Befehl `/20-analyse` oder `/30-write-spec` (dort entsteht das Urteil: Architektur, Spec). 
- Alles andere → `default`: Fast Track, 0–3, `/00-intake`, `/10-context`, `/40-tdd-red`, `/50-implement`, `/60-validate`, Deploy (Hauptsitzung koordiniert nur, Teilagenten haben feste Modelle).
- Nächstes Auftrags-Issue (`cmd_handoff`): Score unbekannt, Befehl `/00-intake` → `default`.
- Ist nur `deep` gesetzt, gilt es nur für die tiefen Phasen; nur `default` → überall.
Varianten: (a) ein Modell je Phase (mehr Konfiguration, kein Mehrwert), (b) nur ein globales Modell (verschenkt Qualität in Spec) → gewählt: zwei Stufen.

**Entscheidungen**
- `/00-intake` braucht keine Änderung: `start --score` stempelt `intake_score` bereits (#620); Start liest es.
- Cloud-Weg: vom Hook nicht steuerbar → nur dokumentieren (Modell dort in der Cloud-Sitzungs-Einstellung).
- Modellname wird nur syntaktisch geprüft (Aliasse wie `sonnet`, `opus` und volle IDs), nicht gegen Liste; ein falscher Name wäre ein Startfehler von `claude` — Risiko: Sitzung startet nicht. Gegenmittel: Doku nennt Aliasse; Token-Report/Fake-herdr-Test; kein Online-Check.
- Abschaltung: Block entfernen oder `session_model: false`.

**Risiken**
- Falscher Modellname in Config bricht Folgesitzungen (einmalig durch den PO gesetzt; Doku-Hinweis, Aliasse empfohlen).
- Parallele #740/#756 berühren dieselben Dateien: Diff klein, vor Commit `origin/main` prüfen.
- Shell-Injection über Config: durch Regex + `shlex.quote` abgedeckt, Test dafür.

**Testplan (RED):** Fake-herdr-Befehlszeile enthält `--model sonnet`; `deep` bei Score 4-6 + /20-analyse; `default` sonst; leer/ungültig/Injektion/Nicht-String → ohne `--model`; Block fehlt → identisch zu bisher; Token-Report weist Modell aus.

**Risiko für den PO:** Mittel (Hook-Code, aber fail-open und abschaltbar).
