//! One test per audit finding that the engine owns (CORR-001 .. CORR-006). Each fails on the code before the fix.
use curru_core::{correlate, invalid_timestamps, norm_ip, parse_micros, to_iso_utc, Alert, Config};

fn a(id: &str, ts: &str, ip: Option<&str>, user: Option<&str>) -> Alert {
    Alert { id: id.into(), timestamp: ts.into(), ip: ip.map(String::from), user: user.map(String::from), action: None, tactics: vec![], technique: None, score: 40.0, agent: None, rule: Some("r1".into()), event: None }
}
fn fail(id: &str, ts: &str, ip: &str, user: &str) -> Alert { Alert { action: Some("authentication-failure".into()), ..a(id, ts, Some(ip), Some(user)) } }
fn win(h: u32, m: u32, s: u32) -> String { format!("2026-11-27T{h:02}:{m:02}:{s:02}Z") }

// CORR-001: addresses that identify nobody must not join unrelated findings
#[test]
fn loopback_unspecified_linklocal_multicast_never_join() {
    for ip in ["127.0.0.1", "::1", "0.0.0.0", "::", "169.254.10.1", "fe80::1", "224.0.0.251", "ff02::1", "255.255.255.255"] {
        let inc = correlate(&[a("1", &win(10, 0, 0), Some(ip), Some("ana")), a("2", &win(10, 5, 0), Some(ip), Some("luis"))], &Config::default());
        assert_eq!(inc.len(), 2, "{ip} joined two unrelated users");
    }
}
#[test]
fn private_addresses_join_by_default_and_can_be_turned_off() {
    let two = [a("1", &win(10, 0, 0), Some("10.20.0.15"), Some("ana")), a("2", &win(10, 5, 0), Some("10.20.0.15"), Some("luis"))];
    assert_eq!(correlate(&two, &Config::default()).len(), 1);
    assert_eq!(correlate(&two, &Config { link_private_ips: false, ..Config::default() }).len(), 2);
    let public = [a("1", &win(10, 0, 0), Some("203.0.113.9"), Some("ana")), a("2", &win(10, 5, 0), Some("203.0.113.9"), Some("luis"))];
    assert_eq!(correlate(&public, &Config { link_private_ips: false, ..Config::default() }).len(), 1);
}
#[test]
fn a_listed_shared_ip_does_not_join_even_if_spelled_differently() {
    let cfg = Config { shared_ips: ["2001:DB8::1".to_string()].into_iter().collect(), ..Config::default() };
    let inc = correlate(&[a("1", &win(10, 0, 0), Some("2001:db8:0:0:0:0:0:1"), Some("ana")), a("2", &win(10, 5, 0), Some("2001:db8::1"), Some("luis"))], &cfg);
    assert_eq!(inc.len(), 2);
}

// CORR-004: one address, one spelling
#[test]
fn ip_spellings_are_canonical() {
    assert_eq!(norm_ip("::ffff:203.0.113.9"), "203.0.113.9");
    assert_eq!(norm_ip("2001:0DB8:0:0:0:0:0:1"), "2001:db8::1");
    assert_eq!(norm_ip(" fe80::1%eth0 "), "fe80::1");
    assert_eq!(norm_ip("Host-A"), "host-a");
    let inc = correlate(&[a("1", &win(10, 0, 0), Some("::ffff:203.0.113.9"), Some("ana")), a("2", &win(10, 5, 0), Some("203.0.113.9"), Some("luis"))], &Config::default());
    assert_eq!(inc.len(), 1);
    assert_eq!(inc[0].ips, vec!["203.0.113.9"]);
}

// CORR-003: "+0000" is a valid zone; an unreadable date is never "1970"
#[test]
fn offsets_without_a_colon_are_read_and_garbage_is_reported() {
    let z = parse_micros("2026-11-27T10:00:00Z").unwrap();
    assert_eq!(parse_micros("2026-11-27T10:00:00+0000"), Some(z));
    assert_eq!(parse_micros("2026-11-27T10:00:00.250+0000"), Some(z + 250_000));
    assert_eq!(parse_micros("2026-11-27T12:00:00+0200"), Some(z));
    assert_eq!(parse_micros("2026-11-27T05:00:00-05"), Some(z));
    assert_eq!(parse_micros("2026-11-27T12:00:00+02:00"), Some(z));
    assert_eq!(parse_micros("ayer por la tarde"), None);
    assert_eq!(parse_micros(""), None);
    assert_eq!(to_iso_utc("2026-11-27T12:00:00+0200"), "2026-11-27T10:00:00+00:00");
    assert_eq!(to_iso_utc("no es una fecha"), "no es una fecha"); // kept as is, not 1970
    let bad = [a("1", "???", Some("203.0.113.9"), Some("ana")), a("2", "", Some("203.0.113.9"), Some("ana")), a("3", &win(10, 0, 0), Some("203.0.113.9"), Some("ana"))];
    assert_eq!(invalid_timestamps(&bad), 2);
    let inc = correlate(&bad, &Config::default());
    assert_eq!(inc.len(), 3, "findings without a date must not be joined by time");
    assert!(inc.iter().all(|i| i.from == 0 || i.from > 1_000_000_000_000_000));
}

