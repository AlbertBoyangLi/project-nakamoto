"""Structural security analysis of a challenge curve.

Generic attacks are stuck at sqrt(n). The only classical way an instance of
this size becomes solvable is if the curve is *not* generic -- if its order
is smooth/composite, or if it is one of the known weak families. This module
runs exactly those cheap, decisive checks and returns a verdict.

Checks performed
----------------
1. **Hasse bound** -- is ``#E`` consistent with the field size? A transcription
   error usually shows up here first.
2. **Order primality / factorization** -- the Pohlig-Hellman lever. A prime
   order closes it; a smooth order blows the challenge wide open.
3. **Anomalous curve** -- ``#E == p`` enables the Smart/SSSA attack (discrete
   log in linear time via the p-adic / Semaev-Smart-Satoh-Araki lift).
4. **Supersingular curve** -- trace ``t == 0`` gives embedding degree <= 2 and
   a feasible MOV/Frey-Ruck reduction to a finite-field DLP.
5. **Embedding degree** -- the smallest ``k`` with ``n | p^k - 1``. If small,
   MOV/Frey-Ruck maps ECDLP into ``F_{p^k}*`` where index calculus applies.

For secp256k1 the expected verdict is: order prime, not anomalous, not
supersingular, enormous embedding degree -- i.e. no structural weakness, and
the generic sqrt(n) wall stands. Proving that locally, with code, is the
honest deliverable for this phase.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isqrt

from ..ec.params import ChallengeCurve
from . import factoring


@dataclass
class StructureReport:
    name: str
    p: int
    order_E: int           # #E = n * h
    n: int                 # order of G
    trace: int             # t = p + 1 - #E
    hasse_ok: bool
    order_is_prime: bool
    factorization: dict[int, int]
    fully_factored: bool
    largest_factor_bits: int
    anomalous: bool
    supersingular: bool
    embedding_degree: int | None   # None => greater than the search cap
    embedding_cap: int
    weaknesses: list[str] = field(default_factory=list)

    @property
    def structurally_weak(self) -> bool:
        return bool(self.weaknesses)

    def render(self) -> str:
        lines = [
            f"Structural analysis: {self.name}",
            "=" * (21 + len(self.name)),
            f"  field prime p         : {self.p.bit_length()}-bit",
            f"  curve order #E        : {self.order_E.bit_length()}-bit",
            f"  subgroup order n      : {self.n.bit_length()}-bit",
            f"  trace of Frobenius t  : {self.trace.bit_length()}-bit"
            + (" (= 0)" if self.trace == 0 else ""),
            f"  Hasse bound holds     : {self.hasse_ok}",
            f"  order n is prime      : {self.order_is_prime}",
        ]
        if not self.order_is_prime:
            lines.append(
                f"  largest prime factor  : {self.largest_factor_bits}-bit"
                f"{'' if self.fully_factored else ' (partial, budget hit)'}"
            )
        lines += [
            f"  anomalous (#E == p)   : {self.anomalous}",
            f"  supersingular (t==0)  : {self.supersingular}",
            f"  embedding degree k    : "
            + (f"{self.embedding_degree}" if self.embedding_degree is not None
               else f">{self.embedding_cap} (no small k found)"),
            "",
        ]
        if self.structurally_weak:
            lines.append("  VERDICT: structural weakness found ->")
            for w in self.weaknesses:
                lines.append(f"    - {w}")
        else:
            lines.append(
                "  VERDICT: no structural weakness found; the generic "
                "sqrt(n) barrier stands."
            )
        return "\n".join(lines)


def trace_of_frobenius(p: int, order_E: int) -> int:
    """t = p + 1 - #E."""
    return p + 1 - order_E


def hasse_ok(p: int, order_E: int) -> bool:
    """Check |#E - (p + 1)| <= 2*sqrt(p)."""
    return abs(order_E - (p + 1)) <= 2 * isqrt(p) + 1


def embedding_degree(n: int, p: int, cap: int = 200) -> int | None:
    """Smallest ``k`` in ``1..cap`` with ``n | p^k - 1``; ``None`` if none.

    This is the multiplicative order of ``p`` modulo ``n``. A small value
    makes the MOV/Frey-Ruck reduction practical; a value beyond the cap is
    the hallmark of a safe curve (secp256k1's is astronomically large).
    """
    if n <= 1:
        return None
    acc = p % n
    for k in range(1, cap + 1):
        if acc == 1:
            return k
        acc = (acc * p) % n
    return None


def analyze(
    challenge: ChallengeCurve,
    trial_bound: int = 1_000_000,
    embedding_cap: int = 200,
) -> StructureReport:
    """Run all structural checks on a loaded challenge curve."""
    curve = challenge.curve
    p = curve.p
    n = curve.n
    h = curve.h
    order_E = n * h

    t = trace_of_frobenius(p, order_E)
    h_ok = hasse_ok(p, order_E)

    prime_n = factoring.is_probable_prime(n)
    if prime_n:
        facts: dict[int, int] = {n: 1}
        fully = True
    else:
        facts, fully = factoring.factorize(n, trial_bound=trial_bound)
    largest = factoring.largest_prime_factor(facts)

    anomalous = order_E == p
    supersingular = (t % p == 0)  # over a prime field this means t == 0
    k = embedding_degree(n, p, cap=embedding_cap)

    weaknesses: list[str] = []
    if not h_ok:
        weaknesses.append(
            "Hasse bound violated -- parameters are inconsistent "
            "(likely a transcription error); fix before trusting anything else."
        )
    if anomalous:
        weaknesses.append(
            "Anomalous curve (#E == p): Smart/SSSA attack solves ECDLP in "
            "polynomial time."
        )
    if supersingular:
        weaknesses.append(
            "Supersingular (trace 0): embedding degree <= 2, MOV/Frey-Ruck "
            "reduction to a finite-field DLP is feasible."
        )
    if k is not None and k <= embedding_cap:
        weaknesses.append(
            f"Small embedding degree k={k}: MOV/Frey-Ruck maps ECDLP into "
            f"F_(p^{k})*, where index calculus is sub-exponential."
        )
    if not prime_n and largest.bit_length() <= 96:
        weaknesses.append(
            f"Order is {largest.bit_length()}-bit-smooth: Pohlig-Hellman "
            "reduces the problem to small-subgroup logs."
        )

    return StructureReport(
        name=curve.name,
        p=p,
        order_E=order_E,
        n=n,
        trace=t,
        hasse_ok=h_ok,
        order_is_prime=prime_n,
        factorization=facts,
        fully_factored=fully,
        largest_factor_bits=largest.bit_length(),
        anomalous=anomalous,
        supersingular=supersingular,
        embedding_degree=k,
        embedding_cap=embedding_cap,
        weaknesses=weaknesses,
    )
