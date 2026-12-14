//! HTTP server: the same routes and Spanish keys as the reference API, so the web console works unchanged, plus the console itself served from the same origin.
use crate::{analysis, assisted, auth::{Auth, Verdict}, neo4j::Neo4j, attack::Catalog, config::{self, Config}, embed::Embedder, incidents, intent, llm, memory, qdrant::{confidence, Hit, Qdrant}, relevance, store::Store, wazuh};
use anyhow::{Context, Result};
use axum::{extract::{ConnectInfo, DefaultBodyLimit, Path, Query, Request, State}, http::{HeaderMap, HeaderValue, StatusCode}, middleware::{self, Next}, response::{IntoResponse, Response}, routing::{get, post}, Json, Router};
use hmac::{Hmac, Mac};
use regex::Regex;
use serde::Deserialize;
use serde_json::{json, Map, Value};
use sha2::Sha256;
use std::{collections::{HashMap, HashSet}, sync::{Arc, Mutex}, time::{Duration, Instant}};

pub struct App {
    cfg: Config, cat: Catalog, neo4j: Option<Neo4j>, store: Store, embedder: Embedder, qdrant: Qdrant,
    rate: Mutex<HashMap<String, (Instant, u32)>>, cache: Mutex<HashMap<String, (Instant, Value)>>, descriptions: Mutex<HashMap<String, String>>, warmed: Mutex<Option<Instant>>,
    auth: Option<Auth>, corr: curru_core::Config, case_index: Mutex<Option<Arc<memory::Index>>>,
    /// incidents built from the findings at store version N (rebuilt only when the findings change)
    inc_cache: Mutex<Option<(u64, Arc<Vec<Value>>)>>, poll_status: Mutex<Value>,
}
type S = State<Arc<App>>;
type Res = Result<Json<Value>, (StatusCode, Json<Value>)>;

fn err(code: u16, msg: impl Into<String>) -> (StatusCode, Json<Value>) { (StatusCode::from_u16(code).unwrap(), Json(json!({"detail": msg.into()}))) }
fn ok(v: Value) -> Res { Ok(Json(v)) }
async fn blocking<T: Send + 'static>(f: impl FnOnce() -> T + Send + 'static) -> T { tokio::task::spawn_blocking(f).await.expect("handler panicked") }
fn round4(x: f64) -> f64 { format!("{x:.4}").parse().unwrap_or(x) }

impl App {
    /// `true` while the caller is under `max` requests in the last 60 s.
    /// `who` must come from the connection (the peer address), never from something the client sends. Old entries are dropped and the table has a ceiling.
    fn allow(&self, who: &str, max: u32) -> bool {
        let mut r = self.rate.lock().unwrap();
        if r.len() >= 5_000 { r.retain(|_, (t, _)| t.elapsed() < Duration::from_secs(60)); }
        if r.len() >= 20_000 && !r.contains_key(who) { return false; }
        let e = r.entry(who.to_string()).or_insert((Instant::now(), 0));
        if e.0.elapsed() > Duration::from_secs(60) { *e = (Instant::now(), 0); }
        e.1 += 1; e.1 <= max
    }

    /// Query -> embedding -> Qdrant -> candidates, grouped by family (parent + subtechniques) so the ~9 points that are only granularity do not crowd the list.
    fn search(&self, query: &str, k: usize) -> Result<Value, (StatusCode, Json<Value>)> {
        let query = query.split_whitespace().collect::<Vec<_>>().join(" ").chars().take(2000).collect::<String>();
        if query.is_empty() { return Err(err(422, "consulta vacia")) }
        // two levels: the process (10 min, recent first) and SQLite (24 h, survives restarts). The key is a hash of model + k + the normalized query.
        let key = { use sha2::{Digest, Sha256}; Sha256::digest(format!("{}|{k}|{}", self.cfg.embedding.model, query.to_lowercase())).iter().map(|b| format!("{b:02x}")).collect::<String>() };
        if let Some((t, v)) = self.cache.lock().unwrap().get(&key) { if t.elapsed() < Duration::from_secs(600) { let mut v = v.clone(); v["cache"] = json!(true); return Ok(v) } }
        if let Some(mut v) = self.store.cache_get(&key, 24 * 3600) { v["consulta"] = json!(query); v["cache"] = json!(true); self.cache.lock().unwrap().insert(key, (Instant::now(), v.clone())); return Ok(v) }
        let hits: Vec<Hit> = self.embedder.embed(&query).and_then(|v| self.qdrant.search(&v, k)).map_err(|e| err(503, format!("el buscador no está disponible: {e:#}")))?;
        let cands: Vec<Value> = hits.iter().map(|h| json!({"rango": h.rank, "id": h.id, "nombre": h.name, "puntaje": round4(h.score), "subtecnica": h.subtechnique, "padre": h.parent, "tacticas": h.tactics, "plataformas": h.platforms})).collect();
        let mut fams: Vec<(String, Value, Vec<Value>)> = vec![];
        for c in &cands {
            let f = c["padre"].as_str().unwrap_or(c["id"].as_str().unwrap_or("")).to_string();
            let m = json!({"id": c["id"], "nombre": c["nombre"], "rango": c["rango"]});
            match fams.iter_mut().find(|x| x.0 == f) { Some(x) => x.2.push(m), None => fams.push((f, c.clone(), vec![m])) }
        }
        let res = json!({"consulta": query, "modelo": self.cfg.embedding.model, "candidatas": cands, "familias": fams.into_iter().map(|(f, b, m)| json!({"familia": f, "mejor": b, "miembros": m})).collect::<Vec<_>>(), "cache": false});
        { let mut stored = res.clone(); stored.as_object_mut().map(|o| o.remove("consulta")); self.store.cache_put(&key, &stored); }
        let mut c = self.cache.lock().unwrap();
        if c.len() >= 2000 { // evict the oldest quarter instead of dropping everything
            let mut ages: Vec<(Instant, String)> = c.iter().map(|(k, v)| (v.0, k.clone())).collect(); ages.sort();
            for (_, k) in ages.into_iter().take(500) { c.remove(&k); }
        }
        c.insert(key, (Instant::now(), res.clone()));
        Ok(res)
    }

    /// Graph context for technique ids: Neo4j when it is configured and answers, otherwise the local graph built from the STIX bundle (same shape).
    fn expand(&self, ids: &[String]) -> Option<Value> { self.neo4j.as_ref().and_then(|n| n.expand(ids)).or_else(|| self.cat.expand(ids)) }
    fn graph(&self, hits: &[Value]) -> Option<Value> { self.expand(&hits.iter().take(5).filter_map(|c| c["id"].as_str().map(String::from)).collect::<Vec<_>>()) }

