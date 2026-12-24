bump: patch

### Fixed — Worktree-Zwang lässt das Selbstschließen der eigenen Sitzung durch (#1556)

- Im Hauptordner erlaubt der Worktree-Zwang jetzt die festen Befehle `hc kill $HC_TERMINAL_ID` und `herdr-app do space.close --id <Kennung> --confirmed true`, jeweils auch zeitversetzt als `nohup sh -c "sleep <N>; <Befehl>" &` (N höchstens 120). Angehängte Fremdbefehle und alle übrigen Bash-Befehle bleiben gesperrt.
