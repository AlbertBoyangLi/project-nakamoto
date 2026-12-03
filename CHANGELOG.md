# Changelog

All notable changes to Project Nakamoto are recorded here. The format is
loosely based on [Keep a Changelog](https://keepachangelog.com/).

## [0.3.4] - 2026-12-03 - Rho walk over the fixed-limb curve

### Added
- `ec256::add_affine`: affine point addition over the fixed-limb field, the
  operation a Pollard-rho step performs. Parity-tested against the reference
  curve (Rust suite now 17 tests).
- `walkbench` CLI: measures the single-core rho walk rate (about 55,000 steps/s)
  and what it implies for the 2^128 expected steps on secp256k1.
- README and benchmarks: the walk rate and its feasibility consequence.

## [0.3.3] - 2026-12-03 - Fast curve, more README tables

### Added
- `nakamoto-core/src/ec256.rs`: secp256k1 group law over the fixed-limb field
  (Jacobian scalar multiplication). A full `k*G` is about 617x faster than the
  big-integer reference curve, checked against it by three parity tests
  (`ec256_parity.rs`). New `curvebench` CLI. Rust suite now 16 tests.
- README: command-reference table, algorithms table (with time and space
  cost), curves table, and a field/scalar performance table.
- benchmarks.md: measured Rust engine section.

### Changed
- Status dashboard: Phase 2 at 50%, 16 Rust tests.

## [0.3.2] - 2026-12-03 - Fixed-limb field + more visuals + CI

### Added
- `nakamoto-core/src/fp256.rs`: fixed-limb `[u64; 4]` secp256k1 field with
  pseudo-Mersenne reduction. **65.3M mul/s vs 77k/s biguint = 845x faster**,
  validated by 6 parity tests (`tests/fp256_parity.rs`). New `fieldbench` CLI.
  Rust suite now **13 tests**.
- `scripts/animate_bsgs.py` → `docs/img/bsgs.gif`: baby-step giant-step
  meet-in-the-middle animation (from real points).
- Pohlig-Hellman CRT diagram (Mermaid) in `docs/mathematics.md`.
- CI: dedicated Rust job (`cargo fmt --check`, `clippy -D warnings`, parity
  tests, `fieldbench`); Python job adds `count`.
- `Makefile` (test / verify / analyze / bench / rust-test / visuals) and
  `.editorconfig`.

### Changed
- Build-status dashboard: Phase 2 → 40%, Rust tests → 13.
- Rust code formatted (`cargo fmt`) and clippy-clean.

## [0.3.1] - 2026-12-03 - Phase 2 scaffold + richer README

### Added
- `nakamoto-core/`: a **dependency-free Rust** engine scaffold - own
  arbitrary-precision integer (`biguint.rs`), `F_p` arithmetic, affine group
  law, Jacobian scalar multiplication, and Pollard's rho. Builds and tests
  offline; **7 parity tests pass** (G on curve, 2G SEC2 known-answer, n·G = O,
  rho recovers a known log, divmod round-trip). CLI: `selftest | demo | bench`.
- `scripts/terminal_cast.py` + `docs/img/terminal.gif`: animated CLI demo.
- `scripts/animate.py` + `docs/img/{banner.svg,rho_walk.gif,dp_search.gif}`:
  animated README visuals produced from the real algorithms.
- README rebuilt: animated banner, terminal + attack GIFs, tech-stack logo
  badges, feature grid, inline Mermaid pipeline, cost table.
- More visuals: animated group-law (chord-and-tangent) GIF
  (`scripts/animate_grouplaw.py`), animated √n "wall" of attack cost
  (`scripts/animate_wall.py`), and an animated SVG build-status dashboard
  (`docs/img/status.svg`).
- `ROADMAP.md` (status board + Mermaid timeline + milestone checklists) and
  `docs/gallery.md` (index of every visual with reproduction commands).

## [0.3.0] - 2026-12-03 - Phase 1: Full attack & analysis engine

### Added
- `nakamoto/ec/encoding.py`: SEC1 compressed/uncompressed point (de)coding.
- `nakamoto/ec/batch_inverse.py`: Montgomery's-trick batched modular inversion.
- `nakamoto/attacks/negation_map.py`: Pollard's rho with the `√2` negation-map
  speed-up and Brent cycle detection.
- `nakamoto/attacks/dp_parallel.py`: multiprocess distinguished-points runner
  with a shared step table and on-disk checkpointing.
- `nakamoto/analysis/ecm.py`: Lenstra's elliptic-curve factorization, wired
  into `factorize` as the medium-factor stage.
- `nakamoto/analysis/point_counting.py`: Shanks-Mestre independent `#E` count
  (cross-checked vs. naive count and every practice order; refuses >50-bit
  fields and points to SEA).
- `scripts/recover_generator.py`: lift-based generator repair (used on
  qsecp1024k1).
- CLI: `count`; `solve --method {rho,neg,dp,pdp}` with `--processes`.
- 44 new tests (encoding, batch inverse, negation map, ECM, point counting,
  parallel DP, 1024-bit validation). Suite now at **103**.
- Rich README: animated SVG banner, animated GIFs of the ρ-walk and the
  distinguished-points search (`scripts/animate.py`), tech-stack logo badges,
  feature grid, and an inline Mermaid pipeline.

### Verified
- qsecp1024k1 generator repaired and validated by `n·G = O` (first 1024-bit
  scalar multiplication); both challenge curves screen structurally clean.
- Independent point counting reproduces every practice-curve order from first
  principles.

## [0.2.0] - 2026-12-03 - Phase 1: Structural analysis + scaling engine

### Added
- `nakamoto/analysis/factoring.py`: Miller-Rabin primality, trial division,
  Brent's rho, Pollard `p−1`, and a budgeted `factorize` driver.
- `nakamoto/analysis/structure.py`: trace of Frobenius, Hasse check, order
  primality/factorization, and anomalous / supersingular / embedding-degree
  screening with a single `analyze()` verdict.
- `nakamoto/attacks/distinguished_points.py`: van Oorschot-Wiener parallel
  collision search (distinguished points) - a correct single-process engine
  that recovers real logs.
- `nakamoto/ec/montgomery.py`: Montgomery-reduction reference, test-locked to
  ordinary modular arithmetic on both challenge fields.
- `scripts/gen_practice_curves.py` + `data/practice/`: auto-generated
  prime-order `y²=x³+7` curves (with known `d`) for demos and benchmarks.
- `benchmarks/`: `bench_rho_scaling.py`, `bench_field.py`, `plot_scaling.py`
  with committed results and a scaling chart (`docs/img/rho_scaling.png`).
- Docs: `architecture.md` (Mermaid diagrams), `benchmarks.md`, `resources.md`
  (hardware + budget), `acceleration.md` (fast-arithmetic roadmap).
- CLI: `analyze` subcommand; `solve --method dp` and `--method rho`;
  `list --practice`.
- 20 new tests (factoring, structure, Montgomery, distinguished points), suite
  now at **58**.
- Dev log 0002 (Day 1).

### Measured
- Collision-search cost confirmed `∝ √n` (flat ratio ≈3.0 across 2^11…2^21).
- Pure-Python throughput ≈27,000 group ops/s/core on secp256k1.

### Fixed / verified
- `scripts/recover_generator.py`: repaired the qsecp1024k1 generator (its `Gy`
  was truncated by one nibble) by lifting the trusted `Gx` through the curve
  equation and validating with `n·G = O` - the first full 1024-bit scalar
  multiplication. qsecp1024k1 now passes `verify --check-order` and is flagged
  `source_verified: true` (even-`y` root; sign to reconcile with source).
- Both challenge curves now screen structurally clean.

### Findings
- secp256k1: order confirmed prime; not anomalous; not supersingular;
  embedding degree > 200. No structural weakness - generic `√n` wall stands.
- qsecp1024k1 (provisional): `p`, `b`, `n`, `Q` validate; `G` has an isolated
  transcription error (not on curve). Order tests prime and consistent with
  the Hasse bound.

## [0.1.0] - 2026-12-03 - Phase 0: Foundation

### Added
- Dependency-free finite-field arithmetic (`F_p` inverse, Tonelli-Shanks
  square roots).
- Short-Weierstrass elliptic-curve group law and scalar multiplication.
- Challenge parameters as JSON data (`data/secp256k1.json`,
  `data/qsecp1024k1.json`).
- Generic ECDLP attacks: baby-step giant-step, Pollard's rho, Pohlig-Hellman.
- Feasibility / cost model (`nakamoto.analysis`).
- CLI: `list`, `verify`, `estimate`, `solve` (`python -m nakamoto`).
- Standalone validators (`scripts/verify_points.py`, `scripts/estimate_all.py`).
- Documentation: challenge statement, mathematics, approach, feasibility, and
  the first dev-log entry.
- GitHub Actions CI across Python 3.11-3.13; 38-test suite.

### Verified
- secp256k1: generator on curve, target `Q` on curve, and `n·G = O`.

### Known / open
- qsecp1024k1 parameters are transcribed from the challenge image and flagged
  `source_verified: false`; re-verification is the first Phase-1 task.

### Fixed
- Pollard's rho now reseeds its walk partition on each restart, fixing a
  failure to recover certain logs on very small groups.
