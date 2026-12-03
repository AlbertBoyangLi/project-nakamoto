"""Negation-map Pollard rho must recover known logs."""

import json
from pathlib import Path

import pytest

from nakamoto.attacks.negation_map import canonical, pollard_rho_negation
from nakamoto.ec import Curve, load

PRACTICE = Path(__file__).resolve().parents[1] / "data" / "practice"


def demo() -> Curve:
    return Curve(p=17, a=2, b=2, gx=5, gy=1, n=19, name="demo")


def test_canonical_picks_even_y():
    c = demo()
    for k in range(1, c.n):
        P = c.multiply(k, c.G)
        rep, sign = canonical(c, P)
        assert rep.y % 2 == 0 or rep.y == 0
        # rep is P or -P
        assert rep == P or rep == c.negate(P)
        assert sign in (1, -1)


@pytest.mark.parametrize("secret", list(range(1, 19)))
def test_negation_rho_demo(secret):
    c = demo()
    d, steps = pollard_rho_negation(c, c.G, c.multiply(secret, c.G))
    assert d == secret
    assert steps > 0


@pytest.mark.parametrize("bits", [10, 12])
def test_negation_rho_practice(bits):
    c = load(f"practice-{bits}")
    known = int(json.loads((PRACTICE / f"practice-{bits}.json").read_text())["known_d"], 16)
    d, _ = pollard_rho_negation(c.curve, c.curve.G, c.target.Q)
    assert d == known
