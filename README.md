<div align="center">

# Project Nakamoto

### An open, honest attempt at the **K1 Classical Cryptographic Challenge**

Recover the private scalar `d` with `Q = dG` on **secp256k1** (128-bit nominal
security) and on the synthetic **qsecp1024k1** curve (512-bit nominal
security) — using only classical computation and our own software.

[![CI](https://github.com/OWNER/project-nakamoto/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/project-nakamoto/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Dependencies](https://img.shields.io/badge/runtime%20deps-none-brightgreen)
![Tests](https://img.shields.io/badge/tests-103%20passing-brightgreen)
![License](https://img.shields.io/badge/license-MIT-black)
![Status](https://img.shields.io/badge/phase-1%20structural%20analysis-orange)

</div>

---

## What this is

The **K1 challenge** is a public wager: that no AI model and no quantum
computer can demonstrate a real cryptographic attack breaking `secp256k1`
and/or a 1024-bit analogue, `qsecp1024k1`. Both are instances of the
**Elliptic-Curve Discrete Logarithm Problem (ECDLP)**: given public points
`G` and `Q`, find the integer `d` such that `Q = dG`.

This repository is the full, public trail of our attempt: the software we
write, the methods we apply, the measurements we take, and the dead ends we
hit — documented day by day. It is built to be **correct, reproducible, and
honest** about what is and isn't possible, rather than to sell a miracle.

> **The stance, stated up front.** On a well-formed curve, the best known
> classical attack costs about `√n` operations — roughly `2¹²⁸` for
> secp256k1. That is not an engineering gap; it is a proven lower bound in the
> generic group model. So the real cryptanalytic work is not a blind search:
> it is to hunt for *structure* (a weak order or a curve pathology) that would
> make an instance genuinely solvable, and to state the result either way with
> evidence. See [`docs/feasibility.md`](docs/feasibility.md).

## Quickstart

No third-party packages are required to run the core — only Python 3.11+.

```bash
git clone https://github.com/OWNER/project-nakamoto.git
cd project-nakamoto

# List the bundled challenge curves and their verification status
python -m nakamoto list

# Validate published parameters (G on curve, Q on curve, n*G == O)
python -m nakamoto verify secp256k1 --check-order

# See the honest cost of a generic attack
python -m nakamoto estimate secp256k1

# Screen a curve for structural weaknesses (the only classical lever)
python -m nakamoto analyze secp256k1

# Independently count #E from first principles (small/practice curves)
python -m nakamoto count practice-20

# Prove the attacks work — solve a small textbook curve instantly
python -m nakamoto solve --demo

# Solve a real instance in the challenge's own curve family (y² = x³ + 7)
python -m nakamoto solve practice-18 --method dp
```

Example output:

```
$ python -m nakamoto verify secp256k1 --check-order
Verifying secp256k1 ...
  generator on curve: True
  target Q on curve:  True
  n*G == O:           True
Result: OK
```

## Repository layout

```
project-nakamoto/
├── nakamoto/                # the toolkit (dependency-free core)
│   ├── ec/                  #   finite fields, curves, points, params
│   │   ├── field.py         #     F_p arithmetic, inverse, Tonelli–Shanks
│   │   ├── curve.py         #     short-Weierstrass group law
│   │   └── params.py        #     load curves/targets from data/
│   ├── ec/                  #   field, curve, points, encoding
│   │   ├── montgomery.py     #     fast-reduction reference for the compiled core
│   │   ├── batch_inverse.py  #     Montgomery's-trick batched inversion
│   │   └── encoding.py       #     SEC1 point (de)serialization
│   ├── attacks/             #   ECDLP attacks
│   │   ├── baby_step_giant_step.py
│   │   ├── pollard_rho.py
│   │   ├── negation_map.py          # rho with the √2 negation-map speed-up
│   │   ├── pohlig_hellman.py
│   │   ├── distinguished_points.py  # van Oorschot–Wiener parallel search
│   │   └── dp_parallel.py           # multiprocess DP runner + checkpointing
│   ├── analysis/            #   feasibility, factoring, structure, counting
│   │   ├── feasibility.py   #     cost model (operations -> years)
│   │   ├── factoring.py     #     Miller–Rabin, rho/Brent, p−1, factorize
│   │   ├── ecm.py           #     Lenstra ECM (medium factors)
│   │   ├── point_counting.py#     Shanks–Mestre independent #E
│   │   └── structure.py     #     anomalous / supersingular / embedding degree
│   └── cli.py               #   `python -m nakamoto ...`
├── data/                    # challenge parameters as JSON (source of truth)
│   └── practice/            #   auto-generated small curves (known d) for demos
├── tests/                   # pytest suite (small curves, known answers)
├── scripts/                 # validators, estimators, practice-curve generator
├── benchmarks/              # scaling & throughput harness + results
├── docs/                    # challenge, math, approach, feasibility, dev log
│   ├── architecture.md      #   system + attack-pipeline diagrams (Mermaid)
│   ├── benchmarks.md        #   measured √n law + throughput
│   ├── resources.md         #   hardware, tooling & honest budget
│   ├── acceleration.md      #   fast-arithmetic & hardware roadmap
│   ├── img/                 #   generated charts
│   └── devlog/              #   the day-by-day trail
└── .github/workflows/       # CI
```

## The method in four moves

1. **Validate the parameters.** Cheap and decisive. secp256k1 passes fully;
   qsecp1024k1 is transcribed and awaiting re-verification.
2. **Prove the attacks.** BSGS, Pollard's rho and Pohlig–Hellman each recover
   a known `d` on small curves in the test suite — the reference oracle for
   any future optimised version.
3. **Analyse the structure.** Factor the order, screen for anomalous /
   supersingular / low-embedding-degree curves. This is the only phase that
   could make the challenge classically solvable, so it comes before any
   large-scale search.
4. **Report honestly.** Either an exploited weakness, or a precise,
   evidence-backed statement of infeasibility. Both are real results.

Full write-up: [`docs/approach.md`](docs/approach.md).

## Documentation

| Document | What's in it |
|---|---|
| [`docs/challenge.md`](docs/challenge.md) | The K1 statement and the exact parameters |
| [`docs/mathematics.md`](docs/mathematics.md) | ECC, the group law, and why ECDLP is hard |
| [`docs/approach.md`](docs/approach.md) | Phased methodology and the software stack |
| [`docs/architecture.md`](docs/architecture.md) | System + attack-pipeline diagrams (Mermaid) |
| [`docs/feasibility.md`](docs/feasibility.md) | The honest cost in operations and years |
| [`docs/benchmarks.md`](docs/benchmarks.md) | Measured √n scaling law and throughput |
| [`docs/resources.md`](docs/resources.md) | Hardware, tooling and an honest budget |
| [`docs/acceleration.md`](docs/acceleration.md) | Fast-arithmetic and hardware roadmap |
| [`docs/devlog/`](docs/devlog/) | The running build log |

## Measured: the attack cost scales as √n

The collision search was run on prime-order practice curves across ten
doublings of the group size; the median group operations to a solution track
`√n` with a flat constant (~3.0). This is the empirical backbone of the
feasibility verdict.

![rho scaling](docs/img/rho_scaling.png)

Full numbers and reproduction in [`docs/benchmarks.md`](docs/benchmarks.md).

## Running the tests

```bash
pip install pytest        # the only dev-time dependency
pytest -q
```

All 103 tests exercise field, Montgomery and batched-inverse arithmetic, SEC1
encoding, the group law (identity, inverses, associativity, scalar-mult vs.
repeated addition, order checks), factoring/primality/ECM, independent point
counting, the structural screen, and every attack — Pollard's rho, the
negation-map variant, baby-step giant-step, Pohlig–Hellman, and the
single-process and multiprocess distinguished-points engines — against known
discrete logs.

## Roadmap

- [x] **Phase 0** — correct dependency-free core, validators, cost model, tests
- [x] **Phase 1 (in progress)** — structural screening + scaling engine
      shipped. secp256k1 confirmed structurally clean (prime order, not
      anomalous/supersingular, huge embedding degree). qsecp1024k1 generator
      repaired by lifting `Gx` and validated by the first 1024-bit `n·G = O`;
      it too screens clean (`2^512` work). van Oorschot–Wiener
      distinguished-points engine solves real instances; `√n` cost law
      confirmed by benchmark
- [ ] **Phase 2** — compiled Pollard's-rho core; parallel distinguished-points
      search; GPU inner loop (only if Phase 1 finds structure)
- [ ] **Phase 3** — reproducible final report and security statement per curve

## A note on scope and intent

This is cryptographic research on a **public challenge** with
challenge-specific points. It implements standard, well-documented, generic
algorithms and measures them. It targets no third party's keys and provides no
shortcut that the mathematics does not support. If the evidence says an
instance is infeasible to break classically, this project will say exactly
that — clearly and with the numbers to back it.

## License

[MIT](LICENSE). See also [`CONTRIBUTING.md`](CONTRIBUTING.md).

<div align="center">
<sub>Follow the build in <code>docs/devlog/</code>. Every number here is reproducible from a script in this repo.</sub>
</div>
