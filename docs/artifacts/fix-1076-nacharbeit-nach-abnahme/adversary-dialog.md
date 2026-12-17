# Adversary Dialog — fix-1076-nacharbeit-nach-abnahme
Spec: docs/specs/modules/dirigent_fenster_nacharbeit.md
Datum: 2026-12-17 10:58

## Checkliste
- [x] **Input:** `fenster.json`, Abnahme-Ablage, Sitzungen aller bekannten Rechner, Bildschirm.
- [x] **Output:** `lauf` liefert False, wenn ein Schließen scheitert, sonst True; nie eine Ausnahme.
- [x] **Side effects:** Schließt Arbeitsbereiche, schreibt `fenster.json`, `registrierung.json` und `dirigent.log`.
- [x] **AC-1:** Given die Abnahme steht auf `nicht_erreicht` und die ruhende Sitzung ohne Token ist Vorgängerin / When die Sitzung 600 Sekunden ruht und die folgenden Läufe kommen / Then wird ihr Arbeitsbereich geschlossen, die Registrierung freigegeben und genau eine neue Sitzung für die Aufgabe gestartet.
- [x] **AC-2:** Given dieselbe Lage, aber die alte Sitzung trägt das Token der Aufgabe und steht auf `phase8_complete`, auch wenn sie als Übergabe-Sitzung nur in einer früheren Phase erfasst wurde / When die Läufe kommen / Then folgen ebenso Schließen, Freigabe und genau ein Start.
- [x] **AC-3:** Given eine Vorgängerin, die arbeitet, einen Hintergrundlauf hat, eine Rückfrage zeigt, einen Wartevermerk trägt oder deren Bildschirm unlesbar ist / When mehr als 600 Sekunden vergehen / Then bleibt das Fenster offen und es startet nichts.
- [x] **AC-4:** Given eine Nacharbeitssitzung mit `erstmals` nach `seit`, vom Dienst gestartet oder erst danach erfasst / When sie 600 Sekunden und länger ruht und die Aufgabe offen ist / Then bleibt sie offen.
- [x] **AC-5:** Given `erstmals` ist gleich `seit` / When die Ruhefrist um ist / Then gilt das Fenster als Vorgängerin und wird geschlossen.
- [x] **AC-6:** Given das `terminal` der Sitzung weicht vom gemerkten ab / When die Läufe kommen / Then wird nichts geschlossen.
- [x] **AC-7:** Given der Abnahme-Status ist `po` oder `offen`, der Eintrag fehlt, gehört zu einer anderen Aufgabe oder hat kein brauchbares `seit` / When die Ruhefrist um ist und die Aufgabe offen ist / Then bleibt das Fenster offen.
- [x] **AC-8:** Given die Abnahme-Ablage ist vorhanden, aber unlesbar / When die Läufe kommen / Then wird nichts geschlossen.
- [x] **AC-9:** Given ein per `merken()` oder Rückfall angelegter Eintrag / When spätere Läufe kommen / Then bleibt `erstmals` unverändert.
- [x] **AC-10:** Given ein Bestandseintrag ohne `erstmals` und ein älteres „nicht erreicht“ / When die Läufe kommen / Then erhält der Eintrag beim ersten Lauf `erstmals` und das Fenster bleibt offen.
- [x] **AC-11:** Given der Freigabe-Vermerk aus der Abnahme ist verfallen / When die Vorgängerin erfolgreich geschlossen wird / Then steht ein neuer Vermerk für `repo#n` mit dem Zeitpunkt dieses Laufs in `registrierung.json`.
- [x] **AC-12:** Given das Schließen der Vorgängerin scheitert / When der Lauf kommt und danach der nächste / Then endet der Lauf mit Exit 1, es entsteht kein neuer Vermerk und kein Start, und der nächste Lauf versucht das Schließen erneut.
- [x] **AC-13:** Given eine Sitzung mit Token in einer anderen Phase als `phase8_complete`, bei Status `nicht_erreicht` / When die Läufe kommen / Then wird sie nicht geschlossen und ihre Ruhe-Uhr läuft nicht.

