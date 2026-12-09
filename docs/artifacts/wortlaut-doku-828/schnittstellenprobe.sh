#!/usr/bin/env bash
# Schnittstellenprobe #828 (AC-3): je Zeile ein tragendes Token entfernen, nur die
# zugehoerige Testdatei laufen lassen; erwartet: Exit != 0 und der genannte Test rot.
# Liste: DATEI|TOKEN|TESTDATEI|ERWARTET_ROT[|KONTEXT]
#   ohne KONTEXT: jedes Vorkommen von TOKEN in DATEI wird entfernt;
#   mit KONTEXT:  nur das eine Vorkommen innerhalb des (eindeutigen) Textstuecks KONTEXT.
#   TOKEN __DATEI__: DATEI wird geloescht (Existenz-Pruefungen).
# Aufruf: bash docs/artifacts/wortlaut-doku-828/schnittstellenprobe.sh [python] [liste]
cd "$(dirname "$0")/../../.." || exit 2
PY="${1:-python3}"
DIR=docs/artifacts/wortlaut-doku-828
LIST="${2:-$DIR/schnittstellenprobe-liste.txt}"
PROBE=$DIR/umformulierungsprobe.py
ok=0; bad=0
while IFS='|' read -r file token testfile expect kontext; do
  [ -z "$file" ] && continue
  if [ -n "$kontext" ]; then
    out=$("$PY" "$PROBE" --datei "$file" --token="$token" --kontext "$kontext" --tests "$testfile" 2>&1); rc=$?
  else
    out=$("$PY" "$PROBE" --datei "$file" --token="$token" --tests "$testfile" 2>&1); rc=$?
  fi
  removed=$(printf '%s\n' "$out" | grep -m1 "Token" | sed 's/^ *//')
  red=$(printf '%s\n' "$out" | grep "^   FAILED" | sed 's/^   FAILED //; s/ - .*//' | tr '\n' ' ')
  if [ $rc -ne 0 ] && printf '%s' "$red" | grep -q "$expect" && ! printf '%s' "$removed" | grep -q "^NULL"; then
    verdict=ROT-OK; ok=$((ok+1)); else verdict=FEHLT; bad=$((bad+1)); fi
  printf '%s | Token %s | Datei %s | Exit %s | erwartet rot: %s\n    entfernt: %s\n    rot: %s\n' \
    "$verdict" "$token" "$file" "$rc" "$expect" "$removed" "$red"
done < "$LIST"
echo "== Ergebnis ($LIST): $ok ROT-OK, $bad FEHLT"
[ $bad -eq 0 ]
