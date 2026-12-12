use crate::config::{read_secret, EmbeddingCfg};
use anyhow::{bail, Context, Result};
use reqwest::blocking::Client;
use serde_json::json;
use std::time::Duration;

pub struct Embedder {
    http: Client,
    url: String,
    model: String,
    key: Option<String>,
    instruction: String,
}

impl Embedder {
    pub fn new(c: &EmbeddingCfg) -> Result<Self> {
        let base = c.url.trim_end_matches('/');
        let url = if base.ends_with("/v1") { format!("{base}/embeddings") } else { format!("{base}/v1/embeddings") };
        Ok(Self { http: Client::builder().timeout(Duration::from_secs(120)).build()?, url, model: c.model.clone(), key: read_secret(&c.api_key_file)?, instruction: c.instruction.clone() })
    }

    /// Embeds one query with the instruction prefix the model was fine-tuned with, and returns a unit vector.
    pub fn embed(&self, text: &str) -> Result<Vec<f32>> {
        let body = json!({ "input": format!("{}{}", self.instruction, text), "model": self.model });
        let mut req = self.http.post(&self.url).json(&body);
        if let Some(k) = &self.key { req = req.bearer_auth(k); }
        let resp = req.send().with_context(|| format!("cannot reach the embedding server at {}", self.url))?;
        if !resp.status().is_success() { bail!("the embedding server answered HTTP {}", resp.status()); }
        let v: serde_json::Value = resp.json()?;
        let mut vec: Vec<f32> = v["data"][0]["embedding"].as_array().context("the embedding response has no vector")?.iter().filter_map(|x| x.as_f64().map(|f| f as f32)).collect();
        let norm = vec.iter().map(|x| x * x).sum::<f32>().sqrt();
        if vec.is_empty() || norm == 0.0 { bail!("empty embedding"); }
        vec.iter_mut().for_each(|x| *x /= norm);
        Ok(vec)
    }
}
