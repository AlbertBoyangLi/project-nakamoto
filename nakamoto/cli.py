"""Command-line interface for Project Nakamoto.

Examples
--------
    python -m nakamoto list
    python -m nakamoto verify secp256k1
    python -m nakamoto estimate secp256k1 --cores 1000000
    python -m nakamoto solve --demo          # solve a small practice curve

The ``solve`` command on a real challenge curve will *start* Pollard's rho
and run until it is interrupted or hits its iteration cap -- it is not
expected to finish. That is the point of the challenge, and the command is
there so the process is real and reproducible, not theatre.
"""

from __future__ import annotations

import argparse
import sys
import time

from . import __version__
from .analysis import feasibility
from .analysis import structure as structure_analysis
from .attacks import baby_step_giant_step, pollard_rho
from .ec import Curve, Point, available, load


def _cmd_list(args: argparse.Namespace) -> int:
    print("Available challenge curves:\n")
    for name in available(include_practice=args.practice):
        c = load(name)
        flag = "verified" if c.source_verified else "UNVERIFIED params"
        print(
            f"  {name:16s} {c.field_bits:>5}-bit field, "
            f"~{c.nominal_classical_security_bits}-bit security  [{flag}]"
        )
    if not args.practice:
        print("\n(use --practice to also list the small benchmark curves)")
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    c = load(args.curve)
    print(f"Verifying {c.name} ...")
    ok = True

    on_curve_G = c.curve.is_on_curve(c.curve.G)
    print(f"  generator on curve: {on_curve_G}")
    ok &= on_curve_G

    on_curve_Q = c.curve.is_on_curve(c.target.Q)
    print(f"  target Q on curve:  {on_curve_Q}")
    ok &= on_curve_Q

    if args.check_order:
        print("  checking n*G == O (may be slow for large curves) ...")
        identity = c.curve.multiply(c.curve.n, c.curve.G).is_infinity
        print(f"  n*G == O:           {identity}")
        ok &= identity

    if not c.source_verified:
        print("\n  NOTE: parameters for this curve are flagged source_verified=false.")
        print("  Re-key them from the authoritative source before trusting a pass.")

    print(f"\nResult: {'OK' if ok else 'FAILED'}")
    return 0 if ok else 1


def _cmd_estimate(args: argparse.Namespace) -> int:
    c = load(args.curve)
    print(feasibility.report(c.curve.n, label=c.name))
    if args.cores:
        est = feasibility.estimate(
            c.curve.n, cores=args.cores, ops_per_core_per_sec=args.ops
        )
        print(
            f"\nCustom scenario: {args.cores} cores @ {args.ops:g} op/s each "
            f"-> {est.human_time()}"
        )
    return 0


def _cmd_analyze(args: argparse.Namespace) -> int:
    c = load(args.curve)
    if not c.source_verified:
        print(
            f"NOTE: {c.name} parameters are flagged source_verified=false; "
            "treat the analysis below as provisional.\n"
        )
    report = structure_analysis.analyze(
        c, trial_bound=args.trial_bound, embedding_cap=args.embedding_cap
    )
    print(report.render())
    return 1 if report.structurally_weak else 0


def _cmd_count(args: argparse.Namespace) -> int:
    from .analysis.point_counting import count_points_bsgs

    c = load(args.curve)
    print(f"Independently counting #E for {c.name} "
          f"({c.curve.p.bit_length()}-bit field) via Shanks-Mestre ...")
    try:
        order = count_points_bsgs(c.curve, max_field_bits=args.max_field_bits)
    except ValueError as e:
        print(f"  {e}")
        return 2
    if order is None:
        print("  could not determine #E within budget.")
        return 1
    print(f"  #E = {order}")
    print(f"  published n = {c.curve.n}  (cofactor h = {c.curve.h})")
    consistent = order == c.curve.n * c.curve.h
    print(f"  #E == n*h : {consistent}")
    return 0 if consistent else 1


def _demo_curve() -> tuple[Curve, Point, int]:
    """A tiny textbook curve for which solving is instant and checkable.

    E: y^2 = x^3 + 2x + 2 over F_17, generator (5, 1) of order 19.
    """
    curve = Curve(p=17, a=2, b=2, gx=5, gy=1, n=19, h=1, name="demo-F17")
    secret = 13
    Q = curve.multiply(secret, curve.G)
    return curve, Q, secret


