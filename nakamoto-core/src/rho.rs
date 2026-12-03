//! Pollard's rho for ECDLP - scaffold mirroring `nakamoto/attacks/pollard_rho.py`.
//!
//! Single-thread r-adding walk with Floyd cycle detection. Correct and matches
//! the Python reference on small curves. The Phase-2 performance work (fixed
//! limbs, Montgomery, negation map, distinguished points, threads, GPU) layers
//! on top - see the crate README.

use crate::biguint::U;
use crate::curve::{Curve, Point};

/// SplitMix64 - a tiny reproducible PRNG so we need no `rand` dependency.
struct SplitMix64 {
    state: u64,
}
impl SplitMix64 {
    fn new(seed: u64) -> Self {
        SplitMix64 { state: seed }
    }
    fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }
    fn below(&mut self, n: &U) -> U {
        let limbs: Vec<u64> = (0..4).map(|_| self.next_u64()).collect();
        U::from_limbs(limbs).rem(n)
    }
}

fn branch(pt: &Point, branches: u64) -> usize {
    match pt {
        Point::Infinity => 0,
        Point::Affine { x, .. } => {
            let d = x.rem(&U::from_u64(branches)).to_u64();
            (d % branches) as usize
        }
    }
}

/// Recover d with Q = d*P, or None.
pub fn pollard_rho(curve: &Curve, p: &Point, q: &Point) -> Option<U> {
    let n = &curve.n;
    let branches = 32u64;

    for attempt in 0..16u64 {
        let mut rng = SplitMix64::new(0x00C0_FFEE + attempt);
        let mut steps: Vec<(U, U, Point)> = Vec::with_capacity(branches as usize);
        for _ in 0..branches {
            let c = rng.below(n);
            let d = rng.below(n);
            let r = curve.add(&curve.mul(&c, p), &curve.mul(&d, q));
            steps.push((c, d, r));
        }

        let step = |pt: &Point, a: &U, b: &U| -> (Point, U, U) {
            let s = branch(pt, branches);
            let (c, d, r) = &steps[s];
            (curve.add(pt, r), a.modadd(c, n), b.modadd(d, n))
        };

        let a0 = rng.below(n);
        let b0 = rng.below(n);
        let start = curve.add(&curve.mul(&a0, p), &curve.mul(&b0, q));
        let (mut xt, mut at, mut bt) = (start.clone(), a0.clone(), b0.clone());
        let (mut xh, mut ah, mut bh) = (start, a0, b0);

        for _ in 0..2_000_000u64 {
            let t = step(&xt, &at, &bt);
            xt = t.0;
            at = t.1;
            bt = t.2;
            let h1 = step(&xh, &ah, &bh);
            let h2 = step(&h1.0, &h1.1, &h1.2);
            xh = h2.0;
            ah = h2.1;
            bh = h2.2;

            if xt == xh {
                let db = bh.modsub(&bt, n);
                if db.is_zero() {
                    break;
                }
                let da = at.modsub(&ah, n);
                let two = U::from_u64(2);
                let dinv = db.modpow(&n.sub(&two), n);
                let d = da.modmul(&dinv, n);
                if curve.mul(&d, p) == *q {
                    return Some(d);
                }
                break;
            }
        }
    }
    None
}
