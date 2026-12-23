# Mini-Spec: Keine Übernahme von Tickets, die eine Sitzung auf einem anderen Rechner hält (#1503)

Issue: #1503 · Weg: Fast Track

## Befund (belegt am Bearbeitungsverlauf des Registrierungs-Kommentars an #1490, 23.12.2026)

- 08:15:59 UTC registriert mbp/t162 `fix-1490-cockpit-neuladen` (Status aktiv, „Erreichbar: Herdr-App t162“).
- 08:23:58 UTC startet imac/t92 denselben Workflow ohne `--uebernehmen`: Abbruch, eigener Eintrag
  „zurückgezogen“ (Schutz wirkt).
- 08:24:06 UTC startet t92 mit `--uebernehmen`; um 08:24:07 setzt `issue_claim._decide` den Eintrag von t162
  auf „übernommen“ (um 08:27 von Hand zurückgestellt). `_decide` übernimmt jeden fremden aktiven Eintrag
  ungeprüft; die Sitzung hatte nur `hc ls` des iMac gesehen (dort keine verbundenen Rechner, t162 fehlt).
- Zweite Ursache: `workflow.handoff_route` nimmt das erste offene Auftrags-Issue ungleich dem eigenen,
  ohne Blick auf fremde Registrierungen. So kam #1490 überhaupt als Folgeticket zu t92.

## Scope

- `core/hooks/claim_inhaber.py` (neu), `core/hooks/issue_claim.py` (`_decide`, Meldung),
  `core/hooks/workflow.py` (`handoff_route`, `cmd_handoff`), `core/commands/00-intake.md` (+ Generat),
  Notizdatei `changes/1503-claim-fremder-rechner.md`, Tests `tests/test_claim_fremder_rechner_1503.py`.
- Nicht dabei: Cloud-Sitzungen prüfen, Kommentarformat ändern, `next-ticket.sh`.

## Acceptance Criteria

- **AC-1:** Neues Hilfsmodul `core/hooks/claim_inhaber.py` (kein Hook, nur Standardbibliothek, wirft nie):
  `terminals()` liefert die Terminals aller erreichbaren Rechner (lokal `hc ls --json`, dazu je ssh-Alias aus
  `issue_claim.rechner`, Standard `mbp`, `mba`, `imac`, `henemm`, per `ssh <alias> ~/.local/bin/hc ls --json`,
  parallel, Zeitlimit) und die Namen der nicht erreichbaren Rechner. Ein Alias, den die ssh-Konfiguration
  dieses Rechners nicht kennt (`ssh -G` liefert den Alias selbst als `hostname`), wird übersprungen und zählt
  nicht als unerreichbar.
- **AC-2:** `claim_inhaber.lage(eintrag, terminals, unerreichbar)` beurteilt einen fremden aktiven Eintrag:
  `lebt`, wenn ein Terminal mit der ID aus „Herdr-App <ID>“ auf irgendeinem Rechner läuft (Status nicht
  `ended`); `unklar`, wenn es nirgends läuft, aber ein Rechner nicht erreichbar war oder der lokale
  `hc ls` nicht lesbar ist; `tot`, wenn es auf allen Rechnern fehlt bzw. beendet ist. Einträge ohne
  „Herdr-App <ID>“ (Cloud, Terminal, altes herdr) sind nicht prüfbar und ergeben `ungeprueft`. Ist die ID
  die der eigenen Sitzung (`HC_TERMINAL_ID`), ergibt das `eigen`.
- **AC-3:** `workflow.py start … --uebernehmen` (und `claim nachholen … --uebernehmen`) übernimmt einen
  fremden Eintrag nur bei `tot`, `eigen` oder `ungeprueft` mit Eintrag älter als 12 Stunden (letzte Aktualisierung).
  Bei `lebt`, `unklar` oder `ungeprueft` jünger als 12 Stunden (Meldung nennt dann das Alter) bleibt der fremde Eintrag aktiv, der eigene wird zurückgezogen, kein Workflow
  entsteht (Exit 1), und die Meldung sagt in Klartext, dass die Sitzung `<ID>` noch läuft bzw. welcher
  Rechner nicht erreichbar war und dass deshalb nicht übernommen wird; sie bietet `--uebernehmen` nicht
  erneut an.
