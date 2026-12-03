"""The distinguished-points engine must recover known logs on practice curves."""

import json
from pathlib import Path

import pytest

from nakamoto.attacks.distinguished_points import solve_with_distinguished_points
from nakamoto.ec import Curve, load

PRACTICE = Path(__file__).resolve().parents[1] / "data" / "practice"


def _known_d(name: str) -> int:
    spec = json.loads((PRACTICE / f"{name}.json").read_text())
    return int(spec["known_d"], 16)


@pytest.mark.parametrize("bits", [10, 12, 14, 16, 18])
def test_dp_recovers_known_log(bits):
    name = f"practice-{bits}"
    c = load(name)
    theta = max(2, c.curve.n.bit_length() // 3)
    d, stats = solve_with_distinguished_points(
        c.curve, c.curve.G, c.target.Q, theta_bits=theta
    )
    assert d == _known_d(name)
    assert stats.solution == d
    assert c.curve.multiply(d, c.curve.G) == c.target.Q


def test_dp_on_demo_curve():
    curve = Curve(p=17, a=2, b=2, gx=5, gy=1, n=19, name="demo")
    Q = curve.multiply(11, curve.G)
    d, _ = solve_with_distinguished_points(curve, curve.G, Q, theta_bits=2)
    assert d == 11
