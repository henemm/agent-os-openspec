# Mini-Spec: Dirigent-Dienst 3, unklare Fälle an eine gezielt gestartete Claude-Sitzung (#897)

Teil von #894, baut auf #895 (`dirigent_dienst.py`) und #896 (Server-Takt). Der Dienst
entscheidet weiter allein per `dirigent.plan()`; nur was die Regeln nicht lösen, geht an ein Modell.

## Scope
- agent-os-openspec: neues Modul `core/hooks/dirigent_stoerung.py` (Störungsliste, Entprellung, Fragesitzung, Wartestellen-Datei), kleine Einhängung in `core/hooks/dirigent_dienst.py` (`_auftrag_lauf`/`_ausfuehren`), Test, CHANGELOG, Version, `core/commands/dirigent.md` (ein Absatz).
- Nicht im Scope: Änderungen an `dirigent.plan()`; Telegram-/Claude-MQ-Versand (bleibt nur bei Rechner-Ausfall wie bisher); das Seitenleisten-Skript in henemm-infra (liest die neue Datei, henemm-infra#714).

## Begriffe
- **Unklarer Fall:** Aktion `fehler` (Soll/Ist nicht ermittelt, Start/Schließen gescheitert), `melden_haenger` (Sitzung steht länger als das Doppelte der Schwelle) oder jede Aktion mit unbekannter Art. `starten`, `schliessen`, `melden_wartet`, `melden_steht`, `melden_rechner` und `senden` sind keine unklaren Fälle.
- **Störung:** ein unklarer Fall mit Schlüssel `<Auftrag>|<Art>|<Issue oder Text>`.
- **Fragesitzung:** eine Claude-Sitzung (Modell Sonnet, bevorzugt iMac, sonst eigener Rechner), deren Auftrag genau diese Frage enthält.

## Test Plan
- Unit-Tests mit Attrappen für `herdr_bridge.start_session_remote` und die Ablage (`OPENSPEC_DIRIGENT_DIR` im Testordner), Läufe über `dirigent_dienst.run`.
- Bestehende Tests zu #895/#896 bleiben grün.

## Definition of Done
- Alle Tests grün, Version und CHANGELOG aktualisiert, PR gemergt, Version veröffentlicht, Issue mit Nachweis geschlossen; Folge-Issue henemm-infra#714 für die ❗-Anzeige in der Leiste (PO-Entscheidung 2026-12-14).

## Acceptance Criteria
- **AC-1:** Given ein Lauf liefert einen unklaren Fall (z. B. `melden_haenger` für #N oder `fehler`) / When die Störung neu ist / Then startet der Dienst genau eine Fragesitzung, deren Auftrag Issue, Beleg (Aktion samt Minuten bzw. Fehlertext, letzte Protokollzeilen) und die erwartete Entscheidung nennt, und protokolliert den Start.
- **AC-2:** Given dieselbe Störung besteht im nächsten Lauf fort / When der Dienst läuft / Then startet er keine zweite Fragesitzung (einmal je Störung, Ablage in `stoerungen.json`), solange der Fall anhält.
- **AC-3:** Given eine Störung ist im aktuellen Lauf nicht mehr vorhanden (guter Zustand) / When der Dienst läuft / Then wird ihr Eintrag gelöscht, und tritt sie später erneut auf, startet wieder eine Fragesitzung.
- **AC-4:** Given der Start der Fragesitzung scheitert / When der Dienst läuft / Then steht der Grund im Protokoll, die Störung gilt als nicht gemeldet und der nächste Lauf versucht es erneut; der Lauf endet mit Exit 1.
- **AC-5:** Given `starten`, `schliessen`, `melden_wartet`, `melden_steht` oder `melden_rechner` / When sie im Plan stehen / Then startet der Dienst dafür keine Fragesitzung.
- **AC-6:** Given Sitzungen warten auf den PO (`melden_wartet`) / When der Dienst läuft / Then schreibt er sie als Liste `repo#n` mit Rechner in `wartet.json` (leere Liste, wenn keine wartet) und übergibt den Pfad dem Seitenleisten-Skript in der Umgebungsvariable `OPENSPEC_DIRIGENT_WARTET`.
- **AC-7:** Given ein Rechner ist ausgefallen (`melden_rechner`) / When der Dienst läuft / Then ändert sich am bisherigen Verhalten nichts (keine Fragesitzung, kein neuer Telegram-Versand durch dieses Modul).

## Was darf sich nicht ändern
- `dirigent.plan()` und die Platzrechnung bleiben unverändert; `starten`/`schliessen` laufen wie bisher.
- Fehler der Störungsbehandlung (Ablage, herdr) brechen den Lauf nie ab und verhindern nie `starten`/`schliessen`.
- Keine Geheimnisse im Auftrag der Fragesitzung.

## Manuelle Test-Schritte
1. Test mit Attrappen: `plan` liefert `melden_haenger`; erster Lauf startet einmal, zweiter nicht, nach Wegfall und Wiederkehr wieder einmal.
2. Test: Start scheitert, Protokoll enthält Grund, nächster Lauf versucht erneut.
3. Test: `wartet.json` mit/ohne wartende Sitzung.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test: Entprellung (einmal je Störung, Ende bei gutem Zustand)
- [ ] Test: nur unklare Arten lösen eine Fragesitzung aus
- [ ] Test: Fragesitzung-Auftrag enthält Issue, Beleg, erwartete Entscheidung
- [ ] Test: Start-Fehler wird protokolliert und wiederholt
- [ ] Test: `wartet.json` und Umgebungsvariable
- [ ] Test: Rechner-Ausfall (`melden_rechner`) startet keine Fragesitzung (AC-7)
- [ ] Test: Auftrag der Fragesitzung enthält keine Umgebungswerte oder Zugangsdaten (nur Issue, Beleg, Entscheidung)
