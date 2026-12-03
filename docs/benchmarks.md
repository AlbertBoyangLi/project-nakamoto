# Benchmarks

All numbers here are produced by scripts in `benchmarks/` and are
reproducible. They do two jobs: confirm the `√n` cost law empirically, and
measure the pure-Python baseline throughput that the feasibility model and the
future compiled engine are calibrated against.

Reproduce:

```bash
python benchmarks/bench_rho_scaling.py 60     # step-law table + DP metrics
python benchmarks/plot_scaling.py             # -> docs/img/rho_scaling.png
python benchmarks/bench_field.py              # raw throughput
```

## 1. Collision-search scales as √n

Pollard's rho was run on each prime-order practice curve (family `y² = x³ + 7`,
the challenge family) over 60 random targets; the table reports the median
group operations to a solution and the ratio to `√n`. The distinguished-points
engine was run on the same curves to record parallel-deployment metrics.

| Curve | Order | Median rho steps | steps / √n | DP workers | DP stored pts |
|---|---|---|---|---|---|
| practice-10 | 2^11 | 92 | 2.768 | 7 | 6 |
| practice-12 | 2^13 | 196 | 3.017 | 8 | 4 |
| practice-14 | 2^15 | 381 | 2.949 | 8 | 7 |
| practice-16 | 2^16 | 795 | 3.114 | 11 | 10 |
| practice-18 | 2^19 | 1528 | 2.983 | 10 | 9 |
| practice-20 | 2^21 | 3294 | 3.214 | 17 | 15 |

**median steps / √n = 3.00**, essentially constant across ten doublings of
the group size. That flat ratio *is* the `√n` law, confirmed on real runs.

![rho scaling](img/rho_scaling.png)

A note on the constant: theory gives an expected **1.253·√n** (`√(π/2)`) group
operations to the *first* collision. Our measured ≈3.0 is higher for two
mundane reasons, both honest to state: (a) we count all three walk evaluations
per Floyd iteration (one tortoise + two hare), and (b) Floyd detection lags the
first collision. Neither affects the exponent - the scaling is `√n`, which is
the point. The compiled engine will switch to Brent/vOW distinguished-point
cycle handling, pushing the constant down toward the theoretical bound.

## 2. Pure-Python throughput (secp256k1 field)

Single core, 256-bit field, measured by `bench_field.py`:

| Operation | Rate |
|---|---|
| Point addition | ~30,500 ops/s |
| Point doubling | ~24,400 ops/s |
| Scalar multiply (256 doublings) | ~60 ops/s |
| Effective rho step rate | **~27,000 ops/s** |

This is the baseline the whole project improves on. It also sets an honest
anchor for the feasibility numbers: at ~2.7x10⁴ steps/s, the `2¹²⁸` expected
rho cost for secp256k1 is ~10²⁶ years on this core - see
[`feasibility.md`](feasibility.md).

## 3. What the compiled engine must beat

The reference above is the denominator. Target throughput for later phases,
and the expected multipliers, are tracked in
[`acceleration.md`](acceleration.md):

| Tier | Implementation | Target step rate/core-or-device | Speed-up vs. Python |
|---|---|---|---|
| T0 | pure Python (this repo) | ~2.7x10⁴ /s | 1x |
| T1 | Rust + GMP (`nakamoto-core`) | ~1-5x10⁶ /s | ~40-180x |
| T2 | Rust + Montgomery, no heap | ~1-3x10⁷ /s | ~400-1100x |
| T3 | CUDA batch (`nakamoto-gpu`) | ~1-5x10⁹ /s/GPU | ~10⁵x |

Every tier is validated against this Python oracle before its numbers are
trusted: a faster engine that disagrees with the reference on one curve is a
bug.

## 4. Rust engine, measured

The Rust core (`nakamoto-core`) is dependency-free. Its fixed-limb secp256k1
field and the group law built on it are checked bit-for-bit against the
big-integer reference, and measured with `fieldbench` and `curvebench`:

| Operation | biguint reference | fixed-limb (fp256 / ec256) | Speed-up |
|---|---|---|---|
| Field multiply | ~77,000 /s | ~65,300,000 /s | ~845x |
| Scalar multiply `k*G` | ~14 /s | ~8,900 /s | ~617x |

The field path uses pseudo-Mersenne reduction (`2^256 = 2^32 + 977 mod p`); the
curve path is Jacobian scalar multiplication over that field.

A Pollard-rho step is one affine point addition, which on this curve costs one
field inversion. `walkbench` measures about 55,000 steps per second on one core.
Against the `2^128` expected steps for secp256k1 that is on the order of `10^26`
years on a single core. The per-step inversion is the current bottleneck;
batched inversion (Montgomery's trick across parallel walks) removes it and
leaves the walk field-multiply-bound. The remaining engineering is tracked in
[acceleration.md](acceleration.md).
