# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Junbo Zheng
"""Recursively discover git repos under a path.

A "repo" is any directory that contains a `.git` entry — either a `.git`
directory (normal checkout) or a `.git` file (worktree / submodule). This
covers both standalone repos and the many individual git repos created by
the `repo` tool, since each checked-out project is itself a normal git repo.

We never descend into `.git` directories or the `.repo/` metadata directory,
but we DO keep walking a found repo's subdirectories so nested submodules
are picked up too.
"""

from __future__ import annotations

import os

# Directory names we never recurse into.
SKIP_DIR_NAMES = {".git", ".repo"}


def find_repos(root: str) -> list[str]:
    """Return repo-root paths under `root`, in walk order, deduplicated."""
    repos: list[str] = []
    seen: set[str] = set()
    for dirpath, dirnames, filenames in os.walk(root):
        # Detect BEFORE pruning: .git is itself in SKIP_DIR_NAMES, so if we
        # pruned first the membership check below would always be False.
        is_repo = ".git" in dirnames or ".git" in filenames
        # Prune the walk so we don't enter .git/.repo subtrees.
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIR_NAMES]
        if is_repo and dirpath not in seen:
            seen.add(dirpath)
            repos.append(dirpath)
    return repos
