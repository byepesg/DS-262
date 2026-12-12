//! Per-finding analysis of an incident for the analyst (not the whole incident embedded as one text, which lets dominant words win).
//! Structure: one-line summary -> chain grouped by stage -> immediate actions -> what else to look for -> context (groups and mitigations, last).
//! Everything comes from the findings and from FIXED, reviewable rules: this template invents nothing and needs no LLM. Groups appear only as a consistent pattern, never as attribution.
use serde_json::{json, Map, Value};
use std::collections::{HashMap, HashSet};

const PRIOR: [&str; 2] = ["TA0042", "TA0043"]; // resource development and reconnaissance happen outside your logs: never suggested for an observed event
const GENERIC: [&str; 7] = ["", "-", "root", "system", "nt authority\\system", "unknown", "n/a"];

fn s<'a>(v: &'a Value, k: &str) -> &'a str { v.get(k).and_then(|x| x.as_str()).unwrap_or("") }
fn slice(f: &str, a: usize, b: usize) -> String { f.chars().skip(a).take(b.saturating_sub(a)).collect() }
fn hour(f: &str, with_day: bool) -> String { format!("{}{}", if with_day { format!("{}/{} ", slice(f, 8, 10), slice(f, 5, 7)) } else { String::new() }, slice(f, 11, 16)) }

fn detail(h: &Value) -> String {
    let c = h.get("contexto").cloned().unwrap_or(Value::Null);
    let cs = |k: &str| c.get(k).and_then(|x| x.as_str()).unwrap_or("").to_string();
    let (u, ef) = (s(h, "usuario").to_string(), cs("usuario_efectivo"));
    let who = if !u.is_empty() && !ef.is_empty() && ef != u { format!("{u} → {ef}") } else if !u.is_empty() { u } else { ef };
    let what = { let w = if cs("comando").is_empty() { cs("proceso") } else { cs("comando") }; w.chars().take(90).collect::<String>() };
    let outcome = cs("resultado");
    let result = match outcome.to_lowercase().as_str() { "success" => "correcto".to_string(), "failure" => "falló".to_string(), "unknown" => String::new(), _ => outcome };
    let ip = s(h, "ip");
    [who, what, if ip.is_empty() { String::new() } else { format!("desde {ip}") }, if cs("equipo").is_empty() { String::new() } else { format!("en {}", cs("equipo")) }, result].into_iter().filter(|x| !x.is_empty()).collect::<Vec<_>>().join(" · ")
}

fn priority(level: &str, order: &[String]) -> (String, String) {
    let tacs: HashSet<&str> = order.iter().map(|x| x.as_str()).collect();
    let base = match level { "critico" | "alto" => "alta", "medio" => "media", "bajo" => "baja", _ => "media" };
    let fin = order.iter().position(|t| t == "TA0010" || t == "TA0040");
    if let Some(f) = fin {
        if order.len() >= 3 && order[..f].iter().any(|t| matches!(t.as_str(), "TA0001" | "TA0006" | "TA0004")) {
            let what = if tacs.contains("TA0010") { "la exfiltración de datos" } else { "un impacto sobre los sistemas" };
            return ("alta".into(), format!("la cadena llega a {what} después de acceso, credenciales o privilegios{}", if base == "alta" { String::new() } else { format!(", aunque el puntaje de riesgo solo la ponga en {base}") }));
        }
    }
    (base.into(), match base { "alta" => "riesgo calculado alto", "media" => "riesgo calculado medio", _ => "riesgo calculado bajo" }.into())
}

fn pattern(tacs: &HashSet<String>, tecs: &HashSet<String>, stages: usize) -> String {
    let has = |t: &str| tacs.contains(t);
    if has("TA0010") { return format!("exfiltración de datos{}", if has("TA0001") || has("TA0006") || tecs.iter().any(|t| t.starts_with("T1078")) { " con una cuenta posiblemente comprometida" } else { "" }) }
    if has("TA0040") { return "impacto sobre sistemas o datos (cifrado, borrado o interrupción)".into() }
    if has("TA0006") && has("TA0001") { return "acceso con credenciales robadas o adivinadas".into() }
    if has("TA0003") || has("TA0004") { return "persistencia o escalada de privilegios".into() }
    if has("TA0008") { return "movimiento lateral entre equipos".into() }
    format!("actividad sospechosa en {stages} {}", if stages == 1 { "etapa" } else { "etapas" })
}

