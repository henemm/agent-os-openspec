# Gestrichene Tests (#828)

Regel aus #817: Wortlaut bleibt nur, wenn er (a) wörtlich beim PO ankommt oder (b) von Code
gelesen wird. Die folgenden zwei Tests prüften ausschließlich Prosa-Überschriften, die keins
von beidem sind.

| Test | Datei | Begründung |
|------|-------|------------|
| `test_architektur_has_moved_sections` | `tests/test_claude_md_slim_580.py` | Prüfte 15 Prosa-Überschriften in `docs/architektur.md` („Hook-Architektur“, „Wichtige Dateien“, „Agent-Kaskaden“-Umfeld …), die #580 aus CLAUDE.md dorthin verschoben hat. AC #580 ist erfüllt; die Überschriften sind Nachschlage-Prosa, kein Code liest sie, kein Ausgabeblock an den PO. Die Schnittstelle (CLAUDE.md verweist auf `docs/architektur.md`, die Datei existiert) sichert weiter `test_claude_md_links_architektur`. Spec: „gestrichen (AC #580 erfüllt …)“. |
| `test_anchor_headings_kept` | `tests/test_commands_slim_678.py` | Prüfte feste Überschriften (`### Step 2b` in 20-analyse, `## Common Mistakes` in 40-tdd-red, `## Step 4` in 70-deploy) und den Satz „b) Fachlicher Befund“. Ersetzt durch den generischen Querverweis-Test `tests/test_commands_slim_677.py::test_step_cross_references_resolve`: jeder Verweis `/<befehl>` Step <X> in `core/commands/`, `core/agents/`, `docs/befehle/` muss auf eine Überschrift `Step <X>` bzw. `<X>.` in `core/commands/<befehl>.md` auflösen. Damit bleiben `Step 2b` (20-analyse) und `Step 4` (70-deploy) gesichert, weil auf sie verwiesen wird (Schnittstellenprobe: beide entfernt → rot). „Common Mistakes“ und „b) Fachlicher Befund“ hat kein Verweis zum Ziel; sie entfallen. Spec: „678-Funktion gestrichen“. |

Ebenfalls ersetzt (nicht ersatzlos gestrichen): `tests/test_commands_slim_677.py::test_anchor_headings_kept`
wurde zu `test_step_cross_references_resolve` umgebaut (feste Liste `### Step 3b`, `### 1a.`,
`### 2. Score präsentieren`, Reihenfolge Bug-Abschnitt/Score entfallen, kein Verweis zeigt darauf).

Kein gestrichener Test sicherte eine Schnittstelle ohne Ersatz.
