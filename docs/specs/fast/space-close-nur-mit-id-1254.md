# Mini-Spec: Bereich schliessen nur mit --id (#1254, prueft #1247)

Befund: Am 19.12.2026 00:23 Uhr MEZ rief eine Sitzung `herdr-app do space.close` ohne `--id` auf; sie und
die Steuerung (anderer Bereich) endeten in derselben Sekunde. Ohne `--id` wirkt der Befehl auf den aktiven
Bereich. Belegt am 19.12.: `space.close --id <Wegwerf-Bereich>` beendet nur diesen (zweiter Wegwerf-Bereich
und die eigene Sitzung blieben live). Ohne `--id` wurde nicht nachgestellt, weil jeder Aufruf den Bereich
des PO treffen kann. Die globalen Regeln (ausserhalb dieses Repos, henemm-infra#797) sind bereits angepasst und verteilt; sie sind nicht Teil dieser Spec.

## Scope
Start-Hinweis `core/hooks/herdr_env.py`, `core/agents/leitstand.md`, `docs/bedienung.md`, ein Testfile. Keine Aenderung an Uebergabe oder Selbst-Schliessen.

## Acceptance Criteria
- **AC-1:** Given der Start-Hinweis der neuen Herdr-App / When er erzeugt wird / Then nennt er den
  Schliess-Befehl nur als `herdr-app do space.close --id <Kennung> --confirmed true` samt Quelle der Kennung
  (`hc get $HC_TERMINAL_ID`, Label `herdr.space`) und dem Verbot ohne `--id`; Gesamtlaenge weiter <= 600 Zeichen.
- **AC-2:** Given die Leitstand-Rolle (`core/agents/leitstand.md`) / When sie Sitzungen beendet / Then steht dort
  `hc kill <Terminal>` oder `space.close --id`, nie `herdr-app do space.close` ohne `--id`.
- **AC-3:** Given `docs/bedienung.md` und alle Plugin-Anleitungen / When man nach `space.close` sucht / Then hat
  jede Fundstelle `--id`.
- **AC-4 (#1247):** Das Selbst-Schliessen am Ende (#1214, `herdr_selbst_schliessen.py`) schliesst nur das eigene
  Terminal per `hc kill <eigene Adresse>`; kein Befehl ohne Ziel; abgesichert durch `test_selbst_schliessen_trifft_nur_eigenes_terminal`. #1247 ist damit erfuellt.

## Was darf sich nicht aendern
- Uebergabe und Selbst-Schliessen (`hc kill`), Start-Hinweis fuer das alte herdr.

## Test Plan
`tests/test_space_close_nur_mit_id_1254.py` (rot vor, gruen nach der Aenderung) plus `tests/test_umgebung_banner_1115.py`.

## Definition of Done
AC-1 bis AC-4 erfuellt, Tests gruen, Changelog und Bedienungsanleitung angepasst, ausgeliefert.

## Manuelle Test-Schritte
1. Zwei Wegwerf-Bereiche anlegen, einen mit `--id` schliessen: der andere und die eigene Sitzung bleiben (belegt).

## Inline-Test
- [ ] `tests/test_space_close_nur_mit_id_1254.py`: Banner, leitstand.md, Plugin-Doku ohne `space.close` ohne `--id` (AC-1..3) und AC-4
