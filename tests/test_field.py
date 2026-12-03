"""Tests for prime-field arithmetic."""

import pytest

from nakamoto.ec.field import Fp, inverse_mod, sqrt_mod


def test_inverse_round_trip():
    p = 10**9 + 7
    for a in (1, 2, 3, 123456789, p - 1):
        inv = inverse_mod(a, p)
        assert (a * inv) % p == 1


def test_inverse_zero_raises():
    with pytest.raises(ZeroDivisionError):
        inverse_mod(0, 97)


def test_sqrt_mod_p3mod4():
    p = 103  # 103 % 4 == 3
    for x in range(1, p):
        sq = (x * x) % p
        r = sqrt_mod(sq, p)
        assert r is not None
        assert (r * r) % p == sq


def test_sqrt_mod_tonelli_shanks():
    p = 97  # 97 % 4 == 1 -> exercises the general branch
    for x in range(1, p):
        sq = (x * x) % p
        r = sqrt_mod(sq, p)
        assert r is not None and (r * r) % p == sq


def test_sqrt_non_residue_returns_none():
    # 5 is a non-residue mod 7.
    assert sqrt_mod(5, 7) is None


def test_fp_wrapper():
    f = Fp(97)
    assert f.add(90, 20) == 13
    assert f.mul(10, 10) == 3
    assert f.div(1, 2) == inverse_mod(2, 97)
    assert f.is_square(f.mul(6, 6))
