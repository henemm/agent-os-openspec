# Mini-Spec: Claude weiß beim Start, in welcher Umgebung es läuft (#1115)

Schritt 3 aus Epic #1112, Vertrag dort. Baut auf #1114 (`herdr_env.umgebung()`) auf.

## Problem und Ziel

Claude weiß beim Start nicht, ob es in der neuen Herdr-App, im alten herdr oder in einem gewöhnlichen
Terminal läuft, und greift in der neuen App zu `herdr agent list` und Co., die dort das falsche
Programm steuern. Danach steht die Umgebung samt passender Befehle im Startwissen jeder Sitzung.

## Scope

Geändert: `core/hooks/herdr_env.py` (neue Funktion `start_hinweis()`), `core/hooks/session_banner.py`
(Aufruf in `build_output`), Doku und Versionsangaben. Neu: `tests/test_umgebung_banner_1115.py`.
Etwa 50 Zeilen App-Code.

## Lösung

`start_hinweis()` liefert einen Text von höchstens 600 Zeichen. Er geht nur in den Claude-Kontext
(`additionalContext`), nicht in die sichtbare Startzeile, und zwar bei jedem Startanlass
(auch nach Leeren und Verdichten, sonst wäre das Wissen weg).

| Umgebung | Inhalt |
|---|---|
| neue App | Name, eigene Terminal-ID, „nicht das alte herdr"; Starten: `herdr-app do space.new … --focus false`, ohne offenes Fenster `hc run --bg --no-parent …`; Anschreiben `hc send`; Auflisten `hc ls`; Verweis auf `hc --skill` und `herdr-app --skill` |
| altes herdr | Name, eigener Pane; Starten: `herdr workspace create`, `herdr agent start`; Anschreiben `herdr agent prompt`; Auflisten `herdr agent list`; Verweis auf `herdr --skill` |
| keine | „kein herdr"; Starten: neues Terminalfenster mit `claude`; Anschreiben `SendMessage`; Auflisten `ListAgents` |

Beide Startwege der neuen App erzeugen eine Sitzung ohne Eltern-Terminal (Vertrag: nie als sterbliches Kind).
In Cloud-Sitzungen und bei `herdr.enabled: false` entfällt der Hinweis.

**Alternative:** die Befehle in die globalen Regeln des PO schreiben. Verworfen: die gelten auf allen Rechnern
gleich und kennen die Umgebung der einzelnen Sitzung nicht. Keine ADR betroffen.

## Acceptance Criteria

- **AC-1:** Given eine Sitzung mit `HC_TERMINAL_ID` und ohne `HERDR_ENV` / When sie startet / Then enthält der Claude-Kontext „neue Herdr-App", die eigene Terminal-ID, je einen Befehl zum Starten, Anschreiben und Auflisten sowie `hc --skill` und `herdr-app --skill`, aber nirgends `herdr agent`, `herdr workspace` oder `herdr pane`.
- **AC-2:** Given eine Sitzung mit `HERDR_ENV=1`, mit oder ohne zusätzliche `HC_TERMINAL_ID` / When sie startet / Then nennt der Kontext das alte herdr mit `herdr workspace create`, `herdr agent start`, `herdr agent prompt`, `herdr agent list` und keinen `hc`-Befehl.
- **AC-3:** Given keine der beiden Umgebungen / When die Sitzung startet / Then sagt der Kontext, dass kein herdr läuft, und nennt `ListAgents` und `SendMessage` statt `hc`- oder `herdr`-Befehlen.
- **AC-4:** Given jede der drei Umgebungen, auch mit der längsten erlaubten ID / When der Hinweis entsteht / Then ist er höchstens 600 Zeichen lang.
- **AC-5:** Given die Startanlässe startup, resume, clear und compact / When die Sitzung startet / Then steht der Hinweis jeweils genau einmal im Kontext, und die sichtbare Startzeile bleibt unverändert.
- **AC-6:** Given eine Cloud-Sitzung, `herdr.enabled: false` oder ein Fehler beim Ermitteln / When die Sitzung startet / Then fehlt der Hinweis, das übrige Banner bleibt gleich und der Start endet mit Exit 0.
- **AC-7:** Given eine frische echte Sitzung in der neuen App mit diesem Stand / When sie gefragt wird „Wo läufst du, wie startest du eine zweite Sitzung?" / Then antwortet sie richtig, ohne vorher ein Werkzeug zu benutzen.

## Was darf sich nicht ändern

- Sichtbare Startzeile, Wartung beim Start, Auftrags- und Übergabe-Kontext.
- Melden ans alte herdr und die Labels aus #1114.

## Nicht enthalten

Übergabe an Nachfolgesitzungen (#1116), Seitenleiste (#1117), Fortsetzen (#1113), Anpassung der globalen Regeln des PO.

## Test Plan

Automatisch in `tests/test_umgebung_banner_1115.py` gegen den echten Hook-Aufruf; AC-7 als Beleg in der echten App
(`docs/artifacts/herdr-umgebung-banner-1115/`).

## Definition of Done

Alle Tests grün, AC-7 belegt, `docs/bedienung.md` und CHANGELOG ergänzt, Version veröffentlicht, Ergebnis im Issue.
