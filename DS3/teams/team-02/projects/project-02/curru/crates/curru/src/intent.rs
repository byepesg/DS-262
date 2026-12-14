//! Intent of the analyst's text, WITHOUT an LLM and in microseconds, BEFORE spending an embedding and a search.
//! Types: charla (greeting, thanks, who are you...), poco_texto, fuera_de_tema, tecnica (asks about a T#### id), observacion (describes something seen: it is searched).
//! The expensive mistake is BLOCKING a real description of an attack, so doubtful text is let through; the second layer (a minimum score for the best technique) stops it later.
use crate::attack::norm;
use crate::relevance;
use regex::Regex;
use std::collections::HashSet;
use std::sync::OnceLock;

pub const THRESHOLD_DOUBTFUL: f64 = 0.40;
pub const THRESHOLD_HIGH: f64 = 0.36;
pub const DOUBTFUL_REJECTION: &str = "No me queda claro que eso sea un evento de seguridad: las técnicas más cercanas no encajan bien. Si lo es, dame más detalle (qué hizo la cuenta, el proceso o el equipo, desde dónde y cuándo).";
pub const LOW_CONFIDENCE: &str = "Ninguna técnica encaja con buena confianza: tómalas como pistas, no como respuesta.";

struct Lex { patterns: Vec<Regex>, id: Regex, strong_exact: HashSet<&'static str>, strong_prefix: Vec<&'static str>, weak_exact: HashSet<&'static str>, weak_prefix: Vec<&'static str>, stop: HashSet<&'static str>,
             chat: Vec<(&'static str, Regex)>, outside: Regex, clitic: Regex, anaphora: Regex, ws: Regex, tok: Regex }
const PHRASES: [&str; 8] = ["fuerza bruta", "base de datos", "fuera de horario", "comando y control", "tarea programada", "cuenta de servicio", "inicio de sesion", "cambio de rol"];

fn lex() -> &'static Lex {
    static L: OnceLock<Lex> = OnceLock::new();
    L.get_or_init(|| {
        let r = |p: &str| Regex::new(p).unwrap();
        Lex {
            id: r(r"(?i)\bT\d{4}(?:\.\d{3})?\b"),
            patterns: vec![
                r(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"),
                r(r"(?i)\b[\w-]+(?:\.[\w-]+)*\.(?:exe|dll|ps1|bat|cmd|vbs|js|jar|sh|py|lnk|iso|zip|rar|7z|docm?x?|xlsm?x?|pdf|sys|msi|tmp|log|evtx|bin)\b"),
                r(r"(?i)\b[a-z0-9-]{2,}\.(?:com|net|org|io|ru|cn|xyz|top|info|onion|co|gov|edu)\b"),
                r(r"(?i)(?:[a-z]:\\|\\\\|/etc/|/var/|/tmp/|/usr/|/bin/|~/|%\w+%|hk(?:ey_)?(?:lm|cu|cr)\\)"),
                r(r"(?i)\b[a-f0-9]{32,64}\b"),
                r(r"(?i)\bcve-\d{4}-\d{4,}\b"),
                r(r"(?i)(?:^|\s)-{1,2}[a-z]{2,}\b"),
                r(r"(?i)\b(?:event\s?id|evento)\s*\d{3,5}\b"),
                r(r"(?i)\b(?:puerto|port)\s*\d{2,5}\b"),
            ],
            strong_exact: "su sudo root ssh rdp smb vpn dns ftp http https edr siem xss sql cve cmd usb ntlm sam ldap cron c2 aws gcp s3 dll exe ps1 lnk iso hash logs".split(' ').collect(),
            strong_prefix: "autentic login logon logoff contrasen password credencial token kerberos lsass privileg powershell pwsh bash shell script macro mshta rundll regsvr wmi psexec comando consola terminal ejecut ofusc phishing escane nmap lateral persist exfil volcado beacon firewall cortafuego tunel antivirus sysmon wazuh malware ransomware troyano virus gusano backdoor rootkit spyware keylogger botnet payload shellcode exploit vulnab inyec cifr descifr encript cuarentena sandbox honeypot forense kerberos mimikatz cobalt metasploit sliver reverse webshell docker kubernetes bucket powersploit bloodhound impacket netcat ncat socat certutil bitsadmin schtasks reg.exe wevtutil vssadmin".split_whitespace().collect(),
            weak_exact: "red bd ip url pdf rar zip rol log api".split(' ').collect(),
            weak_prefix: "proces archiv fichero carpeta usuari cuenta cuentas correo mail email enlace link docx xlsx clave llave firma certific servidor servicio equipo host estacion laptop maquina redes trafic conex puerto registr tarea programad instal actualiz descarg subid borr elimin modific acces evento alerta bloque detect memoria disco extern dispositivo sospech anomal inusual extran desconoc intento fallid fallo rechaz denegad grupo roles permiso domin directorio agente sesion inici lanz cargo adjunt cambio nube cloud repositorio respaldo backup copia sincroniz".split_whitespace().collect(),
            stop: "cuentame cuenta-me dime dame quiero necesito puedes puedo el la los las un una unos unas de del al a en y o u que se su sus es son fue fueron ha han he hay lo le les me mi mis nos te tu tus por para con sin sobre entre desde hasta como cuando donde porque pero si no ni ya muy mas menos esto eso esta ese estos esas vi vio veo ver note noto detecte detecto aparecio aparecen algo alguien cosa cosas raro rara raros raras nuevo nueva".split_whitespace().collect(),
            chat: vec![
                ("saludo", r(r"^(?:hola+|holi+|holis|buenas?|buenos dias|buen dia|buenas tardes|buenas noches|hey+|ey+|hello|hi|saludos|que tal|que hubo|quiubo|que mas|como va|como estas|como esta|como andas|todo bien)\b")),
                ("gracias", r(r"^(?:gracias+|muchas gracias|mil gracias|thanks|thank you|vale gracias|ok gracias|listo gracias|perfecto|genial|excelente|buenisimo|chevere|bacano)\b")),
                ("despedida", r(r"^(?:chao+|chau|adios|hasta luego|hasta pronto|nos vemos|bye|me voy|hasta manana)\b")),
                ("identidad", r(r"\b(?:quien eres|quien sos|que eres|como te llamas|cual es tu nombre|eres un bot|eres una ia|eres humano|quien te creo|quien te hizo|que modelo eres)\b")),
                ("ayuda", r(r"^(?:ayuda|help|ayudame|que puedes hacer|que haces|que sabes hacer|para que sirves|como funciona|como te uso|como se usa|que hace (?:aegis|curru)|instrucciones|opciones)\b")),
                ("ok", r(r"^(?:ok+|okey|okay|vale|dale|si|sip|no|nop|nada|jaja+|jeje+|jiji+|jojo+|xd+|lol|aja|mmm+|hmm+|uhm+|ah|oh|eh|a ver|probando|prueba|test|testing|\.+|\?+|!+)$")),
            ],
            outside: r(r"\b(?:receta\w*|cocin\w*|comida|almuerz\w*|pizza|clima|lluvia|pronostico|futbol|mundial|deporte\w*|pelicula\w*|musica|cancion\w*|chiste\w*|poema\w*|cuento\w*|horoscopo|capital de|dinosaur\w*|bailar|baile|vacaciones|novia|novio|me duele|dormir|hambre|cumpleanos|navidad|traduce|traducir|que hora es|que dia es|cuanto es \d|cuantos dias|donde queda|quien gano|pon musica|chisme\w*|chistoso)\b"),
            clitic: r(r"\b\w+(?:mela|melo|melas|melos|nosla|noslo)\b"),
            anaphora: r(r"\b(?:la|lo|eso|esa|ese|esto|esta|este)\b"),
            ws: r(r"\s+"),
            tok: r(r"[a-z0-9_.\\/-]+"),
        }
    })
}

pub fn reply(kind: &str, sub: &str) -> &'static str {
    match if kind == "fuera_de_tema" { if sub == "seguro" { "fuera_seguro" } else { "fuera_dudoso" } } else if kind == "charla" { sub } else { kind } {
        "saludo" => "Hola. Este chat es para consultas de SOC: describe un comportamiento que viste (proceso, login, comando, conexión), pregunta por una técnica (por ejemplo T1110) o abre un incidente.",
        "gracias" => "De nada.",
        "despedida" => "Hasta luego.",
        "identidad" => "Soy Curru, un asistente para analistas de SOC: busco técnicas de ATT&CK para el comportamiento que describes y explico incidentes. No es un chat para conversar.",
        "ayuda" => "Puedes describirme algo que viste (por ejemplo «muchos logins fallidos desde una IP»), preguntarme por una técnica («¿qué es T1110?», «¿qué la mitiga?») o pedirme el análisis de un incidente desde su ficha.",
        "ok" => "Describe lo que viste cuando quieras.",
        "referencia" => "No sé a qué te refieres todavía. Dime el ID de una técnica (por ejemplo T1110) o cuéntame lo que viste.",
        "poco_texto" => "Eso es muy corto para buscar. Dime un poco más: qué proceso, cuenta, IP, archivo o comando viste, y qué hizo.",
        "fuera_seguro" => "Eso no es una consulta de SOC. Este chat solo responde sobre comportamientos de seguridad, técnicas de ATT&CK e incidentes: describe lo que viste, pregunta por una técnica (T1110) o abre un incidente.",
        _ => "No logro relacionar eso con seguridad, así que no voy a inventar nada. Si es una observación de SOC, descríbela con un proceso, cuenta, IP, archivo o comando; si no lo es, este chat no la responde.",
    }
}

struct Signals { tokens: usize, useful: usize, patterns: usize, strong: usize, weak: usize, norm: String }

fn intent_norm(t: &str) -> String { let l = lex(); let n = norm(t).replace(['¿', '¡'], " "); l.ws.replace_all(&n, " ").trim().to_string() }

fn count(toks: &[&str], exact: &HashSet<&str>, prefixes: &[&str]) -> HashSet<String> {
    toks.iter().filter(|w| exact.contains(**w) || (w.chars().count() >= 5 && prefixes.iter().any(|p| w.starts_with(p)))).map(|w| w.to_string()).collect()
}

fn signals(text: &str) -> Signals {
    let l = lex();
    let n = intent_norm(text);
    let toks: Vec<&str> = l.tok.find_iter(&n).map(|m| m.as_str()).collect();
    let useful = toks.iter().filter(|w| !l.stop.contains(**w) && w.chars().count() > 1).count();
    let patterns = l.patterns.iter().filter(|p| p.is_match(text)).count() + l.id.is_match(text) as usize;
    let mut strong = count(&toks, &l.strong_exact, &l.strong_prefix);
    strong.extend(PHRASES.iter().filter(|f| n.contains(*f)).map(|f| f.to_string()));
    let weak: HashSet<String> = count(&toks, &l.weak_exact, &l.weak_prefix).difference(&strong).cloned().collect();
    Signals { tokens: toks.len(), useful, patterns, strong: strong.len(), weak: weak.len(), norm: n }
}

fn is_continuation(n: &str, s: &Signals, has_context: bool) -> bool {
    let l = lex();
    if s.patterns > 0 || s.strong > 0 || s.tokens > 8 { return false }
    if !has_context { return l.clitic.is_match(n) && s.tokens <= 3 }
    let mut asked = relevance::asked(n);
    asked.remove("deteccion");
    l.clitic.is_match(n) || !asked.is_empty() || (s.tokens <= 4 && l.anaphora.is_match(n))
}

/// -> (type, subtype). `observacion` (subtype `alta` or `dudosa`) is searched; `tecnica` asks about an id; everything else is answered without searching.
pub fn classify(text: &str, technique_context: Option<&str>) -> (String, String) {
    let l = lex();
    let s = signals(text);
    let n = s.norm.clone();
    let ids: Vec<&str> = l.id.find_iter(text).map(|m| m.as_str()).collect();
    if ids.is_empty() && is_continuation(&n, &s, technique_context.is_some()) {
        return match technique_context { Some(t) => ("tecnica".into(), t.into()), None => ("charla".into(), "referencia".into()) };
    }
    if !ids.is_empty() && s.useful <= 6 && !l.patterns[..3].iter().any(|p| p.is_match(text)) { return ("tecnica".into(), ids[0].to_uppercase()) }
    if s.patterns > 0 || s.strong > 0 { return ("observacion".into(), "alta".into()) }
    let chat = l.chat.iter().find(|(_, rx)| rx.is_match(&n)).map(|(k, _)| *k);
    if let Some(c) = chat { if s.useful <= 3 || s.weak == 0 { return ("charla".into(), c.into()) } }
    if s.weak >= 1 && s.useful >= 2 { return ("observacion".into(), "dudosa".into()) }
    if let Some(c) = chat { return ("charla".into(), c.into()) }
    if s.tokens <= 2 { return ("poco_texto".into(), String::new()) }
    ("fuera_de_tema".into(), if l.outside.is_match(&n) { "seguro" } else { "dudoso" }.into())
}

/// Curru-only refinement AFTER `classify` (which stays identical to the Python reference, so its golden tests keep holding).
/// It rescues what the rule gate would turn away although it is a fair SOC question: asking about the queue ("cuál es el incidente más crítico")
/// and asking what Curru can do ("dime de qué eres capaz"). Only text with no strong technical signal reaches it (`charla`, `poco_texto`, `fuera_de_tema`, doubtful `observacion`).
pub fn refine(text: &str, kind: &str, sub: &str) -> (String, String) {
    static RX: OnceLock<(Regex, Regex, Regex)> = OnceLock::new();
    let (help, queue, cue) = RX.get_or_init(|| (
        Regex::new(r"\b(?:capaz|capaces|capacidades|que (?:puedes|sabes|haces|ofreces)|de que (?:eres|sirves)|que eres capaz|para que (?:sirves|eres)|como (?:me )?(?:ayudas|puedes ayudar))\b").unwrap(),
        Regex::new(r"\b(?:incidentes?|avisos?|alertas?|bandeja|turno|casos? abiertos?)\b").unwrap(),
        Regex::new(r"\b(?:cual|cuales|cuant\w*|mas (?:critic\w*|grave\w*|urgente\w*|riesg\w*|important\w*|peligros\w*)|critic\w*|grave\w*|urgente\w*|resum\w*|ultim\w*|primero|top|hay|tengo|abiert\w*|pasa\w*|prioridad|priorit\w*|priorizar|atender|revisar|empiezo|empezar)\b").unwrap(),
    ));
    if !(matches!(kind, "charla" | "poco_texto" | "fuera_de_tema") || (kind == "observacion" && sub == "dudosa")) { return (kind.into(), sub.into()) }
    let n = intent_norm(text);
    if help.is_match(&n) { return ("charla".into(), "ayuda".into()) }
    if queue.is_match(&n) && cue.is_match(&n) { return ("bandeja".into(), String::new()) }
    (kind.into(), sub.into())
}

#[cfg(test)]
mod refine_tests {
    use super::*;
    fn r(t: &str) -> (String, String) { let (k, s) = classify(t, None); refine(t, &k, &s) }
    #[test]
    fn rescues_queue_questions_and_capabilities() {
        for t in ["cual es el incidente mas critico", "¿Cuántos incidentes hay abiertos?", "qué alerta debo atender primero", "dame un resumen del turno"] { assert_eq!(r(t).0, "bandeja", "{t}"); }
        for t in ["hola, dime de que eres capaz", "qué puedes hacer por mí", "para qué sirves"] { assert_eq!(r(t), ("charla".to_string(), "ayuda".to_string()), "{t}"); }
    }
    #[test]
    fn leaves_real_observations_and_off_topic_alone() {
        assert_eq!(r("vi powershell lanzando un comando raro en un incidente").0, "observacion");
        assert_eq!(r("dame una receta de pizza").0, "fuera_de_tema");
        assert_eq!(r("gracias").0, "charla");
    }
}
