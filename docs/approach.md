# Approach & Methodology

Project Nakamoto is run like a real cryptanalysis effort, not a lottery
ticket. The method is to exhaust the cheap, decisive checks first, build
correct and measured implementations of the generic attacks, and only then
scale the one attack that scales. Every step is reproducible and logged.

## Guiding principles

1. **Correctness before speed.** A fast wrong attack proves nothing. We start
   in pure Python, prove the algorithms on small curves with known answers,
   and keep that reference implementation as the oracle for any optimised
   version later.
2. **Measure, don't hope.** Every method ships with a benchmark and a cost
   estimate. We always know how many operations a run implies and what that
   costs in time.
3. **Attack the parameters, not just the problem.** The biggest realistic
   wins come from a curve that isn't generic. We check for that explicitly.
4. **Honesty in the open.** The dev log records what we tried, what it cost,
   and why it did or didn't work - including the dead ends.

## Phases

### Phase 0 - Foundation (this milestone)
- [x] Finite-field and curve arithmetic, dependency-free.
- [x] Load challenge parameters from `data/*.json`.
- [x] Validate secp256k1: `G` on curve, `Q` on curve, `n·G = O`. **Green.**
- [ ] Re-transcribe and validate the qsecp1024k1 parameters. **Open.**
- [x] Generic attacks (BSGS, Pollard's rho, Pohlig-Hellman) proven on small
      curves by the test suite.
- [x] Feasibility model turning group size into wall-clock time.

### Phase 1 - Structural analysis
The decisive, cheap phase.
- Factor the group order `n` as far as feasible (trial division, Pollard
  `p−1`, Pollard rho for integers, ECM). Any large smooth or composite factor
  changes everything via Pohlig-Hellman.
- Test for known curve pathologies: anomalous (`#E = p`), supersingular,
  small embedding degree (MOV/Frey-Rück), small-discriminant CM.
- Sanity-check provenance: do the points really lie on the stated curves; is
  the stated order consistent with the curve (Hasse bound, `n·G = O`).

**If Phase 1 finds structure, the challenge may be genuinely solvable and we
pivot the entire effort to exploit it. If it finds none, we have a precise,
defensible statement of infeasibility - which is itself a complete and honest
answer to the wager.**

### Phase 2 - Scaling the generic attack
Only meaningful as an engineering and benchmarking exercise on secp256k1, and
as the real method if a reduced subgroup appears on qsecp1024k1.
- Port the Pollard's rho core from Python to a compiled implementation
  (C/Rust) over fast field arithmetic (Montgomery/Barrett reduction).
- Add the **parallel distinguished-points** method of van Oorschot-Wiener:
  independent walks report only "distinguished" points to a central store,
  giving near-linear speed-up across cores and machines with negligible
  communication.
- GPU/FPGA batches of modular multiplications for the inner loop.
- Continuously fold measured throughput back into the feasibility model.

### Phase 3 - Reporting
- A reproducible write-up: parameters, checks, benchmarks, and the resulting
  security statement for each curve, with every number backed by a script in
  this repo.

## What this project will not do

- It will not fabricate a solution or a shortcut that the mathematics does
  not support.
- It will not claim secp256k1 is broken on the strength of a toy-curve
  success.
- It will not quietly drop the infeasibility result if that is where the
  evidence lands. A rigorous "this is why it can't be done classically" is a
  first-class outcome.

## Software we use

- **Python 3.11+** for the reference implementation and all tooling here.
- **pytest** for the test suite; **GitHub Actions** for CI on every push.
- Planned for later phases: a compiled rho core, `gmpy2`/GMP for big-integer
  speed, `sympy`/dedicated ECM for factoring, and multiprocessing/GPU for the
  parallel search. Each will be introduced in its own dev-log entry with
  before/after benchmarks.