- **AC-4:** `workflow.py handoff` überspringt beim Wählen des nächsten Auftrags-Issues jedes Issue, das ein
  fremder aktiver Eintrag mit `lebt`, `unklar` oder `ungeprueft` hält, oder dessen Nummer ein anderes
  Terminal dieses Repos als Label `openspec.ticket` trägt. Übersprungene Nummern stehen in einer Zeile
  `BELEGT=<n>[,<m>…]` direkt nach `NEXT=`. Sind alle belegt, gilt `NEXT=none` und `HANDOFF=none`.
  Lesefehler bei `gh` lassen das Issue wählbar (der Start-Schutz greift dann weiterhin).
- **AC-5:** `core/commands/00-intake.md` sagt, dass `--uebernehmen` eine laufende Sitzung auf jedem
  Rechner ablehnt; `skills/` neu generiert; Notizdatei `changes/1503-claim-fremder-rechner.md` liegt bei (Version und CHANGELOG setzt `release.yml`, #1326).

## Was darf sich nicht ändern

- Start ohne `--uebernehmen` bricht bei fremdem aktiven Eintrag weiter ab, wie bisher.
- Kill-Switch `issue_claim.enabled: false` / `OPENSPEC_ISSUE_CLAIM=0` schaltet auch die neue Prüfung ab.
- Kommentartext am Issue bleibt ohne Rechner-Adressen, Pfade und `@`.
- Kein Netzaufruf in Tests: `ssh`, `hc` und `gh` werden in allen Tests ersetzt.

## Test Plan

1. `lage`: Inhaber t162 nur auf entferntem Rechner laufend → `lebt`; entfernter Rechner unerreichbar und
   t162 lokal nicht da → `unklar`; alle erreichbar, t162 nirgends → `tot`; Status `ended` → `tot`;
   Cloud-Eintrag → `ungeprueft`; eigene ID → `eigen`.
2. `terminals()`: unbekannter ssh-Alias wird übersprungen; ssh-Fehler → Rechner in `unerreichbar`.
3. `register(take_over=True)` mit simuliertem Inhaber auf entferntem Rechner (lebt bzw. unklar): kein PATCH
   auf „übernommen“, Ergebnis `conflict`; bei `tot`: Übernahme wie bisher.
4. `workflow.py start … --uebernehmen` gegen lebenden entfernten Inhaber: Exit 1, Meldung nennt t162, kein
   Workflow-File.
5. `handoff`: Auftrag [1490, 1491], #1490 von lebendem entferntem Inhaber gehalten → `NEXT=1491`,
   `BELEGT=1490`; beide belegt → `NEXT=none`.
6. Text-Tests AC-5.
7. `ungeprueft` (Cloud-Eintrag), zwei Fälle: 13 h alt → Übernahme; 1 h alt → `conflict`, Meldung nennt das Alter („vor 1 Stunde aktualisiert“) und bietet `--uebernehmen` nicht erneut an.
8. `handoff`: Issue ohne Eintrag, aber Nummer als Label `openspec.ticket` eines anderen Terminals → übersprungen
   und in `BELEGT`; `gh`-Lesefehler beim Eintrag → Issue bleibt wählbar.

## Klarstellungen (Leitstand-Entscheidung 2026-12-23, technisch)

- Nicht prüfbare Inhaber (Cloud, Terminal, altes herdr: `ungeprueft`) werden nur übernommen, wenn ihr
  Eintrag seit mindestens 12 Stunden nicht aktualisiert wurde; jünger → abgelehnt, die Meldung nennt das Alter des Eintrags.
  Bei der Folgeticket-Wahl (AC-4) werden `ungeprueft`-Einträge jeder Art übersprungen.

## Definition of Done

- Alle Tests des Test Plans grün, betroffene Bestandstests (`issue_claim`, `handoff`) grün.
- Echter Lauf: `claim_inhaber` sieht vom iMac aus die Terminals des MacBook Pro (Beleg am Issue).
- Version veröffentlicht, Issue geschlossen.
