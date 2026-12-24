# Mini-Spec: Cockpit erkennt einen Leitstand, der aus der Vorlage über `sh -c` startete (#1565)

Folge von #1561. Befund (24.12.2026): Der Leitstand `rennwienix/t58` (Server) lebte, das Cockpit auf dem MacBook sah ihn nicht:
Wahl im Thema „läuft gerade nicht“, Leiste „läuft nicht, kein Ordner hinterlegt“, Senden „Angekommen, aber nicht zu sehen“.

Ursache (Rohfelder von t58 per hc get): argv `["sh","-c","claude --agents … "]`, App-Meldung `openspec` statt `claude-code`, Titel leer, Status blocked.
`sitzungen()` in `core/herdr-app/openspec-cockpit/modell.js` hält nur Sitzungen mit App `claude-code` oder einem Argument, das genau `claude` heißt;
t58 fällt durch, ist also in keiner Liste (Empfänger, Leitstände, Themen). Mit Rolle `leitstand` und mit `claude` als Wort in der Shell-Befehlszeile gilt eine Sitzung als Claude-Sitzung.

Verworfen: Leitstände auf dem Server nur anders starten (Vorlage bleibt, das Cockpit muss sie lesen können).

## Scope
- `core/herdr-app/openspec-cockpit/modell.js` (Filter `claude` in `sitzungen`), neuer Test `tests/test_cockpit_leitstand_ueber_vorlage_1565.py`, CHANGELOG, Version.
- Nicht betroffen: Teilagenten-Filter (`parent`), Erkennung von Shells ohne claude.

## Acceptance Criteria
- **AC-1:** Given Leitstand nur auf dem Server (argv über `sh -c`, App `openspec`, blocked) und Thema dort / When die Wahl im Cockpit auf dem MacBook gewählt wird / Then wird der Leitstand gefunden (`leitstandFuer`) und die Wahl geht an ihn.
- **AC-2:** Given derselbe Leitstand / When die Leiste den Empfänger zeigt / Then steht er als laufend (hier: Rückfrage), nicht als „läuft nicht“.
- **AC-3:** Given Test mit den echten Feldern (cwd `/home/hem/<repo>`, Adresse `rennwienix/tNN`, Status blocked) / Then grün; auch ohne Rolle-Label erkennt die Befehlszeile `claude`.
- **AC-4:** Given eine Shell ohne claude / Then bleibt sie keine Sitzung.

## Was darf sich nicht aendern
- Teilagenten (`parent`) bleiben ausgeschlossen; Tests zu #1257, #1264, #1561 bleiben grün.

## Test Plan
- Neuer Test (rot vor, grün nach dem Fix) plus die Cockpit-Tests `tests/test_herdr_app_*.py`, `tests/test_cockpit_*.py`.

## Manuelle Test-Schritte
1. Automatisierter Test.
2. Nach Auslieferung: Mod auf dem MacBook einschalten, im laufenden Cockpit-Fenster `herdr-app check`/`shot`.

## Definition of Done
- Neuer Test rot vor, grün nach dem Fix; Cockpit-Tests grün; CHANGELOG und Version erhöht; Version veröffentlicht; Mod auf dem MacBook eingeschaltet.
