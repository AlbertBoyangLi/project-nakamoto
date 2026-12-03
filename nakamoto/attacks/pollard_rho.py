"""Pollard's rho for the elliptic-curve discrete logarithm.

Pollard's rho finds ``d`` with ``Q = d*P`` in ``O(sqrt(n))`` expected group
operations but only *constant* memory, which makes it the method of record
for serious ECDLP attempts (the Certicom challenges, the ongoing work on
Bitcoin "puzzle" keys, etc.). It is still fully exponential: sqrt of a
128-bit order is 2^64 steps, and sqrt of a 256-bit order is 2^128 -- hence
the challenge remains out of reach -- but unlike BSGS it will not run out of
memory, so it is the honest baseline to benchmark and to parallelise.

This module implements the classic single-thread version with an r-adding
walk and Floyd cycle finding. A production attack would use the parallel
distinguished-points method of van Oorschot-Wiener across many machines; we
keep the single-thread core here and treat distribution as a later milestone
(see docs/approach.md).
"""

from __future__ import annotations

from typing import Callable, Optional

from ..ec.curve import Curve, Point
from ..ec.field import inverse_mod


def _make_partition(curve: Curve, P: Point, Q: Point, branches: int = 32, seed: int = 0xC0FFEE):
    """Build an r-adding walk step function f and coefficient updates.

    The walk space is partitioned into ``branches`` classes by a hash of the
    current point. Each class adds a fixed precomputed point ``a_s*P + b_s*Q``
    so we can track the current point as ``X = a*P + b*Q`` at all times.

    ``seed`` makes the precomputed steps reproducible but lets a restart draw
    a genuinely different walk (important on very small groups, where a single
    partition can fail to yield a useful collision).
    """
    import random

    rng = random.Random(seed)
    steps = []
    for _ in range(branches):
        a_s = rng.randrange(curve.n)
        b_s = rng.randrange(curve.n)
        R = curve.add(curve.multiply(a_s, P), curve.multiply(b_s, Q))
        steps.append((a_s, b_s, R))

    def partition(point: Point) -> int:
        if point.is_infinity:
            return 0
        return point.x % branches

    def step(point: Point, a: int, b: int):
        s = partition(point)
        a_s, b_s, R = steps[s]
        return curve.add(point, R), (a + a_s) % curve.n, (b + b_s) % curve.n

    return step


def pollard_rho(
    curve: Curve,
    P: Point,
    Q: Point,
    order: Optional[int] = None,
    max_iterations: Optional[int] = None,
    restart_limit: int = 16,
) -> Optional[int]:
    """Return ``d`` with ``Q == d*P`` using Pollard's rho, or ``None``.

    The function may restart with fresh random coefficients if it hits a
    useless collision (``b_tortoise == b_hare mod order``); ``restart_limit``
    bounds how many times. ``max_iterations`` bounds total work per attempt
    so callers can run it as a time-boxed experiment on large curves.
    """
    import random

    n = order if order is not None else curve.n
    if max_iterations is None:
        # A generous multiple of the sqrt(n) heuristic, capped for safety.
        from math import isqrt

        max_iterations = 100 * (isqrt(n) + 1)

    for attempt in range(restart_limit):
        # A fresh partition AND fresh start each restart, so a toy group that
        # unluckily produced only degenerate collisions gets a real retry.
        step = _make_partition(curve, P, Q, branches=32, seed=0xC0FFEE + attempt)
        rng = random.Random(attempt + 1)

        a0, b0 = rng.randrange(n), rng.randrange(n)
        X = curve.add(curve.multiply(a0, P), curve.multiply(b0, Q))
        aT, bT = a0, b0  # tortoise coefficients
        aH, bH, XH = a0, b0, X  # hare

        for _ in range(max_iterations):
            # Tortoise moves one step.
            X, aT, bT = step(X, aT, bT)
            # Hare moves two steps.
            XH, aH, bH = step(XH, aH, bH)
            XH, aH, bH = step(XH, aH, bH)

            if (X.x, X.y) == (XH.x, XH.y):
                # Collision: aT*P + bT*Q == aH*P + bH*Q
                #  => (aT - aH) == (bH - bT) * d   (mod n)
                db = (bH - bT) % n
                if db == 0:
                    break  # degenerate; restart with new randomness
                da = (aT - aH) % n
                d = (da * inverse_mod(db, n)) % n
                # Verify before trusting it.
                if (curve.multiply(d, P).x, curve.multiply(d, P).y) == (Q.x, Q.y):
                    return d
                break
    return None
