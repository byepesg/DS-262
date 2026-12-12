//! Memory of closed incidents: describes an incident by its STRUCTURED features (not text) and finds the closest closed cases, so the analyst sees how similar ones ended.
//! It only SUGGESTS: it never decides. Each feature weighs by rarity (IDF over the closed cases); if nothing is similar enough it ABSTAINS instead of showing the least bad.
use rayon::prelude::*;
use serde_json::{json, Value};
use std::collections::{HashMap, HashSet};

pub const THRESHOLD: f64 = 0.55;     // below this cosine nothing is shown
pub const ALERT_THRESHOLD: f64 = 0.85; // to warn WITHOUT being asked, much more similarity is required

fn weight(feature: &str) -> f64 { match feature.split(':').next().unwrap_or("") { "t" => 1.0, "p" => 0.5, "ta" => 0.8, "tr" => 0.7, "ac" => 0.5, "nv" => 0.4, _ => 0.5 } }

/// Features of an incident: techniques (and their parent at half weight), tactics, ORDERED transitions between tactics, action types and level.
pub fn features(inc: &Value) -> Vec<String> {
    let mut r: HashSet<String> = HashSet::new();
    for h in inc["hallazgos"].as_array().into_iter().flatten() {
        if let Some(t) = h["tecnica"].as_str().filter(|t| !t.is_empty()) { r.insert(format!("t:{t}")); if let Some((p, _)) = t.split_once('.') { r.insert(format!("p:{p}")); } }
        if let Some(a) = h["accion"].as_str().filter(|a| !a.is_empty()) { r.insert(format!("ac:{a}")); }
    }
    let order: Vec<&str> = inc["tacticas_en_orden"].as_array().map(|a| a.iter().filter_map(|x| x.as_str()).collect()).unwrap_or_default();
    for t in &order { r.insert(format!("ta:{t}")); }
    for w in order.windows(2) { r.insert(format!("tr:{}>{}", w[0], w[1])); }
    if let Some(n) = inc["nivel"].as_str().filter(|n| !n.is_empty()) { r.insert(format!("nv:{n}")); }
    let mut v: Vec<String> = r.into_iter().collect(); v.sort(); v
}

/// The `k` closest closed cases above `threshold`, or an abstention with the reason.
pub fn similar(inc: &Value, cases: &[Value], k: usize, threshold: f64) -> Value {
    let base: Vec<&Value> = cases.iter().filter(|c| c["rasgos"].as_array().is_some_and(|r| !r.is_empty())).collect();
    if base.is_empty() { return json!({"casos": [], "abstiene": true, "motivo": "Todavía no hay incidentes cerrados con los que comparar."}) }
    let q = features(inc);
    if q.is_empty() { return json!({"casos": [], "abstiene": true, "motivo": "Este incidente no tiene técnicas ni etapas con las que comparar."}) }
    let feats = |c: &Value| -> Vec<String> { c["rasgos"].as_array().unwrap().iter().filter_map(|x| x.as_str().map(String::from)).collect() };
    let rows: Vec<Vec<String>> = base.iter().map(|c| feats(c)).collect();
    let mut df: HashMap<&str, usize> = HashMap::new();
    for r in &rows { for f in r.iter().collect::<HashSet<_>>() { *df.entry(f.as_str()).or_default() += 1; } }
    let n = rows.len() as f64;
    let idf = |f: &str| df.get(f).map(|d| ((n + 1.0) / (*d as f64 + 0.5)).ln() + 1.0).unwrap_or(2f64.ln() + 1.0);
    let vec_of = |r: &[String]| -> HashMap<String, f64> { r.iter().map(|f| (f.clone(), weight(f) * idf(f))).collect() };
    let cos = |a: &HashMap<String, f64>, b: &HashMap<String, f64>| { let dot: f64 = a.iter().filter_map(|(k, v)| b.get(k).map(|w| v * w)).sum(); let (na, nb) = (a.values().map(|x| x * x).sum::<f64>().sqrt(), b.values().map(|x| x * x).sum::<f64>().sqrt()); if na == 0.0 || nb == 0.0 { 0.0 } else { dot / (na * nb) } };
    let qv = vec_of(&q);
    let mut scored: Vec<(usize, f64)> = rows.iter().enumerate().map(|(i, r)| (i, cos(&qv, &vec_of(r)))).collect();
    scored.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
    let r3 = |x: f64| (x * 1000.0).round() / 1000.0;
    let out: Vec<Value> = scored.iter().take(k).take_while(|(_, s)| *s >= threshold).map(|(i, s)| {
        let c = base[*i];
        let mut common: Vec<&String> = q.iter().filter(|f| rows[*i].contains(f)).collect();
        common.sort_by(|a, b| idf(b).partial_cmp(&idf(a)).unwrap_or(std::cmp::Ordering::Equal));
        json!({"id": c["incidente_id"], "similitud": r3(*s), "resultado": c["resultado"], "conteo": {c["resultado"].as_str().unwrap_or(""): 1}, "veces": 1, "nota": c["nota"], "titulo": c["titulo"], "cerrado": c["cerrado"], "en_comun": common.into_iter().take(6).collect::<Vec<_>>()})
    }).collect();
    if out.is_empty() { let best = scored.first().map(|x| x.1).unwrap_or(0.0); return json!({"casos": [], "abstiene": true, "motivo": format!("Ningún incidente cerrado se parece lo bastante (el más cercano llega a {best:.2}, el mínimo es {threshold:.2}).")}) }
    json!({"casos": out, "abstiene": false, "motivo": ""})
}