fn actions(tacs: &HashSet<String>, tecs: &HashSet<String>, u: &str, ip: &str, host: &str) -> Vec<Value> {
    let (u_, ip_, h_) = (if u.is_empty() { "la cuenta".to_string() } else { format!("«{u}»") }, if ip.is_empty() { "el origen" } else { ip }, if host.is_empty() { "el equipo".to_string() } else { format!("«{host}»") });
    let has = |t: &str| tacs.contains(t);
    let tec = |ps: &[&str]| tecs.iter().any(|t| ps.iter().any(|p| t.starts_with(p)));
    let mut a: Vec<(u8, String)> = vec![];
    if tec(&["T1078"]) || ((has("TA0001") || has("TA0006")) && !u.is_empty()) { a.push((1, format!("Suspende {u_} y revoca sus sesiones y tokens activos."))); }
    if tec(&["T1098"]) { a.push((1, "Revierte el cambio de rol o de permisos y averigua quién lo otorgó y desde dónde.".into())); }
    else if has("TA0004") { a.push((2, format!("Confirma con {} que el uso de privilegios elevados (sudo, cambios de permisos) estaba autorizado.", if u.is_empty() { "el responsable".to_string() } else { u_.clone() }))); }
    if has("TA0010") || tec(&["T1567", "T1041", "T1048"]) { a.push((1, "Revisa qué se subió, cuánto y a dónde (destino, volumen y hora), bloquea ese destino y conserva los registros.".into())); }
    if has("TA0040") { a.push((1, format!("Aísla {h_} de la red y comprueba el estado de los respaldos antes de restaurar nada."))); }
    if !ip.is_empty() { a.push((2, format!("Bloquea {ip_} en el cortafuegos o el proxy (antes comprueba que no sea una salida NAT compartida)."))); }
    if has("TA0009") || tec(&["T1560"]) { a.push((2, "Identifica los archivos comprimidos o reunidos, de dónde salieron y si contienen datos sensibles.".into())); }
    if tec(&["T1110"]) { a.push((2, "Restablece la contraseña de las cuentas atacadas y exige un segundo factor.".into())); }
    if has("TA0002") { a.push((2, format!("Captura la línea de comandos y el árbol de procesos en {h_}; aísla el equipo si el comando no se reconoce."))); }
    if has("TA0003") && !tec(&["T1098"]) { a.push((2, format!("Revisa tareas programadas, servicios y claves de arranque nuevos en {h_}."))); }
    if has("TA0008") { a.push((2, format!("Revisa a qué equipos se conectó {u_} desde {h_}."))); }
    if a.is_empty() { a.push((3, "Confirma con el dueño de la cuenta o del equipo si la actividad era esperada.".into())); }
    a.sort_by_key(|x| x.0);
    let mut seen = HashSet::new();
    a.into_iter().filter(|(_, t)| seen.insert(t.clone())).take(6).map(|(u, t)| json!({"urgencia": u, "texto": t})).collect()
}

