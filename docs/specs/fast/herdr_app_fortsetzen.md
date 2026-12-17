# Mini-Spec: Claude-Gespräch in der neuen Herdr-App nach Absturz oder Neustart fortsetzen (#1113)

Epic #1112, Schritt 1 von 7. Neuer Hook `core/hooks/herdr_resume.py`, eingetragen in `hooks/hooks.json`.

## Verhalten

Die neue Herdr-App startet in einem dauerhaften Terminal (`keep`) nach einem Verlust das Programm neu, das ihr
vorher einen Fortsetzungsbefehl genannt hat (signierte Steuerzeile OSC 7577). Claude Code nennt keinen
(herdrdev/herdr-core#510). Der Hook meldet ihn beim Sitzungsstart, nach `/clear` und nach einem Wechsel der
Arbeitskopie (`EnterWorktree`, `ExitWorktree`), weil `claude --resume` ein Gespräch nur in seinem Ordner findet.

Je Aufruf zwei Meldungen: eine für den Claude-Prozess, eine für einen schlafenden Wächter-Prozess. Wird Claude als
erstes Programm des Terminals mit `kill -9` beendet, verwirft die App dessen Meldung; die des Wächters bleibt gültig.

## Acceptance Criteria

- **AC-1:** Given eine Wegwerf-Sitzung `hc run --keep … claude` mit mindestens einer Nachricht / When ihr Claude-Prozess mit `kill -9` endet / Then läuft im selben Terminal wieder Claude mit demselben Gespräch und kennt dessen Inhalt
- **AC-2:** Given ein Fenster wie in der App (Shell, darin Claude) / When die App-Zentrale stoppt und neu startet oder das Terminal verloren geht / Then kommt das Fenster mit demselben Gespräch zurück
- **AC-3:** Given eine Sitzung, die nach dem Start in eine Arbeitskopie gewechselt ist oder `/clear` benutzt hat / When sie wiederkommt / Then gelten der neue Ordner und die neue Sitzungs-ID
- **AC-4:** Given eine Sitzung ohne Nachricht / When sie wiederkommt / Then startet Claude mit denselben Startschaltern frisch statt mit der Meldung „No conversation found“
- **AC-5:** Given Startschalter wie `--model` oder `--permission-mode` / When der Befehl gebildet wird / Then bleiben sie erhalten, während Startauftrag, `--resume`, `--continue` und `--session-id` wegfallen; lässt sich ein behaltener Schalter nicht übertragen, wird nichts gemeldet statt ohne ihn fortzusetzen
- **AC-6:** Given kein `OSC7577_TOKEN` oder kein `HC_TERMINAL_ID`, ein Teilagent, ein `claude -p`-Lauf, ein Claude ohne Terminal oder ein beliebiger Fehler / When der Hook läuft / Then meldet er nichts, gibt nichts aus und endet mit Exit 0
- **AC-7:** Given eine Meldung / When sie gesendet wird / Then ist sie mit dem Token signiert, und das Token steht weder in der Meldung noch in Ausgabe, Datei oder Umgebung des Wächters
- **AC-8:** Given ein laufender Wächter / When Claude endet oder eine neue Meldung ihn ablöst / Then endet er von selbst; je Claude-Prozess bleibt höchstens einer übrig

## Was darf sich nicht ändern

- Altes herdr und Sitzungen außerhalb beider Programme verhalten sich unverändert.
- `herdr_bridge.py`, `herdr_env.py` (#1114) und die Seitenleiste (#1117) bleiben unberührt.

## Bekannte Grenze

Stirbt in einem Fenster mit Shell darunter **nur** der Claude-Prozess, läuft die Shell weiter; für die App ist das
Fenster nicht verloren, sie startet nichts neu. Das gilt auch für eine schon einmal fortgesetzte Sitzung. Lösbar nur
in der App selbst (herdrdev/herdr-core#605).

## Alternativen

- Fertiges Fremd-Plugin (`herdr-resume`, `herdr-agent-resume`): deckt `kill -9` und den Wechsel der Arbeitskopie nicht ab, zusätzliche Abhängigkeit.
- Auf die Lösung im Hersteller-Hook warten (herdr-core#510): kein Termin; kommt sie, entfällt dieser Hook.

## Scope

- Neu: `core/hooks/herdr_resume.py` (rund 250 Zeilen), `tests/test_herdr_resume_1113.py`.
- Geändert: `hooks/hooks.json` (SessionStart, PostToolUse mit `EnterWorktree|ExitWorktree`), die daraus erzeugte `.claude/settings.json`, `docs/architektur.md`, `docs/bedienung.md`, Änderungsprotokoll und Version.
- Nicht enthalten: Labels, Seitenleiste, Server, iMac, Dirigent.

## Test Plan

- Automatisiert: `tests/test_herdr_resume_1113.py` prüft Filter der Startschalter, Signatur, Prozesssuche, Grenzfälle, Fail-open und Wächter an echten Prozessen und einem echten Pseudo-Terminal (AC-4 bis AC-8).
- Durchlauf mit echten Claude-Sitzungen in Wegwerf-Terminals, App-Zentrale nur als getrennter Kern (`HC_SESSION`): `kill -9`, Stopp und Start, Verlust des Terminals, Arbeitskopie, `/clear`, Sitzung ohne Nachricht (AC-1 bis AC-4).
- Keine Handarbeit für den PO.

## Definition of Done

- Alle Acceptance Criteria belegt, gesamte Testsuite grün, Beleg des Durchlaufs im Issue, Version veröffentlicht.
