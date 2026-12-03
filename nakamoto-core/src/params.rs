//! Curve parameters. secp256k1 constants match `data/secp256k1.json`.

use crate::biguint::U;
use crate::curve::Curve;

/// The standard secp256k1 curve.
pub fn secp256k1() -> Curve {
    Curve::new(
        U::from_hex("FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F"),
        U::from_u64(0),
        U::from_u64(7),
        U::from_hex("79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798"),
        U::from_hex("483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8"),
        U::from_hex("FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141"),
    )
}

/// The K1 target point on secp256k1.
pub fn secp256k1_target() -> (U, U) {
    (
        U::from_hex("7b49ba4f52738f98f03dea7893c9dd282f466177b787b71af29d975b1a269863"),
        U::from_hex("f82f0776bfa6ed1843bcb64772b6250ccc60372221625822bffc035435032415"),
    )
}

/// A tiny textbook curve for end-to-end solver checks:
/// E: y^2 = x^3 + 2x + 2 over F_17, generator (5,1) of order 19.
pub fn demo_f17() -> Curve {
    Curve::new(
        U::from_u64(17),
        U::from_u64(2),
        U::from_u64(2),
        U::from_u64(5),
        U::from_u64(1),
        U::from_u64(19),
    )
}
