"""Tests that every attack recovers a known discrete log on small curves."""

import pytest

from nakamoto.attacks import baby_step_giant_step, pohlig_hellman, pollard_rho
from nakamoto.ec import Curve


def prime_order_curve() -> Curve:
    # y^2 = x^3 + 2x + 2 over F_17, order 19 (prime).
    return Curve(p=17, a=2, b=2, gx=5, gy=1, n=19, name="demo-F17")


def composite_order_curve() -> Curve:
    # y^2 = x^3 + 2x + 3 over F_97. The full group has order 100 but is not
    # cyclic (Z/2 x Z/50); the point (0, 10) generates a cyclic subgroup of
    # order 50 = 2 * 5^2, which is exactly what we want to exercise the
    # Chinese-remainder recombination in Pohlig-Hellman.
    return Curve(p=97, a=2, b=3, gx=0, gy=10, n=50, name="demo-F97")


@pytest.mark.parametrize("secret", list(range(1, 19)))
def test_bsgs_recovers_secret(secret):
    c = prime_order_curve()
    Q = c.multiply(secret, c.G)
    assert baby_step_giant_step(c, c.G, Q) == secret


@pytest.mark.parametrize("secret", [1, 2, 7, 13, 18])
def test_pollard_rho_recovers_secret(secret):
    c = prime_order_curve()
    Q = c.multiply(secret, c.G)
    assert pollard_rho(c, c.G, Q) == secret


def test_bsgs_memory_guard_trips_on_large_order():
    c = prime_order_curve()
    Q = c.multiply(3, c.G)
    with pytest.raises(MemoryError):
        baby_step_giant_step(c, c.G, Q, order=10**40, max_table=1 << 20)


def test_pohlig_hellman_on_composite_order():
    c = composite_order_curve()
    # Confirm the stated order first.
    assert c.multiply(c.n, c.G).is_infinity
    secret = 37
    Q = c.multiply(secret, c.G)
    recovered = pohlig_hellman(c, c.G, Q, factorization=[(2, 1), (5, 2)])
    assert recovered % c.n == secret % c.n
