//! Usage: cargo run --release --example bench -- data/synthetic_200000.alerts.json
use curru_core::{correlate, Alert, Config};
use std::time::Instant;
fn main() {
    let path = std::env::args().nth(1).expect("path to *.alerts.json");
    let t = Instant::now();
    let alerts: Vec<Alert> = serde_json::from_str(&std::fs::read_to_string(&path).unwrap()).unwrap();
    let parse = t.elapsed();
    let cfg = Config::default();
    let mut best = u128::MAX;
    let mut n = 0;
    for _ in 0..5 { let t = Instant::now(); n = correlate(&alerts, &cfg).len(); best = best.min(t.elapsed().as_micros()); }
    println!("{} alerts -> {} incidents | JSON load {:?} | correlate (best of 5, includes timestamp parsing) {:.1} ms", alerts.len(), n, parse, best as f64 / 1000.0);
}
