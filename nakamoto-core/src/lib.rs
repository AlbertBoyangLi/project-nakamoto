//! nakamoto-core - correctness-first ECDLP primitives for Project Nakamoto.
//!
//! Dependency-free: a small arbitrary-precision integer (`biguint`) underlies
//! field and curve arithmetic, so the whole crate builds and tests offline.
//! It mirrors the Python reference (`nakamoto/` in the parent repo) so the
//! eventual fixed-limb, Montgomery-accelerated port can be checked against it.

pub mod biguint;
pub mod curve;
pub mod ec256;
pub mod field;
pub mod fp256;
pub mod params;
pub mod rho;
