//! Builds the incident objects the console expects (same shape and Spanish keys as the reference API) from stored findings, using the correlation engine in `curru-core`.
use crate::attack::Catalog;
use curru_core::{correlate, Alert, Config, Level};
use serde_json::{json, Value};

const GENERIC_USERS: [&str; 7] = ["", "-", "root", "system", "nt authority\\system", "unknown", "n/a"];

fn sv<'a>(v: &'a Value, k: &str) -> &'a str { v.get(k).and_then(|x| x.as_str()).unwrap_or("") }

fn to_alert(a: &Value) -> Alert {
    let opt = |k: &str| { let s = sv(a, k); if s.is_empty() { None } else { Some(s.to_string()) } };
    Alert { id: sv(a, "wazuh_finding_id").into(), timestamp: sv(a, "fecha").into(), ip: opt("ip"), user: opt("usuario"), action: opt("accion"),
            tactics: a["tacticas"].as_array().map(|t| t.iter().filter_map(|x| x.as_str().map(String::from)).collect()).unwrap_or_default(), technique: opt("technique_id"),
            score: a["puntaje"].as_f64().unwrap_or(0.0), agent: opt("agente"), rule: opt("regla_id"), event: opt("evento_id") }
}

pub fn level_name(l: Level) -> &'static str { match l { Level::Critical => "critico", Level::High => "alto", Level::Medium => "medio", Level::Low => "bajo" } }

/// Incidents from stored findings, highest risk first.
pub fn build(stored: &[Value], cat: &Catalog, cfg: &Config) -> Vec<Value> {
    let alerts: Vec<Alert> = stored.iter().map(to_alert).collect();
    let names = cat.tactic_names();
    let place: std::collections::HashMap<&str, usize> = cat.tactics.iter().enumerate().map(|(i, (id, _))| (id.as_str(), i)).collect();
    correlate(&alerts, cfg).into_iter().map(|inc| {
        let g: Vec<&Value> = inc.findings.iter().map(|&i| &stored[i as usize]).collect();
        let uniq = |f: &dyn Fn(&Value) -> String| { let mut v: Vec<String> = g.iter().map(|a| f(a)).filter(|x| !x.is_empty()).collect(); v.sort(); v.dedup(); v };
        let ips = inc.ips.clone(); // the engine's canonical spelling: one address, one entry
        let users = uniq(&|a| { let u = sv(a, "usuario"); if GENERIC_USERS.contains(&u.to_lowercase().as_str()) { String::new() } else { u.to_string() } });
        let agents = uniq(&|a| sv(a, "agente").to_string());
        let teams = uniq(&|a| a["contexto"]["equipo"].as_str().unwrap_or("").to_string());
        let worst = g.iter().fold(g[0], |m, a| if a["puntaje"].as_f64().unwrap_or(0.0) > m["puntaje"].as_f64().unwrap_or(0.0) { a } else { m });
        let order = &inc.tactics_in_order;
        let stages = order.iter().map(|t| names.get(t).cloned().unwrap_or(t.clone())).collect::<Vec<_>>().join(" → ");
        let joined = if g.len() > 1 && !inc.links.is_empty() {
            format!("Unidos por {}. ", inc.links.iter().take(6).map(|(k, v)| if k == "ip" { format!("la IP {v}") } else { format!("la cuenta {v}") }).collect::<Vec<_>>().join(" y "))
        } else { String::new() };
        let why = format!("{joined}{}{}{}", if order.len() > 1 { format!("{} etapas de ataque en orden: {stages}. ", order.len()) } else if !order.is_empty() { format!("Una sola etapa: {stages}. ") } else { "Sin técnica asignada. ".into() },
            if ips.is_empty() { String::new() } else { format!("Origen {}. ", ips.join(", ")) },
            if users.is_empty() { String::new() } else { format!("Cuentas: {}{}.", users.iter().take(4).cloned().collect::<Vec<_>>().join(", "), if users.len() > 4 { "…" } else { "" }) });
        let mut sorted_tac = order.clone(); sorted_tac.sort_by_key(|t| place.get(t.as_str()).copied().unwrap_or(99));
        json!({
            "id": inc.id, "riesgo": inc.risk, "nivel": level_name(inc.level),
            "desglose": {"severidad_maxima": inc.breakdown.max_severity, "etapas_extra": inc.breakdown.extra_stages, "repeticion": inc.breakdown.repetition, "secuencia": inc.breakdown.sequence},
            "titulo": sv(worst, "descripcion"), "porque": why.trim(), "n_hallazgos": g.len(), "duplicados": inc.duplicates, "uniones": inc.links.iter().map(|(k, v)| json!({"tipo": k, "valor": v})).collect::<Vec<_>>(), "desde": sv(g[0], "fecha"), "hasta": sv(g[g.len() - 1], "fecha"),
            "ips": ips, "usuarios": users, "agentes": agents, "equipos": teams, "tacticas": sorted_tac, "tacticas_en_orden": order,
            "tecnicas": inc.techniques.iter().map(|(t, n)| json!({"id": t, "n": n})).collect::<Vec<_>>(),
            "demo": g.iter().all(|a| sv(a, "fuente").starts_with("demo")),
            "hallazgos": g.iter().map(|a| json!({"id": sv(a, "wazuh_finding_id"), "tactica": a["tacticas"].as_array().and_then(|t| t.first()).cloned().unwrap_or(Value::Null), "fecha": sv(a, "fecha"), "titulo": sv(a, "descripcion"),
                "puntaje": a["puntaje"], "tecnica": a.get("technique_id").cloned().unwrap_or(Value::Null), "accion": sv(a, "accion"), "usuario": sv(a, "usuario"), "ip": sv(a, "ip"), "contexto": a.get("contexto").cloned().unwrap_or(json!({}))})).collect::<Vec<_>>(),
        })
    }).collect()
}

/// The incidents that are still open, given every incident and the closed cases. An incident is closed only when EVERY one of its findings belongs to a closed case:
/// new evidence that joins a closed incident (or an incident that grew by merging with another) is open again, with `evidencia_nueva` (how many findings are new)
/// and `caso_previo` (how the earlier case ended). A case saved without its finding list (very old data) still matches by incident id.
pub fn open_only(all: &[Value], cases: &[Value]) -> Vec<Value> {
    let mut by_finding: std::collections::HashMap<&str, &Value> = std::collections::HashMap::new();
    for c in cases { for id in c["hallazgos_ids"].as_array().into_iter().flatten().filter_map(|x| x.as_str()) { by_finding.insert(id, c); } }
    let by_id: std::collections::HashMap<&str, &Value> = cases.iter().filter_map(|c| Some((c["incidente_id"].as_str()?, c))).collect();
    let mut open = vec![];
    for inc in all {
        let ids: Vec<&str> = inc["hallazgos"].as_array().into_iter().flatten().filter_map(|h| h["id"].as_str()).collect();
        let known: Vec<&&Value> = ids.iter().filter_map(|i| by_finding.get(i)).collect();
        let legacy = known.is_empty() && by_id.get(inc["id"].as_str().unwrap_or("")).is_some_and(|c| c["hallazgos_ids"].as_array().is_none_or(|a| a.is_empty()));
        if legacy || (!ids.is_empty() && known.len() == ids.len()) { continue }
        let mut v = inc.clone();
        if let Some(c) = known.first() {
            v["evidencia_nueva"] = json!(ids.len() - known.len());
            v["caso_previo"] = json!({"incidente_id": c["incidente_id"], "resultado": c["resultado"], "cerrado": c["cerrado"]});
        }
        open.push(v);
    }
    open
}
