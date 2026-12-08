# Mini-Spec: Validierung ohne Doppelarbeit zum Adversary (#795)

Issue: #795 · Epic: #734 · Weg: Fast Track

## Befund (Messung 08.12.2026, Server-Transcripts, `general-purpose` seit 01.11.)

- 54 Läufe, 5,16 Mio. Neu-Tokens. Davon ca. 4,6 Mio. aus der alten Vierer-Prüfung (SPEC COMPLIANCE,
  SCOPE CHECK, REGRESSION CHECK, TEST CHECK), die #742 (4.39.0, 06.12.) bereits abgeschaltet hat.
- Seit 4.39.0 bleibt der Haiku-Prüfer „SPEC UND SCOPE CHECK“: 7 Läufe, 0,56 Mio., 65–90k je Issue.
  Er liest Spec und Diff neu und urteilt je AC, obwohl der Adversary-Dialog jedes AC der Spec abhakt,
  an den Dateistand gebunden ist und `/60-validate` genau das als Voraussetzung prüft
  (`adversary_dialog.py validate`). Den Umfang (LoC) begrenzt schon der Scope-Guard im Edit-Gate.
- Der Hauptkontext wiederholt danach `qa_gate.py --run`, obwohl der Adversary denselben Lauf schon
  gestempelt hat (`qa_run_stamp`, an den Code-Stand gebunden).

## Acceptance Criteria

Was ändert sich (Überschrift nachträglich auf das vom Edit-Gate verlangte Format gebracht, Inhalt unverändert):

- **AC-1:** Neuer Unterbefehl `workflow.py qa-stamp` (Auskunft, kein Gate, Exit immer 0) gibt genau eine
  Zeile `QA_STAMP=ok`, wenn der Stempel des aktiven Workflows grün ist und zum aktuellen Code-Stand und
  Testbefehl passt (dieselbe Prüfung wie `qa_run_stamp_problem`, aber unabhängig vom Schalter
  `qa_gate.require_run`). Sonst `QA_STAMP=stale` plus Zeile `REASON=<Grund>`, oder `QA_STAMP=none`
  (kein aktiver Workflow, kein Stempel, kein `qa_gate.test_command`).
- **AC-2:** `/60-validate` Step 1 (slim) startet keinen Teilagenten mehr. Er ruft `workflow.py qa-stamp`;
  nur bei einem anderen Wert als `QA_STAMP=ok` läuft `qa_gate.py --run`. Bei `ok` stammt die Testzahl im
  Bericht aus der Ausgabedatei des Stempels.
- **AC-3:** Umfangsprüfung im Hauptkontext per Regel: `git diff --stat origin/main...HEAD`, verglichen mit
  den Dateien der Spec; Dateien außerhalb der Spec und Überschreitungen (> 5 Dateien / 250 LoC App-Code)
  stehen namentlich im Validation Report. Keine neue Sperre.
- **AC-4:** Die AC-Erfüllung gilt in Step 1 als belegt durch die bestandene Voraussetzung
  (`adversary_dialog.py validate`: jedes AC abgehakt, an den Dateistand gebunden); der Befehl sagt das.
- **AC-5:** `docs/befehle/60-validate.md` beschreibt den neuen schlanken Ablauf; `skills/` neu generiert;
  CHANGELOG und Version (Minor) angehoben.
- **AC-6:** Nachmessung: Kommentar an #795 mit der Messung oben (alt/neu je Issue, Quelle
  Server-Transcripts) vor der Auslieferung; nach den nächsten drei über Fast Track oder Voll
  ausgelieferten Issues ein zweiter Kommentar mit dem Phase-7-Verbrauch je Issue
  (`scripts/token_report.py`), als Erinnerung im Gedächtnis dieser Sitzungsreihe festgehalten.

## Was darf sich nicht ändern

- `VALIDATE_AGENTS=full` (Vierer-Prüfung) bleibt unverändert.
- Weg Direkt: kein Adversary-Stempel nötig; der Direkt-Schritt ruft `qa_gate.py --run` weiter selbst.
  `qa-stamp` ändert keinen Zustand und kein Gate (Commit- und phase8-Prüfung bleiben `qa_run_stamp_problem`).
- Docs-Updater (Step 3), Auto-Fix-Regeln, BROKEN-Pfad unverändert.

## Test-Schritte (automatisiert)

1. Unit-Tests für `qa-stamp`: ok (gültiger Stempel, auch bei `require_run: false`), stale (roter Lauf,
   Code geändert), none (kein Stempel, kein Testbefehl, kein Workflow); Exit 0 in allen Fällen.
2. Text-Tests auf `core/commands/60-validate.md`, slim-Pfad (Step 1): kein `Agent(` mehr (AC-2); nennt
   `qa-stamp` und `qa_gate.py --run` nur für den Fall ungleich `ok` sowie die Ausgabedatei des Stempels als
   Quelle der Testzahl (AC-2); nennt `git diff --stat` und verlangt, Dateien außerhalb der Spec namentlich
   im Report aufzuführen, ohne Sperre (AC-3); verweist auf `adversary_dialog.py validate` als Beleg der
   AC-Erfüllung (AC-4).
3. Text-Tests (AC-5): `docs/befehle/60-validate.md` nennt `qa-stamp`; `skills/60-validate/SKILL.md`
   gleicht dem Generat aus `core/commands/60-validate.md`; CHANGELOG nennt #795; Version in
   `.claude-plugin/plugin.json` ist eine Minor-Erhöhung gegenüber 4.46.x.
4. AC-6 wird nicht per Test, sondern per Kommentar am Issue belegt (Link im Validation Report).

## Inline-Test

- [ ] `tests/test_validate_slim_795.py`
