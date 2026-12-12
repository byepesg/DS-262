use crate::config::{read_secret, QdrantCfg};
use anyhow::{bail, Context, Result};
use reqwest::blocking::Client;
use serde::Serialize;
use serde_json::{json, Value};
use std::time::Duration;

pub struct Qdrant {
    http: Client,
    url: String,
    collection: String,
    key: Option<String>,
}

#[derive(Debug, Clone, Serialize)]
pub struct Hit {
    pub rank: usize,
    pub id: String,
    pub name: String,
    pub score: f64,
    pub subtechnique: bool,
    pub parent: Option<String>,
    pub tactics: Vec<String>,
    pub platforms: Vec<String>,
}

/// A payload list can arrive as a JSON array or as the string form of a Python list (`"['a', 'b']"`).
fn list(v: &Value) -> Vec<String> {
    match v {
        Value::Array(a) => a.iter().filter_map(|x| x.as_str().map(String::from)).collect(),
        Value::String(s) => s.trim_matches(|c| c == '[' || c == ']').split(',').map(|x| x.trim().trim_matches('\'').trim_matches('"').to_string()).filter(|x| !x.is_empty()).collect(),
        _ => vec![],
    }
}

impl Qdrant {
    pub fn new(c: &QdrantCfg) -> Result<Self> {
        Ok(Self { http: Client::builder().timeout(Duration::from_secs(10)).build()?, url: c.url.trim_end_matches('/').to_string(), collection: c.collection.clone(), key: read_secret(&c.api_key_file)? })
    }

    pub fn count(&self) -> Result<u64> {
        let mut r = self.http.get(format!("{}/collections/{}", self.url, self.collection));
        if let Some(k) = &self.key { r = r.header("api-key", k); }
        let v: Value = r.send().context("cannot reach Qdrant")?.error_for_status()?.json()?;
        Ok(v["result"]["points_count"].as_u64().unwrap_or(0))
    }

    pub fn search(&self, vector: &[f32], k: usize) -> Result<Vec<Hit>> {
        let mut r = self.http.post(format!("{}/collections/{}/points/query", self.url, self.collection)).json(&json!({ "query": vector, "limit": k, "with_payload": true }));
        if let Some(key) = &self.key { r = r.header("api-key", key); }
        let resp = r.send().context("cannot reach Qdrant")?;
        if !resp.status().is_success() { bail!("Qdrant answered HTTP {}", resp.status()); }
        let v: Value = resp.json()?;
        Ok(v["result"]["points"].as_array().context("unexpected Qdrant response")?.iter().enumerate().map(|(i, p)| {
            let pl = &p["payload"];
            Hit {
                rank: i + 1,
                id: pl["entity_id"].as_str().unwrap_or("").to_string(),
                name: pl["nombre"].as_str().unwrap_or("").to_string(),
                score: p["score"].as_f64().unwrap_or(0.0),
                subtechnique: matches!(&pl["es_subtecnica"], Value::Bool(true)) || pl["es_subtecnica"].as_str() == Some("True"),
                parent: pl["padre"].as_str().filter(|s| !s.is_empty()).map(String::from),
                tactics: list(&pl["tacticas_nombre"]),
                platforms: list(&pl["plataformas"]),
            }
        }).collect())
    }
}

/// Relative confidence: how close a candidate is to the best one. The raw score means nothing to an analyst.
pub fn confidence(score: f64, best: f64) -> &'static str {
    if score >= best * 0.93 { "alta" } else if score >= best * 0.8 { "media" } else { "baja" }
}

/// Creates the collection (cosine, the stored dimension) and loads the bundled technique vectors. Needs an ADMIN key: the key used for searching should be read-only.
pub fn init(c: &QdrantCfg, admin_key: Option<String>, assets: &std::path::Path, force: bool) -> Result<usize> {
    let meta: Value = serde_json::from_str(&std::fs::read_to_string(assets.join("attack-vectors.json")).context("assets/attack-vectors.json not found")?)?;
    let raw = std::fs::read(assets.join("attack-vectors.f32")).context("assets/attack-vectors.f32 not found")?;
    let (n, dim) = (meta["count"].as_u64().unwrap_or(0) as usize, meta["dim"].as_u64().unwrap_or(0) as usize);
    if raw.len() != n * dim * 4 { bail!("the vector file does not match its description ({} bytes, expected {})", raw.len(), n * dim * 4) }
    let http = Client::builder().timeout(Duration::from_secs(60)).build()?;
    let base = c.url.trim_end_matches('/');
    let req = |r: reqwest::blocking::RequestBuilder| if let Some(k) = &admin_key { r.header("api-key", k) } else { r };
    let exists = req(http.get(format!("{base}/collections/{}", c.collection))).send().context("cannot reach Qdrant")?.status().is_success();
    if exists && !force { bail!("the collection '{}' already exists (use --force to recreate it)", c.collection) }
    if exists { req(http.delete(format!("{base}/collections/{}", c.collection))).send()?.error_for_status()?; }
    req(http.put(format!("{base}/collections/{}", c.collection)).json(&json!({"vectors": {"size": dim, "distance": "Cosine"}}))).send()?.error_for_status().context("could not create the collection (is the key an admin key?)")?;
    let points = meta["points"].as_array().context("no points in the description")?;
    for (b, chunk) in points.chunks(64).enumerate() {
        let body: Vec<Value> = chunk.iter().enumerate().map(|(i, p)| {
            let idx = b * 64 + i;
            let v: Vec<f32> = raw[idx * dim * 4..(idx + 1) * dim * 4].as_chunks::<4>().0.iter().map(|x| f32::from_le_bytes([x[0], x[1], x[2], x[3]])).collect();
            json!({"id": p["id"], "vector": v, "payload": p["payload"]})
        }).collect();
        req(http.put(format!("{base}/collections/{}/points?wait=true", c.collection)).json(&json!({"points": body}))).send()?.error_for_status().context("could not load the points")?;
    }
    Ok(n)
}
