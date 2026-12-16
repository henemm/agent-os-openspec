# Adversary Dialog — dirigent-verwaiste-registrierung-966
Spec: docs/specs/fast/dirigent-verwaiste-registrierung-966.md
Datum: 2026-12-16 07:58

## Checkliste
- [x] **AC-1:** Given ein wiedergeöffnetes Issue mit aktivem Eintrag (`Erreichbar: herdr`) ohne laufende Sitzung / When der nächste Lauf stattfindet / Then ist der Eintrag am Issue freigegeben und derselbe Lauf plant `starten`
- [x] **AC-2:** Given der Dienst schließt eine fertige Sitzung erfolgreich / When der folgende Lauf sie nicht mehr sieht / Then ist der Eintrag dieses Issues freigegeben, auch wenn das Issue geschlossen ist
- [x] **AC-3:** Given zum vorgemerkten Issue lebt noch eine Sitzung (mit oder ohne Kennung) oder ein frischer Start läuft / When der Lauf stattfindet / Then bleibt der Eintrag aktiv und der Vermerk bestehen
- [x] **AC-4:** Given ein fester Rechner ist nicht erreichbar / When der Lauf stattfindet / Then wird nichts freigegeben und der Vermerk bleibt bestehen
- [x] **AC-5:** Given ein Eintrag aus Cloud oder Terminal, ein fremder (nicht vom Eigentümer stammender) oder ein nach dem Vormerken angelegter Eintrag / When der Lauf stattfindet / Then bleibt er unverändert und das Issue gilt weiter als belegt
- [x] **AC-6:** Given das Lesen oder Ändern am Issue scheitert / When der Lauf stattfindet / Then steht eine Protokollzeile da, der Vermerk bleibt für den nächsten Lauf und der übrige Lauf geht normal weiter

## Dialog

Wiedergabe der Berichte des implementation-validator (zwei Runden).

### Runde 1 (Stand a97a4cc5)
**Adversary:** Je Kriterium ein Beweis, dann Bruchversuche mit Test-gh und Test-herdr (342 Tests bestanden, 6 übersprungen).
- AC-1: Freigabe läuft vor der Planung, `test_ac1_...` grün
Code reference: core/hooks/dirigent_dienst.py:682
- AC-2: beide `test_ac2_...` grün; bei gleicher Nummer in zwei Repos widerlegt (F001)
Code reference: core/hooks/dirigent_dienst.py:388
- AC-3 bis AC-6: Tests grün
Code reference: core/hooks/dirigent_registrierung.py:110
- Vormerken nur nach erfolgreichem Wiederöffnen
Code reference: core/hooks/dirigent_abnahme.py:394
- F001 (MEDIUM): falsches Repo vorgemerkt. F002 (LOW): unlesbare Rechnerliste führt zu Freigabe trotz lebender Sitzung. F003 (LOW): Sitzung ohne Issue-Zuordnung wird nicht erkannt.

**Implementierer:** F001 und F002 behoben, je ein vorher roter Test. F003 wird als bekannte Grenze im Issue festgehalten.

### Runde 2 (Stand ba5b0254)
**Adversary:** 344 bestanden, 6 übersprungen. Die neuen Tests schlagen gegen den alten Stand fehl.
- F001 behoben, eigene Probe mit zweitem Repo
Code reference: core/hooks/dirigent_dienst.py:390
- F002 behoben
Code reference: core/hooks/dirigent_registrierung.py:156
- AC-1: PROVEN
Code reference: core/hooks/dirigent_dienst.py:688
- AC-2: PROVEN
Code reference: core/hooks/dirigent_dienst.py:391
- AC-3: PROVEN
Code reference: core/hooks/dirigent_registrierung.py:110
- AC-4: PROVEN
Code reference: core/hooks/dirigent_registrierung.py:126
- AC-5: PROVEN
Code reference: core/hooks/dirigent_registrierung.py:88
- AC-6: PROVEN
Code reference: core/hooks/dirigent_registrierung.py:136
- Offen, nicht blockierend: F004 (LOW), Rechnerliste wird zweimal abgefragt
Code reference: core/hooks/dirigent_registrierung.py:143

**Implementierer:** F004 wird mit F003 im Issue vermerkt.

## Herkunft der Vorbedingungen

Keine Tabelle erzeugt. Die Tests fälschen nur gh und herdr an der Prozessgrenze; die Rechnerliste wurde zusätzlich gegen die echte Ausgabe auf diesem Mac lesend geprüft.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:e47b659777d0c50f72e2824973c402b86115247c41776f363e14baf505576d05  core/hooks/dirigent_abnahme.py
- sha256:320e1253362d5b2261367ad916d725ac26e6dee2bf990e97339024f98aa48506  core/hooks/dirigent_dienst.py
- sha256:04b27f71600efc83dc8c15e94a64d6435d8e8d8d102d77611143ccc00b9e98e6  core/hooks/dirigent_registrierung.py

## Prüfbasis

- base: 1bdf01cb3f043913aa736971e7a7f8e8fc0da4c2
- blob:d05a786411a0fb0f79614e043170628bc8a03f75  core/hooks/dirigent_abnahme.py
- blob:c387dc14cac2ef22e21912473266db4a3527747d  core/hooks/dirigent_dienst.py
- blob:5e474cbc019c5a38a6a80053fa29e4de8d295cdb  core/hooks/dirigent_registrierung.py
- fp:977b280d275a7b759d001b74a7781255fe0cedc949a1e5de7c4359356e1e69e1  core/hooks/dirigent_abnahme.py
- fp:3e846d07633c7699fe6404452ec08d8a000570894a891c125aa4e0c6dafc46be  core/hooks/dirigent_dienst.py
- fp:c83f7caeafc579cc0efc803f2cb3b9f49c21ac9c075d9d96461ed8f15bccd71c  core/hooks/dirigent_registrierung.py

## Geprüfte Dateien

- sha256:e47b659777d0c50f72e2824973c402b86115247c41776f363e14baf505576d05  core/hooks/dirigent_abnahme.py
- sha256:320e1253362d5b2261367ad916d725ac26e6dee2bf990e97339024f98aa48506  core/hooks/dirigent_dienst.py
- sha256:04b27f71600efc83dc8c15e94a64d6435d8e8d8d102d77611143ccc00b9e98e6  core/hooks/dirigent_registrierung.py

## Prüfbasis

- base: 1bdf01cb3f043913aa736971e7a7f8e8fc0da4c2
- blob:d05a786411a0fb0f79614e043170628bc8a03f75  core/hooks/dirigent_abnahme.py
- blob:c387dc14cac2ef22e21912473266db4a3527747d  core/hooks/dirigent_dienst.py
- blob:5e474cbc019c5a38a6a80053fa29e4de8d295cdb  core/hooks/dirigent_registrierung.py
- fp:977b280d275a7b759d001b74a7781255fe0cedc949a1e5de7c4359356e1e69e1  core/hooks/dirigent_abnahme.py
- fp:3e846d07633c7699fe6404452ec08d8a000570894a891c125aa4e0c6dafc46be  core/hooks/dirigent_dienst.py
- fp:c83f7caeafc579cc0efc803f2cb3b9f49c21ac9c075d9d96461ed8f15bccd71c  core/hooks/dirigent_registrierung.py
