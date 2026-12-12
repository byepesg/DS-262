//! Optional Neo4j graph (HTTP transaction API, so no driver is needed). It returns EXACTLY the shape of `Catalog::expand`, so nothing downstream can tell the source apart.
//! When it is configured it is preferred; if it does not answer, the caller falls back to the local graph built from the STIX bundle.
use crate::config::{read_secret, Neo4jCfg};
use anyhow::{bail, Context, Result};
use reqwest::blocking::Client;
use serde_json::{json, Value};
use std::time::Duration;

pub struct Neo4j { http: Client, url: String, user: String, password: String }

// Queries of the reference implementation (ids are ATT&CK ids; Group/Software -[:USES]-> Technique; MITIGATED_BY costs 0.5, SUBTECHNIQUE_OF 0.2).
const Q_EXIST: &str = "MATCH (t:Technique) WHERE t.id IN $ids RETURN t.id AS id";
const Q_ACTORS: &str = "MATCH (a)-[:USES]->(t:Technique) WHERE t.id IN $ids AND (a:Group OR a:Software) RETURN a.id AS id, a.nombre AS nombre, [l IN labels(a) WHERE l IN ['Group','Software']][0] AS tipo, collect(DISTINCT t.id) AS tecnicas, count(DISTINCT t) AS n ORDER BY n DESC, id LIMIT 12";
const Q_MITIGATIONS: &str = "MATCH (:Technique {id: $id})-[:MITIGATED_BY]->(m:Mitigation) RETURN m.id AS id, m.nombre AS nombre ORDER BY id";
const Q_ROUTE: &str = "MATCH p = (:Technique {id: $id})-[:SUBTECHNIQUE_OF|MITIGATED_BY*1..4]-(m:Mitigation) WITH p, m, reduce(c = 0.0, r IN relationships(p) | c + CASE type(r) WHEN 'MITIGATED_BY' THEN 0.5 ELSE 0.2 END) AS costo RETURN m.id AS id, m.nombre AS nombre, costo, [n IN nodes(p) | n.id] AS camino ORDER BY costo, length(p) LIMIT 1";
const Q_REACH: &str = "MATCH (:Technique {id: $id})-[*1..2]-(n) RETURN count(DISTINCT n) AS n";

impl Neo4j {
    pub fn new(c: &Neo4jCfg) -> Result<Self> {
        let password = read_secret(&Some(c.password_file.clone()))?.unwrap_or_default();
        let base = c.url.trim_end_matches('/');
        Ok(Self { http: Client::builder().timeout(Duration::from_secs(5)).build()?, url: format!("{base}/db/{}/tx/commit", c.database), user: c.user.clone(), password })
    }

    fn run(&self, statements: &[(&str, Value)]) -> Result<Vec<Vec<Vec<Value>>>> {
        let body = json!({"statements": statements.iter().map(|(q, p)| json!({"statement": q, "parameters": p})).collect::<Vec<_>>()});
        let resp = self.http.post(&self.url).basic_auth(&self.user, Some(&self.password)).json(&body).send().context("cannot reach Neo4j")?;
        if !resp.status().is_success() { bail!("Neo4j answered HTTP {}", resp.status()) }
        let v: Value = resp.json()?;
        if let Some(e) = v["errors"].as_array().and_then(|a| a.first()) { bail!("Neo4j error: {}", e["code"].as_str().unwrap_or("")) }
        Ok(v["results"].as_array().context("unexpected Neo4j response")?.iter().map(|r| r["data"].as_array().map(|d| d.iter().map(|x| x["row"].as_array().cloned().unwrap_or_default()).collect()).unwrap_or_default()).collect())
    }

    pub fn ping(&self) -> Result<()> { self.run(&[("RETURN 1", json!({}))]).map(|_| ()) }

    pub fn expand(&self, ids: &[String]) -> Option<Value> {
        let want: Vec<&String> = ids.iter().take(5).collect();
        let exist: Vec<String> = self.run(&[(Q_EXIST, json!({"ids": want}))]).ok()?.remove(0).into_iter().filter_map(|r| r[0].as_str().map(String::from)).collect();
        let ids: Vec<&String> = want.into_iter().filter(|i| exist.contains(*i)).collect();
        let best = ids.first()?.to_string();
        let mut res = self.run(&[(Q_ACTORS, json!({"ids": ids})), (Q_MITIGATIONS, json!({"id": best})), (Q_REACH, json!({"id": best}))]).ok()?;
        let reach = res.pop()?.first()?[0].as_u64()? + 1; // +1: the technique itself, as the local BFS counts it
        let mut mitig: Vec<Value> = res.pop()?.into_iter().map(|r| json!({"id": r[0], "nombre": r[1]})).collect();
        let actors: Vec<Value> = res.pop()?.into_iter().map(|r| json!({"id": r[0], "nombre": r[1], "tipo": match r[2].as_str().unwrap_or("") { "Software" => "software", _ => "grupo" }, "tecnicas": r[3], "n": r[4]})).collect();
        let mut route = Value::Null;
        if mitig.is_empty() {
            if let Some(r) = self.run(&[(Q_ROUTE, json!({"id": best}))]).ok()?.remove(0).into_iter().next() {
                mitig = vec![json!({"id": r[0], "nombre": r[1]})];
                route = json!({"costo": (r[2].as_f64().unwrap_or(0.0) * 100.0).round() / 100.0, "camino": r[3]});
            }
        }
        Some(json!({"fuente": "neo4j", "tecnica_principal": best, "actores": actors, "mitigaciones": mitig, "ruta_a_mitigacion": route, "alcance_2_saltos": reach}))
    }
}
