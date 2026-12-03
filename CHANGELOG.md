# Changelog

All notable changes to Project Nakamoto are recorded here. The format is
loosely based on [Keep a Changelog](https://keepachangelog.com/).

## [0.2.0] — 2026-12-03 — Phase 1: Structural analysis

### Added
- `nakamoto/analysis/factoring.py`: Miller–Rabin primality, trial division,
  Brent's rho, Pollard `p−1`, and a budgeted `factorize` driver.
- `nakamoto/analysis/structure.py`: trace of Frobenius, Hasse check, order
  primality/factorization, and anomalous / supersingular / embedding-degree
  screening with a single `analyze()` verdict.
- CLI `analyze` subcommand.
- 10 new tests (factoring + structure), suite now at 48.
- Dev log 0002 (Day 1).

### Findings
- secp256k1: order confirmed prime; not anomalous; not supersingular;
  embedding degree > 200. No structural weakness — generic `√n` wall stands.
- qsecp1024k1 (provisional): `p`, `b`, `n`, `Q` validate; `G` has an isolated
  transcription error (not on curve). Order tests prime and consistent with
  the Hasse bound.

## [0.1.0] — 2026-12-03 — Phase 0: Foundation

### Added
- Dependency-free finite-field arithmetic (`F_p` inverse, Tonelli–Shanks
  square roots).
- Short-Weierstrass elliptic-curve group law and scalar multiplication.
- Challenge parameters as JSON data (`data/secp256k1.json`,
  `data/qsecp1024k1.json`).
- Generic ECDLP attacks: baby-step giant-step, Pollard's rho, Pohlig–Hellman.
- Feasibility / cost model (`nakamoto.analysis`).
- CLI: `list`, `verify`, `estimate`, `solve` (`python -m nakamoto`).
- Standalone validators (`scripts/verify_points.py`, `scripts/estimate_all.py`).
- Documentation: challenge statement, mathematics, approach, feasibility, and
  the first dev-log entry.
- GitHub Actions CI across Python 3.11–3.13; 38-test suite.

### Verified
- secp256k1: generator on curve, target `Q` on curve, and `n·G = O`.

### Known / open
- qsecp1024k1 parameters are transcribed from the challenge image and flagged
  `source_verified: false`; re-verification is the first Phase-1 task.

### Fixed
- Pollard's rho now reseeds its walk partition on each restart, fixing a
  failure to recover certain logs on very small groups.
