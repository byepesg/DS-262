//! What parts of the context SERVE what the analyst asked, and which are noise. Fixed rules, no LLM, measurable.
//! Attackers (ATT&CK groups) are named only when there is a chain (>= 3 stages and >= 12 distinct techniques) and the attribution is clear, or when the analyst asks for groups.
//! Generic mitigations (covering >= 50 techniques) rarely help a concrete case and are omitted unless requested.
use crate::attack::{norm, Catalog};
use regex::Regex;
use serde_json::{json, Value};
use std::collections::HashSet;
use std::sync::OnceLock;

pub const MIN_TECHNIQUES: usize = 12;
pub const MIN_STAGES: usize = 3;
const MIN_COVERAGE: f64 = 0.60;
const MIN_MARGIN: f64 = 0.15;
const MIN_MATCHES: usize = 3;
const GENERIC_FROM: usize = 50;

fn asks() -> &'static [(&'static str, Regex)] {
    static R: OnceLock<Vec<(&'static str, Regex)>> = OnceLock::new();
    R.get_or_init(|| vec![
        ("descripcion", Regex::new(r"\b(?:que es|qué es|describ\w*|explic\w*|significa|en que consiste|de que trata|cuentame (?:de|sobre)|definicion|definir)\b").unwrap()),
        // "grupos" asks about ATT&CK only in forms that say so unambiguously ("qué grupos…", "quién la usa", "grupos APT", "atribución"). Bare words (quién, grupo, usa, atacante) appear
        // while DESCRIBING something ("consultó quién estaba conectado", "consultó grupos y permisos de dominio", "la cuenta usa sudo") and are not a question.
        ("grupos", Regex::new(r"\b(?:(?:que|cuales?|algun\w*|otros?)\s+(?:grupos?|actores?|apt|adversarios?|atacantes?)|quien(?:es)?\s+(?:(?:la|lo|las|los|esto|esta|este|eso|esa|ese)\s+)?(?:usa|usan|utiliza|utilizan|uso|esta detras|estan detras|hace|hacen|ataca|atacan|suele|suelen)|grupos?\s+(?:apt|de amenazas?|de atacantes|criminales?|estatales?|patrocinados?)|grupos?\s+que\s+(?:la|lo|las|los|esto|esta|este|usa|usan|utiliza|utilizan)|apt\d*|atribu\w*|adversari\w*|campan\w*)\b").unwrap()),
        ("mitigaciones", Regex::new(r"\b(?:mitig\w*|prevenir|prevencion|evitar|defender|defensa|contrarrest\w*|bloquear|proteger|endurec\w*|hardening|remedi\w*|que hago|como (?:lo )?(?:paro|detengo|frenar)|contener|contencion)\b").unwrap()),
        ("deteccion", Regex::new(r"\b(?:detect\w*|ver|buscar|logs?|evidencia|confirm\w*|verific\w*|revisar|monitore\w*|regla|sigma|query|consulta de busqueda)\b").unwrap()),
    ])
}

/// What the analyst asked for (by words): descripcion, grupos, mitigaciones, deteccion. Empty = they described something they saw.
pub fn asked(text: &str) -> HashSet<&'static str> { let n = norm(text); asks().iter().filter(|(_, rx)| rx.is_match(&n)).map(|(k, _)| *k).collect() }

/// Drops generic mitigations unless requested; if ALL are generic, none is kept. Returns (list, how many were omitted).
pub fn useful_mitigations(cat: &Catalog, ms: Vec<Value>, requested: bool) -> (Vec<Value>, usize) {
    let deg = |m: &Value| cat.degree(m["id"].as_str().unwrap_or(""));
    if requested { let mut v = ms; v.sort_by_key(|m| deg(m)); return (v, 0); }
    let specific: Vec<Value> = ms.iter().filter(|m| deg(m) < GENERIC_FROM).cloned().collect();
    if !specific.is_empty() { let n = ms.len() - specific.len(); (specific, n) } else { let n = ms.len(); (vec![], n) }
}

/// The group that explains the chain, only if there is a chain and the evidence is clear; `None` = nobody is named.
pub fn attribution(cat: &Catalog, techniques: &HashSet<String>, stages: usize) -> Option<Value> {
    let parents: HashSet<&str> = techniques.iter().map(|t| t.split('.').next().unwrap_or(t)).collect();
    if stages < MIN_STAGES || parents.len() < MIN_TECHNIQUES { return None }
    let scores = cat.group_scores(techniques);
    let (g1, s1, c1) = scores.first()?;
    let s2 = scores.get(1).map(|x| x.1).unwrap_or(0.0);
    if *s1 >= MIN_COVERAGE && s1 - s2 >= MIN_MARGIN && *c1 >= MIN_MATCHES {
        let r = |x: f64| (x * 100.0).round() / 100.0;
        return Some(json!({"id": g1, "nombre": cat.name_of(g1), "cobertura": r(*s1), "margen": r(s1 - s2), "coincidencias": c1}));
    }
    None
}
