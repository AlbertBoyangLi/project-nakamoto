"""Tests for integer factorization utilities."""

from math import prod

from nakamoto.analysis import factoring
from nakamoto.ec import load


def _sieve_primes(limit: int) -> set[int]:
    sieve = [True] * (limit + 1)
    sieve[0] = sieve[1] = False
    for i in range(2, int(limit**0.5) + 1):
        if sieve[i]:
            for j in range(i * i, limit + 1, i):
                sieve[j] = False
    return {i for i, v in enumerate(sieve) if v}


def test_is_probable_prime_small():
    truth = _sieve_primes(2000)
    for n in range(2, 2001):
        assert factoring.is_probable_prime(n) == (n in truth), n


def test_is_probable_prime_known_large():
    # A 256-bit prime (secp256k1 group order) and a Mersenne prime.
    assert factoring.is_probable_prime((1 << 127) - 1)  # M127
    assert not factoring.is_probable_prime((1 << 128) - 1)  # composite


def test_trial_division_exact():
    n = 2**4 * 3**2 * 5 * 7
    factors, rem = factoring.trial_division(n)
    assert rem == 1
    assert factors == {2: 4, 3: 2, 5: 1, 7: 1}


def test_factorize_composite():
    n = 600851475143  # classic; = 71 * 839 * 1471 * 6857
    factors, fully = factoring.factorize(n)
    assert fully
    assert prod(p**e for p, e in factors.items()) == n
    assert max(factors) == 6857


def test_factorize_semiprime_of_two_large_primes():
    p, q = 1_000_003, 1_000_033  # two primes
    factors, fully = factoring.factorize(p * q)
    assert fully
    assert factors == {p: 1, q: 1}


def test_secp256k1_order_is_prime():
    c = load("secp256k1")
    assert factoring.is_probable_prime(c.curve.n)