/// The closest past case if it is similar enough to warn without being asked; only for incidents with 2+ stages or high risk.
pub fn warning(inc: &Value, cases: &[Value]) -> Option<Value> {
    if inc["tacticas_en_orden"].as_array().map_or(0, |a| a.len()) < 2 && inc["riesgo"].as_f64().unwrap_or(0.0) < 60.0 { return None }
    let r = similar(inc, cases, 1, ALERT_THRESHOLD);
    if r["abstiene"].as_bool().unwrap_or(true) { None } else { r["casos"][0].clone().into() }
}

/// A precomputed index over the closed cases: features interned to integers, IDF and norms computed once, scoring in parallel.
/// Build it when the set of cases changes (not per search): with 100 000 cases a search then takes milliseconds instead of hundreds of them.
pub struct Index { cases: Vec<Value>, ids: HashMap<String, u32>, idf: Vec<f64>, rows: Vec<Vec<(u32, f64)>>, norms: Vec<f64>, features: Vec<Vec<String>>, default_idf: f64 }

impl Index {
    pub fn build(cases: Vec<Value>) -> Self {
        let cases: Vec<Value> = cases.into_iter().filter(|c| c["rasgos"].as_array().is_some_and(|r| !r.is_empty())).collect();
        let features: Vec<Vec<String>> = cases.iter().map(|c| c["rasgos"].as_array().unwrap().iter().filter_map(|x| x.as_str().map(String::from)).collect()).collect();
        let mut ids: HashMap<String, u32> = HashMap::new();
        let mut df: Vec<usize> = vec![];
        for r in &features {
            for f in r.iter().collect::<HashSet<_>>() { let id = *ids.entry(f.clone()).or_insert_with(|| { df.push(0); df.len() as u32 - 1 }); df[id as usize] += 1; }
        }
        let n = features.len() as f64;
        let idf: Vec<f64> = df.iter().map(|d| ((n + 1.0) / (*d as f64 + 0.5)).ln() + 1.0).collect();
        let names: Vec<&String> = { let mut v: Vec<(&String, &u32)> = ids.iter().collect(); v.sort_by_key(|x| *x.1); v.into_iter().map(|x| x.0).collect() };
        let rows: Vec<Vec<(u32, f64)>> = features.iter().map(|r| r.iter().map(|f| { let id = ids[f]; (id, weight(f) * idf[id as usize]) }).collect()).collect();
        let norms = rows.iter().map(|r| r.iter().map(|x| x.1 * x.1).sum::<f64>().sqrt()).collect();
        let _ = names;
        Self { cases, ids, idf, rows, norms, features, default_idf: 2f64.ln() + 1.0 }
    }
    pub fn len(&self) -> usize { self.cases.len() }
    pub fn is_empty(&self) -> bool { self.cases.is_empty() }

