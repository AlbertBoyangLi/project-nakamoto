#!/usr/bin/env python3
"""Measure how collision-search cost scales with group size.

Two measurements per practice curve:

1. **Pollard's rho step law.** An instrumented single-walk rho counts group
   operations until the collision, over many random targets. Theory predicts
   the expected count is ~sqrt(pi*n/2) ≈ 1.2533·sqrt(n); we report the median
   ratio to sqrt(n), which should sit near that constant.
2. **Distinguished-points engine.** The parallel vOW solver is run once per
   curve to confirm it recovers the same log and to record how many logical
   workers and stored points it used -- the quantities that matter for a
   distributed deployment.

Outputs ``benchmarks/results/rho_scaling.json`` and prints a table. The step
law here is what calibrates ``nakamoto.analysis.feasibility``.

Usage:
    python benchmarks/bench_rho_scaling.py [trials]
"""

from __future__ import annotations

import json
import math
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nakamoto.attacks.distinguished_points import DistinguishedPointSolver  # noqa: E402
from nakamoto.ec.curve import Curve, Point  # noqa: E402
from nakamoto.ec.field import inverse_mod  # noqa: E402
from nakamoto.ec import load  # noqa: E402
from nakamoto.ec.params import available  # noqa: E402

RESULTS = ROOT / "benchmarks" / "results"


def rho_steps(curve: Curve, P: Point, Q: Point, n: int, rng: random.Random) -> tuple[int, int]:
    """Instrumented r-adding Pollard rho. Returns (recovered_d, steps)."""
    branches = 32
    steps_tab = []
    for _ in range(branches):
        c = rng.randrange(1, n)
        d = rng.randrange(1, n)
        R = curve.add(curve.multiply(c, P), curve.multiply(d, Q))
        steps_tab.append((c, d, R))

    def walk(pt, a, b):
        s = 0 if pt.is_infinity else pt.x % branches
        c, d, R = steps_tab[s]
        return curve.add(pt, R), (a + c) % n, (b + d) % n

    a0, b0 = rng.randrange(n), rng.randrange(n)
    X = curve.add(curve.multiply(a0, P), curve.multiply(b0, Q))
    aT, bT, XT = a0, b0, X
    aH, bH, XH = a0, b0, X
    steps = 0
    while True:
        XT, aT, bT = walk(XT, aT, bT)
        XH, aH, bH = walk(XH, aH, bH)
        XH, aH, bH = walk(XH, aH, bH)
        steps += 3
        if (XT.x, XT.y) == (XH.x, XH.y):
            db = (bH - bT) % n
            if db == 0:
                # restart with new randomness (rare)
                return rho_steps(curve, P, Q, n, rng)
            d = ((aT - aH) % n * inverse_mod(db, n)) % n
            return d, steps


def bench_curve(name: str, trials: int) -> dict:
    c = load(name)
    curve = c.curve
    n = curve.n
    order_bits = n.bit_length()
    rng = random.Random(0xBEEF + order_bits)

    step_counts = []
    for _ in range(trials):
        secret = rng.randrange(2, n)
        Q = curve.multiply(secret, curve.G)
        d, steps = rho_steps(curve, curve.G, Q, n, rng)
        assert d == secret, f"{name}: rho wrong {d} != {secret}"
        step_counts.append(steps)

    # Distinguished-points engine: one run, report parallel-deployment metrics.
    theta_bits = max(1, order_bits // 3)
    secret = rng.randrange(2, n)
    Qdp = curve.multiply(secret, curve.G)
    dp = DistinguishedPointSolver(
        curve, curve.G, Qdp, theta_bits=theta_bits, max_walk=20 << theta_bits,
        seed=rng.randrange(1 << 30),
    )
    ddp = dp.solve()
    assert ddp == secret

    sqrt_n = math.sqrt(n)
    median_steps = statistics.median(step_counts)
    return {
        "name": name,
        "order_bits": order_bits,
        "n": n,
        "sqrt_n": sqrt_n,
        "rho_median_steps": median_steps,
        "rho_mean_steps": statistics.mean(step_counts),
        "rho_steps_over_sqrt_n": median_steps / sqrt_n,
        "dp_workers": dp.stats.workers_spawned,
        "dp_stored_points": dp.stats.stored_points,
        "dp_theta_bits": theta_bits,
        "trials": trials,
    }


def main() -> int:
    trials = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    RESULTS.mkdir(parents=True, exist_ok=True)
    names = [n for n in available(include_practice=True) if n.startswith("practice-")]
    names.sort(key=lambda s: int(s.split("-")[1]))

    rows = []
    t0 = time.time()
    print(f"{'curve':14s} {'order':>7s} {'rho med steps':>13s} {'steps/√n':>9s} "
          f"{'DP workers':>10s} {'DP stored':>9s}")
    print("-" * 70)
    for name in names:
        r = bench_curve(name, trials)
        rows.append(r)
        print(
            f"{r['name']:14s} 2^{r['order_bits']:<5d} {r['rho_median_steps']:>13.0f} "
            f"{r['rho_steps_over_sqrt_n']:>9.3f} {r['dp_workers']:>10d} {r['dp_stored_points']:>9d}"
        )
    const = statistics.median(r["rho_steps_over_sqrt_n"] for r in rows)
    print("-" * 70)
    print(f"median rho steps/√n: {const:.3f}  (theory sqrt(pi/2) ≈ 1.253)")
    print(f"total benchmark time: {time.time()-t0:.1f}s")

    out = {
        "rows": rows,
        "median_constant": const,
        "theory_constant": math.sqrt(math.pi / 2),
    }
    (RESULTS / "rho_scaling.json").write_text(json.dumps(out, indent=2) + "\n")
    print(f"Wrote {RESULTS / 'rho_scaling.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
