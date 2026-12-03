"""Multiprocess distinguished-points runner with checkpointing.

The single-process engine in ``distinguished_points.py`` is the correctness
reference. This module is the first step toward the real distributed design
(`nakamoto-dp`): it spreads the walks across OS processes with Python's
``multiprocessing`` and funnels distinguished points into one parent-side
store that detects the collision. It also checkpoints the store to disk so a
long run can resume.

The walk's step table (the precomputed ``R_s = c_s·P + d_s·Q`` points) is built
once in the parent and shared with every worker, so a distinguished-point
collision *between different workers* is meaningful - exactly the property that
makes the method parallel. This mirrors, at OS-process scale, what the planned
`nakamoto-dp` server does across machines.
"""

from __future__ import annotations

import json
import multiprocessing as mp
import random
from pathlib import Path
from typing import Optional

from ..ec.curve import Curve, Point
from ..ec.field import inverse_mod


def _walk_batch(args):
    """Worker: run walks for a step budget, return distinguished points found.

    ``args`` is a tuple of plain data so it pickles cleanly across processes.
    """
    (p, a, b, n, Gx, Gy, Qx, Qy, step_tab, theta_mask, branches,
     start_seed, step_budget, max_walk) = args
    curve = Curve(p=p, a=a, b=b, gx=Gx, gy=Gy, n=n, name="w")
    Q = Point(Qx, Qy)

    # Rebuild step points.
    steps = [(c, d, Point(rx, ry)) for (c, d, rx, ry) in step_tab]

    def is_dp(pt):
        return (not pt.is_infinity) and (pt.x & theta_mask) == 0

    def step(pt, ca, cb):
        s = 0 if pt.is_infinity else pt.x % branches
        c, d, R = steps[s]
        return curve.add(pt, R), (ca + c) % n, (cb + d) % n

    rng = random.Random(start_seed)
    found = []
    done = 0
    while done < step_budget:
        a0, b0 = rng.randrange(n), rng.randrange(n)
        X = curve.add(curve.multiply(a0, curve.G), curve.multiply(b0, Q))
        walk_len = 0
        while walk_len < max_walk and done < step_budget:
            if is_dp(X):
                found.append((X.x, X.y, a0, b0))
                break
            X, a0, b0 = step(X, a0, b0)
            walk_len += 1
            done += 1
    return found


class ParallelDPSolver:
    def __init__(
        self,
        curve: Curve,
        Q: Point,
        theta_bits: int = 12,
        branches: int = 64,
        processes: Optional[int] = None,
        max_walk: int = 1 << 16,
        checkpoint: Optional[str] = None,
        seed: int = 0xD15,
    ) -> None:
        self.curve = curve
        self.Q = Q
        self.n = curve.n
        self.theta_mask = (1 << theta_bits) - 1
        self.branches = branches
        self.processes = processes or mp.cpu_count()
        self.max_walk = max_walk
        self.checkpoint = Path(checkpoint) if checkpoint else None
        self.rng = random.Random(seed)
        self.store: dict[tuple, tuple] = {}
        self._build_steps()
        if self.checkpoint and self.checkpoint.exists():
            self._load()

    def _build_steps(self):
        self.step_tab = []
        for _ in range(self.branches):
            c = self.rng.randrange(1, self.n)
            d = self.rng.randrange(1, self.n)
            R = self.curve.add(
                self.curve.multiply(c, self.curve.G), self.curve.multiply(d, self.Q)
            )
            self.step_tab.append((c, d, R.x or 0, R.y or 0))

    def _load(self):
        data = json.loads(self.checkpoint.read_text())
        for x, y, a, b in data:
            self.store[(x, y)] = (a, b)

    def _save(self):
        if self.checkpoint:
            self.checkpoint.write_text(
                json.dumps([[x, y, a, b] for (x, y), (a, b) in self.store.items()])
            )

    def _ingest(self, dps) -> Optional[int]:
        for x, y, a, b in dps:
            key = (x, y)
            prev = self.store.get(key)
            if prev is None:
                self.store[key] = (a, b)
                continue
            pa, pb = prev
            db = (pb - b) % self.n
            if db == 0:
                continue
            d = ((a - pa) % self.n * inverse_mod(db, self.n)) % self.n
            R = self.curve.multiply(d, self.curve.G)
            if (R.x, R.y) == (self.Q.x, self.Q.y):
                return d
        return None

    def solve(self, rounds: int = 1000, steps_per_round: int = 20000) -> Optional[int]:
        cur = self.curve
        base = (
            cur.p, cur.a, cur.b, cur.n, cur.G.x, cur.G.y, self.Q.x, self.Q.y,
            self.step_tab, self.theta_mask, self.branches,
        )
        with mp.Pool(self.processes) as pool:
            for r in range(rounds):
                per = max(1, steps_per_round // self.processes)
                jobs = [
                    base + (self.rng.randrange(1 << 30), per, self.max_walk)
                    for _ in range(self.processes)
                ]
                for dps in pool.imap_unordered(_walk_batch, jobs):
                    d = self._ingest(dps)
                    if d is not None:
                        self._save()
                        return d
                if self.checkpoint and r % 10 == 0:
                    self._save()
        self._save()
        return None


def solve_parallel(
    curve: Curve, Q: Point, theta_bits: int = 12, processes: Optional[int] = None,
    checkpoint: Optional[str] = None,
) -> Optional[int]:
    return ParallelDPSolver(
        curve, Q, theta_bits=theta_bits, processes=processes, checkpoint=checkpoint
    ).solve()
