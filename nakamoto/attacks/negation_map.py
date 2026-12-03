"""Pollard's rho with the negation map -- the ~sqrt(2) speed-up.

On a curve ``y^2 = x^3 + ax + b`` the points ``P`` and ``-P = (x, -y)`` share
an x-coordinate. If the pseudo-random walk is defined on the equivalence
classes ``{P, -P}`` instead of on points, the search space halves and the
expected collision cost drops by ``sqrt(2) ~ 1.41x``. Every public ECDLP
record used this optimisation, so it belongs in the reference engine.

Mechanics
---------
We canonicalise each point to the representative with **even y** (exactly one
of ``y``, ``p-y`` is even for odd ``p`` and ``y != 0``). Since negating the
point negates the coefficients, when we flip ``X -> -X`` we also flip
``(a, b) -> (-a, -b) mod n``, preserving the invariant ``X = aP + bQ``.

The cost is *fruitless cycles*: the negation map can create short 2-cycles
``X -> Y -> X``. We bound each walk and restart with fresh randomness if it
stalls, which keeps the method correct on the small curves used in tests. A
production engine replaces restarts with explicit cycle detection and an
occasional deterministic doubling step (see docs/acceleration.md).
"""

from __future__ import annotations

import random
from typing import Optional

from ..ec.curve import Curve, Point
from ..ec.field import inverse_mod


def canonical(curve: Curve, point: Point) -> tuple[Point, int]:
    """Return (representative, sign) with even-y representative.

    ``sign`` is +1 if the point was already canonical, -1 if it was negated,
    so callers can update coefficients accordingly.
    """
    if point.is_infinity or point.y == 0:
        return point, 1
    if point.y & 1:
        return Point(point.x, curve.p - point.y), -1
    return point, 1


def pollard_rho_negation(
    curve: Curve,
    P: Point,
    Q: Point,
    order: Optional[int] = None,
    restart_limit: int = 32,
    max_walk: Optional[int] = None,
) -> tuple[Optional[int], int]:
    """Solve ``Q = d*P`` with the negation-map walk.

    Returns ``(d, steps)`` where ``steps`` counts group operations, or
    ``(None, steps)`` if unsolved within the restart budget.
    """
    from math import isqrt

    n = order if order is not None else curve.n
    if max_walk is None:
        max_walk = 20 * (isqrt(n) + 1) + 64
    branches = 32
    total_steps = 0

    for attempt in range(restart_limit):
        rng = random.Random(0x9E3 + attempt)
        steps_tab = []
        for _ in range(branches):
            c = rng.randrange(1, n)
            d = rng.randrange(1, n)
            R = curve.add(curve.multiply(c, P), curve.multiply(d, Q))
            steps_tab.append((c, d, R))

        def walk(pt, a, b):
            s = 0 if pt.is_infinity else pt.x % branches
            c, d, R = steps_tab[s]
            nx = curve.add(pt, R)
            na, nb = (a + c) % n, (b + d) % n
            nx, sign = canonical(curve, nx)
            if sign == -1:
                na, nb = (-na) % n, (-nb) % n
            return nx, na, nb

        a0, b0 = rng.randrange(n), rng.randrange(n)
        X0 = curve.add(curve.multiply(a0, P), curve.multiply(b0, Q))
        X0, sgn = canonical(curve, X0)
        if sgn == -1:
            a0, b0 = (-a0) % n, (-b0) % n

        # Brent's cycle detection: compare against a periodically saved point.
        power = lam = 1
        saved = (X0.x, X0.y)
        aT, bT = a0, b0
        X, a, b = X0, a0, b0
        solved = None
        for _ in range(max_walk):
            X, a, b = walk(X, a, b)
            total_steps += 1
            if (X.x, X.y) == saved and (aT, bT) != (a, b):
                db = (bT - b) % n
                if db != 0:
                    d = ((a - aT) % n * inverse_mod(db, n)) % n
                    if (curve.multiply(d, P).x, curve.multiply(d, P).y) == (Q.x, Q.y):
                        solved = d
                break
            if power == lam:
                saved = (X.x, X.y)
                aT, bT = a, b
                power *= 2
                lam = 0
            lam += 1
        if solved is not None:
            return solved, total_steps
    return None, total_steps
