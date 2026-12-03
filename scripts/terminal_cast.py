#!/usr/bin/env python3
"""Render an animated terminal cast of the nakamoto CLI for the README.

Types a sequence of real commands with their real output into a terminal-styled
frame and saves ``docs/img/terminal.gif``. The command outputs below are copied
verbatim from live runs; re-run the commands to refresh them.

    python scripts/terminal_cast.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "img"

BG = "#0d1117"
BAR = "#161b22"
FG = "#c9d1d9"
GREEN = "#3fb950"
CYAN = "#39d0d8"
BLUE = "#58a6ff"
GOLD = "#e3b341"
DIM = "#8b949e"

# (command, [ (text, color), ... ]) - outputs are real CLI output, trimmed.
SCRIPT = [
    ("nakamoto verify secp256k1 --check-order", [
        ("  generator on curve: True", GREEN),
        ("  target Q on curve:  True", GREEN),
        ("  n*G == O:           True", GREEN),
        ("Result: OK", GREEN),
    ]),
    ("nakamoto count practice-20", [
        ("  #E = 1050337", FG),
        ("  published n = 1050337  (cofactor h = 1)", DIM),
        ("  #E == n*h : True", GREEN),
    ]),
    ("nakamoto solve practice-18 --method dp", [
        ("Recovered d = 219951", GOLD),
        ("  steps=526  workers=5  stored_points=4  collisions=1", DIM),
    ]),
]


def build_frames():
    """Return a list of frames; each frame is a list of (text, color) lines."""
    frames = []
    lines: list[tuple[str, str]] = []

    def snapshot(extra=None):
        frames.append(list(lines) + ([extra] if extra else []))

    for cmd, out in SCRIPT:
        # type the command
        for i in range(0, len(cmd) + 1, 2):
            typed = cmd[:i]
            cursor = "█" if (i // 2) % 2 == 0 else " "
            snapshot((f"$ {typed}{cursor}", CYAN))
        lines.append((f"$ {cmd}", CYAN))
        snapshot()
        # reveal output
        for line in out:
            lines.append(line)
        for _ in range(4):  # hold
            snapshot()
        lines.append(("", FG))  # blank spacer
    # final blinking prompt
    for k in range(6):
        cursor = "█" if k % 2 == 0 else " "
        snapshot((f"$ {cursor}", CYAN))
    return frames


def main() -> int:
    frames = build_frames()
    max_lines = 15

    fig, ax = plt.subplots(figsize=(7.6, 4.8), dpi=100)
    fig.patch.set_facecolor(BG)

    def draw(fi):
        ax.clear()
        ax.set_facecolor(BG)
        ax.axis("off")
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        # window chrome
        ax.add_patch(FancyBboxPatch((1.5, 2), 97, 96, boxstyle="round,pad=0.4,rounding_size=2",
                                    fc=BG, ec="#30363d", lw=1.2))
        ax.add_patch(plt.Rectangle((1.9, 90.5), 96.2, 6.6, fc=BAR, ec="none"))
        for i, col in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
            ax.add_patch(plt.Circle((5 + i * 3, 93.8), 0.9, color=col))
        ax.text(50, 93.8, "nakamoto - project-nakamoto", color=DIM, fontsize=9,
                ha="center", va="center", family="monospace")

        rows = frames[fi][-max_lines:]
        y = 86
        for text, color in rows:
            ax.text(5, y, text, color=color, fontsize=10.5, ha="left", va="top",
                    family="monospace")
            y -= 5.6
        return []

    anim = FuncAnimation(fig, draw, frames=len(frames), interval=90, blit=False)
    OUT.mkdir(parents=True, exist_ok=True)
    anim.save(OUT / "terminal.gif", writer=PillowWriter(fps=11))
    plt.close(fig)

    # optimize (shared palette)
    from PIL import Image, ImageSequence

    im = Image.open(OUT / "terminal.gif")
    raw = [f.convert("RGB") for f in ImageSequence.Iterator(im)]
    pal = raw[len(raw) // 2].convert("P", palette=Image.ADAPTIVE, colors=32)
    q = [f.quantize(palette=pal, dither=Image.NONE) for f in raw]
    q[0].save(OUT / "terminal.gif", save_all=True, append_images=q[1:], loop=0,
              duration=im.info.get("duration", 90), optimize=True)
    print(f"wrote {OUT/'terminal.gif'}  ({(OUT/'terminal.gif').stat().st_size//1024} KiB, "
          f"{len(frames)} frames)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
