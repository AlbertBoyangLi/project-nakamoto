<!-- PROJECT NAKAMOTO — README -->

<p align="center">
  <img src="docs/img/banner.svg" alt="Project Nakamoto" width="100%"/>
</p>

<p align="center">
  <b>An open, honest run at the K1 classical cryptographic challenge —</b><br/>
  recover the private scalar <code>d</code> with <code>Q = dG</code> on
  <b>secp256k1</b> (128-bit) and <b>qsecp1024k1</b> (512-bit), using only
  classical computation and our own software.
</p>

<p align="center">
  <a href="#"><img src="https://img.shields.io/badge/status-Phase%202%20·%20active-1f6feb?style=for-the-badge"/></a>
  <a href="#"><img src="https://img.shields.io/badge/tests-103%20py%20+%2013%20rust-3fb950?style=for-the-badge&logo=pytest&logoColor=white"/></a>
  <a href="#"><img src="https://img.shields.io/badge/runtime%20deps-none-39d0d8?style=for-the-badge"/></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-black?style=for-the-badge"/></a>
</p>

<p align="center">
  <a href="https://github.com/dinehcodes/project-nakamoto/actions/workflows/ci.yml"><img src="https://github.com/dinehcodes/project-nakamoto/actions/workflows/ci.yml/badge.svg"/></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/Rust-nakamoto--core-000000?logo=rust&logoColor=white"/>
  <img src="https://img.shields.io/badge/CUDA-nakamoto--gpu-76B900?logo=nvidia&logoColor=white"/>
  <img src="https://img.shields.io/badge/FPGA-Xilinx%20Alveo-E31937?logo=amd&logoColor=white"/>
  <img src="https://img.shields.io/badge/Redis-DP%20store-DC382D?logo=redis&logoColor=white"/>
  <img src="https://img.shields.io/badge/NumPy-benchmarks-013243?logo=numpy&logoColor=white"/>
  <img src="https://img.shields.io/badge/Matplotlib-charts-11557C?logo=matplotlib&logoColor=white"/>
  <img src="https://img.shields.io/badge/GitHub%20Actions-CI-2088FF?logo=githubactions&logoColor=white"/>
  <img src="https://img.shields.io/badge/Linux-workbench-FCC624?logo=linux&logoColor=black"/>
</p>

---

## 🎯 The challenge

The **K1 challenge** is a public wager: that no AI model and no quantum computer
can demonstrate a real cryptographic attack breaking `secp256k1` and/or a
1024-bit analogue, `qsecp1024k1`. Both are instances of the **Elliptic-Curve
Discrete Logarithm Problem (ECDLP)**: given public points `G` and `Q`, find the
integer `d` with `Q = dG`.

This repository is the full, public trail of our attempt — the software we
write, the methods we apply, the measurements we take, and the dead ends we
hit — built to be **correct, reproducible, and honest**.

> [!IMPORTANT]
> **The stance, up front.** On a well-formed curve the best known classical
> attack costs about `√n` operations — roughly `2¹²⁸` for secp256k1. That is a
> *proven* lower bound in the generic group model, not an engineering gap. So
> the real cryptanalytic work is to hunt for *structure* that would make an
> instance genuinely solvable, and to state the result either way with evidence.

---

## 📊 Build status

<p align="center"><img src="docs/img/status.svg" alt="build status" width="96%"/></p>

<p align="center">
  <b>Phase 1 complete · Phase 2 underway.</b> Full milestones and timeline in
  <a href="ROADMAP.md">ROADMAP.md</a> · the day-by-day trail in
  <a href="docs/devlog/">docs/devlog/</a>.
</p>

---

## 🎬 The attacks, animated

<table>
<tr>
<td width="50%" align="center">
  <img src="docs/img/rho_walk.gif" alt="Pollard's rho" width="100%"/><br/>
  <b>Pollard's ρ</b> — a pseudo-random walk runs into its own cycle; the
  collision where the loop closes yields <code>d</code>.
</td>
<td width="50%" align="center">
  <img src="docs/img/dp_search.gif" alt="Distinguished points" width="100%"/><br/>
  <b>Distinguished points</b> — many parallel walkers report rare points to a
  shared store; two landing on the same ★ solves the log.
</td>
</tr>
</table>

Both GIFs are produced from the *real* algorithms in this repo
(`scripts/animate.py`), not mock-ups.

### The group law they run on

Every attack is just repeated point addition. Here is the chord-and-tangent
rule on the challenge's own curve `y² = x³ + 7` — addition `P + Q = R`, then
doubling `2P`:

<p align="center"><img src="docs/img/group_law.gif" alt="elliptic curve group law" width="60%"/></p>

