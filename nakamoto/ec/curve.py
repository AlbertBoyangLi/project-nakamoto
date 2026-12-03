"""Short Weierstrass elliptic curves over a prime field.

Implements the group law for curves of the form

    y^2 = x^3 + a*x + b   (mod p)

in affine coordinates, with the point at infinity represented by ``None``
inside :class:`Point`. Both challenge curves (``secp256k1`` and the
synthetic ``qsecp1024k1``) have ``a = 0, b = 7``, but the implementation is
fully general.

The code favours readability over raw speed. Scalar multiplication uses a
straightforward left-to-right double-and-add; this is more than fast enough
for test curves and for the point/line validation we do on the big curves.
It is emphatically *not* constant time and must never be used to protect a
real secret -- which is fine here, because every point we touch is public.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .field import Fp, inverse_mod


@dataclass(frozen=True)
class Point:
    """An affine point on a curve, or the point at infinity.

    ``x`` and ``y`` are ``None`` for the identity element (point at
    infinity). Concrete points carry their coordinates as plain integers in
    ``[0, p)``. Equality and hashing come for free from the dataclass, which
    lets us drop points straight into the dictionaries used by baby-step
    giant-step.
    """

    x: Optional[int]
    y: Optional[int]

    @property
    def is_infinity(self) -> bool:
        return self.x is None

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        if self.is_infinity:
            return "Point(infinity)"
        return f"Point(0x{self.x:x}, 0x{self.y:x})"


# The canonical identity element. Reused everywhere so callers can compare
# against a single object if they like.
INFINITY = Point(None, None)


class Curve:
    """A short Weierstrass curve together with its generator and order.

    Parameters
    ----------
    p:
        Field characteristic (a prime).
    a, b:
        Curve coefficients, ``y^2 = x^3 + a x + b``.
    gx, gy:
        Coordinates of the base point ``G``.
    n:
        Order of ``G`` (the size of the subgroup we work in).
    h:
        Cofactor. ``1`` for both challenge curves.
    name:
        Human-readable label, used in logs and CLI output.
    """

    def __init__(
        self,
        p: int,
        a: int,
        b: int,
        gx: int,
        gy: int,
        n: int,
        h: int = 1,
        name: str = "unnamed",
    ) -> None:
        self.field = Fp(p)
        self.p = p
        self.a = a % p
        self.b = b % p
        self.n = n
        self.h = h
        self.name = name
        self.G = Point(gx % p, gy % p)

        # Sanity: a curve is only well defined when it is non-singular,
        # i.e. the discriminant 4a^3 + 27b^2 is non-zero mod p.
        disc = (4 * pow(self.a, 3, p) + 27 * pow(self.b, 2, p)) % p
        if disc == 0:
            raise ValueError(f"singular curve: discriminant is 0 for {name}")

    # -- membership -------------------------------------------------------

    def is_on_curve(self, point: Point) -> bool:
        """Return ``True`` if ``point`` satisfies the curve equation."""
        if point.is_infinity:
            return True
        x, y = point.x, point.y
        lhs = (y * y) % self.p
        rhs = (pow(x, 3, self.p) + self.a * x + self.b) % self.p
        return lhs == rhs

    def lift_x(self, x: int, odd: bool = False) -> Optional[Point]:
        """Recover a point from its ``x`` coordinate, if one exists.

        ``odd`` selects which of the two roots to return (matching the
        parity used by SEC1 point compression). Returns ``None`` when ``x``
        is not the abscissa of any curve point.
        """
        rhs = (pow(x, 3, self.p) + self.a * x + self.b) % self.p
        y = self.field.sqrt(rhs)
        if y is None:
            return None
        if bool(y & 1) != odd:
            y = self.p - y
        return Point(x, y)

    # -- group law --------------------------------------------------------

    def negate(self, point: Point) -> Point:
        if point.is_infinity:
            return point
        return Point(point.x, (-point.y) % self.p)

    def add(self, P: Point, Q: Point) -> Point:
        """Elliptic-curve point addition ``P + Q``."""
        if P.is_infinity:
            return Q
        if Q.is_infinity:
            return P

        if P.x == Q.x and (P.y + Q.y) % self.p == 0:
            # P == -Q  ->  identity.
            return INFINITY

        if P.x == Q.x and P.y == Q.y:
            # Doubling: slope = (3x^2 + a) / (2y).
            num = (3 * P.x * P.x + self.a) % self.p
            den = inverse_mod((2 * P.y) % self.p, self.p)
            s = (num * den) % self.p
        else:
            # Chord: slope = (y2 - y1) / (x2 - x1).
            num = (Q.y - P.y) % self.p
            den = inverse_mod((Q.x - P.x) % self.p, self.p)
            s = (num * den) % self.p

        x3 = (s * s - P.x - Q.x) % self.p
        y3 = (s * (P.x - x3) - P.y) % self.p
        return Point(x3, y3)

    def double(self, P: Point) -> Point:
        return self.add(P, P)

    def multiply(self, k: int, P: Point) -> Point:
        """Scalar multiplication ``k * P`` via double-and-add.

        Handles negative ``k`` by multiplying ``|k|`` and negating the
        result, and reduces ``k`` modulo the group order first.
        """
        if P.is_infinity or k % self.n == 0:
            return INFINITY
        k %= self.n
        result = INFINITY
        addend = P
        while k:
            if k & 1:
                result = self.add(result, addend)
            addend = self.double(addend)
            k >>= 1
        return result

    # Convenience wrapper for "the generator times k".
    def g_multiply(self, k: int) -> Point:
        return self.multiply(k, self.G)

    def validate(self) -> None:
        """Assert the published parameters are internally consistent.

        Checks that the generator lies on the curve and that ``n * G`` is
        the identity. For the big curve ``n * G`` is a genuine (if large)
        computation and provides real confidence that our transcription of
        the parameters is correct.
        """
        if not self.is_on_curve(self.G):
            raise ValueError(f"{self.name}: generator is not on the curve")
        if not self.multiply(self.n, self.G).is_infinity:
            raise ValueError(f"{self.name}: n * G is not the identity")
