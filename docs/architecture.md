# Architecture & Attack Pipeline

This document describes how Project Nakamoto is wired together and the
decision pipeline an instance flows through, from raw parameters to a verdict.
Diagrams render natively on GitHub (Mermaid).

## System components

```mermaid
flowchart LR
    subgraph data["data/ (source of truth)"]
        D1["secp256k1.json"]
        D2["qsecp1024k1.json"]
        D3["practice/*.json"]
    end

    subgraph core["nakamoto.ec (core)"]
        F["field.py - F_p arithmetic"]
        M["montgomery.py - fast-reduction reference"]
        C["curve.py - group law"]
        P["params.py - loader"]
    end

    subgraph analysis["nakamoto.analysis"]
        FE["feasibility.py - cost model"]
        FA["factoring.py - Miller-Rabin, rho, p−1"]
        ST["structure.py - weak-family screen"]
    end

    subgraph attacks["nakamoto.attacks"]
        BS["baby_step_giant_step.py"]
        RH["pollard_rho.py"]
        PH["pohlig_hellman.py"]
        DP["distinguished_points.py - vOW"]
    end

    subgraph out["Surfaces"]
        CLI["cli.py - nakamoto …"]
        Bench["benchmarks/"]
        Rep["docs/ reports + dev log"]
    end

    data --> P --> C
    F --> C
    M -. reference for .-> F
    C --> analysis
    C --> attacks
    analysis --> CLI
    attacks --> CLI
    attacks --> Bench
    analysis --> Bench
    CLI --> Rep
    Bench --> Rep
```

## The decision pipeline

The core principle: never start an expensive search before the cheap,
decisive checks have run. An instance flows top to bottom; it exits the moment
a weakness is found or infeasibility is proven.

```mermaid
flowchart TD
    A["Load parameters"] --> B{"G, Q on curve?\nn·G = O?"}
    B -- no --> B1["Fix transcription\n(verify_points.py)"]
    B1 --> A
    B -- yes --> C["Structural screen\n(analyze)"]
    C --> D{"Order composite\nor smooth?"}
    D -- yes --> D1["Pohlig-Hellman\n→ small-subgroup logs"] --> WIN["Recover d"]
    D -- no --> E{"Anomalous?\n#E = p"}
    E -- yes --> E1["Smart / SSSA attack\n(polynomial time)"] --> WIN
    E -- no --> F{"Supersingular or\nsmall embedding k?"}
    F -- yes --> F1["MOV / Frey-Rück\n→ finite-field DLP"] --> WIN
    F -- no --> G["Generic search only\n(rho / distinguished points)"]
    G --> H{"√n within budget?\n(feasibility)"}
    H -- yes --> H1["Scale vOW engine\nacross workers"] --> WIN
    H -- no --> I["Document infeasibility\n(evidence-backed verdict)"]
```

For **secp256k1** the path today is `A → B(yes) → C → … → G → H(no) → I`:
structurally clean, generic-only, out of budget - a defensible infeasibility
result. **qsecp1024k1** now clears the `B` gate too (generator recovered by
lifting `Gx`, validated by `n·G = O`) and follows the same path to `I` with
`2^512` work.

## Distinguished-points parallel search

How the van Oorschot-Wiener engine (implemented in
`distinguished_points.py`) distributes a collision search with near-linear
speed-up and negligible communication:

```mermaid
flowchart TD
    subgraph workers["N independent workers (any machines)"]
        W1["worker 1\nX = aP + bQ\ndeterministic walk"]
        W2["worker 2\n…"]
        W3["worker k\n…"]
    end
    W1 -->|"hits distinguished point\n(x has θ low bits = 0)"| S[("central DP store\npoint → (a, b)")]
    W2 -->|"reports (point, a, b)"| S
    W3 -->|"reports (point, a, b)"| S
    S --> X{"same point,\ndifferent (a,b)?"}
    X -- no --> W1
    X -- yes --> Y["collision:\nd = (a₁−a₂)·(b₂−b₁)⁻¹ mod n"]
    Y --> Z["verify d·P = Q"]
```

Only distinguished points cross the network, so a worker speaks to the store
roughly once every `1/θ` steps. Storage is ≈ `θ·√n` points; the knob `θ`
trades memory against re-walk overhead.

## Phase timeline

```mermaid
gantt
    title Project Nakamoto - phases
    dateFormat YYYY-MM-DD
    axisFormat %b %d
    section Phase 0 - Foundation
    EC core, attacks, tests        :done, p0, 2026-12-03, 1d
    section Phase 1 - Structure
    Factoring + weak-family screen  :done, p1a, 2026-12-03, 1d
    vOW engine + benchmarks         :done, p1b, 2026-12-03, 1d
    Re-verify qsecp1024k1 G         :active, p1c, 2026-12-04, 2d
    section Phase 2 - Scale
    Compiled rho core (nakamoto-core) :p2a, after p1c, 10d
    Distributed DP server             :p2b, after p2a, 10d
    GPU inner loop                    :p2c, after p2a, 14d
    section Phase 3 - Report
    Security statement per curve      :p3, after p2b, 5d
```

## Component naming (planned engine)

The pure-Python package here is the **reference**. The production attack
engine, built in later phases, is split into named components so the roadmap
and budget can talk about them concretely:

| Component | Language | Role |
|---|---|---|
| `nakamoto-core` | Rust + inline asm | fixed-width field arithmetic & rho walks |
| `nakamoto-gpu` | CUDA / HIP | batched modular-mult walk kernels |
| `nakamoto-dp` | Rust (tokio) + Redis | distinguished-point server & collision detector |
| `nakamoto-orchestrator` | Go / K8s | worker fleet scheduling across cloud + on-prem |
| `nakamoto-verify` | Python (this repo) | oracle: every component is diffed against it |
