#!/usr/bin/env python3
"""Animate baby-step giant-step (meet-in-the-middle) for the README.

On the demo curve (F_17, order 19) with hidden d, BSGS writes d = i*m + j,
tabulates the baby steps j*P (bottom row), then walks the giant steps
Q - i*(m*P) (top) until one equals a baby step — the meet in the middle that
reveals d. The match is computed from the real points, not faked.

    python scripts/animate_bsgs.py  ->  docs/img/bsgs.gif
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nakamoto.ec import Curve  # noqa: E402

BG = "#0d1117"
FG = "#c9d1d9"
BABY = "#2f81f7"
GIANT = "#39d0d8"
HIT = "#e3b341"
DIM = "#8b949e"
OUT = ROOT / "docs" / "img"


def main() -> int:
    c = Curve(p=17, a=2, b=2, gx=5, gy=1, n=19, name="demo")
    secret = 13
    Q = c.multiply(secret, c.G)
    m = math.isqrt(c.n - 1) + 1  # = 5

    # baby steps j*P
    baby = [c.multiply(j, c.G) for j in range(m)]
    baby_keys = {(p.x, p.y): j for j, p in enumerate(baby)}
    mP = c.multiply(m, c.G)

    # giant steps Q - i*mP until a match
    giants = []
    match = None
    for i in range(m + 1):
        g = c.add(Q, c.negate(c.multiply(i, mP)))
        giants.append(g)
        if (g.x, g.y) in baby_keys and match is None:
            match = (i, baby_keys[(g.x, g.y)])
            break
    i_hit, j_hit = match

    def label(p):
        return "O" if p.is_infinity else f"({p.x},{p.y})"

    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=100)
    OUT.mkdir(parents=True, exist_ok=True)

    cw, ch = 1.7, 0.8
    frames = []

    # frame plan: reveal baby row (m frames), then giants one by one (len frames),
    # then hold with match highlight.
    plan = m + len(giants) + 8
    for f in range(plan):
        ax.clear()
        ax.set_facecolor(BG)
        fig.patch.set_facecolor(BG)
        ax.set_xlim(-0.5, m * cw + 0.5)
        ax.set_ylim(-0.6, 4.4)
        ax.axis("off")
        ax.set_title("Baby-step giant-step:  d = i·m + j   (meet in the middle)",
                     color=FG, fontsize=12, pad=10)

        shown_baby = min(f + 1, m)
        shown_giant = max(0, f - m + 1)
        got_match = f >= m + i_hit  # giant i_hit revealed

        ax.text(-0.3, 1.05, "baby steps  j·P", color=BABY, fontsize=10, ha="left")
        for j in range(shown_baby):
            hit = got_match and j == j_hit
            col = HIT if hit else BABY
            ax.add_patch(FancyBboxPatch((j * cw, 0.3), cw * 0.92, ch,
                         boxstyle="round,pad=0.02,rounding_size=0.08",
                         fc=BG, ec=col, lw=2.2 if hit else 1.4))
            ax.text(j * cw + cw * 0.46, 0.55 + 0.1, f"{j}", color=col, fontsize=11,
                    ha="center", fontweight="bold")
            ax.text(j * cw + cw * 0.46, 0.45, label(baby[j]), color=DIM,
                    fontsize=8, ha="center")

        ax.text(-0.3, 3.15, "giant steps  Q − i·(mP)", color=GIANT, fontsize=10, ha="left")
        for idx in range(min(shown_giant, len(giants))):
            g = giants[idx]
            hit = got_match and idx == i_hit
            col = HIT if hit else GIANT
            x = idx * cw
            ax.add_patch(FancyBboxPatch((x, 2.4), cw * 0.92, ch,
                         boxstyle="round,pad=0.02,rounding_size=0.08",
                         fc=BG, ec=col, lw=2.2 if hit else 1.4))
            ax.text(x + cw * 0.46, 2.75, f"i={idx}", color=col, fontsize=11,
                    ha="center", fontweight="bold")
            ax.text(x + cw * 0.46, 2.52, label(g), color=DIM, fontsize=8, ha="center")

        if got_match:
            # connect the matching tiles
            xj = j_hit * cw + cw * 0.46
            xi = i_hit * cw + cw * 0.46
            ax.annotate("", xy=(xj, 1.3), xytext=(xi, 2.4),
                        arrowprops=dict(arrowstyle="-", color=HIT, lw=2))
            ax.text(m * cw / 2, 3.9,
                    f"match:  Q − {i_hit}·(mP) = {j_hit}·P   ⇒   d = {i_hit}·{m} + {j_hit} = {secret}",
                    color=HIT, fontsize=11, ha="center")

        fig.canvas.draw()
        w, h = fig.canvas.get_width_height()
        frames.append(Image.frombytes("RGBA", (w, h), bytes(fig.canvas.buffer_rgba())).convert("RGB"))
    plt.close(fig)

    pal = frames[-1].convert("P", palette=Image.ADAPTIVE, colors=48)
    q = [im.quantize(palette=pal, dither=Image.NONE) for im in frames]
    q += [q[-1]] * 8
    q[0].save(OUT / "bsgs.gif", save_all=True, append_images=q[1:], loop=0,
              duration=260, optimize=True)
    print(f"wrote {OUT/'bsgs.gif'} ({(OUT/'bsgs.gif').stat().st_size//1024} KiB, {len(q)} frames)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
