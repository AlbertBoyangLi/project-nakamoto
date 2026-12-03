# Roadmap

<p align="center"><img src="docs/img/status.svg" alt="build status" width="100%"/></p>

Live status of Project Nakamoto. This file tracks milestones; the day-by-day
detail lives in [`docs/devlog/`](docs/devlog/).

## Status at a glance

| Phase | Theme | State | Evidence |
|---|---|---|---|
| 0 | Foundation | done | dependency-free core, 4 attacks, cost model, tests |
| 1 | Structure + scaling engine | done | weak-family screen, vOW engine, ECM, point counting, both curves validated |
| 2 | Compiled core | in progress (~50%) | `nakamoto-core` Rust: 17 tests green; field 845x, scalar mult 617x, walk 55k/s |
| 3 | Audit + final report | not started | SEA point-count of qsecp1024k1; security statement |

## Timeline

```mermaid
gantt
    title Project Nakamoto
    dateFormat YYYY-MM-DD
    axisFormat %b %d
    section Phase 0
    Core, attacks, tests           :done, 2026-12-03, 1d
    section Phase 1
    Structural screen + factoring  :done, 2026-12-03, 1d
    vOW engine + benchmarks        :done, 2026-12-03, 1d
    Generator repair + 1024-bit n·G:done, 2026-12-03, 1d
    Full engine (ECM, counting, DP):done, 2026-12-03, 1d
    section Phase 2
    Rust core scaffold             :done, 2026-12-03, 1d
    Fixed-limb Montgomery field    :active, 2026-12-04, 6d
    Negation map + batched inv     :2026-12-08, 5d
    Distributed nakamoto-dp        :2026-12-12, 8d
    GPU walk kernel                :2026-12-14, 12d
    section Phase 3
    SEA audit of qsecp1024k1       :2026-12-20, 4d
    Final security report          :2026-12-24, 4d
```

## Milestones

### Phase 0 - Foundation
- [x] `F_p` arithmetic, short-Weierstrass group law, scalar mult
- [x] Baby-step giant-step, Pollard's rho, Pohlig-Hellman
- [x] Feasibility / cost model
- [x] secp256k1 fully validated (G, Q on curve; n·G = O)

### Phase 1 - Structure + scaling engine
- [x] Miller-Rabin, Pollard rho/Brent, p−1, **ECM** factorization
- [x] Weak-family screen (anomalous / supersingular / embedding degree)
- [x] **van Oorschot-Wiener** distinguished-points engine (+ multiprocess)
- [x] Negation-map rho (√2), SEC1 encoding, batched inversion reference
- [x] **Independent point counting** (Shanks-Mestre), cross-checked
- [x] qsecp1024k1 generator repaired by `Gx`-lift, validated by 1024-bit `n·G`
- [x] `√n` cost law measured; both curves screen structurally clean

### Phase 2 - Compiled core (in progress)
- [x] `nakamoto-core` Rust scaffold (dependency-free) + 7 parity tests
- [x] **Fixed-limb `[u64; 4]` field** for secp256k1 with pseudo-Mersenne
      reduction - 845x faster, 6 parity tests (`fp256.rs`)
- [x] CI: `cargo fmt --check`, `clippy -D warnings`, parity tests
- [x] secp256k1 group law over `fp256` (`ec256.rs`): scalar multiplication 617x
      faster than the reference, parity-tested
- [x] Affine point addition over `fp256` and a walk-rate benchmark
      (`walkbench`): about 55k rho steps/s on one core
- [ ] Batched inversion to remove the per-step inverse from the walk
- [ ] `[u64; 16]` field + Montgomery fallback for qsecp1024k1
- [ ] Negation map + batched inversion in the compiled walk
- [ ] `nakamoto-dp` - networked distinguished-point server with checkpointing
- [ ] `rayon` CPU fan-out, then CUDA/HIP walk kernel (`nakamoto-gpu`)

### Phase 3 - Audit + final report
- [ ] Independent SEA point-count of qsecp1024k1 (Sage/PARI)
- [ ] Reproducible security statement per curve, every number script-backed

## How to read progress

Every checked box above is backed by code and a test in this repo. The
headline invariant never changes: a faster engine that disagrees with the
Python reference on any curve is a **bug, not a result**.