## Dialog

### Runde 1
**Adversary:** BROKEN. F001 (HIGH): ein aus dem Token erfasstes, von Hand benanntes Fenster ohne Nummer wurde nach Token-Verlust geschlossen (vorher nicht). F002 (MEDIUM): die aus dem Token erfasste Nummer blieb nach einem Token-Wechsel stehen. Kein Befund zu arbeitender Sitzung, Zeitgleichheit erstmals/seit und Doppelstart.
**Implementierer:** Behoben (aus_token, _abgleich), je ein Test erst rot, dann grün.

### Runde 2
**Adversary:** tests/test_dirigent*.py -n 4: 824 passed, 6 skipped, 0 failed. Proben F001/F002 wiederholt, behoben. Reihenfolge Fenster vor Abnahme bei gleichem Zeitwert; 0 Starts im Schließlauf, danach genau 1.
Restpunkte (alle LOW, nicht blockierend, als Folge-Issue erfasst): F003 einmaliger Fehler der Bereichsabfrage setzt erstmals neu (Fenster bleibt offen); F004 nachgeführte Nummer behält altes erstmals (betrifft nur fertige Sitzung, spec-konform); F005 Projektwechsel behält altes repo (Fenster bleibt offen); Schreibfehler nach gescheitertem Schließen liefert True.
**Implementierer:** Kein weiterer Fix nach VERIFIED.

| Punkt | Code reference | Beleg |
|---|---|---|
| Input | Code reference: core/hooks/dirigent_fenster.py:61 | Ablage, Sitzungen, Abnahmen, Bildschirm |
| Output | Code reference: core/hooks/dirigent_fenster.py:52 | False bei Schließfehler |
| Side effects | Code reference: core/hooks/dirigent_fenster.py:190 | Vermerk, fenster.json, Schließen |
| AC-1 | Code reference: core/hooks/dirigent_fenster.py:186 | Kettentest grün |
| AC-2 | Code reference: core/hooks/dirigent_fenster.py:225 | beide Erfassungswege grün |
| AC-3 | Code reference: core/hooks/dirigent_fenster.py:238 | 6 Fälle grün |
| AC-4 | Code reference: core/hooks/dirigent_fenster.py:221 | Test grün |
| AC-5 | Code reference: core/hooks/dirigent_fenster.py:221 | Test grün |
| AC-6 | Code reference: core/hooks/dirigent_fenster.py:171 | Test grün |
| AC-7 | Code reference: core/hooks/dirigent_fenster.py:220 | 6 Fälle grün |
| AC-8 | Code reference: core/hooks/dirigent_fenster.py:207 | Test grün |
| AC-9 | Code reference: core/hooks/dirigent_fenster.py:84 | Test grün, Rest F003 |
| AC-10 | Code reference: core/hooks/dirigent_fenster.py:84 | Test grün |
| AC-11 | Code reference: core/hooks/dirigent_fenster.py:190 | Test grün |
| AC-12 | Code reference: core/hooks/dirigent_fenster.py:188 | Test grün |
| AC-13 | Code reference: core/hooks/dirigent_fenster.py:176 | 3 Phasen grün |

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

## Belegte Stellen

Code reference: core/hooks/dirigent_fenster.py:186
Code reference: core/hooks/dirigent_fenster.py:221

## Geprüfte Dateien

- sha256:3cfc282ec2cfb1676ae6399ba6a234fee9abb936deb4a011056304d78f23168e  core/hooks/dirigent_fenster.py

## Prüfbasis

- base: f9ff7665fdeb91fb3985810f533106c1c2f588e0
- blob:8bee2c9b9ce98c2cf27f03c61cea89e8001ab866  core/hooks/dirigent_fenster.py
- fp:52aa65c8a54a0ed53c1dda04c68e2d9deb1667898141affaecb3a574e8c3904d  core/hooks/dirigent_fenster.py
