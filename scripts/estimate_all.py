#!/usr/bin/env python3
"""Print feasibility estimates for every bundled challenge curve."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nakamoto.analysis import feasibility  # noqa: E402
from nakamoto.ec import available, load  # noqa: E402


def main() -> int:
    for name in available():
        c = load(name)
        print(feasibility.report(c.curve.n, label=c.name))
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
