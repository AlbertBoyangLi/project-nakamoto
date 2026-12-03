# Visual Gallery

Every visual in this repo is generated from the project's own code or
hand-written as animated SVG - nothing is a stock image. This page indexes
them with how to reproduce each.

## Banner
Typographic masthead with the real curve `y^2 = x^3 + 7` plotted on a faint grid.
![banner](img/banner.svg)
*Reproduce: `python scripts/make_banner.py`.*

## Build status
Live progress board with animated phase bars and a pulsing "active" indicator.
![status](img/status.svg)
*Source: `docs/img/status.svg`.*

## Terminal cast
The CLI typing real commands with real (deterministic) output.
![terminal](img/terminal.gif)
*Reproduce: `python scripts/terminal_cast.py`.*

## The group law (chord & tangent)
Point addition `P + Q = R` and doubling `2P` drawn on the real curve
`y² = x³ + 7`.
![group law](img/group_law.gif)
*Reproduce: `python scripts/animate_grouplaw.py`.*

## Baby-step giant-step
Meet-in-the-middle: baby steps `j·P` tabulated against giant steps `Q − i·(mP)`.
![bsgs](img/bsgs.gif)
*Reproduce: `python scripts/animate_bsgs.py`.*

## Pollard's ρ
A pseudo-random walk collapsing into its cycle; the collision solves the log.
![rho](img/rho_walk.gif)
*Reproduce: `python scripts/animate.py`.*

## Distinguished points
Parallel walkers reporting rare points until two meet at the same distinguished point.
![dp](img/dp_search.gif)
*Reproduce: `python scripts/animate.py`.*

## The √n wall
Attack cost (bits of work) for the 2009 record vs. secp256k1 vs. qsecp1024k1.
![wall](img/feasibility_wall.gif)
*Reproduce: `python scripts/animate_wall.py`.*

## Scaling benchmark
Measured median rho steps vs. `√n` across ten doublings of the group size.
![scaling](img/rho_scaling.png)
*Reproduce: `python benchmarks/bench_rho_scaling.py && python benchmarks/plot_scaling.py`.*
