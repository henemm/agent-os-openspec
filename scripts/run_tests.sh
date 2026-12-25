#!/usr/bin/env bash
# Standard-Testbefehl fuer qa_gate.test_command (#1589): laeuft in jeder Arbeitskopie
# auf jedem Rechner. Nimmt ein Python mit pytest, pyyaml und xdist; fehlt eines,
# legt es einmalig ein venv unter ~/.cache/openspec-test-venv an.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
have() { "$1" -c 'import pytest, yaml, xdist' >/dev/null 2>&1; }
PY=python3
if ! have "$PY"; then
  VENV="${OPENSPEC_TEST_VENV:-$HOME/.cache/openspec-test-venv}"
  have "$VENV/bin/python" || { python3 -m venv "$VENV" && "$VENV/bin/pip" install -q pytest pyyaml pytest-xdist; }
  PY="$VENV/bin/python"
fi
exec "$PY" -m pytest tests/ -n 4 -q --no-header -rfE --tb=short "$@"
