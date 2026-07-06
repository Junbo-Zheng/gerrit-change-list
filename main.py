#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Junbo Zheng
"""Zero-install shim: run gerrit-change-list from source without pip install.

./main.py --day 2026-07-05
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from gerrit_change_list.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
