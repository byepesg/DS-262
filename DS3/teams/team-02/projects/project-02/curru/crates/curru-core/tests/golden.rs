//! The Rust engine must reproduce, finding for finding, what the reference implementation computes.
//! Data: `tests/fixtures/` (synthetic, committed) always runs; larger sets in `data/` (not committed) run when present. Both come from `tools/export_golden.py`.
use curru_core::{correlate, Alert, Config};
use serde_json::Value;
use std::collections::BTreeSet;

fn check(name: &str) -> anyhow::Result<()> {
    let fixtures = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures");
    let local = concat!(env!("CARGO_MANIFEST_DIR"), "/../../data");
    let dir = if std::path::Path::new(&format!("{fixtures}/{name}.alerts.json")).exists() { fixtures } else if std::path::Path::new(&format!("{local}/{name}.alerts.json")).exists() { local } else { eprintln!("skipping {name}: dataset not present"); return Ok(()); };
    let alerts: Vec<Alert> = serde_json::from_str(&std::fs::read_to_string(format!("{dir}/{name}.alerts.json"))?)?;
    let gold: Vec<Value> = serde_json::from_str(&std::fs::read_to_string(format!("{dir}/{name}.golden.json"))?)?;
    let got = correlate(&alerts, &Config { max_span_secs: i64::MAX / 2_000_000, ..Config::default() }); // the reference has no duration cap
    assert_eq!(got.len(), gold.len(), "{name}: number of incidents");
    // index by the sorted set of findings: that is what defines an incident
    let key = |f: &Vec<String>| f.iter().cloned().collect::<BTreeSet<_>>();
    let ids_of = |i: &curru_core::Incident| i.finding_ids(&alerts).map(String::from).collect::<Vec<_>>();
    let mut by: std::collections::HashMap<BTreeSet<String>, &curru_core::Incident> = std::collections::HashMap::new();
    for i in &got { by.insert(key(&ids_of(i)), i); }
    for g in &gold {
        let f: Vec<String> = g["findings"].as_array().unwrap().iter().map(|x| x.as_str().unwrap().to_string()).collect();
        let i = by.get(&key(&f)).unwrap_or_else(|| panic!("{name}: no incident with the findings of {}", g["id"]));
        // incident ids are checked in tests/audit_fixes.rs: the engine now breaks timestamp ties by finding id (the reference used arrival order), so a tied incident may start from another finding
        if name != "real" { assert_eq!(i.id, g["id"].as_str().unwrap(), "{name}: id"); }
        assert!((i.risk - g["riesgo"].as_f64().unwrap()).abs() < 1e-9, "{name}: risk {} vs {} ({})", i.risk, g["riesgo"], g["id"]);
        assert_eq!(serde_json::to_value(i.level)?, g["nivel"], "{name}: level");
        let order: Vec<&str> = g["tacticas_en_orden"].as_array().unwrap().iter().map(|x| x.as_str().unwrap()).collect();
        assert_eq!(i.tactics_in_order.iter().map(String::as_str).collect::<Vec<_>>(), order, "{name}: tactic order");
        let ips: Vec<&str> = g["ips"].as_array().unwrap().iter().map(|x| x.as_str().unwrap()).collect();
        assert_eq!(i.ips.iter().map(String::as_str).collect::<Vec<_>>(), ips, "{name}: ips");
        let users: Vec<&str> = g["usuarios"].as_array().unwrap().iter().map(|x| x.as_str().unwrap()).collect();
        assert_eq!(i.users.iter().map(String::as_str).collect::<Vec<_>>(), users, "{name}: users");
        assert_eq!(i.breakdown.sequence, g["desglose"]["secuencia"].as_f64().unwrap(), "{name}: brute-force bonus");
    }
    // output order: highest risk first
    assert!(got.windows(2).all(|w| w[0].risk >= w[1].risk));
    Ok(())
}

#[test] fn synthetic_5000() -> anyhow::Result<()> { check("synthetic_5000") }
#[test] fn real_findings() -> anyhow::Result<()> { check("real") }
#[test] fn synthetic_200000() -> anyhow::Result<()> { check("synthetic_200000") }
#[test] fn synthetic_20000() -> anyhow::Result<()> { check("synthetic_20000") }

#[test]
fn iso_formatting_matches_python_isoformat() {
    use curru_core::to_iso_utc;
    assert_eq!(to_iso_utc("2026-11-27T23:12:25.000Z"), "2026-11-27T23:12:25+00:00");
    assert_eq!(to_iso_utc("2026-11-27T23:12:29.112598693Z"), "2026-11-27T23:12:29.112598+00:00");
    assert_eq!(to_iso_utc("2026-03-10T08:00:00+00:00"), "2026-03-10T08:00:00+00:00");
    assert_eq!(to_iso_utc("2026-03-10T03:00:00-05:00"), "2026-03-10T08:00:00+00:00");
}
