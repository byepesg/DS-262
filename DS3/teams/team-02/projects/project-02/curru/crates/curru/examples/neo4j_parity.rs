//! Compares the Neo4j graph with the local one (built from the same STIX bundle). Needs a running Neo4j loaded with ATT&CK and `[neo4j]` in the configuration.
//! Usage: CURRU_CONFIG=... cargo run --release -p curru --example neo4j_parity
use curru::{attack::Catalog, config, neo4j::Neo4j};
use std::collections::HashSet;
fn main() {
    let cfg = config::load().expect("configuration");
    let cat = Catalog::load(&cfg.server.stix).expect("catalog");
    let g = Neo4j::new(cfg.neo4j.as_ref().expect("[neo4j] section")).expect("neo4j");
    g.ping().expect("neo4j answers");
    let ids = ["T1110", "T1110.003", "T1059.001", "T1078", "T1548.003", "T1098.003", "T1053.005", "T1543.003", "T1055.012", "T1486", "T1567.002"];
    let (mut same_actors, mut same_mitig, mut same_shape) = (0, 0, 0);
    println!("{:<11} {:>10} {:>12} {:>15}", "technique", "actors", "mitigations", "2-hop reach n/l");
    for id in ids {
        let (n, l) = (g.expand(&[id.to_string()]), cat.expand(&[id.to_string()]));
        let (Some(n), Some(l)) = (n, l) else { println!("{id:<11} missing"); continue };
        let keys = |v: &serde_json::Value| { let mut k: Vec<String> = v.as_object().unwrap().keys().cloned().collect(); k.sort(); k };
        let set = |v: &serde_json::Value, f: &str| -> HashSet<String> { v[f].as_array().unwrap().iter().map(|x| x["id"].as_str().unwrap().to_string()).collect() };
        let (a, m) = (set(&n, "actores") == set(&l, "actores"), set(&n, "mitigaciones") == set(&l, "mitigaciones"));
        same_shape += (keys(&n) == keys(&l)) as u32; same_actors += a as u32; same_mitig += m as u32;
        println!("{id:<11} {:>10} {:>12} {:>7} / {:<6}", if a { "same" } else { "DIFFERENT" }, if m { "same" } else { "DIFFERENT" }, n["alcance_2_saltos"], l["alcance_2_saltos"]);
    }
    println!("same shape {same_shape}/{0}, same actors {same_actors}/{0}, same mitigations {same_mitig}/{0}", ids.len());
}
