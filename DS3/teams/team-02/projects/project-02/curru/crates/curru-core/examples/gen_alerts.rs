//! Generador determinista de hallazgos sinteticos para reproducir el experimento E1 del informe.
//! Uso: cargo run --release -p curru-core --example gen_alerts -- <n> <semilla> <salida.json> [eventos_distintos]
//! Sin el cuarto argumento cada hallazgo trae un evento_id unico (caso realista de Wazuh); con un numero, los ids salen de un pool de ese tamano.
//! Estructura: 3 dias de trafico; IP de un pool de n/5 direcciones 10.x.y.z; usuarios de un pool de n/20;
//! 40 % de fallos de autenticacion, 10 % de exitos, 50 % otros; 0-3 tacticas y una tecnica en la mitad.
use std::io::Write;
fn lcg(s: &mut u64) -> u64 { *s = s.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407); *s >> 33 }
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let n: u64 = a.get(1).and_then(|x| x.parse().ok()).expect("n");
    let mut s: u64 = a.get(2).and_then(|x| x.parse().ok()).expect("semilla");
    let out = a.get(3).expect("salida");
    let ev_pool: u64 = a.get(4).and_then(|x| x.parse().ok()).unwrap_or(0);
    let (ips, users) = ((n / 5).max(2), (n / 20).max(2));
    let base: i64 = 1_794_000_000; // 2026-11-?? en segundos Unix
    let mut f = std::io::BufWriter::new(std::fs::File::create(out).unwrap());
    write!(f, "[").unwrap();
    for i in 0..n {
        let t = base + (lcg(&mut s) % (3 * 86_400)) as i64;
        let ip = lcg(&mut s) % ips;
        let user = lcg(&mut s) % users;
        let r = lcg(&mut s) % 100;
        let action = if r < 40 { "authentication-failure" } else if r < 50 { "logged-in" } else { "other" };
        let ntac = lcg(&mut s) % 4;
        let tacs: Vec<String> = (0..ntac).map(|_| format!("\"TA{:04}\"", 1 + lcg(&mut s) % 14)).collect();
        let tech = if lcg(&mut s) % 2 == 0 { format!("\"T{}\"", 1000 + lcg(&mut s) % 200) } else { "null".to_string() };
        let dt = chrono_like(t);
        let ev = if ev_pool == 0 { i } else { lcg(&mut s) % ev_pool };
        if i > 0 { write!(f, ",").unwrap(); }
        write!(f, "{{\"wazuh_finding_id\":\"f{i}\",\"fecha\":\"{dt}\",\"ip\":\"10.{}.{}.{}\",\"usuario\":\"user{user}\",\"accion\":\"{action}\",\"tacticas\":[{}],\"technique_id\":{tech},\"puntaje\":{}.0,\"agente\":\"h{}\",\"regla_id\":\"r{}\",\"evento_id\":\"e{ev}\"}}",
            (ip >> 16) & 255, (ip >> 8) & 255, ip & 255, tacs.join(","), 30 + lcg(&mut s) % 60, lcg(&mut s) % 50, lcg(&mut s) % 30).unwrap();
    }
    write!(f, "]").unwrap();
}
// Segundos Unix -> RFC 3339 UTC, sin dependencias (algoritmo de Howard Hinnant para fechas civiles).
fn chrono_like(t: i64) -> String {
    let (days, secs) = (t.div_euclid(86_400), t.rem_euclid(86_400));
    let z = days + 719_468; let era = z.div_euclid(146_097); let doe = z.rem_euclid(146_097);
    let yoe = (doe - doe / 1460 + doe / 36_524 - doe / 146_096) / 365; let y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100); let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1; let m = if mp < 10 { mp + 3 } else { mp - 9 }; let y = if m <= 2 { y + 1 } else { y };
    format!("{y:04}-{m:02}-{d:02}T{:02}:{:02}:{:02}+00:00", secs / 3600, (secs / 60) % 60, secs % 60)
}
