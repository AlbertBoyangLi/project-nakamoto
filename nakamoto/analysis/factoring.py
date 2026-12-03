"""Integer factorization utilities for order analysis.

The single most important structural question about a challenge curve is the
factorization of its group order ``n``. Pohlig-Hellman reduces the discrete
log to the largest prime factor of ``n``; a composite or smooth order is the
only realistic way a large instance becomes classically solvable.

This module provides, in increasing cost:

* :func:`is_probable_prime` -- Miller-Rabin. Fast and decisive: if ``n`` is
  prime, there is nothing to factor and Pohlig-Hellman offers no help.
* :func:`trial_division`    -- strips all small prime factors up to a bound.
* :func:`pollard_brent`     -- Brent's improvement of Pollard's rho; finds a
  single non-trivial factor in ~O(sqrt(smallest factor)) time.
* :func:`pollard_pm1`       -- Pollard's p-1; cheap when some factor ``q`` has
  a smooth ``q-1``.
* :func:`factorize`         -- a budgeted driver combining the above.

None of these threatens a 256-bit prime, and that is the honest point: for a
securely chosen curve this module's job is to *prove* the order is prime (or
near-prime) quickly, closing the Pohlig-Hellman door with evidence.
"""

from __future__ import annotations

import random
from math import gcd, isqrt

# Small primes for cheap trial division and Miller-Rabin bases.
_SMALL_PRIMES = [
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67,
    71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113,
]


def is_probable_prime(n: int, rounds: int = 40) -> bool:
    """Miller-Rabin primality test.

    Uses a fixed set of small bases (deterministic for all ``n < 3.3e24``)
    plus ``rounds`` random bases for larger ``n``. The error probability for
    a declared prime is at most ``4**-rounds`` -- negligible for the default.
    """
    if n < 2:
        return False
    for p in _SMALL_PRIMES:
        if n % p == 0:
            return n == p

    # Write n-1 = d * 2^s.
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1

    # Deterministic witnesses for 64-bit and a strong set beyond.
    deterministic = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]
    witnesses = list(deterministic)
    rng = random.Random(0xA11CE)
    witnesses += [rng.randrange(2, n - 1) for _ in range(rounds)]

    for a in witnesses:
        a %= n
        if a < 2:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def trial_division(n: int, bound: int = 1_000_000) -> tuple[dict[int, int], int]:
    """Strip prime factors up to ``bound``.

    Returns ``(factors, remaining)`` where ``factors`` maps each small prime
    to its exponent and ``remaining`` is the unfactored cofactor (``1`` if
    fully factored).
    """
    factors: dict[int, int] = {}
    # Pull out 2 first, then odd candidates.
    for p in (2, 3):
        while n % p == 0:
            factors[p] = factors.get(p, 0) + 1
            n //= p
    f = 5
    step = 2  # alternate +2, +4 to skip multiples of 2 and 3
    while f <= bound and f * f <= n:
        while n % f == 0:
            factors[f] = factors.get(f, 0) + 1
            n //= f
        f += step
        step = 6 - step
    # If the loop ended because f*f > n (rather than f > bound), the leftover
    # cofactor has no factor <= sqrt(n) and is therefore 1 or prime -- fold it
    # in so the factorization is complete. Otherwise return it as a cofactor.
    if n > 1 and f * f > n:
        factors[n] = factors.get(n, 0) + 1
        n = 1
    return factors, n


def pollard_brent(n: int, max_iters: int = 1 << 20) -> int | None:
    """Return a non-trivial factor of composite ``n`` via Brent's rho.

    Returns ``None`` if no factor is found within ``max_iters`` (try again
    with different randomness, or the cofactor may be prime).
    """
    if n % 2 == 0:
        return 2
    if n < 2:
        return None
    rng = random.Random(n & 0xFFFFFFFF)
    y, c, m = rng.randrange(1, n), rng.randrange(1, n), 128
    g = q = 1
    r = 1
    iters = 0
    while g == 1:
        x = y
        for _ in range(r):
            y = (y * y + c) % n
        k = 0
        while k < r and g == 1:
            ys = y
            for _ in range(min(m, r - k)):
                y = (y * y + c) % n
                q = (q * abs(x - y)) % n
                iters += 1
                if iters > max_iters:
                    return None
            g = gcd(q, n)
            k += m
        r *= 2
    if g == n:
        # Backtrack to find the factor one step at a time.
        g = 1
        while g == 1:
            ys = (ys * ys + c) % n
            g = gcd(abs(x - ys), n)
    return g if 1 < g < n else None


def pollard_pm1(n: int, bound: int = 100_000) -> int | None:
    """Pollard's p-1: finds a factor ``q`` of ``n`` when ``q-1`` is smooth."""
    a = 2
    for p in _sieve(bound):
        pk = p
        while pk * p <= bound:
            pk *= p
        a = pow(a, pk, n)
        g = gcd(a - 1, n)
        if 1 < g < n:
            return g
        if g == n:
            return None
    g = gcd(a - 1, n)
    return g if 1 < g < n else None


def _sieve(limit: int) -> list[int]:
    sieve = bytearray([1]) * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, isqrt(limit) + 1):
        if sieve[i]:
            sieve[i * i :: i] = bytearray(len(sieve[i * i :: i]))
    return [i for i in range(2, limit + 1) if sieve[i]]


def factorize(
    n: int,
    trial_bound: int = 1_000_000,
    rho_rounds: int = 8,
) -> tuple[dict[int, int], bool]:
    """Best-effort factorization within a time budget.

    Returns ``(factors, fully_factored)``. ``factors`` maps primes (and, if
    the budget was exhausted, any leftover composite cofactor) to exponents;
    ``fully_factored`` says whether every returned base is proven prime.

    The strategy is: trial-divide small primes, then recursively split the
    cofactor with Brent's rho, testing each piece for primality. A genuine
    256-bit prime falls out of the primality test immediately as a single
    prime factor -- which is exactly the result we expect for secp256k1.
    """
    factors, rem = trial_division(n, trial_bound)
    if rem == 1:
        return factors, True

    stack = [rem]
    fully = True
    while stack:
        m = stack.pop()
        if m == 1:
            continue
        if is_probable_prime(m):
            factors[m] = factors.get(m, 0) + 1
            continue
        divisor = None
        for _ in range(rho_rounds):
            divisor = pollard_brent(m)
            if divisor is not None:
                break
        if divisor is None:
            divisor = pollard_pm1(m)
        if divisor is None:
            # Last resort for medium factors: Lenstra's ECM.
            from .ecm import ecm_factor

            divisor = ecm_factor(m, B1=2000, curves=40)
        if divisor is None:
            # Could not split within budget; report as an unresolved cofactor.
            factors[m] = factors.get(m, 0) + 1
            fully = False
            continue
        stack.append(divisor)
        stack.append(m // divisor)
    return factors, fully


def largest_prime_factor(factors: dict[int, int]) -> int:
    """Return the largest base in a factorization dict."""
    return max(factors) if factors else 1
