//! What the game and the server say to each other: one JSON object per message. The game says what to `do`, the server says what `is`.

use std::collections::BTreeMap;

use serde::{Deserialize, Serialize};
use serde_json::Value;

use crate::verdict::Outcome;

/// Raised when an older game cannot talk to the server any more.
pub const PROTOCOL: u32 = 1;
/// The longest message of a game.
pub const LONGEST_MESSAGE: usize = 24 * 1024;
pub const LONGEST_LINE: usize = 400;
pub const LONGEST_TITLE: usize = 60;
pub const LONGEST_REASON: usize = 200;
/// The facts of a match go to everybody whenever something changes, so they must not be long.
const LONGEST_FACTS: usize = 6000;
pub const SHORTEST_PASSWORD: usize = 8;
pub const LONGEST_PASSWORD: usize = 128;

#[derive(Debug, Deserialize)]
#[serde(tag = "do", rename_all = "snake_case")]
pub enum Ask {
    /// The first message of every game.
    Hello { protocol: u32, version: String },
    Terms,
    Register { name: String, password: String, terms: String, #[serde(default)] remember: bool },
    Login { name: String, password: String, #[serde(default)] remember: bool },
    /// Come back with a stored login.
    Return { token: String },
    /// Choose a new password with the code that was shown when the account was made.
    Recover { name: String, code: String, password: String },
    Accept { terms: String },
    /// Leave the lobby and forget the stored login.
    Logout { #[serde(default)] token: String },
    Password { old: String, new: String },
    NewCode { password: String },
    Data,
    Delete { password: String },

    State { state: State },
    Say { text: String, #[serde(default)] me: bool },
    Whisper { to: String, text: String },
    Relate { name: String, #[serde(default)] ignored: bool, on: bool },
    Profile { name: String },
    Board,
    Complain { name: String, text: String },

    /// Put a match on the list, or take it up again after the connection broke.
    Host { facts: Box<Facts>, #[serde(default)] locals: Vec<String>, port: u16, #[serde(default)] again: u32 },
    Update { facts: Box<Facts> },
    Unhost,
    Join { id: u32, #[serde(default)] proof: String, #[serde(default)] locals: Vec<String>, port: u16 },
    /// What the host says to somebody who wants to join. No problem means yes.
    Answer { ticket: String, #[serde(default)] problem: String },
    Invite { name: String },
    /// The own game has begun a rated match.
    Begin { id: u32, against: String },
    Resume { id: u32 },
    Report { id: u32, outcome: Outcome, seconds: i64 },

    Kick { name: String, #[serde(default)] reason: String },
    Ban { name: String, #[serde(default)] minutes: Option<i64>, #[serde(default)] reason: String, #[serde(default)] address: bool },
    Unban { name: String },
    Mute { name: String, #[serde(default)] minutes: Option<i64>, #[serde(default)] reason: String },
    Unmute { name: String },
    Remove { line: i64 },
    Unlist { id: u32, #[serde(default)] reason: String },
    Subject { text: String },
    Announce { text: String },
    Sanctions,
    Log,
    Role { name: String, role: u8 },
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum State {
    Online,
    Away,
    Playing,
}

/// A match on the list.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Facts {
    pub title: String,
    pub version: String,
    pub kind: String,
    pub map: String,
    #[serde(default)]
    pub map_title: String,
    pub size: u16,
    #[serde(default)]
    pub conditions: Vec<String>,
    #[serde(default)]
    pub password: bool,
    #[serde(default)]
    pub running: bool,
    #[serde(default)]
    pub rated: bool,
    #[serde(default)]
    pub stored: bool,
    #[serde(default)]
    pub places: Vec<Place>,
    #[serde(default)]
    pub watchers: Vec<String>,
    /// Other settings that somebody might want to know before joining.
    #[serde(default)]
    pub settings: BTreeMap<String, Value>,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Place {
    /// person, computer, open or closed
    pub who: String,
    #[serde(default)]
    pub name: String,
    #[serde(default)]
    pub civ: String,
    #[serde(default)]
    pub team: i8,
    #[serde(default)]
    pub colour: String,
    #[serde(default)]
    pub level: i8,
    #[serde(default)]
    pub behaviour: String,
    #[serde(default)]
    pub here: bool,
    /// won, defeated or nothing
    #[serde(default)]
    pub state: String,
}

impl Facts {
    /// Shorten what is too long and refuse what makes no sense.
    pub fn tidy(mut self) -> Option<Self> {
        self.title = line(&self.title, LONGEST_TITLE);
        for word in [&mut self.version, &mut self.kind] {
            *word = plain(word, 24);
        }
        self.map = line(&self.map, 120);
        self.map_title = line(&self.map_title, 80);
        if self.title.is_empty() || self.map.is_empty() || self.places.len() > 8 || self.conditions.len() > 12 || self.watchers.len() > 64 || self.settings.len() > 32 {
            return None;
        }
        for word in self.conditions.iter_mut().chain(&mut self.watchers) {
            *word = plain(word, 40);
        }
        // People are only known by the names of their accounts.
        self.watchers.retain(|name| name_is_good(name));
        for place in &mut self.places {
            for (word, most) in [(&mut place.who, 12), (&mut place.civ, 24), (&mut place.colour, 12), (&mut place.behaviour, 24), (&mut place.state, 12)] {
                *word = plain(word, most);
            }
            place.name = line(&place.name, 40);
            match place.who.as_str() {
                "person" if name_is_good(&place.name) => {}
                "computer" => {}
                "open" | "closed" => place.name.clear(),
                _ => return None,
            }
        }
        for (name, value) in &mut self.settings {
            if name.len() > 40 || value.is_array() || value.is_object() {
                return None;
            }
            if let Value::String(text) = value {
                *text = line(text, 80);
            }
        }
        serde_json::to_string(&self).is_ok_and(|text| text.len() <= LONGEST_FACTS).then_some(self)
    }

    /// Leave out all words that somebody could have chosen freely, besides the title.
    pub fn hush(&mut self, only_bad: impl Fn(&str) -> bool) {
        let names = self.places.iter_mut().filter(|p| p.who == "computer").map(|p| &mut p.name);
        for word in names.chain([&mut self.map_title]) {
            if only_bad(word) {
                word.clear();
            }
        }
    }

    pub fn people(&self) -> Vec<&str> {
        self.places.iter().filter(|p| p.who == "person").map(|p| p.name.as_str()).collect()
    }
}

/// One line without control characters or invisible signs that turn the direction of writing, and not longer than allowed.
pub fn line(text: &str, most: usize) -> String {
    let clean = |c: &char| !c.is_control() && !matches!(*c, '\u{200b}'..='\u{200f}' | '\u{2028}'..='\u{202e}' | '\u{2060}'..='\u{206f}' | '\u{feff}');
    text.chars().filter(clean).collect::<String>().trim().chars().take(most).collect::<String>().trim_end().to_string()
}

/// A word that only programs read.
fn plain(text: &str, most: usize) -> String {
    text.chars().filter(|c| c.is_ascii_graphic() && !"[]<>\"".contains(*c)).take(most).collect()
}

/// Letters, digits, dots, underscores and hyphens, at least one letter, 3 to 20 characters.
pub fn name_is_good(name: &str) -> bool {
    (3..=20).contains(&name.len()) && name.bytes().all(|b| b.is_ascii_alphanumeric() || matches!(b, b'.' | b'_' | b'-')) && name.bytes().any(|b| b.is_ascii_alphabetic())
}

/// Names that would look as if the server itself or its operator spoke.
pub fn name_is_reserved(name: &str) -> bool {
    let plain: String = name.to_lowercase().chars().filter(char::is_ascii_alphanumeric).collect();
    ["admin", "administrator", "moderator", "operator", "system", "server", "lobby", "zeroaeterna", "support", "root", "everyone", "all"].contains(&plain.as_str())
}

pub fn password_is_good(password: &str) -> bool {
    password.chars().count() >= SHORTEST_PASSWORD && password.len() <= LONGEST_PASSWORD
}

/// Whether a text contains a word that the operator does not want, also if it is written with digits, dots or stretched letters.
pub fn has_bad_word(text: &str, words: &[String]) -> bool {
    if words.is_empty() {
        return false;
    }
    let plain = |t: &str, stretched: bool| -> String {
        let mut made = String::new();
        for c in t.to_lowercase().chars() {
            let c = match c {
                '0' => 'o',
                '1' | '!' | '|' => 'i',
                '3' => 'e',
                '4' | '@' => 'a',
                '5' | '$' => 's',
                '7' => 't',
                c => c,
            };
            if c.is_alphabetic() {
                if !(stretched && made.ends_with(c)) {
                    made.push(c);
                }
            } else if c.is_whitespace() {
                made.push(' ');
            }
        }
        made
    };
    [false, true].into_iter().any(|stretched| {
        // Signs at the end of a word are only signs there, not letters in disguise.
        let said: Vec<String> = text.split_whitespace().map(|w| plain(w.trim_end_matches(|c: char| c.is_ascii_punctuation()), stretched)).filter(|w| !w.is_empty()).collect();
        let said = format!(" {} ", said.join(" "));
        words.iter().any(|word| {
            // A star at the end stands for any ending.
            let (word, open) = word.strip_suffix('*').map_or((word.as_str(), false), |w| (w, true));
            let word = plain(word, stretched);
            !word.is_empty() && said.contains(&if open { format!(" {word}") } else { format!(" {word} ") })
        })
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn names_follow_the_rules() {
        for (name, good) in [("abc", true), ("Per.ik_les-9", true), ("ab", false), ("123", false), ("a b c", false), ("ümlaut", false), ("abcdefghijklmnopqrstu", false), ("[b]x", false)] {
            assert_eq!(name_is_good(name), good, "{name}");
        }
        assert!(name_is_reserved("Ad_min") && name_is_reserved("S.e.r.v.e.r") && !name_is_reserved("Adminius"));
        assert!(!password_is_good("1234567") && password_is_good("äöüäöüäö") && !password_is_good(&"x".repeat(129)));
    }

    #[test]
    fn lines_are_clean() {
        assert_eq!(line("  a\nb\u{202e}c\t  ", 10), "abc");
        assert_eq!(line("äöü xyz", 4), "äöü");
    }

    #[test]
    fn bad_words_are_found_in_disguise() {
        let words = vec!["dummy".to_string(), "silly*".to_string()];
        for (text, bad) in [("You DUMMY!", true), ("d.u.m.m.y", true), ("duuuummy", true), ("dumm1", false), ("dummyish", false), ("si11iness", false), ("$illyness", true), ("a fine day", false)] {
            assert_eq!(has_bad_word(text, &words), bad, "{text}");
        }
    }

    #[test]
    fn matches_are_checked() {
        let good = r#"{"title":"Anna's match","version":"1.1.0","kind":"random","map":"random/mainland","size":256,"places":[{"who":"person","name":"anna"}]}"#;
        let facts: Facts = serde_json::from_str(good).unwrap();
        assert_eq!(facts.clone().tidy().unwrap().people(), ["anna"]);
        assert!(Facts { title: " ".into(), ..facts.clone() }.tidy().is_none());
        assert!(Facts { places: vec![facts.places[0].clone(); 9], ..facts.clone() }.tidy().is_none());
        assert!(Facts { settings: [("a".to_string(), serde_json::json!([1]))].into(), ..facts }.tidy().is_none());
        assert!(serde_json::from_str::<Facts>(&good.replace("size", "sighs")).is_err());
        assert!(matches!(serde_json::from_str(r#"{"do":"report","id":4,"outcome":"won","seconds":3}"#), Ok(Ask::Report { id: 4, outcome: Outcome::Won, seconds: 3 })));
    }
}
