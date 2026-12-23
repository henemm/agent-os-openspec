# Mini-Spec: Laufende Leitstände bekommen geänderte Regeln automatisch (#1488)

Ein Leitstand trägt seinen Auftrag als Startparameter (`claude --agents '<json>'`). Ändert sich
`core/agents/leitstand.md`, erneuert `plugin_refresh.py` nur die Vorlage auf der Platte (#1368). Laufende
Leitstände behalten den alten Text: `mbp/t13m` (Start 22.12., 06:51 MEZ) hatte noch „Nie Freigabewörter
tippen“ und bat deshalb den PO um `approved`. Die Auto-Modus-Prüfung hat keine Leitstand-Freigabe abgelehnt
(Beleg: Issue-Kommentar vom 23.12.2026).

**Lösung:** Neuer Hook `core/hooks/leitstand_auftrag.py` (SessionStart und UserPromptSubmit). Trägt das eigene
Terminal `openspec.rolle=leitstand` und weicht der `prompt` aus `--agents` (über `hc get`) vom aktuellen Text in
`core/agents/leitstand.md` ab, gibt er einmal je Sitzung und Textstand `additionalContext` aus: Der Auftrag
wurde aktualisiert, die Datei (absoluter Pfad) ist ganz zu lesen und ersetzt den Startauftrag; dazu der
Abschnitt „Spec freigeben“ im Wortlaut. Nach SessionStart (auch `clear`, `compact`) kommt er erneut.

**Verworfene Alternative:** `autoMode.allow`-Regel auf allen Rechnern. Sie behebt den Fall nicht und würde die
Prüfung ohne belegten Bedarf lockern. Leitstände neu starten hülfe nur bis zur nächsten Änderung.

## Scope

`core/hooks/leitstand_auftrag.py` (neu), `hooks/hooks.json`, `.claude/settings.json` (Cloud-Spiegel),
`docs/bedienung.md`, Test, Notizdatei.

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Regressionslauf grün
- [ ] Echter Lauf: Sitzung mit altem Startauftrag sendet nach dem Hinweis `approved`

## Test Plan

- `pytest tests/test_leitstand_auftrag_1488.py`: AC-1 bis AC-5, mit Wegwerf-`hc`

## Acceptance Criteria

- **AC-1:** Given ein Leitstand-Terminal mit abweichendem Startauftrag / When eine Nachricht ankommt / Then nennt `additionalContext` den absoluten Pfad der aktuellen Rolle, sagt, dass sie den Startauftrag ersetzt, und enthält den Abschnitt „Spec freigeben“; die Ausgabe bleibt unter 10.000 Zeichen.
- **AC-2:** Given der Hinweis kam in dieser Sitzung schon / When weitere Nachrichten ankommen / Then bleibt der Hook still, bis sich der Rollentext erneut ändert oder ein SessionStart kommt.
- **AC-3:** Given der Startauftrag stimmt mit der aktuellen Rolle überein / When eine Nachricht ankommt / Then gibt der Hook nichts aus.
- **AC-4:** Given ein Terminal ohne Leitstand-Rolle, ohne `--agents`, ohne `hc` oder mit kaputter `hc`-Antwort / When der Hook läuft / Then gibt er nichts aus und endet mit Exit 0.
- **AC-5:** Given `hooks/hooks.json` / When das Plugin lädt / Then ist der Hook für SessionStart und UserPromptSubmit registriert.

## Was darf sich nicht ändern

- Prüfung der Freigabe in `leitstand_freigabe.py` und `phase_listener.py`; `override`, `go` und „Test möglich“ bleiben beim PO.
- Einstellungen der Auto-Modus-Prüfung (`autoMode`) auf allen Rechnern.

## Manuelle Test-Schritte

1. Keine; alles über automatische Tests und den echten Lauf durch Claude.
