#!/usr/bin/env python3
"""Generate the animated visuals used in the README.

Produces two GIFs under docs/img/:

  * rho_walk.gif    -- a single Pollard's-rho walk collapsing into the iconic
                       "rho" shape (tail running into a cycle), with the
                       collision flashing when the loop closes.
  * dp_search.gif   -- several distinguished-point walkers exploring in
                       parallel until two of them land on the same
                       distinguished point (the collision that solves ECDLP).

These are faithful to the real algorithms (actual r-adding walks on a small
curve), not decorative mock-ups. Run:

    python scripts/animate.py
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nakamoto.ec import load  # noqa: E402

BG = "#0d1117"
FG = "#c9d1d9"
BLUE = "#2f81f7"
CYAN = "#39d0d8"
GOLD = "#e3b341"
RED = "#f85149"
GREEN = "#3fb950"
OUT = ROOT / "docs" / "img"


# --------------------------------------------------------------------------
# 1. Pollard's rho "rho shape" animation
# --------------------------------------------------------------------------

def _rho_sequence(curve, branches=16, seed=7, cap=400):
    """Run an r-adding walk until a point repeats; return the key sequence."""
    rng = random.Random(seed)
    P, Q = curve.G, curve.multiply(rng.randrange(2, curve.n), curve.G)
    steps = []
    for _ in range(branches):
        c = rng.randrange(1, curve.n)
        d = rng.randrange(1, curve.n)
        steps.append(curve.add(curve.multiply(c, P), curve.multiply(d, Q)))

    def nxt(pt):
        s = 0 if pt.is_infinity else pt.x % branches
        return curve.add(pt, steps[s])

    seen = {}
    seq = []
    X = P
    for i in range(cap):
        key = (X.x, X.y)
        if key in seen:
            return seq, seen[key], i  # tail length mu, total length
        seen[key] = i
        seq.append(key)
        X = nxt(X)
    return seq, 0, len(seq)


def make_rho_gif():
    # Pick a curve giving a pleasant ~20-40 node rho.
    for name, seed in [("practice-10", 7), ("practice-12", 3), ("practice-10", 11)]:
        c = load(name).curve
        seq, mu, total = _rho_sequence(c, seed=seed)
        lam = total - mu
        if 8 <= mu + lam <= 44 and lam >= 5 and mu >= 3:
            break

    n = mu + lam
    # Layout: cycle on a circle (top node = entry), tail running up-left.
    center = (0.0, 0.0)
    R = 1.0
    pos = [None] * n
    for j in range(lam):
        ang = math.pi / 2 - 2 * math.pi * j / lam
        pos[mu + j] = (center[0] + R * math.cos(ang), center[1] + R * math.sin(ang))
    entry = pos[mu]
    dx, dy = -0.62, 0.42
    step = 0.46
    for k in range(mu):
        idx = mu - 1 - k
        pos[idx] = (entry[0] + dx * (k + 1) * step, entry[1] + dy * (k + 1) * step)

    edges = [(i, i + 1) for i in range(n - 1)] + [(n - 1, mu)]  # closing edge

    fig, ax = plt.subplots(figsize=(6.2, 4.0), dpi=100)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.axis("off")
    xs = [p[0] for p in pos]
    ys = [p[1] for p in pos]
    ax.set_xlim(min(xs) - 0.5, max(xs) + 0.6)
    ax.set_ylim(min(ys) - 0.6, max(ys) + 0.7)
    ax.set_aspect("equal")
    ax.set_title("Pollard's ρ - a walk runs into its own cycle",
                 color=FG, fontsize=11, pad=10)

    total_frames = n + 14

    def draw(frame):
        ax.clear()
        ax.set_facecolor(BG)
        ax.axis("off")
        ax.set_xlim(min(xs) - 0.5, max(xs) + 0.6)
        ax.set_ylim(min(ys) - 0.6, max(ys) + 0.7)
        ax.set_aspect("equal")
        ax.set_title("Pollard's ρ - a walk runs into its own cycle",
                     color=FG, fontsize=11, pad=10)
        shown = min(frame, n)
        # edges up to shown
        for (u, v) in edges:
            if v == mu and u == n - 1:
                continue  # closing edge handled below
            if max(u, v) < shown:
                ax.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]],
                        color=BLUE, lw=1.6, alpha=0.8, zorder=1)
        # nodes
        for i in range(shown):
            col = CYAN if i >= mu else BLUE
            ax.scatter(*pos[i], s=70, color=col, edgecolor=BG, lw=1.0, zorder=2)
        # closing edge + collision flash
        if frame >= n:
            t = (frame - n) / 14
            pulse = 0.5 + 0.5 * math.sin(t * math.pi * 3)
            ax.plot([pos[n - 1][0], pos[mu][0]], [pos[n - 1][1], pos[mu][1]],
                    color=RED, lw=2.2, alpha=0.6 + 0.4 * pulse, zorder=3)
            ax.scatter(*pos[mu], s=240 * (1 + pulse), color=RED, alpha=0.35,
                       zorder=2)
            ax.scatter(*pos[mu], s=90, color=GOLD, edgecolor=BG, lw=1.2, zorder=4)
            ax.text(0.5, 0.02, "collision  ⇒  d = (a₁−a₂)(b₂−b₁)⁻¹ mod n",
                    transform=ax.transAxes, ha="center", color=GOLD, fontsize=10)
        return []

    anim = FuncAnimation(fig, draw, frames=total_frames, interval=130, blit=False)
    OUT.mkdir(parents=True, exist_ok=True)
    anim.save(OUT / "rho_walk.gif", writer=PillowWriter(fps=8))
    plt.close(fig)
    print(f"wrote {OUT/'rho_walk.gif'}  (mu={mu}, lambda={lam})")


# --------------------------------------------------------------------------
# 2. Distinguished-points parallel search animation
# --------------------------------------------------------------------------

def make_dp_gif():
    c = load("practice-12").curve
    n = c.curve.n if hasattr(c, "curve") else c.n
    rng = random.Random(5)
    branches = 16
    Q = c.multiply(rng.randrange(2, c.n), c.G)
    steps = []
    for _ in range(branches):
        a = rng.randrange(1, c.n)
        b = rng.randrange(1, c.n)
        steps.append(c.add(c.multiply(a, c.G), c.multiply(b, Q)))

    def nxt(pt):
        s = 0 if pt.is_infinity else pt.x % branches
        return c.add(pt, steps[s])

    theta_mask = (1 << 4) - 1

    def is_dp(pt):
        return (not pt.is_infinity) and (pt.x & theta_mask) == 0

    # Map a point to a 2D canvas position by its coordinates.
    def xy(pt):
        return (pt.x % 211, pt.y % 211)

    colors = [BLUE, CYAN, GREEN, GOLD, "#bc8cff", "#ff7b72"]
    n_walk = 5
    walkers = [c.multiply(rng.randrange(2, c.n), c.G) for _ in range(n_walk)]
    trails = [[xy(w)] for w in walkers]
    dp_store = {}      # dp key -> (walker_index, position)
    collision = {"hit": None}
    max_frames = 70

    fig, ax = plt.subplots(figsize=(6.2, 4.0), dpi=100)

    def draw(frame):
        ax.clear()
        ax.set_facecolor(BG)
        fig.patch.set_facecolor(BG)
        ax.axis("off")
        ax.set_xlim(-8, 219)
        ax.set_ylim(-8, 219)
        ax.set_title("Distinguished points - parallel walkers meet at a ★",
                     color=FG, fontsize=11, pad=10)

        if collision["hit"] is None:
            for i in range(n_walk):
                walkers[i] = nxt(walkers[i])
                p = xy(walkers[i])
                trails[i].append(p)
                if is_dp(walkers[i]):
                    key = (walkers[i].x, walkers[i].y)
                    if key in dp_store and dp_store[key][0] != i:
                        collision["hit"] = (p, dp_store[key][1])
                    else:
                        dp_store[key] = (i, p)

        for i in range(n_walk):
            tr = trails[i][-7:]
            if len(tr) > 1:
                ax.plot([q[0] for q in tr], [q[1] for q in tr],
                        color=colors[i], lw=1.2, alpha=0.45, zorder=1)
            ax.scatter(*trails[i][-1], s=55, color=colors[i], edgecolor=BG,
                       lw=0.8, zorder=3)
        # distinguished points so far
        for key, (wi, p) in dp_store.items():
            ax.scatter(*p, marker="*", s=130, color=colors[wi], edgecolor=BG,
                       lw=0.6, alpha=0.9, zorder=2)
        if collision["hit"] is not None:
            p, _ = collision["hit"]
            ax.scatter(*p, marker="*", s=650, color=RED, alpha=0.3, zorder=2)
            ax.scatter(*p, marker="*", s=240, color=GOLD, edgecolor=BG, zorder=4)
            ax.text(0.5, 0.02, "two walkers, one distinguished point  ⇒  solved",
                    transform=ax.transAxes, ha="center", color=GOLD, fontsize=10)
        return []

    anim = FuncAnimation(fig, draw, frames=max_frames, interval=130, blit=False)
    OUT.mkdir(parents=True, exist_ok=True)
    anim.save(OUT / "dp_search.gif", writer=PillowWriter(fps=8))
    plt.close(fig)
    print(f"wrote {OUT/'dp_search.gif'}")


def _optimize(path: Path, colors: int = 48):
    """Shrink a GIF: quantize every frame to one shared palette, then optimize."""
    from PIL import Image, ImageSequence

    im = Image.open(path)
    raw = [f.convert("RGB") for f in ImageSequence.Iterator(im)]
    palette_src = raw[len(raw) // 2].convert("P", palette=Image.ADAPTIVE, colors=colors)
    frames = [f.quantize(palette=palette_src, dither=Image.NONE) for f in raw]
    dur = im.info.get("duration", 125)
    frames[0].save(
        path, save_all=True, append_images=frames[1:], loop=0,
        duration=dur, optimize=True,
    )
    print(f"optimized {path.name}: {path.stat().st_size // 1024} KiB")


if __name__ == "__main__":
    make_rho_gif()
    make_dp_gif()
    _optimize(OUT / "rho_walk.gif")
    _optimize(OUT / "dp_search.gif")
