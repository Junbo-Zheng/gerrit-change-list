# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Junbo Zheng
"""Render query results: a colored terminal table + a Markdown report file.

Terminal coloring is gated on `stdout.isatty()` and the NO_COLOR convention
(https://no-color.org). When color is off, output is plain text that still
reads correctly — color is never the only signal.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime

from .query import Commit

# Column width caps (terminal table only).
W_PERSON = 18
W_TIME = 25
W_PATCH = 48
W_SUBJECT = 50

HEADER = ["Merge time", "Patch", "Submitter", "Subject"]


def _color_enabled() -> bool:
    if "NO_COLOR" in os.environ:
        return False
    return sys.stdout.isatty()


def _c(text: str, code: str, enabled: bool) -> str:
    return f"\033[{code}m{text}\033[0m" if enabled else text


def _trunc(s: str, width: int) -> str:
    return s if len(s) <= width else s[: width - 1] + "…"


def _person(c: Commit, by_committer: bool) -> str:
    name = c.committer_name if by_committer else c.author_name
    email = c.committer_email if by_committer else c.author_email
    return f"{name} <{email}>"


def _patch_label(c: Commit) -> str:
    # Short token for the patch link: prefer Change-Id, fall back to commit hash.
    # The full token is already carried in the URL (https://<host>/q/<token>),
    # so the link text only needs a short identifier.
    if c.change_id:
        return c.change_id[:11]
    if c.patch_url:
        return c.hash[:11]
    return ""


def print_terminal(
    grouped: list[tuple[str, list[Commit]]],
    *,
    by_committer: bool,
    since: str | None,
    until: str | None,
) -> None:
    enabled = _color_enabled()
    rng = until if until else "now"
    print(_c("gerrit-change-list", "1;36", enabled) + f"  range: {since} .. {rng}")
    total = sum(len(cs) for _, cs in grouped)
    print(f"{total} commit(s) across {len(grouped)} repo(s)\n")

    for repo, commits in grouped:
        print(_c(repo, "1;33", enabled) + f"  ({len(commits)})")
        rows = [
            [
                _trunc(c.committer_date, W_TIME),
                _trunc(c.patch_url, W_PATCH),
                _trunc(_person(c, by_committer), W_PERSON),
                _trunc(c.subject, W_SUBJECT),
            ]
            for c in commits
        ]
        widths = [
            max(len(h), max((len(r[i]) for r in rows), default=0))
            for i, h in enumerate(HEADER)
        ]
        fmt = "  ".join(f"{{:<{w}}}" for w in widths)
        print("  " + _c(fmt.format(*HEADER), "2", enabled))
        for r in rows:
            print("  " + fmt.format(*r))
        print()


def render_markdown(
    grouped: list[tuple[str, list[Commit]]],
    *,
    by_committer: bool,
    since: str | None,
    until: str | None,
    root: str,
) -> str:
    rng = until if until else "now"
    total = sum(len(cs) for _, cs in grouped)
    person_col = "Committer" if by_committer else "Author"
    lines = [
        "# gerrit-change-list report",
        "",
        f"- **Path**: `{root}`",
        f"- **Range**: `{since}` .. `{rng}`",
        f"- **Total**: {total} commit(s) across {len(grouped)} repo(s)",
        f"- **Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
    ]
    if not grouped:
        lines.append("_No commits in range._\n")
        return "\n".join(lines)

    for repo, commits in grouped:
        lines.append(f"## `{repo}`  ({len(commits)})")
        lines.append("")
        lines.append(f"| Merge time | Patch | {person_col} | Subject |")
        lines.append("|---|---|---|---|")
        for c in commits:
            person = _person(c, by_committer).replace("|", "\\|")
            subj = c.subject.replace("|", "\\|").replace("\n", " ")
            patch = f"[{_patch_label(c)}]({c.patch_url})" if c.patch_url else "-"
            lines.append(f"| {c.committer_date} | {patch} | {person} | {subj} |")
        lines.append("")
    return "\n".join(lines)
