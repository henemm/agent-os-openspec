# Workflow Management

Manage multiple parallel workflows with isolated state (v3).

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/80-workflow.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Wiedereinstieg (`/80-workflow #<N>`, nach `/clear`)

Zuerst `python3 .claude/hooks/workflow.py resume 42`, Stand in 2 Sätzen inklusive des nächsten Pflicht-Schritts. Andere Argumente (`list`, `status`, `switch <name>` …) laufen wie unten.

## Commands

```bash
python3 .claude/hooks/workflow.py list
python3 .claude/hooks/workflow.py sessions [--json]
python3 .claude/hooks/workflow.py status
python3 .claude/hooks/workflow.py start "feature-name"
python3 .claude/hooks/workflow.py switch "other-feature"
python3 .claude/hooks/workflow.py phase phase4_approved
python3 .claude/hooks/workflow.py set-field spec_file|context_file|github_issue <wert>
python3 .claude/hooks/workflow.py set-field loc_limit_override 500   # test_loc_limit_override für Testcode
python3 .claude/hooks/workflow.py set-affected-files src/auth.py src/login.py
python3 .claude/hooks/workflow.py add-artifact test_output "docs/artifacts/feature/test-red.txt" "Test FAILED: assertion error" phase5_tdd_red
python3 .claude/hooks/workflow.py mark-red "3 tests failed"
python3 .claude/hooks/workflow.py mark-ui-red "UI test assertion"
python3 .claude/hooks/workflow.py write-log success|partial|reverted   # Pflicht vor finish
python3 .claude/hooks/workflow.py override-ambiguous "reason for proceeding"
python3 .claude/hooks/workflow.py finish
python3 .claude/hooks/workflow.py abandon --reason "Analyse-Vorlauf, Umsetzung in FEAT_002 abgeschlossen"
python3 .claude/hooks/workflow.py retro-list | retro [<name>]   # Slash-Command: /90-retro
python3 .claude/hooks/qa_gate.py --run [--checklist <dialog.md>]   # Testlauf, setzt Adversary-Verdict (Hintergrund: "QA Gate")
```

`start` mit Issue-Nummer registriert die Sitzung am Issue (#461); ist dort eine andere registriert, bricht `start` ab und
nennt Sitzung, Ort, Beginn. `workflow.py claim status` (Übersicht), `workflow.py claim nachholen` (nach Offline-Start),
`workflow.py start "feature-name" --uebernehmen` (bewusste Übernahme).

`abandon` für Workflows OHNE Prüfgegenstand (jede Phase vor phase8_complete, etwa nach `no-build`); NICHT den workflow_type umklassifizieren,
um das Gate loszuwerden. Die Begründung ist Pflicht.

### Endzustand der Fußzeile (#550)

`python3 .claude/hooks/workflow.py endstate [#N|name]` gibt die Schlusszeile aus (`✅ Erledigt`, `⏳ Läuft noch` oder `❗ Du`);
`python3 .claude/hooks/workflow.py waiting "<text>"` bzw. `waiting --clear`.

### Auftragsliste (#551)

`python3 .claude/hooks/workflow.py queue add <N...> [--autark] [--note "<Wortlaut>"]`, `queue` (bzw. `queue list`),
`queue done <N>`, `queue clear`, `queue claim` (verwaisten Auftrag übernehmen, #613). Ausgabe `QUEUE=`, `AUTARK=`,
`NEXT=`, bei offenem Auftrag `PROMPT=/00-intake #<NEXT>`.

### Übergabe an eine frische Sitzung (#667)

```bash
python3 .claude/hooks/workflow.py handoff                 # Weg + Startauftrag
python3 .claude/hooks/workflow.py handoff --start         # Herdr: Seitenleiste/Arbeitsbereich, sonst Tab/Split
python3 .claude/hooks/workflow.py handoff --mark cloud    # Start vermerken (nach create_session)
python3 .claude/hooks/workflow.py handoff --same --start  # #763: derselbe Workflow, Seitenleiste
```
Ausgabe `HANDOFF=cloud|herdr|inline|none`, `NEXT=`, Startauftrag zwischen `PROMPT_BEGIN`/`PROMPT_END`; `--start` meldet
`STARTED=yes|no|already`; schon vermerkter Start: `HANDOFF_DONE=<weg>` (#668, keine zweite Sitzung); `--mark` meldet
`MARKED=yes|no`, sonst `WARN=Vermerk fehlgeschlagen (<Typ>)`. Die neue Sitzung (Arbeitsbereich „#M Titel“, #743)
schließt den der Vorgängerin nach Übergabe (⏳).