    /// Same result as [`similar`] over the same cases.
    pub fn similar(&self, inc: &Value, k: usize, threshold: f64) -> Value {
        if self.cases.is_empty() { return json!({"casos": [], "abstiene": true, "motivo": "Todavía no hay incidentes cerrados con los que comparar."}) }
        let q = features(inc);
        if q.is_empty() { return json!({"casos": [], "abstiene": true, "motivo": "Este incidente no tiene técnicas ni etapas con las que comparar."}) }
        let w = |f: &str| weight(f) * self.ids.get(f).map(|i| self.idf[*i as usize]).unwrap_or(self.default_idf);
        let qmap: HashMap<u32, f64> = q.iter().filter_map(|f| self.ids.get(f).map(|i| (*i, w(f)))).collect();
        let qnorm = q.iter().map(|f| w(f) * w(f)).sum::<f64>().sqrt();
        let mut scored: Vec<(usize, f64)> = self.rows.par_iter().enumerate().map(|(i, r)| {
            let dot: f64 = r.iter().filter_map(|(f, x)| qmap.get(f).map(|y| x * y)).sum();
            (i, if qnorm == 0.0 || self.norms[i] == 0.0 { 0.0 } else { dot / (qnorm * self.norms[i]) })
        }).collect();
        scored.par_sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal).then(a.0.cmp(&b.0)));
        let r3 = |x: f64| (x * 1000.0).round() / 1000.0;
        let out: Vec<Value> = scored.iter().take(k).take_while(|(_, s)| *s >= threshold).map(|(i, s)| {
            let c = &self.cases[*i];
            let mut common: Vec<&String> = q.iter().filter(|f| self.features[*i].contains(f)).collect();
            common.sort_by(|a, b| w(b).partial_cmp(&w(a)).unwrap_or(std::cmp::Ordering::Equal));
            json!({"id": c["incidente_id"], "similitud": r3(*s), "resultado": c["resultado"], "conteo": {c["resultado"].as_str().unwrap_or(""): 1}, "veces": 1, "nota": c["nota"], "titulo": c["titulo"], "cerrado": c["cerrado"], "en_comun": common.into_iter().take(6).collect::<Vec<_>>()})
        }).collect();
        if out.is_empty() { let best = scored.first().map(|x| x.1).unwrap_or(0.0); return json!({"casos": [], "abstiene": true, "motivo": format!("Ningún incidente cerrado se parece lo bastante (el más cercano llega a {best:.2}, el mínimo es {threshold:.2}).")}) }
        json!({"casos": out, "abstiene": false, "motivo": ""})
    }

    /// The closest past case if it is similar enough to warn without being asked; only for incidents with 2+ stages or high risk.
    pub fn warning(&self, inc: &Value) -> Option<Value> {
        if inc["tacticas_en_orden"].as_array().map_or(0, |a| a.len()) < 2 && inc["riesgo"].as_f64().unwrap_or(0.0) < 60.0 { return None }
        let r = self.similar(inc, 1, ALERT_THRESHOLD);
        if r["abstiene"].as_bool().unwrap_or(true) { None } else { r["casos"][0].clone().into() }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn lcg(s: &mut u64) -> u64 { *s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); *s >> 33 }

    #[test]
    fn index_gives_the_same_answer_as_the_plain_search() {
        let mut seed = 7u64;
        let cases: Vec<Value> = (0..400).map(|i| {
            let mut f: Vec<String> = vec![];
            for _ in 0..4 + lcg(&mut seed) % 4 { f.push(format!("t:T{}", 1000 + lcg(&mut seed) % 30)); }
            for _ in 0..2 { f.push(format!("ta:TA{:04}", 1 + lcg(&mut seed) % 6)); }
            f.push(format!("nv:{}", ["bajo", "alto"][(lcg(&mut seed) % 2) as usize]));
            f.sort(); f.dedup();
            json!({"incidente_id": format!("c{i}"), "resultado": "confirmado", "rasgos": f, "titulo": "t", "nota": "", "cerrado": "2026-01-01T00:00:00+00:00"})
        }).collect();
        let index = Index::build(cases.clone());
        for q in 0..20 {
            let inc = json!({"id": "x", "nivel": "alto", "riesgo": 70.0, "tacticas_en_orden": [format!("TA{:04}", 1 + q % 6), format!("TA{:04}", 1 + (q + 2) % 6)],
                "hallazgos": [{"tecnica": format!("T{}", 1000 + q), "accion": ""}, {"tecnica": format!("T{}", 1005 + q), "accion": ""}]});
            let (a, b) = (similar(&inc, &cases, 3, THRESHOLD), index.similar(&inc, 3, THRESHOLD));
            assert_eq!(a["abstiene"], b["abstiene"], "query {q}");
            let ids = |v: &Value| v["casos"].as_array().unwrap().iter().map(|c| (c["id"].clone(), c["similitud"].as_f64().unwrap())).collect::<Vec<_>>();
            assert_eq!(ids(&a), ids(&b), "query {q}");
        }
    }
}
