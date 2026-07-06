# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Junbo Zheng
"""Tests for time parsing / range building."""

from __future__ import annotations

import pytest

from gerrit_change_list.timeparse import build_range, parse_tz


def test_parse_tz_explicit_offset():
    assert parse_tz("+0800") == "+0800"
    assert parse_tz("+08:00") == "+0800"
    assert parse_tz("Z") == "+0000"


def test_parse_tz_named_zone():
    assert parse_tz("Asia/Shanghai") == "+0800"


def test_parse_tz_short_offset():
    assert parse_tz("+8") == "+0800"


def test_build_range_day():
    since, until = build_range(
        day="2026-07-05", hour=None, since=None, until=None, tz_arg="+0800"
    )
    assert since == "2026-07-05 00:00 +0800"
    assert until == "2026-07-06 00:00 +0800"


def test_build_range_hour_crosses_midnight():
    since, until = build_range(
        day=None, hour="2026-07-05 23", since=None, until=None, tz_arg="+0800"
    )
    assert since == "2026-07-05 23:00 +0800"
    assert until == "2026-07-06 00:00 +0800"


def test_build_range_since_until_plain():
    since, until = build_range(
        day=None,
        hour=None,
        since="2026-07-05 14:00",
        until="2026-07-05 15:30",
        tz_arg="+0800",
    )
    assert since == "2026-07-05 14:00 +0800"
    assert until == "2026-07-05 15:30 +0800"


def test_build_range_since_only_until_none():
    since, until = build_range(
        day=None, hour=None, since="2026-07-05", until=None, tz_arg="+0000"
    )
    assert since == "2026-07-05 00:00 +0000"
    assert until is None


def test_build_range_since_carries_offset_is_left_alone():
    since, until = build_range(
        day=None,
        hour=None,
        since="2026-07-05 14:00 +0530",
        until="2026-07-05 16:00 +0530",
        tz_arg="+0800",
    )
    assert since == "2026-07-05 14:00 +0530"
    assert until == "2026-07-05 16:00 +0530"


def test_build_range_no_selector_raises():
    with pytest.raises(ValueError):
        build_range(day=None, hour=None, since=None, until=None, tz_arg="+0800")


def test_build_range_multiple_selectors_raises():
    with pytest.raises(ValueError):
        build_range(
            day="2026-07-05", hour=None, since="2026-07-05", until=None, tz_arg="+0800"
        )


def test_build_range_bad_day_raises():
    with pytest.raises(ValueError):
        build_range(day="2026/07/05", hour=None, since=None, until=None, tz_arg="+0800")


def test_build_range_bad_hour_raises():
    with pytest.raises(ValueError):
        build_range(
            day=None,
            hour="2026-07-05 25",
            since=None,
            until=None,
            tz_arg="+0800",
        )
