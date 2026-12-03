# nakamoto-core

**Phase-2 compiled engine scaffold for [Project Nakamoto](../README.md).**

The parent repository is a correct, dependency-free *reference* in Python.
`nakamoto-core` is where that reference becomes fast. This first cut is
**correctness-first**: it uses `num-bigint` so the logic is obviously right and
matches the Python oracle bit-for-bit. The performance work (fixed-limb
arithmetic, Montgomery reduction, the negation map, distinguished points,
multithreading, GPU) layers on top of this validated base — never ahead of it.

> The rule: a faster engine that disagrees with the Python reference on any
> curve is a **bug, not a result**. Every optimisation is gated on the parity
> tests below staying green.

## Requirements

- Rust 1.70+ (`rustup` recommended).
- **No internet needed** — the crate is dependency-free (a small arbitrary-
  precision integer lives in `src/biguint.rs`), so it builds and tests fully
  offline.

## Build, test, run

```bash
cd nakamoto-core

cargo test --release        # 7 parity tests vs. the Python oracle
cargo run  --release -- selftest   # validate secp256k1
cargo run  --release -- demo       # solve a tiny curve with Pollard's rho
cargo run  --release -- bench 3    # group-op throughput on secp256k1
```

Verified output (this crate, as shipped):

```text
$ cargo run --release -- selftest
secp256k1 self-test
  G on curve         : true
  2G matches SEC2    : true        # known-answer: SEC2 doubling of G
  n*G == O           : true        # full 256-bit scalar mult (Jacobian)
  => OK

$ cargo run --release -- demo
demo curve (F_17), hidden d = 0xd
  Pollard rho recovered d = 0xd  (OK)
```

> **Why is the `bench` number small?** `src/biguint.rs` is a deliberately naive
> schoolbook big-integer (bit-by-bit division), so a single affine point-add —
> which costs one modular inverse — is slower here than CPython's C-optimised
> big-int. That is expected and is exactly what the Phase-2 work below fixes:
> fixed `[u64; 4]` limbs, Montgomery / pseudo-Mersenne reduction, projective
> coordinates and batched inversion turn this correctness baseline into the
> fast engine. Correctness first, speed next.

## What's here

```
src/
  biguint.rs  dependency-free arbitrary-precision unsigned integer
  field.rs    F_p arithmetic (add/sub/mul/inv/sqrt) — mirrors field.py
  curve.rs    group law (affine) + Jacobian scalar mul + lift_x — mirrors curve.py
  params.rs   secp256k1 constants + K1 target; demo curve
  rho.rs      r-adding Pollard's rho (Floyd)          — mirrors pollard_rho.py
  main.rs     CLI: selftest | demo | bench
tests/
  reference.rs  7 parity tests (G on curve, 2G known-answer, n·G=O, rho solve, …)
```

## Performance roadmap (the actual Phase-2 work)

Each item keeps the parity tests green while moving the throughput tiers in
[`../docs/acceleration.md`](../docs/acceleration.md):

- [ ] **Fixed-limb field** — replace `BigUint` with `[u64; 4]` for secp256k1
      (and `[u64; 16]` for qsecp1024k1).
- [ ] **Montgomery multiplication** — port `../nakamoto/ec/montgomery.py`;
      for secp256k1 add the pseudo-Mersenne fast reduction
      (`p = 2²⁵⁶ − 2³² − 977`).
- [ ] **Batched inversion** — Montgomery's trick across parallel walks
      (`../nakamoto/ec/batch_inverse.py`).
- [ ] **Negation map** — walk on `{P, −P}` classes for the `√2` speed-up
      (`../nakamoto/attacks/negation_map.py`), with fruitless-cycle escapes.
- [ ] **Distinguished points** — the vOW engine, then split out `nakamoto-dp`
      (a networked DP server with checkpointing).
- [ ] **Threads then GPU** — `rayon` for CPU fan-out, then a CUDA/HIP walk
      kernel (`nakamoto-gpu`).

## License

MIT, same as the parent project.
