# Sitzungssteuerung

Die verbliebenen Befehle von `workflow.py` (Epic #1709: keine Phasen, kein Workflow-Zustand mehr).

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/80-workflow.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Befehle

```bash
python3 .claude/hooks/workflow.py claim <N> [--uebernehmen]     # am Issue eintragen (Konflikt → Exit 1)
python3 .claude/hooks/workflow.py claim status [<N>]            # Einträge am Issue
python3 .claude/hooks/workflow.py claim freigeben [<N>]         # Arbeit beendet, Issue frei
python3 .claude/hooks/workflow.py context                       # Kontextmessung, CONTEXT_HANDOFF=on|off
python3 .claude/hooks/workflow.py melden <rechner>/<terminal> "<Text>"   # Nachricht an eine Sitzung
python3 .claude/hooks/workflow.py close-self                    # eigene Sitzung schließen (zeitversetzt)
```

### Übergabe an eine frische Sitzung (#667)

```bash
python3 .claude/hooks/workflow.py handoff                 # Weg + Startauftrag
python3 .claude/hooks/workflow.py handoff --start         # Herdr: eigener Arbeitsbereich in der Seitenleiste
python3 .claude/hooks/workflow.py handoff --mark cloud    # Start vermerken (nach create_session)
python3 .claude/hooks/workflow.py handoff --same --start  # gleiche Arbeitskopie, frische Sitzung
python3 .claude/hooks/workflow.py handoff --close-prev <terminal>   # Vorgängerin schließen
```
Ausgabe `HANDOFF=cloud|herdr|inline|none`, `NEXT=`, Startauftrag zwischen `PROMPT_BEGIN`/`PROMPT_END`; `--start` meldet
`STARTED=yes|no|already`; schon vermerkter Start: `HANDOFF_DONE=<weg>` (#668, keine zweite Sitzung); `--mark` meldet
`MARKED=yes|no`, sonst `WARN=Vermerk fehlgeschlagen (<Typ>)`. Die neue Sitzung schließt die Vorgängerin nach der Übergabe.
