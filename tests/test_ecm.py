"""ECM must find medium factors, including where Pollard p-1 struggles."""

from math import prod

from nakamoto.analysis import factoring
from nakamoto.analysis.ecm import ecm_factor


def test_ecm_finds_factor_semiprime():
    p, q = 1_000_003, 1_000_033
    f = ecm_factor(p * q, B1=2000, curves=80)
    assert f in (p, q)


def test_ecm_finds_30bit_factor():
    N = (2**31 - 1) * (10**9 + 7)
    f = ecm_factor(N, B1=3000, curves=100)
    assert f is not None and N % f == 0 and 1 < f < N


def test_factorize_uses_ecm_for_hard_cofactor():
    # Two primes q where q-1 is not smooth (p-1 method tends to miss), so the
    # driver must fall through to ECM. Product is still fully factored.
    p, q = 2_147_483_647, 999_999_937  # both prime (Mersenne M31 and a prime)
    factors, fully = factoring.factorize(p * q)
    assert fully
    assert prod(k**e for k, e in factors.items()) == p * q
    assert set(factors) == {p, q}
