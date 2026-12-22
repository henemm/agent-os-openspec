# Mini-Spec: Warte-Hinweis nennt nur Sitzungen, die der PO im Cockpit findet (#1478)

Befund (geprüft am 22.12.): Das Cockpit auf dem MacBook Pro des PO (Herdr-App, Rechner iMac, Server u. a. verbunden) listet Sitzungen aller Rechner, auch Hintergrundsitzungen auf dem iMac (`imac/t8p` mit Namen). Der PO erreicht sie dort unter ihrem Ticket („Braucht dich“, „Jetzt gerade“); das Ticket kommt aus dem Label `openspec.ticket` oder `#N` im Namen. Unauffindbar war `imac/t88`: ohne Ticket und ohne Namen. Das Label `herdr.space` ist dafür kein Kriterium.

Lösung: Der Leitstand nennt eine wartende Sitzung nur mit Ticket und Rechner und setzt vorher das Label `openspec.ticket`, wenn es fehlt (Anleitung `core/agents/leitstand.md`). Als billige Absicherung nutzt der bestehende Stop-Hook `leitstand_warte_hinweis.py` seinen vorhandenen `hc get`-Aufruf und hält einen Hinweis auf eine noch wartende Sitzung ohne Ticket an; die Meldung nennt den Weg (Label setzen oder selbst freigeben, #1368). Fail-open.

## Scope
- `core/hooks/leitstand_warte_hinweis.py`, `core/agents/leitstand.md` (+ generierte Kopie `.claude/agents/leitstand.md`)
- `tests/test_leitstand_warte_hinweis_1459.py`, `changes/1478-warte-hinweis-cockpit.md`

## Acceptance Criteria
- **AC-1:** Given ein Leitstand nennt eine Sitzung mit Status blocked/waiting, ohne Label `openspec.ticket` und ohne `#N` im Namen, als wartend / When der Stop-Hook läuft / Then Exit 2; die Meldung nennt `openspec.ticket` als Weg.
- **AC-2:** Given die Sitzung trägt `openspec.ticket` oder `#N` im Namen / Then Exit 0.
- **AC-3:** Given unlesbare oder fehlende Labels / Then Exit 0 (fail-open).
- **AC-4:** Bestehendes Verhalten aus #1459 bleibt unverändert.
- **AC-5:** Die Leitstand-Anleitung nennt den Weg: Cockpit des PO-Rechners, Ticket-Label setzen, Ticket und Rechner im Hinweis nennen.

## Was darf sich nicht ändern
- Fail-open des Hooks, Prüfung nur für Leitstand-Sitzungen, nur kurze `hc get`-Aufrufe (Zeitgrenze 3 s) je genannter Sitzung.

## Manuelle Test-Schritte
1. Keine; alles automatisiert.

## Test Plan
- `tests/test_leitstand_warte_hinweis_1459.py` (AC-1 bis AC-3 neu, AC-4 durch bestehende Tests, AC-5 durch `test_1478_anleitung_nennt_den_weg`, der Ticket-Label, Rechner und #1478 in der Anleitung prüft).

## Definition of Done
- Tests grün, Version veröffentlicht, #1478 geschlossen.
