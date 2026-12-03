//! nakamoto-core - Phase-2 compiled engine scaffold.
//!
//! Commands:
//!   selftest        validate secp256k1 (G on curve, 2G known-answer, n*G = O)
//!   demo            solve a tiny curve end to end with Pollard's rho
//!   bench [SECS]    measure pure group-op throughput on secp256k1

use std::time::Instant;

use nakamoto_core::biguint::U;
use nakamoto_core::curve::Point;
use nakamoto_core::field::Fp;
use nakamoto_core::{ec256, fp256, params, rho};

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let cmd = args.get(1).map(|s| s.as_str()).unwrap_or("selftest");
    match cmd {
        "selftest" => selftest(),
        "demo" => demo(),
        "bench" => {
            let secs = args
                .get(2)
                .and_then(|s| s.parse::<f64>().ok())
                .unwrap_or(2.0);
            bench(secs);
        }
        "fieldbench" => {
            let secs = args
                .get(2)
                .and_then(|s| s.parse::<f64>().ok())
                .unwrap_or(1.5);
            fieldbench(secs);
        }
        "curvebench" => {
            let secs = args
                .get(2)
                .and_then(|s| s.parse::<f64>().ok())
                .unwrap_or(1.5);
            curvebench(secs);
        }
        other => {
            eprintln!("unknown command: {other}");
            eprintln!("usage: nakamoto-core [selftest|demo|bench|fieldbench|curvebench SECS]");
            std::process::exit(2);
        }
    }
}

fn selftest() {
    let c = params::secp256k1();
    println!("secp256k1 self-test");

    let g_ok = c.is_on_curve(&c.g);
    println!("  G on curve         : {g_ok}");

    let two_g = c.double(&c.g);
    let exp = Point::affine(
        U::from_hex("c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5"),
        U::from_hex("1ae168fea63dc339a3c58419466ceaeef7f632653266d0e1236431a950cfe52a"),
    );
    let two_ok = two_g == exp;
    println!("  2G matches SEC2    : {two_ok}");

    let order_ok = c.mul_g(&c.n).is_infinity();
    println!("  n*G == O           : {order_ok}");

    let all = g_ok && two_ok && order_ok;
    println!("  => {}", if all { "OK" } else { "FAILED" });
    if !all {
        std::process::exit(1);
    }
}

fn demo() {
    let c = params::demo_f17();
    let secret = U::from_u64(13);
    let q = c.mul_g(&secret);
    println!("demo curve (F_17), hidden d = {secret}");
    match rho::pollard_rho(&c, &c.g, &q) {
        Some(d) => println!(
            "  Pollard rho recovered d = {d}  ({})",
            if d == secret { "OK" } else { "MISMATCH" }
        ),
        None => println!("  no solution found"),
    }
}

fn bench(secs: f64) {
    let c = params::secp256k1();
    let p2 = c.double(&c.g);
    println!("secp256k1 group-op throughput (dependency-free reference):");

    let mut acc = c.g.clone();
    let mut count = 0u64;
    let start = Instant::now();
    while start.elapsed().as_secs_f64() < secs {
        for _ in 0..1000 {
            acc = c.add(&acc, &p2);
        }
        count += 1000;
    }
    let rate = count as f64 / start.elapsed().as_secs_f64();
    println!("  point add : {rate:>12.0} ops/s");
    println!("  (run `fieldbench` to compare the biguint vs fixed-limb field.)");
}

fn fieldbench(secs: f64) {
    println!("secp256k1 field multiply - biguint reference vs fixed-limb fp256:");

    // biguint reference
    let f = Fp::new(params::secp256k1().fp.p.clone());
    let a_u = U::from_hex("9e3779b97f4a7c15f39cc0605cedc8341082276bf3a27251");
    let b_u = U::from_hex("243f6a8885a308d313198a2e03707344a4093822299f31d0");
    let mut acc_u = a_u.clone();
    let mut n1 = 0u64;
    let t0 = Instant::now();
    while t0.elapsed().as_secs_f64() < secs {
        for _ in 0..1000 {
            acc_u = f.mul(&acc_u, &b_u);
        }
        n1 += 1000;
    }
    let r1 = n1 as f64 / t0.elapsed().as_secs_f64();

    // fixed-limb fp256
    let a = fp256::from_u(&a_u);
    let b = fp256::from_u(&b_u);
    let mut acc = a;
    let mut n2 = 0u64;
    let t1 = Instant::now();
    while t1.elapsed().as_secs_f64() < secs {
        for _ in 0..1000 {
            acc = fp256::mul(&acc, &b);
        }
        n2 += 1000;
    }
    let r2 = n2 as f64 / t1.elapsed().as_secs_f64();
    std::hint::black_box((acc_u, acc));

    println!("  biguint  mul : {r1:>14.0} ops/s");
    println!("  fp256    mul : {r2:>14.0} ops/s");
    println!("  speed-up     : {:>13.1}x", r2 / r1);
}

fn curvebench(secs: f64) {
    println!("secp256k1 scalar multiplication k*G - biguint curve vs fp256 curve:");

    let k_u = U::from_hex("9e3779b97f4a7c15f39cc0605cedc8341082276bf3a27251243f6a8885a308d3");
    let c = params::secp256k1();

    // reference curve (biguint, Jacobian internally)
    let mut n1 = 0u64;
    let t0 = Instant::now();
    while t0.elapsed().as_secs_f64() < secs {
        for _ in 0..50 {
            std::hint::black_box(c.mul_g(&k_u));
        }
        n1 += 50;
    }
    let r1 = n1 as f64 / t0.elapsed().as_secs_f64();

    // fixed-limb curve
    let (gx, gy) = ec256::generator();
    let k = fp256::from_u(&k_u);
    let mut n2 = 0u64;
    let t1 = Instant::now();
    while t1.elapsed().as_secs_f64() < secs {
        for _ in 0..50 {
            std::hint::black_box(ec256::scalar_mul(&k, &gx, &gy));
        }
        n2 += 50;
    }
    let r2 = n2 as f64 / t1.elapsed().as_secs_f64();

    println!("  biguint curve : {r1:>12.0} scalar-mul/s");
    println!("  fp256   curve : {r2:>12.0} scalar-mul/s");
    println!("  speed-up      : {:>11.1}x", r2 / r1);
}
