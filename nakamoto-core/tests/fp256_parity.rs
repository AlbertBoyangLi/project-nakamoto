//! The fixed-limb secp256k1 field must agree bit-for-bit with the biguint
//! reference on add, sub, mul and inverse.

use nakamoto_core::biguint::U;
use nakamoto_core::{field::Fp, fp256, params};

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }
    fn fe(&mut self, p: &U) -> U {
        let limbs = vec![self.next(), self.next(), self.next(), self.next()];
        U::from_limbs(limbs).rem(p)
    }
}

fn p_u() -> U {
    params::secp256k1().fp.p.clone()
}

#[test]
fn roundtrip_conversions() {
    let p = p_u();
    let mut r = Rng(1);
    for _ in 0..200 {
        let x = r.fe(&p);
        assert_eq!(fp256::to_u(&fp256::from_u(&x)), x);
    }
}

#[test]
fn add_matches_reference() {
    let f = Fp::new(p_u());
    let p = p_u();
    let mut r = Rng(2);
    for _ in 0..1000 {
        let a = r.fe(&p);
        let b = r.fe(&p);
        let got = fp256::to_u(&fp256::add(&fp256::from_u(&a), &fp256::from_u(&b)));
        assert_eq!(got, f.add(&a, &b));
    }
}

#[test]
fn sub_matches_reference() {
    let f = Fp::new(p_u());
    let p = p_u();
    let mut r = Rng(3);
    for _ in 0..1000 {
        let a = r.fe(&p);
        let b = r.fe(&p);
        let got = fp256::to_u(&fp256::sub(&fp256::from_u(&a), &fp256::from_u(&b)));
        assert_eq!(got, f.sub(&a, &b));
    }
}

#[test]
fn mul_matches_reference() {
    let f = Fp::new(p_u());
    let p = p_u();
    let mut r = Rng(4);
    for _ in 0..2000 {
        let a = r.fe(&p);
        let b = r.fe(&p);
        let got = fp256::to_u(&fp256::mul(&fp256::from_u(&a), &fp256::from_u(&b)));
        assert_eq!(got, f.mul(&a, &b), "mul mismatch for {a} * {b}");
    }
}

#[test]
fn inv_matches_reference() {
    let f = Fp::new(p_u());
    let p = p_u();
    let mut r = Rng(5);
    for _ in 0..40 {
        let a = r.fe(&p);
        if a.is_zero() {
            continue;
        }
        let got = fp256::to_u(&fp256::inv(&fp256::from_u(&a)));
        assert_eq!(got, f.inv(&a));
        // and a * a^{-1} == 1
        let one = fp256::mul(&fp256::from_u(&a), &fp256::from_u(&got));
        assert_eq!(fp256::to_u(&one), U::one());
    }
}

#[test]
fn edge_values() {
    let p = p_u();
    let pm1 = p.sub(&U::one()); // p-1
    let a = fp256::from_u(&pm1);
    // (p-1) + 1 == 0
    let s = fp256::add(&a, &fp256::from_u(&U::one()));
    assert_eq!(fp256::to_u(&s), U::zero());
    // (p-1)^2 == 1
    let sq = fp256::sqr(&a);
    assert_eq!(fp256::to_u(&sq), U::one());
}
