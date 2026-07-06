# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Junbo Zheng
"""Integration tests for query_repo against real (temp) git repos."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from gerrit_change_list.gerrit import derive_base, get_remote_url
from gerrit_change_list.query import query_repo

CHANGE_A = "I" + "a" * 40
CHANGE_B = "I" + "b" * 40


def _make_repo(path: Path, commits: list[tuple[str, str, str | None]]) -> None:
    """Create a repo and append one commit per (date, subject, change_id).

    `date` is an ISO datetime like '2026-07-05T14:30:00'; it is applied to
    both author and committer dates in the +0800 offset.
    """
    path.mkdir(parents=True)
    subprocess.run(["git", "-C", str(path), "init", "-q", "-b", "main"], check=True)
    subprocess.run(
        ["git", "-C", str(path), "config", "user.email", "t@example.com"], check=True
    )
    subprocess.run(
        ["git", "-C", str(path), "config", "user.name", "Tester"], check=True
    )
    for date, subj, cid in commits:
        (path / "f.txt").write_text(f"{date} {subj}")
        subprocess.run(["git", "-C", str(path), "add", "-A"], check=True)
        env = {
            **os.environ,
            "GIT_AUTHOR_DATE": f"{date} +0800",
            "GIT_COMMITTER_DATE": f"{date} +0800",
        }
        msg = subj if cid is None else f"{subj}\n\nChange-Id: {cid}"
        subprocess.run(
            ["git", "-C", str(path), "commit", "-q", "-m", msg],
            check=True,
            env=env,
        )


def test_query_parses_commit_fields(tmp_path: Path) -> None:
    repo = tmp_path / "r"
    _make_repo(repo, [("2026-07-05T14:30:00", "feat: x", CHANGE_A)])
    commits, err = query_repo(
        str(repo), "2026-07-05 00:00 +0800", "2026-07-06 00:00 +0800"
    )
    assert err == ""
    assert len(commits) == 1
    c = commits[0]
    assert c.subject == "feat: x"
    assert c.change_id == CHANGE_A
    assert c.author_name == "Tester"
    assert c.committer_date.startswith("2026-07-05T14:30:00")
    assert len(c.hash) == 40


def test_query_filters_by_committer_date_range(tmp_path: Path) -> None:
    repo = tmp_path / "r"
    _make_repo(
        repo,
        [
            ("2026-07-04T10:00:00", "old commit", CHANGE_A),
            ("2026-07-05T14:30:00", "new commit", CHANGE_B),
        ],
    )
    commits, err = query_repo(
        str(repo), "2026-07-05 00:00 +0800", "2026-07-06 00:00 +0800"
    )
    assert err == ""
    assert [c.subject for c in commits] == ["new commit"]


def test_query_commit_without_change_id(tmp_path: Path) -> None:
    repo = tmp_path / "r"
    _make_repo(repo, [("2026-07-05T14:30:00", "no changeid here", None)])
    commits, _ = query_repo(
        str(repo), "2026-07-05 00:00 +0800", "2026-07-06 00:00 +0800"
    )
    assert len(commits) == 1
    assert commits[0].change_id == ""


def test_query_patch_url_uses_derived_base(tmp_path: Path) -> None:
    repo = tmp_path / "r"
    _make_repo(repo, [("2026-07-05T14:30:00", "feat: x", CHANGE_A)])
    subprocess.run(
        [
            "git",
            "-C",
            str(repo),
            "remote",
            "add",
            "origin",
            "ssh://u@gerrit.example.com:29418/p",
        ],
        check=True,
    )
    base = derive_base(get_remote_url(str(repo)))
    commits, _ = query_repo(
        str(repo), "2026-07-05 00:00 +0800", "2026-07-06 00:00 +0800", base_url=base
    )
    assert len(commits) == 1
    # ssh port 29418 must be dropped from the browse URL.
    assert commits[0].patch_url == f"https://gerrit.example.com/q/{CHANGE_A}"


def test_query_no_commits_in_range(tmp_path: Path) -> None:
    repo = tmp_path / "r"
    _make_repo(repo, [("2026-07-04T10:00:00", "old", CHANGE_A)])
    commits, err = query_repo(
        str(repo), "2026-12-01 00:00 +0800", "2026-12-02 00:00 +0800"
    )
    assert err == ""
    assert commits == []
