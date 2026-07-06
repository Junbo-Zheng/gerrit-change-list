# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Junbo Zheng
"""Derive a Gerrit patch URL from a repo's remote URL + a commit's Change-Id.

The remote URL gives us the Gerrit host; the commit message's `Change-Id`
gives us a searchable token. We build `https://<host>/q/<Change-Id>`, which
is Gerrit's search-redirect URL — clickable, no network/auth needed at query
time. When a commit has no Change-Id we fall back to the commit hash, which
Gerrit can also search on.
"""

from __future__ import annotations

import re
import subprocess
from urllib.parse import urlparse

# scp-like syntax: [user@]host:path  (no scheme)
_SCP_RE = re.compile(r"^(?:[^@/\s]+@)?([^:/\s]+):")


def derive_base(remote_url: str) -> str | None:
    """Return `https://<host>[:port]` for a Gerrit remote URL, or None."""
    s = (remote_url or "").strip()
    if not s:
        return None
    if s.startswith(("ssh://", "http://", "https://")):
        parsed = urlparse(s)
        host = parsed.hostname
        if not host:
            return None
        netloc = host
        port = parsed.port
        # The ssh port (e.g. Gerrit's 29418) is for `git push`, not web
        # browsing — the Gerrit web UI runs on https (443). So for ssh
        # remotes we drop the port entirely. Only an https/http remote with
        # a non-default port could be a web UI on a custom port, so keep it.
        if parsed.scheme in ("https", "http"):
            default = 443 if parsed.scheme == "https" else 80
            if port and port != default:
                netloc = f"{host}:{port}"
        scheme = "https" if parsed.scheme in ("ssh", "https") else "http"
        return f"{scheme}://{netloc}"
    m = _SCP_RE.match(s)
    if m:
        return f"https://{m.group(1)}"
    return None


def get_remote_url(repo: str) -> str:
    """Return the origin (or first listed) remote URL for `repo`, or ''."""
    try:
        r = subprocess.run(
            ["git", "-C", repo, "remote"],
            capture_output=True,
            text=True,
            check=False,
        )
    except (FileNotFoundError, OSError):
        return ""
    remotes = r.stdout.split()
    if not remotes:
        return ""
    name = "origin" if "origin" in remotes else remotes[0]
    r2 = subprocess.run(
        ["git", "-C", repo, "remote", "get-url", name],
        capture_output=True,
        text=True,
        check=False,
    )
    return r2.stdout.strip()


def patch_url(base: str | None, change_id: str, commit_hash: str) -> str:
    """Build a Gerrit search URL for the change, falling back to the hash."""
    if not base:
        return ""
    token = change_id or commit_hash
    if not token:
        return ""
    return f"{base}/q/{token}"
