# Context: feat-1048-worktree-pflicht-abschaltbar (#1048)

## Request Summary
Projekt-Einstellung `worktree: required: false` schaltet die Worktree-Pflicht ab; Standard bleibt an,
nur ausdrückliches `false` wirkt, unlesbare Konfiguration lässt den Schutz an.

## Related Files
| Datei | Bedeutung |
|---|---|
| core/hooks/session_singleton_guard.py (`_do_guard`, ab Z. 738) | Sperrt schreibende Werkzeuge im Hauptordner; Ausnahmen Cloud, Worktree, kein Git, EnterWorktree, sync-main, workflow.py-Verwaltung, Override. Hier der Schalter + Meldungstext |
| core/hooks/hook_utils.py (`framework_disabled`, ca. Z. 2475) | Vorbild für die Schalter-Auswertung; Kommentar sagt: Worktree-Schutz bleibt auch bei Framework-aus an |
| core/hooks/config_loader.py (`PLUGIN_CONFIG_KEYS`, Z. 41) | Neuer Block `worktree` muss dort stehen, sonst zählt eine `config.yaml` mit nur diesem Block nicht |
| core/hooks/session_banner.py (`main`) | Sichtbarer Hinweis beim Start; steigt bei Framework-aus früh aus, der Hinweis muss trotzdem erscheinen |
| tests/test_session_singleton_guard.py | Testmuster für den Guard (`_hermetic_guard`) |
| docs/WORKFLOW_GUIDE.md (Abschnitt Konfiguration, ca. Z. 504) | Doku der Einstellung |

## Dependencies
- Upstream: `config_loader.load_config()` (openspec.yaml, settings.local.json), `hooks/hooks.json` ruft den Guard.
- Downstream: alle konsumierenden Projekte; ohne Eintrag keine Verhaltensänderung.

## Was ohne Worktree je Sitzung getrennt ist
- Aktiver Workflow: seit #1031 (geschlossen) eigener Zeiger je Sitzung im Hauptordner.
- Stop-Lock: eine Datei je Ordner, gilt dann für alle Sitzungen im Hauptordner.
- Arbeitsdateien und Git-Stand: nicht getrennt (bewusst in Kauf genommen, Hinweis beim Start).
- `worktree_write_guard.py` bleibt unverändert.

## Risks
- Schutz-Schalter, den eine Sitzung selbst setzen könnte: prüfen, ob openspec.yaml gegen Sitzungs-Änderungen geschützt ist.
- Override-Token bleibt unberührt; Cloud-/Kein-Git-Ausnahmen bleiben.
- Weitere Stellen, die einen Worktree stillschweigend voraussetzen (z. B. Auslieferung, sync-main, Banner-Nachziehen) in der Analyse prüfen.
- Konfiguration wird bei jedem schreibenden Werkzeugaufruf im Hauptordner gelesen (Kosten gering, nur dort).

## Analysis

**Typ:** Feature. **Risiko:** mittel (Schutz-Gate in allen konsumierenden Projekten; ohne Eintrag kein Verhaltenswechsel).

### Ansatz
Neue Funktion `worktree_required(cwd)` in `hook_utils.py` neben `framework_disabled()`:
- liest nur die Projekt-Config-Datei (`config_loader.find_config_file`), **nicht** `load_config()`:
  `settings.local.json` wird dort darübergemischt (`config_loader.py:431`), liegt nicht im Repo und ist per Bash
  nicht geschützt; eine Sitzung könnte den Schutz sonst selbst abschalten.
- `False` nur bei `worktree.required is False` **und** Git-Wurzel des `cwd` = Projekt-Wurzel
  (sonst gäbe `false` in Projekt A auch den Hauptordner von Repo B frei).
- jeder Fehler → `True` (Pflicht bleibt).

Verworfen: Schalter über `load_config()` (einfacher, aber lokal selbst setzbar);
kein Schalter (Projekte mit Hauptordner-Ablauf bleiben ausgesperrt).

### Dateien
| Datei | Änderung | LoC |
|---|---|---|
| core/hooks/hook_utils.py | `worktree_required()` | ~25 |
| core/hooks/session_singleton_guard.py | Ausstieg vor Override-Prüfung; Meldung nennt Einstellung (nur der Projektinhaber setzt sie) | ~10 |
| core/hooks/config_loader.py | `worktree` in `PLUGIN_CONFIG_KEYS` | 1 |
| core/hooks/session_banner.py | Starthinweis, auch bei Framework-aus | ~20 |
| docs/WORKFLOW_GUIDE.md, CHANGELOG.md, plugin.json | Doku, Version | - |

### Risiken ohne Worktree (Hinweis und Doku, keine neue Mechanik)
- `scripts/ship.py:524` schaltet den gemeinsamen Ordner auf den Feature-Zweig; parallele Sitzungen committen dann dorthin.
- Stop-Lock gilt für alle Sitzungen im Hauptordner.
- LoC-Gate zählt auch fremde offene Änderungen.
- Aktiver Workflow ist seit #1031 je Sitzung getrennt.

### Tests
1. ohne Eintrag / `true` / `"false"` / `0` / leer / kaputtes YAML → gesperrt
2. `false` → Edit und Bash im Hauptordner und Unterordnern frei
3. `false` nur in `settings.local.json` oder nur in der Worktree-Kopie → gesperrt
4. `cwd` in fremdem Repo → gesperrt
5. nur `config.yaml` mit `worktree`-Block → wirkt
6. Hinweis beim Start (auch Framework aus), keiner im Standardfall; Meldung nennt Einstellung
