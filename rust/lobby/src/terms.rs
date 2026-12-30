//! Terms of service, rules and privacy policy. When their words change, everybody has to accept them again.

use serde_json::{Value, json};
use sha2::{Digest, Sha256};

use crate::config::Config;

const PARTS: [&str; 3] = ["service", "rules", "privacy"];
const LANGUAGES: [&str; 2] = ["en", "de"];

fn own(part: &str, language: &str) -> &'static str {
    match (part, language) {
        ("service", "en") => include_str!("../texts/service_en.md"),
        ("service", _) => include_str!("../texts/service_de.md"),
        ("rules", "en") => include_str!("../texts/rules_en.md"),
        ("rules", _) => include_str!("../texts/rules_de.md"),
        (_, "en") => include_str!("../texts/privacy_en.md"),
        _ => include_str!("../texts/privacy_de.md"),
    }
}

pub struct Terms {
    pub version: String,
    texts: Value,
}

impl Terms {
    /// The operator can put own texts into the folder `texts`, for example `privacy_de.md`.
    pub fn load(config: &Config) -> Self {
        let mut texts = json!({});
        let mut hash = Sha256::new();
        for language in LANGUAGES {
            for part in PARTS {
                let path = config.data.join("texts").join(format!("{part}_{language}.md"));
                let text = std::fs::read_to_string(path).unwrap_or_else(|_| own(part, language).to_string());
                let operator = match (config.operator.as_str(), language) {
                    ("", "en") => "The person who runs this server.",
                    ("", _) => "Wer diesen Server betreibt.",
                    (operator, _) => operator,
                };
                let text = text.replace("\r\n", "\n").replace("{name}", &config.name).replace("{operator}", operator).replace("{history}", &config.history.to_string());
                let text = text.replace("{log_days}", &config.keep_log_days.to_string()).replace("{backups}", &config.backups.to_string());
                hash.update(text.as_bytes());
                texts[language][part] = text.into();
            }
        }
        Self { version: hash.finalize()[..6].iter().map(|b| format!("{b:02x}")).collect(), texts }
    }

    pub fn to_json(&self) -> Value {
        json!({"is": "terms", "version": self.version, "texts": self.texts})
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn terms_change_with_their_words() {
        let one = Terms::load(&Config::default());
        let other = Terms::load(&Config { operator: "Somebody".into(), ..Config::default() });
        assert!(one.version.len() == 12 && one.version != other.version);
        let text = other.to_json().to_string();
        assert!(text.contains("Somebody") && !["{name}", "{operator}", "{history}", "{log_days}", "{backups}"].iter().any(|p| text.contains(p)));
    }
}