// CORR-005: the same event twice is one event
#[test]
fn duplicates_do_not_inflate_risk_or_complete_a_brute_force() {
    let ev = |mut x: Alert, e: &str| { x.event = Some(e.into()); x };
    let mut v: Vec<Alert> = (0..9).map(|i| ev(fail(&format!("f{i}"), &win(10, 0, i), "203.0.113.9", "ana"), &format!("e{i}"))).collect();
    // the 10th failure is only the 9th seen a second time (other source, other finding id, same original event)
    v.push(ev(fail("f9-dup", &win(10, 0, 8), "203.0.113.9", "ana"), "e8"));
    let mut ok = a("login", &win(10, 1, 0), Some("203.0.113.9"), Some("ana"));
    ok.action = Some("logged-in".into());
    ok.rule = Some("r-ok".into());
    v.push(ok);
    let inc = correlate(&v, &Config::default());
    assert_eq!(inc.len(), 1);
    assert_eq!(inc[0].duplicates, 1);
    assert_eq!(inc[0].breakdown.sequence, 0.0, "9 distinct failures + 1 duplicate is not a brute force");
    // one more distinct failure does complete it
    v.push(ev(fail("f10", &win(10, 0, 30), "203.0.113.9", "ana"), "e10"));
    assert_eq!(correlate(&v, &Config::default())[0].breakdown.sequence, 25.0);
    // the same event id under a different rule is a different finding
    let two = [ev(fail("1", &win(10, 0, 0), "203.0.113.9", "ana"), "e1"), ev(Alert { rule: Some("other".into()), ..fail("2", &win(10, 0, 0), "203.0.113.9", "ana") }, "e1")];
    assert_eq!(correlate(&two, &Config::default())[0].duplicates, 0);
}
#[test]
fn many_attempts_in_one_second_are_not_called_duplicates_without_an_event_id() {
    // 12 failures in 3 seconds, no original event id: a real brute force (this is the shape of the real lab incident), it must still complete the sequence
    let mut v: Vec<Alert> = (0..12).map(|i| fail(&format!("f{i}"), &win(10, 0, i / 4), "203.0.113.9", "ana")).collect();
    let mut ok = a("login", &win(10, 1, 0), Some("203.0.113.9"), Some("ana"));
    ok.action = Some("logged-in".into());
    v.push(ok);
    let inc = correlate(&v, &Config::default());
    assert_eq!((inc[0].duplicates, inc[0].breakdown.sequence), (0, 25.0));
}

// CORR-006: chaining has a ceiling
#[test]
fn an_incident_never_spans_more_than_the_cap() {
    // one finding per day for 30 days, same account: each pair is inside the 24 h window, the chain is a month long
    let v: Vec<Alert> = (1..=30).map(|d| a(&format!("d{d}"), &format!("2026-11-{d:02}T10:00:00Z"), None, Some("ana"))).collect();
    let unlimited = correlate(&v, &Config { max_span_secs: i64::MAX / 2_000_000, ..Config::default() });
    assert_eq!(unlimited.len(), 1);
    let capped = correlate(&v, &Config::default());
    assert!(capped.len() > 1);
    assert!(capped.iter().all(|i| i.to - i.from <= 7 * 24 * 3600 * 1_000_000), "an incident is longer than 7 days");
    assert_eq!(capped.iter().map(|i| i.findings.len()).sum::<usize>(), 30);
}

// CORR-007: the grouping says why
#[test]
fn an_incident_lists_what_joined_it() {
    let v = [a("1", &win(10, 0, 0), Some("203.0.113.9"), Some("ana")), a("2", &win(10, 5, 0), Some("203.0.113.9"), Some("luis")), a("3", &win(10, 6, 0), None, Some("luis"))];
    let inc = correlate(&v, &Config::default());
    assert_eq!(inc.len(), 1);
    assert_eq!(inc[0].links, vec![("ip".to_string(), "203.0.113.9".to_string()), ("cuenta".to_string(), "luis".to_string())]);
}

// ids: the same findings give the same incident and the same id in any arrival order
#[test]
fn ids_do_not_depend_on_arrival_order() {
    let mut v = vec![a("b", &win(10, 0, 0), Some("203.0.113.9"), Some("ana")), a("a", &win(10, 0, 0), Some("203.0.113.9"), Some("ana")), a("c", &win(10, 3, 0), Some("203.0.113.9"), Some("ana"))];
    let first = correlate(&v, &Config::default());
    v.reverse();
    let second = correlate(&v, &Config::default());
    assert_eq!(first[0].id, second[0].id);
}
