"""Prime finite field arithmetic (F_p).

A small, dependency-free implementation of arithmetic in the prime field
F_p used by the elliptic curves in Project Nakamoto. Everything is built on
Python's arbitrary-precision integers, so the same code works for the
256-bit `secp256k1` field and the 1024-bit `qsecp1024k1` field without
changes.

This module is intentionally simple and readable rather than fast. The goal
of the repository is correctness and clarity of the *method*; constant-time
behaviour and side-channel resistance are explicitly out of scope (we are
analysing public challenge points, not protecting secrets).
"""

from __future__ import annotations

from dataclasses import dataclass


def inverse_mod(a: int, p: int) -> int:
    """Return the multiplicative inverse of ``a`` modulo prime ``p``.

    Uses the extended Euclidean algorithm. Raises ``ZeroDivisionError`` if
    ``a`` is not invertible (i.e. a multiple of ``p``).
    """
    a %= p
    if a == 0:
        raise ZeroDivisionError("no inverse for 0 modulo p")
    # Extended Euclid.
    old_r, r = a, p
    old_s, s = 1, 0
    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
    # old_r is gcd(a, p); for prime p and a != 0 (mod p) it is 1.
    if old_r != 1:
        raise ZeroDivisionError(f"{a} is not invertible modulo {p}")
    return old_s % p


def sqrt_mod(a: int, p: int) -> int | None:
    """Return a square root of ``a`` modulo prime ``p`` or ``None``.

    Implements Tonelli-Shanks for the general case and the fast path for
    ``p == 3 (mod 4)`` (which is true for both challenge curves). The second
    root is simply ``p - r``.
    """
    a %= p
    if a == 0:
        return 0
    if p == 2:
        return a
    # Euler's criterion: a is a QR iff a^((p-1)/2) == 1.
    if pow(a, (p - 1) // 2, p) != 1:
        return None
    if p % 4 == 3:
        return pow(a, (p + 1) // 4, p)
    # Tonelli-Shanks.
    q, s = p - 1, 0
    while q % 2 == 0:
        q //= 2
        s += 1
    # Find a quadratic non-residue z.
    z = 2
    while pow(z, (p - 1) // 2, p) != p - 1:
        z += 1
    m, c, t, r = s, pow(z, q, p), pow(a, q, p), pow(a, (q + 1) // 2, p)
    while t != 1:
        # Find least i, 0 < i < m, such that t^(2^i) == 1.
        i, t2i = 0, t
        while t2i != 1:
            t2i = (t2i * t2i) % p
            i += 1
            if i == m:
                return None
        b = pow(c, 1 << (m - i - 1), p)
        m, c = i, (b * b) % p
        t = (t * c) % p
        r = (r * b) % p
    return r


@dataclass(frozen=True)
class Fp:
    """A single prime field, parameterised by its modulus ``p``.

    Instances are cheap and immutable; the class mostly exists to give the
    rest of the codebase a tidy ``field.inv(x)`` style API and to centralise
    the modulus.
    """

    p: int

    def add(self, a: int, b: int) -> int:
        return (a + b) % self.p

    def sub(self, a: int, b: int) -> int:
        return (a - b) % self.p

    def mul(self, a: int, b: int) -> int:
        return (a * b) % self.p

    def inv(self, a: int) -> int:
        return inverse_mod(a, self.p)

    def div(self, a: int, b: int) -> int:
        return (a * inverse_mod(b, self.p)) % self.p

    def pow(self, a: int, e: int) -> int:
        return pow(a, e, self.p)

    def sqrt(self, a: int) -> int | None:
        return sqrt_mod(a, self.p)

    def is_square(self, a: int) -> bool:
        a %= self.p
        return a == 0 or pow(a, (self.p - 1) // 2, self.p) == 1
