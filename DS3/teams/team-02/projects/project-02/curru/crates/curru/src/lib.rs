//! Curru application layer: ATT&CK catalog, intent filter, relevance policy, incident analysis, search clients, Wazuh reader, LLM client and setup.
pub mod analysis;
pub mod auth;
pub mod assisted;
pub mod attack;
pub mod config;
pub mod embed;
pub mod incidents;
pub mod intent;
pub mod llm;
pub mod memory;
pub mod neo4j;
pub mod qdrant;
pub mod relevance;
pub mod server;
pub mod setup;
pub mod store;
pub mod wazuh;
