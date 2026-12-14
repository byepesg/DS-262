//! Configuration lives in `~/.config/curru/config.toml` (or `$CURRU_CONFIG`); secrets live in separate files with mode 0600, never inside the config.
use anyhow::{Context, Result};
use serde::{Deserialize, Serialize};
use std::path::PathBuf;

pub const DEFAULT_INSTRUCTION: &str = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:";

#[derive(Serialize, Deserialize, Clone)]
pub struct Config {
    pub embedding: EmbeddingCfg,
    pub qdrant: QdrantCfg,
    #[serde(default)]
    pub wazuh: Option<WazuhCfg>,
    #[serde(default)]
    pub llm: Option<LlmCfg>,
    #[serde(default)]
    pub neo4j: Option<Neo4jCfg>,
    #[serde(default)]
    pub server: ServerCfg,
}

/// Optional knowledge-graph database. Without it Curru builds the same graph in memory from the ATT&CK STIX bundle.
#[derive(Serialize, Deserialize, Clone)]
pub struct Neo4jCfg {
    /// The HTTP endpoint (port 7474), not bolt.
    pub url: String,
    pub user: String,
    pub password_file: String,
    #[serde(default = "default_db")]
    pub database: String,
}
fn default_db() -> String { "neo4j".to_string() }

#[derive(Serialize, Deserialize, Clone)]
#[serde(default)] // a configuration written by an older version still loads: missing fields take their defaults
pub struct ServerCfg {
    pub bind: String,
    /// SQLite file with findings, closed cases and the audit log.
    pub store: String,
    /// The ATT&CK STIX bundle (enterprise-attack.json from github.com/mitre-attack/attack-stix-data).
    pub stix: String,
    /// Folder with the web console.
    pub web: String,
    /// IPs shared by many people or services (office NAT, scanners): never used to join findings into one incident.
    #[serde(default)]
    pub shared_ips: Vec<String>,
    /// Seconds between reads of the Wazuh indexer (0 = do not poll).
    pub poll_secs: u64,
    /// How many closed cases (the newest) the memory compares against.
    pub max_cases: usize,
    /// File with the shared secret that signs webhook calls (HMAC-SHA256); without it the webhook is disabled.
    #[serde(default)]
    pub webhook_secret_file: Option<String>,
    /// File with `user:argon2-hash` (made by `curru passwd`). When set, every route except the signed webhook asks for HTTP Basic credentials.
    #[serde(default)]
    pub auth_file: Option<String>,
    /// Days to keep conversation turns (the analyst's questions and the answers). 0 keeps them forever.
    pub retention_days: u32,
    /// Days to keep the audit log. 0 keeps it forever.
    #[serde(default = "d_audit_days")]
    pub audit_retention_days: u32,
    /// Days to keep findings (closed cases are kept apart, see `/casos/{id}`). 0 keeps them forever.
    #[serde(default)]
    pub finding_retention_days: u32,
    /// Join findings through private addresses (10.x, 172.16-31.x, 192.168.x, fc00::/7). Turn it off for a flat network behind one gateway. Loopback and link-local never join.
    #[serde(default = "d_true")]
    pub link_private_ips: bool,
    /// No incident spans more than this many hours, however the findings chain together.
    #[serde(default = "d_span")]
    pub max_incident_hours: u64,
    /// How many of the newest findings are correlated. When the store holds more, the console says so.
    #[serde(default = "d_findings")]
    pub max_findings: usize,
    /// Optional SHA-256 (hex) of the ATT&CK bundle: when set, a bundle that does not match is refused at start-up.
    #[serde(default)]
    pub stix_sha256: Option<String>,
}
fn d_audit_days() -> u32 { 180 }
fn d_true() -> bool { true }
fn d_span() -> u64 { 168 }
fn d_findings() -> usize { 50_000 }
impl Default for ServerCfg {
    fn default() -> Self {
        let home = std::env::var("HOME").unwrap_or_default();
        ServerCfg { bind: "127.0.0.1:8000".into(), store: format!("{home}/.local/share/curru/curru.db"), stix: format!("{home}/.local/share/curru/enterprise-attack.json"), web: "web".into(), shared_ips: vec![], poll_secs: 60, max_cases: 100_000, webhook_secret_file: None, auth_file: None, retention_days: 30, audit_retention_days: d_audit_days(), finding_retention_days: 0, link_private_ips: true, max_incident_hours: d_span(), max_findings: d_findings(), stix_sha256: None }
    }
}

