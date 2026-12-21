# Adversary Dialog — fix-1081-nachpruefung
Spec: docs/specs/fast/fix-1081-nachpruefung.md
Datum: 2026-12-21 21:32

## Checkliste
- [ ] **AC-1:** Given das letzte Urteil ist VERIFIED, es gibt genau ein VERIFIED, und eine geprüfte Datei wurde danach selbst geändert oder eine ungeprüfte Code-Datei kam hinzu / When ein Gegenprüfer gestartet wird / Then lässt `agent_spawn_gate` den Start ohne `override` zu und `workflow.py` nennt die Auto-Nachprüfung als nächsten Schritt.
- [ ] **AC-2:** Given bereits zwei VERIFIED oder ein unveränderter Prüfling oder eine fehlende Prüfbasis / When ein Gegenprüfer gestartet wird / Then sperrt das Gate wie bisher; die Nachprüfung nach neuem Hauptstand (#1006) verhält sich unverändert.
- [ ] **AC-3:** Given genau zwei BROKEN und das letzte Urteil ist BROKEN / When ein Gegenprüfer gestartet wird / Then ist genau dieser eine weitere Start ohne `override` erlaubt, und `workflow.py` nennt als nächsten Schritt eine Auto-Nachprüfung nur der behobenen Befunde statt einer PO-Entscheidung. Der Schritt gilt ausdrücklich nur für rein technische Befunde: betrifft ein Befund Produktumfang oder sichtbares Verhalten, sagen Schritt und Anleitung, dass stattdessen der PO gefragt wird (ob ein Befund technisch ist, beurteilt die Sitzung, nicht das Gate).
- [ ] **AC-4:** Given drei BROKEN, oder zwei BROKEN mit anschließendem Urteil, das weder BROKEN noch VERIFIED ist / When ein Gegenprüfer gestartet wird / Then sperrt das Gate, und die Meldung verweist auf die Entscheidung des Leitstands (ohne Leitstand: Meldung an den PO in Alltagssprache) und nennt `override` nur als Wort des PO.
- [ ] **AC-5:** Given die Anleitungen (CLAUDE.md „Adversary-Limit“, 50-implement, betroffene Doku) / When eine Sitzung sie liest / Then steht dort dieselbe Regel: enge Nachprüfung nach dem zweiten BROKEN, an den PO nur Produktumfang oder sichtbares Verhalten, keine Sitzung tippt `override`.

## Dialog

### Runde 1
**Adversary:**
**Implementierer:**

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
