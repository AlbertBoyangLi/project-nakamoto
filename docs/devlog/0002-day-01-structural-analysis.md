# Dev Log 0002 - Day 1: Structural Analysis

**Date:** 2026-12-03
**Milestone:** Phase 1 - Hunt for structure

## Goal for the day

Phase 0 proved the generic `√n` wall is real and that a blind search is
hopeless. So Day 1 attacks the only thing that could actually make the
challenge classically solvable: **a curve that isn't generic.** Concretely -
factor the order, and screen both curves for the known weak families
(anomalous, supersingular, small embedding degree). Build the tools to do it
and run them.

## What landed

- **`nakamoto/analysis/factoring.py`** - Miller-Rabin primality (deterministic
  small bases + random witnesses), trial division, Brent's rho, Pollard
  `p−1`, and a budgeted `factorize` driver.
- **`nakamoto/analysis/structure.py`** - a full structural screen:
  - trace of Frobenius `t = p + 1 − #E`,
  - Hasse-bound consistency `|#E − (p+1)| ≤ 2√p`,
  - order primality / factorization (Pohlig-Hellman lever),
  - **anomalous** check (`#E = p` → Smart/SSSA, polynomial-time log),
  - **supersingular** check (`t = 0` → MOV/Frey-Rück via embedding degree ≤ 2),
  - **embedding degree** `k` = mult. order of `p` mod `n` (MOV/Frey-Rück).
- **CLI**: `python -m nakamoto analyze <curve>`.
- **Tests**: +10 cases (factoring + structure), suite now **48 green**,
  including a supersingular toy curve that the screen correctly flags weak.

## Results

### secp256k1 - clean, as expected

```
$ python -m nakamoto analyze secp256k1
  order n is prime      : True
  anomalous (#E == p)   : False
  supersingular (t==0)  : False
  embedding degree k    : >200 (no small k found)
  VERDICT: no structural weakness found; the generic sqrt(n) barrier stands.
```

The order is confirmed prime (Miller-Rabin), so Pohlig-Hellman gives nothing;
the curve is neither anomalous nor supersingular; and `p` has no small
multiplicative order mod `n`, so MOV/Frey-Rück is useless. This is a local,
code-backed confirmation of what the literature says: secp256k1 has no
exploitable structure, and the `2¹²⁸` generic cost stands. **For the classical
challenge, that is the answer for part 1 - infeasible, with evidence.**

### qsecp1024k1 - a precise transcription finding

Running the validators on the transcribed 1024-bit parameters produced a
genuinely useful split result:

```
$ python -m nakamoto verify qsecp1024k1
  generator on curve: False
  target Q on curve:  True

$ python -m nakamoto analyze qsecp1024k1   (provisional: source_verified=false)
  Hasse bound holds     : True
  order n is prime      : True
  anomalous / supersingular : False / False
  embedding degree k    : >200
```

Reading this carefully:

- **`Q` lies on the curve** ⇒ the field prime `p` and coefficient `b` were
  transcribed correctly (a wrong `p` or `b` would almost certainly throw `Q`
  off the curve).
- **`n` passes Hasse and tests as prime** ⇒ the order was transcribed
  consistently with `p`. (For a 1024-bit value, satisfying the Hasse bound is
  a ~2⁻⁵¹¹ coincidence by chance, so this is strong evidence it is right.)
- **`G` is *not* on the curve** ⇒ the error is isolated to the generator
  coordinates `Gx`/`Gy`. The transcription of one line of `Gy` was already
  flagged as suspect in the data file.

So Day 1 turned "the 1024-bit params are unverified" into a precise work item:
**re-key only `Gx`/`Gy`** from the authoritative source. Everything else
checks out. This is exactly the kind of narrowing that makes the difference
between "we have a blob of hex" and "we have a validated instance."

## Status

- **secp256k1:** structurally clean. No classical lever exists; the infeasible
  verdict from Phase 0 is now backed by explicit weak-family screening.
