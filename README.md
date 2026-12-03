<p align="center">
  <img src="docs/img/banner.svg" alt="Project Nakamoto" width="100%"/>
</p>

<p align="center">
  <a href="https://github.com/dinehcodes/project-nakamoto/actions/workflows/ci.yml"><img src="https://github.com/dinehcodes/project-nakamoto/actions/workflows/ci.yml/badge.svg"/></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/rust-stable-000000?logo=rust&logoColor=white"/>
  <img src="https://img.shields.io/badge/tests-103%20py%20%2F%2013%20rust-3fb950"/>
  <img src="https://img.shields.io/badge/runtime%20deps-none-39d0d8"/>
  <img src="https://img.shields.io/badge/license-MIT-black"/>
</p>

Project Nakamoto is a working attempt at the K1 cryptographic challenge:
recover the private scalar `d` such that `Q = dG` on two curves, `secp256k1`
(128-bit security) and the synthetic 1024-bit `qsecp1024k1`, using classical
computation only. Both are instances of the elliptic-curve discrete logarithm
problem (ECDLP).

The repository is the full record of the work: the code we write, the methods
we apply, the measurements we take, and the results, whatever they turn out to
be. The guiding assumption is stated plainly, because it shapes everything
else: on a well-formed curve the best known classical attack costs about the
square root of the group order, roughly `2^128` operations for secp256k1. That
is a lower bound in the generic group model, not a matter of better
engineering. So the useful work is not a blind search. It is to look for
structure that would make a specific instance solvable, measure how far the
generic methods actually get, and report the outcome with evidence.

## Current state

<p align="center"><img src="docs/img/status.svg" alt="build status" width="96%"/></p>

Phase 1 is complete and Phase 2 is underway. Milestones and the timeline are in
[ROADMAP.md](ROADMAP.md); the running log is in [docs/devlog](docs/devlog/).

## Quick start

The Python core has no third-party dependencies. Python 3.11 or newer.

```bash
git clone https://github.com/dinehcodes/project-nakamoto.git
cd project-nakamoto

python -m nakamoto list                       # bundled challenge curves
python -m nakamoto verify secp256k1 --check-order
python -m nakamoto analyze secp256k1          # screen for structural weakness
python -m nakamoto count   practice-20        # independent point count
python -m nakamoto estimate secp256k1         # cost of a generic attack
python -m nakamoto solve   practice-18 --method dp
```

<p align="center"><img src="docs/img/terminal.gif" alt="nakamoto CLI" width="78%"/></p>

## What is in the repository

```
nakamoto/        Python reference (dependency-free)
  ec/            field, curve, points, Montgomery and batched-inverse
                 references, SEC1 encoding, parameter loading
  attacks/       baby-step giant-step, Pollard's rho, negation-map rho,
                 Pohlig-Hellman, distinguished points (single and multiprocess)
  analysis/      cost model, factoring (incl. ECM), structural screen,
                 independent point counting
  cli.py         python -m nakamoto {list,verify,analyze,count,estimate,solve}
nakamoto-core/   Rust engine (dependency-free): own bignum, fixed-limb
                 secp256k1 field, group law, Pollard's rho
data/            challenge parameters and small practice curves
benchmarks/      scaling and throughput harness
scripts/         validators, generator recovery, practice-curve and figure gen
docs/            challenge, mathematics, approach, architecture, feasibility,
                 benchmarks, resources, acceleration, gallery, devlog
```

## Method

The order of work is fixed: run the cheap decisive checks before any expensive
search, and keep a correct reference that every optimisation is measured
against.

1. Validate the parameters. secp256k1 passes in full. The qsecp1024k1 generator
   was recovered by lifting its x-coordinate and confirmed by computing
   `n*G = O`, the first full 1024-bit scalar multiplication in the project.
2. Prove the attacks. Each solver recovers a known `d` on small curves in the
   test suite, which is the reference the compiled engine is checked against.
3. Analyse structure. Factor the order, screen for anomalous, supersingular and
   low-embedding-degree curves. This is the only phase that could make an
   instance solvable by classical means.
4. Report. Either an exploited weakness, or a cost statement backed by
   measurement. Both are real results.

The full pipeline, with diagrams, is in
[docs/architecture.md](docs/architecture.md). The group law the attacks are
built on:

<p align="center"><img src="docs/img/group_law.gif" alt="elliptic curve group law" width="58%"/></p>

## Measurements

Pollard's rho was run on prime-order practice curves across ten doublings of
the group size. The median number of group operations tracks the square root
of the order with a near-constant ratio, which is the scaling law made
concrete.

<p align="center"><img src="docs/img/rho_scaling.png" alt="rho scaling" width="68%"/></p>

On the Rust side, the fixed-limb secp256k1 field (`[u64;4]` with pseudo-Mersenne
reduction) runs field multiplication about 845 times faster than the big-integer
reference, and is checked bit-for-bit against it by six parity tests. Run
`cargo run --release -- fieldbench` to reproduce.

Numbers and reproduction steps are in [docs/benchmarks.md](docs/benchmarks.md).
Every figure in the repository is generated from the code; the index is in
[docs/gallery.md](docs/gallery.md).

## Cost

Public, completed prime-field ECDLP records sit at 112 to 113 bits of field
size, which is about `2^56` operations, within reach of a research effort.
secp256k1 needs `2^128`, and qsecp1024k1 needs `2^512`.

<p align="center"><img src="docs/img/feasibility_wall.gif" alt="attack cost" width="78%"/></p>

| Target | Work | Rough cost (GPU, spot) | Verdict |
|---|---|---|---|
| Record (2009), 112-bit field | 2^56 | ~$10^4 | done by a lab |
| secp256k1 | 2^128 | ~$10^25 | not reachable at any budget |
| qsecp1024k1 | 2^512 | ~10^141 | beyond physical limits |

The productive budget (validation, analysis, engine development, record-adjacent
benchmarking) is on the order of a few thousand dollars plus engineering time.
The breakdown is in [docs/resources.md](docs/resources.md).

## Documentation

| File | Contents |
|---|---|
| [docs/challenge.md](docs/challenge.md) | The K1 statement and the parameters |
| [docs/mathematics.md](docs/mathematics.md) | Elliptic curves, the group law, why ECDLP is hard |
| [docs/approach.md](docs/approach.md) | Phased methodology and the software stack |
| [docs/architecture.md](docs/architecture.md) | System and attack-pipeline diagrams |
| [docs/feasibility.md](docs/feasibility.md) | Cost in operations and time |
| [docs/benchmarks.md](docs/benchmarks.md) | Measured scaling and throughput |
| [docs/resources.md](docs/resources.md) | Hardware, tooling, budget |
| [docs/acceleration.md](docs/acceleration.md) | Fast-arithmetic and hardware plan |
| [docs/gallery.md](docs/gallery.md) | Index of figures with reproduction steps |
| [ROADMAP.md](ROADMAP.md) | Milestones and status |
| [docs/devlog](docs/devlog/) | Running build log |

## Tests

```bash
pip install pytest
pytest -q                               # Python suite
cd nakamoto-core && cargo test --release  # Rust suite
```

Or use the Makefile: `make test`, `make rust-test`, `make bench`, `make visuals`.

## Scope

This is research on a public challenge with challenge-specific points. It uses
standard, documented, generic algorithms and measures them. It targets no third
party's keys and claims no shortcut the mathematics does not support. If an
instance is infeasible to break classically, the project says so, with the
numbers behind it.

## License

[MIT](LICENSE).
