"""Montgomery modular arithmetic -- reference for the compiled core.

Modular reduction is the hot path of any ECDLP engine: a Pollard-rho step is
a handful of multiplications and one modular inverse (batched away in
practice), each reduced modulo a 256-bit (or 1024-bit) prime. Montgomery
multiplication replaces the expensive division in ``a*b mod p`` with cheap
shifts and multiplications, and is the standard choice for fast field
arithmetic in C/assembly and on GPUs.

In pure Python this class is **not** faster than the built-in ``%`` operator
(CPython's big-int division is already C). Its purpose is to be the exact,
test-locked specification of the reduction that the planned compiled engine
(`nakamoto-core`, see docs/acceleration.md) implements in fixed-width limbs.
Every value round-trips through :meth:`to_montgomery` / :meth:`from_montgomery`
and must agree bit-for-bit with ordinary modular arithmetic -- which the test
suite checks.
"""

from __future__ import annotations


class MontgomeryContext:
    """Montgomery arithmetic modulo an odd prime ``p``.

    ``R = 2**(limbs*64)`` is the smallest power of 2^64 exceeding ``p``; all
    Montgomery representatives are ``a*R mod p``.
    """

    def __init__(self, p: int, limb_bits: int = 64) -> None:
        if p % 2 == 0:
            raise ValueError("Montgomery arithmetic requires an odd modulus")
        self.p = p
        self.limb_bits = limb_bits
        self.limbs = (p.bit_length() + limb_bits - 1) // limb_bits
        self.R = 1 << (self.limbs * limb_bits)
        self.R_mask = self.R - 1
        # p' = -p^{-1} mod R  (so that (T + (T*p' mod R)*p) is divisible by R)
        self.p_inv = (-pow(p, -1, self.R)) % self.R
        self.R2 = (self.R * self.R) % p  # for converting into Montgomery form
        self.one_mont = self.R % p

    def to_montgomery(self, a: int) -> int:
        """Map ``a`` into Montgomery form: ``a*R mod p``."""
        return self.redc((a % self.p) * self.R2)

    def from_montgomery(self, a_mont: int) -> int:
        """Map a Montgomery representative back to an ordinary residue."""
        return self.redc(a_mont)

    def redc(self, t: int) -> int:
        """Montgomery reduction: given ``t < p*R``, return ``t*R^-1 mod p``."""
        m = ((t & self.R_mask) * self.p_inv) & self.R_mask
        u = (t + m * self.p) >> (self.limbs * self.limb_bits)
        if u >= self.p:
            u -= self.p
        return u

    def mul(self, a_mont: int, b_mont: int) -> int:
        """Montgomery product of two representatives."""
        return self.redc(a_mont * b_mont)

    def add(self, a_mont: int, b_mont: int) -> int:
        s = a_mont + b_mont
        return s - self.p if s >= self.p else s

    def sub(self, a_mont: int, b_mont: int) -> int:
        d = a_mont - b_mont
        return d + self.p if d < 0 else d

    def pow(self, a_mont: int, e: int) -> int:
        """Montgomery exponentiation by square-and-multiply."""
        result = self.one_mont
        base = a_mont
        while e:
            if e & 1:
                result = self.mul(result, base)
            base = self.mul(base, base)
            e >>= 1
        return result
