# The Mathematics

This note gives just enough theory to read the code. It is deliberately
concrete; proofs are left to the references at the end.

## Elliptic curves over a prime field

For a prime `p > 3` and constants `a, b` with `4a³ + 27b² ≠ 0 (mod p)`, the
set of solutions to

```
y² = x³ + a·x + b   (mod p)
```

together with a special "point at infinity" `O`, forms a finite abelian
group. The group operation is the classic chord-and-tangent rule:

- `O` is the identity: `P + O = P`.
- The inverse of `P = (x, y)` is `−P = (x, −y)`.
- To add `P ≠ Q`, draw the line through them; it meets the curve at a third
  point whose reflection in the x-axis is `P + Q`.
- To double `P`, use the tangent at `P` instead.

![group law](img/group_law.gif)

In coordinates, with slope `s`:

```
s = (3·x₁² + a) / (2·y₁)             if P = Q   (doubling)
s = (y₂ − y₁) / (x₂ − x₁)            otherwise  (addition)
x₃ = s² − x₁ − x₂
y₃ = s·(x₁ − x₃) − y₁
```

All arithmetic is modulo `p`; division is multiplication by a modular
inverse. This is exactly what [`nakamoto/ec/curve.py`](../nakamoto/ec/curve.py)
implements, and [`nakamoto/ec/field.py`](../nakamoto/ec/field.py) provides the
field operations (inverse via extended Euclid, square roots via
Tonelli–Shanks).

## Scalar multiplication and the one-way assumption

Repeated addition defines scalar multiplication: `d·P = P + P + … + P` (`d`
times), computed efficiently in `O(log d)` doublings and additions. The map

```
d  ↦  d·G
```

is easy to evaluate but believed hard to invert. Recovering `d` from `Q = d·G`
is the **discrete logarithm** of `Q` to base `G`. The security of ECC rests
entirely on this asymmetry.

## Why it is hard: generic algorithms

For a curve with no special structure, the best known classical attacks are
*generic* - they treat the group as a black box and cannot do better than
about `√n` operations, where `n = ord(G)`:

| Algorithm | Time | Memory | Notes |
|-----------|------|--------|-------|
| Brute force | `O(n)` | `O(1)` | hopeless |
| Baby-step giant-step | `O(√n)` | `O(√n)` | memory kills it at scale |
| Pollard's rho | `O(√n)` | `O(1)` | the practical record-setter |
| Pohlig–Hellman | `O(√(largest prime factor of n))` | - | needs composite/smooth `n` |

**Baby-step giant-step** makes the `√n` cost concrete by meeting in the middle
- writing `d = i·m + j` and matching a table of baby steps `j·P` against the
giant steps `Q − i·(mP)`:

![baby-step giant-step](img/bsgs.gif)

**Pohlig–Hellman** is why the *group order* matters, not just its size: if
`n = p₁^{e₁} · p₂^{e₂} · …`, the discrete log splits into independent sub-logs
and recombines by the Chinese Remainder Theorem, so the real cost is set by the
*largest* prime factor of `n`:

```mermaid
flowchart TD
    A["ECDLP in a group of order<br/>n = p₁^e₁ · p₂^e₂ · …"] --> B1["sub-DLP mod p₁^e₁"]
    A --> B2["sub-DLP mod p₂^e₂"]
    A --> B3["…"]
    B1 --> C1["d ≡ d₁ (mod p₁^e₁)"]
    B2 --> C2["d ≡ d₂ (mod p₂^e₂)"]
    B3 --> C3["…"]
    C1 --> D["CRT ⇒ d (mod n)"]
    C2 --> D
    C3 --> D
    D --> E["cost ≈ √(largest prime factor of n)"]
    style E fill:#193d2a,stroke:#3fb950,color:#eaeaea
```

For a secure curve `n` is prime, so Pohlig–Hellman gives nothing - which is
exactly why Project Nakamoto *factors the order first* (see
[`structure.py`](../nakamoto/analysis/structure.py)).

The `√n` barrier is not a gap waiting to be closed by cleverer engineering;
Shoup proved an `Ω(√p)` lower bound for discrete log in the generic group
model. Beating it requires either (a) structure specific to the curve (a
small or smooth order, an anomalous or supersingular curve, a vulnerable
embedding degree for MOV/Frey–Rück, etc.), or (b) a different model of
computation entirely - a large fault-tolerant quantum computer running
Shor's algorithm, which is out of scope for a *classical* challenge.

## The levers worth checking

Because generic attacks are exhausted at `√n`, any realistic classical hope
depends on the curve *not* being generic. So the first real work is not to
start a hopeless `2¹²⁸` search, but to **look for structure**:

1. **Order factorization.** If `n` is composite with small factors,
   Pohlig–Hellman shreds the problem. secp256k1's order is prime, so this is
   closed there - but for the synthetic `qsecp1024k1` it is the single most
   important thing to verify. A smooth or composite order is essentially the
   only way the 1024-bit instance is solvable by classical means.
2. **Curve pathologies.** Anomalous curves (`#E = p`), supersingular curves,
   and curves with low embedding degree admit sub-exponential or polynomial
   attacks. These are cheap to test for and worth ruling in or out.
3. **Parameter provenance.** "No known private scalar was used to generate
   either point" is a claim to test, not assume. Our job includes checking
   that the published points actually lie on the published curves and that
   the stated order is correct.

This is why the repository leads with validators and an analysis module, not
with a brute-force loop.

## References

- D. Hankerson, A. Menezes, S. Vanstone - *Guide to Elliptic Curve
  Cryptography.*
- J. Pollard - "Monte Carlo methods for index computation (mod p)", 1978.
- P. van Oorschot, M. Wiener - "Parallel collision search with cryptanalytic
  applications", 1999.
- V. Shoup - "Lower bounds for discrete logarithms and related problems", 1997.
- SEC 2: *Recommended Elliptic Curve Domain Parameters* (secp256k1).
