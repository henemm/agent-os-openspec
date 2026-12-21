# Adversary Dialog — issue-1368-leitstand-freigabe
Spec: docs/specs/fast/issue-1368-leitstand-freigabe.md
Datum: 2026-12-21 08:08

## Checkliste
- [x] **AC-1:** Given eine wartende Spec (phase3_spec) und eine Nachricht, die vollständig aus `<hc from="X">approved</hc>` besteht, wobei X die Labels `openspec.rolle=leitstand` und `openspec.projekt=<Repo dieser Sitzung>` trägt / When der Hook sie empfängt, im Handbetrieb wie im Auto-Modus / Then ist die Spec freigegeben (phase4_approved).
- [x] **AC-2:** Given ein Absender ohne Rolle, ein Leitstand eines anderen Projekts, ein nicht erreichbarer oder unbekannter Rechner, oder Text neben bzw. ein weiterer Umschlag in der Nachricht / When die Freigabe eintrifft / Then bleibt der Workflow unverändert, und bei einem reinen Umschlag nennt eine Meldung den Grund.
- [x] **AC-3:** Given ein Leitstand ohne Rollen- oder Projekt-Label / When er freigibt / Then nennt die Meldung das fehlende Label und den Befehl `hc label … openspec.rolle=leitstand openspec.projekt=<repo>`.
- [x] **AC-4:** Given ein gültiger Leitstand des Projekts / When er `override`, `go`, `stop` oder `new ui` schickt / Then hat das keine Wirkung; bei `override` sagt eine Meldung, dass es beim PO bleibt.
- [x] **AC-5:** Given eine Freigabe über den Leitstand / When Briefing, ADR, Spec-Inhalt, Satzbau oder Verneinung eine Freigabe des PO verhindern würden / Then verhindern sie diese ebenso.
- [x] **AC-6:** Given eine erteilte Freigabe / When der Workflow-Zustand gelesen wird / Then nennt der Eintrag in `approvals` den Freigeber: `leitstand` mit Terminal oder `po`.
- [x] **AC-7:** Given ein X auf einem anderen Rechner (`rechner/terminal`) / When der Hook prüft / Then löst er ihn über `hc get`, die Maschinenliste oder das SSH-Ziel aus `~/.openspec/leitstand.json` auf und bleibt innerhalb des Hook-Zeitlimits von 30 Sekunden.
- [x] **AC-8:** Given eine Spec wartet auf Freigabe (Handbetrieb oder `AUTO_APPROVE=human`) und ein Leitstand des Projekts ist erreichbar / When die Wartestelle entsteht / Then erhält er per `hc send` Spec, Briefing, Terminal und Antwortbefehl, und Fußzeile, „Needs you“ und Cockpit richten sich nicht an den PO.
- [x] **AC-9:** Given kein Leitstand erreichbar oder das Senden scheitert / When die Spec wartet / Then bleibt die Aufforderung an den PO wie bisher; Sitzungen mit „Leitstand“ im Namen ohne Rollen-Label werden in der Meldung genannt.
- [x] **AC-10:** Given die Agent-Definition des Leitstands / When er eine wartende Spec sieht / Then verlangt sie von ihm, Spec und Briefing gegen das Ticket zu prüfen und selbst freizugeben; an den PO gehen nur offene Produktfragen, nie `override` und nichts auf PO-Geräten.

## Dialog

### Runde 1
**Adversary:** Beweis je Punkt. Gezielte Tests (Listener als echter Prozess gegen Attrappen): 284 bestanden, 0 fehlgeschlagen, 1 übersprungen (test_leitstand_freigabe, autonomy 469, herdr_sidebar 466, fremde_nachrichten 1058, spec_ampel 470, phase_listener*). Keine Vollsuite (Vorgabe), kein `qa_gate.py --run`.
**Implementierer:** (nicht beteiligt, nur Code und Spec gelesen)

