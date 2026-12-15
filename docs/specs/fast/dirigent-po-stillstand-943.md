# Mini-Spec: Dirigent-Dienst, PO-Entscheidungen und Stillstand erreichen den PO (#943)

Teil von Epic #894, baut auf #897 (`dirigent_stoerung.py`, Fragesitzung, Entprellung) und
#915/#916 (Abnahme-Status `po`). Befund 2026-12-15: #926 fiel zweimal durch die Abnahme, der
Dienst schrieb `abnahme_po` nach `wartet.json`, Epic #431 stand still, der PO erfuhr es nicht.

## Scope
- agent-os-openspec: neues Modul `core/hooks/dirigent_po.py` (PO-Fälle, Stillstand, verwaiste Bereiche);
  Einhängung in `core/hooks/dirigent_dienst.py` (`_auftrag_lauf`, `run`); Texte in
  `core/hooks/dirigent_stoerung.py` (`ENTSCHEIDUNG`); `herdr_bridge.kein_agent`; Test, CHANGELOG,
  Version, ein Absatz in `core/commands/dirigent.md`.
- Nicht im Scope: `dirigent.plan()`, Abnahme-/Epic-Logik selbst, die ❗-Darstellung in der Leiste
  (henemm-infra, liest `wartet.json` und die Fragesitzungen), Telegram/Claude MQ.

## Begriffe
- **PO-Fall:** Eintrag der Abnahme (`abnahme_po`) oder Epic-Abnahme (`epic_po`) in der Wartendenliste
  des Laufs, Schlüssel `repo#n`.
- **Stillstand:** Auftrag mit mindestens einem nicht erledigten Soll-Eintrag, aber ohne arbeitende
  Sitzung (Zustand nicht `wartet_auf_dich`, nicht Phase 8), ohne beim PO wartende Sitzung
  (`melden_wartet`), ohne Soll-Eintrag mit Abnahme `po` und ohne `starten`/`anstossen` im Plan.
- **Verwaister Bereich:** vom Dienst geöffnete Pane (Frage-, Abnahme-, Epic-, Abschluss-Sitzung),
  deren Pane existiert, in der aber kein Claude-Agent mehr läuft.

## Test Plan
Unit-Tests mit Attrappen für `herdr_bridge` (Start, Lesen, Schließen) und Zeit (`OPENSPEC_DIRIGENT_DIR`
im Testordner), Läufe über `dirigent_dienst.run`. Bestehende Dirigent-Tests bleiben grün. Nachweis
nach Merge: Echtlauf unter Cron mit einem Issue in `status: po`.

## Definition of Done
Tests grün, Version/CHANGELOG, PR gemergt, Version veröffentlicht, Echtlauf-Nachweis im Issue.

## Acceptance Criteria
- **AC-1:** Given ein PO-Fall steht in der Wartendenliste / When der Dienst läuft / Then startet er genau eine Claude-Sitzung (Sonnet) mit Issue, Befund und dem Auftrag, dem PO den Fall in Alltagssprache mit Empfehlung per AskUserQuestion vorzulegen und technische Ursachen selbst zu klären; im nächsten Lauf startet er keine zweite, solange der Fall besteht.
- **AC-2:** Given der PO-Fall ist erledigt (Status nicht mehr `po`) / When der Dienst läuft / Then wird der Eintrag ausgetragen, die Sitzung nach Rückkehr in den Ruhezustand geschlossen, und tritt der Fall erneut auf, startet wieder eine Sitzung.
- **AC-3:** Given ein Auftrag hat Stillstand und die Bedingung besteht seit 15 Minuten ununterbrochen / When der Dienst läuft / Then startet er genau eine Klärungssitzung (Störung `stillstand`); davor nicht, und jede arbeitende, wartende oder startende Sitzung setzt die 15 Minuten zurück.
- **AC-4:** Given die Klärungssitzung läuft und der Stillstand besteht fort / When der Dienst läuft / Then startet er keine weitere; Ende des Stillstands trägt die Störung aus.
- **AC-5:** Given eine vom Dienst geöffnete Pane hat keinen Claude-Agenten mehr / When der Dienst es in einem Lauf feststellt / Then schließt er den Bereich im nächsten Takt (so verlangt es das Ticket) und protokolliert Pane, Rechner und Grund; ist der Agent im nächsten Takt wieder da (frischer Start), bleibt der Bereich offen.
- **AC-6:** Given Start, Lesen oder Schließen scheitert / When der Dienst läuft / Then steht der Grund im Protokoll, der Lauf endet mit Exit 1, der nächste Lauf versucht es erneut, und `starten`/`schliessen` der Aufträge bleiben unberührt.
- **AC-7:** Given der Plan enthält nur klare Arten ohne PO-Fall und ohne Stillstand / When der Dienst läuft / Then startet und schließt dieses Modul nichts (kein Verhalten ändert sich).

## Was darf sich nicht ändern
- `dirigent.plan()`, Platzrechnung, Abnahme-/Epic-Ergebnisse; Fehler dieses Moduls brechen nie den Lauf.
- Keine Geheimnisse im Auftrag der Sitzungen.

## Manuelle Test-Schritte
Keine; Echtlauf nach Merge laut Issue-Nachweis.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test: PO-Fall startet genau eine Sitzung mit AskUserQuestion-Auftrag, Entprellung, Austragen
- [ ] Test: Stillstand erst nach 15 min, Rücksetzen durch Aktivität, genau eine Sitzung
- [ ] Test: verwaister Bereich im nächsten Takt geschlossen, Protokoll; Agent wieder da -> bleibt offen
- [ ] Test: Stillstand endet -> Störung ausgetragen (AC-4); Lesefehler der Pane (None) schließt nie (AC-6)
- [ ] Test: Fehlerpfade (Start/Schließen scheitert) und Ruhezustand ohne Fälle
