//! secp256k1 group law over the fixed-limb field `fp256`.
//!
//! This is the fast path: the same Jacobian scalar multiplication as
//! `curve.rs`, but every field operation goes through `fp256` (`[u64; 4]`
//! limbs, pseudo-Mersenne reduction) instead of the big-integer reference.
//! It is checked against `curve.rs` in the test suite, and `curvebench`
//! measures the resulting speed-up for a full scalar multiplication.
//!
//! secp256k1 has `a = 0`, so point doubling drops the `a * Z^4` term.

use crate::fp256;
use crate::params;

pub type Fe = [u64; 4];

/// Jacobian point (X : Y : Z); Z == 0 is the identity.
#[derive(Clone, Copy)]
struct Jac {
    x: Fe,
    y: Fe,
    z: Fe,
}

const ZERO: Fe = [0, 0, 0, 0];
const ONE: Fe = [1, 0, 0, 0];

#[inline]
fn is_zero(a: &Fe) -> bool {
    a == &ZERO
}
#[inline]
fn m2(a: &Fe) -> Fe {
    fp256::add(a, a)
}
#[inline]
fn m3(a: &Fe) -> Fe {
    fp256::add(&m2(a), a)
}
#[inline]
fn m4(a: &Fe) -> Fe {
    m2(&m2(a))
}
#[inline]
fn m8(a: &Fe) -> Fe {
    m2(&m4(a))
}

fn jac_double(p: &Jac) -> Jac {
    if is_zero(&p.z) || is_zero(&p.y) {
        return Jac {
            x: ONE,
            y: ONE,
            z: ZERO,
        };
    }
    let yy = fp256::sqr(&p.y);
    let s = m4(&fp256::mul(&p.x, &yy));
    let m = m3(&fp256::sqr(&p.x)); // a = 0
    let x3 = fp256::sub(&fp256::sqr(&m), &m2(&s));
    let yy2 = fp256::sqr(&yy);
    let y3 = fp256::sub(&fp256::mul(&m, &fp256::sub(&s, &x3)), &m8(&yy2));
    let z3 = m2(&fp256::mul(&p.y, &p.z));
    Jac {
        x: x3,
        y: y3,
        z: z3,
    }
}

fn jac_add(p: &Jac, q: &Jac) -> Jac {
    if is_zero(&p.z) {
        return *q;
    }
    if is_zero(&q.z) {
        return *p;
    }
    let z1z1 = fp256::sqr(&p.z);
    let z2z2 = fp256::sqr(&q.z);
    let u1 = fp256::mul(&p.x, &z2z2);
    let u2 = fp256::mul(&q.x, &z1z1);
    let s1 = fp256::mul(&p.y, &fp256::mul(&q.z, &z2z2));
    let s2 = fp256::mul(&q.y, &fp256::mul(&p.z, &z1z1));
    if u1 == u2 {
        if s1 != s2 {
            return Jac {
                x: ONE,
                y: ONE,
                z: ZERO,
            };
        }
        return jac_double(p);
    }
    let h = fp256::sub(&u2, &u1);
    let hh = fp256::sqr(&h);
    let hhh = fp256::mul(&h, &hh);
    let r = fp256::sub(&s2, &s1);
    let v = fp256::mul(&u1, &hh);
    let x3 = fp256::sub(&fp256::sub(&fp256::sqr(&r), &hhh), &m2(&v));
    let y3 = fp256::sub(
        &fp256::mul(&r, &fp256::sub(&v, &x3)),
        &fp256::mul(&s1, &hhh),
    );
    let z3 = fp256::mul(&fp256::mul(&p.z, &q.z), &h);
    Jac {
        x: x3,
        y: y3,
        z: z3,
    }
}

#[inline]
fn bit(k: &Fe, i: usize) -> bool {
    (k[i / 64] >> (i % 64)) & 1 == 1
}

/// Scalar multiplication k*P in affine coordinates; None is the identity.
pub fn scalar_mul(k: &Fe, px: &Fe, py: &Fe) -> Option<(Fe, Fe)> {
    let base = Jac {
        x: *px,
        y: *py,
        z: ONE,
    };
    let mut r = Jac {
        x: ONE,
        y: ONE,
        z: ZERO,
    };
    for i in (0..256).rev() {
        r = jac_double(&r);
        if bit(k, i) {
            r = jac_add(&r, &base);
        }
    }
    if is_zero(&r.z) {
        return None;
    }
    let zinv = fp256::inv(&r.z);
    let zinv2 = fp256::sqr(&zinv);
    let zinv3 = fp256::mul(&zinv2, &zinv);
    Some((fp256::mul(&r.x, &zinv2), fp256::mul(&r.y, &zinv3)))
}

/// Affine point addition (a = 0). `None` is the identity. This is the single
/// operation a Pollard-rho step performs, so its cost sets the walk rate.
pub fn add_affine(p: Option<(Fe, Fe)>, q: &(Fe, Fe)) -> Option<(Fe, Fe)> {
    let (x1, y1) = match p {
        None => return Some(*q),
        Some(v) => v,
    };
    let (x2, y2) = *q;
    if x1 == x2 {
        if is_zero(&fp256::add(&y1, &y2)) {
            return None; // P + (-P)
        }
        // doubling: s = 3 x1^2 / (2 y1)
        let s = fp256::mul(&m3(&fp256::sqr(&x1)), &fp256::inv(&m2(&y1)));
        let x3 = fp256::sub(&fp256::sqr(&s), &m2(&x1));
        let y3 = fp256::sub(&fp256::mul(&s, &fp256::sub(&x1, &x3)), &y1);
        return Some((x3, y3));
    }
    // chord: s = (y2 - y1) / (x2 - x1)
    let s = fp256::mul(&fp256::sub(&y2, &y1), &fp256::inv(&fp256::sub(&x2, &x1)));
    let x3 = fp256::sub(&fp256::sub(&fp256::sqr(&s), &x1), &x2);
    let y3 = fp256::sub(&fp256::mul(&s, &fp256::sub(&x1, &x3)), &y1);
    Some((x3, y3))
}

/// The secp256k1 generator in fixed-limb form.
pub fn generator() -> (Fe, Fe) {
    let c = params::secp256k1();
    match &c.g {
        crate::curve::Point::Affine { x, y } => (fp256::from_u(x), fp256::from_u(y)),
        crate::curve::Point::Infinity => unreachable!(),
    }
}

/// The group order n in fixed-limb form.
pub fn order() -> Fe {
    fp256::from_u(&params::secp256k1().n)
}
