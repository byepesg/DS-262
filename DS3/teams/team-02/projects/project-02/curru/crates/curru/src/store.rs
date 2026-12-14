//! Embedded storage (SQLite, one file, no server): findings, closed cases (the memory of past incidents), the audit log and conversation turns.
use anyhow::Result;
use rusqlite::{params, Connection};
use serde_json::{json, Value};
use std::sync::{atomic::{AtomicU64, Ordering}, Mutex};

pub struct Store { db: Mutex<Connection>, version: AtomicU64 }

fn now() -> String { curru_core::to_iso_utc(&chrono::Utc::now().to_rfc3339()) }

impl Store {
    pub fn open(path: &str) -> Result<Self> {
        let c = Connection::open(path)?;
        c.execute_batch("PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;
            CREATE TABLE IF NOT EXISTS alerts (id TEXT PRIMARY KEY, ts TEXT NOT NULL, score REAL, state TEXT, doc TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS alerts_ts ON alerts(ts);
            CREATE TABLE IF NOT EXISTS cases (incident_id TEXT PRIMARY KEY, closed TEXT NOT NULL, result TEXT NOT NULL, doc TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audit (ts TEXT NOT NULL, action TEXT NOT NULL, blocked INTEGER NOT NULL, detail TEXT);
            CREATE TABLE IF NOT EXISTS search_cache (key TEXT PRIMARY KEY, ts INTEGER NOT NULL, val TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS turns (session TEXT NOT NULL, ts TEXT NOT NULL, role TEXT NOT NULL, content TEXT NOT NULL, sources TEXT);
            CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, val TEXT NOT NULL);")?;
        Ok(Self { db: Mutex::new(c), version: AtomicU64::new(1) })
    }

    /// Changes whenever the findings change: lets callers keep what they computed from them (the incidents) until then.
    pub fn version(&self) -> u64 { self.version.load(Ordering::Relaxed) }

    pub fn meta_get(&self, key: &str) -> Option<String> { self.db.lock().unwrap().query_row("SELECT val FROM meta WHERE key=?1", [key], |r| r.get(0)).ok() }
    pub fn meta_set(&self, key: &str, val: &str) { let _ = self.db.lock().unwrap().execute("INSERT INTO meta (key, val) VALUES (?1, ?2) ON CONFLICT(key) DO UPDATE SET val=?2", params![key, val]); }

    /// Inserts a finding. `false` if it already existed (findings are never processed twice); an existing one gets its event context filled in if it had none.
    pub fn insert_alert(&self, doc: &Value) -> Result<bool> {
        let db = self.db.lock().unwrap();
        let id = doc["wazuh_finding_id"].as_str().unwrap_or("");
        let n = db.execute("INSERT OR IGNORE INTO alerts (id, ts, score, state, doc) VALUES (?1, ?2, ?3, 'nueva', ?4)", params![id, doc["fecha"].as_str().unwrap_or(""), doc["puntaje"].as_f64().unwrap_or(0.0), doc.to_string()])?;
        if n == 0 && doc["contexto"].as_object().is_some_and(|c| !c.is_empty()) {
            let old: String = db.query_row("SELECT doc FROM alerts WHERE id=?1", [id], |r| r.get(0))?;
            let mut o: Value = serde_json::from_str(&old)?;
            if o["contexto"].as_object().is_none_or(|c| c.is_empty()) { o["contexto"] = doc["contexto"].clone(); db.execute("UPDATE alerts SET doc=?2 WHERE id=?1", params![id, o.to_string()])?; }
        }
        if n > 0 { self.version.fetch_add(1, Ordering::Relaxed); }
        Ok(n > 0)
    }

    /// The most recent findings (newest first), as stored documents.
    pub fn alerts(&self, limit: usize) -> Result<Vec<Value>> {
        let db = self.db.lock().unwrap();
        let mut st = db.prepare("SELECT doc FROM alerts ORDER BY ts DESC LIMIT ?1")?;
        let rows = st.query_map([limit as i64], |r| r.get::<_, String>(0))?;
        Ok(rows.filter_map(|r| r.ok()).filter_map(|s| serde_json::from_str(&s).ok()).collect())
    }
    pub fn list_alerts(&self, state: Option<&str>, limit: usize) -> Result<Vec<Value>> {
        let db = self.db.lock().unwrap();
        let (sql, p): (&str, Vec<String>) = match state { Some(s) => ("SELECT doc FROM alerts WHERE state=?1 ORDER BY score DESC, ts DESC LIMIT ?2", vec![s.into()]), None => ("SELECT doc FROM alerts ORDER BY score DESC, ts DESC LIMIT ?1", vec![]) };
        let mut st = db.prepare(sql)?;
        let lim = limit.clamp(1, 200) as i64;
        let map = |r: &rusqlite::Row| r.get::<_, String>(0);
        let rows: Vec<String> = if p.is_empty() { st.query_map([lim], map)?.filter_map(|r| r.ok()).collect() } else { st.query_map(params![p[0], lim], map)?.filter_map(|r| r.ok()).collect() };
        Ok(rows.iter().filter_map(|s| serde_json::from_str(s).ok()).collect())
    }
    pub fn count_alerts(&self) -> i64 { self.db.lock().unwrap().query_row("SELECT COUNT(*) FROM alerts", [], |r| r.get(0)).unwrap_or(0) }

    /// Closes an incident with its outcome: a compact snapshot (incidents are recomputed; a closed case must not change) that later feeds similar-case search.
    pub fn close_incident(&self, inc: &Value, result: &str, note: &str, features: &[String], author: &str) -> Result<()> {
        let keep = ["fecha", "titulo", "tecnica", "tactica", "accion", "usuario", "ip", "puntaje"];
        let doc = json!({"incidente_id": inc["id"], "resultado": result, "nota": note.chars().take(500).collect::<String>(), "cerrado": now(), "cerrado_por": author.chars().take(80).collect::<String>(), "excluido": false, "titulo": inc["titulo"].as_str().unwrap_or("").chars().take(200).collect::<String>(),
            "riesgo": inc["riesgo"], "nivel": inc["nivel"], "rasgos": features, "hallazgos_ids": inc["hallazgos"].as_array().map(|h| h.iter().take(5000).map(|x| x["id"].clone()).collect::<Vec<_>>()).unwrap_or_default(),
            "demo": inc["demo"], "ips": inc["ips"], "usuarios": inc["usuarios"], "tacticas_en_orden": inc["tacticas_en_orden"], "porque": inc["porque"].as_str().unwrap_or("").chars().take(400).collect::<String>(),
            "hallazgos": inc["hallazgos"].as_array().map(|h| h.iter().take(80).map(|x| Value::Object(keep.iter().map(|k| (k.to_string(), x[k].clone())).collect())).collect::<Vec<_>>()).unwrap_or_default()});
        self.db.lock().unwrap().execute("INSERT INTO cases (incident_id, closed, result, doc) VALUES (?1, ?2, ?3, ?4) ON CONFLICT(incident_id) DO UPDATE SET closed=?2, result=?3, doc=?4", params![inc["id"].as_str().unwrap_or(""), doc["cerrado"].as_str().unwrap_or(""), result, doc.to_string()])?;
        Ok(())
    }
    pub fn reopen_incident(&self, id: &str) -> Result<Option<Value>> {
        let db = self.db.lock().unwrap();
        let doc: Option<String> = db.query_row("SELECT doc FROM cases WHERE incident_id=?1", [id], |r| r.get(0)).ok();
        if doc.is_some() { db.execute("DELETE FROM cases WHERE incident_id=?1", [id])?; }
        Ok(doc.and_then(|d| serde_json::from_str(&d).ok()))
    }
    pub fn cases(&self, limit: usize) -> Result<Vec<Value>> {
        let db = self.db.lock().unwrap();
        let mut st = db.prepare("SELECT doc FROM cases ORDER BY closed DESC LIMIT ?1")?;
        let rows = st.query_map([limit as i64], |r| r.get::<_, String>(0))?;
        Ok(rows.filter_map(|r| r.ok()).filter_map(|s| serde_json::from_str(&s).ok()).collect())
    }
    /// Keeps a case but stops it from being used as a precedent (a wrong close, a test, something that should not teach the memory). `None` when there is no such case.
    pub fn set_case_excluded(&self, id: &str, excluded: bool) -> Result<Option<()>> {
        let db = self.db.lock().unwrap();
        let Some(doc) = db.query_row("SELECT doc FROM cases WHERE incident_id=?1", [id], |r| r.get::<_, String>(0)).ok() else { return Ok(None) };
        let mut v: Value = serde_json::from_str(&doc)?;
        v["excluido"] = json!(excluded);
        db.execute("UPDATE cases SET doc=?2 WHERE incident_id=?1", params![id, v.to_string()])?;
        Ok(Some(()))
    }
    pub fn case(&self, id: &str) -> Result<Option<Value>> {
        let doc: Option<String> = self.db.lock().unwrap().query_row("SELECT doc FROM cases WHERE incident_id=?1", [id], |r| r.get(0)).ok();
        Ok(doc.and_then(|d| serde_json::from_str::<Value>(&d).ok()).map(|mut v| { v.as_object_mut().map(|o| o.remove("rasgos")); v }))
    }

    /// Persistent second level of the search cache. The key is a hash (the analyst's text is not used as a key) and the stored value carries no query text.
    pub fn cache_get(&self, key: &str, max_age_secs: i64) -> Option<Value> {
        let now = chrono::Utc::now().timestamp();
        let val: String = self.db.lock().unwrap().query_row("SELECT val FROM search_cache WHERE key=?1 AND ts>?2", params![key, now - max_age_secs], |r| r.get(0)).ok()?;
        serde_json::from_str(&val).ok()
    }
    pub fn cache_put(&self, key: &str, val: &Value) {
        let db = self.db.lock().unwrap();
        let now = chrono::Utc::now().timestamp();
        let _ = db.execute("INSERT INTO search_cache (key, ts, val) VALUES (?1, ?2, ?3) ON CONFLICT(key) DO UPDATE SET ts=?2, val=?3", params![key, now, val.to_string()]);
        if now % 50 == 0 { let _ = db.execute("DELETE FROM search_cache WHERE ts < ?1", [now - 7 * 86400]); } // housekeeping: nothing older than a week stays
    }

    /// Deletes conversation turns older than `days` (the questions are personal data of the analyst). Returns how many were removed.
    pub fn purge_turns(&self, days: u32) -> usize {
        if days == 0 { return 0 }
        let cutoff = curru_core::to_iso_utc(&(chrono::Utc::now() - chrono::Duration::days(days as i64)).to_rfc3339());
        self.db.lock().unwrap().execute("DELETE FROM turns WHERE ts < ?1", [cutoff]).unwrap_or(0)
    }

    /// Deletes findings older than `days` (by the time they happened). Closed cases keep their own snapshot. Returns how many were removed.
    pub fn purge_alerts(&self, days: u32) -> usize {
        if days == 0 { return 0 }
        let cutoff = curru_core::to_iso_utc(&(chrono::Utc::now() - chrono::Duration::days(days as i64)).to_rfc3339());
        let n = self.db.lock().unwrap().execute("DELETE FROM alerts WHERE ts < ?1", [cutoff]).unwrap_or(0);
        if n > 0 { self.version.fetch_add(1, Ordering::Relaxed); }
        n
    }
    /// Deletes audit entries older than `days`.
    pub fn purge_audit(&self, days: u32) -> usize {
        if days == 0 { return 0 }
        let cutoff = curru_core::to_iso_utc(&(chrono::Utc::now() - chrono::Duration::days(days as i64)).to_rfc3339());
        self.db.lock().unwrap().execute("DELETE FROM audit WHERE ts < ?1", [cutoff]).unwrap_or(0)
    }

    pub fn audit(&self, action: &str, blocked: bool, detail: &str) {
        let _ = self.db.lock().unwrap().execute("INSERT INTO audit (ts, action, blocked, detail) VALUES (?1, ?2, ?3, ?4)", params![now(), action, blocked as i64, detail.chars().take(300).collect::<String>()]);
    }

    /// Appends a (question, answer) turn to a conversation; returns its id (a new one when `session` is absent or unknown).
    pub fn record_turn(&self, session: Option<&str>, query: &str, answer: &str, sources: &[String]) -> String {
        let db = self.db.lock().unwrap();
        let known = session.filter(|s| db.query_row("SELECT 1 FROM turns WHERE session=?1 LIMIT 1", [s], |_| Ok(())).is_ok());
        let id = known.map(String::from).unwrap_or_else(|| { use sha2::{Digest, Sha256}; let h = Sha256::digest(format!("{}{}{}", now(), query, std::process::id())); h[..8].iter().map(|b| format!("{b:02x}")).collect() });
        let t = now();
        let _ = db.execute("INSERT INTO turns (session, ts, role, content, sources) VALUES (?1, ?2, 'usuario', ?3, NULL)", params![id, t, query]);
        let _ = db.execute("INSERT INTO turns (session, ts, role, content, sources) VALUES (?1, ?2, 'asistente', ?3, ?4)", params![id, t, answer, json!(sources).to_string()]);
        id
    }
}