fn look_for(tacs: &HashSet<String>, tecs: &HashSet<String>, users: &[String], ips: &[String]) -> Vec<String> {
    let mut b = vec![];
    if let Some(ip) = ips.first() { b.push(format!("Otros inicios de sesión y conexiones desde {ip} en las últimas 24 horas, y qué otras cuentas tocó.")); }
    if let Some(u) = users.first() { b.push(format!("Otros equipos y orígenes desde los que «{u}» inició sesión en los últimos 7 días.")); }
    if tecs.iter().any(|t| t.starts_with("T1098")) { b.push("Otros cambios de rol o de permisos recientes en la misma cuenta, o hechos por la misma cuenta administradora.".into()); }
    else if tacs.contains("TA0004") { b.push("Otros usos de privilegios elevados (sudo, cambios de permisos) por la misma cuenta o en el mismo equipo.".into()); }
    if tacs.contains("TA0010") { b.push("Otras subidas grandes hacia el mismo destino desde otras cuentas o equipos.".into()); }
    if users.len() > 1 { b.push(format!("{} cuentas aparecen en el incidente: ¿comparten origen? Podría ser un solo actor.", users.len())); }
    b.truncate(5);
    b
}

struct Step { v: Map<String, Value>, users: HashSet<String>, ini: String, fin: String, times: i64 }

fn stages(chain: &[Step]) -> Vec<Value> {
    let mut order: Vec<Value> = vec![];
    let mut groups: Vec<(Value, Vec<&Step>)> = vec![];
    for p in chain { let key = p.v["tactica"].clone(); match groups.iter_mut().find(|(k, _)| *k == key) { Some((_, v)) => v.push(p), None => { groups.push((key, vec![p])); } } }
    let mut out: Vec<(String, Value)> = vec![];
    for (tac, steps) in &groups {
        let mut tech: Vec<(String, String, i64)> = vec![];
        for p in steps { if let Some(t) = p.v["tecnica"].as_str() { match tech.iter_mut().find(|x| x.0 == t) { Some(x) => x.2 += p.times, None => tech.push((t.to_string(), p.v["tecnica_nombre"].as_str().unwrap_or("").to_string(), p.times)) } } }
        let mut tech2 = tech.clone(); tech2.sort_by_key(|x| std::cmp::Reverse(x.2));
        let users: HashSet<&String> = steps.iter().flat_map(|p| p.users.iter()).collect();
        let ini = steps.iter().map(|p| p.ini.clone()).min().unwrap_or_default(); let fin = steps.iter().map(|p| p.fin.clone()).max().unwrap_or_default();
        let mut mayor = steps[0]; for p in steps { if p.times > mayor.times { mayor = p; } }
        out.push((ini.clone(), json!({"tactica": tac, "tactica_nombre": steps[0].v["tactica_nombre"], "pasos": steps.len(), "eventos": steps.iter().map(|p| p.times).sum::<i64>(), "usuarios": users.len(),
            "tecnicas": tech2.iter().take(4).map(|(i, n, c)| json!({"id": i, "nombre": n, "n": c})).collect::<Vec<_>>(), "desde": hour(&ini, true), "hasta": hour(&fin, true), "ejemplo": mayor.v["titulo"],
            "lista": steps.iter().take(40).map(|p| json!({"hora": p.v["hora"], "titulo": p.v["titulo"], "detalle": p.v["detalle"], "tecnica": p.v["tecnica"], "veces": p.times})).collect::<Vec<_>>(), "lista_recortada": steps.len() > 40})));
    }
    out.sort_by(|a, b| a.0.cmp(&b.0));
    for (_, v) in out { order.push(v); }
    order
}

pub type Suggest<'a> = &'a dyn Fn(&str) -> Vec<Value>;

pub struct Ctx<'a> {
    pub technique_names: &'a HashMap<String, String>,
    pub tactic_names: &'a HashMap<String, String>,
    pub graph: &'a dyn Fn(&[String]) -> Option<Value>,
    pub attribute: &'a dyn Fn(&HashSet<String>, usize) -> Option<Value>,
    pub useful: &'a dyn Fn(Vec<Value>) -> (Vec<Value>, usize),
    /// Suggested techniques for ONE finding without a technique: `(title) -> [{id, nombre, tacticas: [English names]}]`.
    pub suggest: Option<Suggest<'a>>,
}

