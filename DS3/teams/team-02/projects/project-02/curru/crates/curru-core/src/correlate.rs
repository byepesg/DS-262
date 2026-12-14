use crate::model::{Alert, Incident, Level, RiskBreakdown};
use chrono::DateTime;
use hashbrown::{HashMap, HashSet};
use rayon::prelude::*;
use sha1::{Digest, Sha1};

pub struct Config {
    /// Max gap between two findings sharing an IP/account for them to be the same incident.
    pub window_secs: i64,
    pub generic_users: HashSet<String>,
    pub shared_ips: HashSet<String>,
    pub brute_force_min_failures: usize,
    pub brute_force_window_secs: i64,
    /// Join findings through private (RFC 1918 / unique-local / CGNAT) addresses. On by default: an internal host brute-forcing the network is a real source
    /// (in the real lab data 308 of 582 findings with an address come from RFC 1918 hosts, one of them 160 times). Turn it off for a flat network behind one NAT or
    /// gateway, or list that gateway in `shared_ips`. Loopback, link-local, unspecified, multicast and broadcast addresses never join anything, whatever this says.
    pub link_private_ips: bool,
    /// An incident never spans more than this, however the findings chain together (a shared account must not merge a year into one incident).
    pub max_span_secs: i64,
}

impl Default for Config {
    fn default() -> Self {
        Self {
            window_secs: 24 * 3600,
            generic_users: ["", "-", "root", "system", "nt authority\\system", "unknown", "n/a"].iter().map(|s| s.to_string()).collect(),
            shared_ips: HashSet::new(),
            brute_force_min_failures: 10,
            brute_force_window_secs: 300,
            link_private_ips: true,
            max_span_secs: 7 * 24 * 3600,
        }
    }
}

/// An address in one canonical spelling: IPv4-mapped IPv6 becomes IPv4, IPv6 is compressed and lowercase, a zone id (`%eth0`) is dropped.
/// Anything that is not an address (a host name, say) is kept, lowercase.
pub fn norm_ip(s: &str) -> String {
    let t = s.trim();
    let bare = t.split('%').next().unwrap_or(t);
    match bare.parse::<std::net::IpAddr>() { Ok(ip) => ip.to_canonical().to_string(), Err(_) => t.to_lowercase() }
}

/// Whether an address says anything about who is behind it (see [`Config::link_private_ips`]). Non-addresses are allowed.
fn linkable_ip(canonical: &str, allow_private: bool) -> bool {
    use std::net::IpAddr;
    let Ok(ip) = canonical.parse::<IpAddr>() else { return true };
    if ip.is_unspecified() || ip.is_loopback() || ip.is_multicast() { return false; }
    match ip {
        IpAddr::V4(v) => { if v.is_link_local() || v.is_broadcast() { return false; } allow_private || !(v.is_private() || (v.octets()[0] == 100 && (64..128).contains(&v.octets()[1]))) }
        IpAddr::V6(v) => { let seg = v.segments()[0]; if seg & 0xffc0 == 0xfe80 { return false; } allow_private || seg & 0xfe00 != 0xfc00 }
    }
}

const FAILURE_ACTIONS: [&str; 6] = ["authentication-failure", "login_failure", "login-failure", "logon-failure", "failed-login", "authentication_failure"];
const SUCCESS_ACTIONS: [&str; 3] = ["logged-in", "login-success", "login_success"];
const STAGE_WEIGHT: f64 = 8.0;
const REPETITION_CAP: f64 = 12.0;
const SEQUENCE_BONUS: f64 = 25.0;

const NONE: u32 = u32::MAX;
#[derive(Clone, Copy, PartialEq, Eq)]
enum Act { Failure, Success, Other }

struct Row {
    idx: u32, // index into the input slice
    t: i64,   // microseconds since epoch
    ip: u32,  // interned lowercase IP, NONE when absent
    user: u32,
    agent: u32,
    tech: u32,
    tac: [u16; 4], // first four tactics, as ids (a finding rarely has more than two)
    ntac: u8,      // number of tactics in `tac`; 255 means "more than four: read them from the alert"
    act: Act,
    score: f64,
    rule: u32,
    event: u32,
    valid: bool, // the timestamp could be read
}

/// Days since 1970-01-01 for a proleptic Gregorian date (Howard Hinnant's algorithm).
fn days_from_civil(y: i64, m: i64, d: i64) -> i64 {
    let y = if m <= 2 { y - 1 } else { y };
    let era = if y >= 0 { y } else { y - 399 } / 400;
    let yoe = y - era * 400;
    let doy = (153 * (if m > 2 { m - 3 } else { m + 9 }) + 2) / 5 + d - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    era * 146097 + doe - 719468
}

