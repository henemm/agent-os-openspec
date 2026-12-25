#!/usr/bin/env python3
"""Baut den Auslieferungszweig ``plugin-dist`` aus einem Commit (#1628).

Der Marktplatz liefert den Zweig ``plugin-dist`` aus statt des ganzen Repos.
Dieses Skript nimmt den Baum eines Commits, entfernt die Nachweis- und
Testordner (``EXCLUDE``) und legt daraus einen Commit an, dessen Eltern der
bisherige Kopf von ``plugin-dist`` ist (normaler Push ohne Zwang moeglich).
Ohne Eltern entsteht ein Wurzel-Commit; ist der Baum unveraendert, entsteht
kein neuer Commit.

Gearbeitet wird mit einem eigenen ``GIT_INDEX_FILE`` in einem Temp-Ordner:
HEAD, normaler Index und Arbeitsbaum bleiben unberuehrt.

Aufruf:
    build_plugin_dist.py --root <repo> --source <commit-ish>
                         [--parent <commit-ish oder leer>] [--message <text>]

Ausgabe: ``DIST_SHA=``, ``DIST_TREE=``, ``DIST_BYTES=``, ``CHANGED=yes|no``.
Exit 1, wenn der Baum groesser als ``LIMIT_BYTES`` ist oder git scheitert.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile

EXCLUDE = ("docs/artifacts", "docs/specs", "docs/context", "docs/briefings", "tests")
LIMIT_BYTES = 20 * 1024 * 1024


def _git(root: str, args: list[str], env: dict | None = None) -> str:
    res = subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {res.stderr.strip()}")
    return res.stdout.strip()


def _resolve(root: str, rev: str) -> str | None:
    """Commit-SHA zu ``rev`` oder None, wenn es ihn nicht gibt."""
    res = subprocess.run(["git", "rev-parse", "-q", "--verify", f"{rev}^{{commit}}"],
                         cwd=root, capture_output=True, text=True)
    return res.stdout.strip() if res.returncode == 0 else None


def build_tree(root: str, source: str) -> str:
    """Gefilterter Baum von ``source`` ueber einen eigenen Index."""
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
        _git(root, ["read-tree", source], env)
        _git(root, ["rm", "-r", "--cached", "-q", "-f", "--ignore-unmatch", "--", *EXCLUDE], env)
        return _git(root, ["write-tree"], env)


def tree_bytes(root: str, tree: str) -> int:
    """Summe der Blob-Groessen im Baum."""
    total = 0
    for line in _git(root, ["ls-tree", "-r", "-l", tree]).splitlines():
        size = line.split()[3]
        if size.isdigit():
            total += int(size)
    return total


def make_commit(root: str, tree: str, parent: str | None, message: str) -> tuple[str, bool]:
    """Commit fuer ``tree``; bei gleichem Baum wie ``parent`` kein neuer."""
    if parent and _git(root, ["rev-parse", f"{parent}^{{tree}}"]) == tree:
        return parent, False
    args = ["commit-tree", tree, "-m", message]
    if parent:
        args += ["-p", parent]
    return _git(root, args), True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--source", required=True)
    ap.add_argument("--parent", default="")
    ap.add_argument("--message", default="")
    args = ap.parse_args(argv)
    try:
        source = _resolve(args.root, args.source)
        if source is None:
            raise RuntimeError(f"Quelle {args.source!r} ist kein Commit")
        parent = _resolve(args.root, args.parent) if args.parent else None
        tree = build_tree(args.root, source)
        size = tree_bytes(args.root, tree)
        if size > LIMIT_BYTES:
            print(f"DIST_BYTES={size} ueber der Grenze von 20 MB ({LIMIT_BYTES} Bytes)",
                  file=sys.stderr)
            return 1
        message = args.message or f"dist: {source[:7]} ohne Nachweise und Tests (#1628)"
        sha, changed = make_commit(args.root, tree, parent, message)
    except RuntimeError as exc:
        print(f"build_plugin_dist: {exc}", file=sys.stderr)
        return 1
    print(f"DIST_SHA={sha}")
    print(f"DIST_TREE={tree}")
    print(f"DIST_BYTES={size}")
    print(f"CHANGED={'yes' if changed else 'no'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
