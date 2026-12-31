#!/bin/sh
# Klick auf den Dateinamen eines Bildes (#1693): $1 Pfad. Exit 0, wenn die Großansicht ihn übernommen hat.
# Nur in einer Herdr-Sitzung und nie für einen Befehl aus Claudes Bash (dort ist CLAUDECODE gesetzt).
nl='
'
[ -n "$HC_TERMINAL_ID" ] && [ -z "$CLAUDECODE" ] && [ -f "$1" ] || exit 1
case $1 in
  *"$nl"*) exit 1 ;;
  /*.[pP][nN][gG]|/*.[jJ][pP][gG]|/*.[jJ][pP][eE][gG]|/*.[gG][iI][fF]|/*.[wW][eE][bB][pP]) ;;
  *) exit 1 ;;
esac
pfad=$(printf %s "$1" | sed 's/[\\"]/\\&/g')
sh "${0%/*}/gross.sh" "$HC_TERMINAL_ID" "{\"n\":\"$$-$(date +%s)\",\"p\":[\"$pfad\"]}" 2>/dev/null
