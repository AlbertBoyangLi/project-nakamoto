# Dev Log 0001 - Day 0: Bootstrapping

**Date:** 2026-12-03
**Milestone:** Phase 0 - Foundation

## Goal for the day

Stand up a correct, dependency-free toolkit so that every later claim is
reproducible: curve arithmetic, parameter loading, the three generic ECDLP
attacks, a validator, and an honest cost model.

## What landed

- **Field & curve math** (`nakamoto/ec/`): `F_p` arithmetic with modular
  inverse and Tonelli–Shanks square roots; short-Weierstrass group law in
  affine coordinates; scalar multiplication by double-and-add.
- **Parameters as data** (`data/*.json`): secp256k1 with canonical SEC2
  constants plus the challenge target `Q`; qsecp1024k1 transcribed from the
  challenge image.
- **Attacks** (`nakamoto/attacks/`): baby-step giant-step, Pollard's rho,
  Pohlig–Hellman. All proven against known answers on small curves.
- **Analysis** (`nakamoto/analysis/`): Pollard-rho cost model and a
  human-readable feasibility report.
- **CLI + scripts**: `python -m nakamoto {list,verify,estimate,solve}` and
  `scripts/verify_points.py`.
- **Tests**: 38 cases, all green.

## Results

secp256k1 validates completely:

```
$ python -m nakamoto verify secp256k1 --check-order
  generator on curve: True
  target Q on curve:  True
  n*G == O:           True
Result: OK
```

The demo curve solves instantly with both BSGS and rho (`python -m nakamoto
solve --demo`), confirming the attack implementations are correct.

Feasibility model for secp256k1: ~2¹²⁷·⁸ expected rho steps, ~10¹⁵ years even
on a fantasy million-GPU swarm. The numbers are in `docs/feasibility.md`.

## Bug caught

Pollard's rho initially failed on one small secret (`d = 2`, order-19 curve).
Root cause: restarts reused the *same* walk partition (a hard-coded seed), so
a degenerate collision could never be escaped. Fixed by seeding the partition
per restart attempt. All 18 secrets on the demo curve now recover cleanly.

## Honest status

- secp256k1: generic classical attack is confirmed infeasible by the cost
  model; no structure sought yet.
- qsecp1024k1: parameters **not yet verified** (`source_verified: false`).
  `verify_points.py` will not be trusted on it until re-keyed.

## Next (Day 1 → Phase 1)

1. Re-transcribe qsecp1024k1 from the authoritative source; make
   `verify_points.py --check-order` pass. This requires computing `n·G` on a
   1024-bit curve - a good first stress test of the arithmetic.
2. Begin order analysis: Hasse-bound sanity check, trial division, and set up
   an ECM/`p−1` pass to screen for smooth factors.
3. Screen both curves for anomalous/supersingular/low-embedding-degree
   pathologies.
