# Mini-Spec: Sperren-Messung vervollständigen und Worktree-Pflicht entschärfen (#741)

## Was ändert sich
- **Messdaten bleiben erhalten:** Jede protokollierte Sperre wird zusätzlich ins Protokoll des Haupt-Ordners geschrieben (nur wenn das Projekt zum Repo gehört, #295-Schutz bleibt). Bisher ging das Protokoll mit dem entfernten Worktree verloren (142 statt 721 sichtbare Blockaden).
- **Lücke geschlossen:** `agent_spawn_gate.py` (Adversary-Limit) schreibt vor `return 2` einen Protokolleintrag mit Name der Prüfung.
- **Worktree-Pflicht:** Im Haupt-Ordner sind `python3 <…/workflow.py> <Unterbefehl>` für eine feste Liste lesender/verwaltender Unterbefehle (queue, claim, status, context, resume, waiting, handoff, endstate, chain, start) erlaubt. Voraussetzung: keine Shell-Sonderzeichen, Skript heißt `workflow.py` und liegt im Hook-Ordner des Plugins. Edit/Write und freie Befehle bleiben gesperrt.
- **Auswertung:** `scripts/gate_audit.py` liest Haupt-Ordner- und Worktree-Protokolle und gibt eine Tabelle je Rückbau-Kandidat (wie oft blockiert, wie oft zu Recht) aus; das Ergebnis geht als Kommentar an #734. Kein Rückbau in diesem Issue.

## Was darf sich nicht ändern
- Worktree-Pflicht gilt weiter für Code-Schreiben im Haupt-Ordner (Edit, Write, freie Bash-Befehle, Agenten).
- Tests mit fremdem Projektordner verfälschen das echte Protokoll nicht (#295).
- Bestehende Ausnahme `sync-main` und Override-Token funktionieren unverändert.

## Manuelle Test-Schritte
Keine für den PO; alles automatisiert.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Sperre in Worktree schreibt Zeile auch ins Haupt-Ordner-Protokoll; fremdes Projekt nicht.
- [ ] `agent_spawn_gate`-Sperre erzeugt Protokolleintrag.
- [ ] `workflow.py queue add 1` im Haupt-Ordner erlaubt; `workflow.py queue add 1; rm x`, fremdes Skript, unbekannter Unterbefehl, Edit/Write bleiben blockiert.
- [ ] `gate_audit.py` gibt die Tabelle je Kandidat aus.

## Acceptance Criteria
- **AC-1:** Jede protokollierte Sperre aus einem Worktree steht zusätzlich im Protokoll des Haupt-Ordners; fremde Projektordner bleiben ausgenommen.
- **AC-2:** Eine Sperre durch `agent_spawn_gate.py` erzeugt vor dem Abbruch einen Protokolleintrag mit dem Namen der Prüfung.
- **AC-3:** Im Haupt-Ordner sind `workflow.py`-Aufrufe mit den Unterbefehlen queue, claim, status, context, resume, waiting, handoff, endstate, chain, start erlaubt, sofern keine Shell-Sonderzeichen vorkommen; alles andere bleibt gesperrt.
- **AC-4:** `scripts/gate_audit.py` dedupliziert Ereignisse aus Haupt- und Worktree-Protokoll und gibt eine Tabelle „Rückbau-Kandidaten“ aus.
