//! The Rust port must reproduce what the reference implementation computes. Fixtures: `tests/fixtures/` (made by `tools/export_golden_app.py`).
//! Needs the ATT&CK bundle: `$CURRU_STIX` or `data/enterprise-attack.json` at the repository root (not committed); the tests skip (with a message) when it is not there.
use curru::{analysis, attack::Catalog, incidents, intent, relevance};
use serde_json::Value;
use std::collections::{HashMap, HashSet};
use std::sync::OnceLock;

fn catalog() -> Option<&'static Catalog> {
    static C: OnceLock<Option<Catalog>> = OnceLock::new();
    C.get_or_init(|| {
        let p = std::env::var("CURRU_STIX").unwrap_or_else(|_| format!("{}/../../data/enterprise-attack.json", env!("CARGO_MANIFEST_DIR")));
        if !std::path::Path::new(&p).exists() { eprintln!("skipping: ATT&CK bundle not found at {p}"); return None; }
        Some(Catalog::load(&p).expect("catalog"))
    }).as_ref()
}
/// The reference had no duration cap.
fn reference_cfg() -> curru_core::Config { curru_core::Config { max_span_secs: i64::MAX / 2_000_000, ..curru_core::Config::default() } }
fn fixture(name: &str) -> Value { serde_json::from_str(&std::fs::read_to_string(format!("{}/tests/fixtures/{name}", env!("CARGO_MANIFEST_DIR"))).unwrap()).unwrap() }
fn golden() -> &'static Value { static G: OnceLock<Value> = OnceLock::new(); G.get_or_init(|| fixture("app_golden.json")) }

/// Structural equality with numbers compared as numbers (100 == 100.0); returns the path of the first difference.
fn diff(a: &Value, b: &Value, path: &str) -> Option<String> {
    match (a, b) {
        (Value::Number(x), Value::Number(y)) => if (x.as_f64().unwrap() - y.as_f64().unwrap()).abs() < 1e-9 { None } else { Some(format!("{path}: {x} vs {y}")) },
        (Value::Object(x), Value::Object(y)) => {
            for k in x.keys().chain(y.keys()) { if !x.contains_key(k) { return Some(format!("{path}.{k}: missing in the first")); } else if !y.contains_key(k) { return Some(format!("{path}.{k}: missing in the second")); } }
            x.keys().find_map(|k| diff(&x[k], &y[k], &format!("{path}.{k}")))
        }
        (Value::Array(x), Value::Array(y)) => { if x.len() != y.len() { return Some(format!("{path}: length {} vs {}", x.len(), y.len())); } x.iter().zip(y).enumerate().find_map(|(i, (p, q))| diff(p, q, &format!("{path}[{i}]"))) }
        _ => if a == b { None } else { Some(format!("{path}: {a} vs {b}")) },
    }
}

#[test]
fn incidents_match_the_reference() {
    let Some(cat) = catalog() else { return };
    let alerts: Vec<Value> = serde_json::from_value(fixture("app_alerts.json")).unwrap();
    let got = incidents::build(&alerts, cat, &reference_cfg());
    let want = golden()["incidents"].as_array().unwrap();
    assert_eq!(got.len(), want.len(), "number of incidents");
    for (i, (g, w)) in got.iter().zip(want).enumerate() {
        // what the reference does not have: the fields that say why findings were joined and which are repeats (checked in tests/audit_fixes.rs of the engine and in tests/app_audit.rs)
        let mut g = g.clone();
        let o = g.as_object_mut().unwrap();
        assert!(o.remove("duplicados").is_some() && o.remove("uniones").is_some(), "new incident fields are missing");
        if let Some(p) = o["porque"].as_str().and_then(|p| p.strip_prefix("Unidos por ")).and_then(|p| p.split_once(". ")).map(|(_, rest)| rest.to_string()) { o.insert("porque".into(), p.into()); }
        if let Some(d) = diff(&g, w, &format!("incident[{i}]")) { panic!("{d}"); }
    }
}

#[test]
fn analyses_match_the_reference() {
    let Some(cat) = catalog() else { return };
    let alerts: Vec<Value> = serde_json::from_value(fixture("app_alerts.json")).unwrap();
    let incs = incidents::build(&alerts, cat, &reference_cfg());
    let (tn, tac) = (cat.technique_names(), cat.tactic_names());
    let graph = |ids: &[String]| cat.expand(ids);
    let attribute = |t: &HashSet<String>, n: usize| relevance::attribution(cat, t, n);
    let useful = |ms: Vec<Value>| relevance::useful_mitigations(cat, ms, false);
    let ctx = analysis::Ctx { technique_names: &tn, tactic_names: &tac, graph: &graph, attribute: &attribute, useful: &useful, suggest: None };
    let want = golden()["analyses"].as_object().unwrap();
    let mut with_group = 0;
    for inc in &incs {
        let Some(w) = want.get(inc["id"].as_str().unwrap()) else { continue };
        let g = analysis::analyze(inc, &ctx);
        if let Some(d) = diff(&g, w, &format!("analysis[{}]", inc["id"])) { panic!("{d}"); }
        if !g["contexto"]["grupos"].as_array().unwrap().is_empty() { with_group += 1; }
    }
    assert!(with_group >= 1, "the attribution branch was not exercised");
}

