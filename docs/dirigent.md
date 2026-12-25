# Dirigent: was davon bleibt

Der frühere Dirigent, der die Aufgaben eines Epics selbst gestartet und abgenommen hat, ist abgebaut ([#1617](https://github.com/henemm/agent-os-openspec/issues/1617), Epic [#1156](https://github.com/henemm/agent-os-openspec/issues/1156)). Ganze Vorhaben steuerst du heute über den Leitstand deines Projekts (siehe [Bedienung](bedienung.md)). Geblieben sind die Rechnerdatei, die Auslastung im Cockpit und der Label-Vertrag des Leitstands.

## Rechner einrichten

Welche Rechner das Cockpit und der Leitstand kennen, steht in `~/.openspec/dirigent/rechner.json` (anderer Ordner: `OPENSPEC_DIRIGENT_DIR`). Beispiel mit erfundenen Namen:

```json
{
  "Werkbank": {"plaetze": 3, "zugang": "lokal", "ohne_repos": ["app-ios"]},
  "Rechenknecht": {"plaetze": 2, "ssh": "knecht"},
  "Laptop Anna": {"plaetze": 2, "ssh": "anna", "mobil": true,
                  "ordner": {"webseite": "/Users/anna/code/webseite"},
                  "arbeitsordner": {"webseite": ["webseite-entwurf"]}},
  "Altgeraet": {"plaetze": 0, "ssh": "alt"}
}
```

- Rechnernamen wie in `herdr`: nur A–Z, a–z, Ziffern, Leerzeichen, `.`, `_` und `-` (keine Umlaute); andere gelten als Fehler in der Datei.
- `plaetze`: so viele Sitzungen arbeiten dort höchstens gleichzeitig (0 = keine).
- `ssh`, `zugang`: Der eigene Rechner ist der Eintrag mit `"zugang": "lokal"`, sonst der einzige ohne `ssh`, sonst der Rechnername des Systems; `OPENSPEC_DIRIGENT_RECHNER` geht allem vor.
- `mobil`: Ist der Rechner aus, gilt das nicht als Ausfall.
- `ohne_repos`, `ordner`: Repos, die dort nicht laufen, bzw. die einzigen Repos dort samt Pfad.
- `arbeitsordner`: `{"<Repo>": ["<Ordnername>"]}`; Sitzungen in diesem Ordner zählen für das Repo, ihre Aufgabennummern meinen dessen Issues. Steht ein Ordnername bei zwei Repos desselben Rechners, zählt er für keines.

Ohne Datei gilt nur der eigene Rechner, mit einem Platz. Fehlt die Datei oder enthält sie keinen Eintrag mit `plaetze`, gilt im Übergang ([#1050](https://github.com/henemm/agent-os-openspec/issues/1050)) die alte `rechner.json` aus `henemm-infra`, falls vorhanden.

## Auslastung

Das Cockpit zeigt je Rechner Plätze, Prozessor und Speicher (`core/hooks/dirigent_auslastung.py`, #1262). Gemessen wird ohne Werkzeug außerhalb des Plugins: der eigene Rechner direkt, die anderen mit Plätzen nur lesend per `ssh <ssh>` (ohne `ssh`-Eintrag keine Messung). Ist der Speicher knapp (Linux: unter 5 % verfügbar, macOS: Druckstufe ab 4) oder die Last mindestens so hoch wie die Zahl der Kerne, gilt der Rechner als gesperrt für neue Starts. `OPENSPEC_KAPAZITAET=0` schaltet die Messung ab.

## Wartestellen im Leitstand

Ein Leitstand bekommt neue Wartestellen und beendete Sitzungen seines Projekts selbst gemeldet (`core/hooks/leitstand_warten.py`, #1209): Es liest `hc ls` auf dem eigenen Rechner und per SSH auf den Rechnern aus `~/.openspec/leitstand.json`, nur lesend.

## Label-Vertrag des Leitstands (#1255)

Ein Wächter auf dem Server (henemm-infra#798) erkennt abgestürzte Leitstand-Sitzungen an ihren Terminal-Labels und ersetzt sie genau einmal. Dafür gilt: Ein Absturz hinterlässt die Labels, ein bewusstes Ende räumt sie ab.

| Label | Gesetzt von | Bedeutung | Bei bewusstem Ende | Bei Absturz |
|-------|-------------|-----------|--------------------|-------------|
| `openspec.rolle` | Leitstand beim Start | Sitzung ist ein Leitstand | geleert (leer = bewusst beendet; per `/exit` räumt das der SessionEnd-Hook `leitstand_ende.py` ab, `/clear` nicht) | bleibt stehen |
| `openspec.stand` | Leitstand | führendes Issue `<N>` (nicht `openspec.epic`) | irrelevant, da Rolle leer | bleibt stehen |

Ein hartes Ende (SIGKILL, Rechner aus) räumt nichts ab und gilt als Ausfall.
