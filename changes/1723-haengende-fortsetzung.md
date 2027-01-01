bump: patch

### Fixed — Sitzungen bleiben beim Kontext-Leeren nicht mehr hängen (#1723)

- Ein Hintergrundbefehl, der nie endet (Beobachter, Server), hielt das Leeren für immer auf und
  nichts stieß die Sitzung wieder an. Jetzt wartet sie höchstens 30 Minuten ab dem ersten Zugende
  (`OPENSPEC_KONTEXT_HINTERGRUND_FRIST` in Sekunden, `0` = altes Verhalten), leert dann und nennt
  die laufenden Befehle im Fortsetzungsauftrag. Eingabe oder neues Zugende heben das Warten auf.
- Läuft beim Warten noch ein Zug (Zwischenmeldung, fertiger Befehl), wird der Stand neu gesichert;
  ein `/clear` von Hand beendet das Warten.
- Das Neuladen des Plugins tippt nicht mehr in ein Terminal, in dem gerade der Kontext geleert wird.
- Eine ruhende Sitzung mit laufendem Hintergrundbefehl meldet `hc` als `working` („1 shell still
  running“); das Leeren erkennt sie jetzt als ruhend, auch beim Leitstand.