Confirmation:
  AC: AC-1
  Code reference: core/hooks/phase_listener.py:703
  Evidence: geprüfter Umschlag umgeht den Notification-Skip, Freigabe in Handbetrieb und Auto-Modus (Tests und eigene Sonde). Einschränkung siehe F002.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/phase_listener.py:720
  Evidence: override/stop/cont/green werden geleert, new ui ausgeschlossen (Zeile 857), override meldet "gibt nur der PO". Sonde "approved new ui": freigegeben, is_new_ui None. Sonde "passt, go": keine Freigabe.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/phase_listener.py:706
  Evidence: nach der Prüfung läuft derselbe Freigabe-Pfad (Briefing/ADR/Spec-Gate). Sonden "approved?", "nicht approved", "approved, aber erst morgen": phase3_spec.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/phase_listener.py:818
  Evidence: record_approval mit by=leitstand und evidence=Terminal bzw. by=po. `_auto_freigabe` und `_auto_approved` werten nur by==auto, der neue Eintrag ändert dort nichts.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/leitstand_freigabe.py:98
  Evidence: hc get, Maschinenliste, SSH-hostname in dieser Reihenfolge, Gesamtfrist 15 s. Sonde mit 6 Rechnern und 8 s trägem hc: Hook endet nach 12,5 s. Übergabe (#835) läuft erst nach dem Speichern, die Freigabe geht bei Abbruch nicht verloren.
  Status: CONFIRMED

Nur-Leitstand-Angriffe (Systemmeldung, Teilagenten-Ergebnis, Text mit Umschlag darin, zwei Umschläge, Marker innen): fullmatch in core/hooks/leitstand_freigabe.py:19 und Innen-Verbotsliste weisen alles ab. Der Leitstand kann nur phase3_spec freigeben (core/hooks/phase_listener.py:658).

### Runde 2
**Adversary:** Gegenprobe am echten System (nur lesend: `hc ls`, `hc get`, `hc machine ls` lokal, imac, rennwienix) und Grenzfälle mit eigener Sonde.
**Implementierer:** (nicht beteiligt)

Finding:
  ID: F001
  Severity: CRITICAL
  Category: spec_violation
  Code reference: core/hooks/leitstand_freigabe.py:156
  Description: Der Rechnerzusatz der Antwortadresse hängt nur daran, ob der Leitstand per SSH gefunden wurde (`rechner`). Das lokale `hc ls` listet aber auch die Terminals verbundener Maschinen (real: "imac/t1t", "rennwienix/t3t"), und "" wird zuerst abgesucht. Ein Leitstand "imac/t7v" bekommt darum `Terminal t9` und `hc send t9 approved`.
  Spec requirement: AC-8 (Terminal und Antwortbefehl), AC-7
  Conflict: Auf dem iMac (`hc machine ls` leer) bezeichnet "t9" das iMac-eigene Terminal t9, nicht die wartende Sitzung. Die wartende Spec wird nie freigegeben, der PO wird nicht gefragt, und eine zufällig dort wartende Spec desselben Projekts würde ungeprüft freigegeben (gültiger Umschlag eines echten Leitstands). Sonde: sent = [to imac/t7v, "... Terminal t9 ... hc send t9 approved"]. Die Test-Attrappe listet im lokalen `hc ls` nie entfernte Adressen und übersieht das.
  Zusatz: Im SSH-Fund-Fall lautet die Adresse "macbook-pro/t9". Der iMac kann das mit `hc send` nicht auflösen (SSH-Ziel heißt `mbp`), die Meldung nennt weder SSH-Weg noch Umschlag.
  Remediation: Adresse mit "/" als entfernt behandeln; dann immer `<hostname>/<selbst>` plus den fertigen Rückweg (hc send über Maschine bzw. SSH-Befehl mit Umschlag) melden. Test mit "imac/t7v" im lokalen `hc ls`.

Finding:
  ID: F002
  Severity: HIGH
  Category: edge_case
  Code reference: core/hooks/leitstand_freigabe.py:19
  Description: Der Ausdruck verlangt `>` direkt nach dem from-Attribut. Das im installierten `hc` eingebaute Handbuch zeigt auch `<hc from="t3 lead" reach="hc send t3 when done or stuck">Review x.rs</hc>` (Vorlage `" reach="hc send ` im Binary).
  Spec requirement: AC-1, AC-2
  Conflict: Sonde mit dieser Form von einem gültigen Leitstand: bleibt phase3_spec, keine Meldung zum Grund. Wann `hc` das Attribut setzt, ist nicht belegt (vermutlich Eltern an Kind, also Leitstand an eine von ihm per `hc run` ohne `--no-parent` gestartete Sitzung). Unter 92 real empfangenen Umschlägen kam es nicht vor.
  Remediation: weitere Attribute nach from zulassen; Test dazu; Bedingung im echten Durchlauf mit Wegwerf-Elternsitzung prüfen.

Finding:
  ID: F003
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/workflow.py:1950
  Description: `spec_leitstand` bleibt stehen, solange kein neues set-briefing im Handbetrieb bzw. auto-approve läuft. Es gibt weder Frist noch Lebenszeichen-Prüfung.
  Spec requirement: AC-8 / AC-9
  Conflict: Antwortet der Leitstand nicht (beendet, abgestürzt, F001) oder wird die Spec danach geändert, bleiben Fußzeile "Du musst nichts tun" und leeres `next`; der PO wird nie gefragt. Sonde: Spec geändert und Attrappe entfernt, Vermerk sagt weiter "Leitstand t5 gemeldet". Die Spec regelt nur das Scheitern beim Senden.
  Remediation: Merker an Spec-Hash und Zeit binden; nach Frist oder bei nicht mehr erreichbarem Leitstand zurück zur PO-Aufforderung.

Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/leitstand_freigabe.py:140
  Description: Die Suche nach "Leitstand" ohne Rollen-Label liest nur `where`, nicht `name` (reale `hc ls`-Einträge haben teils nur `name`).
  Spec requirement: AC-9
  Conflict: Eine per `hc run --name leitstand` gestartete Sitzung wird nicht genannt.
  Remediation: `where` und `name` prüfen.

Confirmation:
  AC: AC-2
  Code reference: core/hooks/leitstand_freigabe.py:109
  Evidence: ohne Rolle, fremdes Projekt, unbekannt/nicht erreichbar mit Meldung; Zusatztext und zweiter Umschlag bleiben wirkungslos. Ausnahme reach-Form siehe F002.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/leitstand_freigabe.py:109
  Evidence: fehlende Labels werden benannt, Befehl `hc label ... openspec.rolle=leitstand openspec.projekt=<repo>`.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/leitstand_freigabe.py:145
  Evidence: ohne Leitstand oder bei Sendefehler bleibt `spec_leitstand` leer (core/hooks/workflow.py:9290). Nebenbefund F004.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/agents/leitstand.md:47
  Evidence: Abschnitt "Spec freigeben": gegen das Ticket prüfen, selbst freigeben, nur Produktfragen an den PO; nie override/go, nichts auf PO-Geräten.
  Status: CONFIRMED

AC-8: BROKEN (F001). Fußzeile, `next` leer (core/hooks/herdr_bridge.py:333) und `turn` nicht "du" sind für den gemeldeten Fall belegt; Terminal und Antwortbefehl sind bei entferntem Leitstand falsch.
Code reference: core/hooks/herdr_bridge.py:333
Code reference: core/hooks/workflow.py:9290

"Was darf sich nicht ändern": fremde Sitzungen, Systemmeldungen, Teilagenten bleiben wirkungslos (core/hooks/phase_listener.py:706); getippte und automatische PO-Freigabe unverändert; App-Code rund 230 Zeilen (< 250). Geändert in tests/test_autonomy_schalter_469.py: berechtigt, AC-6 verlangt das Protokoll im Listener, `autonomy_mode` bleibt auch dort verboten. Die Anpassungen in spec_ampel_470 (by=po), sidebar_466 (Zeitstempel) und 1058 (hc-Attrappe) sind ebenfalls sachlich begründet.

### Runde 3
**Adversary:** Nachprüfung der vier Fixes mit eigenen Sonden (Listener und CLI als echte Prozesse, hc/ssh nur Attrappen). Gezielte Tests einschließlich Leitstand- und Cloud-Agenten-Tests: 375 bestanden, 0 fehlgeschlagen, 1 übersprungen; `sync_cloud_agents.py --check` synchron. Zeilenverweise der Runden 1 und 2 sind auf den neuen Stand gezogen; deren Befunde beschreiben den Stand vor den Fixes.
**Implementierer:** F001 bis F004 als behoben gemeldet.

Confirmation:
  AC: AC-8
  Code reference: core/hooks/leitstand_freigabe.py:156
  Evidence: F001 behoben. Lokal gelisteter "imac/t7v" erhält `macbook-pro/t9` und den SSH-Befehl. Der Befehl lief in sh, zsh und bash durch beide Shells und ergab `<hc from="imacm4/t7v">approved</hc>`; dieser Umschlag gab die Spec frei (by=leitstand, evidence=imacm4/t7v).
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/agents/leitstand.md:55
  Evidence: die SSH-Form der Agent-Definition expandiert die $-Werte beim Leitstand und ergibt denselben gültigen Umschlag (zsh-Sonde); `.claude/agents` ist mitgezogen.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/leitstand_freigabe.py:19
  Evidence: F002 behoben. Die reach-Form gibt frei. Keine neue Lücke: Zusatztext, zweiter Umschlag, verschachtelter Umschlag, `<`/`>` im Attribut, Attribut ohne Leerraum, Attribut vor from, Zeilenumbruch nach `<hc` und `</hc >` werden abgewiesen; keine Laufzeitfalle (höchstens 0,002 s bei 200 000 Zeichen).
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/leitstand_freigabe.py:140
  Evidence: F004 behoben. Sitzung nur mit `name` "leitstand-x" wird genannt.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/phase_listener.py:658
  Evidence: Ablehnungen mit Grund unverändert, fremde Formen bleiben wirkungslos.
  Status: CONFIRMED

F003 teilweise behoben (core/hooks/workflow.py:5417): neues set-briefing löscht den Merker, auch im Auto-Modus und ohne erreichbaren Leitstand.

Finding:
  ID: F003
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/workflow.py:1950
  Description: Rest offen. Ohne neues set-briefing gibt es weder Frist noch Erreichbarkeitsprüfung; auch eine geänderte Spec lässt `spec_leitstand` stehen (Sonde bestätigt).
  Spec requirement: keine (AC-9 regelt nur das Scheitern beim Senden)
  Conflict: Antwortet der Leitstand nach erfolgreichem Senden nie, wird der PO nicht gefragt. Kein Verstoß gegen die Spec; eine getippte Freigabe des PO wirkt weiterhin.
  Remediation: Folge-Issue: Merker an Spec-Hash und Frist binden, danach zurück zur PO-Aufforderung.

Finding:
  ID: F005
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/leitstand_freigabe.py:164
  Description: Der SSH-Befehl nennt als Ziel den Hostnamen (`ssh macbook-pro`, auf dem iMac heißt das Ziel `mbp`); umgekehrt heißt der iMac in der Maschinenliste `imac`, nicht `imacm4`.
  Spec requirement: AC-8 (Antwortbefehl)
  Conflict: Der Befehl läuft dort nicht wörtlich; die Meldung sagt das und nennt das Beispiel, der Leitstand muss den Namen ersetzen. Er scheitert sichtbar und gibt nichts Falsches frei.
  Remediation: im echten Durchlauf iMac -> MacBook Pro prüfen; bei Bedarf SSH-Namen je Rechner hinterlegen.

"Was darf sich nicht ändern": unverändert erfüllt; App-Code rund 225 Zeilen (149 neu nicht leer, 75 hinzugefügt in bestehenden Hooks), unter 250.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
F001, F002, F004 behoben; F003 teilweise (Rest MEDIUM, außerhalb der Spec); F005 LOW.
Tests (gezielt, keine Vollsuite): 375 passed, 0 failed, 1 übersprungen.
Checklist: 10/10 belegt. Der echte Durchlauf per `hc send` (Definition of Done) steht noch aus.

## Geprüfte Dateien

- sha256:2f8a4408571267fafef55985968d8bdaebe21a87232ca48ee56bbe4fdc0f15e6  core/agents/leitstand.md
- sha256:4fe0b14dc5d4f80fe64d0504a7746e227ba874639d6a793cc46c6624ea0de8a9  core/hooks/herdr_bridge.py
- sha256:358697343e3eec0b70779f6dc1c9af10c73a505928a884ebf1b94f3f1bb3172f  core/hooks/leitstand_freigabe.py
- sha256:d9a2247377ef9dce85409fe611e036f2b554034c8211e3e02ce57cdbaf6de1be  core/hooks/phase_listener.py
- sha256:eea742c2f65a24d72f8377bd7382fcd2d02bdef72a8d4913aaf0888262f38949  core/hooks/workflow.py

## Prüfbasis

- base: 8d94ca6ab372f97badffc35f86b554e79e2e79f6
- blob:4d15a23719ca9518162bce4570be5f8f43613183  core/agents/leitstand.md
- blob:38d96490f694918387e8d5149b6a1eff32354b8d  core/hooks/herdr_bridge.py
- blob:ad67085b92688a02d22b4900f85616eb723dc7d3  core/hooks/leitstand_freigabe.py
- blob:524e4182339aed4f71aec4c48fd2b1d8e5c985fe  core/hooks/phase_listener.py
- blob:4e1e416aa65171d1ec2a53f50e818913644eb7a4  core/hooks/workflow.py
- fp:2e239b51cba431cbf3babcac48bb82393edc943d032f29b172fa2b531e72064f  core/agents/leitstand.md
- fp:e02a7ba679d2a9c47cb5ddd79a92d176a0f8683a8765ae49ccb6626435d623f7  core/hooks/herdr_bridge.py
- fp:2ddfff5a01d7af037c1278943b868ea725b1a5f99fe5d0a6ccb7d660672c8b01  core/hooks/leitstand_freigabe.py
- fp:506ca534bef961dbb01bb2ee617b3b70bb1c26fd8c13039aca5672b1eb637e36  core/hooks/phase_listener.py
- fp:d0b7614b0b0d002a3f7ecf976507f6eb894dde33205c568690e73bbebc021d5e  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:2f8a4408571267fafef55985968d8bdaebe21a87232ca48ee56bbe4fdc0f15e6  core/agents/leitstand.md
- sha256:4fe0b14dc5d4f80fe64d0504a7746e227ba874639d6a793cc46c6624ea0de8a9  core/hooks/herdr_bridge.py
- sha256:358697343e3eec0b70779f6dc1c9af10c73a505928a884ebf1b94f3f1bb3172f  core/hooks/leitstand_freigabe.py
- sha256:d9a2247377ef9dce85409fe611e036f2b554034c8211e3e02ce57cdbaf6de1be  core/hooks/phase_listener.py
- sha256:eea742c2f65a24d72f8377bd7382fcd2d02bdef72a8d4913aaf0888262f38949  core/hooks/workflow.py

## Prüfbasis

- base: 8d94ca6ab372f97badffc35f86b554e79e2e79f6
- blob:4d15a23719ca9518162bce4570be5f8f43613183  core/agents/leitstand.md
- blob:38d96490f694918387e8d5149b6a1eff32354b8d  core/hooks/herdr_bridge.py
- blob:ad67085b92688a02d22b4900f85616eb723dc7d3  core/hooks/leitstand_freigabe.py
- blob:524e4182339aed4f71aec4c48fd2b1d8e5c985fe  core/hooks/phase_listener.py
- blob:4e1e416aa65171d1ec2a53f50e818913644eb7a4  core/hooks/workflow.py
- fp:2e239b51cba431cbf3babcac48bb82393edc943d032f29b172fa2b531e72064f  core/agents/leitstand.md
- fp:e02a7ba679d2a9c47cb5ddd79a92d176a0f8683a8765ae49ccb6626435d623f7  core/hooks/herdr_bridge.py
- fp:2ddfff5a01d7af037c1278943b868ea725b1a5f99fe5d0a6ccb7d660672c8b01  core/hooks/leitstand_freigabe.py
- fp:506ca534bef961dbb01bb2ee617b3b70bb1c26fd8c13039aca5672b1eb637e36  core/hooks/phase_listener.py
- fp:d0b7614b0b0d002a3f7ecf976507f6eb894dde33205c568690e73bbebc021d5e  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:2f8a4408571267fafef55985968d8bdaebe21a87232ca48ee56bbe4fdc0f15e6  core/agents/leitstand.md
- sha256:868f92f7959d9b490edc56d2f552f90e3003a239a74a496d9da5850b68d7d73f  core/hooks/herdr_bridge.py
- sha256:358697343e3eec0b70779f6dc1c9af10c73a505928a884ebf1b94f3f1bb3172f  core/hooks/leitstand_freigabe.py
- sha256:d9a2247377ef9dce85409fe611e036f2b554034c8211e3e02ce57cdbaf6de1be  core/hooks/phase_listener.py
- sha256:eea742c2f65a24d72f8377bd7382fcd2d02bdef72a8d4913aaf0888262f38949  core/hooks/workflow.py

## Prüfbasis

- base: e1bfdcf1e66f333c817d0373c67dc1073fbbd811
- blob:4d15a23719ca9518162bce4570be5f8f43613183  core/agents/leitstand.md
- blob:9b622d3fb8855b850d4d3d5f03a8bcfc296c33b5  core/hooks/herdr_bridge.py
- blob:ad67085b92688a02d22b4900f85616eb723dc7d3  core/hooks/leitstand_freigabe.py
- blob:524e4182339aed4f71aec4c48fd2b1d8e5c985fe  core/hooks/phase_listener.py
- blob:4e1e416aa65171d1ec2a53f50e818913644eb7a4  core/hooks/workflow.py
- fp:2e239b51cba431cbf3babcac48bb82393edc943d032f29b172fa2b531e72064f  core/agents/leitstand.md
- fp:e02a7ba679d2a9c47cb5ddd79a92d176a0f8683a8765ae49ccb6626435d623f7  core/hooks/herdr_bridge.py
- fp:2ddfff5a01d7af037c1278943b868ea725b1a5f99fe5d0a6ccb7d660672c8b01  core/hooks/leitstand_freigabe.py
- fp:506ca534bef961dbb01bb2ee617b3b70bb1c26fd8c13039aca5672b1eb637e36  core/hooks/phase_listener.py
- fp:d0b7614b0b0d002a3f7ecf976507f6eb894dde33205c568690e73bbebc021d5e  core/hooks/workflow.py