/// Any server that speaks the OpenAI embeddings API: llama.cpp `llama-server --embedding`, Ollama, TEI, vLLM, or a hosted endpoint (for example one deployed on Modal).
#[derive(Serialize, Deserialize, Clone)]
pub struct EmbeddingCfg {
    pub url: String,
    pub model: String,
    #[serde(default)]
    pub api_key_file: Option<String>,
    #[serde(default = "default_instruction")]
    pub instruction: String,
}
fn default_instruction() -> String { DEFAULT_INSTRUCTION.to_string() }

#[derive(Serialize, Deserialize, Clone)]
pub struct QdrantCfg {
    pub url: String,
    pub collection: String,
    #[serde(default)]
    pub api_key_file: Option<String>,
}

#[derive(Serialize, Deserialize, Clone)]
pub struct WazuhCfg {
    pub url: String,
    pub user: String,
    pub password_file: String,
    #[serde(default)]
    pub ca_file: Option<String>,
    /// `host=ip:port`, to reach a certificate name (for example `wazuh.indexer`) at a local address while still verifying the certificate.
    #[serde(default)]
    pub resolve: Option<String>,
    #[serde(default = "default_index")]
    pub index: String,
    #[serde(default)]
    pub min_level: u8,
}
fn default_index() -> String { "wazuh-findings-v5-*".to_string() }

/// Any OpenAI-compatible chat endpoint: Ollama (local), NVIDIA, Groq, Gemini's OpenAI endpoint, OpenRouter, vLLM, llama.cpp...
#[derive(Serialize, Deserialize, Clone)]
pub struct LlmCfg {
    pub name: String,
    pub url: String,
    pub model: String,
    #[serde(default)]
    pub api_key_file: Option<String>,
}

impl Default for Config {
    fn default() -> Self {
        Config {
            embedding: EmbeddingCfg { url: "http://127.0.0.1:8097".into(), model: "curru-embed".into(), api_key_file: None, instruction: default_instruction() },
            qdrant: QdrantCfg { url: "http://127.0.0.1:6333".into(), collection: "aegis_tecnicas".into(), api_key_file: None },
            wazuh: None,
            llm: None,
            neo4j: None,
            server: ServerCfg::default(),
        }
    }
}

pub fn dir() -> PathBuf {
    match std::env::var_os("CURRU_CONFIG") {
        Some(p) => PathBuf::from(p).parent().map(|p| p.to_path_buf()).unwrap_or_default(),
        None => PathBuf::from(std::env::var_os("HOME").unwrap_or_default()).join(".config/curru"),
    }
}
pub fn path() -> PathBuf {
    std::env::var_os("CURRU_CONFIG").map(PathBuf::from).unwrap_or_else(|| dir().join("config.toml"))
}

pub fn load() -> Result<Config> {
    let p = path();
    let text = std::fs::read_to_string(&p).with_context(|| format!("no configuration at {} (run `curru setup`)", p.display()))?;
    toml::from_str(&text).with_context(|| format!("invalid configuration in {}", p.display()))
}

pub fn save(c: &Config) -> Result<()> {
    let p = path();
    std::fs::create_dir_all(p.parent().unwrap())?;
    std::fs::write(&p, toml::to_string_pretty(c)?)?;
    Ok(())
}

/// Writes a secret to its own file readable only by the owner, and returns the path to store in the config.
pub fn save_secret(name: &str, value: &str) -> Result<String> {
    use std::os::unix::fs::{OpenOptionsExt, PermissionsExt};
    let d = dir().join("secrets");
    std::fs::create_dir_all(&d)?;
    std::fs::set_permissions(&d, std::fs::Permissions::from_mode(0o700))?;
    let p = d.join(name);
    let mut f = std::fs::OpenOptions::new().write(true).create(true).truncate(true).mode(0o600).open(&p)?;
    std::io::Write::write_all(&mut f, value.trim().as_bytes())?;
    Ok(p.to_string_lossy().into_owned())
}

pub fn read_secret(path: &Option<String>) -> Result<Option<String>> {
    match path {
        None => Ok(None),
        Some(p) => Ok(Some(std::fs::read_to_string(p).with_context(|| format!("cannot read secret file {p}"))?.trim().to_string())),
    }
}
