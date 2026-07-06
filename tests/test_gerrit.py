# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Junbo Zheng
"""Tests for Gerrit remote-URL / patch-URL derivation."""

from __future__ import annotations

from gerrit_change_list.gerrit import derive_base, patch_url


def test_derive_base_ssh_scheme_drops_port():
    # Gerrit's ssh port 29418 is for git push, not web browsing — the web UI
    # is on https 443, so the port must be dropped from the browse URL.
    url = "ssh://gerrit-user@gerrit.example.com:29418/group/project"
    assert derive_base(url) == "https://gerrit.example.com"


def test_derive_base_ssh_no_port():
    url = "ssh://gerrit-user@gerrit.example.com/group/project"
    assert derive_base(url) == "https://gerrit.example.com"


def test_derive_base_https_custom_port_kept():
    url = "https://gerrit.example.com:8443/r/group/project"
    assert derive_base(url) == "https://gerrit.example.com:8443"


def test_derive_base_https_scheme():
    url = "https://gerrit.example.com/r/group/project"
    assert derive_base(url) == "https://gerrit.example.com"


def test_derive_base_scp_like():
    url = "gerrit-user@gerrit.example.com:group/project"
    assert derive_base(url) == "https://gerrit.example.com"


def test_derive_base_empty_returns_none():
    assert derive_base("") is None
    assert derive_base(None) is None  # type: ignore[arg-type]


def test_patch_url_with_change_id():
    assert (
        patch_url("https://gerrit.example.com", "I" + "a" * 40, "deadbeef")
        == "https://gerrit.example.com/q/I" + "a" * 40
    )


def test_patch_url_falls_back_to_hash():
    assert (
        patch_url("https://gerrit.example.com", "", "deadbeef")
        == "https://gerrit.example.com/q/deadbeef"
    )


def test_patch_url_no_base_returns_empty():
    assert patch_url(None, "I" + "a" * 40, "deadbeef") == ""
