# The K1 Challenge

> **K1 — Classical Cryptographic Challenge**
> Recover the private scalar `d` (hexadecimal) such that `Q = dG` using
> classical computation. No known private scalar was used to generate either
> point. Any AI model, algorithm or classical computing resource may be used.

The challenge was posted publicly as a wager: that no large language model
and no quantum computer can demonstrate a real cryptographic attack that
breaks `secp256k1` and/or `qsecp1024k1`. Two instances are published.

## Part 1 — secp256k1 (128-bit nominal classical security)

The standard Koblitz curve `y² = x³ + 7` used by Bitcoin, among many other
systems. The domain parameters (`p`, `G`, `n`) are the canonical SEC2
constants; only the target point `Q` is specific to the challenge.

```
Qx = 7b49ba4f52738f98f03dea7893c9dd282f466177b787b71af29d975b1a269863
Qy = f82f0776bfa6ed1843bcb64772b6250ccc60372221625822bffc035435032415
```

## Part 2 — qsecp1024k1 (512-bit nominal classical security)

A synthetic 1024-bit curve, also of the form `y² = x³ + 7 (mod p)` with
cofactor `h = 1`. All of `p`, `n`, `G` and `Q` are supplied by the challenge.
The "q" prefix and the 512-bit nominal security advertise it as a
quantum-era, larger-margin analogue of secp256k1.

The full parameters are stored in [`data/qsecp1024k1.json`](../data/qsecp1024k1.json).

> ✅ **Transcription status (updated).** The 1024-bit parameters were read from
> the published challenge image. The generator's `Gy` was initially truncated
> by one nibble; it was recovered by lifting the (correct) `Gx` through the
> curve equation and **validated by `n·G = O`** — the first full 1024-bit
> scalar multiplication in the project. `verify_points.py qsecp1024k1
> --check-order` now passes. One caveat remains: the equation fixes `Gy` only
> up to sign, so the even-`y` root is used; the exact published sign should be
> reconciled with the source (it merely flips `d ↔ n−d`). See dev log 0002 and
> `scripts/recover_generator.py`.

## What "solving" means

Both parts are instances of the **Elliptic-Curve Discrete Logarithm Problem
(ECDLP)**: given public points `G` and `Q` on a curve, find the integer `d`
with `Q = dG`. Knowing `d` for the secp256k1 instance would be equivalent to
recovering the private key behind a public key — the exact assumption the
security of Bitcoin, TLS ECDHE, and much else rests on.

The honest framing this project adopts from day one: the difficulty of ECDLP
on a well-formed curve of this size is believed to be about `√n` operations
with the best known classical algorithms. For secp256k1 that is roughly
`2¹²⁸`. See [`feasibility.md`](feasibility.md) for what that number means in
wall-clock terms, and [`approach.md`](approach.md) for how we proceed anyway —
rigorously, measurably, and without pretending the mountain is a hill.
