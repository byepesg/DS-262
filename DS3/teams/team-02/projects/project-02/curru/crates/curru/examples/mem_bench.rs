//! Cost of the closed-case memory search: `cargo run --release -p curru --example mem_bench`
use curru::memory;
use serde_json::{json, Value};
use std::time::Instant;

fn lcg(s: &mut u64) -> u64 { *s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); *s >> 33 }
fn feats(seed: &mut u64) -> Vec<String> {
    let mut v: Vec<String> = vec![];
    for _ in 0..3 + lcg(seed) % 4 { v.push(format!("t:T{}", 1000 + lcg(seed) % 200)); }
    for _ in 0..2 + lcg(seed) % 3 { v.push(format!("ta:TA{:04}", 1 + lcg(seed) % 14)); }
    for _ in 0..1 + lcg(seed) % 3 { v.push(format!("tr:TA{:04}>TA{:04}", 1 + lcg(seed) % 14, 1 + lcg(seed) % 14)); }
    v.push(format!("ac:action{}", lcg(seed) % 12)); v.push(format!("nv:{}", ["bajo", "medio", "alto", "critico"][(lcg(seed) % 4) as usize]));
    v.sort(); v.dedup(); v
}
fn main() {
    let mut seed = 42u64;
    let inc = json!({"id": "x", "nivel": "alto", "tacticas_en_orden": ["TA0001", "TA0006", "TA0004"], "hallazgos": [{"tecnica": "T1110", "accion": "authentication-failure"}, {"tecnica": "T1078", "accion": "logged-in"}, {"tecnica": "T1548", "accion": "sudo"}]});
    for n in [1_000usize, 10_000, 100_000] {
        let cases: Vec<Value> = (0..n).map(|i| json!({"incidente_id": format!("{i:010x}"), "resultado": "confirmado", "rasgos": feats(&mut seed), "titulo": "t", "nota": "", "cerrado": "2026-01-01T00:00:00+00:00"})).collect();
        let t = Instant::now(); let r = memory::similar(&inc, &cases, 3, memory::THRESHOLD); let plain = t.elapsed();
        let t = Instant::now(); let idx = memory::Index::build(cases); let build = t.elapsed();
        let t = Instant::now(); for _ in 0..20 { let _ = idx.similar(&inc, 3, memory::THRESHOLD); } let fast = t.elapsed() / 20;
        println!("{n:>7} cases: plain {:>8.1} ms | indexed {:>6.2} ms per search (index built once in {:>7.1} ms) | abstains: {}", plain.as_secs_f64() * 1000.0, fast.as_secs_f64() * 1000.0, build.as_secs_f64() * 1000.0, r["abstiene"]);
    }
}
