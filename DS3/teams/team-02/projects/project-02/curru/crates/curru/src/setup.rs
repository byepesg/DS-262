//! Interactive setup: asks only for what is missing, tests every connection as it goes, and stores secrets in their own 0600 files.
use crate::config::{self, LlmCfg, Neo4jCfg, WazuhCfg};
use crate::{embed::Embedder, llm, qdrant::Qdrant, wazuh};
use anyhow::Result;
use std::io::{BufRead, Write};

fn ask(label: &str, default: &str) -> String {
    print!("{label}{}: ", if default.is_empty() { String::new() } else { format!(" [{default}]") });
    std::io::stdout().flush().ok();
    let mut s = String::new();
    std::io::stdin().lock().read_line(&mut s).ok();
    let s = s.trim();
    if s.is_empty() { default.to_string() } else { s.to_string() }
}
fn yes(label: &str, default: bool) -> bool {
    let a = ask(&format!("{label} ({})", if default { "S/n" } else { "s/N" }), "");
    if a.is_empty() { default } else { matches!(a.to_lowercase().as_str(), "s" | "si" | "sí" | "y" | "yes") }
}
fn secret(label: &str) -> String { rpassword::prompt_password(format!("{label} (no se muestra al escribir): ")).unwrap_or_default() }
fn up(url: &str, path: &str) -> bool {
    reqwest::blocking::Client::builder().timeout(std::time::Duration::from_secs(2)).build().ok().and_then(|c| c.get(format!("{}{}", url.trim_end_matches('/'), path)).send().ok()).is_some_and(|r| r.status().is_success())
}

