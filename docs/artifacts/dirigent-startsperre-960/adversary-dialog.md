# Adversary Dialog — dirigent-startsperre-960
Spec: docs/specs/fast/dirigent-startsperre-960.md
Datum: 2026-12-16 06:52

## Checkliste
- [x] **AC-1:** Nach zwei Starts und mehreren gesperrten Versuchen (bis Minute 59 nach dem zweiten Start) wird der Start 61 Minuten nach dem zweiten Start wieder ausgeführt.
- [x] **AC-2:** Ein gesperrter Versuch ändert `anzahl` und `zuletzt` nicht, erzeugt aber weiterhin die Störung `wiederholung` für dieses Issue, solange die Zählung nicht verfallen ist.
- [x] **AC-3:** Zwei Starts von Issue N in einem Repo sperren den Start von Issue N in einem anderen Repo nicht; Protokollzeile und Schlüssel nennen das Repo (`starten|<repo>#<n>`).
- [x] **AC-4:** Alle bisherigen Dirigent-Tests bleiben grün, insbesondere die Startsperre aus #938 (dritter Start innerhalb der Frist wird nicht ausgeführt).

## Dialog

### Runde 1
**Adversary:** Belege je AC verlangt: Gesamtsuite, neue Tests gegen den alten Stand (1bdf01cb), eigener Dauerlauf, Grenzwert.
**Implementierer:** Gesamtsuite `pytest tests -n 4`: 5811 passed, 7 skipped, 0 failed (test-run-output.txt). Neue Tests gegen den alten Hook-Stand: 2 failed (also aussagekräftig). Eigene Proben (Scratchpad, Welt aus test_dirigent_epic_916): 300 Minuten in 5-Minuten-Läufen ergeben Starts bei 0,5,65,70,130,135,195,200,260,265; bei zweitem Start in Minute 10 sperrt Minute 70 minus 1 s, Minute 70 startet.

### Runde 2
**Adversary:** Früher Konsens wird angezweifelt: dasselbe Issue in Epic- und Ketten-Auftrag, gescheiterte Starts, Kettenglied aus fremdem Repo, Altbestand `starten|<n>`, `ok` und `gesperrt` im selben Lauf.
**Implementierer:** Epic+Kette teilen sich Schlüssel und Sperre, anzahl bleibt 2, nach Ablauf wieder Start. Zwei Fehlstarts sperren, 61 Minuten später neuer Versuch. Fremdes Glied: Schlüssel `starten|zweites#986`, Start/Start/gesperrt. Alteintrag `starten|986` (anzahl 2) sperrt nicht und verfällt. `_zeilen_des_laufs`: gesperrt nur, wenn kein ok/fehler zum Schlüssel vorliegt (beide Reihenfolgen geprüft).

### Bestätigungen

Confirmation:
  AC: AC-1
  Code reference: core/hooks/dirigent_wiederholung.py:98
  Evidence: gesperrter Versuch setzt nur `gesperrt`; test_ac1_ac2 grün, Probe Grenze 60 min exakt.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/dirigent_wiederholung.py:111
  Evidence: stoerungen meldet bei Schwelle oder `gesperrt`; anzahl/beginn/zuletzt unverändert über 6 gesperrte Läufe.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/dirigent_dienst.py:375
  Evidence: Repo vor Sperrprüfung und Protokoll in der Aktion; Schlüssel dirigent_wiederholung.py:47; test_ac3 und Fremdglied-Probe.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/dirigent_wiederholung.py:120
  Evidence: Gesamtsuite inkl. test_dirigent_doppelstart_938 grün; dritter Start in der Frist wird nicht ausgeführt.
  Status: CONFIRMED

### Hinweis ohne Befund
Bei dauerhaftem Fehlschlag entsteht die Störung nach jedem Verfall neu; ist die frühere Fragesitzung dann schon geschlossen, kann je Zyklus (ca. 65-70 min) eine neue folgen. Im Dauerlauf mit offener Sitzung blieb es bei einer. Von den Known Limitations gedeckt.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED
Tests: 5811 passed, 0 failed, 7 übersprungen
Checklist: 4/4 belegt, keine Befunde

## Geprüfte Dateien

- sha256:dd97ef815a0b2b136e65fd76f8962eed8bc03fed6cc529a67569d3ededd4afbc  core/hooks/dirigent_dienst.py
- sha256:c06380234c016e937e06d4a295598c749ec7c9c3cca493c1cc6fd5cff85715ec  core/hooks/dirigent_wiederholung.py

## Prüfbasis

- base: 1bdf01cb3f043913aa736971e7a7f8e8fc0da4c2
- blob:624b29c7645900166fb192c655311ecc790659e7  core/hooks/dirigent_dienst.py
- blob:ac17f487ac424f48540b44e84d7b32e91b46efd4  core/hooks/dirigent_wiederholung.py
- fp:792d2fdd704a6a0b939f17e9a189b0c6654a689d88754ccd62fabdac3b3ae4e9  core/hooks/dirigent_dienst.py
- fp:015c989bbbbc1ad6fe35364a8b6fb0977edc1555797824b6f4c7a4a8c314f713  core/hooks/dirigent_wiederholung.py

## Geprüfte Dateien

- sha256:dd97ef815a0b2b136e65fd76f8962eed8bc03fed6cc529a67569d3ededd4afbc  core/hooks/dirigent_dienst.py
- sha256:c06380234c016e937e06d4a295598c749ec7c9c3cca493c1cc6fd5cff85715ec  core/hooks/dirigent_wiederholung.py

## Prüfbasis

- base: 1bdf01cb3f043913aa736971e7a7f8e8fc0da4c2
- blob:624b29c7645900166fb192c655311ecc790659e7  core/hooks/dirigent_dienst.py
- blob:ac17f487ac424f48540b44e84d7b32e91b46efd4  core/hooks/dirigent_wiederholung.py
- fp:792d2fdd704a6a0b939f17e9a189b0c6654a689d88754ccd62fabdac3b3ae4e9  core/hooks/dirigent_dienst.py
- fp:015c989bbbbc1ad6fe35364a8b6fb0977edc1555797824b6f4c7a4a8c314f713  core/hooks/dirigent_wiederholung.py
