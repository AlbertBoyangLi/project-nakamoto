"""Lenstra's elliptic-curve method (ECM) for integer factorization.

ECM is the right tool for finding *medium* prime factors (tens of digits) that
trial division and Pollard's p-1 miss. It is the key extra lever for the order
analysis: if a challenge order were composite with a factor in ECM's range,
Pohlig-Hellman would then crack the instance. secp256k1's order is prime, so
ECM finds nothing there -- but running it is part of proving that, and it is
the general-purpose factor finder for any practice or future curve.

How it works
------------
Pick a random elliptic curve ``E`` over ``Z/NZ`` (N composite) and a point
``P``. Compute ``k*P`` for a highly composite ``k`` (product of prime powers up
to a bound ``B1``). The group law requires inverting a denominator mod ``N``;
if that denominator shares a non-trivial factor with ``N`` -- which happens
exactly when ``k`` is a multiple of the order of ``P`` modulo some prime
``q | N`` -- the inversion "fails" and ``gcd`` hands us the factor ``q``. Trying
many random curves makes success likely for any factor whose
curve-order happens to be ``B1``-smooth.
"""

from __future__ import annotations

import random
from math import gcd, log


class _FactorFound(Exception):
    def __init__(self, factor: int) -> None:
        self.factor = factor


def _add(P, Q, a, N):
    """Weierstrass addition mod N; raises _FactorFound on a non-invertible slope."""
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2 and (y1 + y2) % N == 0:
        return None
    if P == Q:
        num = (3 * x1 * x1 + a) % N
        den = (2 * y1) % N
    else:
        num = (y2 - y1) % N
        den = (x2 - x1) % N
    g = gcd(den, N)
    if g != 1:
        if g != N:
            raise _FactorFound(g)
        return None  # den ≡ 0 mod N: treat as identity (rare)
    s = (num * pow(den, -1, N)) % N
    x3 = (s * s - x1 - x2) % N
    y3 = (s * (x1 - x3) - y1) % N
    return (x3, y3)


def _mul(k, P, a, N):
    """Scalar multiply via double-and-add; propagates _FactorFound."""
    result = None
    addend = P
    while k:
        if k & 1:
            result = _add(result, addend, a, N)
        addend = _add(addend, addend, a, N)
        k >>= 1
    return result


def _primes_up_to(limit: int):
    sieve = bytearray([1]) * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    i = 2
    while i * i <= limit:
        if sieve[i]:
            sieve[i * i :: i] = bytearray(len(sieve[i * i :: i]))
        i += 1
    return [i for i in range(2, limit + 1) if sieve[i]]


def ecm_factor(
    N: int,
    B1: int = 10_000,
    curves: int = 60,
    seed: int = 0,
) -> int | None:
    """Return a non-trivial factor of composite ``N`` via ECM, or ``None``.

    ``B1`` is the stage-1 smoothness bound; ``curves`` is how many random
    curves to try. Larger ``B1`` reaches larger factors at higher per-curve
    cost. Returns ``None`` if no factor was found within the budget.
    """
    if N % 2 == 0:
        return 2
    if N % 3 == 0:
        return 3
    primes = _primes_up_to(B1)
    rng = random.Random(seed or N & 0xFFFFFFFF)

    for _ in range(curves):
        x0, y0 = rng.randrange(N), rng.randrange(N)
        a = rng.randrange(N)
        # b chosen so (x0,y0) is on the curve: b = y0^2 - x0^3 - a*x0.
        b = (y0 * y0 - x0 * x0 * x0 - a * x0) % N
        g = gcd((4 * a * a * a + 27 * b * b) % N, N)
        if g == N:
            continue
        if 1 < g < N:
            return g
        P = (x0, y0)
        try:
            for p in primes:
                # Multiply by the largest power of p that stays under B1.
                pk = p
                while pk * p <= B1:
                    pk *= p
                P = _mul(pk, P, a, N)
                if P is None:
                    break
        except _FactorFound as e:
            if 1 < e.factor < N:
                return e.factor
    return None
