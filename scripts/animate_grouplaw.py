#!/usr/bin/env python3
"""Animate the elliptic-curve group law (chord-and-tangent) for the README.

Produces docs/img/group_law.gif: first the addition P + Q = R via the chord
through P and Q (third intersection reflected over the x-axis), then the
doubling 2P via the tangent at P. Drawn on the real curve y^2 = x^3 + 7 — the
challenge's own curve shape — so the geometry is exact.

    python scripts/animate_grouplaw.py
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter

BG = "#0d1117"
FG = "#c9d1d9"
CURVE = "#2f81f7"
LINE = "#39d0d8"
PT = "#e3b341"
RES = "#3fb950"
DIM = "#8b949e"
OUT = Path(__file__).resolve().parents[1] / "docs" / "img"

B = 7.0  # y^2 = x^3 + 7


def curve_y(x):
    v = x**3 + B
    return math.sqrt(v) if v >= 0 else None


def third_point(xp, yp, xq, yq):
    """Third intersection of the line through (xp,yp),(xq,yq) with the curve."""
    if xp == xq:
        m = (3 * xp * xp) / (2 * yp)   # tangent (a = 0)
    else:
        m = (yq - yp) / (xq - xp)
    c = yp - m * xp
    xr = m * m - xp - xq
    yr = m * xr + c
    return xr, yr, m, c


def main() -> int:
    # Real-curve plotting range (drop x where the curve is undefined).
    xmin = -(B ** (1 / 3))
    xs_top, ys_top = [], []
    for i in range(401):
        x = xmin + i * (6.5 - xmin) / 400
        y = curve_y(x)
        if y is not None:
            xs_top.append(x)
            ys_top.append(y)

    # Addition case.
    xp, yp = -1.5, curve_y(-1.5)
    xq, yq = 0.5, curve_y(0.5)
    xr, yr, m, c = third_point(xp, yp, xq, yq)   # -R is (xr, yr); R=(xr,-yr)

    # Doubling case (second scene): tangent at this point.
    xd, yd = 2.0, curve_y(2.0)
    xr2, yr2, m2, c2 = third_point(xd, yd, xd, yd)

    fig, ax = plt.subplots(figsize=(6.6, 4.6), dpi=100)

    def base():
        ax.clear()
        ax.set_facecolor(BG)
        fig.patch.set_facecolor(BG)
        ax.plot(xs_top, ys_top, color=CURVE, lw=2)
        ax.plot(xs_top, [-y for y in ys_top], color=CURVE, lw=2)
        ax.axhline(0, color="#30363d", lw=1)
        ax.set_xlim(xmin - 0.4, 6.6)
        ax.set_ylim(-16, 16)
        ax.axis("off")

    FADD = 46
    FDBL = 40
    total = FADD + FDBL

    def draw(f):
        base()
        if f < FADD:
            ax.set_title("Point addition:  P + Q = R", color=FG, fontsize=12, pad=8)
            t = f
            # P and Q appear
            ax.scatter([xp], [yp], s=70, color=PT, zorder=5)
            ax.text(xp - 0.2, yp + 1.2, "P", color=PT, fontsize=12, ha="right")
            if t > 4:
                ax.scatter([xq], [yq], s=70, color=PT, zorder=5)
                ax.text(xq + 0.15, yq + 1.0, "Q", color=PT, fontsize=12)
            if t > 10:
                # growing chord
                frac = min(1.0, (t - 10) / 12)
                x0, x1 = xp, xp + (xr - xp) * frac
                xx = [xp + (x1 - xp) * s / 30 for s in range(31)]
                ax.plot(xx, [m * x + c for x in xx], color=LINE, lw=1.6, alpha=0.9)
            if t > 24:
                ax.scatter([xr], [yr], s=55, color=LINE, zorder=5)
                ax.text(xr + 0.15, yr, "−R", color=LINE, fontsize=11)
            if t > 30:
                frac = min(1.0, (t - 30) / 8)
                ax.plot([xr, xr], [yr, yr + (-yr - yr) * frac], color=DIM,
                        lw=1.2, ls=":", alpha=0.9)
            if t > 38:
                ax.scatter([xr], [-yr], s=90, color=RES, zorder=6)
                ax.text(xr + 0.15, -yr, "R = P+Q", color=RES, fontsize=12)
        else:
            ax.set_title("Point doubling:  P + P = 2P  (tangent)", color=FG,
                         fontsize=12, pad=8)
            t = f - FADD
            ax.scatter([xd], [yd], s=70, color=PT, zorder=5)
            ax.text(xd + 0.15, yd + 1.0, "P", color=PT, fontsize=12)
            if t > 4:
                frac = min(1.0, (t - 4) / 12)
                span = 3.4
                xx = [xd - span + (2 * span) * s / 40 for s in range(41)]
                xx = xx[: int(len(xx) * frac) + 1]
                if len(xx) > 1:
                    ax.plot(xx, [m2 * x + c2 for x in xx], color=LINE, lw=1.6)
            if t > 18:
                ax.scatter([xr2], [yr2], s=55, color=LINE, zorder=5)
                ax.text(xr2 + 0.15, yr2, "−2P", color=LINE, fontsize=11)
            if t > 24:
                frac = min(1.0, (t - 24) / 8)
                ax.plot([xr2, xr2], [yr2, yr2 + (-yr2 - yr2) * frac], color=DIM,
                        lw=1.2, ls=":")
            if t > 32:
                ax.scatter([xr2], [-yr2], s=90, color=RES, zorder=6)
                ax.text(xr2 + 0.15, -yr2, "2P", color=RES, fontsize=12)
        return []

    # Render every frame manually to a PIL image (robust frame control).
    from PIL import Image

    OUT.mkdir(parents=True, exist_ok=True)
    frames = []
    for f in range(total):
        draw(f)
        fig.canvas.draw()
        w, h = fig.canvas.get_width_height()
        img = Image.frombytes("RGBA", (w, h), bytes(fig.canvas.buffer_rgba())).convert("RGB")
        frames.append(img)
    plt.close(fig)

    pal = frames[len(frames) // 2].convert("P", palette=Image.ADAPTIVE, colors=48)
    q = [im.quantize(palette=pal, dither=Image.NONE) for im in frames]
    # hold the last frame a moment
    q += [q[-1]] * 6
    q[0].save(OUT / "group_law.gif", save_all=True, append_images=q[1:], loop=0,
              duration=110, optimize=True)
    print(f"wrote {OUT/'group_law.gif'} ({(OUT/'group_law.gif').stat().st_size//1024} KiB, "
          f"{len(q)} frames)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
