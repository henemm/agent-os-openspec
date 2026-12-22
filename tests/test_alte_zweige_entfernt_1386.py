"""Pin-Test: alte Zweige des frueheren herdr sind entfernt (Issue #1386).

Spec: docs/specs/fast/herdr-alte-zweige-1386.md (AC-1, AC-2, AC-4, AC-5).

Geprueft wird per AST auf dem Quelltext (keine Import-Seiteneffekte), dass die
entfernten Funktionen fehlen und `HERDR_PANE_ID` nicht mehr gelesen wird; dazu
ein Verhaltenstest fuer `hook_utils.auftrag_owner_key`.
"""

import ast
import importlib
import sys
from pathlib import Path

import pytest

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"

REMOVED = {
    "herdr_bridge.py": [
        "run_herdr", "_base_args", "_next_seq", "parse_session_scope",
        "session_scope", "_pane", "_hc_pane_info", "_hc_close_workspace",
        "_hc_drop_auftrag",
    ],
    "workflow.py": ["_session_scope", "_in_herdr_session"],
    "next_suggestion.py": ["_workspace"],
}


def _tree(filename: str) -> ast.Module:
    return ast.parse((HOOKS_DIR / filename).read_text(encoding="utf-8"))


def _top_level_names(tree: ast.Module) -> set:
    names = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.add(node.target.id)
    return names


@pytest.mark.parametrize(
    "filename,name",
    [(f, n) for f, names in REMOVED.items() for n in names],
)
def test_removed_name_is_gone(filename, name):
    names = _top_level_names(_tree(filename))
    assert name not in names, f"{filename} definiert noch {name} (AC-1/AC-4/AC-5)"


def test_herdr_pane_id_not_read_in_bridge():
    """AC-2: `HERDR_PANE_ID` taucht in herdr_bridge.py nicht mehr als Wert auf."""
    hits = [
        node.lineno
        for node in ast.walk(_tree("herdr_bridge.py"))
        if isinstance(node, ast.Constant) and node.value == "HERDR_PANE_ID"
    ]
    assert hits == [], f"HERDR_PANE_ID wird noch gelesen (Zeilen {hits})"


def _hook_utils():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    return importlib.import_module("hook_utils")


def test_auftrag_owner_key_ignores_workspace_id(monkeypatch):
    """AC-5: nur noch `session-<CLAUDE_CODE_SESSION_ID>`."""
    monkeypatch.setenv("HERDR_WORKSPACE_ID", "w7")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "abc")
    assert _hook_utils().auftrag_owner_key() == "session-abc"


def test_auftrag_owner_key_source_has_no_workspace_id():
    """AC-5: der Quelltext von auftrag_owner_key nennt HERDR_WORKSPACE_ID nicht mehr."""
    tree = _tree("hook_utils.py")
    func = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "auftrag_owner_key"
    )
    hits = [
        node.lineno for node in ast.walk(func)
        if isinstance(node, ast.Constant) and node.value == "HERDR_WORKSPACE_ID"
    ]
    assert hits == [], f"auftrag_owner_key liest noch HERDR_WORKSPACE_ID (Zeilen {hits})"