/// Fast RFC 3339 parser for the common shapes (`2026-11-27T23:12:25[.ffffff](Z|+hh:mm|+hhmm|+hh)`); a missing zone means UTC. Falls back to chrono for anything else.
/// `None` when the text is not a timestamp: callers must not silently treat that as "1970".
pub fn parse_micros(ts: &str) -> Option<i64> {
    let b = ts.as_bytes();
    let num = |i: usize, n: usize| -> Option<i64> {
        let mut v = 0i64;
        for k in i..i + n {
            let c = *b.get(k)?;
            if !c.is_ascii_digit() { return None; }
            v = v * 10 + (c - b'0') as i64;
        }
        Some(v)
    };
    let fast = (|| {
        if b.len() < 19 || b[4] != b'-' || b[7] != b'-' || (b[10] != b'T' && b[10] != b' ') || b[13] != b':' || b[16] != b':' { return None; }
        let days = days_from_civil(num(0, 4)?, num(5, 2)?, num(8, 2)?);
        let mut t = (days * 86400 + num(11, 2)? * 3600 + num(14, 2)? * 60 + num(17, 2)?) * 1_000_000;
        let mut i = 19;
        if b.get(i) == Some(&b'.') {
            i += 1;
            let (mut frac, mut digits) = (0i64, 0);
            while i < b.len() && b[i].is_ascii_digit() { if digits < 6 { frac = frac * 10 + (b[i] - b'0') as i64; digits += 1; } i += 1; }
            t += frac * 10i64.pow(6 - digits);
        }
        match b.get(i) {
            None | Some(b'Z') => Some(t),
            Some(&c) if c == b'+' || c == b'-' => {
                let (h, m) = match b.len() - i {
                    3 => (num(i + 1, 2)?, 0),
                    5 => (num(i + 1, 2)?, num(i + 3, 2)?),
                    6 if b[i + 3] == b':' => (num(i + 1, 2)?, num(i + 4, 2)?),
                    _ => return None,
                };
                let off = (h * 3600 + m * 60) * 1_000_000;
                Some(if c == b'+' { t - off } else { t + off })
            }
            _ => None,
        }
    })();
    fast.or_else(|| {
        DateTime::parse_from_rfc3339(ts).or_else(|_| DateTime::parse_from_rfc3339(&format!("{ts}Z"))).or_else(|_| DateTime::parse_from_str(ts, "%Y-%m-%dT%H:%M:%S%.f%z")).ok().map(|d| d.timestamp_micros())
    })
}

/// How many findings have a timestamp that cannot be read. They are kept, but never joined to anything by time.
pub fn invalid_timestamps(alerts: &[Alert]) -> usize { alerts.par_iter().filter(|a| parse_micros(&a.timestamp).is_none()).count() }

