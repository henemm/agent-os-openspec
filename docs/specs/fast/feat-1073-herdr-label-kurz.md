# Mini-Spec: Kurze Arbeitsbereichs-Namen in der Herdr-App (#1073)

## Problem und Ziel

`_handoff_label()` benennt neue Arbeitsbereiche `#N <Issue-Titel>` mit bis zu 40 Zeichen. Die Seitenleiste
der Herdr-App zeigt nur etwa 15 Zeichen; lange Namen sehen dort gleich aus. Danach sind die Namen kurz
und unterscheidbar, und ein vom Nutzer gesetzter Name bleibt bei einer Übergabe im selben Arbeitsbereich erhalten.

## Scope

Geändert: `core/hooks/workflow.py` (`_handoff_label`, neu `_label_max`, `_eigener_bereichsname`, ein Aufruf in
`_handoff_same_start`), `docs/bedienung.md`, neue Tests `tests/test_herdr_label_kurz_1073.py`. Etwa 35 Zeilen App-Code.
Kein neuer Schlüssel in `config.yaml` (Default im Code, sonst ändert sich die wirksame Gate-Config).

## Lösung

- **`_handoff_label(number)`:** `#N <Teil des Titels vor dem ersten Doppelpunkt>`, auf `herdr.label_max`
  Zeichen gekürzt (Standard 16, Werte unter 8 oder ungültige gelten als 16), ohne Leerraum am Ende.
  Hat der Titel keinen Doppelpunkt, gilt der ganze Titel; ohne Titel nur `#N`.
- **`_eigener_bereichsname()`:** Name des eigenen Arbeitsbereichs aus `herdr-app ls` (Bereich, der das Terminal
  `HC_TERMINAL_ID` enthält). Ein nicht leerer Name, der nicht mit `#` beginnt (also nicht von uns vergeben
  wurde), gilt als vom Nutzer gesetzt. Jeder Fehler oder fehlendes Programm → `None`.
- **`_handoff_same_start`:** nutzt diesen Namen statt des gebildeten Labels, wenn vorhanden. Übergaben an ein
  anderes Issue vergeben weiter ein neues kurzes Label.

**Alternative:** Namen mit `herdr-app do space.rename` nachträglich setzen. Verworfen: der Start setzt den Namen
ohnehin schon (`space.new --name`). Keine ADR betroffen.

## Acceptance Criteria

- **AC-1:** Given Titel „Kunde: Umbau U7 – Weiteres“ und Nummer 92 / When das Label gebildet wird / Then lautet es `#92 Kunde`.
- **AC-2:** Given ein langer Titel ohne Doppelpunkt / When das Label gebildet wird / Then hat es höchstens 16 Zeichen und endet nicht mit Leerraum.
- **AC-3:** Given `herdr.label_max: 24` in der Config / When das Label gebildet wird / Then gilt 24; bei ungültigem oder zu kleinem Wert (unter 8) gilt 16.
- **AC-4:** Given ein Arbeitsbereich mit Namen `mein-name` / When `_eigener_bereichsname()` läuft / Then liefert es `mein-name`; bei Namen `#5 Kunde`, leerem Namen, fehlendem Programm oder Fehler `None`.
- **AC-5:** Given ein vom Nutzer gesetzter Name / When `handoff --same --start` startet / Then erhält die Nachfolgerin diesen Namen; sonst das kurze Label.

## Was darf sich nicht ändern

Start- und Schließ-Ablauf der Übergabe, Zielrechner-Wahl, Labels am Terminal (`openspec.*`).

## Test Plan

`tests/test_herdr_label_kurz_1073.py` (Stub-`herdr-app` im PATH, Config per Monkeypatch).

## Definition of Done

Fertig, wenn die Tests grün sind und ein echter Aufruf von `_handoff_label` ein kurzes Label liefert.
