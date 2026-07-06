# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Junbo Zheng
"""CLI entry point for gerrit-change-list."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from importlib.metadata import PackageNotFoundError, version

from . import __version__
from .discover import find_repos
from .gerrit import derive_base, get_remote_url
from .output import print_terminal, render_markdown
from .query import query_repo
from .timeparse import build_range

PKG = "gerrit-change-list"


def _version() -> str:
    try:
        return version(PKG)
    except PackageNotFoundError:
        return __version__


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="gerrit-change-list",
        description=(
            "Recursively scan git repos under a path and list commits merged "
            "within a time range (by committer date), with Gerrit patch links."
        ),
    )
    p.add_argument(
        "path",
        nargs="?",
        default=".",
        help="root path to scan for git repos (default: current directory)",
    )
    time_grp = p.add_argument_group("time selector (pick one)")
    time_grp.add_argument("--day", help="YYYY-MM-DD — the whole calendar day")
    time_grp.add_argument("--hour", help="'YYYY-MM-DD HH' — the whole calendar hour")
    time_grp.add_argument(
        "--since",
        help="start time (inclusive), e.g. '2026-07-05' or " "'2026-07-05 14:00'",
    )
    time_grp.add_argument(
        "--until",
        help="end time (exclusive-ish, inclusive in git). "
        "Defaults to now when only --since is given.",
    )
    p.add_argument(
        "--tz",
        help="timezone for the selectors: '+0800', '+08:00', 'Z', or an "
        "IANA name like 'Asia/Shanghai'. Defaults to system local.",
    )
    p.add_argument(
        "--author",
        help="regex matched against author name/email (the 'submitter'). "
        "Use --by-committer to match committer instead.",
    )
    p.add_argument(
        "--by-committer",
        action="store_true",
        help="show committer (not author) as the 'submitter' column. In "
        "Gerrit flows the author is usually the developer; the committer "
        "is often the merge bot.",
    )
    p.add_argument("--max-count", type=int, help="per-repo commit cap")
    p.add_argument(
        "--reverse", action="store_true", help="oldest-first within each repo"
    )
    p.add_argument(
        "-o",
        "--output",
        help="Markdown report path. Defaults to "
        "gerrit-change-list-report-<timestamp>.md. Use with --no-markdown to "
        "suppress the file entirely.",
    )
    p.add_argument(
        "--no-markdown",
        action="store_true",
        help="do not write a Markdown report file",
    )
    p.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"{PKG} {_version()}",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    try:
        since, until = build_range(
            day=args.day,
            hour=args.hour,
            since=args.since,
            until=args.until,
            tz_arg=args.tz,
        )
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    repos = find_repos(args.path)
    if not repos:
        print(f"no git repos found under {args.path}", file=sys.stderr)
        return 1

    grouped: list[tuple[str, list]] = []
    total = 0
    for repo in repos:
        base = derive_base(get_remote_url(repo))
        commits, err = query_repo(
            repo,
            since,
            until,
            author=args.author,
            max_count=args.max_count,
            reverse=args.reverse,
            base_url=base,
        )
        if err:
            print(f"warn: {repo}: {err}", file=sys.stderr)
        if commits:
            grouped.append((repo, commits))
            total += len(commits)

    print_terminal(
        grouped,
        by_committer=args.by_committer,
        since=since,
        until=until,
    )

    if not args.no_markdown:
        out_path = args.output or (
            f"gerrit-change-list-report-"
            f"{datetime.now().strftime('%Y%m%d-%H%M%S')}.md"
        )
        md = render_markdown(
            grouped,
            by_committer=args.by_committer,
            since=since,
            until=until,
            root=args.path,
        )
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"report: {out_path}", file=sys.stderr)

    return 0 if total > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
