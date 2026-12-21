# Mini-Spec: Freigabe der Spec durch den Leitstand zählt (#1368)

PO-Entscheidung 21.12.2026: Auch das `approved` des Leitstands gibt eine Spec frei.

## Scope

- **Affected Files:** `core/hooks/leitstand_freigabe.py`, `core/hooks/phase_listener.py`, `core/hooks/workflow.py`, `core/hooks/herdr_bridge.py`, `core/agents/leitstand.md`, Doku und Tests
- **Estimated Changes:** ~230 LoC App-Code
- **Nicht dabei:** `override`, Aktionen auf den Geräten des PO, größere Cockpit-Änderungen.

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Echter Durchlauf: eine Wegwerf-Leitstand-Sitzung gibt per `hc send` die Spec einer zweiten frei, Beleg im Issue
- [ ] Veröffentlicht und auf iMac, MacBook Pro, Server und wild-server eingeschaltet
- [ ] Regressionslauf grün

## Test Plan

- `pytest tests/test_leitstand_freigabe.py -n 4` (AC-1 bis AC-10)
- `pytest tests -n 4` (Regressionslauf)

## Acceptance Criteria

- **AC-1:** Given eine wartende Spec (phase3_spec) und eine Nachricht, die vollständig aus `<hc from="X">approved</hc>` besteht, wobei X die Labels `openspec.rolle=leitstand` und `openspec.projekt=<Repo dieser Sitzung>` trägt / When der Hook sie empfängt, im Handbetrieb wie im Auto-Modus / Then ist die Spec freigegeben (phase4_approved).
- **AC-2:** Given ein Absender ohne Rolle, ein Leitstand eines anderen Projekts, ein nicht erreichbarer oder unbekannter Rechner, oder Text neben bzw. ein weiterer Umschlag in der Nachricht / When die Freigabe eintrifft / Then bleibt der Workflow unverändert, und bei einem reinen Umschlag nennt eine Meldung den Grund.
- **AC-3:** Given ein Leitstand ohne Rollen- oder Projekt-Label / When er freigibt / Then nennt die Meldung das fehlende Label und den Befehl `hc label … openspec.rolle=leitstand openspec.projekt=<repo>`.
- **AC-4:** Given ein gültiger Leitstand des Projekts / When er `override`, `go`, `stop` oder `new ui` schickt / Then hat das keine Wirkung; bei `override` sagt eine Meldung, dass es beim PO bleibt.
- **AC-5:** Given eine Freigabe über den Leitstand / When Briefing, ADR, Spec-Inhalt, Satzbau oder Verneinung eine Freigabe des PO verhindern würden / Then verhindern sie diese ebenso.
- **AC-6:** Given eine erteilte Freigabe / When der Workflow-Zustand gelesen wird / Then nennt der Eintrag in `approvals` den Freigeber: `leitstand` mit Terminal oder `po`.
- **AC-7:** Given ein X auf einem anderen Rechner (`rechner/terminal`) / When der Hook prüft / Then löst er ihn über `hc get`, die Maschinenliste oder das SSH-Ziel aus `~/.openspec/leitstand.json` auf und bleibt innerhalb des Hook-Zeitlimits von 30 Sekunden.
- **AC-8:** Given eine Spec wartet auf Freigabe (Handbetrieb oder `AUTO_APPROVE=human`) und ein Leitstand des Projekts ist erreichbar / When die Wartestelle entsteht / Then erhält er per `hc send` Spec, Briefing, Terminal und Antwortbefehl, und Fußzeile, „Needs you“ und Cockpit richten sich nicht an den PO.
- **AC-9:** Given kein Leitstand erreichbar oder das Senden scheitert / When die Spec wartet / Then bleibt die Aufforderung an den PO wie bisher; Sitzungen mit „Leitstand“ im Namen ohne Rollen-Label werden in der Meldung genannt.
- **AC-10:** Given die Agent-Definition des Leitstands / When er eine wartende Spec sieht / Then verlangt sie von ihm, Spec und Briefing gegen das Ticket zu prüfen und selbst freizugeben; an den PO gehen nur offene Produktfragen, nie `override` und nichts auf PO-Geräten.

## Was darf sich nicht ändern

- Freigabewörter im Text anderer Sitzungen, in Systemmeldungen und Teilagenten-Ergebnissen bleiben wirkungslos (#46, #1058).
- Eine getippte Freigabe des PO wirkt wie bisher; die automatische Freigabe (#470) bleibt unverändert.
- Höchstens 250 Zeilen App-Code.

## Umsetzung

- Neu: `core/hooks/leitstand_freigabe.py` (Umschlag erkennen, Absender prüfen, Leitstand suchen und anschreiben).
- `core/hooks/phase_listener.py`: Prüfung vor dem Überspringen von Harness-Nachrichten; nur Spec-Freigabe.
- `core/hooks/workflow.py`: Freigeber protokollieren; Leitstand nach `set-briefing`/`auto-approve` anschreiben; Endzustand ⏳ „Leitstand gibt die Spec frei“.
- `core/hooks/herdr_bridge.py`: dann kein `next=approved`.
- `core/agents/leitstand.md` (+ `scripts/sync_cloud_agents.py`), `docs/bedienung.md`, `docs/architektur.md`, `changes/1368-leitstand-freigabe.md`.

## Bekannte Grenzen

- Labels und Umschlag kann jede Sitzung selbst setzen oder schreiben. Das ist eine Leitplanke gegen Versehen, keine Fälschungssicherung (#734).
- Von einem Rechner ohne Maschinenliste aus (z. B. iMac → MacBook Pro) kommt `hc send` über SSH ohne Umschlag an; der Leitstand schreibt ihn dort selbst.

## Manuelle Test-Schritte

Keine für den PO. Claude belegt den echten Durchlauf mit zwei eigenen Wegwerf-Sitzungen über `hc send`, legt den Beleg ins Issue und räumt sie weg.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_leitstand_freigabe.py`: AC-1 bis AC-9 (Handbetrieb und Auto-Modus, alle Ablehnungsfälle), AC-10 als Textprüfung.
