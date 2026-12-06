# Mini-Spec: Plan-Fenster-Übersicht für steuernde Sitzungen (#765)

## Was ändert sich
- Neues Hilfsmodul `core/hooks/lage_uebersicht.py` (kein Hook): sammelt alle herdr-Sitzungen des Projekts lokal und je Maschine aus `herdr.plan_pane.machines`, dazu Titel/Zustand der Issues (GitHub) und Registrierungen am Issue; baut daraus die Übersicht (Aufgabe, Rechner, Zustand arbeitet / wartet auf dich / ruht, Phase; erledigte Aufgaben; offene ohne Sitzung rot; nicht erreichbare Maschine sichtbar).
- Steuernde Sitzung = kein aktiver Workflow, aber ein eigener Auftrag (`.claude/auftrag/<key>.json`) mit mindestens einem Issue. Für sie öffnet `herdr_bridge.py plan-pane` das Plan-Fenster mit Token `workflow=Übersicht` (statt wie bisher gar nicht); der Aufräum-Lauf schließt es nicht mehr als „kein aktiver Workflow“.
- `workflow.py plan --watch` zeigt in diesem Fall die Übersicht statt des leeren Plans (nur wenn weder aktiver noch archivierter Workflow der Sitzung vorliegt).
- `workflow.py queue add` stößt das Öffnen des Plan-Fensters an (best effort, ohne herdr wirkungslos), damit es auch bei einem Auftrag erscheint, der erst nach dem Sitzungsstart angelegt wird.
- `config.yaml`: `herdr.plan_pane.machines: [iMac]`; Abschalten wie bisher über `herdr.plan_pane.enabled: false`.
- Version 4.43.0 (plugin.json), CHANGELOG, Doku (`docs/architektur.md`).

- **Keine feste Aufgabenliste:** Aufgaben ergeben sich allein aus Auftrag und den tatsächlich laufenden herdr-Sitzungen des Projekts. Nur die Rechnernamen, die abgefragt werden, stehen in der Einstellung (der Server immer; weitere Rechner sind Anschlüsse, keine Aufgaben).
- **Überlebt Neustart:** Das Fenster öffnet beim Sitzungsstart (SessionStart-Hook, wie das bestehende Plan-Fenster) erneut, solange der Auftrag besteht; ein vorhandenes eigenes Fenster wird wiederverwendet, nicht verdoppelt. Der Auftrag liegt auf der Platte und überdauert `/clear` und Neustart.

## Was darf sich nicht ändern
- Sitzungen mit aktivem Workflow zeigen weiter den Workflow-Plan; Sitzungen ohne Workflow und ohne Auftrag öffnen weiter kein Fenster.
- Nichts wird je in eine Sitzung getippt; nur lesende herdr-/GitHub-Abfragen. Jede Quelle darf ausfallen (fail-open), nichts wirft.
- Bestehende Tests zu Plan-Fenster (#476, #478, #493, #496) bleiben grün.

## Manuelle Test-Schritte
(entfallen, alles automatisiert)

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Übersicht (Stub-herdr mit Server-Sitzung #10 „working“ Phase „6/8 ADVERSARY“, iMac-Sitzung #11 „blocked“; Auftrag #10, #11, #12 offen, #13 erledigt): Text enthält „#10“ + „arbeitet“ + „6/8 ADVERSARY“, „#11“ + „wartet auf dich“ + „iMac“, „#12“ + „offen, keine Sitzung“, „erledigt: #13“
- [ ] Maschine, deren herdr-Aufruf scheitert: Text enthält „iMac: nicht erreichbar“, übrige Zeilen bleiben
- [ ] Sitzung mit Auftrag und ohne Workflow: Runner ruft `pane split` und setzt Token `workflow=Übersicht`; ohne Auftrag und ohne Workflow: kein `pane split`; zweiter Lauf behält das Fenster (kein zweites Split, kein `pane close`) = Neustart-Verhalten
- [ ] `plan --watch` mit Auftrag und ohne Workflow gibt die Übersicht aus; ohne Auftrag unverändert die bisherige Leeranzeige

## Acceptance Criteria
- **AC-1:** Given ein Auftrag mit offenen und erledigten Issues und laufende herdr-Sitzungen auf Server und iMac / When die Übersicht gebaut wird / Then zeigt sie je Issue Rechner, Zustand (arbeitet, wartet auf dich, ruht) und Phase, offene ohne Sitzung als „offen, keine Sitzung“ und erledigte als „erledigt: #N“.
- **AC-2:** Given ein Rechner, dessen herdr-Abfrage scheitert / When die Übersicht gebaut wird / Then steht „<Rechner>: nicht erreichbar“ im Text und alle übrigen Zeilen bleiben erhalten.
- **AC-3:** Given eine Sitzung ohne aktiven Workflow / When das Plan-Fenster geöffnet wird / Then öffnet es mit Auftrag genau einmal mit Token workflow=Übersicht (nach Neustart wiederverwendet, nie verdoppelt) und ohne Auftrag gar nicht.
- **AC-4:** Given ein Auftrag ohne Workflow / When `plan --watch` läuft / Then zeigt es die Übersicht, ohne Auftrag unverändert „Kein aktiver Workflow“.
