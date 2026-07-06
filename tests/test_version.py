# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Junbo Zheng
"""Version sanity checks."""

from __future__ import annotations

import gerrit_change_list


def test_version_string():
    assert gerrit_change_list.__version__ == "0.0.1"
