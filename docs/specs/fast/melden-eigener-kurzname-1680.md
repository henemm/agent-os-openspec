# Mini-Spec: melden erkennt den eigenen Rechner am abgekuerzten Namen (#1680)

Befund: Auf dem iMac liefert `hostname -s` den Namen `imacm4`, die Adressen nennen aber `imac`.
`hc machine ls` ist dort leer (der iMac listet nur andere Rechner), `~/.openspec/leitstand.json`
kennt nur `mbp` und `henemm`. `melden.senden` findet fuer `imac/t1t` daher keinen Weg
(`core/hooks/melden.py`, Funktion `senden`: eigener Name, hc-Rechner oder SSH-Ziel).

## Acceptance Criteria
- **AC-1:** Given die Adresse `imac/t1t` auf einem Rechner mit Namen `imacm4`, bei dem weder hc
  noch leitstand.json `imac` kennen / When `senden` laeuft / Then wird lokal per `hc send t1t`
  zugestellt (Grund `lokal`).
- **AC-2:** Given ein Praefix, der kuerzer als 3 Zeichen ist oder kein Namensanfang eines eigenen
  Namens ist (`im`, `macbook-pro`) / When `senden` laeuft / Then bleibt es bei "nicht erreichbar".
- **AC-3:** Given ein Rechner `imac`, den leitstand.json oder hc kennt / When `senden` laeuft /
  Then geht die Meldung ueber diesen Weg (`ssh imac` bzw. `hc`), nie ueber die Namensanfang-Vermutung.

## Was darf sich nicht aendern
- Exakter eigener Name, Adresse ohne Praefix, hc-Rechner und SSH-Weg verhalten sich wie bisher.

## Scope
Eine Code-Datei (`core/hooks/melden.py`, ca. 3 Zeilen), Tests in `tests/test_melden_1593.py`, Notizdatei unter `changes/`.

## Definition of Done
- [ ] Tests `test_1680_*` und die bisherigen `test_melden_1593.py` gruen
- [ ] Gegenpruefung (Adversary) mit Verdict VERIFIED, Auslieferung mit gruener CI

## Test Plan
`pytest tests/test_melden_1593.py`: drei neue Tests `test_1680_*` (AC-1 bis AC-3).

## Inline-Test
- [ ] `tests/test_melden_1593.py`: drei Tests `test_1680_*` (AC-1 bis AC-3)
