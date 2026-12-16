# Context: volllauf-sperre-1033

## Request Summary
Volläufe auf demselben Linux-Server laufen nacheinander, über Projekte hinweg (Anlass: henemm/gregor_zwanzig#3884).

## Related Files
| File | Relevance |
|------|-----------|
| `core/hooks/qa_gate.py` | `_run_mode` startet `qa_gate.test_command`, Zeitgrenze `run_timeout` |
| `core/hooks/workflow.py` | `cmd_waiting` zeigt das Warten in Workflow und herdr-Seitenleiste |
| `tests/conftest.py` | einziger gemeinsamer Punkt der direkt gestarteten Volläufe dieses Repos |
| `config.yaml` | Abschnitt `qa_gate` |

## Analyse
- **Ursache (gemessen):** zwei Volläufe gleichzeitig auf 4 Kernen und 8 GB; Last über 100, Auslagerung voll. Ohne Nachbar grün.
- **Startwege:** Gregor über `qa_gate.py --run` und direkt; dieses Repo nur direkt (`test_command` leer, `pytest tests/ -n 4`).
- **Alternativen:** (a) `flock` in `test_command`: Wartezeit zählte gegen `run_timeout` und ergäbe BROKEN, direkte Läufe unberührt. (b) Zeitgrenze der Tests anheben: behebt Speichernot nicht. (c) Alle `qa_gate`-Läufe sperren: kurze Läufe (Website-Bau, Infra) warteten 35 Minuten. Gewählt: Opt-in-Sperre im Gate und in pytest.
- **Sperrart:** `fcntl.lockf` gehört genau dem Prozess: Der Kernel gibt sie bei jedem Prozessende frei, geforkte Kinder erben sie nicht. Keine Sperrdatei als Zustand, also keine verwaiste Sperre.
- Keine frühere Entscheidung kippt; #879 (Mac-Sperren in Projektskripten) bleibt offen.
