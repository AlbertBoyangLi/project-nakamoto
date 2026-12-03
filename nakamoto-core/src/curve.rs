//! Short-Weierstrass group law, mirroring `nakamoto/ec/curve.py`.
//!
//! The affine `add`/`double` are the reference group law. Scalar
//! multiplication runs in Jacobian coordinates so a full `n*G` needs only one
//! field inversion instead of hundreds — which keeps even the 256-bit tests
//! fast in a debug build.

use crate::biguint::U;
use crate::field::Fp;

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Point {
    Infinity,
    Affine { x: U, y: U },
}

impl Point {
    pub fn affine(x: U, y: U) -> Self {
        Point::Affine { x, y }
    }
    pub fn is_infinity(&self) -> bool {
        matches!(self, Point::Infinity)
    }
}

#[derive(Clone)]
pub struct Curve {
    pub fp: Fp,
    pub a: U,
    pub b: U,
    pub n: U,
    pub g: Point,
}

// Jacobian point (X : Y : Z); Z == 0 is the identity.
struct Jac {
    x: U,
    y: U,
    z: U,
}

impl Curve {
    pub fn new(p: U, a: U, b: U, gx: U, gy: U, n: U) -> Self {
        Curve {
            fp: Fp::new(p),
            a,
            b,
            n,
            g: Point::affine(gx, gy),
        }
    }

    pub fn is_on_curve(&self, pt: &Point) -> bool {
        match pt {
            Point::Infinity => true,
            Point::Affine { x, y } => {
                let lhs = self.fp.mul(y, y);
                let x3 = self.fp.mul(&self.fp.mul(x, x), x);
                let rhs = self
                    .fp
                    .add(&self.fp.add(&x3, &self.fp.mul(&self.a, x)), &self.b);
                lhs == rhs
            }
        }
    }

    pub fn negate(&self, pt: &Point) -> Point {
        match pt {
            Point::Infinity => Point::Infinity,
            Point::Affine { x, y } => Point::affine(x.clone(), self.fp.sub(&U::zero(), y)),
        }
    }

    pub fn add(&self, p: &Point, q: &Point) -> Point {
        match (p, q) {
            (Point::Infinity, _) => q.clone(),
            (_, Point::Infinity) => p.clone(),
            (Point::Affine { x: x1, y: y1 }, Point::Affine { x: x2, y: y2 }) => {
                if x1 == x2 && self.fp.add(y1, y2).is_zero() {
                    return Point::Infinity;
                }
                let s = if x1 == x2 && y1 == y2 {
                    let num = self
                        .fp
                        .add(&self.fp.mul(&U::from_u64(3), &self.fp.mul(x1, x1)), &self.a);
                    let den = self.fp.inv(&self.fp.mul(&U::from_u64(2), y1));
                    self.fp.mul(&num, &den)
                } else {
                    let num = self.fp.sub(y2, y1);
                    let den = self.fp.inv(&self.fp.sub(x2, x1));
                    self.fp.mul(&num, &den)
                };
                let x3 = self.fp.sub(&self.fp.sub(&self.fp.mul(&s, &s), x1), x2);
                let y3 = self.fp.sub(&self.fp.mul(&s, &self.fp.sub(x1, &x3)), y1);
                Point::affine(x3, y3)
            }
        }
    }

    pub fn double(&self, p: &Point) -> Point {
        self.add(p, p)
    }

    // --- Jacobian helpers (internal) -------------------------------------

    fn to_jac(&self, p: &Point) -> Jac {
        match p {
            Point::Infinity => Jac {
                x: U::one(),
                y: U::one(),
                z: U::zero(),
            },
            Point::Affine { x, y } => Jac {
                x: x.clone(),
                y: y.clone(),
                z: U::one(),
            },
        }
    }

