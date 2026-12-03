#!/usr/bin/env python3
"""Animate the √n 'wall' of attack cost for the README / feasibility doc.

Horizontal bars whose length is the *work exponent* (bits of work, log2 of the
√n operation count) for three instances: the 2009 public record, secp256k1, and
qsecp1024k1. Each bar grows in, then is annotated with its real-world cost. The
picture makes the exponential gap legible at a glance.

    python scripts/animate_wall.py  ->  docs/img/feasibility_wall.gif
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

BG = "#0d1117"
FG = "#c9d1d9"
DIM = "#8b949e"
GREEN = "#3fb950"
GOLD = "#e3b341"
RED = "#f85149"
OUT = Path(__file__).resolve().parents[1] / "docs" / "img"

# (label, work-exponent, color, cost annotation)
BARS = [
    ("ECDLP record (2009, 112-bit field)", 56, GREEN, "~$10⁴  ·  a lab did this"),
    ("secp256k1  (128-bit security)", 128, GOLD, "~$10²⁵  ·  impossible at any budget"),
    ("qsecp1024k1  (512-bit security)", 512, RED, "~10¹⁴¹  ·  beyond physics"),
]
XMAX = 560


def main() -> int:
    fig, ax = plt.subplots(figsize=(7.4, 3.9), dpi=100)
    OUT.mkdir(parents=True, exist_ok=True)

    grow = 18       # frames to grow each bar
    pause = 6
    frames_total = len(BARS) * (grow + pause) + 12
    ys = [4.0, 2.0, 0.0]
    frames = []

    for fi in range(frames_total):
        ax.clear()
        ax.set_facecolor(BG)
        fig.patch.set_facecolor(BG)
        ax.set_xlim(0, XMAX)
        ax.set_ylim(-1.2, 5.4)
        ax.axis("off")
        ax.set_title("Attack cost = √n  (bits of work)", color=FG, fontsize=12, pad=12)

        for bi, (label, bits, color, cost) in enumerate(BARS):
            y = ys[bi]
            start = bi * (grow + pause)
            prog = max(0.0, min(1.0, (fi - start) / grow))
            w = bits * prog
            ax.text(4, y + 0.62, label, color=FG, fontsize=10, va="bottom")
            ax.barh(y, w, height=0.62, color=color, zorder=3)
            if w > 1:
                ax.text(w + 6, y, f"2^{int(round(bits*prog))}", color=color,
                        fontsize=10, va="center")
            if prog >= 1.0 and fi >= start + grow:
                ax.text(4, y - 0.5, cost, color=DIM, fontsize=9, va="top")

        # reference line: ~2^80, a rough 'well-funded frontier'
        ax.axvline(80, color="#484f58", lw=1, ls="--")
        ax.text(84, 5.1, "≈ practical frontier", color=DIM, fontsize=8)

        fig.canvas.draw()
        w_, h_ = fig.canvas.get_width_height()
        frames.append(
            Image.frombytes("RGBA", (w_, h_), bytes(fig.canvas.buffer_rgba())).convert("RGB")
        )
    plt.close(fig)

    pal = frames[-1].convert("P", palette=Image.ADAPTIVE, colors=32)
    q = [im.quantize(palette=pal, dither=Image.NONE) for im in frames]
    q += [q[-1]] * 10
    q[0].save(OUT / "feasibility_wall.gif", save_all=True, append_images=q[1:], loop=0,
              duration=90, optimize=True)
    print(f"wrote {OUT/'feasibility_wall.gif'} "
          f"({(OUT/'feasibility_wall.gif').stat().st_size//1024} KiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
