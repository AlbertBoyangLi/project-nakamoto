# Acceleration Roadmap

The pure-Python core sustains ~2.7x10⁴ group operations per second
(see [`benchmarks.md`](benchmarks.md)). Every tier below is an engineering
step that multiplies that rate, and every tier is validated bit-for-bit
against the Python reference (`nakamoto-verify`) before its numbers count.

None of this changes the verdict on secp256k1 - `2^128` is unreachable at any
tier - but it is exactly the work that (a) proves the engine is real on
record-adjacent sizes and (b) would be the live attack path if Phase-1
screening ever surfaces a reduced subgroup.

## Tiers

| Tier | Implementation | Key technique | Target rate | x vs Python |
|---|---|---|---|---|
| T0 | Python (this repo) | CPython big-int | 2.7x10⁴ /s/core | 1x |
| T1 | `nakamoto-core` (Rust + GMP) | compiled, heap big-int | 1-5x10⁶ /s/core | 40-180x |
| T2 | `nakamoto-core` (Rust, fixed limbs) | Montgomery, no allocation, SIMD | 1-3x10⁷ /s/core | 400-1,100x |
| T3 | `nakamoto-gpu` (CUDA/HIP) | batched Montgomery, warp-parallel walks | 1-5x10⁹ /s/GPU | ~10⁵x |
| T4 | FPGA cluster | pipelined Pollard update, on-chip DP filter | 10⁹-10¹⁰ /s/board | historical record-setters |

> **Measured (T2, shipped):** the fixed-limb secp256k1 field
> [`nakamoto-core/src/fp256.rs`](../nakamoto-core/src/fp256.rs) - `[u64; 4]`
> with pseudo-Mersenne reduction - does **65.3M field multiplies/s** vs the
> biguint reference's 77k/s: a measured **845x**. Validated bit-for-bit by 6
> parity tests. Run `cargo run --release -- fieldbench`.

## 1. Montgomery arithmetic (T1→T2)

Modular reduction dominates the walk. Montgomery multiplication replaces the
division in `a·b mod p` with shifts and limb multiplies. The reference
implementation is already in the repo - [`nakamoto/ec/montgomery.py`](../nakamoto/ec/montgomery.py) -
precisely so the compiled core has an exact, test-locked specification:

```
to_montgomery(a)   = a·R mod p
redc(T)            = (T + (T·p' mod R)·p) / R
mont_mul(a,b)      = redc(a·b)
```

For secp256k1, `p = 2^256 − 2^32 − 977` admits an even faster **pseudo-
Mersenne** reduction (a few conditional subtractions instead of a full REDC);
the generic Montgomery path remains the fallback for qsecp1024k1.

## 2. Batched inversion (T1+) - *reference implemented*

A rho step needs one field inversion (the slope). Inversions are ~100x a
multiply, so we never do them one at a time: **Montgomery's trick** batches
`k` inversions into one inversion plus `3(k−1)` multiplies. With the parallel
walks of the distinguished-point engine this is free throughput - a few
hundred walks share a single inversion per step. Reference:
[`nakamoto/ec/batch_inverse.py`](../nakamoto/ec/batch_inverse.py) (test-locked).

## 3. The negation map (T1+) - *reference implemented*

On `y² = x³ + b`, the points `P` and `−P` share an x-coordinate. Defining the
walk on the equivalence class `{P, −P}` shrinks the search space by 2, a
`√2 ≈ 1.41x` speed-up. It introduces *fruitless cycles* (the walk can bounce
`P → −P → P`), handled by cycle detection and occasional deterministic
"doubling" steps. Every public record attempt used the negation map. A working
reference with Brent cycle detection is in
[`nakamoto/attacks/negation_map.py`](../nakamoto/attacks/negation_map.py); the
compiled `nakamoto-core` will port it with explicit fruitless-cycle escapes.

## 4. GPU walk kernels (T3)

Each GPU thread runs one independent walk; thousands of walks per GPU report
distinguished points. The design constraints:

- **Arithmetic:** 256-bit Montgomery in registers, limb-sliced across the
  warp or packed per-thread; `b`-coefficient tracking in shared memory.
- **Divergence:** the r-adding branch is data-dependent - mitigated by a small
  branch count and precomputed step points in constant memory.
- **DP filtering on-device:** only distinguished points leave the GPU, so PCIe
  bandwidth is a non-issue (one report per ~`1/θ` steps per thread).

## 5. Distributed distinguished-point server (T3→T4)

`nakamoto-dp` collects distinguished points from the whole fleet into a shared
store, detects collisions, and solves. Requirements that the single-process
simulation in this repo stands in for today:

- **Dedup + collision detection** at write time (hash of the packed point).
- **Checkpointing** so a run survives worker loss (runs can span weeks).
- **Golden-collision safety** (vOW): for the batched/hash-table variant, track
  enough state to avoid Robin-Hood false solutions.
- **Throughput:** a Redis/FoundationDB-backed store comfortably absorbs the
  `θ`-thinned report rate; `θ` is tuned so storage ≈ `θ·√n` fits the budget.

## 6. FPGA path (T4, optional)

The 2016 binary-field record fell to a cluster of ten Kintex-7 boards, each
doing on the order of `9x10⁸` iterations/s with a tightly pipelined update and
on-chip distinguished-point detection. An Alveo-class card is the natural
modern target if the project ever needs record-adjacent throughput as a
capability demonstration. This is a Phase-3 stretch item, not a dependency.

## Validation gate

A tier ships only when it reproduces the Python reference on:

1. every small/demo curve (known logs),
2. every `practice-*` curve (known `d`),
3. the Montgomery equivalence tests on the secp256k1 and qsecp1024k1 fields.

A faster engine that disagrees on any one of these is a bug, not a result -
the oracle wins, always.