/// One column of strings turned into small integers. Distinct values are collected on all cores, then every row is mapped through a read-only table (also on all cores).
/// With `norm`, values that normalize to the same text share one id (accounts and IPs); the text kept for an id is the normalized form.
fn intern_column<'a, F>(alerts: &'a [Alert], get: F, norm: fn(&str) -> String) -> (Vec<u32>, Vec<String>)
where
    F: Fn(&'a Alert) -> Option<&'a str> + Sync,
{
    let clean = |v: Option<&'a str>| v.map(str::trim).filter(|v| !v.is_empty());
    let mut distinct: Vec<&str> = alerts
        .par_iter()
        .fold(HashSet::new, |mut s, a| {
            if let Some(v) = clean(get(a)) { s.insert(v); }
            s
        })
        .reduce(HashSet::new, |mut a, b| { a.extend(b); a })
        .into_iter()
        .collect();
    distinct.sort_unstable(); // deterministic ids
    let mut canon: HashMap<String, u32> = HashMap::new();
    let mut values: Vec<String> = vec![];
    let mut table: HashMap<&str, u32> = HashMap::with_capacity(distinct.len());
    for raw in distinct {
        let key = norm(raw);
        let id = *canon.entry(key.clone()).or_insert_with(|| { values.push(key); values.len() as u32 - 1 });
        table.insert(raw, id);
    }
    let ids = alerts.par_iter().map(|a| clean(get(a)).map(|v| table[v]).unwrap_or(NONE)).collect();
    (ids, values)
}

struct Dsu {
    parent: Vec<u32>,
    lo: Vec<u32>, // earliest and latest member (row indices; rows are in time order) of each root
    hi: Vec<u32>,
}
impl Dsu {
    fn new(n: usize) -> Self {
        Self { parent: (0..n as u32).collect(), lo: (0..n as u32).collect(), hi: (0..n as u32).collect() }
    }
    fn find(&mut self, mut x: u32) -> u32 {
        while self.parent[x as usize] != x {
            let p = self.parent[x as usize];
            self.parent[x as usize] = self.parent[p as usize]; // path halving
            x = self.parent[x as usize];
        }
        x
    }
    /// Joins the two sets unless that would make one incident longer than `cap` (microseconds). Returns whether they are joined now.
    fn union_capped(&mut self, a: u32, b: u32, rows: &[Row], cap: i64) -> bool {
        let (ra, rb) = (self.find(a), self.find(b));
        if ra == rb { return true; }
        let (lo, hi) = (self.lo[ra as usize].min(self.lo[rb as usize]), self.hi[ra as usize].max(self.hi[rb as usize]));
        if rows[hi as usize].t - rows[lo as usize].t > cap { return false; }
        self.parent[rb as usize] = ra;
        self.lo[ra as usize] = lo;
        self.hi[ra as usize] = hi;
        true
    }
}

fn has_sequence(rows: &[&Row], cfg: &Config) -> bool {
    let mut failures: HashMap<u32, Vec<i64>> = HashMap::new();
    let win = cfg.brute_force_window_secs * 1_000_000;
    for r in rows {
        if r.ip == NONE {
            continue;
        }
        match r.act {
            Act::Failure => failures.entry(r.ip).or_default().push(r.t),
            Act::Success => {
                // failures are appended in chronological order, so those within the window are a suffix: binary search instead of scanning them all
                if let Some(f) = failures.get(&r.ip) {
                    if f.len() - f.partition_point(|&x| x < r.t - win) >= cfg.brute_force_min_failures {
                        return true;
                    }
                }
            }
            Act::Other => {}
        }
    }
    false
}

/// An RFC 3339 timestamp as UTC `YYYY-MM-DDTHH:MM:SS[.ffffff]+00:00` (microseconds only when non-zero, like Python's `isoformat`).
pub fn to_iso_utc(ts: &str) -> String {
    let Some(us) = parse_micros(ts) else { return ts.to_string() };
    let secs = us.div_euclid(1_000_000);
    let frac = us.rem_euclid(1_000_000);
    let d = DateTime::from_timestamp(secs, 0).unwrap_or_default();
    let base = d.format("%Y-%m-%dT%H:%M:%S").to_string();
    if frac == 0 { format!("{base}+00:00") } else { format!("{base}.{frac:06}+00:00") }
}

fn round1(x: f64) -> f64 {
    format!("{x:.1}").parse().unwrap_or(x)
}

/// Group findings into incidents, highest risk first. Uses every core available (set `RAYON_NUM_THREADS` to limit it).
pub fn correlate(alerts: &[Alert], cfg: &Config) -> Vec<Incident> {
    if alerts.is_empty() {
        return vec![];
    }
    let prof = std::env::var_os("CURRU_PROFILE").is_some();
    let mut clock = std::time::Instant::now();
    let mut lap = |name: &str| { if prof { use std::io::Write; let _ = writeln!(std::io::stderr(), "  {name:<22} {:>8.1} ms", clock.elapsed().as_secs_f64() * 1000.0); } clock = std::time::Instant::now(); };

    let stamps: Vec<Option<i64>> = alerts.par_iter().map(|a| parse_micros(&a.timestamp)).collect();
    lap("timestamps");
    let ((ip_col, ip_vals), (user_col, user_vals)) = rayon::join(|| intern_column(alerts, |a| a.ip.as_deref(), norm_ip), || intern_column(alerts, |a| a.user.as_deref(), |s| s.to_lowercase()));
    let ((agent_col, agent_vals), (tech_col, tech_vals)) = rayon::join(|| intern_column(alerts, |a| a.agent.as_deref(), |s| s.to_string()), || intern_column(alerts, |a| a.technique.as_deref(), |s| s.to_string()));
    let (rule_col, _) = intern_column(alerts, |a| a.rule.as_deref(), |s| s.to_string());
    let (event_col, _) = intern_column(alerts, |a| a.event.as_deref(), |s| s.to_string());
    let tac_table: HashMap<&str, u16> = {
        let mut names: Vec<&str> = alerts.par_iter().fold(HashSet::new, |mut s, a| { for t in &a.tactics { s.insert(t.as_str()); } s }).reduce(HashSet::new, |mut a, b| { a.extend(b); a }).into_iter().collect();
        names.sort_unstable();
        names.into_iter().enumerate().map(|(i, n)| (n, i as u16)).collect()
    };
    let mut tac_names = vec![""; tac_table.len()];
    for (n, &i) in &tac_table { tac_names[i as usize] = n; }
    lap("intern columns");

    let mut rows: Vec<Row> = (0..alerts.len())
        .into_par_iter()
        .map(|i| {
            let a = &alerts[i];
            let mut tac = [0u16; 4];
            for (k, t) in a.tactics.iter().take(4).enumerate() { tac[k] = tac_table[t.as_str()]; }
            let act = match a.action.as_deref() {
                Some(x) if FAILURE_ACTIONS.iter().any(|f| f.eq_ignore_ascii_case(x)) => Act::Failure,
                Some(x) if SUCCESS_ACTIONS.iter().any(|f| f.eq_ignore_ascii_case(x)) => Act::Success,
                _ => Act::Other,
            };
            Row { idx: i as u32, t: stamps[i].unwrap_or(i64::MIN), valid: stamps[i].is_some(), rule: rule_col[i], event: event_col[i], ip: ip_col[i], user: user_col[i], agent: agent_col[i], tech: tech_col[i], tac, ntac: if a.tactics.len() > 4 { 255 } else { a.tactics.len() as u8 }, act, score: a.score }
        })
        .collect();
    lap("build rows");
    rows.par_sort_by(|a, b| a.t.cmp(&b.t).then_with(|| alerts[a.idx as usize].id.cmp(&alerts[b.idx as usize].id))); // ties by id: the same findings always give the same incidents and ids, whatever order they arrive in
    lap("sort");
    let window = cfg.window_secs * 1_000_000;
    let mut dsu = Dsu::new(rows.len());

    // per-value flags, computed once per distinct value instead of once per alert
    let shared: HashSet<String> = cfg.shared_ips.iter().map(|v| norm_ip(v)).collect();
    let ip_blocked: Vec<bool> = ip_vals.iter().map(|v| shared.contains(v.as_str()) || !linkable_ip(v, cfg.link_private_ips)).collect();
    let user_blocked: Vec<bool> = user_vals.iter().map(|v| cfg.generic_users.contains(v.as_str())).collect();

    // the two passes touch different tables: run them on two cores and merge afterwards
    let link = |by_ip: bool| -> Vec<(u32, u32, u32)> {
        let mut last = vec![NONE; if by_ip { ip_vals.len() } else { user_vals.len() }];
        let mut pairs = vec![];
        for (i, r) in rows.iter().enumerate() {
            let k = if by_ip { r.ip } else { r.user };
            let blocked = k == NONE || !r.valid || if by_ip { ip_blocked[k as usize] } else { user_blocked[k as usize] || r.act == Act::Failure };
            if blocked { continue; }
            let j = last[k as usize];
            if j != NONE && r.t - rows[j as usize].t <= window { pairs.push((j, i as u32, k)); }
            last[k as usize] = i as u32;
        }
        pairs
    };
    let (by_ip, by_user) = rayon::join(|| link(true), || link(false));
    // oldest link first, so the duration cap cuts an incident where it grew too long rather than wherever the passes happened to meet
    let mut pairs: Vec<(u32, u32, u8, u32)> = by_ip.into_iter().map(|(a, b, k)| (a, b, 0u8, k)).chain(by_user.into_iter().map(|(a, b, k)| (a, b, 1u8, k))).collect();
    pairs.par_sort_unstable_by_key(|&(a, b, kind, _)| (b, a, kind));
    let cap = cfg.max_span_secs.saturating_mul(1_000_000);
    let mut joined: Vec<(u32, u8, u32)> = vec![]; // (a member of the joined set, kind, key)
    for (a, b, kind, key) in pairs { if dsu.union_capped(a, b, &rows, cap) { joined.push((a, kind, key)); } }
    lap("link");

    // components, in order of first member, members in chronological (insertion) order
    let mut slot = vec![NONE; rows.len()];
    let mut groups: Vec<Vec<u32>> = vec![];
    for i in 0..rows.len() as u32 {
        let root = dsu.find(i) as usize;
        if slot[root] == NONE { slot[root] = groups.len() as u32; groups.push(vec![]); }
        groups[slot[root] as usize].push(i);
    }
    let mut group_links: Vec<Vec<(u8, u32)>> = vec![vec![]; groups.len()];
    for (a, kind, key) in joined { let g = slot[dsu.find(a) as usize] as usize; group_links[g].push((kind, key)); }
    if prof { let mut sz: Vec<usize> = groups.iter().map(|g| g.len()).collect(); sz.sort_unstable_by(|a, b| b.cmp(a)); use std::io::Write; let _ = writeln!(std::io::stderr(), "  groups: {} | largest: {:?}", sz.len(), &sz[..sz.len().min(5)]); }
    lap("components");

    let mut out: Vec<Incident> = groups
        .into_par_iter()
        .zip(group_links.into_par_iter())
        .map(|(g, mut link_keys)| {
            let members: Vec<&Row> = g.iter().map(|&i| &rows[i as usize]).collect();
            // the same event seen twice (a webhook and the indexer, a replay) must not add repetition or complete a brute-force sequence. Only a shared original event id
            // proves it: findings carry timestamps to the second, and a real brute force makes several identical-looking attempts per second (a real incident here: 24 failures in 5 s)
            let mut seen_events: HashSet<(u32, u32)> = HashSet::new();
            let uniq: Vec<&Row> = members.iter().copied().filter(|r| r.event == NONE || seen_events.insert((r.rule, r.event))).collect();
            let duplicates = (members.len() - uniq.len()) as u32;
            link_keys.sort_unstable();
            link_keys.dedup();
            let links: Vec<(String, String)> = link_keys.iter().take(20).map(|&(kind, key)| if kind == 0 { ("ip".to_string(), ip_vals[key as usize].clone()) } else { ("cuenta".to_string(), user_vals[key as usize].clone()) }).collect();
            // tactics in order of first appearance, over small integer ids
            let mut seen = vec![false; tac_names.len()];
            let mut order: Vec<u16> = vec![];
            for r in &members {
                let mut take = |t: u16| { if !seen[t as usize] { seen[t as usize] = true; order.push(t); } };
                if r.ntac == 255 { for t in &alerts[r.idx as usize].tactics { take(tac_table[t.as_str()]); } } else { for &t in &r.tac[..r.ntac as usize] { take(t); } }
            }
            let mut tech_pos: HashMap<u32, usize> = HashMap::new();
            let mut techniques: Vec<(u32, u32)> = vec![];
            for r in &uniq {
                if r.tech != NONE {
                    match tech_pos.get(&r.tech) { Some(&p) => techniques[p].1 += 1, None => { tech_pos.insert(r.tech, techniques.len()); techniques.push((r.tech, 1)); } }
                }
            }
            let base = members.iter().map(|r| r.score).fold(f64::MIN, f64::max);
            let extra = STAGE_WEIGHT * order.len().saturating_sub(1) as f64;
            let rep = if uniq.len() > 1 { (2.0 * (uniq.len() as f64).log2()).min(REPETITION_CAP) } else { 0.0 };
            let seq = if has_sequence(&uniq, cfg) { SEQUENCE_BONUS } else { 0.0 };
            let risk = round1((base + extra + rep + seq).clamp(0.0, 100.0));
            let distinct = |f: &dyn Fn(&Row) -> Option<u32>, vals: &[String]| -> Vec<String> {
                let mut ids: Vec<u32> = members.iter().filter_map(|r| f(r)).collect();
                ids.sort_unstable();
                ids.dedup();
                let mut v: Vec<String> = ids.iter().map(|&i| vals[i as usize].clone()).collect();
                v.sort();
                v
            };
            let ip_set = distinct(&|r| (r.ip != NONE).then_some(r.ip), &ip_vals);
            let user_set = distinct(&|r| (r.user != NONE && !user_blocked[r.user as usize]).then_some(r.user), &user_vals);
            let agent_set = distinct(&|r| (r.agent != NONE).then_some(r.agent), &agent_vals);
            let mut h = Sha1::new();
            h.update(alerts[members[0].idx as usize].id.as_bytes());
            let id: String = h.finalize().iter().map(|b| format!("{b:02x}")).collect::<String>()[..10].to_string();
            Incident {
                id,
                risk,
                level: Level::from_risk(risk),
                breakdown: RiskBreakdown { max_severity: round1(base), extra_stages: round1(extra), repetition: round1(rep), sequence: seq },
                findings: members.iter().map(|r| r.idx).collect(),
                tactics_in_order: order.iter().map(|&t| tac_names[t as usize].to_string()).collect(),
                techniques: techniques.iter().map(|&(t, n)| (tech_vals[t as usize].clone(), n)).collect(),
                ips: ip_set,
                users: user_set,
                agents: agent_set,
                from: members.iter().filter(|r| r.valid).map(|r| r.t).min().unwrap_or(0),
                to: members.iter().filter(|r| r.valid).map(|r| r.t).max().unwrap_or(0),
                links,
                duplicates,
            }
        })
        .collect();
    lap("build incidents");
    out.par_sort_by(|a, b| b.risk.partial_cmp(&a.risk).unwrap_or(std::cmp::Ordering::Equal)); // stable
    lap("order by risk");
    out
}
