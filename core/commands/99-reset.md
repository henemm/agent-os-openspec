# Reset Workflow

Schließt den aktiven Workflow ab und archiviert ihn.

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/99-reset.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Wiedereinstieg (`/99-reset #<N>`, nach `/clear`)

ZUERST `python3 .claude/hooks/workflow.py resume 42` — steht der falsche aktiv, trifft es fremde Arbeit. Stand in 2 Sätzen; vor `phase8_complete` den offenen Pflicht-Schritt nennen und nachfragen.

## Execute Reset

Erst prüfen, ob gebaut wurde (`python3 .claude/hooks/workflow.py status`):

- Feld `no_build_reason` (PO-Entscheidung, per `workflow.py no-build --reason "..."`) **oder** nie eine `spec_file`: **nicht** `finish`, sondern `python3 .claude/hooks/workflow.py abandon --reason "<Begründung>"` (Begründung für `workflow.py abandon --reason` = `no_build_reason`; fehlt es, den PO nach dem Grund fragen).
- Ab phase6 vorhandener Code (Worktree, offener PR) wird durch `abandon` nicht automatisch verworfen; dem PO nennen, was noch offen liegt.
- Nur bei geschriebener Spec und abgeschlossener Arbeit: `python3 .claude/hooks/workflow.py finish`

Danach neu starten mit `/10-context` bzw. `/20-analyse [feature/bug]`.
