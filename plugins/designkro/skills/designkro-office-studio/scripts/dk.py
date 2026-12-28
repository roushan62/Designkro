#!/usr/bin/env python3
"""Designkro CLI entry point.

    python3 dk.py --help
    python3 dk.py init --out ./project
    python3 dk.py all  --project ./project
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dklib.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