pub fn analyze(inc: &Value, ctx: &Ctx) -> Value {
    let id_of_tac: HashMap<&str, &str> = ctx.tactic_names.iter().map(|(k, v)| (v.as_str(), k.as_str())).collect();
    let mut findings: Vec<&Value> = inc["hallazgos"].as_array().map(|a| a.iter().collect()).unwrap_or_default();
    findings.sort_by(|a, b| s(a, "fecha").cmp(s(b, "fecha")));
    let days: HashSet<String> = findings.iter().map(|h| slice(s(h, "fecha"), 0, 10)).collect();
    let several = days.len() > 1;
    let mut chain: Vec<Step> = vec![];
    let mut index: HashMap<(String, String, String), usize> = HashMap::new();
    let (mut seen_titles, mut suggested, mut n_sug): (HashSet<String>, Vec<Value>, usize) = (HashSet::new(), vec![], 0);
    for h in findings {
        let (mut tec, mut tac, mut origin) = (h["tecnica"].as_str().map(String::from), h["tactica"].as_str().map(String::from), "wazuh");
        if tec.is_none() && n_sug < 4 && !seen_titles.contains(s(h, "titulo")) {
            if let Some(sug) = ctx.suggest {
                n_sug += 1;
                for c in sug(s(h, "titulo")) {
                    let ts: Vec<&str> = c["tacticas"].as_array().map(|a| a.iter().filter_map(|n| id_of_tac.get(n.as_str()?).copied()).collect()).unwrap_or_default();
                    if !ts.is_empty() && ts.iter().any(|t| !PRIOR.contains(t)) {
                        tec = c["id"].as_str().map(String::from); tac = ts.iter().find(|t| !PRIOR.contains(t)).map(|t| t.to_string()); origin = "sugerida";
                        suggested.push(json!({"hallazgo": h["titulo"], "tecnica": c["id"]})); break;
                    }
                }
            }
        }
        let key = (tac.clone().unwrap_or_default(), tec.clone().unwrap_or_default(), s(h, "titulo").to_string());
        if let Some(&p) = index.get(&key) {
            let step = &mut chain[p];
            step.times += 1; step.fin = s(h, "fecha").into();
            let times = step.times; step.v.insert("veces".into(), json!(times)); step.v.insert("fin".into(), json!(s(h, "fecha")));
            if !s(h, "usuario").is_empty() { step.users.insert(s(h, "usuario").into()); }
            continue;
        }
        seen_titles.insert(s(h, "titulo").to_string());
        let mut v = Map::new();
        v.insert("hora".into(), json!(hour(s(h, "fecha"), several))); v.insert("tactica".into(), json!(tac));
        v.insert("tactica_nombre".into(), json!(tac.as_ref().map(|t| ctx.tactic_names.get(t).cloned().unwrap_or(t.clone())).unwrap_or("sin etapa".into())));
        v.insert("tecnica".into(), json!(tec)); v.insert("tecnica_nombre".into(), json!(tec.as_ref().map(|t| ctx.technique_names.get(t).cloned().unwrap_or_default()).unwrap_or_default()));
        v.insert("titulo".into(), json!(s(h, "titulo"))); v.insert("detalle".into(), json!(detail(h))); v.insert("origen".into(), json!(origin)); v.insert("veces".into(), json!(1));
        v.insert("ini".into(), json!(s(h, "fecha"))); v.insert("fin".into(), json!(s(h, "fecha")));
        let users: HashSet<String> = if s(h, "usuario").is_empty() { HashSet::new() } else { HashSet::from([s(h, "usuario").to_string()]) };
        index.insert(key, chain.len());
        chain.push(Step { v, users, ini: s(h, "fecha").into(), fin: s(h, "fecha").into(), times: 1 });
    }
    let stage_list = stages(&chain);
    let chain_json: Vec<Value> = chain.iter().map(|p| { let mut m = p.v.clone(); m.insert("usuarios_n".into(), json!(p.users.len())); Value::Object(m) }).collect();
    let tacs: HashSet<String> = chain.iter().filter_map(|p| p.v["tactica"].as_str().map(String::from)).collect();
    let tecs: HashSet<String> = chain.iter().filter_map(|p| p.v["tecnica"].as_str().map(String::from)).collect();
    let users: Vec<String> = inc["usuarios"].as_array().map(|a| a.iter().filter_map(|u| u.as_str()).filter(|u| !GENERIC.contains(&u.to_lowercase().as_str())).map(String::from).collect()).unwrap_or_default();
    let strs = |k: &str| -> Vec<String> { inc[k].as_array().map(|a| a.iter().filter_map(|x| x.as_str().map(String::from)).collect()).unwrap_or_default() };
    let (ips, agents) = (strs("ips"), strs("agentes"));
    let mut order: Vec<String> = vec![];
    for p in &chain { if let Some(t) = p.v["tactica"].as_str() { if !order.iter().any(|x| x == t) { order.push(t.into()); } } }
    let (prio, reason) = priority(s(inc, "nivel"), &order);
    let mut sorted_tecs: Vec<String> = tecs.iter().cloned().collect(); sorted_tecs.sort(); sorted_tecs.truncate(5);
    let mut context = json!({"grupos": [], "mitigaciones": [], "aviso_grupos": "", "aviso_mitigaciones": ""});
    if !tecs.is_empty() {
        if let Some(g) = (ctx.graph)(&sorted_tecs) {
            let ms: Vec<Value> = g["mitigaciones"].as_array().cloned().unwrap_or_default().iter().map(|m| json!({"id": m["id"], "nombre": m["nombre"]})).collect();
            let (ms, omitted) = (ctx.useful)(ms);
            context["mitigaciones_genericas_omitidas"] = json!(omitted);
            context["mitigaciones"] = json!(ms.iter().take(3).collect::<Vec<_>>());
            if !ms.is_empty() { context["aviso_mitigaciones"] = json!("Medidas para PREVENIR después; no sustituyen las acciones inmediatas."); }
        }
    }
    if !tecs.is_empty() {
        if let Some(g) = (ctx.attribute)(&tecs, tacs.len()) {
            context["grupos"] = json!([{"id": g["id"], "nombre": g["nombre"]}]);
            context["aviso_grupos"] = json!(format!("Las técnicas de esta cadena coinciden en un {} % con las de {} y con ningún otro grupo de forma parecida. Es consistencia con un patrón conocido, no una atribución.", (g["cobertura"].as_f64().unwrap_or(0.0) * 100.0).round() as i64, g["nombre"].as_str().unwrap_or("")));
        }
    }
    let summary_chain = if chain.is_empty() { String::new() } else {
        let ev: i64 = chain.iter().map(|p| p.times).sum();
        let ini = chain.iter().map(|p| p.ini.clone()).min().unwrap(); let fin = chain.iter().map(|p| p.fin.clone()).max().unwrap();
        format!("{} {} ({} {}) en {} {}{}.", chain.len(), if chain.len() == 1 { "paso" } else { "pasos" }, ev, if ev == 1 { "evento" } else { "eventos" }, stage_list.len(), if stage_list.len() == 1 { "etapa" } else { "etapas" }, if ini != fin { format!(", del {} al {}", hour(&ini, true), hour(&fin, true)) } else { String::new() })
    };
    json!({"resumen": format!("Posible {}. Prioridad {prio}.", pattern(&tacs, &tecs, tacs.len())), "prioridad": prio, "razon_prioridad": reason, "cadena": chain_json, "etapas": stage_list, "resumen_cadena": summary_chain,
        "acciones": actions(&tacs, &tecs, users.first().map(|x| x.as_str()).unwrap_or(""), ips.first().map(|x| x.as_str()).unwrap_or(""), agents.first().map(|x| x.as_str()).unwrap_or("")),
        "buscar": look_for(&tacs, &tecs, &users, &ips), "contexto": context, "sugeridas": suggested,
        "aviso": "Análisis automático a partir de los hallazgos; no confirma un ataque. Las acciones son una guía general que debes ajustar a tu procedimiento."})
}
