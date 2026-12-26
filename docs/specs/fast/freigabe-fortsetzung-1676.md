# Mini-Spec: Freigabe per hc send setzt genau eine frische Sitzung fort (#1676)

Ursache und Codestellen: Issue #1676, Kommentar „Intake und Ursache“. Ablauf: `phase_listener._approval_handoff`
sperrt die Freigabe-Eingabe, Claude Code legt sie in die Eingabezeile zurück, der Helfer aus
`herdr_kontext.leeren_starten` hält sie für angefangenen Text des PO und leert nie.

## Acceptance Criteria
- **AC-1:** Given der Helfer sieht in der Eingabezeile genau die gesperrte Freigabe-Eingabe (nur Freigabe-Wort, auch eingerahmt in `<hc from="…">…</hc>`) / When er die Zeile liest / Then löscht er diesen Text mit Rücktasten und leert danach normal mit `/clear`, ohne die Ruhezeit abzuwarten.
- **AC-2:** Given in der Eingabezeile steht anderer Text (echter angefangener Text des PO) / When der Helfer die Zeile liest / Then tippt er unverändert keine Taste und verhält sich wie bisher (Ruhezeit, Ersatzsitzung), die Rücktasten treffen nie fremden Text.
- **AC-3:** Given das Terminal des Helfers ist beendet (`hc get` meldet `finished` oder nicht gefunden) oder `hc attach` liefert keinen Bildschirm / When der Helfer prüft, bevor er wartet oder eine Ersatzsitzung startet / Then endet er mit Protokollzeile und startet keine Ersatzsitzung.
- **AC-4:** Given das Selbst-Leeren (Helfer-Marke) für das eigene Terminal steht aus / When die Sitzung `hc kill $HC_TERMINAL_ID` über Bash ausführt / Then hält `bash_gate` den Befehl an und nennt `SCHLIESSEN=nichts` als Grund; ohne ausstehendes Selbst-Leeren und für fremde Terminals bleibt `hc kill` frei.
- **AC-5 (nachgelagert):** Given eine Freigabe per `hc send approved` bei `CONTEXT_HANDOFF=on` / When der Ablauf einmal durchläuft / Then entsteht genau eine Fortsetzung (ein `/clear`, ein Auftrag), nachgewiesen im Echtlauf mit Wegwerf-Sitzung und Eintrag in `~/.openspec/kontext.log`.

## Was darf sich nicht ändern
- Angefangener Text des PO in der Eingabezeile wird nie gelöscht (AC-2).
- Direkt getippte Freigabe und der Ablauf ohne Kontextübergabe bleiben unverändert.
- `hc kill` auf fremde Terminals und ohne ausstehendes Selbst-Leeren bleibt erlaubt.

## Manuelle Test-Schritte
1. Wegwerf-Sitzung mit Sperr-Hook starten, `hc send <t> approved`, Zeile und `kontext.log` prüfen (automatisiert im Test, Beleg im Issue).

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Test: Freigabe-Text in der Zeile wird gelöscht, dann geleert (AC-1).
- [ ] Test: Fremdtext bleibt unberührt (AC-2).
- [ ] Test: beendetes Terminal beendet den Helfer ohne Ersatzsitzung (AC-3).
- [ ] Test: bash_gate hält `hc kill $HC_TERMINAL_ID` bei ausstehender Marke an (AC-4).

## Klarstellungen
- **AC-3 (Tech Lead, 2026-12-26):** Ein fehlender Bildschirm von `hc attach` beendet den Helfer nur zusammen mit einem beendeten Terminal (`hc get`: `finished` oder nicht gefunden). Bei laufendem Terminal ohne Bildschirm bleibt das bisherige Verhalten (Ersatzsitzung nach Ruhezeit), weil `test_attach_without_screen_does_nothing_and_logs_reason` und `test_only_terminal_queries_is_no_screen` (#1178) das verlangen.
- **AC-4:** „Selbst-Leeren steht aus“ heißt: Helfer-Marke des Terminals gleich der aktuellen Marke (veralteter Eintrag nach erfolgreichem Lauf sperrt `hc kill` nicht).
