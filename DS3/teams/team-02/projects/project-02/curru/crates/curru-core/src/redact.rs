//! Reversible redaction of sensitive data before text leaves the machine (to an LLM or an embedding service).
//!
//! Every IP, e-mail, MAC, user-directory name and known name becomes a stable tag (`<IP1>`, `<ACCOUNT2>`, `<HOST1>`...) and the answer is
//! restored locally with [`Redactor::restore`]: the provider reasons about the structure without seeing the values, the analyst reads real data.
//! Not covered: free-form secrets in the middle of a sentence, names that were not listed in `known`, and anything the text describes in words.
//! It reduces exposure; it is not anonymization.
use regex::Regex;
use std::collections::HashMap;
use std::sync::OnceLock;

fn re(cell: &'static OnceLock<Regex>, pat: &str) -> &'static Regex {
    cell.get_or_init(|| Regex::new(pat).expect("valid regex"))
}
static IPV4: OnceLock<Regex> = OnceLock::new();
static IPV6: OnceLock<Regex> = OnceLock::new();
static EMAIL: OnceLock<Regex> = OnceLock::new();
static MAC: OnceLock<Regex> = OnceLock::new();
static HOME: OnceLock<Regex> = OnceLock::new();
static URL_CRED: OnceLock<Regex> = OnceLock::new();
static SECRET: OnceLock<Regex> = OnceLock::new();

#[derive(Default)]
pub struct Redactor {
    map: HashMap<String, String>,          // tag -> real value
    inverse: HashMap<(String, String), String>,
    counts: HashMap<String, usize>,
    known: Vec<(String, Vec<String>)>,     // (tag kind, names)
}

impl Redactor {
    pub fn new() -> Self { Self::default() }

    /// `known`: names to hide even though no pattern recognizes them (account and host names of the incident, for example). Names shorter than 3 characters are ignored.
    pub fn with_known(known: Vec<(&str, Vec<String>)>) -> Self {
        Self { known: known.into_iter().map(|(k, v)| (k.to_string(), v.into_iter().filter(|x| x.chars().count() >= 3).collect())).collect(), ..Self::default() }
    }

    fn tag(&mut self, kind: &str, value: &str) -> String {
        let key = (kind.to_string(), value.to_lowercase());
        if let Some(t) = self.inverse.get(&key) { return t.clone(); }
        let n = self.counts.entry(kind.to_string()).or_insert(0);
        *n += 1;
        let tag = format!("<{kind}{n}>");
        self.inverse.insert(key, tag.clone());
        self.map.insert(tag.clone(), value.to_string());
        tag
    }

    pub fn redact(&mut self, text: &str) -> String {
        let mut t = text.to_string();
        let url = re(&URL_CRED, r"(?i)\b([a-z][a-z0-9+.-]*://)([^/\s:@]+):([^/\s@]+)@");
        t = replace_with(url, &t, |c, me| format!("{}{}:<SECRET>@", &c[1], me.tag("ACCOUNT", &c[2])), self);
        let secret = re(&SECRET, r"(?i)\b(pass(?:word|wd)?|contrase[nñ]a|secret|token|api[_-]?key)\s*[=:]\s*(\S+)");
        t = replace_with(secret, &t, |c, _| format!("{}=<SECRET>", &c[1]), self);
        // whole e-mails and MACs first: a known name inside an e-mail must not leave its domain behind (`ana@corp.co` -> `<ACCOUNT1>@corp.co`)
        t = replace_with(re(&EMAIL, r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), &t, |c, me| me.tag("EMAIL", &c[0]), self);
        t = replace_with(re(&MAC, r"\b(?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2}\b"), &t, |c, me| me.tag("MAC", &c[0]), self);
        let known = std::mem::take(&mut self.known);
        for (kind, names) in &known {
            let mut sorted = names.clone();
            sorted.sort_by_key(|n| std::cmp::Reverse(n.len())); // longest first: "svc-backup" before "svc"
            for name in sorted { t = self.replace_known(&t, kind, &name); }
        }
        self.known = known;
        t = replace_with(re(&IPV4, r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"), &t, |c, me| me.tag("IP", &c[0]), self);
        t = replace_with(re(&IPV6, r"\b(?:[0-9a-fA-F]{1,4}:){2,7}[0-9a-fA-F]{1,4}\b"), &t, |c, me| me.tag("IP", &c[0]), self);
        t = replace_with(re(&HOME, r#"(?i)((?:/home/|/Users/|[A-Z]:\\Users\\))([^/\\\s"']+)"#), &t, |c, me| if c[2].starts_with('<') { c[0].to_string() } else { format!("{}{}", &c[1], me.tag("ACCOUNT", &c[2])) }, self); // a name already replaced by a known-name tag stays as it is
        t
    }

    /// Replaces whole-word, case-insensitive occurrences (a word character or `-` next to it means it is part of a longer name).
    fn replace_known(&mut self, text: &str, kind: &str, name: &str) -> String {
        let pat = Regex::new(&format!("(?i){}", regex::escape(name))).expect("escaped name");
        let word = |c: char| c.is_alphanumeric() || c == '_' || c == '-';
        let (mut out, mut last) = (String::new(), 0);
        for m in pat.find_iter(text) {
            let before = text[..m.start()].chars().next_back();
            let after = text[m.end()..].chars().next();
            if before.is_some_and(word) || after.is_some_and(word) { continue; }
            out.push_str(&text[last..m.start()]);
            let tag = self.tag(kind, m.as_str());
            out.push_str(&tag);
            last = m.end();
        }
        out.push_str(&text[last..]);
        out
    }

    /// One pass over the text: every `<KIND123>` is looked up whole, so `<IP11>` is never read as `<IP1>` plus a digit and a restored value is never searched again.
    pub fn restore(&self, text: &str) -> String {
        static TAG: OnceLock<Regex> = OnceLock::new();
        re(&TAG, r"<[A-Z]+\d+>").replace_all(text, |c: &regex::Captures| self.map.get(&c[0]).cloned().unwrap_or_else(|| c[0].to_string())).into_owned()
    }
}

fn replace_with(re: &Regex, text: &str, mut f: impl FnMut(&regex::Captures, &mut Redactor) -> String, me: &mut Redactor) -> String {
    let (mut out, mut last) = (String::new(), 0);
    for c in re.captures_iter(text) {
        let m = c.get(0).unwrap();
        out.push_str(&text[last..m.start()]);
        out.push_str(&f(&c, me));
        last = m.end();
    }
    out.push_str(&text[last..]);
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn redacts_and_restores() {
        let mut r = Redactor::with_known(vec![("ACCOUNT", vec!["svc-backup".into()]), ("HOST", vec!["host-7".into()])]);
        let t = "svc-backup entró desde 203.0.113.9 y 203.0.113.9 de nuevo en host-7; correo ana@corp.co, ruta /home/ana/.ssh, mac aa:bb:cc:dd:ee:ff";
        let o = r.redact(t);
        for leak in ["203.0.113.9", "svc-backup", "host-7", "ana@corp.co", "aa:bb:cc", "/home/ana"] { assert!(!o.contains(leak), "{leak} leaked: {o}"); }
        assert_eq!(o.matches("<IP1>").count(), 2); // same IP, same tag
        assert_eq!(r.restore(&o), t);
    }

    #[test]
    fn secrets_are_not_restored_and_tags_do_not_collide() {
        let mut r = Redactor::new();
        let ips: Vec<String> = (1..12).map(|i| format!("10.0.0.{i}")).collect();
        let o = r.redact(&format!("password=hunter2 y https://u:clave@x.com/a; {}", ips.join(" ")));
        assert!(!o.contains("hunter2") && !o.contains("clave") && o.contains("<SECRET>"));
        assert_eq!(r.restore("<IP11> y <IP1>"), "10.0.0.11 y 10.0.0.1"); // <IP11> must not be clobbered by <IP1>
    }

    #[test]
    fn a_known_name_inside_an_email_or_a_path_leaves_nothing_behind_and_restores_exactly() {
        let mut r = Redactor::with_known(vec![("ACCOUNT", vec!["ana".into(), "svc-backup".into()])]);
        let t = "ana entró; correo ana@corp.co; ruta /home/ana/.ssh y /Users/svc-backup/x";
        let o = r.redact(t);
        for leak in ["ana", "corp.co", "svc-backup"] { assert!(!o.contains(leak), "{leak} leaked: {o}"); }
        assert!(!o.contains("<<") && !o.contains(">>"), "{o}");
        for _ in 0..20 { assert_eq!(r.restore(&o), t); } // restoring never depends on hash order
        assert_eq!(r.restore("<ACCOUNT99> y <IP1>"), "<ACCOUNT99> y <IP1>"); // an unknown tag stays as written
    }

    #[test]
    fn leaves_normal_text_alone_and_respects_word_boundaries() {
        let mut r = Redactor::with_known(vec![("ACCOUNT", vec!["root".into(), "ab".into()])]);
        assert_eq!(r.redact("muchos logins fallidos contra varias cuentas"), "muchos logins fallidos contra varias cuentas");
        let o = r.redact("root y rootkit y pre-root");
        assert!(o.starts_with("<ACCOUNT1> y rootkit"), "{o}"); // rootkit and pre-root are different words
        assert_eq!(r.redact("ab"), "ab"); // names under 3 characters are ignored
    }
}
