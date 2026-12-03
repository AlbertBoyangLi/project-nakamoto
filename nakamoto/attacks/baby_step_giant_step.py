"""Baby-step giant-step (BSGS) for the elliptic-curve discrete log.

Given a base point ``P`` of known order ``n`` and a target ``Q = d*P``, BSGS
recovers ``d`` in ``O(sqrt(n))`` group operations and ``O(sqrt(n))`` memory
by meeting in the middle:

    write d = i*m + j  with m = ceil(sqrt(n)), 0 <= i, j < m
    then  Q - j*P = i*m*P
    tabulate the right-hand side over all i, look up the left over all j.

The square-root memory cost is what makes BSGS useless against the real
challenge curves (sqrt(2^256) = 2^128 table entries), but it is the clearest
possible illustration of *why* the problem is hard, and it is exact and fast
on the small practice curves used in the tests.
"""

from __future__ import annotations

from math import isqrt
from typing import Optional

from ..ec.curve import Curve, Point


def baby_step_giant_step(
    curve: Curve,
    P: Point,
    Q: Point,
    order: Optional[int] = None,
    max_table: int = 1 << 24,
) -> Optional[int]:
    """Return ``d`` with ``Q == d*P``, or ``None`` if no ``d < order`` works.

    Parameters
    ----------
    curve:
        The curve the points live on.
    P, Q:
        Base point and target.
    order:
        Order of ``P``. Defaults to the curve's group order ``n``.
    max_table:
        Safety valve. BSGS needs ~sqrt(order) table slots; if that exceeds
        ``max_table`` we refuse rather than exhaust memory. This is what
        trips (deliberately) on the challenge curves.
    """
    n = order if order is not None else curve.n
    m = isqrt(n - 1) + 1  # ceil(sqrt(n))
    if m > max_table:
        raise MemoryError(
            f"BSGS needs ~{m} table entries (> max_table={max_table}); "
            "the search space is too large for this method"
        )

    # Baby steps: table[j*P] = j for 0 <= j < m.
    table: dict[tuple, int] = {}
    current = Point(None, None)  # 0*P = identity
    for j in range(m):
        key = (current.x, current.y)
        table.setdefault(key, j)
        current = curve.add(current, P)

    # Giant stride is m*P; we subtract it repeatedly from Q.
    mP = curve.multiply(m, P)
    neg_mP = curve.negate(mP)

    gamma = Q
    for i in range(m):
        key = (gamma.x, gamma.y)
        j = table.get(key)
        if j is not None:
            return (i * m + j) % n
        gamma = curve.add(gamma, neg_mP)
    return None
