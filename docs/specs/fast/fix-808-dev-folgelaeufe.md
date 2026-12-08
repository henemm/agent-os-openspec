# Mini-Spec: developer-agent fortsetzen statt neu starten (#808)

## Problem

Messung Server (08.12.2026, alle developer-agent-Läufe seit 20.11., 462 Läufe, 109 Mio. Neu-Tokens;
Aufschlüsselung im Issue-Kommentar): Die größte vermeidbare Gruppe der Folgeläufe ist
**RED-Lauf → Implementierungs-Lauf im selben Workflow** (36 Läufe, 12,1 Mio.). Zweitgrößte:
**Fix nach der Gegenprüfung** (82 Läufe, 10,3 Mio.). Ursache: `/50-implement` Step 3 startet immer
einen **neuen** developer-agent, und Step 8b schreibt bei BROKEN „Developer Agent erneut (Step 3)“ vor.
Jeder Neustart schreibt Systemprompt und Agentendefinition neu in den Cache und liest Spec, Code und
die eben geschriebenen Tests erneut ein, obwohl ein Agent dieses Workflows sie schon im Kontext hat.

## Was ändert sich

- `core/commands/40-tdd-red.md`: Werden die roten Tests von einem developer-agent geschrieben, hält
  der Orchestrator dessen Agent-ID fest (Schritt 2, ein Satz).
- `core/commands/50-implement.md`:
  - Step 3: Gibt es in dieser Sitzung schon einen developer-agent **desselben Workflows** (RED-Lauf
    oder früherer Implementierungs-Lauf), wird er per `SendMessage` an seine Agent-ID fortgesetzt;
    der Auftrag ist dann nur die Änderung (Phase GREEN, Testbefehl, Report), ohne Spec/Dateien neu
    aufzuzählen. Neuer Start nur, wenn kein solcher Agent existiert (z. B. nach Sitzungswechsel/`/clear`)
    oder die Fortsetzung fehlschlägt.
  - Step 3 „ROT → erneut“ und Step 8b „Bei BROKEN“: Fix-Auftrag mit Befundliste per `SendMessage` an
    denselben developer-agent, statt „Developer Agent erneut (Step 3)“ als Neustart.
  - Die Verdict-Zeile („Fix-Befunde einer Runde in einem developer-agent bündeln …“) nennt das
    Fortsetzen ausdrücklich.
- `skills/*/SKILL.md` per `scripts/sync_skills.py` neu erzeugt; `CHANGELOG.md`, Version (Patch).
- Test `tests/test_dev_fortsetzen_808.py` prüft die Befehlstexte.

## Was darf sich nicht ändern

- Orchestrator-Prinzip: Code schreibt weiter nur der developer-agent.
- Gates (RED-Artefakt, Adversary-Rundenzähler #794, `agent_spawn_gate`) und Phasenfolge unverändert.
- Der Adversary (`implementation-validator`) startet weiter frisch: sein unabhängiger Blick ist der Zweck.
- Gezielte Tests (#804) und `developer-agent.md` (gehört #809) unverändert.

## Wo ich für dich entschieden habe

- **Fortsetzen nur im selben Workflow:** Ein Agent eines anderen Issues trägt fremden Kontext mit;
  dort bleibt der Neustart.
- **Rückfall auf Neustart statt Abbruch:** Scheitert `SendMessage` (Agent nicht mehr erreichbar),
  wird wie bisher neu gestartet; der Ablauf bricht nie daran.
- **Kein Zwang über ein Gate:** Die Leitlinie „Flow vor Abwehr“ sieht keine neue Sperre vor;
  es ist eine Anweisung im Befehlstext.

## Acceptance Criteria

- **AC-1:** Given `/50-implement` Step 3, When ein developer-agent desselben Workflows in der Sitzung
  existiert, Then schreibt der Befehlstext vor, ihn per `SendMessage` fortzusetzen statt neu zu starten.
- **AC-2:** Given ein BROKEN-Verdict (Step 8b) oder ein roter GREEN-Lauf, When gefixt wird, Then
  verlangt der Text die Fortsetzung desselben developer-agent mit der Befundliste, kein „erneut (Step 3)“-Neustart.
- **AC-3:** Given kein developer-agent dieses Workflows in der Sitzung, When Step 3 läuft, Then
  bleibt der bisherige `Agent(subagent_type="developer-agent", …)`-Start als Rückfall beschrieben.
- **AC-4:** Given `/40-tdd-red`, When die roten Tests ein developer-agent schreibt, Then hält der
  Orchestrator laut Text dessen Agent-ID für `/50-implement` fest.
- **AC-5:** Given die generierten Skills, When `scripts/sync_skills.py --check` läuft, Then ist alles synchron.

## Test Plan

- `tests/test_dev_fortsetzen_808.py`: AC-1 bis AC-4 als Textprüfungen an `core/commands/50-implement.md`
  und `core/commands/40-tdd-red.md`; AC-5 über `sync_skills.py --check`.
- Bestehende Tests zu 50-implement (`tests/test_developer_agent_targeted_804.py` u. a.) bleiben grün.
- Nachmessung: in diesem Workflow RED per developer-agent, GREEN per `SendMessage`-Fortsetzung;
  Neu-Tokens des fortgesetzten Abschnitts gegen den Median eines Neustarts (Issue-Kommentar).

## Scope

Nur Befehlstexte `core/commands/40-tdd-red.md` und `core/commands/50-implement.md` samt generierten
Skills, ein neuer Test, CHANGELOG und Version. Keine Hooks, keine Agentendefinitionen.

## Definition of Done

- Aufschlüsselung nach Startgrund als Issue-Kommentar (erledigt vor der Spec).
- AC-1 bis AC-5 erfüllt, Tests grün, Version veröffentlicht.
- Nachmessung als Issue-Kommentar.
