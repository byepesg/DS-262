//! MITRE ATT&CK catalog loaded from the official STIX bundle: tactics, technique sheets, the local knowledge graph (groups, software, mitigations), group profiles for attribution
//! and the autocomplete index. Everything is derived from the bundle, so no graph database is needed (Neo4j can still be used by whoever already runs one).
use anyhow::{Context, Result};
use regex::Regex;
use serde_json::{json, Value};
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap, HashSet, VecDeque};

#[derive(Clone)]
pub struct Technique { pub id: String, pub name: String, pub description: String, pub tactics: Vec<String>, pub platforms: Vec<String>, pub is_sub: bool, pub subs: Vec<String> }

#[derive(Clone)]
struct Edge { to: String, cost: u32, label: &'static str } // cost in tenths: USES 10, MITIGATED_BY 5, SUBTECHNIQUE_OF 2

pub struct Catalog {
    pub tactics: Vec<(String, String)>,                 // (id, English name) in matrix order
    pub techniques: HashMap<String, Technique>,
    meta: HashMap<String, (String, &'static str)>,      // id -> (name, kind)
    adj: HashMap<String, Vec<Edge>>,
    profiles: Vec<(String, HashSet<String>)>,           // group -> parent techniques it uses, in STIX order
    df: HashMap<String, usize>,
    mitigation_degree: HashMap<String, usize>,
    trie: Vec<(String, String, String, String, &'static str)>, // (normalized key, original text, id, name, kind), sorted by key
}

pub const TACTIC_ES: [(&str, &str); 15] = [("Reconnaissance", "Reconocimiento"), ("Resource Development", "Desarrollo de recursos"), ("Initial Access", "Acceso inicial"), ("Execution", "Ejecución"), ("Persistence", "Persistencia"),
    ("Privilege Escalation", "Escalada de privilegios"), ("Stealth", "Sigilo"), ("Defense Impairment", "Deterioro de defensas"), ("Credential Access", "Acceso a credenciales"), ("Discovery", "Descubrimiento"),
    ("Lateral Movement", "Movimiento lateral"), ("Collection", "Recolección"), ("Command and Control", "Comando y control"), ("Exfiltration", "Exfiltración"), ("Impact", "Impacto")];

pub fn norm(t: &str) -> String {
    use unicode_normalization::{char::canonical_combining_class, UnicodeNormalization};
    t.to_lowercase().nfkd().filter(|c| canonical_combining_class(*c) == 0).collect()
}

fn ext(o: &Value) -> Option<String> {
    o["external_references"].as_array()?.iter().find(|r| r["source_name"] == "mitre-attack").and_then(|r| r["external_id"].as_str()).map(String::from)
}
fn alive(o: &Value) -> bool { !o["revoked"].as_bool().unwrap_or(false) && !o["x_mitre_deprecated"].as_bool().unwrap_or(false) }
fn clean(t: &str) -> String {
    let t = Regex::new(r"\(Citation:[^)]*\)").unwrap().replace_all(t, "");
    let t = Regex::new(r"\[([^\]]+)\]\((?:https?://|[^)]*)[^)]*\)").unwrap().replace_all(&t, "$1");
    let t = Regex::new(r"</?code>|<br\s*/?>").unwrap().replace_all(&t, "");
    Regex::new(r"[ \t]+").unwrap().replace_all(&t, " ").trim().to_string()
}

impl Catalog {
    pub fn load(path: &str) -> Result<Self> {
        let raw: Value = serde_json::from_str(&std::fs::read_to_string(path).with_context(|| format!("cannot read the ATT&CK bundle at {path} (download enterprise-attack.json from github.com/mitre-attack/attack-stix-data)"))?)?;
        let objs = raw["objects"].as_array().context("the STIX bundle has no objects")?;
        let by_id: HashMap<&str, &Value> = objs.iter().filter_map(|o| o["id"].as_str().map(|i| (i, o))).collect();
        let tactic_by_short: HashMap<&str, &Value> = objs.iter().filter(|o| o["type"] == "x-mitre-tactic").filter_map(|o| o["x_mitre_shortname"].as_str().map(|s| (s, o))).collect();
        let tactics = objs.iter().find(|o| o["type"] == "x-mitre-matrix").map(|m| m["tactic_refs"].as_array().cloned().unwrap_or_default().iter().filter_map(|r| by_id.get(r.as_str()?).and_then(|t| Some((ext(t)?, t["name"].as_str()?.to_string())))).collect::<Vec<_>>()).unwrap_or_default();

        let mut techniques: HashMap<String, Technique> = HashMap::new();
        for o in objs.iter().filter(|o| o["type"] == "attack-pattern" && alive(o)) {
            let Some(id) = ext(o) else { continue };
            let tac: Vec<String> = o["kill_chain_phases"].as_array().map(|a| a.iter().filter_map(|p| tactic_by_short.get(p["phase_name"].as_str()?).and_then(|t| t["name"].as_str()).map(String::from)).collect()).unwrap_or_default();
            techniques.insert(id.clone(), Technique { id, name: o["name"].as_str().unwrap_or("").into(), description: clean(o["description"].as_str().unwrap_or("")), tactics: tac,
                platforms: o["x_mitre_platforms"].as_array().map(|a| a.iter().filter_map(|x| x.as_str().map(String::from)).collect()).unwrap_or_default(), is_sub: o["x_mitre_is_subtechnique"].as_bool().unwrap_or(false), subs: vec![] });
        }
        for r in objs.iter().filter(|r| r["type"] == "relationship" && r["relationship_type"] == "subtechnique-of" && !r["revoked"].as_bool().unwrap_or(false)) {
            let (Some(s), Some(d)) = (by_id.get(r["source_ref"].as_str().unwrap_or("")), by_id.get(r["target_ref"].as_str().unwrap_or(""))) else { continue };
            if let (Some(si), Some(di)) = (ext(s), ext(d)) { if techniques.contains_key(&si) { if let Some(t) = techniques.get_mut(&di) { t.subs.push(si); } } }
        }

        let kind = |t: &str| match t { "attack-pattern" => Some("tecnica"), "intrusion-set" => Some("grupo"), "malware" | "tool" => Some("software"), "course-of-action" => Some("mitigacion"), _ => None };
        let mut meta: HashMap<String, (String, &'static str)> = HashMap::new();
        let mut trie: Vec<(String, String, String, String, &'static str)> = vec![];
        let mut group_order: Vec<String> = vec![];
        for o in objs {
            let Some(k) = o["type"].as_str().and_then(kind) else { continue };
            if !alive(o) { continue }
            let Some(id) = ext(o) else { continue };
            let name = o["name"].as_str().unwrap_or("").to_string();
            meta.insert(id.clone(), (name.clone(), k));
            if k == "grupo" { group_order.push(id.clone()); }
            for text in [name.clone(), id.clone()] { trie.push((norm(text.trim()), text, id.clone(), name.clone(), k)); }
        }
        trie.sort_by(|a, b| a.0.cmp(&b.0)); // stable: equal keys stay in insertion order
        // the original trie keeps ONE payload per word, and a later insert replaces an earlier one: keep the last of each run of equal keys
        let mut deduped: Vec<(String, String, String, String, &'static str)> = Vec::with_capacity(trie.len());
        for e in trie { match deduped.last_mut() { Some(last) if last.0 == e.0 => *last = e, _ => deduped.push(e) } }
        let trie = deduped;

        let mut adj: HashMap<String, Vec<Edge>> = HashMap::new();
        let mut add = |a: &str, b: &str, cost: u32, label: &'static str| {
            adj.entry(a.to_string()).or_default().push(Edge { to: b.to_string(), cost, label });
            adj.entry(b.to_string()).or_default().push(Edge { to: a.to_string(), cost, label });
        };
        for r in objs.iter().filter(|r| r["type"] == "relationship" && !r["revoked"].as_bool().unwrap_or(false)) {
            let (Some(s), Some(d)) = (by_id.get(r["source_ref"].as_str().unwrap_or("")), by_id.get(r["target_ref"].as_str().unwrap_or(""))) else { continue };
            if !alive(s) || !alive(d) { continue }
            let (Some(si), Some(di)) = (ext(s), ext(d)) else { continue };
            let (st, dt) = (s["type"].as_str().unwrap_or(""), d["type"].as_str().unwrap_or(""));
            match r["relationship_type"].as_str().unwrap_or("") {
                "uses" if matches!(st, "intrusion-set" | "malware" | "tool") && dt == "attack-pattern" => add(&si, &di, 10, "USES"),
                "mitigates" if st == "course-of-action" && dt == "attack-pattern" => add(&di, &si, 5, "MITIGATED_BY"),
                "subtechnique-of" => add(&si, &di, 2, "SUBTECHNIQUE_OF"),
                _ => {}
            }
        }
        let parent = |t: &str| t.split('.').next().unwrap_or(t).to_string();
        let mut profiles = vec![];
        let mut df: HashMap<String, usize> = HashMap::new();
        for g in &group_order {
            let Some(edges) = adj.get(g) else { continue };
            let p: HashSet<String> = edges.iter().filter(|e| e.label == "USES").map(|e| parent(&e.to)).collect();
            for t in &p { *df.entry(t.clone()).or_default() += 1; }
            profiles.push((g.clone(), p));
        }
        let mitigation_degree = meta.iter().filter(|(_, (_, k))| *k == "mitigacion").filter_map(|(id, _)| adj.get(id).map(|e| (id.clone(), e.iter().filter(|e| e.label == "MITIGATED_BY").count()))).collect();
        Ok(Catalog { tactics, techniques, meta, adj, profiles, df, mitigation_degree, trie })
    }

    pub fn technique_names(&self) -> HashMap<String, String> { self.meta.iter().filter(|(_, (_, k))| *k == "tecnica").map(|(i, (n, _))| (i.clone(), n.clone())).collect() }
    pub fn tactic_names(&self) -> HashMap<String, String> { self.tactics.iter().cloned().collect() }
    pub fn tactics_json(&self) -> Value { Value::Array(self.tactics.iter().map(|(i, n)| json!({"id": i, "nombre": n})).collect()) }

    /// Technique sheet: what answers "what is T1110?" with MITRE's own text.
    pub fn extract(&self, tid: &str) -> String {
        let Some(t) = self.techniques.get(tid) else { return String::new() };
        let d: Vec<char> = t.description.split('\n').next().unwrap_or("").chars().collect();
        if d.len() <= 700 { return d.into_iter().collect(); }
        let cut: String = d[..700].iter().collect();
        let i = [cut.rfind(". "), cut.rfind("; ")].into_iter().flatten().max().map(|b| cut[..b].chars().count() as i64).unwrap_or(-1);
        if i > 200 { cut.chars().take(i as usize + 1).collect() } else { format!("{}…", cut.trim_end()) }
    }

    /// Candidates' context: actors (groups and software) that use several of them, mitigations of the best, cheapest path to a mitigation, and 2-hop reach.
    pub fn expand(&self, ids: &[String]) -> Option<Value> {
        let ids: Vec<&String> = ids.iter().filter(|i| self.adj.contains_key(*i)).take(5).collect();
        let best = *ids.first()?;
        let mut uses: Vec<(String, Vec<String>)> = vec![];
        for i in &ids {
            for e in &self.adj[*i] {
                if e.label != "USES" { continue }
                match uses.iter_mut().find(|(a, _)| *a == e.to) { Some((_, v)) => v.push((*i).clone()), None => uses.push((e.to.clone(), vec![(*i).clone()])) }
            }
        }
        uses.sort_by(|a, b| b.1.len().cmp(&a.1.len()).then(a.0.cmp(&b.0)));
        let actors: Vec<Value> = uses.iter().take(12).map(|(a, ts)| json!({"id": a, "nombre": self.meta[a].0, "tipo": self.meta[a].1, "tecnicas": ts, "n": ts.len()})).collect();
        let mut mitig: Vec<Value> = self.adj[best].iter().filter(|e| e.label == "MITIGATED_BY").map(|e| json!({"id": e.to, "nombre": self.meta[&e.to].0})).collect();
        let mut route = Value::Null;
        if mitig.is_empty() {
            let (dist, prev) = self.dijkstra(best);
            let cand = dist.iter().filter(|(n, _)| self.meta.get(*n).map(|m| m.1) == Some("mitigacion")).map(|(n, d)| (*d, n.clone())).min();
            if let Some((d, n)) = cand {
                let mut path = vec![n.clone()];
                while let Some(p) = prev.get(path.last().unwrap()) { path.push(p.clone()); }
                path.reverse();
                route = json!({"costo": (d as f64) / 10.0, "camino": path});
                mitig = vec![json!({"id": n, "nombre": self.meta[&n].0})];
            }
        }
        let mut seen: HashSet<&str> = HashSet::from([best.as_str()]);
        let mut q: VecDeque<(&str, u8)> = VecDeque::from([(best.as_str(), 0)]);
        while let Some((n, depth)) = q.pop_front() {
            if depth == 2 { continue }
            for e in self.adj.get(n).into_iter().flatten() { if seen.insert(e.to.as_str()) { q.push_back((e.to.as_str(), depth + 1)); } }
        }
        Some(json!({"fuente": "local-STIX (curru)", "tecnica_principal": best, "actores": actors, "mitigaciones": mitig, "ruta_a_mitigacion": route, "alcance_2_saltos": seen.len()}))
    }

    fn dijkstra(&self, from: &str) -> (HashMap<String, u32>, HashMap<String, String>) {
        let (mut dist, mut prev): (HashMap<String, u32>, HashMap<String, String>) = (HashMap::new(), HashMap::new());
        let mut heap = BinaryHeap::new();
        dist.insert(from.to_string(), 0);
        heap.push(Reverse((0u32, from.to_string())));
        while let Some(Reverse((d, n))) = heap.pop() {
            if d > *dist.get(&n).unwrap_or(&u32::MAX) { continue }
            for e in self.adj.get(&n).into_iter().flatten() {
                let nd = d + e.cost;
                if nd < *dist.get(&e.to).unwrap_or(&u32::MAX) { dist.insert(e.to.clone(), nd); prev.insert(e.to.clone(), n.clone()); heap.push(Reverse((nd, e.to.clone()))); }
            }
        }
        (dist, prev)
    }

    /// Autocomplete by name or id, alphabetical, one entry per entity (the original trie's behavior).
    pub fn autocomplete(&self, prefix: &str, limit: usize) -> Vec<Value> {
        let p = norm(prefix.trim());
        let start = self.trie.partition_point(|e| e.0.as_str() < p.as_str());
        let (mut seen, mut out) = (HashSet::new(), vec![]);
        for e in self.trie[start..].iter().take_while(|e| e.0.starts_with(&p)).take(limit * 3) {
            if !seen.insert(e.2.clone()) { continue }
            out.push(json!({"texto": e.1, "id": e.2, "nombre": e.3, "tipo": e.4}));
            if out.len() >= limit { break }
        }
        out
    }

    // ---- attribution and relevance (see relevance.rs) ----
    pub fn is_generic(&self, mid: &str) -> bool { self.mitigation_degree.get(mid).copied().unwrap_or(0) >= 50 }
    pub fn degree(&self, mid: &str) -> usize { self.mitigation_degree.get(mid).copied().unwrap_or(0) }
    pub fn group_scores(&self, techniques: &HashSet<String>) -> Vec<(String, f64, usize)> {
        let parent = |t: &str| t.split('.').next().unwrap_or(t).to_string();
        let t: HashSet<String> = techniques.iter().map(|x| parent(x)).collect();
        let n = self.profiles.len() as f64;
        let idf = |x: &str| ((n + 1.0) / (self.df.get(x).copied().unwrap_or(0) as f64 + 0.5)).ln() + 1.0;
        let total: f64 = { let s: f64 = t.iter().map(|x| idf(x)).sum(); if s == 0.0 { 1.0 } else { s } };
        let mut out: Vec<(String, f64, usize)> = self.profiles.iter().filter_map(|(g, p)| { let inter: Vec<&String> = t.iter().filter(|x| p.contains(*x)).collect(); if inter.is_empty() { None } else { Some((g.clone(), inter.iter().map(|x| idf(x)).sum::<f64>() / total, inter.len())) } }).collect();
        out.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal).then(b.2.cmp(&a.2)));
        out
    }
    pub fn name_of(&self, id: &str) -> String { self.meta.get(id).map(|m| m.0.clone()).unwrap_or_default() }
}
