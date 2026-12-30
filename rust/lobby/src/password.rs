//! Passwords are only kept as Argon2id hashes. Checking one takes a noticeable while on purpose.

use argon2::password_hash::phc::PasswordHash;
use argon2::{Argon2, PasswordHasher, PasswordVerifier};

/// The hash that is checked when a name does not exist, made from random bytes that nobody knows.
pub const NOBODY: &str = "$argon2id$v=19$m=19456,t=2,p=1$c29tZXRoaW5nIHJhbmRvbQ$Jm0Wq5pM2o1kq8U1r7mCq3m1m0Q2v0pJc1o2b3Q4dDU";

pub fn make(password: &str) -> Result<String, String> {
    let hash: PasswordHash = Argon2::default().hash_password(password.as_bytes()).map_err(|e| e.to_string())?;
    Ok(hash.to_string())
}

pub fn fits(password: &str, hash: &str) -> bool {
    PasswordHash::new(hash).is_ok_and(|hash| Argon2::default().verify_password(password.as_bytes(), &hash).is_ok())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_right_password_fits() {
        let hash = make("correct horse").unwrap();
        assert!(hash.starts_with("$argon2id$") && hash != make("correct horse").unwrap());
        assert!(fits("correct horse", &hash) && !fits("Correct horse", &hash) && !fits("x", "") && !fits("x", NOBODY));
        // The hash for unknown names has to be a real one, or it would be checked faster.
        assert!(PasswordHash::new(NOBODY).is_ok_and(|h| h.salt.is_some() && h.hash.is_some()));
    }
}