#[test]
fn intent_and_relevance_match_the_reference() {
    for c in golden()["language"].as_array().unwrap() {
        let text = c["text"].as_str().unwrap();
        let (k, s) = intent::classify(text, c["ctx"].as_str());
        assert_eq!([k.as_str(), s.as_str()], [c["kind"][0].as_str().unwrap(), c["kind"][1].as_str().unwrap()], "classify({text:?}, {:?})", c["ctx"]);
        let mut asks: Vec<&str> = relevance::asked(text).into_iter().collect(); asks.sort();
        let want: Vec<&str> = c["asks"].as_array().unwrap().iter().map(|x| x.as_str().unwrap()).collect();
        assert_eq!(asks, want, "asked({text:?})");
    }
}

#[test]
fn catalog_matches_the_reference() {
    let Some(cat) = catalog() else { return };
    let g = &golden()["catalog"];
    for (q, want) in g["autocomplete"].as_object().unwrap() { assert_eq!(&Value::Array(cat.autocomplete(q, 6)), want, "autocomplete({q:?})"); }
    for (id, want) in g["extract"].as_object().unwrap() {
        assert_eq!(cat.extract(id), want[0].as_str().unwrap(), "extract({id})");
        let t = cat.techniques.get(id);
        let strs = |v: &Value| -> Vec<String> { v.as_array().map(|a| a.iter().map(|x| x.as_str().unwrap().to_string()).collect()).unwrap_or_default() };
        assert_eq!(t.map(|t| t.tactics.clone()).unwrap_or_default(), strs(&want[1]), "tactics({id})");
        assert_eq!(t.map(|t| t.subs.clone()).unwrap_or_default(), strs(&want[2]), "subs({id})");
    }
    for (key, want) in g["expand"].as_object().unwrap() {
        let ids: Vec<String> = key.split(',').map(String::from).collect();
        let got = cat.expand(&ids);
        match (got, want.is_null()) { (None, true) => {}, (Some(mut v), false) => { let mut w = want.clone(); v["fuente"] = Value::Null; w["fuente"] = Value::Null; if let Some(d) = diff(&v, &w, &format!("expand({key})")) { panic!("{d}"); } }, (a, _) => panic!("expand({key}): {a:?} vs {want}") }
    }
    for (id, want) in g["useful"].as_object().unwrap() {
        let ms = cat.expand(std::slice::from_ref(id)).map(|v| v["mitigaciones"].as_array().cloned().unwrap_or_default()).unwrap_or_default();
        let (list, omitted) = relevance::useful_mitigations(cat, ms, false);
        assert_eq!((Value::Array(list), omitted as u64), (want[0].clone(), want[1].as_u64().unwrap()), "useful({id})");
    }
}

#[test]
fn assisted_query_matches_the_reference() {
    use curru::assisted;
    for c in golden()["assisted"].as_array().unwrap() {
        let (tipo, resp) = (c["tipo"].as_str().unwrap(), c["resp"].as_object().unwrap());
        match (assisted::validate(tipo, resp), c.get("error")) {
            (Err(e), Some(w)) => assert_eq!(e, w.as_str().unwrap(), "error for {resp:?}"),
            (Ok(v), None) => {
                if let Some(d) = diff(&Value::Object(v.clone()), &c["valid"], "valid") { panic!("{d}"); }
                if let Some(d) = diff(&assisted::compose(tipo, &v), &c["compose"], &format!("compose({tipo})")) { panic!("{d}"); }
            }
            (r, w) => panic!("validate({tipo}, {resp:?}) = {r:?}, reference error = {w:?}"),
        }
    }
    let mix: Vec<Value> = (0..15).map(|i| serde_json::json!({"id": format!("T{}", 1000 + i), "nombre": format!("n{i}"), "tacticas": [if i % 2 == 1 { "Credential Access" } else { "Execution" }], "plataformas": [if i % 3 != 0 { "Windows" } else { "Linux" }]})).collect();
    let tac: HashMap<String, String> = [("TA0006".to_string(), "Credential Access".to_string()), ("TA0002".to_string(), "Execution".to_string())].into();
    let hints = serde_json::json!({"TA0006": 2, "TA0002": 1}); 
    let fused = assisted::fuse(&[(mix[..10].to_vec(), 1.0), (mix[3..13].to_vec(), 1.3), (mix[5..].to_vec(), 0.7)], hints.as_object().unwrap(), &tac, Some("windows"), 10);
    if let Some(d) = diff(&Value::Array(fused.clone()), &golden()["fuse"]["result"], "fuse") { panic!("{d}"); }
    let two = [serde_json::json!({"puntaje": 1.0}), serde_json::json!({"puntaje": 0.95})];
    assert_eq!(Value::Array(assisted::next_questions("ejecucion", &serde_json::Map::new(), &two, 2)), golden()["fuse"]["next"]);
}
