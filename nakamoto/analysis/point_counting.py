"""Independent point counting via the Shanks-Mestre (BSGS) method.

Verifying a curve's order from first principles -- rather than trusting the
published ``n`` -- is a real part of auditing a challenge. For a prime field,
``#E = p + 1 - t`` with ``|t| <= 2*sqrt(p)`` (Hasse). This module pins ``t``
down with a baby-step giant-step search on a random point, giving ``#E`` in
``O(p^{1/4})`` group operations -- fast enough to independently confirm orders
up to ~50-bit fields, far beyond the naive ``O(p)`` count.

For the 1024-bit qsecp1024k1 curve this BSGS method is still exponential and
out of reach; the production path there is the Schoof-Elkies-Atkin (SEA)
algorithm in Sage/PARI. What ships here is the exact, runnable counter that
cross-checks every small/practice curve -- and the honest statement that SEA
is the tool for the big one (tracked in the dev-log backlog).
"""

from __future__ import annotations

import random
from math import gcd, isqrt
from typing import Optional

from ..ec.curve import Curve, Point
from ..ec.field import inverse_mod, sqrt_mod


# --- bare point arithmetic mod the prime p (no group-order reduction) --------

def _add(P, Q, a, p):
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % p == 0:
        return None
    if x1 == x2 and y1 == y2:
        s = (3 * x1 * x1 + a) * inverse_mod((2 * y1) % p, p) % p
    else:
        s = (y2 - y1) * inverse_mod((x2 - x1) % p, p) % p
    x3 = (s * s - x1 - x2) % p
    y3 = (s * (x1 - x3) - y1) % p
    return (x3, y3)


def _mul(k, P, a, p):
    if k < 0:
        P = None if P is None else (P[0], (-P[1]) % p)
        k = -k
    R = None
    while k:
        if k & 1:
            R = _add(R, P, a, p)
        P = _add(P, P, a, p)
        k >>= 1
    return R


def _random_point(a, b, p, rng):
    while True:
        x = rng.randrange(p)
        rhs = (x * x * x + a * x + b) % p
        y = sqrt_mod(rhs, p)
        if y is not None:
            return (x, y)


def _t_for_point(P, a, p):
    """Find t with |t|<=2√p and (p+1-t)·P = O, i.e. (p+1)P = tP, via BSGS.

    Returns the set of all such t in the Hasse interval (usually a singleton).
    """
    L = 2 * isqrt(p) + 1
    m = isqrt(2 * L) + 1

    # Baby steps: table[jP] = j for j in [0, m].
    table: dict[tuple, int] = {}
    cur = None
    for j in range(m + 1):
        key = cur if cur is not None else ("inf",)
        table.setdefault(key, j)
        cur = _add(cur, P, a, p)

    R = _mul(p + 1, P, a, p)          # (p+1)P
    mP = _mul(m, P, a, p)             # mP
    neg_mP = None if mP is None else (mP[0], (-mP[1]) % p)

    found = set()
    # t = i*m + j covering [-L, L]; iterate i so i*m spans the interval.
    gamma = R
    i_max = (L // m) + 2
    for i in range(-i_max, i_max + 1):
        g = _add(R, _mul(-i * m, P, a, p), a, p)
        key = g if g is not None else ("inf",)
        if key in table:
            j = table[key]
            t = i * m + j
            if -L <= t <= L:
                found.add(t)
    return found


def count_points_bsgs(
    curve: Curve,
    max_field_bits: int = 50,
    seed: int = 0,
) -> Optional[int]:
    """Return ``#E`` computed independently, or ``None`` if out of range.

    Combines constraints from several random points (intersecting their
    admissible ``t`` sets) until a single curve order survives in the Hasse
    interval. Guarded by ``max_field_bits`` so it refuses the 1024-bit curve
    rather than hang.
    """
    p, a, b = curve.p, curve.a, curve.b
    if p.bit_length() > max_field_bits:
        raise ValueError(
            f"field is {p.bit_length()}-bit (> {max_field_bits}); use SEA "
            "(Sage/PARI) for curves this large"
        )
    rng = random.Random(seed or (p & 0xFFFFFFFF))
    candidates: Optional[set[int]] = None
    for _ in range(12):
        P = _random_point(a, b, p, rng)
        ts = _t_for_point(P, a, p)
        orders = {p + 1 - t for t in ts}
        candidates = orders if candidates is None else (candidates & orders)
        if candidates is not None and len(candidates) == 1:
            order = next(iter(candidates))
            return order
    # Fall back to the smallest surviving candidate verified by a point test.
    if candidates:
        for order in sorted(candidates):
            Q = _random_point(a, b, p, rng)
            if _mul(order, Q, a, p) is None:
                return order
    return None