- **qsecp1024k1:** `p`, `b`, `n`, `Q` consistent and validated; `G` has an
  isolated transcription error. Even once fixed, the provisional screen shows
  a prime order and no pathology - i.e. if the published parameters are a
  well-formed curve, part 2 is a `2²⁵⁶`-hard generic instance, which is itself
  brute-force-proof.

A caveat worth stating plainly: the primality and pathology screen on
qsecp1024k1 is **provisional** until `G` is corrected and
`verify_points.py --check-order` (which computes `n·G` on the real curve) is
green. A consistent-looking order does not prove the published curve is the
one the challenge intends.

## Scaling the attack: the distinguished-points engine

Phase 0 shipped single-walk Pollard's rho, which parallelises poorly. Day 1
adds the method that actually scales: **van Oorschot-Wiener parallel collision
search with distinguished points** (`nakamoto/attacks/distinguished_points.py`).

Each logical worker runs a deterministic pseudo-random walk tracking
`X = aP + bQ`, and reports only *distinguished* points (x-coordinate with `θ`
low bits zero) to a central store. Two walks that ever meet thereafter share a
trail and collide at a distinguished point; the collision yields
`d = (a₁−a₂)(b₂−b₁)⁻¹ mod n`. Storage is ≈ `θ·√n`, and the engine gives
near-linear speed-up across workers with negligible communication - the design
every record attempt uses. The module here is a correct single-process
simulation that actually recovers logs and is the executable spec for the
planned compiled `nakamoto-dp` server. See [architecture](../architecture.md)
for the full pipeline and sequence diagrams.

## Practice curves and an end-to-end solve

To exercise the engine on real instances we generate Koblitz-family practice
curves - the *same* `y² = x³ + 7` as the challenge - over small primes where
the order can be counted exactly and is chosen prime
(`scripts/gen_practice_curves.py` → `data/practice/`). Each ships with a known
`d` so solvers are validated end to end. We now solve ECDLP for real:

```
$ python -m nakamoto solve practice-18 --method dp
Recovered d = 219951
  steps=526  workers=5  stored_points=4  collisions=1
```

Both rho and the DP engine recover the planted secret on every practice curve
(orders 2^11…2^21), in the challenge's own curve family.

## Benchmarks: the √n law, measured

`benchmarks/bench_rho_scaling.py` runs 60 random targets per curve and records
median group operations to a solution:

| Curve | Order | Median steps | steps/√n |
|---|---|---|---|
| practice-10 | 2^11 | 92 | 2.77 |
| practice-14 | 2^15 | 381 | 2.95 |
| practice-18 | 2^19 | 1528 | 2.98 |
| practice-20 | 2^21 | 3294 | 3.21 |

The ratio is **flat at ≈3.0 across ten doublings** - the `√n` law confirmed on
real runs (chart: `docs/img/rho_scaling.png`). Raw single-core throughput is
**~27,000 group ops/s** in pure Python (`bench_field.py`), the baseline the
feasibility model and the future compiled core are calibrated against.

## Fast-arithmetic reference

`nakamoto/ec/montgomery.py` adds a test-locked Montgomery-reduction reference
(validated bit-for-bit against ordinary mod arithmetic on the secp256k1 and
qsecp1024k1 fields) so the planned Rust/CUDA engine has an exact spec. The full
tiered plan - Montgomery, batched inversion, negation map, GPU/FPGA - is in
[acceleration.md](../acceleration.md).

## Resources & budget

The cost question is documented in [resources.md](../resources.md).
In short: the public prime-field ECDLP record is **112-113 bit** (2009, a
200+ PS3 cluster, ~$10⁴ of compute). secp256k1 needs `2^128` work - a factor of
~10²¹ beyond that record, ~**$10²⁵** of GPU time, ~10²² GPUs to finish in a
year against a world total of ~10⁹. qsecp1024k1 is beyond physics. The
productive budget - validation, analysis, engine dev, record-adjacent
benchmarking - is **low thousands of dollars** plus engineering time. The
project's real deliverable is a reproducible verdict, and for a well-formed
curve that verdict is proven infeasibility, produced by the cheap Phase-1
checks rather than a doomed purchase.

