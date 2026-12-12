//! Reads findings from the Wazuh 5.x indexer (read-only user) and normalizes them. Field paths were verified against a real Wazuh 5.0.0-rc2 deployment.
use crate::config::{read_secret, WazuhCfg};
use anyhow::{bail, Context, Result};
use curru_core::Alert;
use regex::Regex;
use reqwest::blocking::Client;
use serde_json::{json, Value};
use std::time::Duration;

fn get<'a>(v: &'a Value, path: &str) -> Option<&'a Value> {
    if let Some(x) = v.get(path) { return Some(x); } // flat keys with dots (for example "@timestamp")
    let mut cur = v;
    for k in path.split('.') { cur = cur.get(k)?; }
    Some(cur)
}
fn first<'a>(v: &'a Value, paths: &[&str]) -> Option<&'a Value> {
    paths.iter().filter_map(|p| get(v, p)).find(|x| !x.is_null() && x.as_str() != Some("") && x.as_array().map(|a| !a.is_empty()) != Some(false))
}
fn text(v: Option<&Value>) -> String {
    match v { Some(Value::String(s)) => s.clone(), Some(Value::Array(a)) => a.first().and_then(|x| x.as_str()).unwrap_or("").to_string(), Some(x) if !x.is_null() => x.to_string(), _ => String::new() }
}
fn strings(v: Option<&Value>) -> Vec<String> {
    match v { Some(Value::Array(a)) => a.iter().filter_map(|x| x.as_str().map(|s| s.trim().to_string())).filter(|s| !s.is_empty()).collect(), Some(Value::String(s)) if !s.trim().is_empty() => vec![s.trim().to_string()], _ => vec![] }
}

/// Wazuh 5 severity labels on the 0-15 scale of the 4.x rules, so one urgency score works for both.
fn level(label: &str) -> u8 {
    match label.to_lowercase().as_str() { "informational" => 2, "low" => 4, "medium" => 7, "high" => 11, "critical" => 14, n => n.parse::<f64>().map(|x| x as u8).unwrap_or(0) }
}

/// Urgency 0-100 from the rule level (CVSS is not used yet).
pub fn score(level: u8) -> f64 { (level.min(15) as f64 / 15.0 * 1000.0).round() / 10.0 }

