"""Pohlig-Hellman reduction for the elliptic-curve discrete log.

Pohlig-Hellman is the reason the *group order matters*, not just its size.
If the order ``n`` factors as ``prod p_i^e_i``, the discrete log modulo ``n``
splits into independent logs modulo each ``p_i^e_i``, each solvable with a
sqrt-time method (BSGS or rho) in the small subgroup, then recombined with
the Chinese Remainder Theorem. The total cost is dominated by the *largest*
prime factor of ``n``.

For a securely chosen curve ``n`` is prime (secp256k1's order is prime), so
Pohlig-Hellman gives no speed-up at all -- the "largest prime factor" is
``n`` itself. The real purpose of shipping it here is twofold:

1. It makes the security argument concrete and testable: we factor ``n``
   (when feasible) and report the largest prime factor as the true security
   level. For the synthetic qsecp1024k1 curve this is the first thing worth
   checking -- a composite or smooth order would be the only realistic way
   the challenge is solvable, and we should prove it one way or the other.
2. It solves the small test curves instantly.
"""

from __future__ import annotations

from typing import Optional

from ..ec.curve import Curve, Point
from .baby_step_giant_step import baby_step_giant_step


def _crt(residues: list[int], moduli: list[int]) -> int:
    """Chinese Remainder Theorem: solve x == r_i (mod m_i)."""
    from math import prod

    M = prod(moduli)
    x = 0
    for r, m in zip(residues, moduli):
        Mi = M // m
        x += r * Mi * pow(Mi, -1, m)
    return x % M


def pohlig_hellman(
    curve: Curve,
    P: Point,
    Q: Point,
    factorization: list[tuple[int, int]],
    order: Optional[int] = None,
) -> Optional[int]:
    """Solve ``Q = d*P`` given the factorization of ``ord(P)``.

    ``factorization`` is a list of ``(prime, exponent)`` pairs whose product
    of ``prime**exponent`` equals the order of ``P``. Each prime-power
    subproblem is handed to BSGS. Returns ``d`` modulo the order, or ``None``
    if any subproblem has no solution (which should not happen for a valid
    instance).
    """
    n = order if order is not None else curve.n

    residues: list[int] = []
    moduli: list[int] = []

    for prime, exp in factorization:
        pe = prime**exp
        # Project P and Q into the subgroup of order pe.
        cofactor = n // pe
        P_sub = curve.multiply(cofactor, P)
        Q_sub = curve.multiply(cofactor, Q)
        d_mod = baby_step_giant_step(curve, P_sub, Q_sub, order=pe)
        if d_mod is None:
            return None
        residues.append(d_mod)
        moduli.append(pe)

    return _crt(residues, moduli) % n
