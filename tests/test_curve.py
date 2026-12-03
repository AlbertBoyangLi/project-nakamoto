"""Tests for the elliptic-curve group law and parameter loading."""

from nakamoto.ec import Curve, Point, load
from nakamoto.ec.curve import INFINITY


def demo_curve() -> Curve:
    # y^2 = x^3 + 2x + 2 over F_17, generator (5,1), order 19 (prime).
    return Curve(p=17, a=2, b=2, gx=5, gy=1, n=19, name="demo-F17")


def test_generator_on_curve():
    c = demo_curve()
    assert c.is_on_curve(c.G)


def test_identity_behaviour():
    c = demo_curve()
    assert c.add(c.G, INFINITY) == c.G
    assert c.add(INFINITY, c.G) == c.G
    assert c.add(c.G, c.negate(c.G)).is_infinity


def test_order_of_generator():
    c = demo_curve()
    assert c.multiply(c.n, c.G).is_infinity
    # No smaller multiple is the identity (prime order => all 1..n-1 are not).
    for k in range(1, c.n):
        assert not c.multiply(k, c.G).is_infinity


def test_scalar_mult_matches_repeated_addition():
    c = demo_curve()
    acc = INFINITY
    for k in range(0, c.n):
        assert c.multiply(k, c.G) == acc
        acc = c.add(acc, c.G)


def test_associativity_sample():
    c = demo_curve()
    P, Q, R = c.G, c.multiply(2, c.G), c.multiply(3, c.G)
    left = c.add(c.add(P, Q), R)
    right = c.add(P, c.add(Q, R))
    assert left == right


def test_lift_x_round_trip():
    c = demo_curve()
    P = c.multiply(7, c.G)
    lifted = c.lift_x(P.x, odd=bool(P.y & 1))
    assert lifted == P


def test_secp256k1_parameters_consistent():
    c = load("secp256k1")
    assert c.source_verified
    assert c.curve.is_on_curve(c.curve.G)
    assert c.curve.is_on_curve(c.target.Q)
    # Full order check: n*G must be the identity on the real curve.
    assert c.curve.multiply(c.curve.n, c.curve.G).is_infinity


def test_qsecp1024k1_validates_after_generator_recovery():
    # Gy was recovered by lifting Gx (scripts/recover_generator.py); the whole
    # 1024-bit instance must now be internally consistent.
    c = load("qsecp1024k1")
    assert c.curve.is_on_curve(c.curve.G), "recovered generator must lie on curve"
    assert c.curve.is_on_curve(c.target.Q)
    # First real 1024-bit scalar multiplication: n*G == O.
    assert c.curve.multiply(c.curve.n, c.curve.G).is_infinity
