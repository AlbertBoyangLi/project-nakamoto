//! The fixed-limb secp256k1 curve (ec256) must match the biguint curve.

use nakamoto_core::biguint::U;
use nakamoto_core::curve::Point;
use nakamoto_core::{ec256, fp256, params};

fn ref_affine(k: &U) -> Option<([u64; 4], [u64; 4])> {
    match params::secp256k1().mul_g(k) {
        Point::Infinity => None,
        Point::Affine { x, y } => Some((fp256::from_u(&x), fp256::from_u(&y))),
    }
}

#[test]
fn two_g_matches_known_answer() {
    let (gx, gy) = ec256::generator();
    let two_g = ec256::scalar_mul(&[2, 0, 0, 0], &gx, &gy).unwrap();
    let expect_x = fp256::from_u(&U::from_hex(
        "c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5",
    ));
    let expect_y = fp256::from_u(&U::from_hex(
        "1ae168fea63dc339a3c58419466ceaeef7f632653266d0e1236431a950cfe52a",
    ));
    assert_eq!(two_g, (expect_x, expect_y));
}

#[test]
fn n_times_g_is_identity() {
    let (gx, gy) = ec256::generator();
    let n = ec256::order();
    assert!(ec256::scalar_mul(&n, &gx, &gy).is_none());
}

#[test]
fn affine_addition_matches_reference() {
    let (gx, gy) = ec256::generator();
    let g = (gx, gy);
    // G + G via add_affine equals 2G
    let two_g = ec256::add_affine(Some(g), &g).unwrap();
    assert_eq!(two_g, ec256::scalar_mul(&[2, 0, 0, 0], &gx, &gy).unwrap());
    // 2G + G equals 3G
    let three_g = ec256::add_affine(Some(two_g), &g).unwrap();
    assert_eq!(three_g, ec256::scalar_mul(&[3, 0, 0, 0], &gx, &gy).unwrap());
    // identity behaviour
    assert_eq!(ec256::add_affine(None, &g), Some(g));
    // G + (-G) = identity
    let neg_g = (gx, fp256::sub(&[0, 0, 0, 0], &gy));
    assert!(ec256::add_affine(Some(g), &neg_g).is_none());
}

#[test]
fn matches_reference_curve_on_random_scalars() {
    let (gx, gy) = ec256::generator();
    // Deterministic pseudo-random scalars.
    let mut s = 0x1234_5678_9abc_def0u64;
    for _ in 0..40 {
        s = s
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        let k = U::from_limbs(vec![s, s ^ 0xdead, s.rotate_left(17), s >> 3])
            .rem(&params::secp256k1().n);
        let fast = ec256::scalar_mul(&fp256::from_u(&k), &gx, &gy);
        assert_eq!(fast, ref_affine(&k), "mismatch at k = {k}");
    }
}
