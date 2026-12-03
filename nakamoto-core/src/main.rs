//! nakamoto-core — Phase-2 compiled engine scaffold.
//!
//! Commands:
//!   selftest        validate secp256k1 (G on curve, 2G known-answer, n*G = O)
//!   demo            solve a tiny curve end to end with Pollard's rho
//!   bench [SECS]    measure pure group-op throughput on secp256k1

use std::time::Instant;

use nakamoto_core::biguint::U;
use nakamoto_core::curve::Point;
use nakamoto_core::{params, rho};

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let cmd = args.get(1).map(|s| s.as_str()).unwrap_or("selftest");
    match cmd {
        "selftest" => selftest(),
        "demo" => demo(),
        "bench" => {
            let secs = args.get(2).and_then(|s| s.parse::<f64>().ok()).unwrap_or(2.0);
            bench(secs);
        }
        other => {
            eprintln!("unknown command: {other}");
            eprintln!("usage: nakamoto-core [selftest|demo|bench SECS]");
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
    println!("  (fixed-limb Montgomery port is the next step — see README.)");
}
