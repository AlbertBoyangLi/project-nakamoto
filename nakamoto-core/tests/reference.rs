//! Reference-parity tests: nakamoto-core must agree with the Python oracle.

use nakamoto_core::biguint::U;
use nakamoto_core::curve::Point;
use nakamoto_core::{params, rho};

#[test]
fn generator_on_curve() {
    let c = params::secp256k1();
    assert!(c.is_on_curve(&c.g));
}

#[test]
fn two_g_matches_sec2() {
    let c = params::secp256k1();
    let exp = Point::affine(
        U::from_hex("c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5"),
        U::from_hex("1ae168fea63dc339a3c58419466ceaeef7f632653266d0e1236431a950cfe52a"),
    );
    assert_eq!(c.double(&c.g), exp);
}

#[test]
fn n_times_g_is_identity() {
    let c = params::secp256k1();
    assert!(c.mul_g(&c.n).is_infinity());
}

#[test]
fn k1_target_is_on_curve() {
    let c = params::secp256k1();
    let (qx, qy) = params::secp256k1_target();
    assert!(c.is_on_curve(&Point::affine(qx, qy)));
}

#[test]
fn scalar_mult_matches_repeated_addition() {
    let c = params::demo_f17();
    let mut acc = Point::Infinity;
    for k in 0u64..19 {
        assert_eq!(c.mul_g(&U::from_u64(k)), acc);
        acc = c.add(&acc, &c.g);
    }
}

#[test]
fn rho_recovers_demo_log() {
    let c = params::demo_f17();
    let secret = U::from_u64(13);
    let q = c.mul_g(&secret);
    assert_eq!(rho::pollard_rho(&c, &c.g, &q), Some(secret));
}

#[test]
fn biguint_divmod_roundtrip() {
    let a = U::from_hex("fedcba9876543210fedcba9876543210");
    let d = U::from_hex("12345678");
    let (q, r) = a.divmod(&d);
    // q*d + r == a, and r < d
    assert_eq!(q.mul(&d).add(&r), a);
    assert_eq!(r.cmp(&d), std::cmp::Ordering::Less);
}