    /// Of the graph context, ONLY what serves what was asked: groups only if asked; mitigations only if asked or (about one technique) the specific ones. Returns (filtered, omitted and why).
    fn useful_context(&self, query: &str, g: Option<&Value>, technique_asked: bool) -> (Option<Value>, Value) {
        let Some(g) = g else { return (None, json!({})) };
        let asks = relevance::asked(query);
        let mut omit = Map::new();
        let actors: Vec<Value> = if asks.contains("grupos") { g["actores"].as_array().map(|a| a.iter().filter(|x| x["tipo"] == "grupo").take(4).cloned().collect()).unwrap_or_default() } else { vec![] };
        if g["actores"].as_array().is_some_and(|a| !a.is_empty()) && actors.is_empty() { omit.insert("grupos".into(), json!("no se mencionan: describiste algo que viste (no hay una cadena de ataque) y no preguntaste por grupos")); }
        let (mut ms, n_generic) = relevance::useful_mitigations(&self.cat, g["mitigaciones"].as_array().cloned().unwrap_or_default(), asks.contains("mitigaciones"));
        if !(asks.contains("mitigaciones") || technique_asked) { omit.insert("mitigaciones".into(), json!("no se mencionan: no preguntaste cómo mitigar")); ms.clear(); } else if n_generic > 0 { omit.insert("mitigaciones_genericas".into(), json!(n_generic)); }
        let mut out = g.clone(); out["actores"] = json!(actors); out["mitigaciones"] = json!(ms.into_iter().take(3).collect::<Vec<_>>());
        (Some(out), Value::Object(omit))
    }

    fn rule_reply(&self, p: &Req, kind: &str, text: &str, extra: Value) -> Value {
        self.store.audit("chat_intencion", false, kind);
        let mut v = json!({"consulta": p.consulta.chars().take(200).collect::<String>(), "modelo": self.cfg.embedding.model, "candidatas": [], "familias": [], "cache": false, "respuesta": text, "modo": "regla", "aviso": null, "intencion": kind, "sesion_id": p.sesion_id});
        if let (Some(o), Some(e)) = (v.as_object_mut(), extra.as_object()) { for (k, x) in e { o.insert(k.clone(), x.clone()); } }
        v
    }

    /// Questions about the queue ("cuál es el incidente más crítico"): the facts come from the store, the LLM (if any) only phrases them.
    fn answer_queue(&self, p: &Req) -> Value {
        let (mut open, _) = self.open_incidents();
        open.sort_by(|a, b| b["riesgo"].as_f64().partial_cmp(&a["riesgo"].as_f64()).unwrap_or(std::cmp::Ordering::Equal));
        let text = self.cfg.llm.as_ref().filter(|_| !open.is_empty()).and_then(|l| llm::queue_answer(l, &p.consulta, &llm::queue_facts(&open), llm::redactor_for(&open)).ok());
        let mut v = self.rule_reply(p, "bandeja", &text.clone().unwrap_or_else(|| llm::queue_summary(&open)), json!({"incidente_id": open.first().map(|i| i["id"].clone()).unwrap_or(Value::Null)}));
        if text.is_some() { v["modo"] = json!("llm"); }
        v
    }

    fn answer_about_technique(&self, p: &Req, tid: &str) -> Value {
        let Some(t) = self.cat.techniques.get(tid) else { return self.rule_reply(p, "tecnica_desconocida", &format!("No conozco la técnica {tid} en ATT&CK. Revisa el ID o descríbeme lo que viste."), json!({})) };
        let asks = relevance::asked(&p.consulta);
        let wants_description = asks.contains("descripcion") || !(asks.contains("grupos") || asks.contains("mitigaciones"));
        let es: HashMap<&str, &str> = crate::attack::TACTIC_ES.iter().cloned().collect();
        let (mut parts, mut graph, mut omit) = (vec![], None::<Value>, json!({}));
        if wants_description {
            let tac = t.tactics.iter().map(|x| es.get(x.as_str()).copied().unwrap_or(x.as_str())).collect::<Vec<_>>().join(", ");
            let head = format!("{tid} {}{}.", t.name, if tac.is_empty() { String::new() } else { format!(" ({tac})") });
            let extract = self.cat.extract(tid);
            let cached = self.descriptions.lock().unwrap().get(tid).cloned();
            let summary = cached.or_else(|| { let r = self.cfg.llm.as_ref().and_then(|l| if extract.is_empty() { None } else { llm::describe(l, tid, &t.name, &extract).ok() }); if let Some(x) = &r { self.descriptions.lock().unwrap().insert(tid.into(), x.clone()); } r });
            parts.push(match summary { Some(s) => format!("{head} {s}"), None => format!("{head} {extract} (Texto de MITRE, en inglés.)") });
            if !t.subs.is_empty() { let mut s = t.subs.clone(); s.sort(); parts.push(format!("Subtécnicas: {}.", s.iter().take(6).map(|x| format!("{x} {}", self.cat.techniques.get(x).map(|t| t.name.as_str()).unwrap_or(""))).collect::<Vec<_>>().join(", "))); }
            if !t.platforms.is_empty() { parts.push(format!("Aplica a: {}.", t.platforms.iter().take(6).cloned().collect::<Vec<_>>().join(", "))); }
        }
        if asks.contains("grupos") || asks.contains("mitigaciones") {
            graph = self.expand(&[tid.to_string()]);
            let (gu, o) = self.useful_context(&p.consulta, graph.as_ref(), true); omit = o;
            if !wants_description { parts.push(format!("{tid} {}.", t.name)); }
            if asks.contains("mitigaciones") {
                match gu.as_ref().and_then(|g| g["mitigaciones"].as_array()).filter(|m| !m.is_empty()) {
                    Some(m) => parts.push(format!("Mitigaciones: {}.", m.iter().take(5).map(|x| format!("{} ({})", x["nombre"].as_str().unwrap_or(""), x["id"].as_str().unwrap_or(""))).collect::<Vec<_>>().join(", "))),
                    None => parts.push("No hay una mitigación específica para esta técnica (solo genéricas).".into()),
                }
            }
            if asks.contains("grupos") { if let Some(a) = gu.as_ref().and_then(|g| g["actores"].as_array()).filter(|a| !a.is_empty()) { parts.push(format!("La han usado, entre otros: {}. Es contexto, no una atribución.", a.iter().map(|x| x["nombre"].as_str().unwrap_or("")).collect::<Vec<_>>().join(", "))); } }
            if graph.is_none() { parts.push("No tengo el grafo disponible ahora.".into()); }
        }
        let sug: Vec<&str> = [("¿Qué la mitiga?", "mitigaciones"), ("¿Qué grupos la usan?", "grupos")].iter().filter(|(_, k)| !asks.contains(k)).map(|(s, _)| *s).collect();
        self.rule_reply(p, "tecnica", &parts.join(" "), json!({"tecnica": tid, "grafo": graph, "omitido": omit, "sugerencias": sug}))
    }

