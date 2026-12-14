//! Assisted query: a guided questionnaire to describe BEHAVIOR NO ALERT COVERED and get the ATT&CK technique more precisely than with free text.
//! Not for incidents that already come with a Wazuh alert (those carry their own technique). Each answer contributes technical phrases, tactic and system hints re-rank the results,
//! and several facets are searched and FUSED (RRF). Deterministic, no LLM. The questionnaire itself is data (`formulario.json`): the front draws whatever it contains.
use serde_json::{json, Map, Value};
use std::collections::HashMap;
use std::sync::OnceLock;

pub const SCOPE: &str = "Para comportamientos que viste y que ninguna alerta cubrió. Si ya hay una alerta de Wazuh, abre el incidente: trae su propia técnica y la cadena.";
pub const PRIVACY: &str = "Lo que escribas se redacta (IPs, correos, rutas y secretos se ocultan) antes de enviarse a un servicio externo, si usas uno. No pegues contraseñas ni datos personales.";

pub fn form() -> &'static Value {
    static F: OnceLock<Value> = OnceLock::new();
    F.get_or_init(|| { let mut v: Value = serde_json::from_str(include_str!("formulario.json")).expect("formulario.json"); v["alcance"] = json!(SCOPE); v["privacidad"] = json!(PRIVACY); v })
}

fn kind(id: &str) -> Option<&'static Value> { form()["tipos"].as_array()?.iter().find(|t| t["id"] == id) }
fn st<'a>(v: &'a Value, k: &str) -> &'a str { v.get(k).and_then(|x| x.as_str()).unwrap_or("") }
fn squash(t: &str) -> String { t.split_whitespace().collect::<Vec<_>>().join(" ") }
fn chars(t: &str, n: usize) -> String { t.chars().take(n).collect() }

/// Cleans and validates the answers against the questionnaire. `Err` carries a readable message.
pub fn validate(tipo: &str, resp: &Map<String, Value>) -> Result<Map<String, Value>, String> {
    let t = kind(tipo).ok_or("tipo de comportamiento desconocido")?;
    let qs: Vec<&Value> = t["preguntas"].as_array().unwrap().iter().collect();
    let mut clean = Map::new();
    for (k, v) in resp {
        let q = qs.iter().find(|q| st(q, "id") == k).ok_or_else(|| format!("pregunta desconocida: {k}"))?;
        let ids: Vec<&str> = q["opciones"].as_array().map(|o| o.iter().map(|x| st(x, "id")).collect()).unwrap_or_default();
        let bad = || format!("opción no válida en «{}»", st(q, "etiqueta"));
        match st(q, "tipo") {
            "texto" => {
                let text = match v { Value::Null => continue, Value::String(s) => s.clone(), other => other.to_string() };
                if text.trim().is_empty() { continue }
                clean.insert(k.clone(), json!(chars(&squash(&text), q["max"].as_u64().unwrap_or(200) as usize)));
            }
            "opcion" => {
                match v { Value::Null => continue, Value::String(s) if s.is_empty() => continue, Value::String(s) if ids.contains(&s.as_str()) => { clean.insert(k.clone(), v.clone()); } _ => return Err(bad()) }
            }
            _ => {
                let items: Vec<&str> = match v { Value::Null => vec![], Value::Array(a) => a.iter().map(|x| x.as_str().ok_or_else(bad)).collect::<Result<Vec<_>, _>>()?.into_iter().filter(|x| !x.is_empty()).collect(), _ => return Err(bad()) };
                if items.iter().any(|x| !ids.contains(x)) { return Err(bad()) }
                let mut uniq: Vec<&str> = vec![]; for x in items { if !uniq.contains(&x) { uniq.push(x); } }
                if !uniq.is_empty() { clean.insert(k.clone(), json!(uniq)); }
            }
        }
    }
    let missing: Vec<&str> = qs.iter().filter(|q| q["obligatoria"].as_bool().unwrap_or(false) && !clean.contains_key(st(q, "id"))).map(|q| st(q, "etiqueta")).collect();
    if !missing.is_empty() { return Err(format!("falta responder: {}", missing.join("; "))) }
    if clean.is_empty() { return Err("responde al menos una pregunta".into()) }
    Ok(clean)
}

