# Dev Log 0002 — Day 1: Structural Analysis

**Date:** 2026-12-03
**Milestone:** Phase 1 — Hunt for structure

## Goal for the day

Phase 0 proved the generic `√n` wall is real and that a blind search is
hopeless. So Day 1 attacks the only thing that could actually make the
challenge classically solvable: **a curve that isn't generic.** Concretely —
factor the order, and screen both curves for the known weak families
(anomalous, supersingular, small embedding degree). Build the tools to do it
and run them.

## What landed

- **`nakamoto/analysis/factoring.py`** — Miller–Rabin primality (deterministic
  small bases + random witnesses), trial division, Brent's rho, Pollard
  `p−1`, and a budgeted `factorize` driver.
- **`nakamoto/analysis/structure.py`** — a full structural screen:
  - trace of Frobenius `t = p + 1 − #E`,
  - Hasse-bound consistency `|#E − (p+1)| ≤ 2√p`,
  - order primality / factorization (Pohlig–Hellman lever),
  - **anomalous** check (`#E = p` → Smart/SSSA, polynomial-time log),
  - **supersingular** check (`t = 0` → MOV/Frey–Rück via embedding degree ≤ 2),
  - **embedding degree** `k` = mult. order of `p` mod `n` (MOV/Frey–Rück).
- **CLI**: `python -m nakamoto analyze <curve>`.
- **Tests**: +10 cases (factoring + structure), suite now **48 green**,
  including a supersingular toy curve that the screen correctly flags weak.

## Results

### secp256k1 — clean, as expected

```
$ python -m nakamoto analyze secp256k1
  order n is prime      : True
  anomalous (#E == p)   : False
  supersingular (t==0)  : False
  embedding degree k    : >200 (no small k found)
  VERDICT: no structural weakness found; the generic sqrt(n) barrier stands.
```

The order is confirmed prime (Miller–Rabin), so Pohlig–Hellman gives nothing;
the curve is neither anomalous nor supersingular; and `p` has no small
multiplicative order mod `n`, so MOV/Frey–Rück is useless. This is a local,
code-backed confirmation of what the literature says: secp256k1 has no
exploitable structure, and the `2¹²⁸` generic cost stands. **For the classical
challenge, that is the answer for part 1 — infeasible, with evidence.**

### qsecp1024k1 — a precise transcription finding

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

## Honest status

- **secp256k1:** structurally clean. No classical lever exists; the infeasible
  verdict from Phase 0 is now backed by explicit weak-family screening.
- **qsecp1024k1:** `p`, `b`, `n`, `Q` consistent and validated; `G` has an
  isolated transcription error. Even once fixed, the provisional screen shows
  a prime order and no pathology — i.e. if the published parameters are a
  well-formed curve, part 2 is a `2²⁵⁶`-hard generic instance, which is itself
  brute-force-proof.

A caveat worth stating plainly: the primality and pathology screen on
qsecp1024k1 is **provisional** until `G` is corrected and
`verify_points.py --check-order` (which computes `n·G` on the real curve) is
green. A consistent-looking order does not prove the published curve is the
one the challenge intends.

## Next (Day 2)

1. Correct `Gx`/`Gy` for qsecp1024k1 from source; make
   `verify_points.py qsecp1024k1 --check-order` pass (first real 1024-bit
   `n·G` computation — a stress test of the arithmetic).
2. Once `G` is valid, re-run `analyze` as a *verified* result and, if the
   order is prime, record part 2's infeasibility with the same rigor as part 1.
3. Add an ECM pass to `factoring` so that, for any future composite order, we
   can pull mid-size factors that trial division and `p−1` miss.
4. Start the Phase-2 engineering spike: a compiled Pollard's-rho inner loop
   with Montgomery arithmetic, benchmarked against the pure-Python reference,
   so the feasibility model uses *measured* throughput.
