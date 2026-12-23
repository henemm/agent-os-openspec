# Adversary Dialog — fix-1488-leitstand-auftrag
Spec: docs/specs/fast/fix-1488-leitstand-auftrag.md
Datum: 2026-12-23 06:34

## Checkliste
- [x] **AC-1:** Given ein Leitstand-Terminal mit abweichendem Startauftrag / When eine Nachricht ankommt / Then nennt `additionalContext` den absoluten Pfad der aktuellen Rolle, sagt, dass sie den Startauftrag ersetzt, und enthält den Abschnitt „Spec freigeben“; die Ausgabe bleibt unter 10.000 Zeichen.
- [x] **AC-2:** Given der Hinweis kam in dieser Sitzung schon / When weitere Nachrichten ankommen / Then bleibt der Hook still, bis sich der Rollentext erneut ändert oder ein SessionStart kommt.
- [x] **AC-3:** Given der Startauftrag stimmt mit der aktuellen Rolle überein / When eine Nachricht ankommt / Then gibt der Hook nichts aus.
- [x] **AC-4:** Given ein Terminal ohne Leitstand-Rolle, ohne `--agents`, ohne `hc` oder mit kaputter `hc`-Antwort / When der Hook läuft / Then gibt er nichts aus und endet mit Exit 0.
- [x] **AC-5:** Given `hooks/hooks.json` / When das Plugin lädt / Then ist der Hook für SessionStart und UserPromptSubmit registriert.

## Dialog

### Runde 1
**Adversary:** Eigener Beweis je AC mit Wegwerf-hc und Wegwerf-HOME.
**Implementierer:** tests/test_leitstand_auftrag_1488.py: 37 passed.
- AC-1: abweichender Auftrag, Exit 0, Ausgabe 1737 Zeichen mit Pfad und Abschnitt.
Code reference: core/hooks/leitstand_auftrag.py:82
- AC-2: zweite Nachricht still, SessionStart laut, danach still.
Code reference: core/hooks/leitstand_auftrag.py:107
- AC-3: echte Vorlage dieses Rechners identisch mit der Rolle, still.
Code reference: core/hooks/leitstand_auftrag.py:110
- AC-4: Testfälle plus Payload [], null, leer, "x", {}: still, Exit 0.
Code reference: core/hooks/leitstand_auftrag.py:44
- AC-5: registriert für beide Ereignisse, kein matcher, Modus 100755.
Code reference: core/hooks/leitstand_auftrag.py:30

### Runde 2
**Adversary:** Randfälle: zu langer Abschnitt (nur Pfad, 361 Zeichen), Rolle fehlt, Zustandsordner schreibgeschützt, Aufräumen nach 30 Tagen, seltsame session_id, 8 gleichzeitige Hooks, hängendes hc (still nach 3,1 s), Framework aus.
**Implementierer:** Alle bestanden. Befunde F001 (LOW, Hinweis wiederholt sich bei nicht beschreibbarem Zustand) und F002 (LOW, theoretisch, auseinanderlaufende Installationen): kein Handlungsbedarf.
Echter Lauf des Orchestrators (echter-lauf.md): Leitstand mit altem Startauftrag sendete nach dem Hinweis `approved`; Gegenprobe ohne Hook verweigerte.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)
- HC_TERMINAL_ID, hc: Herdr-App. argv/labels: `hc get --json`, Format am echten Terminal geprüft.
- `--agents` mit leitstand.prompt: Vorlage, Mod und Selbststart. Label openspec.rolle: Selbststart oder erster Schritt des Leitstands.
- Laufende Sitzung hat den neuen Hook: plugin_refresh.py (/reload-plugins --force an ruhende Sitzungen), Nachweis nach der Auslieferung.

## Verdict
**VERIFIED**

## Geprüfte Dateien

- sha256:1036ad560f62ed5ebcf4348c56a16810d43a185441c65c991fa83d7440695cf8  core/hooks/leitstand_auftrag.py

## Prüfbasis

- base: 8ad897044f0723dd57b366f268bfca9d625d098d
- blob:9a0c3b4192af3eece6e926a26c52b6668ccdabbd  core/hooks/leitstand_auftrag.py
- fp:95b36006b32502e938c77c07dab980de0bc6c0994a3a7f67c16035cd59ba727b  core/hooks/leitstand_auftrag.py

## Geprüfte Dateien

- sha256:1036ad560f62ed5ebcf4348c56a16810d43a185441c65c991fa83d7440695cf8  core/hooks/leitstand_auftrag.py

## Prüfbasis

- base: 736588662892376e2a72d91b8466cdfc9bb31be2
- blob:9a0c3b4192af3eece6e926a26c52b6668ccdabbd  core/hooks/leitstand_auftrag.py
- fp:95b36006b32502e938c77c07dab980de0bc6c0994a3a7f67c16035cd59ba727b  core/hooks/leitstand_auftrag.py
