"""hook_utils: Aliase ueber git-Umgebungsvariablen erkennen (#324, Rest aus #299 Teil C).

Die Wirkungstests gegen das Commit-Gate von bash_gate entfielen mit dem Rueckbau (#1712).
"""

import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))

import hook_utils  # noqa: E402


# --- AC-8: kaputte Eingaben -----------------------------------------------------

KAPUTT = [
    "GIT_CONFIG_COUNT=abc git status",
    "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.ci git status",
    "GIT_CONFIG_PARAMETERS=\"'alias.ci=commit\" git status",
    "git --config-env=alias.ci git status",
]


def test_kaputte_eingaben_fail_open_ohne_exception():
    for cmd in KAPUTT:
        hook_utils.git_subcommands(cmd)
        hook_utils.git_head_subcommands(cmd)
        hook_utils.git_runs_foreign_code(cmd)


KAPUTT_COUNT = "GIT_CONFIG_COUNT=²"  # Nicht-ASCII-Ziffer: isdigit() ja, int() nein (F001)


def test_count_mit_nicht_ascii_ziffer_fail_open():
    for cmd in (f"{KAPUTT_COUNT} git status",
                f"{KAPUTT_COUNT} GIT_CONFIG_KEY_0=alias.ci GIT_CONFIG_VALUE_0=commit git ci -m x"):
        hook_utils.git_subcommands(cmd)
        hook_utils.git_head_subcommands(cmd)
        hook_utils.git_runs_foreign_code(cmd)


# --- AC-9: kein Zustand, Signaturen ---------------------------------------------

def test_kein_zustand_zwischen_aufrufen_und_signaturen_stabil():
    mit = "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.zz324 GIT_CONFIG_VALUE_0=commit git zz324 -m x"
    ohne = "git zz324 -m x"
    assert "commit" in hook_utils.git_subcommands(mit), "Env-Alias muss aufgeloest werden"
    assert "commit" not in hook_utils.git_subcommands(ohne), "Zustand leckt zwischen Aufrufen"
    assert str(inspect.signature(hook_utils.git_subcommands)) == '(command: str, depth: int = 0) -> \'list[str]\''
    assert str(inspect.signature(hook_utils.git_head_subcommands)) == "(command: str) -> 'list[str]'"
    assert str(inspect.signature(hook_utils.git_runs_foreign_code)) == "(command: str) -> bool"
    assert str(inspect.signature(hook_utils.is_git_subcommand)) == "(command: str, subcommand: str) -> bool"
    helper = getattr(hook_utils, "_command_env_aliases", None)
    assert helper is not None, "_command_env_aliases fehlt"
    assert len(inspect.getsource(helper).splitlines()) <= 50
