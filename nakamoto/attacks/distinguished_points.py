"""Parallel collision search via distinguished points (van Oorschot-Wiener).

This is the method of record for large-scale ECDLP. Plain Pollard's rho has
constant memory but does not parallelise well: running it on `M` machines
gives only a sqrt(M) speed-up. The van Oorschot-Wiener (vOW) *distinguished
points* variant fixes that, giving a near-linear speed-up across arbitrarily
many independent workers with negligible communication.

The idea
--------
Every worker performs a deterministic pseudo-random walk `X_{i+1} = f(X_i)`
that depends only on the current point, tracking coefficients so that
`X = a*P + b*Q` at all times. A point is **distinguished** if it satisfies a
cheap, rare predicate (here: its x-coordinate has `theta_bits` low bits zero,
so a fraction `theta = 2^-theta_bits` of points qualify). Workers report only
distinguished points to a central store. Because the walk is deterministic,
two different walks that ever land on the same point will thereafter follow
the same trail and hit the same distinguished point -- a *collision* -- which
is detected centrally and yields the discrete log.

Expected work is still ~sqrt(pi*n/2) group operations total, but it is now
spread across all workers, and each worker needs only O(1) live state. Storage
is ~theta * sqrt(n) distinguished points, traded against re-walk overhead.

What this module is
-------------------
A correct, single-process **simulation** of the distributed engine: it runs
many logical workers in round-robin, uses one in-memory store, and actually
recovers `d`. It is the executable specification that the planned compiled,
multi-machine engine (`nakamoto-core`, see docs/acceleration.md) must match
bit for bit. It solves real curves up to a few tens of bits in seconds and
provides the per-worker step counts the feasibility model consumes.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Optional

from ..ec.curve import Curve, Point
from ..ec.field import inverse_mod


@dataclass
class DPStats:
    """Telemetry from a run, used by benchmarks and the feasibility model."""

    total_steps: int = 0
    distinguished_found: int = 0
    collisions: int = 0
    useless_collisions: int = 0
    restarts: int = 0
    workers_spawned: int = 0
    solution: Optional[int] = None
    stored_points: int = 0

    def as_dict(self) -> dict:
        return {
            "total_steps": self.total_steps,
            "distinguished_found": self.distinguished_found,
            "collisions": self.collisions,
            "useless_collisions": self.useless_collisions,
            "restarts": self.restarts,
            "workers_spawned": self.workers_spawned,
            "stored_points": self.stored_points,
            "solution": self.solution,
        }


@dataclass
class _Trail:
    a: int
    b: int


class DistinguishedPointSolver:
    """A single-process vOW distinguished-point collision search."""

    def __init__(
        self,
        curve: Curve,
        P: Point,
        Q: Point,
        order: Optional[int] = None,
        theta_bits: int = 8,
        branches: int = 64,
        max_walk: int = 1 << 20,
        seed: int = 0x1D0,
    ) -> None:
        self.curve = curve
        self.P = P
        self.Q = Q
        self.n = order if order is not None else curve.n
        self.theta_mask = (1 << theta_bits) - 1
        self.branches = branches
        self.max_walk = max_walk
        self.rng = random.Random(seed)
        self.store: dict[tuple, _Trail] = {}
        self.stats = DPStats()
        self._build_steps()

    # -- walk definition --------------------------------------------------

    def _build_steps(self) -> None:
        """Precompute the r-adding step table R_s = c_s*P + d_s*Q."""
        self.step_ab: list[tuple[int, int]] = []
        self.step_R: list[Point] = []
        for _ in range(self.branches):
            c = self.rng.randrange(1, self.n)
            d = self.rng.randrange(1, self.n)
            R = self.curve.add(self.curve.multiply(c, self.P), self.curve.multiply(d, self.Q))
            self.step_ab.append((c, d))
            self.step_R.append(R)

    def _branch(self, point: Point) -> int:
        return 0 if point.is_infinity else point.x % self.branches

    def _is_distinguished(self, point: Point) -> bool:
        if point.is_infinity:
            return False
        return (point.x & self.theta_mask) == 0

    def _step(self, point: Point, a: int, b: int) -> tuple[Point, int, int]:
        s = self._branch(point)
        c, d = self.step_ab[s]
        R = self.step_R[s]
        return self.curve.add(point, R), (a + c) % self.n, (b + d) % self.n

    # -- a single worker --------------------------------------------------

    def _run_worker(self) -> Optional[int]:
        """Walk from a fresh random start to the next distinguished point.

        Returns a solved discrete log if this worker's distinguished point
        collides usefully with a stored one, else ``None``.
        """
        self.stats.workers_spawned += 1
        a = self.rng.randrange(self.n)
        b = self.rng.randrange(self.n)
        X = self.curve.add(self.curve.multiply(a, self.P), self.curve.multiply(b, self.Q))

        for _ in range(self.max_walk):
            if self._is_distinguished(X):
                self.stats.distinguished_found += 1
                key = (X.x, X.y)
                prev = self.store.get(key)
                if prev is None:
                    self.store[key] = _Trail(a, b)
                    return None
                # Collision at a distinguished point.
                self.stats.collisions += 1
                db = (prev.b - b) % self.n
                if db == 0:
                    self.stats.useless_collisions += 1
                    return None
                da = (a - prev.a) % self.n
                d = (da * inverse_mod(db, self.n)) % self.n
                if self._check(d):
                    return d
                self.stats.useless_collisions += 1
                return None
            X, a, b = self._step(X, a, b)
            self.stats.total_steps += 1

        # Walk exceeded max_walk without hitting a distinguished point.
        self.stats.restarts += 1
        return None

    def _check(self, d: int) -> bool:
        R = self.curve.multiply(d, self.P)
        return (R.x, R.y) == (self.Q.x, self.Q.y)

    # -- driver -----------------------------------------------------------

    def solve(self, max_workers: int = 1_000_000) -> Optional[int]:
        """Run workers until a useful collision solves the log, or give up."""
        for _ in range(max_workers):
            d = self._run_worker()
            if d is not None:
                self.stats.solution = d
                self.stats.stored_points = len(self.store)
                return d
        self.stats.stored_points = len(self.store)
        return None


def solve_with_distinguished_points(
    curve: Curve,
    P: Point,
    Q: Point,
    order: Optional[int] = None,
    theta_bits: int = 8,
    max_workers: int = 1_000_000,
) -> tuple[Optional[int], DPStats]:
    """Convenience wrapper: returns ``(d, stats)``."""
    solver = DistinguishedPointSolver(
        curve, P, Q, order=order, theta_bits=theta_bits
    )
    d = solver.solve(max_workers=max_workers)
    return d, solver.stats
