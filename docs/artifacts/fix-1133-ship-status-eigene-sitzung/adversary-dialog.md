# Adversary Dialog — fix-1133-ship-status-eigene-sitzung
Spec: docs/specs/fast/fix-1133-ship-status-eigene-sitzung.md
Datum: 2026-12-21 18:09

## Checkliste
- [x] **AC-1:** Given kein aktiver Workflow und nur ein fremder archivierter Ablauf mit offener Auslieferung / When `ship-status done` ohne Angabe läuft / Then Exit 1 mit Hinweis auf Issue-Nummer oder Name, und die fremde Datei bleibt byte-gleich
- [x] **AC-2:** Given ein eigener (Besitzer-Vermerk) und ein jüngerer fremder offener Archiv-Ablauf / When `ship-status done` ohne Angabe läuft / Then nur der eigene wird beschrieben, auch nach `failed` beim erneuten Lauf
- [x] **AC-3:** Given ein offener Archiv-Ablauf ohne Vermerk, dessen Name oder Issue-Nummer zum aktuellen Git-Zweig passt, auch aus anderer Sitzung / When `ship-status` ohne Angabe läuft / Then dieser Ablauf wird beschrieben (Übergabe an frische Sitzung); auf dem Hauptzweig (`main`, `master`) oder ohne Zweig (losgelöster Stand, kein Git) gibt es keinen Zweig-Treffer: Exit 1, Datei byte-gleich
- [x] **AC-4:** Given ein Ablauf, dessen Name die Issue-Nummer nicht enthält, aber im Zustand vermerkt hat / When `ship-status done <Nr>` oder `endstate <Nr>` läuft / Then der Ablauf wird gefunden, laufend wie archiviert
- [x] **AC-5:** Given ein Ablauf mit der Nummer im Namen, aber einer anderen vermerkten Issue-Nummer / When nach der Nummer aus dem Namen gesucht wird / Then dieser Ablauf ist kein Treffer, der exakte Name findet ihn weiterhin

## Dialog

### Runde 1
**Adversary:** Belegt jedes AC durch einen Lauf. Ohne Fix müssen die Tests rot sein.
**Implementierer:** tests/test_plan_kopf_und_auslieferung_612.py 27 passed; red.txt 7 failed vor dem Fix (der AC-3-Übergabetest war vorher grün, weil der alte Code den jüngsten nahm). 46 betroffene Testdateien: 1019 passed.

AC-1 — ohne Zweig-Treffer nur Abläufe mit eigenem Vermerk, sonst Exit 1; Probe mit leeren, fehlenden und falsch getypten Vermerken ändert keine Datei. CONFIRMED
Code reference: core/hooks/workflow.py:6421
AC-2 — Filter vor Auswahl nach Zeit; Probe mit zwei parallelen Sitzungen auf main. CONFIRMED
Code reference: core/hooks/workflow.py:6422
AC-3 — Name vor Nummer; main, master, losgelöst, kein Git ohne Treffer; keine Teiltreffer 1 gegen 1133. CONFIRMED
Code reference: core/hooks/workflow.py:6369

**Adversary:** Kaputte State-Dateien?
**Implementierer:** Kaputtes JSON, Liste, null, Binärmüll, falsche Feldtypen: kein Absturz, nur der gültige Treffer wird beschrieben.

### Runde 2
**Adversary:** Macht Lesen oder ship-sweep einen fremden Ablauf zum eigenen?
**Implementierer:** endstate, deploy-status, waiting, ship-sweep, status lassen den Vermerk unverändert. Schreibt der Abgleich, dann nur done/skipped, also kein Fallback-Ziel.

AC-4 — issue_number, issue, issue_claim.issue; laufend und archiviert. CONFIRMED
Code reference: core/hooks/workflow.py:6349
AC-5 — vermerkte Nummer vor Name; exakter Name trifft. CONFIRMED
Code reference: core/hooks/workflow.py:6544

**Adversary:** PID-Wiederverwendung, geteilte herdr-Kennung, Zahlen im Zweignamen?
**Implementierer:** Nachstellbar, folgt aus den Regeln der Spec (LOW):
- F001 LOW edge_case — auf macOS keine Boot-Kennung, PID-Umlauf kann alten Ablauf als eigenen zählen. Bekannte Grenze.
Code reference: core/hooks/hook_utils.py:2116
- F002 LOW edge_case — Sitzungen im selben herdr-Workspace gelten als dieselbe (Definition aus #613). Bekannte Grenze.
Code reference: core/hooks/workflow.py:6337
- F003 LOW edge_case — jede freistehende Zahl im Zweignamen zählt als Issue-Nummer (Regel wie ship.py). Bekannte Grenze.
Code reference: core/hooks/workflow.py:6374

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict
VERDICT: VERIFIED
1019 passed, 0 failed (betroffene Testdateien); 5/5 Punkte bewiesen; F001 bis F003 LOW, keiner blockiert.

## Geprüfte Dateien

- sha256:60cb4b3cb9ba97cf042cde7555c2d8902f529ceebd7c8f0ecfddd9ad7afb1892  core/hooks/hook_utils.py
- sha256:e62e83abd2a9b7ea5aa0e259cba695db4b5fb3b0e41c340107379aa85f977229  core/hooks/workflow.py

## Prüfbasis

- base: 3562715ec5a899c044f08b6e1006ded743261347
- blob:7f3169222b7466695339cb26b3d8b88e6c32e261  core/hooks/hook_utils.py
- blob:f72503a5aff92f7f6c581c197ae8fa0499cd4075  core/hooks/workflow.py
- fp:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  core/hooks/hook_utils.py
- fp:5721e0245c08b263f20205a4c3772453ca4b2ccecc7adb89f5b049ec5f828e80  core/hooks/workflow.py