/// Answers -> weighted queries per facet + tactic and system hints + what each answer contributed (to explain the result).
pub fn compose(tipo: &str, resp: &Map<String, Value>) -> Value {
    let t = kind(tipo).expect("validated type");
    let buckets = ["principal", "senales", "contexto", "libre"];
    let mut cubo: HashMap<&str, Vec<String>> = buckets.iter().map(|b| (*b, vec![])).collect();
    let (mut tactics, mut aporto, mut system): (Vec<(String, u32)>, Vec<String>, Option<String>) = (vec![], vec![], None);
    if !st(t, "frase").is_empty() { cubo.get_mut("principal").unwrap().push(st(t, "frase").into()); }
    for q in t["preguntas"].as_array().unwrap() {
        let Some(v) = resp.get(st(q, "id")) else { continue };
        let bucket = q["bucket"].as_str().and_then(|b| buckets.iter().find(|x| **x == b));
        if st(q, "tipo") == "texto" { if let (Some(b), Some(s)) = (bucket, v.as_str()) { cubo.get_mut(b).unwrap().push(s.into()); } continue }
        let oids: Vec<&str> = match v { Value::Array(a) => a.iter().filter_map(|x| x.as_str()).collect(), other => other.as_str().into_iter().collect() };
        for oid in oids {
            let o = q["opciones"].as_array().unwrap().iter().find(|o| st(o, "id") == oid).unwrap();
            if st(q, "id") == "sistema" { system = Some(oid.into()); }
            if !st(o, "frase").is_empty() { if let Some(b) = bucket { cubo.get_mut(b).unwrap().push(st(o, "frase").into()); } }
            for ta in o["tacticas"].as_array().unwrap() { let ta = ta.as_str().unwrap().to_string(); match tactics.iter_mut().find(|x| x.0 == ta) { Some(x) => x.1 += 1, None => tactics.push((ta, 1)) } }
            if !st(o, "frase").is_empty() { aporto.push(format!("{}: {}", st(q, "etiqueta").trim_end_matches(['?', '¿']).trim_start_matches('¿'), st(o, "etiqueta"))); }
        }
    }
    let mut queries: Vec<(String, f64)> = [("principal", 1.0), ("senales", 1.3), ("contexto", 0.7), ("libre", 1.0)].iter().filter(|(b, _)| !cubo[b].is_empty()).map(|(b, w)| (cubo[b].join(" ").trim().to_string(), *w)).collect();
    let all = buckets.iter().map(|b| cubo[b].join(" ")).collect::<Vec<_>>().join(" ").trim().to_string();
    if queries.len() > 1 { queries.push((all, 1.0)); }
    json!({"consultas": queries.into_iter().filter(|(q, _)| !q.is_empty()).map(|(q, w)| json!([chars(&q, 900), w])).collect::<Vec<_>>(),
           "tacticas": tactics.into_iter().map(|(k, n)| (k, json!(n))).collect::<Map<String, Value>>(), "sistema": system, "aporto": aporto})
}

fn os_names(system: &str) -> Option<&'static [&'static str]> {
    Some(match system { "windows" => &["Windows"], "linux" => &["Linux"], "macos" => &["macOS"], "nube" => &["IaaS", "SaaS", "Azure AD", "Office 365", "Google Workspace", "Identity Provider"], "red" => &["Network Devices", "Network"], _ => return None })
}
fn round4(x: f64) -> f64 { format!("{x:.4}").parse().unwrap_or(x) }

/// RRF of each facet's ranking + bonuses for tactic and system. Returns candidates with a relative `puntaje` (up to ~1.2) and `por_que`.
pub fn fuse(lists: &[(Vec<Value>, f64)], tactic_hints: &Map<String, Value>, tactic_names: &HashMap<String, String>, system: Option<&str>, k: usize) -> Vec<Value> {
    let (mut acc, mut meta): (Vec<(String, f64)>, HashMap<String, &Value>) = (vec![], HashMap::new());
    for (cands, w) in lists {
        for (rank, c) in cands.iter().enumerate() {
            let id = st(c, "id").to_string();
            match acc.iter_mut().find(|x| x.0 == id) { Some(x) => x.1 += w / (60.0 + rank as f64 + 1.0), None => acc.push((id.clone(), w / (60.0 + rank as f64 + 1.0))) }
            meta.entry(id).or_insert(c);
        }
    }
    if acc.is_empty() { return vec![] }
    let mx = acc.iter().map(|x| x.1).fold(f64::MIN, f64::max);
    let mut hints: Vec<(String, f64)> = vec![];
    for (ta, n) in tactic_hints { let name = tactic_names.get(ta).cloned().unwrap_or(ta.clone()); let n = n.as_f64().unwrap_or(0.0); match hints.iter_mut().find(|x| x.0 == name) { Some(x) => x.1 = n, None => hints.push((name, n)) } }
    let total = { let s: f64 = hints.iter().map(|x| x.1).sum(); if s == 0.0 { 1.0 } else { s } };
    let mut out: Vec<(f64, Value)> = vec![];
    for (id, s) in &acc {
        let c = meta[id];
        let (mut score, mut why) = (s / mx, vec![]);
        let matches: Vec<&str> = c["tacticas"].as_array().map(|a| a.iter().filter_map(|n| n.as_str()).filter(|n| hints.iter().any(|h| h.0 == *n)).collect()).unwrap_or_default();
        if !matches.is_empty() {
            let w: f64 = matches.iter().map(|n| hints.iter().find(|h| h.0 == *n).unwrap().1).sum();
            score += 0.15 * (w / total * 1.5).min(1.0);
            why.push(format!("Táctica coincide con tus respuestas: {}", matches.join(", ")));
        }
        if let (Some(sys), Some(plat)) = (system, c["plataformas"].as_array().filter(|p| !p.is_empty())) {
            if let Some(names) = os_names(sys) {
                if plat.iter().any(|p| names.contains(&p.as_str().unwrap_or(""))) { score += 0.04; why.push(format!("Aplica a {}", names[0])); }
                else if sys != "red" { score -= 0.15; why.push("No aplica al sistema que indicaste".into()); }
            }
        }
        let mut v = (*c).clone(); v["puntaje"] = json!(round4(score)); v["por_que"] = json!(why);
        out.push((round4(score), v));
    }
    out.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap_or(std::cmp::Ordering::Equal));
    out.into_iter().take(k).map(|x| x.1).collect()
}

/// If the first two candidates are close, what to ask next: the type's unanswered option questions.
pub fn next_questions(tipo: &str, resp: &Map<String, Value>, cands: &[Value], n: usize) -> Vec<Value> {
    let score = |i: usize| cands[i]["puntaje"].as_f64().unwrap_or(0.0);
    if cands.len() < 2 || score(0) - score(1) > 0.12 { return vec![] }
    kind(tipo).unwrap()["preguntas"].as_array().unwrap().iter().filter(|q| !resp.contains_key(st(q, "id")) && matches!(st(q, "tipo"), "opcion" | "multi") && st(q, "id") != "sistema").take(n).map(|q| json!({"id": q["id"], "etiqueta": q["etiqueta"]})).collect()
}