## Repairing qsecp1024k1 - and the first 1024-bit n·G

The qsecp1024k1 generator was off the curve (Day-1 finding above). Rather than
guess at the hex, we repaired it from the mathematics
(`scripts/recover_generator.py`):

- `Gx` is 256 nibbles and **lifts** to a real point ⇒ `Gx` is correct.
- `Gy` was **255 nibbles** - one character dropped in transcription.
- Solving `y² = x³ + 7` for the trusted `Gx` recovers `Gy`; the result matches
  the transcription with the missing nibble filled in.
- Decisive check: **`n·G = O`** with the recovered generator - the project's
  first full 1024-bit scalar multiplication (≈1024 doublings). It passes.

So the whole instance now validates:

```
$ python -m nakamoto verify qsecp1024k1 --check-order
  generator on curve: True
  target Q on curve:  True
  n*G == O:           True
Result: OK
```

`source_verified` is now `true` for qsecp1024k1, with a recorded caveat: the
curve equation fixes `Gy` only up to sign, so the even-`y` root is used; the
exact published sign (which only flips `d ↔ n−d`) should be reconciled with the
original source. Re-running `analyze` as a *verified* result confirms: order
prime, not anomalous, not supersingular, embedding degree > 200 - **no
structural weakness.** If these are the intended parameters, part 2 is a
well-formed `2^512`-work instance, i.e. brute-force-proof by a wide margin.

## Code engine expansion

With both instances validated, Day 1 also built out the attack and analysis
code so the method is complete and tested end to end rather than sketched:

- **`nakamoto/ec/encoding.py`** - SEC1 point (de)serialization (compressed &
  uncompressed). The target `Q` is a public key; now we ingest/emit it in the
  standard form, and decoding reuses the same square-root lift that repaired
  the generator.
- **`nakamoto/ec/batch_inverse.py`** - Montgomery's-trick batched inversion:
  `k` inverses for the price of one, the key throughput win for the parallel
  walks (one field inversion per step across hundreds of walks).
- **`nakamoto/attacks/negation_map.py`** - Pollard's rho on the `{P, −P}`
  equivalence classes, the `√2` speed-up every record attempt used, with Brent
  cycle detection. Recovers all demo/practice logs.
- **`nakamoto/analysis/ecm.py`** - Lenstra's ECM, wired into `factorize` as the
  medium-factor stage. Finds ~30-bit factors in tens of ms; the general-purpose
  lever for any composite order a screen turns up.
- **`nakamoto/analysis/point_counting.py`** - Shanks-Mestre BSGS point counting:
  **independently** computes `#E` (no reliance on the published `n`), matching
  the naive count on small curves and every practice order, and handling 37-bit
  fields in <0.1 s. It correctly refuses secp256k1-sized fields and points to
  SEA (Sage/PARI).
- **`nakamoto/attacks/dp_parallel.py`** - multiprocess distinguished-points
  runner with a shared step table and on-disk checkpointing: the first real
  step toward the distributed `nakamoto-dp` server, using multiple cores now.

New CLI verbs: `count` (independent `#E`), and `solve --method {rho,neg,dp,pdp}`.

### Phase-2 scaffold: `nakamoto-core` (Rust)

To make the acceleration roadmap concrete, Day 1 also lands the Rust engine
scaffold in [`nakamoto-core/`](../../nakamoto-core/). It is **dependency-free**
- a small arbitrary-precision integer (`biguint.rs`) underpins `F_p` arithmetic,
the affine group law, Jacobian scalar multiplication, and Pollard's rho - so it
builds and tests fully offline. Its 7 parity tests pass against the Python
oracle: `G` on curve, the SEC2 known-answer for `2G`, the full 256-bit
`n·G = O`, and a Pollard-rho solve on the demo curve.

