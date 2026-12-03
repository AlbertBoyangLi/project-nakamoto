//! Fixed-limb secp256k1 field arithmetic - the Phase-2 speed path.
//!
//! Field elements are `[u64; 4]` (little-endian) reduced modulo
//! `p = 2²⁵⁶ − 2³² − 977`. Multiplication uses the **pseudo-Mersenne**
//! identity `2²⁵⁶ ≡ C (mod p)` with `C = 2³² + 977 = 0x1000003D1`, folding the
//! high half into the low half instead of doing a general division. This is
//! the standard fast reduction used by libsecp256k1.
//!
//! It is validated bit-for-bit against the `biguint`-based reference
//! (`field.rs`) in the test suite - a faster path that disagrees is a bug.

use crate::biguint::U;

/// p = 2²⁵⁶ − 2³² − 977, little-endian limbs.
pub const P: [u64; 4] = [
    0xFFFF_FFFE_FFFF_FC2F,
    0xFFFF_FFFF_FFFF_FFFF,
    0xFFFF_FFFF_FFFF_FFFF,
    0xFFFF_FFFF_FFFF_FFFF,
];
/// 2²⁵⁶ mod p.
const C: u64 = 0x1_0000_03D1;

#[inline]
fn cmp(a: &[u64; 4], b: &[u64; 4]) -> std::cmp::Ordering {
    for i in (0..4).rev() {
        if a[i] != b[i] {
            return a[i].cmp(&b[i]);
        }
    }
    std::cmp::Ordering::Equal
}

#[inline]
fn sub_p(a: &[u64; 4]) -> [u64; 4] {
    let mut r = [0u64; 4];
    let mut borrow = 0i128;
    for i in 0..4 {
        let d = a[i] as i128 - P[i] as i128 - borrow;
        if d < 0 {
            r[i] = (d + (1i128 << 64)) as u64;
            borrow = 1;
        } else {
            r[i] = d as u64;
            borrow = 0;
        }
    }
    r
}

fn add4(a: &[u64; 4], b: &[u64; 4]) -> ([u64; 4], u64) {
    let mut r = [0u64; 4];
    let mut c: u128 = 0;
    for i in 0..4 {
        let s = a[i] as u128 + b[i] as u128 + c;
        r[i] = s as u64;
        c = s >> 64;
    }
    (r, c as u64)
}

pub fn add(a: &[u64; 4], b: &[u64; 4]) -> [u64; 4] {
    let (mut r, carry) = add4(a, b);
    if carry == 1 {
        // a+b = 2²⁵⁶ + r  ≡  r + C (mod p), and the true value a+b−p < p.
        let (r2, _c) = add4(&r, &[C, 0, 0, 0]);
        r = r2;
    } else if cmp(&r, &P) != std::cmp::Ordering::Less {
        r = sub_p(&r);
    }
    r
}

pub fn sub(a: &[u64; 4], b: &[u64; 4]) -> [u64; 4] {
    let mut r = [0u64; 4];
    let mut borrow = 0i128;
    for i in 0..4 {
        let d = a[i] as i128 - b[i] as i128 - borrow;
        if d < 0 {
            r[i] = (d + (1i128 << 64)) as u64;
            borrow = 1;
        } else {
            r[i] = d as u64;
            borrow = 0;
        }
    }
    if borrow == 1 {
        // a < b: add p back.
        let (r2, _c) = add4(&r, &P);
        r = r2;
    }
    r
}

fn full_mul(a: &[u64; 4], b: &[u64; 4]) -> [u64; 8] {
    let mut r = [0u64; 8];
    for i in 0..4 {
        let mut carry: u128 = 0;
        for j in 0..4 {
            let cur = r[i + j] as u128 + (a[i] as u128) * (b[j] as u128) + carry;
            r[i + j] = cur as u64;
            carry = cur >> 64;
        }
        let mut k = i + 4;
        while carry > 0 && k < 8 {
            let cur = r[k] as u128 + carry;
            r[k] = cur as u64;
            carry = cur >> 64;
            k += 1;
        }
    }
    r
}

fn mul4_by_u64(a: &[u64; 4], m: u64) -> [u64; 5] {
    let mut r = [0u64; 5];
    let mut carry: u128 = 0;
    for i in 0..4 {
        let cur = a[i] as u128 * m as u128 + carry;
        r[i] = cur as u64;
        carry = cur >> 64;
    }
    r[4] = carry as u64;
    r
}

/// Reduce a 512-bit product modulo p by folding the high half via 2²⁵⁶ ≡ C.
fn reduce(t: &[u64; 8]) -> [u64; 4] {
    let mut lo = [t[0], t[1], t[2], t[3]];
    let mut hi = [t[4], t[5], t[6], t[7]];
    while hi != [0, 0, 0, 0] {
        let prod = mul4_by_u64(&hi, C); // hi * C -> 5 limbs
        let (sum, carry) = add4(&lo, &[prod[0], prod[1], prod[2], prod[3]]);
        lo = sum;
        // the 2²⁵⁶ part is prod[4] + carry; fold again next iteration.
        hi = [prod[4].wrapping_add(carry), 0, 0, 0];
    }
    let mut r = lo;
    while cmp(&r, &P) != std::cmp::Ordering::Less {
        r = sub_p(&r);
    }
    r
}

pub fn mul(a: &[u64; 4], b: &[u64; 4]) -> [u64; 4] {
    reduce(&full_mul(a, b))
}

pub fn sqr(a: &[u64; 4]) -> [u64; 4] {
    mul(a, a)
}

/// Inverse via Fermat: a^(p−2) mod p.
pub fn inv(a: &[u64; 4]) -> [u64; 4] {
    // exponent = p - 2
    let exp: [u64; 4] = [
        0xFFFF_FFFE_FFFF_FC2D,
        0xFFFF_FFFF_FFFF_FFFF,
        0xFFFF_FFFF_FFFF_FFFF,
        0xFFFF_FFFF_FFFF_FFFF,
    ];
    pow(a, &exp)
}

#[allow(clippy::needless_range_loop)]
pub fn pow(a: &[u64; 4], e: &[u64; 4]) -> [u64; 4] {
    let mut result = [1u64, 0, 0, 0];
    let mut base = *a;
    for limb in 0..4 {
        for bit in 0..64 {
            if (e[limb] >> bit) & 1 == 1 {
                result = mul(&result, &base);
            }
            base = sqr(&base);
        }
    }
    result
}

// --- conversions for parity testing against the biguint reference ----------

#[allow(clippy::needless_range_loop)]
pub fn from_u(x: &U) -> [u64; 4] {
    let hex = x.to_hex();
    let padded = format!("{:0>64}", hex);
    let mut r = [0u64; 4];
    // hex is big-endian; limb0 is the least significant 16 hex chars.
    for i in 0..4 {
        let start = 64 - (i + 1) * 16;
        r[i] = u64::from_str_radix(&padded[start..start + 16], 16).unwrap();
    }
    r
}

pub fn to_u(a: &[u64; 4]) -> U {
    let mut s = String::new();
    for i in (0..4).rev() {
        s.push_str(&format!("{:016x}", a[i]));
    }
    U::from_hex(&s)
}