def _cmd_solve(args: argparse.Namespace) -> int:
    if args.demo:
        curve, Q, secret = _demo_curve()
        print(f"Demo curve {curve.name}, hidden d = {secret} (for checking).")
        t0 = time.time()
        found = baby_step_giant_step(curve, curve.G, Q)
        dt = time.time() - t0
        print(f"BSGS recovered d = {found} in {dt*1e3:.2f} ms")
        found_rho = pollard_rho(curve, curve.G, Q)
        print(f"Pollard rho recovered d = {found_rho}")
        ok = found == secret and found_rho == secret
        print(f"\nResult: {'OK' if ok else 'MISMATCH'}")
        return 0 if ok else 1

    c = load(args.curve)
    order_bits = c.curve.n.bit_length()

    if args.method == "neg":
        from .attacks import pollard_rho_negation

        print(f"Negation-map Pollard rho on {c.name} (~{order_bits}-bit order).")
        found, steps = pollard_rho_negation(c.curve, c.curve.G, c.target.Q)
        print(f"Recovered d = {found}  (steps={steps})" if found is not None
              else f"No solution (steps={steps}).")
        return 0

    if args.method == "pdp":
        from .attacks import ParallelDPSolver

        theta = args.theta_bits or max(4, order_bits // 2 - 2)
        procs = args.processes or None
        print(f"Multiprocess DP search on {c.name} (~{order_bits}-bit order, "
              f"theta=2^-{theta}).")
        solver = ParallelDPSolver(c.curve, c.target.Q, theta_bits=theta,
                                  processes=procs)
        found = solver.solve()
        print(f"Recovered d = {found}  (stored_points={len(solver.store)})"
              if found is not None else "No solution within budget.")
        return 0

    if args.method == "dp":
        from .attacks import solve_with_distinguished_points

        theta = args.theta_bits or max(2, order_bits // 3)
        print(f"Distinguished-points search on {c.name} (~{order_bits}-bit order, "
              f"theta=2^-{theta}).")
        found, stats = solve_with_distinguished_points(
            c.curve, c.curve.G, c.target.Q, theta_bits=theta,
            max_workers=args.max_workers,
        )
        if found is None:
            print(f"No solution within {args.max_workers} workers.")
            return 0
        print(f"Recovered d = {found}")
        print(f"  steps={stats.total_steps}  workers={stats.workers_spawned}  "
              f"stored_points={stats.stored_points}  collisions={stats.collisions}")
        return 0

    print(f"Attempting Pollard's rho on {c.name} (~{order_bits}-bit order).")
    if order_bits > 60:
        print("This is not expected to terminate; Ctrl-C to stop.\n")
        est = feasibility.estimate(c.curve.n, cores=1, ops_per_core_per_sec=2.7e4)
        print(f"Expected time on this single pure-Python core: {est.human_time()}")
        print("(See docs/feasibility.md for why. Running anyway, time-boxed.)\n")
    found = pollard_rho(
        c.curve, c.curve.G, c.target.Q, max_iterations=args.max_iterations
    )
    if found is None:
        print(f"No solution within {args.max_iterations} iterations.")
        return 0
    print(f"Recovered d = {found}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="nakamoto", description="K1 ECDLP challenge toolkit (Project Nakamoto)"
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    pl = sub.add_parser("list", help="list bundled challenge curves")
    pl.add_argument("--practice", action="store_true", help="also list benchmark curves")
    pl.set_defaults(func=_cmd_list)

    pv = sub.add_parser("verify", help="check published parameters are consistent")
    pv.add_argument("curve")
    pv.add_argument(
        "--check-order",
        action="store_true",
        help="also verify n*G == O (slow on big curves)",
    )
    pv.set_defaults(func=_cmd_verify)

    pe = sub.add_parser("estimate", help="estimate attack cost")
    pe.add_argument("curve")
    pe.add_argument("--cores", type=int, default=0, help="custom core count")
    pe.add_argument("--ops", type=float, default=1e7, help="ops/sec/core")
    pe.set_defaults(func=_cmd_estimate)

    pa = sub.add_parser("analyze", help="screen a curve for structural weaknesses")
    pa.add_argument("curve")
    pa.add_argument("--trial-bound", type=int, default=1_000_000)
    pa.add_argument("--embedding-cap", type=int, default=200)
    pa.set_defaults(func=_cmd_analyze)

    pc = sub.add_parser("count", help="independently count #E (Shanks-Mestre)")
    pc.add_argument("curve")
    pc.add_argument("--max-field-bits", type=int, default=50)
    pc.set_defaults(func=_cmd_count)

    ps = sub.add_parser("solve", help="run an attack (demo/practice curve, or time-boxed real)")
    ps.add_argument("curve", nargs="?", default=None, help="curve name (incl. practice-N)")
    ps.add_argument("--demo", action="store_true", help="solve the small demo curve")
    ps.add_argument("--method", choices=["rho", "dp", "pdp", "neg"], default="rho",
                    help="rho = Pollard's rho; dp = distinguished points; "
                         "pdp = multiprocess DP; neg = negation-map rho")
    ps.add_argument("--processes", type=int, default=0, help="worker processes for pdp")
    ps.add_argument("--theta-bits", type=int, default=0, help="DP rarity 2^-theta")
    ps.add_argument("--max-iterations", type=int, default=1_000_000)
    ps.add_argument("--max-workers", type=int, default=1_000_000)
    ps.set_defaults(func=_cmd_solve)

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if getattr(args, "command", None) == "solve" and not args.demo and not args.curve:
        print("solve: provide a curve name or --demo", file=sys.stderr)
        return 2
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
