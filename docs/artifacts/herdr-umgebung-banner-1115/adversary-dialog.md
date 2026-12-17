# Adversary Dialog — herdr-umgebung-banner-1115
Spec: docs/specs/fast/feat-1115-umgebung-im-start-banner.md
Datum: 2026-12-17 18:12

## Checkliste
- [ ] **AC-1:** Given eine Sitzung mit `HC_TERMINAL_ID` und ohne `HERDR_ENV` / When sie startet / Then enthält der Claude-Kontext „neue Herdr-App", die eigene Terminal-ID, je einen Befehl zum Starten, Anschreiben und Auflisten sowie `hc --skill` und `herdr-app --skill`, aber nirgends `herdr agent`, `herdr workspace` oder `herdr pane`.
- [ ] **AC-2:** Given eine Sitzung mit `HERDR_ENV=1`, mit oder ohne zusätzliche `HC_TERMINAL_ID` / When sie startet / Then nennt der Kontext das alte herdr mit `herdr workspace create`, `herdr agent start`, `herdr agent prompt`, `herdr agent list` und keinen `hc`-Befehl.
- [ ] **AC-3:** Given keine der beiden Umgebungen / When die Sitzung startet / Then sagt der Kontext, dass kein herdr läuft, und nennt `ListAgents` und `SendMessage` statt `hc`- oder `herdr`-Befehlen.
- [ ] **AC-4:** Given jede der drei Umgebungen, auch mit der längsten erlaubten ID / When der Hinweis entsteht / Then ist er höchstens 600 Zeichen lang.
- [ ] **AC-5:** Given die Startanlässe startup, resume, clear und compact / When die Sitzung startet / Then steht der Hinweis jeweils genau einmal im Kontext, und die sichtbare Startzeile bleibt unverändert.
- [ ] **AC-6:** Given eine Cloud-Sitzung, `herdr.enabled: false` oder ein Fehler beim Ermitteln / When die Sitzung startet / Then fehlt der Hinweis, das übrige Banner bleibt gleich und der Start endet mit Exit 0.
- [ ] **AC-7:** Given eine frische echte Sitzung in der neuen App mit diesem Stand / When sie gefragt wird „Wo läufst du, wie startest du eine zweite Sitzung?" / Then antwortet sie richtig, ohne vorher ein Werkzeug zu benutzen.

## Dialog

### Runde 1
**Adversary:**
**Implementierer:**

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
