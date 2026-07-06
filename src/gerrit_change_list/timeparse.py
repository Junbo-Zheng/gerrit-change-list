# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Junbo Zheng
"""Parse user-supplied time selectors into git `--since`/`--until` strings.

All ranges are interpreted in the local timezone unless `--tz` overrides it.
git's `--since`/`--until` filter on the committer date (merge time), which is
exactly what we want — not the author date (commit time).
"""

from __future__ import annotations

import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HOUR_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})[ T](\d{2})$")
OFFSET_RE = re.compile(r"[+-]\d{2}:?\d{2}$")


def local_offset_str() -> str:
    """Return the system local offset as a git-style `+HHMM` string."""
    is_dst = time.localtime().tm_isdst > 0
    off = -time.altzone if is_dst else -time.timezone
    sign = "+" if off >= 0 else "-"
    off = abs(off)
    return f"{sign}{off // 3600:02d}{(off % 3600) // 60:02d}"


def parse_tz(tz_arg: str | None) -> str:
    """Resolve a `--tz` argument (or None) to a `+HHMM` string.

    Accepts `+HHMM` / `+HH:MM` / `Z`, or an IANA zone name like
    `Asia/Shanghai`. Falls back to the system offset on any parse failure.
    """
    if not tz_arg:
        return local_offset_str()
    arg = tz_arg.strip()
    if arg.upper() == "Z":
        return "+0000"
    if arg.startswith(("+", "-")):
        m = re.match(r"^([+-])(\d{1,2}):?(\d{2})?$", arg)
        if m:
            sign, hour, minute = m.groups()
            if minute is None:
                minute = "00"
            return f"{sign}{int(hour):02d}{minute}"
        return local_offset_str()
    try:
        off = ZoneInfo(arg).utcoffset(datetime.now())
        total = int(off.total_seconds())
        sign = "+" if total >= 0 else "-"
        total = abs(total)
        return f"{sign}{total // 3600:02d}{(total % 3600) // 60:02d}"
    except Exception:
        return local_offset_str()


def _ensure_tz(s: str, tz: str) -> str:
    """Append the offset to a bare time string unless it already carries one."""
    s = s.strip()
    if OFFSET_RE.search(s) or s.endswith("Z"):
        return s
    if DAY_RE.match(s):
        return f"{s} 00:00 {tz}"
    return f"{s} {tz}"


def build_range(
    *,
    day: str | None,
    hour: str | None,
    since: str | None,
    until: str | None,
    tz_arg: str | None,
) -> tuple[str | None, str | None]:
    """Turn one of --day / --hour / --since(+--until) into `(since, until)`.

    Raises ValueError on malformed input or on no time selector being given.
    `until` is None when only `--since` is provided (means: since → now).
    """
    tz = parse_tz(tz_arg)
    selectors = sum(bool(x) for x in (day, hour, since))
    if selectors == 0:
        raise ValueError("no time selector given; pass one of --day / --hour / --since")
    if selectors > 1:
        raise ValueError("--day / --hour / --since are mutually exclusive; pick one")

    if day:
        if not DAY_RE.match(day):
            raise ValueError(f"--day expects YYYY-MM-DD, got: {day!r}")
        start = datetime.strptime(day, "%Y-%m-%d")
        end = start + timedelta(days=1)
        return (
            f"{start.strftime('%Y-%m-%d')} 00:00 {tz}",
            f"{end.strftime('%Y-%m-%d')} 00:00 {tz}",
        )

    if hour:
        m = HOUR_RE.match(hour)
        if not m:
            raise ValueError(f"--hour expects 'YYYY-MM-DD HH', got: {hour!r}")
        y, mo, d, h = (int(x) for x in m.groups())
        start = datetime(y, mo, d, h)
        end = start + timedelta(hours=1)
        return (
            f"{start.strftime('%Y-%m-%d %H:%M')} {tz}",
            f"{end.strftime('%Y-%m-%d %H:%M')} {tz}",
        )

    # --since (until optional)
    since_str = _ensure_tz(since, tz)
    until_str = _ensure_tz(until, tz) if until else None
    return since_str, until_str
