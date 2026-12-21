# Kontext #1368: Freigabe durch den Leitstand zählt (Stand 21.12.2026)

Auftrag (PO, wörtlich im Aufruf): PO-Entscheidung 21.12.2026, Vorrang vor allem anderen; bis Veröffentlichung und
Einschalten auf iMac, MacBook Pro, Server (rennwienix) und wild-server durchziehen. Eigener Worktree, nur dieses
Issue, kein Planungsmodus. Freigabewörter nie selbst in echte Sitzungen; Durchlauf nur mit eigenen
Wegwerf-Sitzungen, danach wegräumen. Keine Maus, keine Tasten in fremde Dialoge, kein Fenster auf dem MBP. Nur helle
Bilder. Notizdatei `changes/`. Nach /clear im selben Terminal weiter. Issue nur schließen, wenn jedes
Fertig-Kriterium mit Beleg im Issue steht. Am Ende `hc send imac/t80 "<Ergebnis in zwei Sätzen>"`, dann eigenen
Bereich zeitversetzt schließen: `herdr-app do space.close --id spa44cf8a1166661956867af772f52fe4f --confirmed true`
(eigenes Terminal t11r; Label vorher mit `hc get t11r` bestätigen).

Hinweis: In t11r läuft der Auftrag; parallel arbeiten t11n (issue-1358-rest) und t11p (issue-1344): deren Dateien meiden.

## Gemessen mit Wegwerf-Terminals (alle wieder entfernt)

- Umschlag nur bei Absender mit laufendem Agenten; Programm-Terminals (`sh`) senden nackt.
- Gleicher Rechner: `<hc from="t11y probe1368-s">PROBE-AGENT</hc>` (Adresse plus optional Name).
- MBP → iMac: `<hc from="macbook-pro/t11z">…</hc>` (Präfix = kleingeschriebener Hostname, kein Name; iMac kennt
  keine Maschinen: `hc machine ls` leer auf iMac, rennwienix, wild-server). Nur der MBP kennt alle
  (`imac` host=imacm4, `rennwienix`, `wild-server`, `debian-ha`).
- Vom iMac zum MBP geht nur per `ssh mbp '~/.local/bin/hc send …'`: dann ohne Umschlag (käme als PO an).
  Lösung: der Leitstand schreibt dort den Umschlag selbst: `<hc from="$(hostname -s)/$HC_TERMINAL_ID">approved</hc>`.
- SSH: iMac→mbp,henemm ok; rennwienix→mbp,imac ok; wild-server→niemand. Hostnamen: MacBook-Pro, imacm4,
  Rennwienix, wild-server. `~/.openspec/leitstand.json` listet je Rechner die SSH-Ziele (`rechner`).
- Leitstände: imac/t80 (agent-os-openspec, Labels vorhanden), imac/t7v gregor (Labels), wild-server/t6
  „flash-u Leitstand“ (**ohne** Labels, der im Issue genannte Fall).
- `hc ls --json` enthält keine Labels; Labels nur per `hc get <t> --json`.

## Entwurf (für die Spec)

1. Neues Modul `core/hooks/leitstand_freigabe.py`: Umschlag erkennen (ganze Nachricht ist genau ein
   `<hc from="X …">inhalt</hc>`, kein weiterer Umschlag/Marker innen); X auflösen: ohne `/` lokal `hc get`;
   mit `/` erst `hc get X`, sonst Maschine aus `hc machine ls` (name oder host = Präfix), sonst SSH-Ziel aus
   `leitstand_warten.rechner_liste()` bzw. Präfix, nur wenn Alias oder `hostname -s` dem Präfix entspricht
   (`leitstand_warten._hc` wiederverwenden, kurze Timeouts; Hook-Timeout 30 s). Prüfen:
   `openspec.rolle=leitstand` und `openspec.projekt` = Repo-Name (`git remote get-url origin`, `_norm`).
   Ablehnung mit Grund; fehlendes Label nennen samt
   `hc label $HC_TERMINAL_ID openspec.rolle=leitstand openspec.projekt=<repo>`.
2. `phase_listener.main()`: vor `_is_notification_turn` (Zeile ~675): Umschlag mit Freigabe-Phrase im Inhalt
   (`_matches(inner, approval, leading_only=True)`) → prüfen → gleicher Freigabeweg (ADR/Briefing/Spec-Inhalt)
   mit `inner`; **nur** Spec-Freigabe (kein override, stop, green, new ui). `override` vom Leitstand: Meldung,
   keine Wirkung. Alles andere bleibt wie heute. `"<hc from="` bleibt in NOTIFICATION_MARKERS.
3. Protokoll: `workflow.record_approval(data, "spec", "leitstand"|"po", reason, evidence=Terminal)`;
   transition-trigger bleibt "approval" (Wartezeit-Messung). `_auto_approved` sucht nur by=="auto".
4. Aufforderung: Wenn Spec auf Freigabe wartet (`set-briefing` im Handbetrieb bzw. `auto-approve` → human), den
   Leitstand des Projekts suchen (`hc ls --json` + `hc get`, auf Rechnern ohne Maschinen zusätzlich per SSH),
   ihm per `hc send` schreiben (Spec, Briefing, Terminal dieser Sitzung, Antwortbefehl) und nur bei Erfolg
   `data["spec_leitstand"]` setzen. Dann `end_state`/`status_note` für APPROVAL_STEP: ⏳ „Leitstand gibt die Spec
   frei“ statt ❗ (damit kein „Needs you“), `herdr_bridge._next_token` nicht "approved". Terminals mit
   „Leitstand“ im `where` ohne Rollen-Label in der Meldung nennen.
5. `core/agents/leitstand.md`: Verbot → Pflicht (Spec + Briefing gegen Ticket prüfen, selbst
   `hc send <t> approved`; remote-ohne-Verbindung: ssh-Form oben; nur echte Produktfrage an PO; nie override,
   nie PO-Geräte). Wartemeldungs-Abschnitt anpassen. `scripts/sync_cloud_agents.py` laufen lassen.
   `docs/bedienung.md`, `docs/architektur.md`, `changes/1368-leitstand-freigabe.md`.

Wichtige Stellen: `core/hooks/phase_listener.py` (NOTIFICATION_MARKERS 48-64, main 660ff, Freigabe 750-800),
`core/hooks/workflow.py` (record_approval ~2989, `_apply_spec_approval` 7713, `_end_state_steps` 806,
status_note 1837, cmd_set_briefing 5333, cmd_auto_approve 9247, APPROVAL_STEP 202),
`core/hooks/leitstand_warten.py` (`_hc` 57, `rechner_liste` 70), `core/hooks/herdr_bridge.py` ~322.
Grenze 250 Zeilen App-Code beachten.
