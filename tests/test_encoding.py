"""SEC1 encoding round-trips and batch inversion correctness."""

import random

from nakamoto.ec import Curve, load
from nakamoto.ec.batch_inverse import batch_inverse
from nakamoto.ec.curve import INFINITY
from nakamoto.ec.encoding import decode_hex, decode_point, encode_hex, encode_point
from nakamoto.ec.field import inverse_mod


def demo() -> Curve:
    return Curve(p=17, a=2, b=2, gx=5, gy=1, n=19, name="demo")


def test_compressed_roundtrip_demo():
    c = demo()
    for k in range(1, c.n):
        P = c.multiply(k, c.G)
        enc = encode_point(c, P, compressed=True)
        assert decode_point(c, enc) == P


def test_uncompressed_roundtrip_demo():
    c = demo()
    for k in range(1, c.n):
        P = c.multiply(k, c.G)
        assert decode_point(c, encode_point(c, P, compressed=False)) == P


def test_infinity_encoding():
    c = demo()
    assert encode_point(c, INFINITY) == b"\x00"
    assert decode_point(c, b"\x00").is_infinity


def test_secp256k1_generator_roundtrip_hex():
    c = load("secp256k1").curve
    enc = encode_hex(c, c.G, compressed=True)
    assert enc.startswith(("02", "03"))
    assert decode_hex(c, enc) == c.G
    # Uncompressed too.
    assert decode_hex(c, encode_hex(c, c.G, compressed=False)) == c.G


def test_batch_inverse_matches_individual():
    p = (1 << 61) - 1
    rng = random.Random(7)
    vals = [rng.randrange(1, p) for _ in range(500)]
    got = batch_inverse(vals, p)
    for v, g in zip(vals, got):
        assert (v * g) % p == 1


def test_batch_inverse_handles_zeros():
    p = 97
    vals = [0, 5, 0, 10]
    got = batch_inverse(vals, p)
    assert got[0] == 0 and got[2] == 0
    assert (5 * got[1]) % p == 1
    assert (10 * got[3]) % p == 1
