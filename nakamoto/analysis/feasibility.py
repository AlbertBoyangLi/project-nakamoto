"""Back-of-the-envelope feasibility estimates for an ECDLP attack.

These functions turn "128-bit security" into numbers a reader can feel:
expected group operations for Pollard's rho, and the wall-clock time that
implies at a given per-core operation rate and core count. The aim is to be
honest and legible, not to hide the mountain behind optimism.

All estimates use the standard heuristic for rho on a group of prime order
``n``:

    expected steps ~= sqrt(pi * n / 4) ~= 0.886 * sqrt(n)

with a linear speed-up assumed for the parallel distinguished-points method
(which is close to reality for the embarrassingly parallel search).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

SECONDS_PER_YEAR = 365.25 * 24 * 3600


@dataclass
class Estimate:
    bits: int
    expected_steps: float
    cores: int
    ops_per_core_per_sec: float
    seconds: float

    @property
    def years(self) -> float:
        return self.seconds / SECONDS_PER_YEAR

    def human_time(self) -> str:
        y = self.years
        if y < 1e-6:
            return f"{self.seconds:.3g} s"
        if y < 1:
            return f"{y * 365.25:.3g} days"
        if y < 1e3:
            return f"{y:.3g} years"
        return f"{y:.3e} years"


def expected_rho_steps(order: int) -> float:
    """Expected number of Pollard-rho group operations for a prime order."""
    # 0.886 * sqrt(n); compute in log space to avoid overflow for 2^512.
    return math.exp(0.5 * math.log(order) + math.log(0.8862269))


def estimate(
    order: int,
    cores: int = 1,
    ops_per_core_per_sec: float = 1e7,
) -> Estimate:
    """Estimate wall-clock time to solve ECDLP of the given group order.

    Defaults assume a modest 10 million elliptic-curve group operations per
    second per core (a reasonable figure for an optimised field
    implementation; our pure-Python code is ~1000x slower, which is itself a
    documented milestone). ``cores`` scales linearly.
    """
    steps = expected_rho_steps(order)
    total_rate = cores * ops_per_core_per_sec
    seconds = steps / total_rate
    return Estimate(
        bits=order.bit_length(),
        expected_steps=steps,
        cores=cores,
        ops_per_core_per_sec=ops_per_core_per_sec,
        seconds=seconds,
    )


def report(order: int, label: str = "") -> str:
    """Return a short multi-line human report for several hardware scenarios."""
    scenarios = [
        ("one of our CPU cores (pure Python, measured ~2.7e4 op/s)", 1, 2.7e4),
        ("one optimised CPU core (~1e7 op/s)", 1, 1e7),
        ("a 128-core server (~1e7 op/s/core)", 128, 1e7),
        ("a hypothetical 1,000,000-GPU swarm (~1e9 op/s each)", 1_000_000, 1e9),
    ]
    lines = []
    header = f"ECDLP feasibility for {label or 'order'} (~{order.bit_length()}-bit)"
    lines.append(header)
    lines.append("=" * len(header))
    steps = expected_rho_steps(order)
    lines.append(f"expected Pollard-rho steps: ~2^{math.log2(steps):.1f}")
    lines.append("")
    for name, cores, rate in scenarios:
        est = estimate(order, cores=cores, ops_per_core_per_sec=rate)
        lines.append(f"  {name}: {est.human_time()}")
    return "\n".join(lines)
