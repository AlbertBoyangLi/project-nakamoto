"""Batched modular inversion (Montgomery's trick).

A modular inverse costs ~100x a modular multiplication, and every Pollard-rho
step needs one (the slope of the chord/tangent). Inverting one element at a
time is the single biggest avoidable cost in the walk. Montgomery's trick
inverts ``k`` elements with **one** inversion plus ``3(k-1)`` multiplications:

    given a_1..a_k, form prefix products p_i = a_1*...*a_i,
    invert p_k once, then peel back to recover each a_i^{-1}.

With the parallel distinguished-point engine running hundreds of walks in
lockstep, each step has hundreds of independent slopes to invert, so this
turns the dominant cost into essentially one inversion per step across the
whole batch. This module is the reference the compiled core mirrors.
"""

from __future__ import annotations

from .field import inverse_mod


def batch_inverse(values: list[int], p: int) -> list[int]:
    """Return the modular inverses of all ``values`` mod ``p``.

    Zero entries are returned as ``0`` (they have no inverse) and do not
    corrupt the others. Uses one inversion regardless of ``len(values)``.
    """
    n = len(values)
    if n == 0:
        return []

    # Prefix products, skipping zeros (treated as identity so they don't zero
    # the running product; their inverse is reported as 0).
    prefix = [1] * n
    running = 1
    for i, v in enumerate(values):
        prefix[i] = running
        if v % p != 0:
            running = (running * v) % p

    inv_running = inverse_mod(running, p) if running % p != 0 else 0

    result = [0] * n
    for i in range(n - 1, -1, -1):
        v = values[i] % p
        if v == 0:
            result[i] = 0
            continue
        result[i] = (prefix[i] * inv_running) % p
        inv_running = (inv_running * v) % p
    return result
