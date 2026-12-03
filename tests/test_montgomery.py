"""Montgomery arithmetic must agree bit-for-bit with ordinary mod arithmetic."""

import random

from nakamoto.ec import load
from nakamoto.ec.montgomery import MontgomeryContext


def test_roundtrip_small():
    ctx = MontgomeryContext(97)
    for a in range(97):
        assert ctx.from_montgomery(ctx.to_montgomery(a)) == a


def test_mul_matches_mod():
    p = (1 << 61) - 1  # a prime
    ctx = MontgomeryContext(p)
    rng = random.Random(1)
    for _ in range(500):
        a = rng.randrange(p)
        b = rng.randrange(p)
        am, bm = ctx.to_montgomery(a), ctx.to_montgomery(b)
        prod = ctx.from_montgomery(ctx.mul(am, bm))
        assert prod == (a * b) % p


def test_add_sub_pow_match_mod():
    p = (1 << 127) - 1
    ctx = MontgomeryContext(p)
    rng = random.Random(2)
    for _ in range(200):
        a = rng.randrange(p)
        b = rng.randrange(p)
        am, bm = ctx.to_montgomery(a), ctx.to_montgomery(b)
        assert ctx.from_montgomery(ctx.add(am, bm)) == (a + b) % p
        assert ctx.from_montgomery(ctx.sub(am, bm)) == (a - b) % p
        e = rng.randrange(1, 1000)
        assert ctx.from_montgomery(ctx.pow(am, e)) == pow(a, e, p)


def test_on_secp256k1_field():
    p = load("secp256k1").curve.p
    ctx = MontgomeryContext(p)
    rng = random.Random(3)
    for _ in range(100):
        a = rng.randrange(p)
        b = rng.randrange(p)
        am, bm = ctx.to_montgomery(a), ctx.to_montgomery(b)
        assert ctx.from_montgomery(ctx.mul(am, bm)) == (a * b) % p
