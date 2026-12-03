"""Tests for the structural weakness analysis."""

from nakamoto.analysis import structure
from nakamoto.analysis.structure import embedding_degree, hasse_ok, trace_of_frobenius
from nakamoto.ec import Curve, load
from nakamoto.ec.params import ChallengeCurve, Target


def _wrap(curve: Curve) -> ChallengeCurve:
    # analyze() takes a ChallengeCurve; the target is irrelevant to structure.
    return ChallengeCurve(
        curve=curve,
        target=Target(label="t", Q=curve.G),
        nominal_classical_security_bits=0,
        source_verified=True,
        field_bits=curve.p.bit_length(),
    )


def test_trace_and_hasse_helpers():
    # secp256k1-ish sanity on a tiny curve.
    assert trace_of_frobenius(5, 6) == 0
    assert hasse_ok(5, 6)
    assert not hasse_ok(5, 100)


def test_embedding_degree_small():
    # p=5, n=6: 5^2 = 25 ≡ 1 (mod 6) -> k = 2.
    assert embedding_degree(6, 5) == 2
    # A large prime order should have no small embedding degree.
    c = load("secp256k1")
    assert embedding_degree(c.curve.n, c.curve.p, cap=200) is None


def test_supersingular_curve_flagged_weak():
    # y^2 = x^3 + 1 over F_5 is supersingular: #E = 6, trace 0.
    curve = Curve(p=5, a=0, b=1, gx=0, gy=1, n=6, h=1, name="ss-F5")
    report = structure.analyze(_wrap(curve))
    assert report.supersingular
    assert report.trace == 0
    assert report.structurally_weak
    # Embedding degree 2 should also be reported.
    assert report.embedding_degree == 2


def test_secp256k1_has_no_structural_weakness():
    c = load("secp256k1")
    report = structure.analyze(c)
    assert report.order_is_prime
    assert not report.anomalous
    assert not report.supersingular
    assert report.embedding_degree is None
    assert not report.structurally_weak
    assert report.hasse_ok
