//! HTTP Basic authentication for the console and API. The password is stored only as an Argon2id hash (`user:hash` in a 0600 file made by `curru passwd`).
//! Verification always runs the full hash even when the user name is wrong (no timing hint), and a client that fails 10 times in a minute is locked out for the rest of it.
use anyhow::{Context, Result};
use argon2::{password_hash::SaltString, Argon2, PasswordHash, PasswordHasher, PasswordVerifier};
use base64::Engine;
use std::{collections::HashMap, net::IpAddr, sync::Mutex, time::{Duration, Instant}};

pub const MAX_FAILURES: u32 = 10;

pub struct Auth { user: String, hash: String, failures: Mutex<HashMap<IpAddr, (Instant, u32)>> }
#[derive(Debug, PartialEq)]
pub enum Verdict { Allowed, Denied, Locked }

fn os_random<const N: usize>() -> Result<[u8; N]> {
    use std::io::Read;
    let mut b = [0u8; N];
    std::fs::File::open("/dev/urandom").context("cannot read /dev/urandom")?.read_exact(&mut b)?;
    Ok(b)
}

pub fn hash_password(password: &str) -> Result<String> {
    let salt = SaltString::encode_b64(&os_random::<16>()?).map_err(|e| anyhow::anyhow!("cannot make a salt: {e}"))?;
    Ok(Argon2::default().hash_password(password.as_bytes(), &salt).map_err(|e| anyhow::anyhow!("cannot hash the password: {e}"))?.to_string())
}

/// A random password of 24 URL-safe characters (18 bytes from the operating system).
pub fn random_password() -> Result<String> {
    Ok(base64::engine::general_purpose::URL_SAFE_NO_PAD.encode(os_random::<18>()?))
}

impl Auth {
    pub fn from_line(line: &str) -> Result<Self> {
        let (user, hash) = line.trim().split_once(':').context("the auth file must contain `user:hash`")?;
        PasswordHash::new(hash).map_err(|e| anyhow::anyhow!("the stored hash is not valid: {e}"))?;
        Ok(Self { user: user.into(), hash: hash.into(), failures: Mutex::new(HashMap::new()) })
    }

    /// The single configured user name (recorded as the author of closed cases).
    pub fn user(&self) -> &str { &self.user }

    /// Checks an `Authorization` header value for a client address.
    pub fn check(&self, header: Option<&str>, ip: IpAddr) -> Verdict {
        {
            let mut f = self.failures.lock().unwrap();
            if let Some((t, n)) = f.get(&ip) { if t.elapsed() < Duration::from_secs(60) && *n >= MAX_FAILURES { return Verdict::Locked } }
            if f.len() > 10_000 { f.retain(|_, (t, _)| t.elapsed() < Duration::from_secs(60)); }
        }
        let creds = header.and_then(|h| h.strip_prefix("Basic ")).and_then(|b| base64::engine::general_purpose::STANDARD.decode(b.trim()).ok()).and_then(|d| String::from_utf8(d).ok());
        let (user, password) = creds.as_deref().and_then(|c| c.split_once(':')).unwrap_or(("", ""));
        let hash_ok = PasswordHash::new(&self.hash).map(|h| Argon2::default().verify_password(password.as_bytes(), &h).is_ok()).unwrap_or(false); // always runs, whatever the user name
        let user_ok = user.len() == self.user.len() && user.bytes().zip(self.user.bytes()).fold(0u8, |a, (x, y)| a | (x ^ y)) == 0;
        if hash_ok && user_ok { self.failures.lock().unwrap().remove(&ip); return Verdict::Allowed }
        let mut f = self.failures.lock().unwrap();
        let e = f.entry(ip).or_insert((Instant::now(), 0));
        if e.0.elapsed() > Duration::from_secs(60) { *e = (Instant::now(), 0); }
        e.1 += 1;
        Verdict::Denied
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn header(user: &str, pw: &str) -> String { format!("Basic {}", base64::engine::general_purpose::STANDARD.encode(format!("{user}:{pw}"))) }

    #[test]
    fn accepts_the_right_credentials_and_nothing_else() {
        let a = Auth::from_line(&format!("analyst:{}", hash_password("correct horse").unwrap())).unwrap();
        let ip: IpAddr = "10.0.0.5".parse().unwrap();
        assert_eq!(a.check(Some(&header("analyst", "correct horse")), ip), Verdict::Allowed);
        assert_eq!(a.check(Some(&header("analyst", "wrong")), ip), Verdict::Denied);
        assert_eq!(a.check(Some(&header("someone", "correct horse")), ip), Verdict::Denied);
        assert_eq!(a.check(None, ip), Verdict::Denied);
        assert_eq!(a.check(Some("Bearer abc"), ip), Verdict::Denied);
        assert_eq!(a.check(Some("Basic !!!not-base64"), ip), Verdict::Denied);
    }

    #[test]
    fn locks_a_client_after_repeated_failures_but_not_others() {
        let a = Auth::from_line(&format!("u:{}", hash_password("pw").unwrap())).unwrap();
        let (bad, other): (IpAddr, IpAddr) = ("192.0.2.1".parse().unwrap(), "192.0.2.2".parse().unwrap());
        for _ in 0..MAX_FAILURES { assert_eq!(a.check(Some(&header("u", "x")), bad), Verdict::Denied); }
        assert_eq!(a.check(Some(&header("u", "pw")), bad), Verdict::Locked, "even the right password is refused during the lockout");
        assert_eq!(a.check(Some(&header("u", "pw")), other), Verdict::Allowed);
    }

    #[test]
    fn rejects_a_malformed_auth_file() {
        assert!(Auth::from_line("no-colon-here").is_err());
        assert!(Auth::from_line("u:not-a-phc-hash").is_err());
    }
}
