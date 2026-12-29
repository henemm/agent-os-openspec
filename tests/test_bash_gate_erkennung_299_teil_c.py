"""hook_utils._strip_shell_comments: '#' ohne Kommentar, unausgewogene Quotes (#299 Teil C, #316, #319).

Die Wirkungstests gegen die State-Integrity-Sperre entfielen mit dem Rueckbau (#1712).
"""

import sys
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))
import hook_utils  # noqa: E402


def test_hash_ohne_kommentar_bleibt_unveraendert():
    wrong = []
    strip = getattr(hook_utils, "_strip_shell_comments", None)
    if strip is None:
        wrong.append("  hook_utils._strip_shell_comments fehlt")
    else:
        for cmd in ["a#b", "echo $#", "echo ${#x}", "git log --grep=#1431", 'git commit -m "x # y"']:
            out = strip(cmd)
            if out != cmd:
                wrong.append(f"  {cmd!r}: veraendert zu {out!r}")
        out = strip("git status # don't")
        if "don" in out:
            wrong.append(f"  'git status # don't': Kommentar nicht entfernt ({out!r})")

    assert not wrong, "AC-5:\n" + "\n".join(wrong)


# --- AC-6 unausgewogene Quotes ----------------------------------------------------

def test_unausgewogene_quotes_bleiben_unveraendert():
    cmd = "echo 'abc # x"
    assert hook_utils._strip_shell_comments(cmd) == cmd


def test_kommentarzeichen_hinter_klammer_ist_kein_kommentar():
    """F004: nach `$(..)` beginnt kein Wort, `)#x` ist kein Kommentar."""
    cmd = "echo $(echo a)#x; git commit -m x"
    assert hook_utils._strip_shell_comments(cmd) == cmd
