# Mini-Spec: `workflow.py melden` — Meldung an eine Sitzung auf einem anderen Rechner (#1593)

Befund: Arbeitssitzungen auf dem iMac kennen den Leitstand auf dem MacBook Pro nur als Adresse
`macbook-pro/t183`. Der iMac-`hc` kennt keine Rechner (`hc machine ls` leer), `hc send macbook-pro/t183`
scheitert. Die SSH-Form (`ssh mbp "~/.local/bin/hc send …"`) steht nur in der Freigabe-Anfrage und in
`leitstand.md`, nicht dort, wo Sitzungen ihre Fertigmeldung schicken. Entscheidung (Tech Lead): kein
`hc machine add` auf dem iMac (Rechner-Einrichtung, wirkt nur dort), sondern ein Befehl im Framework, der
auf jedem Rechner den tragfähigen Weg wählt. Alternative: `hc machine add` auf dem iMac (henemm-infra);
bleibt als Zusatz möglich, kippt keine Entscheidung.

## Acceptance Criteria
- **AC-1:** Given `workflow.py melden <t> "<Text>"` ohne Rechnerpräfix / When ausgeführt / Then geht der Text
  per lokalem `hc send <t> <Text>` an das Terminal; Exit 0 bei Erfolg, sonst Exit 1 mit Grund.
- **AC-2:** Given Adresse `<rechner>/<t>`, wobei `<rechner>` der eigene Kurzhostname (klein) ist / When
  ausgeführt / Then wie AC-1 mit `<t>`.
- **AC-3:** Given Adresse `<rechner>/<t>`, `hc machine ls --json` nennt den Rechner (Name oder Host) / Then
  `hc send <rechner>/<t> <Text>` unverändert (hc setzt den Umschlag selbst).
- **AC-4:** Given Adresse `<rechner>/<t>`, `hc` kennt den Rechner nicht, aber ein SSH-Ziel aus
  `~/.openspec/leitstand.json` (`rechner`) heißt so oder meldet per `hostname -s` diesen Namen / Then
  sendet es per SSH `~/.local/bin/hc send <t> '<hc from="<eigener Host>/<HC_TERMINAL_ID>">Text</hc>'`,
  sodass die Meldung dort als Sitzungsmeldung (nicht als PO) ankommt. Ohne `HC_TERMINAL_ID` ohne Umschlag.
- **AC-5:** Given kein Weg führt zum Rechner / Then Exit 1, Meldung nennt Adresse und versuchte Wege; es
  wird nie stillschweigend nichts gesendet.
- **AC-6:** Given Text mit `<hc`/`</hc` / When SSH-Weg / Then kein zweiter Umschlag (Text roh, ohne Umschlag).
- **AC-7:** Given Aufträge und Doku / Then nennen `core/agents/leitstand.md`, `docs/befehle/80-workflow.md`
  und `docs/bedienung.md` für Meldungen an eine Sitzung auf anderem Rechner `workflow.py melden`.

## Was darf sich nicht aendern
- `hc send` lokal, Freigabe-Anfrage (`leitstand_freigabe.anfragen`) und deren SSH-Text bleiben.

## Echtbeleg
- Von iMac-Sitzung/-Shell: `workflow.py melden macbook-pro/<t> "…"` → Text erscheint im MBP-Terminal (`hc read`).

## Inline-Test
- [ ] `tests/test_melden_1593.py` (AC-1..AC-6, `_lauf`/Rechnerliste ersetzt); AC-7 per Textprüfung

## Scope
Neues Modul `core/hooks/melden.py`, Befehl `melden` in `workflow.py`, Doku (`leitstand.md`, `80-workflow.md`,
`bedienung.md`), Test `tests/test_melden_1593.py`. Rund 80 Zeilen App-Code.

## Definition of Done
Tests grün, Befehl vom iMac aus an den MacBook-Pro-Leitstand belegt (Echtbeleg), Version veröffentlicht.

## Test Plan
`tests/test_melden_1593.py` mit ersetztem `_lauf` und Rechnerliste für AC-1..AC-6; Textprüfung AC-7;
Echtbeleg per `ssh imac` auf einem Wegwerf-Terminal des MacBook Pro.
