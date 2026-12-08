#!/bin/bash
# #816: Testlauf unter kuenstlicher Rechnerlast (macOS).
# Usage: [NW=<worker>] [PY=<python>] lastlauf.sh <out> <brenner> [pytest-args...]
cd "$(git rev-parse --show-toplevel)" || exit 1
OUT=$1; N=$2; shift 2
PIDS=(); for ((i=0;i<N;i++)); do yes > /dev/null & PIDS+=($!); done
L0=$(sysctl -n vm.loadavg)
"${PY:-python3}" -m pytest -n "${NW:-4}" -q -p no:cacheprovider "$@" > "$OUT" 2>&1; RC=$?
L1=$(sysctl -n vm.loadavg)
kill "${PIDS[@]}" 2>/dev/null; wait 2>/dev/null
echo "rc=$RC load_vor=$L0 load_nach=$L1"
grep -E "^(FAILED|ERROR)|passed|failed" "$OUT" | tail -30