pub fn run() -> Result<()> {
    let mut c = config::load().unwrap_or_default();
    println!("Curru: configuración. Enter acepta lo que está entre corchetes.\n");

    // 1) embeddings
    println!("1/5  Modelo de embeddings (convierte tu frase en números para buscar la técnica)");
    println!("     Debe ser el MISMO modelo con el que se indexaron las técnicas. Sirve cualquier servidor compatible con la API de OpenAI:");
    println!("     llama.cpp (`llama-server --embedding --pooling last -m modelo.gguf --port 8097`), Ollama, TEI, vLLM, o un endpoint alojado.");
    let found = ["http://127.0.0.1:8097", "http://127.0.0.1:8080"].iter().find(|u| up(u, "/health")).map(|s| s.to_string());
    if let Some(u) = &found { println!("     Detecté un servidor en {u}."); }
    c.embedding.url = ask("     URL del servidor de embeddings", &found.unwrap_or(c.embedding.url.clone()));
    c.embedding.model = ask("     Nombre del modelo", &c.embedding.model);
    if yes("     ¿El servidor pide una clave?", false) { c.embedding.api_key_file = Some(config::save_secret("embedding_key", &secret("     Clave"))?); }
    match Embedder::new(&c.embedding).and_then(|e| e.embed("prueba de conexión")) { Ok(v) => println!("     ✓ responde ({} dimensiones)", v.len()), Err(e) => println!("     ✗ no pude usarlo: {e:#}\n       (puedes seguir y arreglarlo luego con `curru setup`)") }

    // 2) qdrant
    println!("\n2/5  Qdrant (donde están los vectores de las técnicas de ATT&CK)");
    c.qdrant.url = ask("     URL", &c.qdrant.url);
    c.qdrant.collection = ask("     Colección", &c.qdrant.collection);
    if yes("     ¿Usa clave de acceso?", c.qdrant.api_key_file.is_some() || true) { c.qdrant.api_key_file = Some(config::save_secret("qdrant_key", &secret("     Clave o token de solo lectura"))?); }
    match Qdrant::new(&c.qdrant).and_then(|q| q.count()) { Ok(n) => println!("     ✓ conectado ({n} técnicas)"), Err(e) => println!("     ✗ {e:#}") }

    // 3) wazuh
    println!("\n3/5  Wazuh (opcional: de donde salen los hallazgos que se agrupan en incidentes)");
    if yes("     ¿Conectar Wazuh ahora?", c.wazuh.is_some()) {
        let w0 = c.wazuh.clone().unwrap_or(WazuhCfg { url: "https://127.0.0.1:9200".into(), user: "curru".into(), password_file: String::new(), ca_file: None, resolve: None, index: "wazuh-findings-v5-*".into(), min_level: 0 });
        let url = ask("     URL del indexer", &w0.url);
        let user = ask("     Usuario (usa uno de SOLO LECTURA)", &w0.user);
        let pw = config::save_secret("wazuh_password", &secret("     Contraseña"))?;
        let ca = ask("     Archivo del certificado de la CA (vacío si el certificado ya es de confianza)", w0.ca_file.as_deref().unwrap_or(""));
        let resolve = ask("     Resolver un nombre a una dirección (formato nombre=ip:puerto; vacío si no hace falta)", w0.resolve.as_deref().unwrap_or(""));
        let w = WazuhCfg { url, user, password_file: pw, ca_file: if ca.is_empty() { None } else { Some(ca) }, resolve: if resolve.is_empty() { None } else { Some(resolve) }, index: w0.index, min_level: w0.min_level };
        match wazuh::fetch(&w) { Ok(a) => println!("     ✓ conectado ({} hallazgos leídos)", a.len()), Err(e) => println!("     ✗ {e:#}") }
        c.wazuh = Some(w);
    } else { c.wazuh = None; }

    // neo4j
    println!("\n4/5  Neo4j (opcional: sin él, Curru arma el mismo grafo de ATT&CK en memoria desde el catálogo de MITRE)");
    if yes("     ¿Conectar un Neo4j que ya tengas?", c.neo4j.is_some()) {
        let n0 = c.neo4j.clone().unwrap_or(Neo4jCfg { url: "http://127.0.0.1:7474".into(), user: "neo4j".into(), password_file: String::new(), database: "neo4j".into() });
        let url = ask("     URL HTTP de Neo4j (puerto 7474)", &n0.url);
        let user = ask("     Usuario", &n0.user);
        let pw = config::save_secret("neo4j_password", &secret("     Contraseña"))?;
        let n = Neo4jCfg { url, user, password_file: pw, database: n0.database };
        match crate::neo4j::Neo4j::new(&n).and_then(|g| g.ping()) { Ok(_) => println!("     ✓ conectado"), Err(e) => println!("     ✗ {e:#}") }
        c.neo4j = Some(n);
    } else { c.neo4j = None; }

    // 4) llm
    println!("\n5/5  Modelo de lenguaje (opcional pero mejor: redacta la respuesta; sin él, Curru responde con un resumen automático)");
    println!("     Antes de enviar tu texto se ocultan IPs, correos, rutas de usuario y secretos, y se restauran en la respuesta.");
    let ollama = up("http://127.0.0.1:11434", "/api/tags");
    println!("       1) Ninguno\n       2) Ollama (local, nada sale de tu equipo){}\n       3) NVIDIA (API gratuita de prueba)\n       4) Groq\n       5) Google Gemini\n       6) Otro servidor compatible con OpenAI", if ollama { "  ← detectado" } else { "" });
    let choice = ask("     Elige", if ollama { "2" } else { "1" });
    let preset: Option<(&str, &str, &str, bool)> = match choice.as_str() {
        "2" => Some(("ollama", "http://127.0.0.1:11434/v1", "qwen3:8b", false)),
        "3" => Some(("nvidia", "https://integrate.api.nvidia.com/v1", "nvidia/nemotron-3-ultra-550b-a55b", true)),
        "4" => Some(("groq", "https://api.groq.com/openai/v1", "llama-3.3-70b-versatile", true)),
        "5" => Some(("gemini", "https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-2.5-flash", true)),
        "6" => Some(("custom", "", "", true)),
        _ => None,
    };
    c.llm = None;
    if let Some((name, url, model, needs_key)) = preset {
        let url = ask("     URL base", url);
        let model = ask("     Modelo", model);
        let key = if needs_key && yes("     ¿Tiene clave?", true) { Some(config::save_secret(&format!("llm_{name}_key"), &secret("     Clave de la API"))?) } else { None };
        let l = LlmCfg { name: name.into(), url, model, api_key_file: key };
        match llm::chat(&l, "Responde solo con la palabra: listo", "ok", 600) { Ok(t) => println!("     ✓ responde: «{}»", t.trim().chars().take(40).collect::<String>()), Err(e) => println!("     ✗ {e:#}") }
        c.llm = Some(l);
    }

    config::save(&c)?;
    println!("\nGuardado en {}. Las claves están en archivos aparte con permiso 600.\nPrueba: `curru check`, `curru search \"muchos logins fallidos desde una IP\"`.", config::path().display());
    Ok(())
}
