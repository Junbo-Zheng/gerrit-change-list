# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Junbo Zheng
"""Query commits from a single repo via `git log`, filtered by committer date.

`git log --since`/`--until` filter on the committer date (merge time), not the
author date — exactly the semantics the tool promises. We use a NUL-separated
`-z` output with a unit-separator field delimiter so commit bodies (which may
contain newlines) parse reliably.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass

FIELD = "\x1f"  # unit separator: between fields within one commit
CHANGE_ID_RE = re.compile(r"^\s*Change-Id:\s*(I[0-9a-f]{40})\s*$", re.MULTILINE)


@dataclass
class Commit:
    repo: str
    hash: str
    author_name: str
    author_email: str
    committer_name: str
    committer_email: str
    committer_date: str  # ISO 8601 from %cI
    subject: str
    change_id: str
    patch_url: str


def query_repo(
    repo: str,
    since: str | None,
    until: str | None,
    *,
    author: str | None = None,
    max_count: int | None = None,
    reverse: bool = False,
    base_url: str | None = None,
) -> tuple[list[Commit], str]:
    """Return `(commits, stderr)`. `stderr` is '' on success.

    `base_url` is the pre-derived Gerrit base for this repo; passing it in
    keeps the gerrit module out of the hot loop.
    """
    fmt = FIELD.join(["%H", "%an", "%ae", "%cn", "%ce", "%cI", "%s", "%B"])
    args: list[str] = [
        "git",
        "-C",
        repo,
        "log",
        "-z",
        f"--format={fmt}",
    ]
    if since:
        args.append(f"--since={since}")
    if until:
        args.append(f"--until={until}")
    if author:
        args.append(f"--author={author}")
    if max_count:
        args.append(f"--max-count={max_count}")
    if reverse:
        args.append("--reverse")

    res = subprocess.run(args, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        return [], (res.stderr or f"git log failed (exit {res.returncode})").strip()

    commits: list[Commit] = []
    for rec in res.stdout.split("\x00"):
        if not rec:
            continue
        parts = rec.split(FIELD)
        if len(parts) < 8:
            continue
        h, an, ae, cn, ce, ci, subj, body = parts[:8]
        m = CHANGE_ID_RE.search(body or "")
        cid = m.group(1) if m else ""
        commits.append(
            Commit(
                repo=repo,
                hash=h,
                author_name=an,
                author_email=ae,
                committer_name=cn,
                committer_email=ce,
                committer_date=ci,
                subject=subj,
                change_id=cid,
                patch_url=gerrit_patch_url(base_url, cid, h),
            )
        )
    return commits, ""


# Local import shim to avoid a circular import at module load time.
def gerrit_patch_url(base: str | None, cid: str, h: str) -> str:
    from .gerrit import patch_url

    return patch_url(base, cid, h)
