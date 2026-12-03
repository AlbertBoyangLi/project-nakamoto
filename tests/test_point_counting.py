"""Independent (Shanks-Mestre) point counting must match ground truth."""

import pytest

from nakamoto.analysis.point_counting import count_points_bsgs
from nakamoto.ec import Curve, load


def naive_count(p, a, b):
    total = 1
    for x in range(p):
        rhs = (x * x * x + a * x + b) % p
        if rhs == 0:
            total += 1
        elif pow(rhs, (p - 1) // 2, p) == 1:
            total += 2
    return total


@pytest.mark.parametrize("p,a,b", [(97, 2, 3), (1009, 0, 7), (10007, 0, 7), (65537, 2, 2)])
def test_matches_naive(p, a, b):
    expected = naive_count(p, a, b)
    curve = Curve(p=p, a=a, b=b, gx=0, gy=0, n=expected, h=1, name="t")
    assert count_points_bsgs(curve) == expected


@pytest.mark.parametrize("bits", [10, 12, 14, 16, 18, 20])
def test_matches_practice_order(bits):
    # Practice curves have cofactor 1, so #E == n.
    c = load(f"practice-{bits}")
    assert count_points_bsgs(c.curve) == c.curve.n


def test_refuses_oversized_field():
    c = load("secp256k1")
    with pytest.raises(ValueError):
        count_points_bsgs(c.curve, max_field_bits=50)
