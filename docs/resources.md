# Resources, Hardware & Budget

This document answers three questions plainly: **what the project needs now,
what scaling the attack would cost, and where the money goes.** It is written
to be honest — including where the honest answer is "no budget buys this."

## 1. Where the state of the art actually is

Public, completed classical ECDLP computations anchor what is feasible. The
work is `≈ √n` group operations, so the **field size** sets the difficulty.

| Instance | Field | Work `√n` | Hardware used | When |
|---|---|---|---|---|
| ECC2-109 (binary) | 109-bit | ~2^54 | distributed Pollard-rho + distinguished points | 2004 |
| Certicom ECCp-109 (prime) | 109-bit | ~2^54 | distributed CPU | 2002 |
| **Prime-field record** | **112-bit** | **~2^56** | cluster of 200+ PlayStation 3 consoles, ~3.5 months | 2009 |
| sect113r2 (binary) | 113-bit | ~2^56 | multi-FPGA (10× Kintex-7 boards) | 2016 |

The 2009 prime-field record (Bos, Kaihara, Kleinjung, Lenstra, Montgomery)
remains the reference point: the published effort was comparable to about a
dozen full 56-bit DES key searches. Public prime-field records cluster at
**112–113 bits**; nothing larger has been completed classically.

> Sources: Bos et al., "112-bit prime ECDLP solved" (metzdowd cryptography
> list, 2009); Bernstein et al., "Faster elliptic-curve discrete logarithms on
> FPGAs" (2016); survey arXiv:2508.14011, which notes prime-field records
> cluster near 112–113 bits.

**Both challenge curves sit far above this line:** secp256k1 needs `2^128`
work (72 bits — a factor of ~4.7×10²¹ — beyond the 112-bit record), and
qsecp1024k1 needs `2^512`.

## 2. What it would cost to actually run the generic attack

Using the measured `√n` law and optimistic hardware (a GPU sustaining `10⁹`
curve-ops/s at ~$0.40/GPU-hour spot):

| Target | Work `√n` | GPU-years | Rough $ at spot | Verdict |
|---|---|---|---|---|
| 112-bit record | 2^56 | ~3 | ~$10⁴ | a lab can do it |
| **secp256k1** | **2^128** | **~1.3×10²²** | **~$4.7×10²⁵** | impossible |
| **qsecp1024k1** | **2^512** | ~10¹³⁸ | ~10¹⁴¹ | beyond physics |

For scale: finishing secp256k1 in one year would require ~**10²²** GPUs; the
world has on the order of `10⁹` high-end GPUs, and annual global GDP is
~`$1.1×10¹⁴`. Even setting money aside, the **Landauer limit** (minimum energy
to flip a bit) puts `2^256`-scale computation beyond the galaxy's energy
budget. No engineering roadmap closes this; only a structural weakness (which
Phase 1 screens for) or a large fault-tolerant quantum computer (out of scope
for a *classical* challenge) would.

**This is the central finding, not a disappointment:** for a well-formed
curve, the deliverable is an evidence-backed proof of infeasibility, produced
by the cheap Phase-1 checks — not a doomed purchase order.

## 3. What the project needs *now* (productive budget)

The useful work — validation, structural analysis, engine development,
benchmarking up to record-adjacent sizes — is modest and mostly open-source.

### Software stack (all free / open-source)

| Tool | Use | Cost |
|---|---|---|
| Python 3.11+ | reference implementation (`nakamoto-verify`) | free |
| Rust + `rug`/GMP | `nakamoto-core` fast field & rho walks | free |
| CUDA Toolkit / HIP | `nakamoto-gpu` batch kernels | free |
| Redis / FoundationDB | `nakamoto-dp` distinguished-point store | free |
| SageMath / PARI-GP | cross-checking curve invariants, ECM, point counting | free |
| GMP-ECM | large-factor hunting on candidate orders | free |
| pytest + GitHub Actions | the oracle test suite & CI | free |

### Hardware (one-time / monthly)

| Item | Spec | Est. cost | Phase |
|---|---|---|---|
| Dev workstation | 16-core CPU, 64 GB RAM, 1× RTX 4090 | ~$3,000 one-time | 1–2 |
| Cloud CPU burst | point-counting / large practice curves | ~$50–200/mo | 1 |
| Cloud GPU dev | kernel development & profiling (A100/H100 spot) | ~$200–800/mo | 2 |
| FPGA dev board (optional) | Xilinx Alveo U55C / KC705-class | ~$2,000–8,000 | 2–3 |
| Storage | distinguished-point store for mid-size runs | ~$20–100/mo | 2 |

### People / time (the real cost of Phase 2)

The engine is where effort concentrates. Indicative, not a commitment:

| Workstream | Skill | Effort |
|---|---|---|
| `nakamoto-core` (Rust rho + Montgomery) | systems/crypto eng. | ~1–2 months |
| `nakamoto-gpu` (CUDA walk kernels) | GPU eng. | ~1–3 months |
| `nakamoto-dp` (DP server + negation map) | distributed systems | ~1–2 months |
| `nakamoto-orchestrator` (fleet scheduling) | infra | ~2–4 weeks |

A realistic Phase-1→early-Phase-2 cash budget is **low thousands of dollars**
(hardware + a few months of cloud). A full record-adjacent attempt (pushing a
mid-size practice curve near the public frontier as a capability demo) is a
**five-figure** compute bill, in line with the 2009 effort. Anything beyond
that does not buy a solution to the actual challenge — the math forbids it.

## 4. What we will still need in the future

Tracked so the roadmap stays concrete:

- **Negation-map support** in the walk (≈√2 speed-up) — standard in record
  attempts, not yet in the reference engine.
- **ECM / large-factor stage** (GMP-ECM integration) for any composite order
  the screen turns up.
- **Distributed DP server** with fault tolerance and checkpointing, so a run
  survives worker churn.
- **FPGA/GPU co-design** for the Pollard update function (the historical
  record-setters were FPGA clusters).
- **Independent point-counting** (SEA algorithm via Sage/PARI) to verify
  qsecp1024k1's order from first principles, not just trust the published `n`.

## 5. Bottom line

| Question | Answer |
|---|---|
| Cost to run the tools we need now | low thousands of USD |
| Cost to attack secp256k1 generically | ~$10²⁵ — not payable at any budget |
| Cost to attack qsecp1024k1 | beyond physical possibility |
| Only thing that changes this | a structural weakness (Phase 1 screens for it) |
| Project's real deliverable | a reproducible verdict — weakness exploited, or infeasibility proven |
