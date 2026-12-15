# Mini-Spec: Dirigent-Dienst hält die Seitenleiste je Auftrag (#922)

Codestelle: `core/hooks/dirigent_dienst.py`, `_seitenleiste()` und Aufrufer. Teil von Epic #894.
Befunde aus dem Intake (Issue-Kommentar 2026-12-15) sind eingearbeitet.

## Acceptance Criteria

- **AC-1:** Given ein Auftrag ohne eigenen herdr-Bereich und ein Lauf unter Cron ohne `HERDR_WORKSPACE_ID` / `HERDR_PANE_ID` / When der Dienst die Seitenleiste aktualisiert / Then legt er per `herdr workspace create --label "Dirigent <Auftrag>"` einen eigenen Bereich an und ruft das Leisten-Skript mit `HERDR_WORKSPACE_ID` und `HERDR_PANE_ID` dieses Bereichs auf; das Protokoll zeigt `ok`, nicht `Exit 2`.
- **AC-2:** Given ein Epic-Auftrag oder eine Kette / When das Leisten-Skript gerufen wird / Then lauten die Argumente `--neu --epic '<Repo> #N'` bzw. `--neu '<Repo> #N' …` (ein Argument je Glied, im Format `<Repo> #<Nummer>`); `--issues` und `repo#n` ohne Leerzeichen werden nie übergeben. Der Test prüft das Format mit einem Attrappen-Skript, das wie das echte Skript ungültige Filter ablehnt.
- **AC-3:** Given ein Auftrag mit bereits angelegtem Leisten-Bereich / When der Dienst erneut läuft / Then wird derselbe Bereich wiederverwendet (Zuordnung Auftragsschlüssel → Bereichs-ID in `zustand.json`, Prüfung per `herdr workspace list`), es entsteht nie eine zweite Leiste; `--neu` sorgt dafür, dass entfernte Glieder aus der Leiste verschwinden.
- **AC-4:** Given sich die Kette eines Auftrags ändert und damit der Schlüssel `kette:…` / When der Dienst läuft / Then wird der Bereich nicht doppelt angelegt: ein vom Dienst angelegter Bereich ohne zugehörigen Auftrag (Label beginnt mit `Dirigent `, Bereichs-ID in `zustand.json`) wird geschlossen.
- **AC-5:** Given ein Auftrag, der fertig ist oder entfernt wurde / When der Dienst läuft / Then schließt er den zugehörigen, selbst angelegten Bereich per `herdr workspace close`; fremde Bereiche (nicht in `zustand.json`) schließt er nie.
- **AC-6:** Given ein Auftrag, dessen Bereich fehlt (z. B. von Hand geschlossen) / When der Dienst läuft, auch ohne Start oder Schließen einer Sitzung / Then legt er Bereich und Leiste neu an; die Leisten-Pflege läuft also bei jedem Lauf, nicht nur nach Aktionen.
- **AC-7:** Given herdr ist nicht erreichbar oder das Skript fehlt / When der Dienst die Leiste pflegt / Then schreibt er nur eine Protokollzeile `seitenleiste: fehler: …` und der Lauf geht weiter (kein Abbruch).

## Was darf sich nicht ändern

- Start, Schließen und Anstoßen von Sitzungen sowie die Abnahme-Schritte (#915) laufen wie bisher.
- Der Auftragsschlüssel `kette:…` / `epic:…` bleibt unverändert; nur die Zuordnung zum Bereich kommt dazu.
- Das Leisten-Skript in `henemm-infra` wird nicht geändert.
- Nur vom Dienst selbst angelegte Bereiche werden je geschlossen.

## Manuelle Test-Schritte

Keine für den PO. Nachweis automatisiert (Unit-Tests mit Attrappen für `herdr` und Skript) und einmal auf dem Server per `env -i` unter denselben Bedingungen wie Cron (Leiste sichtbar, Protokoll ohne `fehler`).

## Inline-Test (wird während Implementierung geschrieben)

- [ ] Test: Umgebung und Argumente (AC-1, AC-2) mit formatprüfender Attrappe
- [ ] Test: Wiederverwendung, Kettenwechsel, Aufräumen, Schließen (AC-3 bis AC-6)
- [ ] Test: herdr-Ausfall nur im Protokoll (AC-7)