    fn jac_double(&self, p: &Jac) -> Jac {
        let f = &self.fp;
        if p.z.is_zero() || p.y.is_zero() {
            return Jac {
                x: U::one(),
                y: U::one(),
                z: U::zero(),
            };
        }
        let yy = f.mul(&p.y, &p.y);
        let s = f.mul(&U::from_u64(4), &f.mul(&p.x, &yy));
        let z2 = f.mul(&p.z, &p.z);
        let z4 = f.mul(&z2, &z2);
        let m = f.add(
            &f.mul(&U::from_u64(3), &f.mul(&p.x, &p.x)),
            &f.mul(&self.a, &z4),
        );
        let x3 = f.sub(&f.mul(&m, &m), &f.mul(&U::from_u64(2), &s));
        let yy2 = f.mul(&yy, &yy);
        let y3 = f.sub(&f.mul(&m, &f.sub(&s, &x3)), &f.mul(&U::from_u64(8), &yy2));
        let z3 = f.mul(&U::from_u64(2), &f.mul(&p.y, &p.z));
        Jac {
            x: x3,
            y: y3,
            z: z3,
        }
    }

    fn jac_add(&self, p: &Jac, q: &Jac) -> Jac {
        let f = &self.fp;
        if p.z.is_zero() {
            return Jac {
                x: q.x.clone(),
                y: q.y.clone(),
                z: q.z.clone(),
            };
        }
        if q.z.is_zero() {
            return Jac {
                x: p.x.clone(),
                y: p.y.clone(),
                z: p.z.clone(),
            };
        }
        let z1z1 = f.mul(&p.z, &p.z);
        let z2z2 = f.mul(&q.z, &q.z);
        let u1 = f.mul(&p.x, &z2z2);
        let u2 = f.mul(&q.x, &z1z1);
        let s1 = f.mul(&p.y, &f.mul(&q.z, &z2z2));
        let s2 = f.mul(&q.y, &f.mul(&p.z, &z1z1));
        if u1 == u2 {
            if s1 != s2 {
                return Jac {
                    x: U::one(),
                    y: U::one(),
                    z: U::zero(),
                };
            }
            return self.jac_double(p);
        }
        let h = f.sub(&u2, &u1);
        let hh = f.mul(&h, &h);
        let hhh = f.mul(&h, &hh);
        let r = f.sub(&s2, &s1);
        let v = f.mul(&u1, &hh);
        let x3 = f.sub(&f.sub(&f.mul(&r, &r), &hhh), &f.mul(&U::from_u64(2), &v));
        let y3 = f.sub(&f.mul(&r, &f.sub(&v, &x3)), &f.mul(&s1, &hhh));
        let z3 = f.mul(&f.mul(&p.z, &q.z), &h);
        Jac {
            x: x3,
            y: y3,
            z: z3,
        }
    }

    fn jac_to_affine(&self, p: &Jac) -> Point {
        if p.z.is_zero() {
            return Point::Infinity;
        }
        let f = &self.fp;
        let zinv = f.inv(&p.z);
        let zinv2 = f.mul(&zinv, &zinv);
        let zinv3 = f.mul(&zinv2, &zinv);
        Point::affine(f.mul(&p.x, &zinv2), f.mul(&p.y, &zinv3))
    }

    /// Scalar multiplication k*P via Jacobian double-and-add.
    pub fn mul(&self, k: &U, p: &Point) -> Point {
        if p.is_infinity() || k.is_zero() {
            return Point::Infinity;
        }
        let pj = self.to_jac(p);
        let mut r = Jac {
            x: U::one(),
            y: U::one(),
            z: U::zero(),
        };
        let bl = k.bit_len();
        for i in (0..bl).rev() {
            r = self.jac_double(&r);
            if k.bit(i) {
                r = self.jac_add(&r, &pj);
            }
        }
        self.jac_to_affine(&r)
    }

    pub fn mul_g(&self, k: &U) -> Point {
        self.mul(k, &self.g)
    }

    /// Recover a point from x (even/odd selects the root). p ≡ 3 (mod 4).
    pub fn lift_x(&self, x: &U, odd: bool) -> Option<Point> {
        let x3 = self.fp.mul(&self.fp.mul(x, x), x);
        let rhs = self
            .fp
            .add(&self.fp.add(&x3, &self.fp.mul(&self.a, x)), &self.b);
        let y = self.fp.sqrt(&rhs)?;
        let y = if y.is_odd() != odd {
            self.fp.p.sub(&y)
        } else {
            y
        };
        Some(Point::affine(x.clone(), y))
    }
}
