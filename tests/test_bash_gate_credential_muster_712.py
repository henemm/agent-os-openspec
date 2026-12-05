"""bash_gate: Schluessel-Pruefung erkennt Anthropic- und AWS-Schluessel (#712).

Spec: docs/specs/fast/fix-712-credential-muster.md (AC-1 bis AC-4).

Testschluessel werden zur Laufzeit zusammengesetzt; im Quelltext steht nie ein
zusammenhaengender Schluessel. Wirkungstests rufen `core/hooks/bash_gate.py`
dieses Arbeitsbaums als echten Subprozess auf, gegen eine Sandbox in tmp_path.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
BASH_GATE = HOOKS_DIR / "bash_gate.py"
sys.path.insert(0, str(HOOKS_DIR))

import bash_gate  # noqa: E402

ANTHROPIC_KEY = "sk-ant-" + "api03-" + "Ab1_" * 10 + "x-Yz"
AWS_KEY = "AKIA" + "IOSFODNN7" + "EXAMPLE"
GH_TOKEN = "ghp_" + "a" * 36


# --------------------------------------------------------------------- #
# Sandbox + Gate-Aufruf (Stil wie test_bash_gate_whitelist_unzerlegbar_711)
# --------------------------------------------------------------------- #

def _sandbox(tmp_path: Path) -> Path:
    (tmp_path / ".claude").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".git").mkdir(exist_ok=True)
    return tmp_path


def _gate(command: str, project_dir: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    for var in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK"):
        env.pop(var, None)
    env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    env["CLAUDE_TOOL_INPUT"] = json.dumps({"command": command})
    return subprocess.run(
        [sys.executable, str(BASH_GATE)],
        cwd=str(project_dir), env=env, capture_output=True, text=True, timeout=60,
    )


# --------------------------------------------------------------------- #
# AC-1 / AC-2: neue Muster
# --------------------------------------------------------------------- #

def test_ac1_anthropic_schluessel_erkannt():
    cmd = "curl -H 'x-api-key: " + ANTHROPIC_KEY + "' https://api.anthropic.com"
    assert bash_gate._contains_hardcoded_credentials(cmd, {}) == "Anthropic API key"


def test_ac2_aws_schluessel_erkannt():
    cmd = "export AWS_ACCESS_KEY_ID=" + AWS_KEY
    assert bash_gate._contains_hardcoded_credentials(cmd, {}) == "AWS Access Key ID"


@pytest.mark.parametrize("cmd", [
    "echo " + ANTHROPIC_KEY,
    "aws s3 ls --access-key " + AWS_KEY,
], ids=["anthropic", "aws"])
def test_ac1_ac2_gate_blockt(tmp_path, cmd):
    proj = _sandbox(tmp_path)
    r = _gate(cmd, proj)
    assert r.returncode == 2, (r.returncode, r.stdout, r.stderr)
    assert "Hardcoded" in r.stderr, r.stderr


# --------------------------------------------------------------------- #
# AC-3: Gegenproben
# --------------------------------------------------------------------- #

@pytest.mark.parametrize("cmd", [
    "export ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY",
    "curl -H \"x-api-key: $ANTHROPIC_API_KEY\" https://api.anthropic.com",
    "aws configure set aws_access_key_id ${AWS_ACCESS_KEY_ID}",
    "echo 'Format: sk-ant-...'",
    "echo 'Format: sk-ant-<key>'",
    "echo AKIA",
    "echo " + "akia" + "iosfodnn7example",
    "echo X" + AWS_KEY,
    "echo " + AWS_KEY + "Z",
    "echo " + AWS_KEY + "9",
])
def test_ac3_gegenproben_kein_treffer(cmd):
    assert bash_gate._contains_hardcoded_credentials(cmd, {}) is None


# --------------------------------------------------------------------- #
# AC-4: leere Musterliste = eingebaute Muster; eigene Liste ersetzt
# --------------------------------------------------------------------- #

def test_ac4_leere_liste_nutzt_eingebaute_muster():
    cfg = {"credentials_guard": {"patterns": []}}
    assert bash_gate._contains_hardcoded_credentials("echo " + GH_TOKEN, cfg) \
        == "GitHub Personal Access Token"
    assert bash_gate._contains_hardcoded_credentials("echo " + ANTHROPIC_KEY, cfg) \
        == "Anthropic API key"


def test_ac4_fehlender_oder_none_eintrag_nutzt_eingebaute_muster():
    for cfg in ({"credentials_guard": {}}, {"credentials_guard": None},
                {"credentials_guard": {"patterns": None}}):
        assert bash_gate._contains_hardcoded_credentials("echo " + GH_TOKEN, cfg) \
            == "GitHub Personal Access Token", cfg


def test_ac4_eigene_liste_ersetzt_eingebaute():
    cfg = {"credentials_guard": {"patterns": [[r"FOO[0-9]{4}", "foo"]]}}
    assert bash_gate._contains_hardcoded_credentials("echo FOO1234", cfg) == "foo"
    assert bash_gate._contains_hardcoded_credentials("echo " + ANTHROPIC_KEY, cfg) is None