More in [`docs/mathematics.md`](docs/mathematics.md) · full visual index in
[`docs/gallery.md`](docs/gallery.md).

---

## ⚡ Quickstart

No third-party packages are required to run the core — only Python 3.11+.

```bash
git clone https://github.com/dinehcodes/project-nakamoto.git
cd project-nakamoto

python -m nakamoto list                       # bundled challenge curves
python -m nakamoto verify secp256k1 --check-order   # G, Q on curve; n·G = O
python -m nakamoto analyze secp256k1          # screen for structural weakness
python -m nakamoto count   practice-20        # independent #E from scratch
python -m nakamoto estimate secp256k1         # honest cost of a generic attack
python -m nakamoto solve   practice-18 --method dp  # solve a real instance
```

<p align="center">
  <img src="docs/img/terminal.gif" alt="nakamoto CLI demo" width="78%"/>
</p>

---

## ✨ What's inside

<table>
<tr>
<td width="33%" valign="top">

**🧮 Core (dependency-free)**
- `F_p` arithmetic, Tonelli–Shanks
- short-Weierstrass group law
- Montgomery reduction reference
- batched inversion (Montgomery's trick)
- SEC1 point encoding

</td>
<td width="33%" valign="top">

**⚔️ Attacks**
- baby-step giant-step
- Pollard's rho (+ Brent)
- negation-map rho (√2)
- Pohlig–Hellman
- distinguished points (vOW)
- multiprocess DP + checkpoints

</td>
<td width="33%" valign="top">

**🔬 Analysis**
- feasibility / cost model
- Miller–Rabin, rho/Brent, p−1
- Lenstra **ECM**
- Shanks–Mestre **point counting**
- anomalous / supersingular / MOV screen

</td>
</tr>
</table>

---

## 📈 Measured: the cost scales as √n

The collision search was run on prime-order practice curves across **ten
doublings** of the group size; median group operations to a solution track
`√n` with a flat constant (~3.0). This is the empirical backbone of the
feasibility verdict.

<p align="center">
  <img src="docs/img/rho_scaling.png" alt="rho scaling" width="70%"/>
</p>

Full numbers and reproduction in [`docs/benchmarks.md`](docs/benchmarks.md).

---

## 🧭 The method in four moves

```mermaid
flowchart LR
    A["Validate<br/>parameters"] --> B["Screen for<br/>structure"]
    B -->|weakness| W["Exploit<br/>→ recover d"]
    B -->|clean| G["Generic search<br/>rho / DP"]
    G --> H{"√n within<br/>budget?"}
    H -->|yes| W
    H -->|no| I["Proven<br/>infeasibility"]
    style W fill:#193d2a,stroke:#3fb950,color:#eaeaea
    style I fill:#3d2a19,stroke:#e3b341,color:#eaeaea
```

1. **Validate** — cheap and decisive. secp256k1 passes fully; qsecp1024k1's
   generator was repaired by lifting `Gx` and validated by the first 1024-bit
   `n·G = O`.
2. **Prove the attacks** — every solver recovers a known `d` on small curves in
   the test suite (the reference oracle).
3. **Analyse structure** — factor the order, screen for weak families. The only
   phase that could make the challenge classically solvable.
4. **Report honestly** — an exploited weakness, or an evidence-backed statement
   of infeasibility. Both are real results.

Full pipeline, sequence and timeline diagrams: [`docs/architecture.md`](docs/architecture.md).

---

## 🗂️ Repository layout

```
nakamoto/
  ec/         field · curve · montgomery · batch_inverse · encoding · params
  attacks/    bsgs · pollard_rho · negation_map · pohlig_hellman ·
              distinguished_points · dp_parallel
  analysis/   feasibility · factoring · ecm · point_counting · structure
  cli.py      python -m nakamoto {list,verify,analyze,count,estimate,solve}
data/         challenge params (secp256k1, qsecp1024k1) + practice/
benchmarks/   scaling & throughput harness + results
scripts/      validators · generator recovery · practice-curve gen · animate
docs/         challenge · mathematics · approach · architecture · feasibility ·
              benchmarks · resources · acceleration · devlog/
nakamoto-core/  Phase-2 Rust engine scaffold (dependency-free; mirrors Python)
```

---

## 🛠️ Built with

<p align="center">
  <img src="https://img.shields.io/badge/Python-reference%20engine-3776AB?logo=python&logoColor=white&style=flat-square"/>
  <img src="https://img.shields.io/badge/pytest-103%20tests-0A9EDC?logo=pytest&logoColor=white&style=flat-square"/>
  <img src="https://img.shields.io/badge/NumPy-data-013243?logo=numpy&logoColor=white&style=flat-square"/>
  <img src="https://img.shields.io/badge/Matplotlib-viz-11557C?logo=matplotlib&logoColor=white&style=flat-square"/>
  <img src="https://img.shields.io/badge/GitHub%20Actions-CI-2088FF?logo=githubactions&logoColor=white&style=flat-square"/>
</p>
<p align="center"><sub>Planned acceleration tiers</sub></p>
<p align="center">
  <img src="https://img.shields.io/badge/Rust-nakamoto--core-000000?logo=rust&logoColor=white&style=flat-square"/>
  <img src="https://img.shields.io/badge/NVIDIA%20CUDA-nakamoto--gpu-76B900?logo=nvidia&logoColor=white&style=flat-square"/>
  <img src="https://img.shields.io/badge/AMD%20Xilinx-FPGA%20cluster-ED1C24?logo=amd&logoColor=white&style=flat-square"/>
  <img src="https://img.shields.io/badge/Redis-DP%20store-DC382D?logo=redis&logoColor=white&style=flat-square"/>
  <img src="https://img.shields.io/badge/SageMath-SEA%20point%20count-519aba?logo=sagemath&logoColor=white&style=flat-square"/>
</p>

---

## 📚 Documentation

| Document | What's in it |
|---|---|
| [`challenge.md`](docs/challenge.md) | The K1 statement and the exact parameters |
| [`mathematics.md`](docs/mathematics.md) | ECC, the group law, and why ECDLP is hard |
| [`approach.md`](docs/approach.md) | Phased methodology and the software stack |
| [`architecture.md`](docs/architecture.md) | System + attack-pipeline diagrams (Mermaid) |
| [`feasibility.md`](docs/feasibility.md) | The honest cost in operations and years |
| [`benchmarks.md`](docs/benchmarks.md) | Measured √n scaling law and throughput |
| [`resources.md`](docs/resources.md) | Hardware, tooling and an honest budget |
| [`acceleration.md`](docs/acceleration.md) | Fast-arithmetic and hardware roadmap |
| [`gallery.md`](docs/gallery.md) | Every animation & diagram, with how to reproduce |
| [`ROADMAP.md`](ROADMAP.md) | Milestones, timeline, live status board |
| [`devlog/`](docs/devlog/) | The running build log |

---

## 💰 What it would cost — and why that's the finding

<p align="center"><img src="docs/img/feasibility_wall.gif" alt="the √n wall" width="78%"/></p>

<table>
<tr><th>Target</th><th>Work √n</th><th>Rough cost (GPU spot)</th><th>Verdict</th></tr>
<tr><td>Public ECDLP record (2009, 112-bit)</td><td>2⁵⁶</td><td>~$10⁴</td><td>a lab can do it</td></tr>
<tr><td><b>secp256k1</b></td><td>2¹²⁸</td><td>~$10²⁵</td><td>impossible at any budget</td></tr>
<tr><td><b>qsecp1024k1</b></td><td>2⁵¹²</td><td>~10¹⁴¹</td><td>beyond physics</td></tr>
</table>

The useful budget — validation, analysis, engine dev, record-adjacent
benchmarking — is **low thousands of dollars** plus engineering time. The
project's real deliverable is a reproducible verdict, and for a well-formed
curve that verdict is **proven infeasibility**. Full breakdown:
[`docs/resources.md`](docs/resources.md).

---

## 🗺️ Roadmap

- [x] **Phase 0** — dependency-free core, validators, cost model, tests
- [x] **Phase 1** — structural screen + scaling engine; both curves validated
      (secp256k1 clean; qsecp1024k1 generator repaired via lift + 1024-bit
      `n·G`); vOW engine solves real instances; `√n` law measured
- [x] **Phase 2 (in progress)** — [`nakamoto-core/`](nakamoto-core/): a
      **dependency-free Rust** engine that builds offline and passes **13**
      parity tests against the Python oracle. The fixed-limb secp256k1 field
      (`fp256.rs`, `[u64;4]` + pseudo-Mersenne reduction) is **845× faster**
      than the reference, bit-for-bit verified. Next: wire it into the hot
      loop, negation map, distributed `nakamoto-dp`, GPU inner loop
- [ ] **Phase 3** — SEA point-count audit of qsecp1024k1; reproducible final report

---

## 🔒 Scope & intent

Cryptographic research on a **public challenge** with challenge-specific points.
It implements standard, well-documented, generic algorithms and measures them.
It targets no third party's keys and offers no shortcut the mathematics does not
support. If the evidence says an instance is infeasible to break classically,
this project says exactly that — with the numbers to back it.

---

<p align="center">
  <sub>MIT licensed · follow the build in <a href="docs/devlog/"><code>docs/devlog/</code></a> · every number here is reproducible from a script in this repo.</sub>
</p>
