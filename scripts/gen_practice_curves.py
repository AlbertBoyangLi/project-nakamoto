#!/usr/bin/env python3
"""Generate small Koblitz-family practice curves with known structure.

We use the *same* curve family as the challenge, y^2 = x^3 + 7, but over small
primes where the group order can be computed exactly by direct point counting.
For each target bit size we:

  1. pick a prime p of about that size,
  2. count #E exactly (Euler-criterion point count),
  3. factor #E and take its largest prime factor q as the subgroup order,
  4. build a generator G of order q (cofactor-multiply a random point),
  5. pick a random secret d and publish Q = d*G.

The secret is stored under ``known_d`` so solvers can be validated end to end.
These fixtures drive the distinguished-points demo and the scaling benchmark;
they are deliberately tiny and have no security meaning.

Usage:
    python scripts/gen_practice_curves.py                  # default sizes
    python scripts/gen_practice_curves.py 10 12 14 16 18
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nakamoto.analysis import factoring  # noqa: E402
from nakamoto.ec.curve import Curve  # noqa: E402
from nakamoto.ec.field import sqrt_mod  # noqa: E402

OUT_DIR = ROOT / "data" / "practice"


def next_prime(n: int) -> int:
    n |= 1
    while not factoring.is_probable_prime(n):
        n += 2
    return n


def count_points(p: int, a: int, b: int) -> int:
    """Exact #E via Euler's criterion. O(p) -- only for small p."""
    total = 1  # point at infinity
    for x in range(p):
        rhs = (pow(x, 3, p) + a * x + b) % p
        if rhs == 0:
            total += 1
        elif pow(rhs, (p - 1) // 2, p) == 1:
            total += 2
    return total


def random_point(curve: Curve, rng: random.Random):
    while True:
        x = rng.randrange(curve.p)
        rhs = (pow(x, 3, curve.p) + curve.a * x + curve.b) % curve.p
        y = sqrt_mod(rhs, curve.p)
        if y is not None:
            from nakamoto.ec.curve import Point

            return Point(x, y)


def generate(bits: int, rng: random.Random) -> dict:
    a, b = 0, 7
    # Scan Koblitz primes upward until #E is itself prime, so the whole group
    # has prime order q = #E ~ 2^bits and every point is a generator. This
    # gives a clean, cofactor-1 instance for scaling studies.
    p = next_prime(1 << bits)
    while True:
        if (27 * b * b) % p != 0:
            order_E = count_points(p, a, b)
            if factoring.is_probable_prime(order_E):
                break
        p = next_prime(p + 1)
    q = order_E
    cofactor = 1
    curve = Curve(p=p, a=a, b=b, gx=0, gy=0, n=q, h=cofactor, name=f"practice-{bits}")
    # Any non-identity point generates the whole prime-order group.
    G = random_point(curve, rng)
    while G.is_infinity:
        G = random_point(curve, rng)
    d = rng.randrange(2, q)
    curve2 = Curve(p=p, a=a, b=b, gx=G.x, gy=G.y, n=q, h=cofactor, name=f"practice-{bits}")
    Q = curve2.multiply(d, curve2.G)
    return {
        "name": f"practice-{bits}",
        "description": f"Auto-generated y^2=x^3+7 practice curve, subgroup order ~{q.bit_length()}-bit.",
        "nominal_classical_security_bits": q.bit_length() // 2,
        "source_verified": True,
        "field_bits": p.bit_length(),
        "equation": "y^2 = x^3 + a*x + b (mod p)",
        "p": hex(p),
        "a": hex(a),
        "b": hex(b),
        "Gx": hex(G.x),
        "Gy": hex(G.y),
        "n": hex(q),
        "h": hex(cofactor),
        "known_d": hex(d),
        "target": {"label": f"practice-{bits}", "Qx": hex(Q.x), "Qy": hex(Q.y)},
    }


def main() -> int:
    sizes = [int(x) for x in sys.argv[1:]] or [10, 12, 14, 16, 18, 20]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)
    index = []
    for bits in sizes:
        spec = generate(bits, rng)
        path = OUT_DIR / f"practice-{bits}.json"
        path.write_text(json.dumps(spec, indent=2) + "\n")
        q_bits = int(spec["n"], 16).bit_length()
        print(f"  practice-{bits}: p={int(spec['p'],16)}  order≈2^{q_bits}  -> {path.name}")
        index.append({"bits": bits, "file": path.name, "order_bits": q_bits})
    (OUT_DIR / "index.json").write_text(json.dumps(index, indent=2) + "\n")
    print(f"\nWrote {len(sizes)} practice curves to {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