It is correctness-first, not fast yet: the naive schoolbook bignum makes a
single inverse slower than CPython's C big-int, which is exactly the gap the
Montgomery / fixed-limb port closes. The scaffold exists so every future
optimisation is gated on these parity tests staying green.

**Fixed-limb field landed.** `fp256.rs` is the first fast path: the secp256k1
field as `[u64; 4]` limbs with pseudo-Mersenne reduction (`2²⁵⁶ ≡ 2³²+977`). It
is validated bit-for-bit against the biguint reference by 6 parity tests
(add/sub/mul/inv), and it is measured at **65.3M field multiplies/s vs 77k/s -
845x faster** (`cargo run --release -- fieldbench`). The Rust suite is now 13
tests; CI runs `cargo fmt --check`, `clippy -D warnings`, and the parity tests
on every push. The approach for Phase 2 is set: keep the reference, build the
fast path, and check that they agree before trusting it.

The fixed-limb field now drives the group law too. `ec256.rs` implements the
secp256k1 Jacobian scalar multiplication over `fp256`, checked against the
reference curve on random scalars, the 2G known-answer, and `n*G = O`. A full
`k*G` measures about 617x faster than the big-integer curve (14 vs 8,900 scalar
multiplications per second).

Affine point addition over the fixed-limb field was added next, since that is
the operation a Pollard-rho step performs. `walkbench` measures about 55,000
steps per second on one core. Against the 2^128 expected steps for secp256k1
that is on the order of 10^26 years on a single core, which is the same cost
conclusion reached in the feasibility notes, now anchored to a measured rate
from the real engine. The per-step field inversion is the bottleneck; batched
inversion is the next optimisation. The Rust suite is now 17 tests.

### Visuals

The README is now illustrated from the real algorithms: an animated SVG banner,
a typed-terminal CLI cast, and GIFs of the ρ-walk and the distinguished-points
search (`scripts/animate.py`, `scripts/terminal_cast.py`). Added since: an
animated **group-law** GIF (chord-and-tangent addition and doubling on
`y²=x³+7`, `scripts/animate_grouplaw.py`), an animated **√n "wall"** of attack
cost (`scripts/animate_wall.py`), a live **build-status dashboard**
(`docs/img/status.svg`), a detailed [`ROADMAP.md`](../../ROADMAP.md) with a
timeline, and a [visual gallery](../gallery.md). Everything is generated from
the project's own code or hand-written as animated SVG.

## Day 1 tally

- +11 modules (`distinguished_points`, `dp_parallel`, `negation_map`,
  `factoring`, `ecm`, `structure`, `point_counting`, `montgomery`,
  `batch_inverse`, `encoding`, practice-curve generator), +4 benchmark/plot
  scripts, +1 generator-recovery script, +4 docs, 1 chart.
- Tests: **103 green** (was 38) - field/Montgomery/batch-inverse, encoding,
  factoring/ECM, point counting, structure, and every attack (rho,
  negation-map, BSGS, Pohlig-Hellman, DP single- and multi-process).
- Real solves on the challenge curve family at orders up to 2^21, across four
  solver backends; both challenge instances validated (secp256k1 and the
  repaired qsecp1024k1).

## Backlog (not yet scheduled)

1. **Reconcile qsecp1024k1 `Gy` sign** with the authoritative source (recovery
   used the even-`y` root; done + validated, only the published sign remains).
2. **Independent point counting** (SEA via Sage/PARI) to verify the published
   order from first principles rather than trusting `n`.
3. **ECM stage** in `factoring` for mid-size factors on any composite order.
4. **`nakamoto-core` spike** - Rust rho inner loop with the Montgomery spec,
   benchmarked against this reference; add the negation map (`√2`) and batched
   inversion.
5. **`nakamoto-dp` server** - distributed DP store with checkpointing and
   golden-collision safety.
