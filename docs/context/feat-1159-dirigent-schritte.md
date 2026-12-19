# Context: feat-1159-dirigent-schritte (#1159, Schritt 3/5 aus #1156)

## Request Summary
Der neue Dirigent (`dirigent_herdr.py`) schaltet auch die Schritte innerhalb einer Aufgabe weiter:
Freigabe des PO startet Bauen, fertiger Bau startet Prüfen, bestandene Prüfung startet Ausliefern
(vorhandenes `scripts/ship.py`). Nicht bestandene Prüfung geht höchstens einmal zurück zu Bauen,
dann Meldung an den PO. Nach Neustart richtiger Schritt, kein Doppelstart. Auch eine einzelne
Aufgabe ohne Epic. Aus #705: Stand der Bereitstellung bleibt nach dem Ausliefern sichtbar.

## Vorgaben (bindend)
- Freigabe gibt allein der PO, kein auto-approve. Kein zweites Steuerprogramm, keine neuen Sperren (#1156).
- Weitergeschaltet wird im vorhandenen `dirigent_herdr.py`; der Dirigent ist bei `ablauf=rollen` die einzige startende Stelle (#1158: `_handoff_same_route` gibt dort `none`).
- Meldung an PO über die vorhandene „Needs you“-Meldung (#1151/#1176).
- Anleitung mitändern (#1053): `docs/dirigent.md`.

## Related Files
| File | Relevance |
|------|-----------|
| `core/hooks/dirigent_herdr.py` | `main` :361 (nur `<Repo> '#<Epic>'`, kein Einstieg ohne Epic), `runde` :218, `_planen` :271, `_starten` :294, `start_befehl` :88 (startet immer `/00-intake`), `fertig` :107, Zustand nur im Prozess |
| `core/hooks/dirigent_herdr_epic.py` | Epic-Prüfung `schritt` :169, Muster für Prüfsitzung mit Label |
| `core/hooks/dirigent_herdr_abnahme.py`, `_plaetze.py` | Abnahme je Aufgabe, Platzwahl `starten` :125 |
| `core/hooks/workflow.py` | `ROLE_STEP_BY_PHASE` :343, `roles_mode` :356, `next_step` :361, `_chain_role_next` :7873, `cmd_set_verdict` :5156, `cmd_complete` :5958, `ship-status` :6290, `deploy-status` :6450, `DELIVERY_FIELDS` :4828 |
| `core/commands/klaeren.md`, `bauen.md`, `pruefen.md` | Rollenbefehle; kein Ausliefern-Befehl |
| `scripts/ship.py` | Push, PR, CI, Merge; Exit 0/1/2/3 |
| `tests/test_dirigent_herdr_1150.py` | Test-Grundgerüst (FakeHc, Fixtures); weitere `_1151/_1152/_1153/_1154/_1174/_1188` |

## Befunde
- Heute startet der Dirigent pro Aufgabe nur eine frische Sitzung mit `/00-intake`; Schritte innerhalb der Aufgabe schaltet niemand weiter (PO startet die Rolle selbst, #1158).
- Workflow-Zustand maschinenlesbar nur aus der Zustandsdatei (`current_phase`, `spec_approved`, `adversary_results[].verdict`), kein `status --json`.
- Zurück ans Bauen laut #1158: `set-verdict BROKEN`, `note --offen`, `phase phase6_implement`. Rücksprung Prüfen→Bauen wurde in #1157 nie erlebt, muss belegt werden.
- Lieferstand (`ship_*`/`deploy_*`) bleibt im archivierten Stand, wird aber bei Rückwärtsphase/Upgrade gelöscht; Anzeige nach `complete` ist offen (Archivierung vor Anzeige, #705).
- Dirigent-Zustand lebt nur im Prozess: Neustart braucht Ableitung des Schritts aus dem Workflow-Zustand statt aus Gedächtnis.
- Nachtbetrieb des Dirigenten laut #1154 unbelegt.

## Risiken
- Sicherheit: Dirigent startet Ausliefern ohne Rückfrage nach Freigabe, daher nur nach echter PO-Freigabe (`spec_approved`) und bestandenem Verdict VERIFIED.
- Doppelstart nach Neustart (Label `openspec.dirigent`, `_belegung`).
- Umfang: mehrere Module (Dirigent, Workflow-Zustandslesen, Anzeige) → LoC-Grenze im Blick, ggf. Aufteilung.

## Analysis

**Art:** Feature. **Risiko:** Hoch (Sicherheit: startet Ausliefern ohne Rückfrage; mehrere Module).

### Problem in zwei Sätzen
Der Dirigent startet je Aufgabe nur `/00-intake`; ab dort führt eine einzige lange Sitzung alles. Im Rollenablauf (#1158) enden die Sitzungen je Rolle, und niemand startet die nächste.

### Lösung: Schritt aus dem Workflow-Stand ableiten (ohne Modell, ohne neues Gedächtnis)
Neues Modul `core/hooks/dirigent_herdr_schritte.py` (eingehängt in `runde` wie `dha.schritt`, `dirigent_herdr.py` wächst nur um den Aufruf). Pro offener Aufgabe ohne laufende Sitzung liest es den State (`current_phase`, `spec_approved`, Verdicts, `ship_status`, `ablauf`) und entscheidet reine Funktion `naechster_schritt(state)`:

| Stand | Aktion |
|-------|--------|
| kein State | `/00-intake #n` (wie heute) |
| phase1–3, Spec liegt vor, nicht freigegeben | PO am Zug: „Needs you“-Meldung, nichts starten |
| phase4_approved … phase6_implement | Sitzung mit `/bauen #n` |
| phase6b/phase7 ohne Verdict, VERIFIED | `/pruefen #n` bzw. weiter zu Ausliefern |
| Verdict BROKEN, `ruecksprung` < 1 | Zähler setzen, zurück zu `/bauen` |
| Verdict BROKEN, `ruecksprung` ≥ 1 | PO am Zug, Meldung |
| phase8_complete / bestanden, `ship_status` leer/failed(1x) | `scripts/ship.py --merge squash` im Ordner der Aufgabe, abgekoppelt |
| `ship_status=running` | nichts (Doppelstart-Schutz) |
| `ship_status=done` | Aufgabe fertig |
| `ablauf` ≠ rollen | nichts weiterschalten (heutiger Ablauf bleibt) |

Freigabe nur aus `spec_approved`/`phase4_approved` (vom PO getippt), nie gesetzt vom Dirigenten.

### Neustart und Doppelstart
Kein Dirigent-Gedächtnis nötig: der Schritt folgt aus dem State auf der Platte; Doppelstart verhindern vorhandene Sitzungs-Labels (`_belegung`) und `ship_status=running`. Zähler `ruecksprung` kommt als State-Feld (überlebt Neustart). Startzähler `STARTS_MAX` gilt je (Aufgabe, Schritt).

### Einzelne Aufgabe ohne Epic
`dirigent_herdr.py <Repo> '#N' --aufgabe`: Soll-Liste = nur dieses Issue (statt Epic-Checkliste), Epic-Prüfung entfällt. Kleinster Eingriff in `main`/`_aufgaben`.

### #705 Lieferstand sichtbar
`_mark_ship_open` (#612) hält archivierte Abläufe mit offener Auslieferung offen; zu belegen, ob die Anzeige nach `complete` wirklich erscheint (Test, ggf. Lücke schließen). Kein neues Verfahren.

### Varianten
| Variante | Zeilen (Schätzung) | Bewertung |
|----------|-----|-----------|
| A: neues Modul + reine Entscheidungsfunktion, Aufruf in `runde` (empfohlen) | ~150 App-Code | testbar ohne hc; folgt dem Muster Abnahme/Epic |
| B: alles in `dirigent_herdr.py` | ~150, Datei →570 | Datei bläht auf, schwer testbar |
| C: Workflow-Hook startet Folgesitzung (phase_listener) | ~120 | zweite startende Stelle, widerspricht #1158/#1156 |
Alternative zu Direktaufruf von ship.py: eigene Ausliefern-Sitzung mit Modell; verworfen („Regeln vor Modell“), kippt nur, wenn ship.py Entscheidungen braucht (Merge-Konflikt → Needs you).

### Offene technische Punkte für die Spec
1. Ordner der Aufgabe (Worktree) für ship.py: aus State oder Konvention ermitteln.
2. Ort des State bei Worktrees (Main-Repo-Auflösung) für den Leser.
3. Rückmeldung bei ship.py-Exit ≠ 0: Needs you.
4. LoC: voraussichtlich über 250 inkl. Anzeige-Beleg → bei Spec schätzen, ggf. Aufteilung.

## Festlegungen für die Spec (19.12.2026, am Code geprüft; gehen der Analyse oben vor)

1. **Erster Schritt** einer Aufgabe ohne Stand: `/agent-os-openspec:klaeren #n` statt `/00-intake` (nur `klaeren` setzt `ablauf=rollen`; der kurze Weg läuft darin wie heute in einer Sitzung). Stand ohne `ablauf=rollen`: Start wie heute, nichts weiterschalten, Sitzung nie wegen Schrittwechsel beenden.
2. **Befehlszusatz `Auftraggeber dirigent`** (neu in `klaeren.md`, `bauen.md`, `pruefen.md`, `docs/befehle/rollen.md`): kein `hc send` (zählt beim Dirigenten als getippte Zeile und setzt Fristen zurück), kein Selbstschließen, nicht selbst ausliefern, Zug beenden. Klären ruft dort kein `auto-approve` auf. Prüfen holt nach VERIFIED den Hauptstand ein und erhöht die Versionsnummer nach Repo-Regel, committet, liefert nicht aus (`ship.py` macht beides nicht).
3. **Entscheidung** als reine Funktion über den Stand, neues Modul `core/hooks/dirigent_herdr_schritte.py`:
   - Phase 1–3: klaeren; mit `spec_file` und ohne Freigabe: „Needs you“ sofort, nichts beenden oder starten.
   - Phase 4–6 und `spec_approved` durch den PO: bauen. Ist die Spec-Freigabe in `approvals` mit `by=auto` vermerkt: „Needs you“, nicht weiterschalten.
   - Phase 6b/7: pruefen.
   - Rücksprung: kein eigener Zähler. `/pruefen` setzt bei BROKEN selbst `phase6_implement`; `_second_broken` (zwei BROKEN in `adversary_results`, letztes BROKEN) → „Needs you“.
   - `phase8_complete` (laufend oder archiviert), `spec_approved`, letztes Urteil VERIFIED, `ship_status` open → ausliefern.
   - `ship_status` done/skipped: fertig; Issue 15 Minuten nach `ship_at` noch oder wieder offen (Abnahme öffnet wieder) → neuer Anlauf mit klaeren. `abandoned` → wie kein Stand. `no_build_reason` → „Needs you“.
4. **Ausliefern** ohne Modell: `hc run --bg` mit `python3 <ship.py> --merge squash`, `--cwd` = Arbeitsordner der Aufgabe, mit Aufgaben-Labels (dadurch Platz- und Doppelstart-Schutz). Vor jedem Versuch Marker-Kommentar `Ausliefern: Start <Zeit>` (Muster Abnahme, überlebt Neustart). Erster Fehlschlag (`failed`, oder `running` ohne lebendes Terminal seit 5 Minuten): einmal eine Sitzung `/agent-os-openspec:60-validate #n` mit `ship_note`, die behebt und ausliefert. Zweiter Fehlschlag: „Needs you“ in Alltagssprache, nie ein Git-Auftrag; `Ausliefern: neu` setzt zurück.
5. **Stand lesen:** im Ablageordner der Workflow-Stände des Haupt-Repos, erst laufende, dann archivierte; Treffer nach der Regel von `workflow_issue_number`, jüngster gewinnt, laufend vor archiviert. Der Stand liegt je Rechner: eigenständige, nur lesende Funktion, lokal direkt aufgerufen, sonst per `hc exec --on <Rechner> --cwd <Ordner> python3 -c <Quelltext>`. Sie liefert Stand, Arbeitsordner und Pfad von `ship.py` (Plugin laut `installed_plugins.json`, sonst `.claude/scripts`). Nach einem Neustart alle Rechner mit Ordner für das Repo fragen; unlesbar → diese Aufgabe startet nicht. Folgeschritte bleiben auf demselben Rechner (`ort[n]`).
6. **Arbeitsordner:** `git worktree list --porcelain`; Treffer über `.claude/active_workflow` == Name, sonst Branch wie `ship._branch_match`; nicht eindeutig → bauen/pruefen im Repo-Ordner, ausliefern nie, sondern „Needs you“.
7. **Sitzungen:** Label `openspec.dirigent_schritt=<schritt>`. Stimmt es nicht mehr mit dem Schritt laut Stand überein und ruht die Sitzung mindestens `RUHE_S`, beendet der Dirigent sie und startet den nächsten Schritt. `starts[n]` beginnt bei Schrittwechsel neu.
8. **Einzelne Aufgabe:** `dirigent_herdr.py <Repo> '#N' --aufgabe`; Soll-Liste nur dieses Issue, Abnahme bleibt, Epic-Prüfung entfällt, Ende nach Abnahme.
9. **#705:** Der Dirigent zeigt Auslieferungs- und Deploy-Stand aus dem (auch archivierten) Stand bis `done`, `failed` als „Needs you“; dazu `workflow.py plan` ohne aktiven Workflow: jüngster archivierter mit offenem Stand. Keine Änderung an der Archivierung.
10. **Umfang:** grob 250 Zeilen App-Code (Modul ~190, `dirigent_herdr.py` ~40, `workflow.py` ~20). Wird es deutlich mehr: `workflow.py plan` aus Punkt 9 als eigenes Issue abtrennen.
11. **Alternative:** Ausliefern als Modell-Sitzung statt `ship.py`; verworfen (Regeln vor Modell, kostet je Aufgabe eine Sitzung). Würde die Vorgabe aus #1156 (kein zweites Steuerprogramm) nicht kippen.
12. **Grenzen:** Wird eine Aufgabe einzeln und zugleich im Epic geführt, erkennt das der Dirigent nur über lebende Labels; ausgeschaltete mobile Rechner werden beim Lesen des Stands übersprungen. Nachweis an einer echten Aufgabe (samt Rücksprung) ist nach dem Ausliefern nötig, Nachtbetrieb laut #1154 unbelegt.