    /// The closed-case index, rebuilt only when a case is closed or reopened.
    fn case_index(&self) -> Arc<memory::Index> {
        let mut g = self.case_index.lock().unwrap();
        if g.is_none() { *g = Some(Arc::new(memory::Index::build(self.store.cases(self.cfg.server.max_cases).unwrap_or_default().into_iter().filter(|c| !c["excluido"].as_bool().unwrap_or(false)).collect()))); }
        g.clone().unwrap()
    }
    fn forget_index(&self) { *self.case_index.lock().unwrap() = None; }

    /// Every incident the stored findings make, highest risk first. Rebuilt only when the findings change (or on the first call).
    fn all_incidents(&self) -> Arc<Vec<Value>> {
        let v = self.store.version();
        if let Some((cv, a)) = &*self.inc_cache.lock().unwrap() { if *cv == v { return a.clone() } }
        let built = Arc::new(incidents::build(&self.store.alerts(self.cfg.server.max_findings).unwrap_or_default(), &self.cat, &self.corr));
        *self.inc_cache.lock().unwrap() = Some((v, built.clone()));
        built
    }
    /// How many stored findings are NOT being correlated because there are more than `max_findings`.
    fn left_out(&self) -> i64 { (self.store.count_alerts() - self.cfg.server.max_findings as i64).max(0) }

    /// The open incidents, and the closed cases by id. An incident is closed only when EVERY one of its findings belongs to a closed case: new evidence that joins
    /// a closed incident (or an incident that grew by merging with another) is open again, marked with how much is new and how the earlier case ended.
    fn open_incidents(&self) -> (Vec<Value>, HashMap<String, Value>) {
        let cases = self.store.cases(5000).unwrap_or_default();
        let open = incidents::open_only(&self.all_incidents(), &cases);
        (open, cases.into_iter().filter_map(|c| Some((c["incidente_id"].as_str()?.to_string(), c))).collect())
    }
    fn find_incident(&self, iid: &str) -> Result<Value, (StatusCode, Json<Value>)> {
        if !Regex::new(r"^[0-9a-f]{10}$").unwrap().is_match(iid) { return Err(err(422, "id de incidente invalido")) }
        self.all_incidents().iter().find(|i| i["id"] == iid).cloned().ok_or_else(|| err(404, "incidente no encontrado"))
    }
}

