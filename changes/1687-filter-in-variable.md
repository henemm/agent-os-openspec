bump: patch

### Fixed — jq-Filter in Variable oder Filterdatei gilt nicht mehr als Schlüsseldatei (#1687)
- Ein Filter mit dem Feld `.key` in einer Variablen (`jq -r "$Q"`) oder einer eigenen `.jq`-Datei wurde zu Unrecht gesperrt, sobald im selben Befehl irgendwo `bash -c` stand. Wortweise geprüft wird jetzt nur noch, was ausgeführt werden kann; Argumente von Programmen wie jq, grep oder cat und Variablen, die nur dort ankommen, werden wie ohne `bash -c` geprüft.
- Eine Variable mit `cat server.key`, die an `bash -c`, `eval`, `ssh` oder eine zweite Variable geht, bleibt gesperrt, ebenso Schlüsseldateien als Argument.
