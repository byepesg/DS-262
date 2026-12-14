//! Curru core: turns a stream of security findings into incidents.
//!
//! Two findings land in the same incident when they share an IP address or an account within a time window.
//! Generic accounts (`root`, `system`, ...) and configured shared IPs never join anything, and the account of a *failed*
//! authentication is the victim, not the actor, so it does not join either. The risk score is explainable: every term is returned.
pub mod correlate;
pub mod model;
pub mod redact;

pub use correlate::{correlate, invalid_timestamps, norm_ip, parse_micros, to_iso_utc, Config};
pub use model::{Alert, Incident, Level, RiskBreakdown};
