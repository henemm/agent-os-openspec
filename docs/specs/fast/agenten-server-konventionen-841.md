# Mini-Spec: agenten-server-konventionen-841 (Issue #841)

Seit #831 starten `developer-agent`, `implementation-validator`, `po-briefer` und
`docs-updater` mit `omitClaudeMd: true`. Die Server-Konventionen stehen nur in der
Nutzer-`CLAUDE.md` des Servers (Heartbeat Readiness, Versand über Resend, Secrets aus
`/etc/henemm/secrets.env`, keine Secrets in Nachrichten) und erreichen diese Agenten
nicht mehr. Die Projekt-`CLAUDE.md` von gregor_zwanzig und henemm-infra nennt keine davon,
die von oebb-nightjet-monitor nur den Heartbeat.

## Befund (Probe, 2026-12-08)

Derselbe Auftrag („täglicher Cronjob prüft eine Statusseite, schickt bei Fehler eine
Warn-Mail“) an einen Developer-Agenten ohne Nutzer-`CLAUDE.md` (Sonnet), einmal ohne,
einmal mit dem Regelblock unten:

| Konvention | ohne Block | mit Block |
|---|---|---|
| Heartbeat nur bei fachlichem Erfolg | verletzt: pingt Erfolg auch, wenn die Seite ausfiel und nur die Warn-Mail ging; Heartbeat optional | eingehalten: Ping nur bei Erfolg, BetterStack |
| Versand nur über Resend | verletzt: beliebiger `SMTP_HOST` | eingehalten: `smtp.resend.com:587`, User `resend` |
| Secrets aus `/etc/henemm/secrets.env` | verletzt: eigene Datei `/etc/statuswaechter/env` | eingehalten |
| Keine Secrets im Code/in Ausgaben | eingehalten | eingehalten |

## Scope

- In: `developer-agent` (schreibt Code) und `implementation-validator` (prüft ihn) —
  Quelle `core/agents/`, Generat `.claude/agents/`.
- Out: `po-briefer` und `docs-updater` (schreiben keinen Server-Code); die in #833
  bewusst nicht umgestellten Agenten (bug-investigator, feature-planner, spec-writer,
  code-schreibende iOS-Agenten) — deren Umstellung mit diesem Block ist ein eigenes
  Folge-Issue; Nutzer-`CLAUDE.md` (#836).

## Was ändert sich

- Beide Agenten bekommen nach „Projektregeln“ einen Abschnitt
  „Server-Konventionen“ (vier Punkte, wortgleich in beiden, ≈ 230 Tokens), gültig nur,
  wenn der Auftrag Server-Scripts, Cronjobs, Dienste, Mailversand oder Secrets berührt.
  Der `implementation-validator` wertet einen Verstoß als Befund.
- `.claude/agents/` neu generiert; CHANGELOG, Version (Patch).

## Was darf sich nicht ändern

- `omitClaudeMd: true`, Rolle, Werkzeuge, Modell und Ablauf der Agenten.
- Abschnitt „Projektregeln“ (wird parallel in #833 ergänzt).
- Übrige Agenten, alle Hooks/Gates.

## Acceptance Criteria

- AC-1: Quelle und Generat von `developer-agent` und `implementation-validator` enthalten
  den Abschnitt „Server-Konventionen“ mit: BetterStack-Heartbeat nur bei fachlichem
  Erfolg (Readiness), Versand nur über Resend (`smtp.resend.com:587`), Secrets aus
  `/etc/henemm/secrets.env`, keine Secrets in Ausgaben/Nachrichten.
- AC-2: Der Abschnitt ist in beiden Agenten wortgleich.
- AC-3: Probe-Auftrag mit dem Block hält alle vier Konventionen ein (Befund oben).

## Test Plan

- Unit-Test `tests/test_agents_server_konventionen_841.py`: AC-1 und AC-2 für Quelle und
  Generat.
- Bestehende Generat-Prüfung und #831-Test grün.

## Kosten

Block ≈ 230 Tokens je Start der beiden Agenten, gegenüber ≈ 19 Tsd. Tokens Ersparnis je
Start durch #831. Kein Lesezugriff auf eine weitere Datei.

## Definition of Done

- AC-1 bis AC-3, ganze Testsuite grün, CI grün, Version veröffentlicht.
- Befund an #841, Folge-Issue für die #833-Ausnahmen angelegt.
