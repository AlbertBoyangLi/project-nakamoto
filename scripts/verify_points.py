#!/usr/bin/env python3
"""Standalone parameter validator for the challenge curves.

Run this after editing any file in ``data/``. For each curve it checks:

  * the generator G lies on the curve,
  * the target Q lies on the curve,
  * (optionally) n * G == O, the single strongest check that the order and
    generator were transcribed correctly.

Usage:
    python scripts/verify_points.py                # all curves, skip slow n*G
    python scripts/verify_points.py --check-order  # include n*G == O
    python scripts/verify_points.py secp256k1      # one curve
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Make the package importable when run as a bare script.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nakamoto.ec import available, load  # noqa: E402


def check(name: str, check_order: bool) -> bool:
    c = load(name)
    print(f"[{name}] field={c.field_bits}-bit  security≈{c.nominal_classical_security_bits}-bit")
    ok = True

    g_ok = c.curve.is_on_curve(c.curve.G)
    print(f"  G on curve : {g_ok}")
    ok &= g_ok

    q_ok = c.curve.is_on_curve(c.target.Q)
    print(f"  Q on curve : {q_ok}")
    ok &= q_ok

    if check_order:
        o_ok = c.curve.multiply(c.curve.n, c.curve.G).is_infinity
        print(f"  n*G == O   : {o_ok}")
        ok &= o_ok

    if not c.source_verified:
        print("  (parameters flagged source_verified=false)")
    print(f"  => {'PASS' if ok else 'FAIL'}\n")
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("curve", nargs="?", help="curve name; default: all")
    ap.add_argument("--check-order", action="store_true", help="also verify n*G == O")
    args = ap.parse_args()

    names = [args.curve] if args.curve else available()
    all_ok = all(check(n, args.check_order) for n in names)
    print("ALL PASS" if all_ok else "SOME CHECKS FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
