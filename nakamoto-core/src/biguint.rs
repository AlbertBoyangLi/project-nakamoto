//! A small, dependency-free arbitrary-precision unsigned integer.
//!
//! Enough to implement `F_p` arithmetic for the challenge curves without any
//! external crates, so the whole engine builds and tests offline. It is the
//! "obviously correct" base that the fixed-limb Montgomery port must match;
//! speed is not its job (that is the Phase-2 TODO in the crate README).

use std::cmp::Ordering;
use std::fmt;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct U {
    // little-endian base-2^64 limbs, normalized (no trailing zero limbs).
    limbs: Vec<u64>,
}

impl U {
    pub fn zero() -> U {
        U { limbs: Vec::new() }
    }
    pub fn from_u64(x: u64) -> U {
        if x == 0 {
            U::zero()
        } else {
            U { limbs: vec![x] }
        }
    }
    pub fn one() -> U {
        U::from_u64(1)
    }
    pub fn from_limbs(mut v: Vec<u64>) -> U {
        while let Some(&0) = v.last() {
            v.pop();
        }
        U { limbs: v }
    }

    fn normalized(mut self) -> U {
        while let Some(&0) = self.limbs.last() {
            self.limbs.pop();
        }
        self
    }

    pub fn is_zero(&self) -> bool {
        self.limbs.is_empty()
    }
    pub fn is_odd(&self) -> bool {
        self.limbs.first().is_some_and(|l| l & 1 == 1)
    }
    pub fn to_u64(&self) -> u64 {
        *self.limbs.first().unwrap_or(&0)
    }

    pub fn from_hex(s: &str) -> U {
        let s = s.trim().trim_start_matches("0x").trim_start_matches("0X");
        if s.is_empty() {
            return U::zero();
        }
        let mut limbs = Vec::new();
        let mut i = s.len();
        while i > 0 {
            let start = i.saturating_sub(16);
            let chunk = &s[start..i];
            let v = u64::from_str_radix(chunk, 16).expect("invalid hex");
            limbs.push(v);
            i = start;
        }
        U::from_limbs(limbs)
    }

    pub fn to_hex(&self) -> String {
        if self.is_zero() {
            return "0".to_string();
        }
        let mut s = String::new();
        for (idx, limb) in self.limbs.iter().rev().enumerate() {
            if idx == 0 {
                s.push_str(&format!("{:x}", limb));
            } else {
                s.push_str(&format!("{:016x}", limb));
            }
        }
        s
    }

    #[allow(clippy::should_implement_trait)]
    pub fn cmp(&self, o: &U) -> Ordering {
        if self.limbs.len() != o.limbs.len() {
            return self.limbs.len().cmp(&o.limbs.len());
        }
        for i in (0..self.limbs.len()).rev() {
            if self.limbs[i] != o.limbs[i] {
                return self.limbs[i].cmp(&o.limbs[i]);
            }
        }
        Ordering::Equal
    }

    pub fn bit_len(&self) -> usize {
        match self.limbs.last() {
            None => 0,
            Some(&top) => (self.limbs.len() - 1) * 64 + (64 - top.leading_zeros() as usize),
        }
    }
    pub fn bit(&self, i: usize) -> bool {
        self.limbs
            .get(i / 64)
            .is_some_and(|l| (l >> (i % 64)) & 1 == 1)
    }

    pub fn add(&self, o: &U) -> U {
        let n = self.limbs.len().max(o.limbs.len());
        let mut res = Vec::with_capacity(n + 1);
        let mut carry = 0u128;
        for i in 0..n {
            let a = *self.limbs.get(i).unwrap_or(&0) as u128;
            let b = *o.limbs.get(i).unwrap_or(&0) as u128;
            let s = a + b + carry;
            res.push(s as u64);
            carry = s >> 64;
        }
        if carry > 0 {
            res.push(carry as u64);
        }
        U::from_limbs(res)
    }

    /// self - o, requires self >= o.
    pub fn sub(&self, o: &U) -> U {
        let mut res = Vec::with_capacity(self.limbs.len());
        let mut borrow = 0i128;
        for i in 0..self.limbs.len() {
            let a = self.limbs[i] as i128;
            let b = *o.limbs.get(i).unwrap_or(&0) as i128;
            let mut d = a - b - borrow;
            if d < 0 {
                d += 1i128 << 64;
                borrow = 1;
            } else {
                borrow = 0;
            }
            res.push(d as u64);
        }
        U::from_limbs(res)
    }

    pub fn shl1(&self) -> U {
        let mut res = Vec::with_capacity(self.limbs.len() + 1);
        let mut carry = 0u64;
        for &l in &self.limbs {
            res.push((l << 1) | carry);
            carry = l >> 63;
        }
        if carry > 0 {
            res.push(carry);
        }
        U::from_limbs(res)
    }

    pub fn mul(&self, o: &U) -> U {
        if self.is_zero() || o.is_zero() {
            return U::zero();
        }
        let mut res = vec![0u64; self.limbs.len() + o.limbs.len()];
        for (i, &a) in self.limbs.iter().enumerate() {
            let mut carry = 0u128;
            for (j, &b) in o.limbs.iter().enumerate() {
                let cur = res[i + j] as u128 + (a as u128) * (b as u128) + carry;
                res[i + j] = cur as u64;
                carry = cur >> 64;
            }
            let mut k = i + o.limbs.len();
            while carry > 0 {
                let cur = res[k] as u128 + carry;
                res[k] = cur as u64;
                carry = cur >> 64;
                k += 1;
            }
        }
        U::from_limbs(res)
    }

    /// (quotient, remainder) via binary long division. d must be non-zero.
    pub fn divmod(&self, d: &U) -> (U, U) {
        assert!(!d.is_zero(), "division by zero");
        if self.cmp(d) == Ordering::Less {
            return (U::zero(), self.clone());
        }
        let n = self.bit_len();
        let mut qlimbs = vec![0u64; n / 64 + 1];
        let mut r = U::zero();
        for i in (0..n).rev() {
            r = r.shl1();
            if self.bit(i) {
                if r.limbs.is_empty() {
                    r.limbs.push(1);
                } else {
                    r.limbs[0] |= 1;
                }
            }
            if r.cmp(d) != Ordering::Less {
                r = r.sub(d);
                qlimbs[i / 64] |= 1u64 << (i % 64);
            }
        }
        (U::from_limbs(qlimbs), r.normalized())
    }

    pub fn rem(&self, d: &U) -> U {
        self.divmod(d).1
    }

    pub fn modadd(&self, o: &U, m: &U) -> U {
        self.add(o).rem(m)
    }
    pub fn modsub(&self, o: &U, m: &U) -> U {
        let a = self.rem(m);
        let b = o.rem(m);
        if a.cmp(&b) != Ordering::Less {
            a.sub(&b)
        } else {
            a.add(m).sub(&b)
        }
    }
    pub fn modmul(&self, o: &U, m: &U) -> U {
        self.mul(o).rem(m)
    }
    pub fn modpow(&self, e: &U, m: &U) -> U {
        let mut result = U::one().rem(m);
        let mut base = self.rem(m);
        let bl = e.bit_len();
        for i in 0..bl {
            if e.bit(i) {
                result = result.modmul(&base, m);
            }
            base = base.modmul(&base, m);
        }
        result
    }
}

impl fmt::Display for U {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "0x{}", self.to_hex())
    }
}
