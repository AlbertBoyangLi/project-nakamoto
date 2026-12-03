#!/usr/bin/env python3
"""Generate docs/img/banner.svg.

A restrained, typographic masthead: the real curve y^2 = x^3 + 7 plotted as a
thin line on a faint grid, a monospace wordmark, one muted accent colour. No
gradients, glow, or motion. Run: python scripts/make_banner.py
"""

from __future__ import annotations

import math
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "docs" / "img" / "banner.svg"

W, H = 1200, 300
INK = "#0b0e13"
PANEL = "#0e1219"
TEXT = "#e8e6e1"
MUTE = "#8b97a4"
FAINT = "#1b222c"
LINE = "#52606e"
ACCENT = "#b8926a"  # muted copper

# curve plot box (right side)
BX0, BX1 = 690, 1150
BY0, BY1 = 44, 256
XMIN = -(7 ** (1 / 3))
XMAX = 4.2
YMAX = 15.0


def mapx(x):
    return BX0 + (x - XMIN) / (XMAX - XMIN) * (BX1 - BX0)


def mapy(y):
    cy = (BY0 + BY1) / 2
    return cy - y / YMAX * ((BY1 - BY0) / 2)


def curve_points(sign):
    pts = []
    n = 260
    for i in range(n + 1):
        x = XMIN + i * (XMAX - XMIN) / n
        v = x ** 3 + 7
        if v < 0:
            continue
        y = sign * math.sqrt(v)
        if abs(y) > YMAX:
            continue
        pts.append((mapx(x), mapy(y)))
    return pts


def polyline(pts, color, width, opacity=1.0):
    d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return (f'<polyline points="{d}" fill="none" stroke="{color}" '
            f'stroke-width="{width}" stroke-opacity="{opacity}" '
            f'stroke-linejoin="round" stroke-linecap="round"/>')


def build() -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'width="{W}" height="{H}">',
        f'<rect width="{W}" height="{H}" fill="{INK}"/>',
        f'<rect x="672" y="0" width="{W-672}" height="{H}" fill="{PANEL}"/>',
    ]

    # faint grid in the plot panel
    grid = []
    for gx in range(696, W, 46):
        grid.append(f'<line x1="{gx}" y1="20" x2="{gx}" y2="280" '
                    f'stroke="{FAINT}" stroke-width="1"/>')
    for gy in range(40, 281, 44):
        grid.append(f'<line x1="684" y1="{gy}" x2="{W-16}" y2="{gy}" '
                    f'stroke="{FAINT}" stroke-width="1"/>')
    parts.append("<g>" + "".join(grid) + "</g>")

    # x-axis of the plot
    axis_y = (BY0 + BY1) / 2
    parts.append(f'<line x1="684" y1="{axis_y:.1f}" x2="{W-16}" y2="{axis_y:.1f}" '
                 f'stroke="{LINE}" stroke-width="1" stroke-opacity="0.6"/>')

    # the curve, both branches
    parts.append(polyline(curve_points(+1), LINE, 1.6))
    parts.append(polyline(curve_points(-1), LINE, 1.6))

    # a single marked point on the curve (a recovered point), in accent
    px = mapx(1.2)
    py = mapy(math.sqrt(1.2 ** 3 + 7))
    parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="{ACCENT}"/>')
    parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="none" '
                 f'stroke="{ACCENT}" stroke-width="1" stroke-opacity="0.5"/>')

    # wordmark (left)
    parts.append(
        f'<text x="60" y="118" font-family="ui-monospace,\'DejaVu Sans Mono\','
        f'Menlo,Consolas,monospace" font-size="46" letter-spacing="6" '
        f'fill="{TEXT}">project nakamoto</text>'
    )
    # accent rule under the wordmark
    parts.append(f'<rect x="62" y="134" width="430" height="2" fill="{ACCENT}"/>')

    # subtitle
    parts.append(
        f'<text x="62" y="168" font-family="ui-monospace,\'DejaVu Sans Mono\','
        f'Menlo,Consolas,monospace" font-size="16" letter-spacing="1" '
        f'fill="{MUTE}">classical cryptanalysis of the K1 elliptic-curve challenge</text>'
    )

    # equation / curves line
    parts.append(
        f'<text x="62" y="214" font-family="ui-monospace,\'DejaVu Sans Mono\','
        f'Menlo,Consolas,monospace" font-size="15" fill="{LINE}">'
        f'y² = x³ + 7 (mod p)</text>'
    )
    parts.append(
        f'<text x="62" y="238" font-family="ui-monospace,\'DejaVu Sans Mono\','
        f'Menlo,Consolas,monospace" font-size="15" fill="{LINE}">'
        f'secp256k1 . qsecp1024k1</text>'
    )

    parts.append("</svg>")
    return "\n".join(parts)


def main() -> int:
    OUT.write_text(build() + "\n")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
