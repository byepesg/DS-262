use serde::{Deserialize, Serialize};

/// A normalized finding. `timestamp` is RFC 3339 (a missing zone means UTC).
#[derive(Debug, Clone, Deserialize)]
pub struct Alert {
    #[serde(rename = "wazuh_finding_id")]
    pub id: String,
    #[serde(rename = "fecha")]
    pub timestamp: String,
    #[serde(default)]
    pub ip: Option<String>,
    #[serde(default, rename = "usuario")]
    pub user: Option<String>,
    #[serde(default, rename = "accion")]
    pub action: Option<String>,
    #[serde(default, rename = "tacticas")]
    pub tactics: Vec<String>,
    #[serde(default, rename = "technique_id")]
    pub technique: Option<String>,
    #[serde(default, rename = "puntaje")]
    pub score: f64,
    #[serde(default, rename = "agente")]
    pub agent: Option<String>,
    /// The detection rule's id: two findings from different rules are never duplicates of each other.
    #[serde(default, rename = "regla_id")]
    pub rule: Option<String>,
    /// The id of the original event the finding was derived from. Two findings of the same rule with the same event are one event seen twice.
    #[serde(default, rename = "evento_id")]
    pub event: Option<String>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Level {
    #[serde(rename = "critico")]
    Critical,
    #[serde(rename = "alto")]
    High,
    #[serde(rename = "medio")]
    Medium,
    #[serde(rename = "bajo")]
    Low,
}

impl Level {
    pub fn from_risk(r: f64) -> Self {
        match r {
            r if r >= 85.0 => Level::Critical,
            r if r >= 60.0 => Level::High,
            r if r >= 30.0 => Level::Medium,
            _ => Level::Low,
        }
    }
}

#[derive(Debug, Clone, Copy, Serialize, PartialEq)]
pub struct RiskBreakdown {
    pub max_severity: f64,
    pub extra_stages: f64,
    pub repetition: f64,
    pub sequence: f64,
}

#[derive(Debug, Clone, Serialize)]
pub struct Incident {
    pub id: String,
    pub risk: f64,
    pub level: Level,
    pub breakdown: RiskBreakdown,
    /// Indices into the slice given to `correlate`, in chronological order (see [`Incident::finding_ids`]).
    pub findings: Vec<u32>,
    pub tactics_in_order: Vec<String>,
    pub techniques: Vec<(String, u32)>,
    pub ips: Vec<String>,
    pub users: Vec<String>,
    pub agents: Vec<String>,
    pub from: i64,
    pub to: i64,
    /// Why findings were joined: the distinct (`"ip"` | `"cuenta"`, value) pairs that linked them, so the analyst can see (and challenge) the grouping.
    pub links: Vec<(String, String)>,
    /// Findings that are the same event seen twice (same rule and same original event id): listed, but not counted in the risk.
    pub duplicates: u32,
}

impl Incident {
    /// The ids of this incident's findings, in chronological order.
    pub fn finding_ids<'a>(&'a self, alerts: &'a [Alert]) -> impl Iterator<Item = &'a str> + 'a {
        self.findings.iter().map(move |&i| alerts[i as usize].id.as_str())
    }
}