/// Why a finding was not kept. Counted and reported, never silent.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Skip { NoRule, BelowMinLevel, BadTimestamp }
impl Skip { pub fn label(self) -> &'static str { match self { Skip::NoRule => "sin regla ni descripción", Skip::BelowMinLevel => "bajo el nivel mínimo", Skip::BadTimestamp => "fecha ilegible" } } }

/// The 14 Enterprise tactics by name (Wazuh 4.x writes `rule.mitre.tactic` as names such as "Credential Access"), normalized to lowercase with single spaces.
const TACTIC_IDS: [(&str, &str); 14] = [("reconnaissance", "TA0043"), ("resource development", "TA0042"), ("initial access", "TA0001"), ("execution", "TA0002"), ("persistence", "TA0003"), ("privilege escalation", "TA0004"),
    ("defense evasion", "TA0005"), ("credential access", "TA0006"), ("discovery", "TA0007"), ("lateral movement", "TA0008"), ("collection", "TA0009"), ("command and control", "TA0011"), ("exfiltration", "TA0010"), ("impact", "TA0040")];

/// A tactic as an id: `TA0006` stays, `Credential Access` / `credential-access` becomes `TA0006`, anything else is dropped.
pub fn tactic_id(raw: &str) -> Option<String> {
    let t = raw.trim();
    if Regex::new(r"(?i)^TA\d{4}$").unwrap().is_match(t) { return Some(t.to_uppercase()); }
    let name = t.to_lowercase().replace(['-', '_'], " ").split_whitespace().collect::<Vec<_>>().join(" ");
    TACTIC_IDS.iter().find(|(n, _)| *n == name).map(|(_, id)| id.to_string())
}

/// A raw finding -> a normalized alert, or why it was dropped.
pub fn normalize(doc: &Value, id_fallback: &str, min_level: u8) -> Result<Alert, Skip> {
    let title = text(first(doc, &["wazuh.rule.title", "rule.description", "rule.name", "message"]));
    let rule_id = first(doc, &["wazuh.rule.id", "rule.id"]);
    if title.trim().is_empty() && rule_id.is_none() { return Err(Skip::NoRule); }
    let lvl = level(&text(first(doc, &["wazuh.rule.level", "rule.level", "event.severity"])));
    if lvl < min_level { return Err(Skip::BelowMinLevel); }
    // the first candidate that is a readable date: an unreadable one must not turn into "1970" and silently break every time-based decision
    let timestamp = ["event.start", "timestamp", "@timestamp"].iter().filter_map(|p| get(doc, p)).map(|v| text(Some(v))).find(|t| curru_core::parse_micros(t).is_some()).ok_or(Skip::BadTimestamp)?;
    let re_tech = Regex::new(r"^T\d{4}(\.\d{3})?$").unwrap();
    let technique = strings(first(doc, &["wazuh.rule.mitre.technique.id", "rule.mitre.id", "threat.technique.id"])).into_iter().map(|t| t.to_uppercase()).find(|t| re_tech.is_match(t));
    let mut tactics: Vec<String> = ["wazuh.rule.mitre.tactic.id", "wazuh.rule.mitre.tactic.name", "rule.mitre.tactic", "threat.tactic.id", "threat.tactic.name"].iter()
        .flat_map(|p| strings(get(doc, p))).filter_map(|t| tactic_id(&t)).collect();
    tactics.sort();
    tactics.dedup();
    let nonempty = |s: String| if s.is_empty() { None } else { Some(s) };
    let ip = nonempty(text(first(doc, &["source.ip", "data.srcip"])));
    let user = nonempty(text(first(doc, &["user.name", "data.srcuser", "data.dstuser"])));
    let action = nonempty(text(first(doc, &["event.action"])));
    let event = nonempty(text(first(doc, &["event.doc_id", "wazuh.event.id", "event.id"])));
    let rule = nonempty(text(rule_id));
    // same precedence as the reference: the finding's own `id` field, then the index document `_id`, then identifiers carried inside the finding.
    // With none of them, an id made from the content: stable (the same finding is not stored twice) and never empty (an empty id used to collide with every other empty one)
    let id = nonempty(text(get(doc, "id"))).or_else(|| nonempty(id_fallback.to_string())).or_else(|| event.clone()).unwrap_or_else(|| {
        use sha1::{Digest, Sha1};
        let basis = format!("{timestamp}|{}|{}|{}|{}|{title}", ip.as_deref().unwrap_or(""), user.as_deref().unwrap_or(""), action.as_deref().unwrap_or(""), rule.as_deref().unwrap_or(""));
        format!("gen-{}", Sha1::digest(basis.as_bytes()).iter().take(8).map(|b| format!("{b:02x}")).collect::<String>())
    });
    Ok(Alert { id, timestamp, ip, user, action, tactics, technique, score: score(lvl), agent: nonempty(text(first(doc, &["wazuh.agent.name", "agent.name", "host.name"]))), rule, event })
}

/// A raw finding -> the stored document (same keys as the reference), including the event context the finding already carries
/// (verified on Wazuh 5.0.0-rc2: the finding holds a full copy of its event's fields, so nothing has to be fetched later; only checked with the `system-auth` integration).
pub fn to_doc(raw: &Value, id_fallback: &str, min_level: u8, source: &str) -> Result<Value, Skip> {
    let a = normalize(raw, id_fallback, min_level)?;
    let lvl = level(&text(first(raw, &["wazuh.rule.level", "rule.level", "event.severity"])));
    let mut ctx = serde_json::Map::new();
    for (k, paths) in [("proceso", &["process.name"][..]), ("comando", &["process.command_line"]), ("directorio", &["process.working_directory"]), ("usuario_efectivo", &["user.effective.name"]), ("resultado", &["event.outcome"]),
                       ("agente_id", &["wazuh.agent.id"]), ("equipo", &["wazuh.agent.host.hostname", "host.hostname"]), ("so", &["wazuh.agent.host.os.name"])] {
        let v = text(first(raw, paths));
        if !v.is_empty() { ctx.insert(k.into(), json!(v.chars().take(400).collect::<String>())); }
    }
    let mut doc = json!({
        "wazuh_finding_id": a.id, "estado": "nueva", "fecha": curru_core::to_iso_utc(&a.timestamp), "puntaje": a.score, "nivel": lvl,
        "regla_id": first(raw, &["wazuh.rule.id", "rule.id"]).map(|v| text(Some(v))), "descripcion": text(first(raw, &["wazuh.rule.title", "rule.description", "rule.name", "message"])).chars().take(500).collect::<String>(),
        "agente": a.agent.clone().unwrap_or_default(), "fuente": source, "tacticas": a.tactics, "ip": a.ip.clone().unwrap_or_default(), "usuario": a.user.clone().unwrap_or_default(), "accion": a.action.clone().unwrap_or_default(),
        "integracion": text(first(raw, &["wazuh.integration.name"])), "contexto": ctx, "evento_id": a.event.clone().unwrap_or_default(),
    });
    if let Some(t) = &a.technique { doc["technique_id"] = json!(t); doc["tecnica_origen"] = json!("wazuh"); }
    Ok(doc)
}

/// One read of the indexer: the stored-format findings, how many were dropped and why, and the newest `@timestamp` seen (the next read starts just before it).
#[derive(Default)]
pub struct Batch { pub docs: Vec<Value>, pub skipped: std::collections::HashMap<Skip, usize>, pub newest: Option<String> }

/// Re-read this much before the last point: the indexer can publish a finding a little after a newer one.
const OVERLAP_MINUTES: i64 = 10;

pub fn fetch_docs(c: &WazuhCfg, since: Option<&str>) -> Result<Batch> { fetch_raw(c, since) }

fn fetch_raw(c: &WazuhCfg, since: Option<&str>) -> Result<Batch> {
    let mut b = Client::builder().timeout(Duration::from_secs(30));
    if let Some(ca) = &c.ca_file {
        b = b.add_root_certificate(reqwest::Certificate::from_pem(&std::fs::read(ca).with_context(|| format!("cannot read the CA file {ca}"))?)?);
    }
    if let Some(r) = &c.resolve {
        let (host, addr) = r.split_once('=').context("`resolve` must look like host=ip:port")?;
        b = b.resolve(host, addr.parse().context("`resolve` has an invalid address")?);
    }
    let http = b.build()?;
    let password = read_secret(&Some(c.password_file.clone()))?.unwrap_or_default();
    // only what is newer than the last read (less the overlap); inserting is idempotent, so re-reading a few findings is harmless
    let from = since.and_then(curru_core::parse_micros).map(|us| curru_core::to_iso_utc(&chrono::DateTime::from_timestamp_micros(us - OVERLAP_MINUTES * 60 * 1_000_000).map(|d| d.to_rfc3339()).unwrap_or_default()));
    let query = match &from { Some(f) => json!({ "range": { "@timestamp": { "gte": f } } }), None => json!({ "match_all": {} }) };
    let mut out = Batch::default();
    let mut after: Option<Value> = None;
    loop {
        let mut body = json!({ "size": 200, "query": query, "sort": [{ "@timestamp": "asc" }, { "_doc": "asc" }] });
        if let Some(a) = &after { body["search_after"] = a.clone(); }
        let resp = http.post(format!("{}/{}/_search", c.url.trim_end_matches('/'), c.index)).basic_auth(&c.user, Some(&password)).json(&body).send().map_err(|e| anyhow::anyhow!("cannot reach the Wazuh indexer ({})", if e.is_connect() { "connection refused" } else if e.is_timeout() { "timeout" } else { "TLS or network error" }))?;
        match resp.status().as_u16() { 200 => {}, 401 | 403 => bail!("the indexer rejected the credentials (HTTP {})", resp.status()), s => bail!("the indexer answered HTTP {s}") }
        let v: Value = resp.json()?;
        let hits = v["hits"]["hits"].as_array().cloned().unwrap_or_default();
        if hits.is_empty() { break; }
        for h in &hits {
            if let Some(ts) = h["_source"]["@timestamp"].as_str() { if out.newest.as_deref().is_none_or(|n| curru_core::parse_micros(ts) > curru_core::parse_micros(n)) { out.newest = Some(ts.to_string()); } }
            match to_doc(&h["_source"], h["_id"].as_str().unwrap_or(""), c.min_level, "wazuh-indexer") { Ok(d) => out.docs.push(d), Err(why) => *out.skipped.entry(why).or_default() += 1 }
        }
        if hits.len() < 200 { break; }
        after = hits.last().and_then(|h| h.get("sort")).cloned();
    }
    Ok(out)
}

/// Findings as alerts for the correlation engine (the CLI path).
pub fn fetch(c: &WazuhCfg) -> Result<Vec<Alert>> {
    Ok(fetch_raw(c, None)?.docs.iter().map(|d| { let o = |k: &str| d[k].as_str().filter(|s| !s.is_empty()).map(String::from);
        Alert { id: d["wazuh_finding_id"].as_str().unwrap_or("").into(), timestamp: d["fecha"].as_str().unwrap_or("").into(), ip: o("ip"), user: o("usuario"), action: o("accion"),
                tactics: d["tacticas"].as_array().map(|a| a.iter().filter_map(|x| x.as_str().map(String::from)).collect()).unwrap_or_default(), technique: o("technique_id"), score: d["puntaje"].as_f64().unwrap_or(0.0), agent: o("agente"), rule: o("regla_id"), event: o("evento_id") } }).collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn finding() -> Value {
        json!({
            "@timestamp": "2026-11-27T23:12:29.112Z",
            "event": { "start": "2026-11-27T23:12:25.000Z", "action": "sudo", "doc_id": "EVENT-DOC", "outcome": "success" },
            "user": { "name": "ana", "effective": { "name": "root" } },
            "source": { "ip": "203.0.113.5" },
            "wazuh": { "agent": { "name": "host-1" }, "rule": { "level": "low", "title": "Sudo command executed - ana",
                "mitre": { "technique": { "id": ["T1548"] }, "tactic": { "id": ["TA0004"] } } } }
        })
    }

    #[test]
    fn normalizes_a_wazuh5_finding_like_the_reference() {
        let a = normalize(&finding(), "INDEX-DOC-ID", 0).unwrap();
        assert_eq!(a.id, "INDEX-DOC-ID");                       // the index _id wins over event.doc_id
        assert_eq!(a.timestamp, "2026-11-27T23:12:25.000Z");   // when it happened, not when it was processed
        assert_eq!((a.ip.as_deref(), a.user.as_deref(), a.action.as_deref(), a.agent.as_deref()), (Some("203.0.113.5"), Some("ana"), Some("sudo"), Some("host-1")));
        assert_eq!((a.technique.as_deref(), a.tactics.as_slice()), (Some("T1548"), ["TA0004".to_string()].as_slice()));
        assert_eq!(a.score, 26.7);                               // "low" = 4 of 15
    }

    #[test]
    fn drops_findings_without_a_rule_or_below_the_minimum_level() {
        assert_eq!(normalize(&json!({ "wazuh": { "agent": { "name": "x" } } }), "id", 0).unwrap_err(), Skip::NoRule);
        assert_eq!(normalize(&finding(), "id", 7).unwrap_err(), Skip::BelowMinLevel);
    }

    // CORR-003 / OPS-003 / WAZ-001
    #[test]
    fn an_unreadable_date_is_dropped_and_counted_not_turned_into_1970() {
        let mut f = finding();
        f["event"]["start"] = json!("anoche");
        f["@timestamp"] = json!("tampoco");
        assert_eq!(normalize(&f, "id", 0).unwrap_err(), Skip::BadTimestamp);
        f["@timestamp"] = json!("2026-11-27T23:12:29.112+0000"); // the next candidate that does parse is used
        assert_eq!(normalize(&f, "id", 0).unwrap().timestamp, "2026-11-27T23:12:29.112+0000");
    }
    #[test]
    fn a_finding_without_any_id_gets_a_stable_content_id() {
        let mut f = finding();
        f["event"].as_object_mut().unwrap().remove("doc_id");
        let (a, b) = (normalize(&f, "", 0).unwrap(), normalize(&f, "", 0).unwrap());
        assert!(a.id.starts_with("gen-") && a.id == b.id, "{}", a.id);
        f["user"]["name"] = json!("luis");
        assert_ne!(normalize(&f, "", 0).unwrap().id, a.id);
        assert_eq!(normalize(&finding(), "", 0).unwrap().id, "EVENT-DOC"); // an id carried by the finding still wins over the generated one
    }
    #[test]
    fn wazuh4_tactic_names_become_ids() {
        assert_eq!(tactic_id("Credential Access").as_deref(), Some("TA0006"));
        assert_eq!(tactic_id("lateral-movement").as_deref(), Some("TA0008"));
        assert_eq!(tactic_id("ta0004").as_deref(), Some("TA0004"));
        assert_eq!(tactic_id("Not A Tactic"), None);
        let f = json!({ "timestamp": "2026-11-27T23:12:25+0000", "rule": { "id": "5710", "level": 5, "description": "sshd: attempt", "mitre": { "id": ["T1110"], "tactic": ["Credential Access", "Initial Access"] } } });
        assert_eq!(normalize(&f, "x", 0).unwrap().tactics, vec!["TA0001", "TA0006"]);
    }
}
