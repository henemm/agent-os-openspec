# Mini-Spec: Nachprüfung ohne override (#1081)

Grundlage: Entscheidung des Leitstands als Tech Lead im Issue-Kommentar vom 21.12.2026 (Punkte 1-4),
gestützt auf die PO-Vorgabe desselben Tages. Reiner Rückbau, keine neue Sperre.

## Acceptance Criteria

- **AC-1:** Given das letzte Urteil ist VERIFIED, es gibt genau ein VERIFIED, und eine geprüfte Datei wurde danach selbst geändert oder eine ungeprüfte Code-Datei kam hinzu / When ein Gegenprüfer gestartet wird / Then lässt `agent_spawn_gate` den Start ohne `override` zu und `workflow.py` nennt die Auto-Nachprüfung als nächsten Schritt.
- **AC-2:** Given bereits zwei VERIFIED oder ein unveränderter Prüfling oder eine fehlende Prüfbasis / When ein Gegenprüfer gestartet wird / Then sperrt das Gate wie bisher; die Nachprüfung nach neuem Hauptstand (#1006) verhält sich unverändert.
- **AC-3:** Given genau zwei BROKEN und das letzte Urteil ist BROKEN / When ein Gegenprüfer gestartet wird / Then ist genau dieser eine weitere Start ohne `override` erlaubt, und `workflow.py` nennt als nächsten Schritt eine Auto-Nachprüfung nur der behobenen Befunde statt einer PO-Entscheidung. Der Schritt gilt ausdrücklich nur für rein technische Befunde: betrifft ein Befund Produktumfang oder sichtbares Verhalten, sagen Schritt und Anleitung, dass stattdessen der PO gefragt wird (ob ein Befund technisch ist, beurteilt die Sitzung, nicht das Gate).
- **AC-4:** Given drei BROKEN, oder zwei BROKEN mit anschließendem Urteil, das weder BROKEN noch VERIFIED ist / When ein Gegenprüfer gestartet wird / Then sperrt das Gate, und die Meldung verweist auf die Entscheidung des Leitstands (ohne Leitstand: Meldung an den PO in Alltagssprache) und nennt `override` nur als Wort des PO.
- **AC-5:** Given die Anleitungen (CLAUDE.md „Adversary-Limit“, 50-implement, betroffene Doku) / When eine Sitzung sie liest / Then steht dort dieselbe Regel: enge Nachprüfung nach dem zweiten BROKEN, an den PO nur Produktumfang oder sichtbares Verhalten, keine Sitzung tippt `override`.

## Was darf sich nicht ändern

- Laufender Rebase oder ungelöste Dateien öffnen keine Nachprüfung.
- Der `override` des PO (1 h) wirkt wie bisher.
- Das Urteil wird nicht aus dem State gelöscht; die Freigabe des Gates folgt aus dem geänderten Stand.

## Manuelle Test-Schritte

1. Keine, alles automatisiert.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_adversary_nachpruefung_1081.py` (AC-1 bis AC-4; AC-5 prüft den Regelwortlaut in CLAUDE.md, 50-implement und dem erzeugten Skill), angepasste Tests aus #578, #794, #1006
