# Adversary Dialog — fix-1676-freigabe-fortsetzung
Spec: docs/specs/fast/freigabe-fortsetzung-1676.md
Datum: 2026-12-26 23:40

## Checkliste
- [x] **AC-1:** Given der Helfer sieht in der Eingabezeile genau die gesperrte Freigabe-Eingabe (nur Freigabe-Wort, auch eingerahmt in `<hc from="…">…</hc>`) / When er die Zeile liest / Then löscht er diesen Text mit Rücktasten und leert danach normal mit `/clear`, ohne die Ruhezeit abzuwarten. — Beleg: 362 passed
- [x] **AC-2:** Given in der Eingabezeile steht anderer Text (echter angefangener Text des PO) / When der Helfer die Zeile liest / Then tippt er unverändert keine Taste und verhält sich wie bisher (Ruhezeit, Ersatzsitzung), die Rücktasten treffen nie fremden Text. — Beleg: 362 passed
- [x] **AC-3:** Given das Terminal des Helfers ist beendet (`hc get` meldet `finished` oder nicht gefunden) oder `hc attach` liefert keinen Bildschirm / When der Helfer prüft, bevor er wartet oder eine Ersatzsitzung startet / Then endet er mit Protokollzeile und startet keine Ersatzsitzung. — Beleg: 362 passed
- [x] **AC-4:** Given das Selbst-Leeren (Helfer-Marke) für das eigene Terminal steht aus / When die Sitzung `hc kill $HC_TERMINAL_ID` über Bash ausführt / Then hält `bash_gate` den Befehl an und nennt `SCHLIESSEN=nichts` als Grund; ohne ausstehendes Selbst-Leeren und für fremde Terminals bleibt `hc kill` frei. — Beleg: 362 passed
- [ ] **AC-5 (nachgelagert):** Given eine Freigabe per `hc send approved` bei `CONTEXT_HANDOFF=on` / When der Ablauf einmal durchläuft / Then entsteht genau eine Fortsetzung (ein `/clear`, ein Auftrag), nachgewiesen im Echtlauf mit Wegwerf-Sitzung und Eintrag in `~/.openspec/kontext.log`. — NACHGELAGERT

## Dialog

### Runde 1
**Adversary:** AC-1/AC-2: Rücktasten dürfen nie fremden Text treffen. Varianten Wort+Zusatz, Umschlag+Zusatz, mehrzeilig, Leerzeichen, verschachtelter Umschlag.
**Implementierer:** Direkt gegen _gesperrte_freigabe geprüft: "approved\nfoo", "<hc..>approved</hc>x", "<hc..>approved\nmehr</hc>", verschachtelt, "freigabe bitte", leer, _KEIN_SCHIRM -> alle False. Nur "approved", Umschlag, "approved  ", "approved." -> True. Tests test_ac1_* und test_ac2_foreign_text_gets_no_key (6 Varianten) grün. Nach dem Löschen höchstens einmal (geloescht-Flag), steht dann noch Text, keine weitere Taste.
Code reference: core/hooks/herdr_kontext.py:758

### Runde 2
**Adversary:** AC-3/AC-4: Terminal-beendet darf laufende Terminals nie beenden; bash_gate fail-open und nur eigenes Terminal.
**Implementierer:** _beendet gibt nur bei finished oder not_found (bei rc!=0) True; Exception, Timeout, leere/ungültige Antwort, fehlender Status -> False (laufend). _warte_fertig bestätigt zusätzlich per _beendet. Kein-Bildschirm beendet nur zusammen mit beendetem Terminal (Klarstellung). bash_gate: _selbst_leeren_aussteht fängt BaseException -> False; fremde Terminals, fehlende/alte Marke, andere Sitzung, echo-Text bleiben frei (Tests). Lauf: 362 passed (neue Tests + test_herdr_kontext_* + test_bash_gate_*) mit -n 4.
Code reference: core/hooks/bash_gate.py:2501

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
**VERIFIED**

AC-1 bis AC-4 bewiesen, 362 Tests grün, nur LOW-Anmerkung: "approved\n" sendet eine Rücktaste zuviel (harmlos). AC-5 Echtbeleg offen, vom Orchestrator nachzureichen.

## Geprüfte Dateien

- sha256:874c08d073c105efe499be71364dfc8e61cb4d042a9c0c30cfeecb3a0d571c67  core/hooks/bash_gate.py
- sha256:de5faf534a9757d9ae2a758e6b992f9111e47e6e044d8eb06ddd09bf534a4275  core/hooks/herdr_kontext.py

## Prüfbasis

- base: 84e3b00aa6bb9eb104d2a057d6cece9bf295a2a5
- blob:fb7f8d8690fd98f19d4948f460d9302e6bb4ff93  core/hooks/bash_gate.py
- blob:c4a0dad60a39e3e5d13dd7cf4f821ffbd382bebf  core/hooks/herdr_kontext.py
- fp:5b6b485076d191cf0baaca354da3ee4d1b1cd9bd622a648c6e8ec7e8b9715e7e  core/hooks/bash_gate.py
- fp:71a5041436f404608bbe5b920849803cd7712b08e4410bfad3a73f1da9b3ed9c  core/hooks/herdr_kontext.py
