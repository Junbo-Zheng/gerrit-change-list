# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Junbo Zheng
"""Tests for repo discovery.

Covers the cases that matter for this tool: a normal `.git` directory, a
`.git` *file* (worktree / submodule), a nested submodule inside a found
repo, skipping `.repo/` metadata, and an empty path.
"""

from __future__ import annotations

from pathlib import Path

from gerrit_change_list.discover import find_repos


def _mkdirs(p: Path) -> Path:
    p.mkdir(parents=True)
    return p


def test_finds_normal_git_dir(tmp_path: Path) -> None:
    _mkdirs(tmp_path / "repo1" / ".git")
    _mkdirs(tmp_path / "repo2" / ".git")
    found = find_repos(str(tmp_path))
    assert {Path(r).name for r in found} == {"repo1", "repo2"}


def test_finds_git_file_worktree_or_submodule(tmp_path: Path) -> None:
    # A `.git` *file* (not directory) — what worktrees and submodules use.
    repo = _mkdirs(tmp_path / "wt")
    (repo / ".git").write_text("gitdir: /elsewhere/.git/worktrees/wt\n")
    found = find_repos(str(tmp_path))
    assert str(repo) in found


def test_finds_nested_submodule(tmp_path: Path) -> None:
    # A repo with another repo nested inside it (submodule checkout).
    outer = _mkdirs(tmp_path / "outer" / ".git")
    inner = _mkdirs(tmp_path / "outer" / "sub" / ".git")
    found = find_repos(str(tmp_path))
    assert str(outer.parent) in found
    assert str(inner.parent) in found


def test_skips_repo_metadata_dir(tmp_path: Path) -> None:
    # `.repo/` is the `repo` tool's metadata; anything inside it must be
    # ignored even if it looks like a git repo.
    _mkdirs(tmp_path / ".repo" / "manifests" / ".git")
    real = _mkdirs(tmp_path / "real-project" / ".git")
    found = find_repos(str(tmp_path))
    assert str(real.parent) in found
    assert not any(".repo" in r for r in found)


def test_empty_path_returns_empty(tmp_path: Path) -> None:
    assert find_repos(str(tmp_path)) == []


def test_root_itself_is_a_repo(tmp_path: Path) -> None:
    _mkdirs(tmp_path / ".git")
    assert str(tmp_path) in find_repos(str(tmp_path))
