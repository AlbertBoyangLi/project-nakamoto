//! Prime field arithmetic over `F_p`, mirroring `nakamoto/ec/field.py`.

use crate::biguint::U;

#[derive(Clone)]
pub struct Fp {
    pub p: U,
}

impl Fp {
    pub fn new(p: U) -> Self {
        Fp { p }
    }

    pub fn add(&self, a: &U, b: &U) -> U {
        a.modadd(b, &self.p)
    }
    pub fn sub(&self, a: &U, b: &U) -> U {
        a.modsub(b, &self.p)
    }
    pub fn mul(&self, a: &U, b: &U) -> U {
        a.modmul(b, &self.p)
    }

    /// Inverse via Fermat: a^(p-2) mod p (p prime).
    pub fn inv(&self, a: &U) -> U {
        let two = U::from_u64(2);
        a.modpow(&self.p.sub(&two), &self.p)
    }

    pub fn pow(&self, a: &U, e: &U) -> U {
        a.modpow(e, &self.p)
    }

    /// Square root for p ≡ 3 (mod 4) (holds for secp256k1 and qsecp1024k1).
    pub fn sqrt(&self, a: &U) -> Option<U> {
        let four = U::from_u64(4);
        let exp = self.p.add(&U::one()).divmod(&four).0;
        let r = a.modpow(&exp, &self.p);
        if r.modmul(&r, &self.p) == a.rem(&self.p) {
            Some(r)
        } else {
            None
        }
    }
}
