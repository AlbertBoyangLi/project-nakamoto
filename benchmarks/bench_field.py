#!/usr/bin/env python3
"""Measure raw group-operation throughput of the pure-Python core.

This is the number the feasibility model needs to be honest: how many
elliptic-curve group operations per second this reference implementation
actually sustains on secp256k1-sized fields. The pure-Python figure is
deliberately slow; it sets the baseline that the planned compiled engine
(`nakamoto-core`) will be measured against.

Outputs ``benchmarks/results/field_throughput.json``.

Usage:
    python benchmarks/bench_field.py [seconds_per_test]
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nakamoto.ec import load  # noqa: E402

RESULTS = ROOT / "benchmarks" / "results"


def time_op(fn, budget: float) -> tuple[int, float]:
    """Run ``fn`` repeatedly for ~budget seconds; return (count, ops_per_sec)."""
    count = 0
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < budget:
        for _ in range(200):
            fn()
        count += 200
    elapsed = time.perf_counter() - t0
    return count, count / elapsed


def main() -> int:
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 1.5
    c = load("secp256k1")
    curve = c.curve
    G = curve.G
    P2 = curve.double(G)
    big = curve.n - 1

    results = {}
    _, add_rate = time_op(lambda: curve.add(G, P2), budget)
    _, dbl_rate = time_op(lambda: curve.double(G), budget)
    _, mul_rate = time_op(lambda: curve.multiply(big, G), budget)
    results["secp256k1"] = {
        "point_add_per_sec": add_rate,
        "point_double_per_sec": dbl_rate,
        "scalar_mult_per_sec": mul_rate,
        "group_op_per_sec": (add_rate + dbl_rate) / 2,
    }

    print("secp256k1 (256-bit field), pure Python:")
    print(f"  point add      : {add_rate:>12,.0f} ops/s")
    print(f"  point double   : {dbl_rate:>12,.0f} ops/s")
    print(f"  scalar mult    : {mul_rate:>12,.0f} ops/s  (256 doublings each)")
    print(f"  ~group op rate : {results['secp256k1']['group_op_per_sec']:>12,.0f} ops/s")

    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "field_throughput.json").write_text(json.dumps(results, indent=2) + "\n")
    print(f"\nWrote {RESULTS / 'field_throughput.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
