# Mini-Spec: Auslegungsfragen der Gegenprüfung landen nie beim PO (#1458)

Meldet die Gegenprüfung AMBIGUOUS nur, weil die Spec auslegbar ist (kein Bruch, Tests grün), verlangt
`/50-implement` ein „User-OK“. Das ist eine technische Entscheidung; sie landet trotzdem beim PO (#1387).

**Lösung (nur Anleitung und Prompt, kein Hook-Code):**
1. `core/agents/implementation-validator.md`: Auslegung der Spec ist kein AMBIGUOUS, sondern ein Befund
   „Spec-Klarstellung nötig“ (Severity LOW). AMBIGUOUS nur bei Produktumfang oder sichtbarem Verhalten.
2. `core/commands/50-implement.md` (und `docs/befehle/50-implement.md`): Auslegungsfragen klärt der Tech Lead
   selbst im Spec-Abschnitt „## Klarstellungen“, danach läuft die Gegenprüfung gegen die geklärte Spec neu
   und liefert VERIFIED oder BROKEN. AMBIGUOUS geht nur bei Produktumfang oder sichtbarem Verhalten an den PO.
3. `CLAUDE.md` (Adversary-Limit) zieht dieselbe Regel nach.

**Entscheid zu Vorschlag 3 (Leitstand-Eintrag für AMBIGUOUS in `set-verdict`):** nicht gebaut. Es wäre eine
Selbstfreigabe des Verdicts und kippt die Sperre „Undermining Oversight“; mit der Klarstellung vor dem Lauf
entsteht der Fall gar nicht erst.

**Verworfene Alternative:** AMBIGUOUS mit Leitstand-Eintrag weiterlaufen lassen (kippt „AMBIGUOUS → User fragen“).

## Scope

`core/agents/implementation-validator.md`, `core/commands/50-implement.md`, `docs/befehle/50-implement.md`, `CLAUDE.md`, Test, Notizdatei.

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Regressionslauf grün

## Test Plan

- `pytest tests/test_adversary_auslegung_1458.py`: AC-1 bis AC-3

## Acceptance Criteria

- **AC-1:** Given der Adversary-Prompt / When eine Auslegungsfrage zur Spec auftritt / Then verlangt er den Befund „Spec-Klarstellung nötig“ (LOW) statt AMBIGUOUS und nennt AMBIGUOUS nur für Produktumfang oder sichtbares Verhalten.
- **AC-2:** Given `50-implement.md` und `docs/befehle/50-implement.md` / When die Gegenprüfung AMBIGUOUS oder eine Auslegungsfrage meldet / Then steht dort, dass der Tech Lead sie im Abschnitt „Klarstellungen“ der Spec klärt, die Gegenprüfung neu läuft und der PO nur bei Produktumfang oder sichtbarem Verhalten gefragt wird.
- **AC-3:** Given `CLAUDE.md` (Adversary-Limit) / When AMBIGUOUS gelesen wird / Then steht dort dieselbe Einschränkung statt pauschal „User fragen“.

## Was darf sich nicht ändern

- Hook-Code und Verdict-Prüfung (`adversary_dialog.py`, `set-verdict`) bleiben unverändert; nichts setzt ein Verdict selbst.
- BROKEN-Kontingent und Nachprüfung (#1081) bleiben.

## Manuelle Test-Schritte

1. Keine; alles über automatische Tests.
