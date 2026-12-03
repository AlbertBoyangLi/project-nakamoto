# nakamoto-core

**Phase-2 compiled engine scaffold for [Project Nakamoto](../README.md).**

The parent repository is a correct, dependency-free *reference* in Python.
`nakamoto-core` is where that reference becomes fast. This first cut is
**correctness-first**: it uses `num-bigint` so the logic is obviously right and
matches the Python oracle bit-for-bit. The performance work (fixed-limb
arithmetic, Montgomery reduction, the negation map, distinguished points,
multithreading, GPU) layers on top of this validated base - never ahead of it.

> The rule: a faster engine that disagrees with the Python reference on any
> curve is a **bug, not a result**. Every optimisation is gated on the parity
> tests below staying green.

## Requirements

- Rust 1.70+ (`rustup` recommended).
- **No internet needed** - the crate is dependency-free (a small arbitrary-
  precision integer lives in `src/biguint.rs`), so it builds and tests fully
  offline.

## Build, test, run

```bash
cd nakamoto-core

cargo test --release        # 13 parity tests vs. the Python oracle
cargo run  --release -- selftest    # validate secp256k1
cargo run  --release -- demo        # solve a tiny curve with Pollard's rho
cargo run  --release -- bench 3     # group-op throughput (biguint path)
cargo run  --release -- fieldbench  # biguint vs fixed-limb field multiply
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

### Measured: the fixed-limb field is here

`src/biguint.rs` is a deliberately naive schoolbook big-integer - the
correctness baseline. `src/fp256.rs` is the fast path: `[u64; 4]` limbs with
**pseudo-Mersenne reduction** (`2²⁵⁶ ≡ 2³² + 977 mod p`). It is validated
bit-for-bit against the reference (6 parity tests) and it is **~845× faster**
at field multiplication:

```text
$ cargo run --release -- fieldbench
secp256k1 field multiply - biguint reference vs fixed-limb fp256:
  biguint  mul :          77,281 ops/s
  fp256    mul :      65,307,049 ops/s
  speed-up     :           845.1x
```

That is the whole Phase-2 thesis in one number: keep the slow path as the
oracle, make the fast path, prove they agree, then go fast. Still to come:
wiring `fp256` into the curve/rho hot loop, the negation map, batched
inversion, and multithreaded distinguished points.

## What's here

```
src/
  biguint.rs  dependency-free arbitrary-precision unsigned integer (oracle)
  fp256.rs    fixed-limb [u64;4] secp256k1 field, pseudo-Mersenne reduction
  field.rs    F_p arithmetic (add/sub/mul/inv/sqrt) - mirrors field.py
  curve.rs    group law (affine) + Jacobian scalar mul + lift_x - mirrors curve.py
  params.rs   secp256k1 constants + K1 target; demo curve
  rho.rs      r-adding Pollard's rho (Floyd)          - mirrors pollard_rho.py
  main.rs     CLI: selftest | demo | bench | fieldbench
tests/
  reference.rs     7 parity tests (G on curve, 2G known-answer, n·G=O, rho solve, …)
  fp256_parity.rs  6 tests: fixed-limb field == biguint field (add/sub/mul/inv)
```

## Performance roadmap (the actual Phase-2 work)

Each item keeps the parity tests green while moving the throughput tiers in
[`../docs/acceleration.md`](../docs/acceleration.md):

- [x] **Fixed-limb field** - `fp256.rs`: `[u64; 4]` secp256k1 field with
      pseudo-Mersenne reduction, **845× faster** than the biguint path, parity-
      tested. *(Next: `[u64; 16]` for qsecp1024k1.)*
- [ ] **Wire `fp256` into curve/rho** - the hot loop still uses the biguint
      path; swapping in `fp256` is the next commit.
- [ ] **Montgomery multiplication** - general-modulus fallback for
      qsecp1024k1 (secp256k1 already uses the faster pseudo-Mersenne path).
- [ ] **Batched inversion** - Montgomery's trick across parallel walks
      (`../nakamoto/ec/batch_inverse.py`).
- [ ] **Negation map** - walk on `{P, −P}` classes for the `√2` speed-up
      (`../nakamoto/attacks/negation_map.py`), with fruitless-cycle escapes.
- [ ] **Distinguished points** - the vOW engine, then split out `nakamoto-dp`
      (a networked DP server with checkpointing).
- [ ] **Threads then GPU** - `rayon` for CPU fan-out, then a CUDA/HIP walk
      kernel (`nakamoto-gpu`).

## License

MIT, same as the parent project.
