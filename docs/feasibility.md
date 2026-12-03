# Feasibility: What the Numbers Actually Say

This is the honest reckoning. The generic attacks in this repo cost about
`0.886·√n` group operations (Pollard's rho). Here is what that means for each
curve. Reproduce any figure with:

```bash
python -m nakamoto estimate secp256k1
python scripts/estimate_all.py
```

## secp256k1 - ~128-bit security

- Group order `n ≈ 2²⁵⁶`.
- Expected Pollard-rho steps: **≈ 2¹²⁷·⁸**.

| Hardware | Throughput | Expected time |
|---|---|---|
| One of our pure-Python cores | ~10⁴ op/s | ~10²⁷ years |
| One optimised CPU core | ~10⁷ op/s | ~10²⁴ years |
| A 128-core server | ~10⁷ op/s/core | ~10²¹ years |
| A hypothetical 1,000,000-GPU swarm | ~10⁹ op/s each | **~10¹⁵ years** |

For scale, the universe is about 1.4×10¹⁰ years old. Even the fantasy
million-GPU swarm overshoots it by roughly five million times. No amount of
ordinary engineering closes a gap like this; the `√n` lower bound in the
generic group model says there is no clever classical trick hiding in the
structure-free case.

**Conclusion for secp256k1 (classical, generic):** not solvable. Any credible
classical solution would require the curve to be non-generic in a way that
decades of public scrutiny have not found. Our Phase-1 checks re-test that
locally for completeness, but the prior is overwhelming.

## qsecp1024k1 - ~512-bit security

- Advertised order `n ≈ 2⁵¹²`.
- Expected Pollard-rho steps: **≈ 2²⁵⁶**.

This is the square of the secp256k1 difficulty. If the 1024-bit order is a
genuine, near-prime number, the instance is not solvable by any classical
means, full stop - `2²⁵⁶` is itself a brute-force-proof wall.

Therefore the *only* classically interesting outcome on this curve is a
**structural weakness**: a composite or smooth order, or a curve pathology.
That is exactly what Phase 1 is built to find or rule out. Until the
parameters are re-verified (`source_verified: false` today), even these
numbers are provisional.

## Where a real attack's effort should go

Given the above, pouring cycles into a blind rho search on the full groups is
not cryptanalysis - it is theatre. The defensible plan is:

1. **Verify parameters** (cheap, decisive).
2. **Factor / analyse the order** and screen for pathologies (cheap relative
   to any search, and the only thing that could make the challenge solvable).
3. Treat a clean result as a **proof of infeasibility** - a legitimate,
   complete answer to the wager - and say so plainly.

If, and only if, Phase 1 surfaces exploitable structure does scaling a search
(Phase 2) become worthwhile. This document will be updated with measured
throughput from the compiled core as that work lands.
