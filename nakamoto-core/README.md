# nakamoto-core

The Rust engine for [Project Nakamoto](../README.md). The parent repository is
a dependency-free reference in Python; this crate is where that reference is
reimplemented for speed. It is dependency-free as well: a small
arbitrary-precision integer in `src/biguint.rs` backs the field and curve
arithmetic, so the crate builds and tests without network access.

The intent is correctness before speed. Every path has a test that compares it
to the Python reference, and the optimised paths (fixed-limb arithmetic, the
negation map, distinguished points, threads, GPU) are only added once those
tests pass. A faster path that disagrees with the reference on any curve is
treated as a bug.

## Requirements

- Rust 1.70 or newer (`rustup` recommended).
- No internet access needed; the crate has no dependencies.

## Build, test, run

```bash
cd nakamoto-core

cargo test --release                # 13 parity tests against the Python reference
cargo run  --release -- selftest    # validate secp256k1
cargo run  --release -- demo        # solve a tiny curve with Pollard's rho
cargo run  --release -- bench 3     # group-op throughput (biguint path)
cargo run  --release -- fieldbench  # biguint vs fixed-limb field multiply
```

Output as shipped:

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

## Fixed-limb field

`src/biguint.rs` is a plain schoolbook big-integer, used as the reference.
`src/fp256.rs` is the fast path for secp256k1: `[u64; 4]` limbs with
pseudo-Mersenne reduction (`2^256 = 2^32 + 977 mod p`). It is checked bit-for-bit
against the reference by six parity tests, and it runs field multiplication
about 845 times faster:

```text
$ cargo run --release -- fieldbench
secp256k1 field multiply - biguint reference vs fixed-limb fp256:
  biguint  mul :          77,281 ops/s
  fp256    mul :      65,307,049 ops/s
  speed-up     :           845.1x
```

Still to do: use `fp256` in the curve and rho hot loop, add the negation map
and batched inversion, and multithread the distinguished-points search.

## Layout

```
src/
  biguint.rs  arbitrary-precision unsigned integer (reference)
  fp256.rs    fixed-limb [u64;4] secp256k1 field, pseudo-Mersenne reduction
  field.rs    F_p arithmetic (add/sub/mul/inv/sqrt), mirrors field.py
  curve.rs    group law (affine) + Jacobian scalar mul + lift_x, mirrors curve.py
  params.rs   secp256k1 constants + K1 target; demo curve
  rho.rs      r-adding Pollard's rho (Floyd), mirrors pollard_rho.py
  main.rs     CLI: selftest | demo | bench | fieldbench
tests/
  reference.rs     7 tests (G on curve, 2G known-answer, n*G=O, rho solve, ...)
  fp256_parity.rs  6 tests: fixed-limb field equals biguint field
```

## Remaining work

Each item keeps the parity tests green. Target rates are in
[../docs/acceleration.md](../docs/acceleration.md).

- [x] Fixed-limb secp256k1 field (`fp256.rs`), pseudo-Mersenne reduction, 845x
      faster, parity-tested. Next: `[u64; 16]` for qsecp1024k1.
- [ ] Use `fp256` in the curve and rho hot loop.
- [ ] Montgomery multiplication as the general-modulus fallback for qsecp1024k1.
- [ ] Batched inversion (Montgomery's trick) across parallel walks.
- [ ] Negation map, walking on `{P, -P}` classes, with fruitless-cycle escapes.
- [ ] Distinguished points, then a networked server (`nakamoto-dp`).
- [ ] Threads (`rayon`), then a CUDA/HIP walk kernel (`nakamoto-gpu`).

## License

MIT, same as the parent project.