#[derive(Deserialize)]
pub struct Req { consulta: String, #[serde(default = "ten")] k: usize, #[serde(default)] sesion_id: Option<String>, #[serde(default = "yes")] con_grafo: bool, #[serde(default)] forzar: bool, #[serde(default)] tecnica_contexto: Option<String> }
fn ten() -> usize { 10 }
fn yes() -> bool { true }
impl Req {
    fn check(&self) -> Result<(), (StatusCode, Json<Value>)> {
        let n = self.consulta.chars().count();
        if n == 0 || n > 2000 { return Err(err(422, "la consulta debe tener entre 1 y 2000 caracteres")) }
        if !(1..=20).contains(&self.k) { return Err(err(422, "k debe estar entre 1 y 20")) }
        if let Some(t) = &self.tecnica_contexto { if !Regex::new(r"^T\d{4}(\.\d{3})?$").unwrap().is_match(t) { return Err(err(422, "tecnica_contexto no es un ID de técnica")) } }
        Ok(())
    }
}

async fn health(State(a): S) -> Json<Value> {
    blocking(move || {
        let mut v = json!({"modelo": a.cfg.embedding.model, "coleccion": a.cfg.qdrant.collection});
        v["qdrant"] = match a.qdrant.count() { Ok(n) => json!(n), Err(e) => json!(format!("NO DISPONIBLE ({e:#})")) };
        v["embedding"] = match a.embedder.embed("prueba") { Ok(_) => json!(true), Err(e) => json!(format!("NO DISPONIBLE ({e:#})")) };
        v["almacen"] = json!(a.store.count_alerts());
        if let Some(w) = &a.cfg.wazuh { v["wazuh"] = json!(w.url); v["sondeo"] = a.poll_status.lock().unwrap().clone(); }
        v["hallazgos_sin_correlar"] = json!(a.left_out());
        if let Some(n) = &a.neo4j { v["neo4j"] = match n.ping() { Ok(_) => json!(true), Err(e) => json!(format!("NO DISPONIBLE ({e:#})")) }; }
        v["llm"] = a.cfg.llm.as_ref().map(|l| json!(format!("{} / {}", l.name, l.model))).unwrap_or(Value::Null);
        let mut missing = vec![];
        if v["qdrant"].is_string() { missing.push(json!({"id": "qdrant", "nivel": "obligatoria", "falta": "Qdrant no responde", "como": "arranca Qdrant y revisa la sección [qdrant] de la configuración (curru setup)"})); }
        if v["embedding"].is_string() { missing.push(json!({"id": "embedding", "nivel": "obligatoria", "falta": "el servidor de embeddings no responde", "como": "arranca llama-server (--embedding --pooling last) o apunta [embedding] a tu servicio (curru setup)"})); }
        if a.cfg.llm.is_none() { missing.push(json!({"id": "llm", "nivel": "opcional", "falta": "no hay modelo de lenguaje: el chat responde con un resumen automático", "como": "curru setup, paso 4"})); }
        if a.cfg.wazuh.is_none() { missing.push(json!({"id": "wazuh", "nivel": "opcional", "falta": "ninguna fuente de Wazuh conectada: solo ves lo que importes o envíes por el webhook", "como": "curru setup, paso 3"})); }
        v["faltan"] = json!(missing);
        Json(v)
    }).await
}

#[derive(Deserialize)] struct AcQ { q: String, #[serde(default = "eight")] limite: usize }
fn eight() -> usize { 8 }
async fn autocomplete(State(a): S, Query(q): Query<AcQ>) -> Res {
    let n = q.q.chars().count();
    if q.q.trim().chars().count() < 2 || n > 100 { return Err(err(422, "q debe tener entre 2 y 100 caracteres")) }
    ok(json!({"q": q.q, "sugerencias": a.cat.autocomplete(&q.q, q.limite.clamp(1, 20))}))
}

async fn warm(State(a): S) -> Json<Value> {
    // hosted embedding services (a GPU that sleeps after minutes) take ~15 s to wake up: ping it when the analyst focuses the box, at most every 4 minutes
    let local = a.cfg.embedding.url.contains("127.0.0.1") || a.cfg.embedding.url.contains("localhost");
    let go = !local && { let mut w = a.warmed.lock().unwrap(); if w.is_none_or(|t| t.elapsed() > Duration::from_secs(240)) { *w = Some(Instant::now()); true } else { false } };
    if go { let a2 = a.clone(); std::thread::spawn(move || { let _ = a2.embedder.embed("calentamiento"); }); }
    Json(json!({"calentando": go}))
}

async fn search_endpoint(State(a): S, ConnectInfo(peer): ConnectInfo<std::net::SocketAddr>, Json(p): Json<Req>) -> Res {
    p.check()?;
    blocking(move || {
        if !a.allow(&format!("buscar:{}", peer.ip()), 30) { a.store.audit("buscar", true, "limite de peticiones"); return Err(err(429, "demasiadas peticiones")) }
        let mut r = a.search(&p.consulta, p.k)?;
        let ids: Vec<String> = r["candidatas"].as_array().unwrap().iter().take(5).filter_map(|c| c["id"].as_str().map(String::from)).collect();
        if p.con_grafo { r["grafo"] = a.graph(r["candidatas"].as_array().unwrap()).unwrap_or(Value::Null); }
        r["sesion_id"] = json!(a.store.record_turn(p.sesion_id.as_deref(), &p.consulta, &format!("candidatas: {}", ids.join(", ")), &ids));
        a.store.audit("buscar", false, &format!("k={} cache={}", p.k, r["cache"]));
        ok(r)
    }).await
}

async fn chat(State(a): S, ConnectInfo(peer): ConnectInfo<std::net::SocketAddr>, Json(p): Json<Req>) -> Res {
    p.check()?;
    blocking(move || {
        if !a.allow(&format!("chat:{}", peer.ip()), 30) { a.store.audit("chat", true, "limite de peticiones"); return Err(err(429, "demasiadas peticiones")) }
        let (kind, sub) = intent::classify(&p.consulta, p.tecnica_contexto.as_deref());
        let (mut kind, mut sub) = intent::refine(&p.consulta, &kind, &sub);
        // text the rules cannot place: ask the LLM whether it is about security before turning it away (obvious off-topic stays a free rule)
        if kind == "fuera_de_tema" && sub == "dudoso" { if let Some(l) = &a.cfg.llm { if llm::is_security(l, &p.consulta).unwrap_or(false) { a.store.audit("chat_intencion", false, "dudoso_aceptado_por_llm"); (kind, sub) = ("observacion".into(), "dudosa".into()); } } }
        match kind.as_str() {
            "charla" if sub == "ayuda" || sub == "identidad" => {
                let mut v = a.rule_reply(&p, &format!("charla:{sub}"), intent::reply(&kind, &sub), json!({}));
                if let Some(t) = a.cfg.llm.as_ref().and_then(|l| llm::about(l, &p.consulta).ok()) { v["respuesta"] = json!(t); v["modo"] = json!("llm"); }
                return ok(v);
            }
            "bandeja" => return ok(a.answer_queue(&p)),
            "charla" | "poco_texto" | "fuera_de_tema" => return ok(a.rule_reply(&p, &if kind == "poco_texto" { kind.clone() } else { format!("{kind}:{sub}") }, intent::reply(&kind, &sub), json!({}))),
            "tecnica" => return ok(a.answer_about_technique(&p, &sub)),
            _ => {}
        }
        let mut r = a.search(&p.consulta, p.k)?;
        let cands = r["candidatas"].as_array().unwrap().clone();
        if cands.is_empty() { return ok(a.rule_reply(&p, "sin_resultados", "No encontré técnicas que encajen.", json!({}))) }
        let g = a.graph(&cands);
        let top = cands[0]["puntaje"].as_f64().unwrap_or(0.0);
        if sub == "dudosa" && top < intent::THRESHOLD_DOUBTFUL && !p.forzar {
            a.store.audit("chat_intencion", false, &format!("dudosa_baja top={top:.2}"));
            let mut v = r.clone(); for k in ["candidatas", "familias", "grafo"] { v.as_object_mut().unwrap().remove(k); }
            v["candidatas"] = json!([]); v["familias"] = json!([]); v["respuesta"] = json!(intent::DOUBTFUL_REJECTION); v["modo"] = json!("regla"); v["aviso"] = Value::Null; v["intencion"] = json!("dudosa_baja"); v["puede_forzar"] = json!(true); v["sesion_id"] = json!(p.sesion_id);
            return ok(v);
        }
        let low = top < if sub == "dudosa" { intent::THRESHOLD_DOUBTFUL } else { intent::THRESHOLD_HIGH };
        let (gu, omit) = a.useful_context(&p.consulta, g.as_ref(), false);
        r["grafo"] = g.unwrap_or(Value::Null); r["omitido"] = omit;
        let hits: Vec<Hit> = cands.iter().enumerate().map(|(i, c)| Hit { rank: i + 1, id: c["id"].as_str().unwrap_or("").into(), name: c["nombre"].as_str().unwrap_or("").into(), score: c["puntaje"].as_f64().unwrap_or(0.0), subtechnique: c["subtecnica"].as_bool().unwrap_or(false), parent: c["padre"].as_str().map(String::from),
            tactics: c["tacticas"].as_array().map(|t| t.iter().filter_map(|x| x.as_str().map(String::from)).collect()).unwrap_or_default(), platforms: vec![] }).collect();
        let (text, note) = match &a.cfg.llm { Some(l) => match llm::answer(l, &p.consulta, &hits, gu.as_ref()) { Ok(t) => (Some(t), None), Err(e) => (None, Some(format!("{e:#}"))) }, None => (None, Some("no hay un modelo de lenguaje configurado".into())) };
        r["respuesta"] = json!(text.clone().unwrap_or_else(|| llm::summary(&hits, gu.as_ref())));
        r["modo"] = json!(if text.is_some() { "llm" } else { "sin-llm" }); r["aviso"] = match (&text, note) { (None, Some(n)) => json!(n), _ => Value::Null };
        r["confianza"] = json!(if low { "baja" } else { "normal" });
        if low { r["aviso_confianza"] = json!(intent::LOW_CONFIDENCE); }
        let ids: Vec<String> = cands.iter().take(5).filter_map(|c| c["id"].as_str().map(String::from)).collect();
        r["sesion_id"] = json!(a.store.record_turn(p.sesion_id.as_deref(), &p.consulta, r["respuesta"].as_str().unwrap_or(""), &ids));
        a.store.audit("chat", false, &format!("modo={} cache={} confianza={}", r["modo"].as_str().unwrap_or(""), r["cache"], r["confianza"].as_str().unwrap_or("")));
        ok(r)
    }).await
}

#[derive(Deserialize)] struct Turn { rol: String, texto: String }
#[derive(Deserialize)] struct CReq { consulta: String, #[serde(default)] sesion_id: Option<String>, #[serde(default)] historial: Vec<Turn> }
/// Free chat: straight to the LLM with the open queue as evidence. Technique search lives in /chat (the «Técnicas» tab).
async fn conversar(State(a): S, ConnectInfo(peer): ConnectInfo<std::net::SocketAddr>, Json(p): Json<CReq>) -> Res {
    let n = p.consulta.chars().count();
    if n == 0 || n > 2000 { return Err(err(422, "la consulta debe tener entre 1 y 2000 caracteres")) }
    blocking(move || {
        if !a.allow(&format!("conversar:{}", peer.ip()), 30) { a.store.audit("conversar", true, "limite de peticiones"); return Err(err(429, "demasiadas peticiones")) }
        let Some(l) = &a.cfg.llm else { return Err(err(503, "no hay un modelo de lenguaje configurado")) };
        let (mut open, _) = a.open_incidents();
        open.sort_by(|x, y| y["riesgo"].as_f64().partial_cmp(&x["riesgo"].as_f64()).unwrap_or(std::cmp::Ordering::Equal));
        let hist: Vec<(String, String)> = p.historial.into_iter().map(|t| (t.rol, t.texto)).collect();
        // if the model fails (quota, network) the analyst still gets the automatic summary of the queue, and is told why, instead of an error box
        let (text, mode, note) = match llm::free(l, &p.consulta, &llm::queue_facts(&open), &hist, llm::redactor_for(&open)) {
            Ok(t) => (t, "llm", Value::Null),
            Err(e) => { a.store.audit("conversar", true, &format!("llm fallo: {e:#}")); (llm::queue_summary(&open), "sin-llm", json!(format!("{e:#}"))) }
        };
        let sid = a.store.record_turn(p.sesion_id.as_deref(), &p.consulta, &text, &[]);
        a.store.audit("conversar", false, &format!("modo={mode}"));
        ok(json!({"respuesta": text, "modo": mode, "aviso": note, "sesion_id": sid, "candidatas": []}))
    }).await
}

async fn form_endpoint() -> Json<Value> { Json(assisted::form().clone()) }

#[derive(Deserialize)] struct AsReq { tipo: String, #[serde(default)] respuestas: Map<String, Value> }
async fn assisted_endpoint(State(a): S, ConnectInfo(peer): ConnectInfo<std::net::SocketAddr>, Json(p): Json<AsReq>) -> Res {
    blocking(move || {
        if !a.allow(&format!("asistida:{}", peer.ip()), 30) { a.store.audit("consulta_asistida", true, "limite de peticiones"); return Err(err(429, "demasiadas peticiones")) }
        let clean = assisted::validate(&p.tipo, &p.respuestas).map_err(|e| err(422, e))?;
        let comp = assisted::compose(&p.tipo, &clean);
        let mut lists = vec![];
        for q in comp["consultas"].as_array().unwrap() { lists.push((a.search(q[0].as_str().unwrap(), 15)?["candidatas"].as_array().cloned().unwrap_or_default(), q[1].as_f64().unwrap_or(1.0))); }
        let mut cands = assisted::fuse(&lists, comp["tacticas"].as_object().unwrap(), &a.cat.tactic_names(), comp["sistema"].as_str(), 10);
        let mx = cands.iter().map(|c| c["puntaje"].as_f64().unwrap_or(0.0)).fold(1e-6, f64::max);
        for c in &mut cands { c["confianza"] = json!(confidence(c["puntaje"].as_f64().unwrap_or(0.0), mx)); }
        let mut related = vec![];
        if ["cuenta", "ip", "equipo"].iter().any(|k| clean.get(*k).is_some()) {
            let (open, _) = a.open_incidents();
            let low = |k: &str| clean.get(k).and_then(|v| v.as_str()).unwrap_or("").to_lowercase();
            let (cu, ip, eq) = (low("cuenta"), low("ip"), low("equipo"));
            let has = |i: &Value, k: &str, x: &str| i[k].as_array().is_some_and(|a| a.iter().any(|v| v.as_str().is_some_and(|s| s.to_lowercase() == x)));
            let reason = |i: &Value| -> String {
                if !cu.is_empty() && has(i, "usuarios", &cu) { return format!("Ya hay un incidente con esa cuenta ({})", clean["cuenta"].as_str().unwrap_or("")) }
                if !ip.is_empty() && i["ips"].as_array().is_some_and(|a| a.iter().any(|v| v.as_str() == Some(&ip))) { return format!("Ya hay un incidente con esa IP ({})", clean["ip"].as_str().unwrap_or("")) }
                if !eq.is_empty() && (has(i, "agentes", &eq) || has(i, "equipos", &eq)) { return format!("Ya hay un incidente con ese equipo ({})", clean["equipo"].as_str().unwrap_or("")) }
                String::new()
            };
            related = open.iter().filter_map(|i| { let m = reason(i); if m.is_empty() { None } else { Some(json!({"id": i["id"], "titulo": i["titulo"], "riesgo": i["riesgo"], "nivel": i["nivel"], "motivo": m})) } }).take(3).collect();
        }
        a.store.audit("consulta_asistida", false, &format!("tipo={} preguntas={}", p.tipo, clean.len()));
        let next = assisted::next_questions(&p.tipo, &clean, &cands, 2);
        ok(json!({"tipo": p.tipo, "candidatas": cands, "por_tus_respuestas": comp["aporto"], "consultas_usadas": comp["consultas"].as_array().unwrap().iter().map(|q| q[0].clone()).collect::<Vec<_>>(), "preguntas_siguientes": next,
                  "incidentes_relacionados": related, "aviso_alcance": assisted::SCOPE, "aviso_privacidad": assisted::PRIVACY, "modelo": a.cfg.embedding.model}))
    }).await
}

async fn context(State(a): S, Path(tid): Path<String>) -> Res {
    if !Regex::new(r"^T\d{4}(\.\d{3})?$").unwrap().is_match(&tid) || !a.cat.techniques.contains_key(&tid) { return Err(err(404, "tecnica desconocida")) }
    ok(json!({"id": tid, "nombre": a.cat.techniques[&tid].name, "grafo": a.expand(std::slice::from_ref(&tid))}))
}

#[derive(Deserialize)] struct Lim { #[serde(default = "fifty")] limite: usize }
fn fifty() -> usize { 50 }
async fn list_incidents(State(a): S, Query(q): Query<Lim>) -> Json<Value> {
    blocking(move || { let (inc, closed) = a.open_incidents(); let total = inc.len(); let left = a.left_out();
        Json(json!({"incidentes": inc.into_iter().take(q.limite.clamp(1, 200)).collect::<Vec<_>>(), "total": total, "cerrados": closed.len(), "tacticas": a.cat.tactics_json(),
                    "recortado": left > 0, "hallazgos_sin_correlar": left, "aviso": if left > 0 { json!(format!("Hay {left} hallazgos más antiguos que no se correlacionan (límite max_findings = {}).", a.cfg.server.max_findings)) } else { Value::Null }})) }).await
}

#[derive(Deserialize)] struct SugQ { #[serde(default = "yes")] sugerir: bool }
async fn analysis_endpoint(State(a): S, ConnectInfo(peer): ConnectInfo<std::net::SocketAddr>, Path(iid): Path<String>, Query(q): Query<SugQ>) -> Res {
    blocking(move || {
        if !a.allow(&format!("analisis:{}", peer.ip()), 60) { return Err(err(429, "demasiadas peticiones")) }
        let inc = a.find_incident(&iid)?;
        let (tn, tac) = (a.cat.technique_names(), a.cat.tactic_names());
        let graph = |ids: &[String]| a.expand(ids);
        let attribute = |t: &HashSet<String>, n: usize| relevance::attribution(&a.cat, t, n);
        let useful = |ms: Vec<Value>| relevance::useful_mitigations(&a.cat, ms, false);
        let suggest = |title: &str| -> Vec<Value> { a.search(title, 3).ok().and_then(|r| r["candidatas"].as_array().cloned()).unwrap_or_default() };
        let ctx = analysis::Ctx { technique_names: &tn, tactic_names: &tac, graph: &graph, attribute: &attribute, useful: &useful, suggest: if q.sugerir { Some(&suggest) } else { None } };
        let r = analysis::analyze(&inc, &ctx);
        a.store.audit("analisis_incidente", false, &format!("{iid} prioridad={}", r["prioridad"].as_str().unwrap_or("")));
        ok(r)
    }).await
}

#[derive(Deserialize)] struct Close { resultado: String, #[serde(default)] nota: String }
async fn close_incident(State(a): S, Path(iid): Path<String>, Json(c): Json<Close>) -> Res {
    if !["falso_positivo", "confirmado", "mitigado"].contains(&c.resultado.as_str()) { return Err(err(422, "resultado debe ser falso_positivo, confirmado o mitigado")) }
    if c.nota.chars().count() > 500 { return Err(err(422, "la nota admite hasta 500 caracteres")) }
    blocking(move || {
        let inc = a.find_incident(&iid)?;
        let author = a.auth.as_ref().map(|x| x.user().to_string()).unwrap_or_else(|| "local".into());
        a.store.close_incident(&inc, &c.resultado, &c.nota, &memory::features(&inc), &author).map_err(|e| err(500, format!("{e:#}")))?;
        a.forget_index(); a.store.audit("incidente_cerrado", false, &format!("{iid} {} por {author}", c.resultado));
        ok(json!({"id": iid, "resultado": c.resultado, "indexado": true}))
    }).await
}
async fn reopen_incident(State(a): S, Path(iid): Path<String>) -> Res {
    if !Regex::new(r"^[0-9a-f]{10}$").unwrap().is_match(&iid) { return Err(err(422, "id de incidente invalido")) }
    blocking(move || { if a.store.reopen_incident(&iid).ok().flatten().is_none() { return Err(err(404, "ese incidente no estaba cerrado")) } a.forget_index(); a.store.audit("incidente_reabierto", false, &iid); ok(json!({"id": iid})) }).await
}
#[derive(Deserialize)] struct Excl { #[serde(default = "yes")] excluir: bool }
/// Keeps a closed case but stops it from being used as a precedent (or puts it back). Nobody should have to delete a case to stop a wrong close from teaching the memory.
async fn exclude_case(State(a): S, Path(iid): Path<String>, Json(e): Json<Excl>) -> Res {
    if !Regex::new(r"^[0-9a-f]{10}$").unwrap().is_match(&iid) { return Err(err(422, "id de caso invalido")) }
    blocking(move || {
        match a.store.set_case_excluded(&iid, e.excluir) { Ok(Some(())) => {} Ok(None) => return Err(err(404, "caso no encontrado")), Err(x) => return Err(err(500, format!("{x:#}"))) }
        a.forget_index();
        let who = a.auth.as_ref().map(|x| x.user().to_string()).unwrap_or_else(|| "local".into());
        a.store.audit(if e.excluir { "caso_excluido" } else { "caso_incluido" }, false, &format!("{iid} por {who}"));
        ok(json!({"id": iid, "excluido": e.excluir}))
    }).await
}
async fn warnings(State(a): S, Query(q): Query<Lim>) -> Json<Value> {
    blocking(move || {
        let (open, _) = a.open_incidents(); let index = a.case_index();
        let out: Vec<Value> = open.iter().take(if q.limite == 50 { 40 } else { q.limite.clamp(1, 100) }).filter_map(|i| index.warning(i).map(|c| json!({"incidente_id": i["id"], "incidente": i["titulo"], "riesgo": i["riesgo"], "caso": c}))).collect();
        Json(json!({"avisos": out, "via": "local"}))
    }).await
}
async fn get_case(State(a): S, Path(iid): Path<String>) -> Res {
    if !Regex::new(r"^[0-9a-f]{10}$").unwrap().is_match(&iid) { return Err(err(422, "id de caso invalido")) }
    blocking(move || a.store.case(&iid).ok().flatten().map(Json).ok_or_else(|| err(404, "caso no encontrado"))).await
}
#[derive(Deserialize)] struct KQ { #[serde(default = "three")] k: usize }
fn three() -> usize { 3 }
async fn similar_cases(State(a): S, Path(iid): Path<String>, Query(q): Query<KQ>) -> Res {
    blocking(move || {
        let inc = a.find_incident(&iid)?;
        let k = q.k.clamp(1, 5);
        let mut r = a.case_index().similar(&inc, k + 1, memory::THRESHOLD);      // one extra: the incident itself may be a closed case
        if let Some(list) = r["casos"].as_array().cloned() { let kept: Vec<Value> = list.into_iter().filter(|c| c["id"] != iid.as_str()).take(k).collect(); if kept.is_empty() && !r["abstiene"].as_bool().unwrap_or(true) { r = json!({"casos": [], "abstiene": true, "motivo": "Ningún otro incidente cerrado se parece lo bastante."}); } else { r["casos"] = json!(kept); } }
        r["via"] = json!("local"); r["aviso"] = json!("Sugerencia basada en casos cerrados; no es una predicción.");
        ok(r)
    }).await
}
#[derive(Deserialize)] struct AlQ { #[serde(default)] estado: Option<String>, #[serde(default = "fifty")] limite: usize }
async fn alerts(State(a): S, Query(q): Query<AlQ>) -> Res {
    if let Some(e) = &q.estado { if !["nueva", "en_analisis", "analizada", "descartada"].contains(&e.as_str()) { return Err(err(422, "estado invalido")) } }
    blocking(move || ok(json!({"alertas": a.store.list_alerts(q.estado.as_deref(), q.limite).unwrap_or_default()}))).await
}

async fn webhook(State(a): S, ConnectInfo(peer): ConnectInfo<std::net::SocketAddr>, headers: HeaderMap, body: axum::body::Bytes) -> Res {
    let secret = match config::read_secret(&a.cfg.server.webhook_secret_file) { Ok(Some(s)) if !s.is_empty() => s, _ => return Err(err(503, "webhook deshabilitado: falta el secreto compartido")) };
    if body.len() > 256 * 1024 { return Err(err(413, "alerta demasiado grande")) }
    // The signature is checked BEFORE anything is counted. Invalid ones are limited per peer on their own counter, so someone guessing signatures can neither use up the quota
    // that real senders need nor block them (a valid signature is never refused because of invalid ones; checking an HMAC costs microseconds).
    let bad = format!("webhook-firma-invalida:{}", peer.ip());
    let sig = headers.get("x-curru-signature").or_else(|| headers.get("x-aegis-firma")).and_then(|v| v.to_str().ok()).unwrap_or("");
    let valid = sig.strip_prefix("sha256=").and_then(|hex| decode_hex(hex.trim())).is_some_and(|given| {
        let mut m = Hmac::<Sha256>::new_from_slice(secret.as_bytes()).unwrap(); m.update(&body);
        m.verify_slice(&given).is_ok() // constant time
    });
    if !valid {
        let over = !a.allow(&bad, 30);
        a.store.audit("wazuh_webhook", true, if over { "firma invalida (origen sobre el limite)" } else { "firma invalida" });
        return Err(if over { err(429, "demasiadas peticiones") } else { err(401, "firma invalida") });
    }
    if !a.allow("webhook", 600) { return Err(err(429, "demasiadas peticiones")) }
    let raw: Value = serde_json::from_slice(&body).map_err(|_| err(422, "el cuerpo no es JSON"))?;
    if !raw.is_object() { return Err(err(422, "se esperaba un objeto JSON")) }
    blocking(move || {
        let min = a.cfg.wazuh.as_ref().map(|w| w.min_level).unwrap_or(0);
        match wazuh::to_doc(&raw, "", min, "webhook") {
            Ok(d) => { let saved = a.store.insert_alert(&d).unwrap_or(false); ok(json!({"aceptada": true, "guardadas": saved as u8, "tecnica": d["technique_id"]})) }
            Err(why) => { a.store.audit("wazuh_webhook", false, &format!("descartada: {}", why.label())); ok(json!({"aceptada": false, "guardadas": 0, "tecnica": null, "motivo": why.label()})) }
        }
    }).await
}
fn decode_hex(h: &str) -> Option<Vec<u8>> { if !h.len().is_multiple_of(2) || !h.is_ascii() { return None } (0..h.len()).step_by(2).map(|i| u8::from_str_radix(&h[i..i + 2], 16).ok()).collect() }

/// Basic authentication in front of everything except the signed webhook (which proves itself with its HMAC).
async fn guard(State(a): S, ConnectInfo(peer): ConnectInfo<std::net::SocketAddr>, req: Request, next: Next) -> Response {
    let Some(_) = &a.auth else { return next.run(req).await };
    if req.uri().path() == "/wazuh/webhook" { return next.run(req).await }
    let header = req.headers().get("authorization").and_then(|v| v.to_str().ok()).map(String::from);
    let a2 = a.clone();
    let verdict = tokio::task::spawn_blocking(move || a2.auth.as_ref().map(|x| x.check(header.as_deref(), peer.ip())).unwrap_or(Verdict::Allowed)).await.unwrap_or(Verdict::Denied);
    match verdict {
        Verdict::Allowed => next.run(req).await,
        Verdict::Locked => { a.store.audit("auth", true, "bloqueado por demasiados intentos"); (StatusCode::TOO_MANY_REQUESTS, Json(json!({"detail": "demasiados intentos fallidos; espera un minuto"}))).into_response() }
        Verdict::Denied => { a.store.audit("auth", true, "credenciales invalidas"); let mut r = (StatusCode::UNAUTHORIZED, Json(json!({"detail": "se requieren credenciales"}))).into_response(); r.headers_mut().insert("www-authenticate", HeaderValue::from_static("Basic realm=\"Curru\", charset=\"UTF-8\"")); r }
    }
}

async fn secure(req: Request, next: Next) -> Response {
    let mut r = next.run(req).await;
    let h = r.headers_mut();
    for (k, v) in [("content-security-policy", "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"), ("x-content-type-options", "nosniff"), ("referrer-policy", "no-referrer"), ("x-frame-options", "DENY")] { h.insert(k, HeaderValue::from_static(v)); }
    h.entry("cache-control").or_insert(HeaderValue::from_static("no-cache"));
    r
}

pub fn build(cfg: Config) -> Result<Arc<App>> {
    std::fs::create_dir_all(std::path::Path::new(&cfg.server.store).parent().unwrap_or(std::path::Path::new(".")))?;
    if let Some(want) = &cfg.server.stix_sha256 {
        use sha2::{Digest, Sha256};
        let got: String = Sha256::digest(std::fs::read(&cfg.server.stix).with_context(|| format!("cannot read the ATT&CK bundle at {}", cfg.server.stix))?).iter().map(|b| format!("{b:02x}")).collect();
        if !got.eq_ignore_ascii_case(want.trim()) { anyhow::bail!("the ATT&CK bundle at {} does not match [server].stix_sha256 (got {got}): refusing to load a file that is not the one you pinned", cfg.server.stix); }
    }
    let cat = Catalog::load(&cfg.server.stix)?;
    let store = Store::open(&cfg.server.store).with_context(|| format!("cannot open the store at {}", cfg.server.store))?;
    let auth = match &cfg.server.auth_file { Some(p) => Some(Auth::from_line(&std::fs::read_to_string(p).with_context(|| format!("cannot read the auth file {p}"))?)?), None => None };
    let neo4j = match &cfg.neo4j { Some(c) => Some(Neo4j::new(c)?), None => None };
    let corr = curru_core::Config { shared_ips: cfg.server.shared_ips.iter().cloned().collect(), link_private_ips: cfg.server.link_private_ips, max_span_secs: cfg.server.max_incident_hours as i64 * 3600, ..curru_core::Config::default() };
    Ok(Arc::new(App { auth, neo4j, embedder: Embedder::new(&cfg.embedding)?, qdrant: Qdrant::new(&cfg.qdrant)?, corr, cfg, cat, store, inc_cache: Mutex::new(None), poll_status: Mutex::new(Value::Null),
        case_index: Mutex::new(None), rate: Mutex::new(HashMap::new()), cache: Mutex::new(HashMap::new()), descriptions: Mutex::new(HashMap::new()), warmed: Mutex::new(None) }))
}

/// Imports findings that are already in the stored-document format (one JSON array).
pub fn import(app: &App, docs: &[Value]) -> usize { docs.iter().filter(|d| app.store.insert_alert(d).unwrap_or(false)).count() }

/// Reads the Wazuh indexer once and stores new findings.
pub fn poll_once(app: &App) -> Result<usize> {
    let w = app.cfg.wazuh.as_ref().context("Wazuh is not configured")?;
    // incremental: only what is newer than the last read (less a small overlap); the first read, or a changed index, reads everything
    let key = format!("wazuh_desde:{}|{}", w.url, w.index);
    let b = wazuh::fetch_docs(w, app.store.meta_get(&key).as_deref())?;
    let n = import(app, &b.docs);
    if let Some(t) = &b.newest { app.store.meta_set(&key, t); }
    let skipped: Vec<String> = b.skipped.iter().map(|(why, n)| format!("{n} {}", why.label())).collect();
    if !skipped.is_empty() { eprintln!("[curru] hallazgos descartados: {}", skipped.join(", ")); app.store.audit("wazuh_descartados", false, &skipped.join(", ")); }
    *app.poll_status.lock().unwrap() = json!({"ultimo": chrono::Utc::now().to_rfc3339(), "leidos": b.docs.len(), "nuevos": n, "descartados": skipped, "desde": app.store.meta_get(&key)});
    Ok(n)
}

pub async fn serve(app: Arc<App>) -> Result<()> {
    let addr: std::net::SocketAddr = app.cfg.server.bind.parse().with_context(|| format!("[server].bind '{}' is not an address like 127.0.0.1:8000", app.cfg.server.bind))?;
    if !addr.ip().is_loopback() && app.auth.is_none() && std::env::var("CURRU_ALLOW_INSECURE").as_deref() != Ok("1") {
        anyhow::bail!("refusing to listen on {} without authentication: anyone who can reach it could read and close incidents. Run `curru passwd`, or bind to 127.0.0.1 (set CURRU_ALLOW_INSECURE=1 only if something in front of it already authenticates)", addr);
    }
    { let a = app.clone(); std::thread::spawn(move || loop {
        let n = a.store.purge_turns(a.cfg.server.retention_days); if n > 0 { eprintln!("[curru] {n} conversaciones antiguas eliminadas"); }
        let n = a.store.purge_audit(a.cfg.server.audit_retention_days); if n > 0 { eprintln!("[curru] {n} registros de auditoría antiguos eliminados"); }
        let n = a.store.purge_alerts(a.cfg.server.finding_retention_days); if n > 0 { eprintln!("[curru] {n} hallazgos antiguos eliminados"); }
        std::thread::sleep(Duration::from_secs(3600));
    }); }
    if app.cfg.wazuh.is_some() && app.cfg.server.poll_secs > 0 {
        let a = app.clone();
        std::thread::spawn(move || loop {
            match poll_once(&a) { Ok(n) if n > 0 => eprintln!("[curru] {n} nuevos hallazgos de Wazuh"), Err(e) => eprintln!("[curru] no pude leer Wazuh: {e:#}"), _ => {} }
            std::thread::sleep(Duration::from_secs(a.cfg.server.poll_secs));
        });
    }
    let web = app.cfg.server.web.clone();
    let router = Router::new()
        .route("/salud", get(health)).route("/autocompletar", get(autocomplete)).route("/calentar", post(warm))
        .route("/buscar", post(search_endpoint)).route("/chat", post(chat)).route("/conversar", post(conversar))
        .route("/consulta-asistida/formulario", get(form_endpoint)).route("/consulta-asistida", post(assisted_endpoint))
        .route("/contexto/{tid}", get(context)).route("/incidentes", get(list_incidents)).route("/incidentes/{iid}/analisis", get(analysis_endpoint))
        .route("/incidentes/{iid}/cerrar", post(close_incident)).route("/incidentes/{iid}/reabrir", post(reopen_incident)).route("/incidentes/{iid}/parecidos", get(similar_cases))
        .route("/avisos/parecidos", get(warnings)).route("/casos/{iid}", get(get_case)).route("/casos/{iid}/excluir", post(exclude_case)).route("/alertas", get(alerts)).route("/wazuh/webhook", post(webhook))
        .fallback_service(tower_http::services::ServeDir::new(web).append_index_html_on_directories(true))
        .layer(middleware::from_fn_with_state(app.clone(), guard)).layer(middleware::from_fn(secure)).layer(DefaultBodyLimit::max(1024 * 1024)).with_state(app.clone());
    let listener = tokio::net::TcpListener::bind(&app.cfg.server.bind).await.with_context(|| format!("cannot listen on {}", app.cfg.server.bind))?;
    eprintln!("[curru] escuchando en http://{}", app.cfg.server.bind);
    axum::serve(listener, router.into_make_service_with_connect_info::<std::net::SocketAddr>()).with_graceful_shutdown(async { let _ = tokio::signal::ctrl_c().await; }).await?;
    Ok(())
}
