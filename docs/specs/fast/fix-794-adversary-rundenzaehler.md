# Mini-Spec: Adversary-Rundenzähler überlebt Übergaben (#794)

## Befund (wie es bei #781 zu „Runde 3/4“ kam)

Workflow-Zustand `direkt-weg-kleinaufgaben` aus dem Archiv des iMac:
`adversary_spawns: 4`, aber `adversary_results` hat erst ab 21:49 Uhr Einträge
(BROKEN 21:49 und 22:01 aus `qa_gate --checklist`, AMBIGUOUS 22:03).

- „Runde“ im Dialog-Artefakt zählt Dialog-Runden, nicht Prüfläufe: Lauf 1 = Runde 1–2
  (BROKEN), Lauf 2 = Runde 3 (BROKEN, richtig an den PO eskaliert), Lauf 3 = Runde 4
  nach der PO-Entscheidung „korrigieren, ausliefern, ohne dritte Prüfrunde“.
- Ursache: Das BROKEN des Prüf-Agenten landet nie im Workflow-Zustand. `/50-implement`
  schickt bei BROKEN direkt zurück zum Fix; einen Eintrag in `adversary_results`
  schreibt erst `qa_gate.py --checklist` am Ende. `agent_spawn_gate` sah deshalb vor
  dem dritten Lauf nur ein BROKEN und ließ ihn zu. Die Eskalation nach dem zweiten
  BROKEN hing allein am Gesprächsverlauf; nach drei Übergaben (`handed_over_panes`)
  war die PO-Entscheidung nicht mehr im Zustand.

## Messung (Teil dieser Lieferung)

- Vorher (erledigt, Kommentar in #794): `scripts/token_report.py` über die
  iMac-Transcripts vom 07.12.: `implementation-validator` 798.017 Neu-Tokens bei 4 Starts
  für #781, also rund 200k je Prüflauf; der Lauf über dem Limit kostete mit Fix-Zyklus
  grob 200–300k.
- Nachher: Abschlusskommentar zu #794 mit dem `token_report.py`-Auszug
  (Phase `phase6b_adversary` und Akteur `implementation-validator` je Issue) für die
  seit der Auslieferung abgeschlossenen Issues, gegen den Median 378.676 aus dem Issue.
  Liegt zum Auslieferungszeitpunkt noch kein neues Issue mit Prüflauf vor, kommt die
  Nachmessung als Kommentar ins Epic #734, sobald eines vorliegt.

## Was ändert sich

- `core/commands/50-implement.md`: Bei BROKEN des Prüf-Agenten zuerst
  `workflow.py set-verdict BROKEN:<Kurzgrund> --source adversary` (schreibt den Lauf in
  `adversary_results`, überlebt jede Übergabe), dann erst der Fix. Gleiche Zeile in der
  Verdict-Regel. Skills-Generat per `scripts/sync_skills.py`.
- `core/hooks/workflow.py`: `next_step()` liefert in `phase6_implement` und
  `phase6b_adversary` den Freitext-Schritt `ESCALATION_STEP`
  („PO-Entscheidung nach zweitem BROKEN: weiter (override), kleiner schneiden oder
  abbrechen“), wenn `adversary_results` mindestens zwei Einträge mit BROKEN hat und
  der letzte Eintrag mit BROKEN beginnt. `NEXT_WHY` bekommt den Warum-Text; Endzustand
  ist „❗ Du“, auch im Auto-Modus.
- `--source` von `set-verdict` bleibt frei; der Usage-Text nennt `adversary`.

## Was darf sich nicht ändern

- `agent_spawn_gate.py` bleibt unverändert (keine neue Sperre, nur bessere Datenbasis).
- Mit weniger als zwei BROKEN, nach VERIFIED/AMBIGUOUS als letztem Eintrag oder in
  anderen Phasen liefert `next_step()` dasselbe wie bisher (`/50-implement`,
  `/60-validate`, Direkt-Schritt, Freigabe-Schritte).
- `set-verdict` nimmt weiter nur BROKEN an.

## Acceptance Criteria

- **AC-1:** Given ein Workflow in phase6_implement oder phase6b_adversary mit zwei gezählten Prüfläufen, deren letzter BROKEN ist / When `next_step()` bzw. `workflow.py endstate` läuft / Then lautet der Schritt „PO-Entscheidung nach zweitem BROKEN …“ mit Endzustand „❗ Du“, auch im Auto-Modus.
- **AC-2:** Given weniger als zwei BROKEN, ein VERIFIED/AMBIGUOUS als letzter Eintrag oder eine andere Phase / When `next_step()` läuft / Then ist das Ergebnis dasselbe wie vor #794.
- **AC-3:** Given ein einziger Prüflauf endet BROKEN / When erst `set-verdict BROKEN … --source adversary` und danach `qa_gate.py --checklist` dasselbe BROKEN schreiben / Then zählt `adversary_results` diesen Lauf nur einmal (Spawn-Nummer je Eintrag aus `adversary_spawns`; gleiche Quelle zweimal und Altbestand ohne Spawn-Nummer zählen wie bisher). Befund F001 der ersten Gegenprüfung.
- **AC-4:** Given `/50-implement` / When der Prüf-Agent BROKEN meldet / Then nennt Befehl und Skill zuerst `set-verdict BROKEN:<Grund> --source adversary`, dann den Fix.

## Known Limitations

- Nach einer PO-Entscheidung „weiter (override)“ zeigt der Endzustand die Eskalation weiter an, bis die Zusatzrunde ein neues Ergebnis schreibt (Befund F002, bewusst: der Zustand kennt die PO-Entscheidung nicht, keine neue Mechanik).

## Manuelle Test-Schritte

1. Wegwerf-Workflow in phase6_implement, zweimal `set-verdict BROKEN:x --source adversary`
   → `workflow.py endstate` zeigt „❗ Du: PO-Entscheidung nach zweitem BROKEN …“.
2. Ein BROKEN → weiterhin `/50-implement`.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `next_step` liefert `ESCALATION_STEP` bei [BROKEN, BROKEN] in phase6_implement und phase6b_adversary
- [ ] `next_step` unverändert bei [], [BROKEN], [BROKEN, BROKEN, VERIFIED], [BROKEN, BROKEN, AMBIGUOUS] und in phase7_validate
- [ ] Endzustand bei Eskalation ist „you“ mit Warum-Text, auch mit `auto_mode=True`
- [ ] Zustand nach `set-verdict … --source adversary` (über CLI) wird von `next_step` erkannt (überlebt Neustart, weil im State)
- [ ] AC-3: `set-verdict … --source adversary` + `qa_gate` BROKEN ohne Prüfstart dazwischen → ein Eintrag; mit Prüfstart dazwischen → zwei Einträge und Eskalation; gleiche Quelle zweimal und Altbestand ohne Spawn-Nummer zählen wie bisher
- [ ] `50-implement.md` und Skill-Generat nennen `set-verdict BROKEN` mit `--source adversary` vor dem Fix
