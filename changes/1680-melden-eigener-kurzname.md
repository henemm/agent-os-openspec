bump: patch
### Fixed — `workflow.py melden` erkennt den eigenen Rechner an abgekürztem Namen (#1680)
- Adresse `imac/t1t` auf dem iMac (`hostname -s` = `imacm4`, `hc machine ls` leer) wird lokal zugestellt, wenn weder hc noch `leitstand.json` einen Rechner `imac` kennen und der Präfix (mindestens 3 Zeichen) am Anfang eines eigenen Namens steht. Echte Fremdrechner haben Vorrang.
