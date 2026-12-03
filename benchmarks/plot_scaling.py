#!/usr/bin/env python3
"""Plot the measured rho step law from bench_rho_scaling.py.

Reads ``benchmarks/results/rho_scaling.json`` and writes a log-log chart of
median group operations vs. sqrt(n) to ``docs/img/rho_scaling.png``, with the
ideal sqrt(n) reference line. Run the benchmark first.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmarks" / "results" / "rho_scaling.json"
OUT = ROOT / "docs" / "img" / "rho_scaling.png"


def main() -> int:
    if not DATA.exists():
        print("run bench_rho_scaling.py first", file=sys.stderr)
        return 1
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = json.loads(DATA.read_text())
    rows = sorted(data["rows"], key=lambda r: r["order_bits"])
    sqrt_n = [r["sqrt_n"] for r in rows]
    steps = [r["rho_median_steps"] for r in rows]
    const = data["median_constant"]

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.loglog(sqrt_n, steps, "o-", color="#2563eb", label="measured median steps", zorder=3)
    ref = [const * s for s in sqrt_n]
    ax.loglog(sqrt_n, ref, "--", color="#64748b", label=f"{const:.2f}·√n (fit)")
    for r in rows:
        ax.annotate(f"2^{r['order_bits']}", (r["sqrt_n"], r["rho_median_steps"]),
                    textcoords="offset points", xytext=(6, -10), fontsize=8, color="#334155")
    ax.set_xlabel("√n  (square root of group order)")
    ax.set_ylabel("median group operations to collision")
    ax.set_title("Pollard's rho: measured cost scales as √n")
    ax.grid(True, which="both", ls=":", alpha=0.4)
    ax.legend()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(OUT, dpi=130)
    print(f"Wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
