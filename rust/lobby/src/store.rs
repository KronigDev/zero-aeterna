//! Everything that has to survive a restart, in one SQLite file. Passwords, recovery codes, stored logins and addresses are only kept as hashes.

use std::path::Path;

use hmac::{Hmac, KeyInit, Mac};
use rusqlite::{Connection, OptionalExtension, Row, params};
use sha2::{Digest, Sha256};

use crate::rating;

pub const PLAYER: u8 = 0;
pub const MODERATOR: u8 = 1;
pub const ADMINISTRATOR: u8 = 2;

const SCHEMA: &str = "
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, lower TEXT NOT NULL UNIQUE, secret TEXT NOT NULL, recovery BLOB NOT NULL, role INTEGER NOT NULL DEFAULT 0,
    created INTEGER NOT NULL, seen INTEGER NOT NULL, terms TEXT NOT NULL, rating INTEGER, highest INTEGER, played INTEGER NOT NULL DEFAULT 0, won INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS accounts_rating ON accounts (rating);
CREATE TABLE IF NOT EXISTS logins (hash BLOB PRIMARY KEY, account INTEGER NOT NULL REFERENCES accounts ON DELETE CASCADE, used INTEGER NOT NULL) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS logins_account ON logins (account);
CREATE TABLE IF NOT EXISTS relations (
    account INTEGER NOT NULL REFERENCES accounts ON DELETE CASCADE, other INTEGER NOT NULL REFERENCES accounts ON DELETE CASCADE, ignored INTEGER NOT NULL, PRIMARY KEY (account, other)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS relations_other ON relations (other);
CREATE TABLE IF NOT EXISTS sanctions (
    id INTEGER PRIMARY KEY AUTOINCREMENT, account INTEGER REFERENCES accounts ON DELETE CASCADE, address BLOB, ban INTEGER NOT NULL, until INTEGER, reason TEXT NOT NULL, by_whom TEXT NOT NULL, since INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS sanctions_account ON sanctions (account);
CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY, started INTEGER NOT NULL, ended INTEGER, seconds INTEGER, map TEXT NOT NULL, facts TEXT NOT NULL,
    winner INTEGER REFERENCES accounts ON DELETE SET NULL, loser INTEGER REFERENCES accounts ON DELETE SET NULL, winner_rating INTEGER, loser_rating INTEGER, winner_change INTEGER, loser_change INTEGER, verdict TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS matches_winner ON matches (winner);
CREATE INDEX IF NOT EXISTS matches_loser ON matches (loser);
CREATE TABLE IF NOT EXISTS undecided (match INTEGER PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS chat (id INTEGER PRIMARY KEY AUTOINCREMENT, line TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS log (id INTEGER PRIMARY KEY AUTOINCREMENT, at INTEGER NOT NULL, who TEXT NOT NULL, what TEXT NOT NULL, whom TEXT NOT NULL, text TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS log_who ON log (who);
CREATE INDEX IF NOT EXISTS log_whom ON log (whom);
CREATE TABLE IF NOT EXISTS facts (name TEXT PRIMARY KEY, value BLOB NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS retired (hash BLOB PRIMARY KEY) WITHOUT ROWID;
PRAGMA user_version = 1;
";
const VERSION: i64 = 1;

pub type Result<T> = rusqlite::Result<T>;
pub use rusqlite::Error;

#[derive(Debug, Clone, PartialEq)]
pub struct Account {
    pub id: i64,
    pub name: String,
    pub lower: String,
    pub secret: String,
    pub role: u8,
    pub created: i64,
    pub seen: i64,
    pub terms: String,
    pub rating: Option<i32>,
    pub highest: Option<i32>,
    pub played: u32,
    pub won: u32,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Sanction {
    pub name: String,
    pub until: Option<i64>,
    pub reason: String,
    pub by: String,
    pub since: i64,
}

#[derive(Debug, Clone)]
pub struct PastMatch {
    pub id: u32,
    pub ended: i64,
    pub seconds: i64,
    pub map: String,
    pub facts: String,
    pub winner: Option<String>,
    pub loser: Option<String>,
    pub winner_change: i32,
    pub loser_change: i32,
}

#[derive(Debug, Clone)]
pub struct LogLine {
    pub at: i64,
    pub who: String,
    pub what: String,
    pub whom: String,
    pub text: String,
}

pub struct RatedSide {
    pub name: String,
    pub before: i32,
    pub change: i32,
}

pub struct Store {
    db: Connection,
    /// Without it nobody can find out which addresses and names the hashes stand for. It lies in a file of its own, so that a copy
    /// of the database alone tells nothing.
    pepper: [u8; 32],
}

/// A new file that only the user of the server may read, or the one that is there.
pub fn secret_file(path: &Path) -> std::io::Result<std::fs::File> {
    let mut options = std::fs::OpenOptions::new();
    options.read(true).write(true).create(true).truncate(false);
    #[cfg(unix)]
    std::os::unix::fs::OpenOptionsExt::mode(&mut options, 0o600);
    options.open(path)
}

fn pepper(path: &Path) -> std::io::Result<[u8; 32]> {
    let mut file = secret_file(path)?;
    let mut text = String::new();
    std::io::Read::read_to_string(&mut file, &mut text)?;
    let text = text.trim();
    if text.is_empty() {
        let mut pepper = [0; 32];
        getrandom::fill(&mut pepper).map_err(std::io::Error::other)?;
        let text: String = pepper.iter().map(|b| format!("{b:02x}")).collect();
        std::io::Write::write_all(&mut file, format!("{text}\n").as_bytes())?;
        return Ok(pepper);
    }
    let mut pepper = [0; 32];
    for (i, byte) in pepper.iter_mut().enumerate() {
        *byte = text.get(2 * i..2 * i + 2).and_then(|t| u8::from_str_radix(t, 16).ok()).filter(|_| text.len() == 64).ok_or_else(|| std::io::Error::other("this is not the secret of a lobby server"))?;
    }
    Ok(pepper)
}

const ACCOUNT: &str = "id, name, lower, secret, role, created, seen, terms, rating, highest, played, won";

fn account(row: &Row) -> Result<Account> {
    Ok(Account {
        id: row.get(0)?,
        name: row.get(1)?,
        lower: row.get(2)?,
        secret: row.get(3)?,
        role: row.get(4)?,
        created: row.get(5)?,
        seen: row.get(6)?,
        terms: row.get(7)?,
        rating: row.get(8)?,
        highest: row.get(9)?,
        played: row.get(10)?,
        won: row.get(11)?,
    })
}

pub fn hash(text: &str) -> [u8; 32] {
    Sha256::digest(text.as_bytes()).into()
}

/// Random letters that nobody can guess.
pub fn random_text(bytes: usize) -> String {
    let mut raw = vec![0u8; bytes];
    getrandom::fill(&mut raw).expect("the system gives random numbers");
    raw.iter().map(|b| format!("{b:02x}")).collect()
}

impl Store {
    pub fn open(path: &Path) -> std::result::Result<Self, String> {
        // The files that belong to the database get the same rights as this one.
        secret_file(path).map_err(|e| format!("cannot open {}: {e}", path.display()))?;
        let db = Connection::open(path).map_err(|e| format!("cannot open {}: {e}", path.display()))?;
        let secret = path.with_file_name("secret.txt");
        let pepper = pepper(&secret).map_err(|e| format!("{}: {e}", secret.display()))?;
        Self::prepare(db, pepper).map_err(|e| format!("{}: {e}", path.display()))
    }

    /// For tests.
    #[doc(hidden)]
    pub fn in_memory() -> Self {
        Self::prepare(Connection::open_in_memory().unwrap(), [7; 32]).unwrap()
    }

    fn prepare(db: Connection, pepper: [u8; 32]) -> std::result::Result<Self, String> {
        let text = |e: rusqlite::Error| e.to_string();
        db.busy_timeout(std::time::Duration::from_secs(5)).map_err(text)?;
        db.execute_batch("PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL; PRAGMA foreign_keys = ON; PRAGMA secure_delete = ON;").map_err(text)?;
        let version: i64 = db.query_row("PRAGMA user_version", [], |r| r.get(0)).map_err(text)?;
        if version > VERSION {
            return Err(format!("the database belongs to a newer version of the server ({version})"));
        }
        db.execute_batch(SCHEMA).map_err(text)?;
        Ok(Self { db, pepper })
    }

    fn peppered(&self, text: &str) -> [u8; 32] {
        let mut mac = Hmac::<Sha256>::new_from_slice(&self.pepper).expect("any length is fine");
        mac.update(text.as_bytes());
        mac.finalize().into_bytes().into()
    }

    /// Changes when another program, such as a command of the operator, has written something.
    pub fn foreign_changes(&self) -> i64 {
        self.db.query_row("PRAGMA data_version", [], |r| r.get(0)).unwrap_or(0)
    }

    // Accounts

    pub fn find(&self, name: &str) -> Result<Option<Account>> {
        self.db.query_row(&format!("SELECT {ACCOUNT} FROM accounts WHERE lower = ?1"), [name.to_lowercase()], account).optional()
    }

    pub fn accounts(&self, part: &str) -> Result<Vec<Account>> {
        let mut query = self.db.prepare(&format!("SELECT {ACCOUNT} FROM accounts WHERE instr(lower, ?1) > 0 ORDER BY lower"))?;
        query.query_map([part.to_lowercase()], account)?.collect()
    }

    /// Whether nobody has or had this name.
    pub fn name_is_free(&self, name: &str) -> Result<bool> {
        let retired: bool = self.db.query_row("SELECT EXISTS (SELECT 1 FROM retired WHERE hash = ?1)", [&self.peppered(&name.to_lowercase())[..]], |r| r.get(0))?;
        Ok(!retired && self.find(name)?.is_none())
    }

    pub fn create(&self, name: &str, secret: &str, recovery: &str, terms: &str, now: i64) -> Result<i64> {
        self.db.execute(
            "INSERT INTO accounts (name, lower, secret, recovery, created, seen, terms) VALUES (?1, ?2, ?3, ?4, ?5, ?5, ?6)",
            params![name, name.to_lowercase(), secret, &hash(recovery)[..], now, terms],
        )?;
        Ok(self.db.last_insert_rowid())
    }

    pub fn seen(&self, id: i64, now: i64) -> Result<()> {
        self.db.execute("UPDATE accounts SET seen = ?2 WHERE id = ?1", params![id, now]).map(|_| ())
    }

    pub fn accept_terms(&self, id: i64, terms: &str) -> Result<()> {
        self.db.execute("UPDATE accounts SET terms = ?2 WHERE id = ?1", params![id, terms]).map(|_| ())
    }

    /// Change the password. All stored logins end.
    pub fn set_secret(&self, id: i64, secret: &str) -> Result<()> {
        self.db.execute("UPDATE accounts SET secret = ?2 WHERE id = ?1", params![id, secret])?;
        self.db.execute("DELETE FROM logins WHERE account = ?1", [id]).map(|_| ())
    }

    pub fn set_recovery(&self, id: i64, recovery: &str) -> Result<()> {
        self.db.execute("UPDATE accounts SET recovery = ?2 WHERE id = ?1", params![id, &hash(recovery)[..]]).map(|_| ())
    }

    pub fn recovery_fits(&self, id: i64, recovery: &str) -> Result<bool> {
        self.db.query_row("SELECT recovery = ?2 FROM accounts WHERE id = ?1", params![id, &hash(recovery)[..]], |r| r.get(0))
    }

    pub fn set_role(&self, id: i64, role: u8) -> Result<()> {
        self.db.execute("UPDATE accounts SET role = ?2 WHERE id = ?1", params![id, role]).map(|_| ())
    }

    /// Forget somebody. Only that the name is used up stays, so that nobody else can pretend to be that person.
    pub fn delete(&self, person: &Account) -> Result<()> {
        self.db.execute("INSERT OR IGNORE INTO retired VALUES (?1)", [&self.peppered(&person.lower)[..]])?;
        self.db.execute("DELETE FROM chat WHERE json_extract(line, '$.from') = ?1", [&person.name])?;
        self.db.execute("DELETE FROM accounts WHERE id = ?1", [person.id]).map(|_| ())
    }

    // Stored logins

    pub fn new_login(&self, id: i64, now: i64) -> Result<String> {
        let token = random_text(32);
        self.db.execute("INSERT INTO logins VALUES (?1, ?2, ?3)", params![&hash(&token)[..], id, now])?;
        // The oldest ones go, so that nobody collects them without end.
        self.db.execute("DELETE FROM logins WHERE account = ?1 AND hash NOT IN (SELECT hash FROM logins WHERE account = ?1 ORDER BY used DESC LIMIT 10)", [id])?;
        Ok(token)
    }

    pub fn use_login(&self, token: &str, now: i64) -> Result<Option<Account>> {
        let hash = hash(token);
        if self.db.execute("UPDATE logins SET used = ?2 WHERE hash = ?1", params![&hash[..], now])? == 0 {
            return Ok(None);
        }
        self.db.query_row(&format!("SELECT {ACCOUNT} FROM accounts WHERE id = (SELECT account FROM logins WHERE hash = ?1)"), [&hash[..]], account).optional()
    }

    pub fn end_login(&self, token: &str) -> Result<()> {
        self.db.execute("DELETE FROM logins WHERE hash = ?1", [&hash(token)[..]]).map(|_| ())
    }

    // Buddies and ignored people

    pub fn relate(&self, id: i64, other: i64, ignored: bool, on: bool) -> Result<()> {
        if on {
            self.db.execute("INSERT OR REPLACE INTO relations VALUES (?1, ?2, ?3)", params![id, other, ignored])
        } else {
            self.db.execute("DELETE FROM relations WHERE account = ?1 AND other = ?2 AND ignored = ?3", params![id, other, ignored])
        }
        .map(|_| ())
    }

    pub fn related(&self, id: i64, ignored: bool) -> Result<Vec<String>> {
        let mut query = self.db.prepare_cached("SELECT name FROM relations JOIN accounts ON accounts.id = other WHERE account = ?1 AND ignored = ?2 ORDER BY lower")?;
        query.query_map(params![id, ignored], |r| r.get(0))?.collect()
    }

    // Bans and muted people

    pub fn punish(&self, id: i64, ban: bool, until: Option<i64>, reason: &str, by: &str, now: i64) -> Result<()> {
        self.pardon(id, ban)?;
        self.db.execute("INSERT INTO sanctions (account, ban, until, reason, by_whom, since) VALUES (?1, ?2, ?3, ?4, ?5, ?6)", params![id, ban, until, reason, by, now]).map(|_| ())
    }

    /// Nobody from this house may come in as long as the ban lasts, but not longer than a month, because the next one with this address is
    /// somebody else. Belongs to the ban of an account and ends with it.
    pub fn ban_house(&self, id: i64, house: &str, until: Option<i64>, reason: &str, by: &str, now: i64) -> Result<()> {
        let month = now + 30 * 86400;
        self.db.execute(
            "INSERT INTO sanctions (account, address, ban, until, reason, by_whom, since) VALUES (?1, ?2, 1, ?3, ?4, ?5, ?6)",
            params![id, &self.peppered(house)[..], until.unwrap_or(month).min(month), reason, by, now],
        ).map(|_| ())
    }

    /// Returns whether there was anything to forgive.
    pub fn pardon(&self, id: i64, ban: bool) -> Result<bool> {
        self.db.execute("DELETE FROM sanctions WHERE account = ?1 AND ban = ?2", params![id, ban]).map(|n| n > 0)
    }

    pub fn sanction(&self, id: i64, ban: bool, now: i64) -> Result<Option<Sanction>> {
        self.db.query_row(
            "SELECT accounts.name, until, reason, by_whom, since FROM sanctions JOIN accounts ON accounts.id = account WHERE account = ?1 AND address IS NULL AND ban = ?2 AND (until IS NULL OR until > ?3)",
            params![id, ban, now], sanction).optional()
    }

    pub fn address_ban(&self, address: &str, now: i64) -> Result<Option<Sanction>> {
        self.db.query_row(
            "SELECT '', until, reason, by_whom, since FROM sanctions WHERE address = ?1 AND ban = 1 AND (until IS NULL OR until > ?2)",
            params![&self.peppered(address)[..], now], sanction).optional()
    }

    pub fn sanctions(&self, ban: bool, now: i64) -> Result<Vec<Sanction>> {
        let mut query = self.db.prepare_cached(
            "SELECT accounts.name, until, reason, by_whom, since FROM sanctions JOIN accounts ON accounts.id = account WHERE address IS NULL AND ban = ?1 AND (until IS NULL OR until > ?2) ORDER BY since DESC")?;
        query.query_map(params![ban, now], sanction)?.collect()
    }

    // Ratings

    pub fn rank(&self, rating: i32) -> Result<u32> {
        self.db.query_row("SELECT COUNT(*) + 1 FROM accounts WHERE rating > ?1", [rating], |r| r.get(0))
    }

    pub fn board(&self, count: usize) -> Result<Vec<Account>> {
        let mut query = self.db.prepare_cached(&format!("SELECT {ACCOUNT} FROM accounts WHERE rating IS NOT NULL ORDER BY rating DESC, won DESC, lower LIMIT ?1"))?;
        query.query_map([count as i64], account)?.collect()
    }

    /// How many rated matches two people have had against each other since a moment.
    pub fn rated_since(&self, one: &str, other: &str, since: i64) -> Result<usize> {
        self.db.query_row(
            "SELECT COUNT(*) FROM matches JOIN accounts w ON w.id = winner JOIN accounts l ON l.id = loser WHERE ended > ?3 AND (w.lower = ?1 AND l.lower = ?2 OR w.lower = ?2 AND l.lower = ?1)",
            params![one, other, since], |r| r.get::<_, i64>(0)).map(|n| n as usize)
    }

    /// Count a rated match for both players, each given with name and civilization. Returns None if one of them has no account any more.
    pub fn rate(&mut self, id: u32, (winner, winner_civ): (&str, &str), (loser, loser_civ): (&str, &str), seconds: i64, now: i64) -> Result<Option<(RatedSide, RatedSide)>> {
        let (Some(first), Some(second)) = (self.find(winner)?, self.find(loser)?) else {
            self.close_match(id, seconds, now, "deleted")?;
            return Ok(None);
        };
        let (own, other) = (first.rating.unwrap_or(rating::FIRST), second.rating.unwrap_or(rating::FIRST));
        let up = rating::change(own, other, first.played, 1);
        let down = rating::change(other, own, second.played, -1);
        let work = self.db.transaction()?;
        for (person, before, change, won) in [(&first, own, up, 1), (&second, other, down, 0)] {
            work.execute(
                "UPDATE accounts SET rating = ?2, highest = MAX(COALESCE(highest, -1), ?2), played = played + 1, won = won + ?3 WHERE id = ?1",
                params![person.id, before + change, won],
            )?;
        }
        work.execute(
            "UPDATE matches SET ended = ?2, seconds = ?3, winner = ?4, loser = ?5, winner_rating = ?6, loser_rating = ?7, winner_change = ?8, loser_change = ?9, verdict = 'rated',
             facts = json_set(facts, '$.winner_civ', ?10, '$.loser_civ', ?11) WHERE id = ?1",
            params![id, now, seconds, first.id, second.id, own + up, other + down, up, down, winner_civ, loser_civ],
        )?;
        work.execute("DELETE FROM undecided WHERE match = ?1", [id])?;
        work.commit()?;
        Ok(Some((RatedSide { name: first.name, before: own, change: up }, RatedSide { name: second.name, before: other, change: down })))
    }

    pub fn begin_match(&self, id: u32, map: &str, facts: &str, data: &str, now: i64) -> Result<()> {
        self.db.execute("INSERT OR REPLACE INTO matches (id, started, map, facts, verdict) VALUES (?1, ?2, ?3, ?4, 'open')", params![id, now, map, facts])?;
        self.keep_undecided(id, data)
    }

    pub fn keep_undecided(&self, id: u32, data: &str) -> Result<()> {
        self.db.execute("INSERT OR REPLACE INTO undecided VALUES (?1, ?2)", params![id, data]).map(|_| ())
    }

    pub fn undecided(&self) -> Result<Vec<(u32, String)>> {
        self.db.prepare("SELECT match, data FROM undecided")?.query_map([], |r| Ok((r.get(0)?, r.get(1)?)))?.collect()
    }

    /// End a match that does not count.
    pub fn close_match(&self, id: u32, seconds: i64, now: i64, verdict: &str) -> Result<()> {
        self.db.execute("UPDATE matches SET ended = ?2, seconds = ?3, verdict = ?4 WHERE id = ?1", params![id, now, seconds, verdict])?;
        self.db.execute("DELETE FROM undecided WHERE match = ?1", [id]).map(|_| ())
    }

    pub fn past_matches(&self, id: i64, count: usize) -> Result<Vec<PastMatch>> {
        let mut query = self.db.prepare_cached(
            "SELECT matches.id, ended, seconds, map, facts, w.name, l.name, winner_change, loser_change FROM matches LEFT JOIN accounts w ON w.id = winner LEFT JOIN accounts l ON l.id = loser
             WHERE verdict = 'rated' AND (winner = ?1 OR loser = ?1) ORDER BY ended DESC, matches.id DESC LIMIT ?2")?;
        query
            .query_map(params![id, count as i64], |r| {
                Ok(PastMatch { id: r.get(0)?, ended: r.get(1)?, seconds: r.get(2)?, map: r.get(3)?, facts: r.get(4)?, winner: r.get(5)?, loser: r.get(6)?, winner_change: r.get(7)?, loser_change: r.get(8)? })
            })?
            .collect()
    }

    /// A number for a new match that no other one has had.
    pub fn next_match(&self) -> Result<u32> {
        let next = self.fact("match")?.and_then(|n| n.parse::<u32>().ok()).unwrap_or(0).wrapping_add(1).max(1);
        self.put_fact("match", &next.to_string())?;
        Ok(next)
    }

    // Chat, log and single facts

    pub fn keep_line(&self, line: &str, most: usize) -> Result<()> {
        self.db.execute("INSERT INTO chat (line) VALUES (?1)", [line])?;
        self.db.execute("DELETE FROM chat WHERE id <= (SELECT MAX(id) FROM chat) - ?1", [most as i64]).map(|_| ())
    }

    pub fn lines(&self) -> Result<Vec<String>> {
        self.db.prepare_cached("SELECT line FROM chat ORDER BY id")?.query_map([], |r| r.get(0))?.collect()
    }

    pub fn forget_lines(&self) -> Result<()> {
        self.db.execute("DELETE FROM chat", []).map(|_| ())
    }

    pub fn log(&self, at: i64, who: &str, what: &str, whom: &str, text: &str) -> Result<()> {
        self.db.execute("INSERT INTO log (at, who, what, whom, text) VALUES (?1, ?2, ?3, ?4, ?5)", params![at, who, what, whom, text]).map(|_| ())
    }

    pub fn log_lines(&self, count: usize) -> Result<Vec<LogLine>> {
        self.db.prepare_cached("SELECT at, who, what, whom, text FROM log ORDER BY id DESC LIMIT ?1")?.query_map([count as i64], log_line)?.collect()
    }

    /// What the log knows about one person.
    pub fn log_about(&self, name: &str, count: usize) -> Result<Vec<LogLine>> {
        self.db.prepare_cached("SELECT at, who, what, whom, text FROM log WHERE who = ?1 OR whom = ?1 ORDER BY id DESC LIMIT ?2")?.query_map(params![name, count as i64], log_line)?.collect()
    }

    /// When the stored logins of somebody were used the last time.
    pub fn login_times(&self, id: i64) -> Result<Vec<i64>> {
        self.db.prepare_cached("SELECT used FROM logins WHERE account = ?1 ORDER BY used DESC")?.query_map([id], |r| r.get(0))?.collect()
    }

    pub fn fact(&self, name: &str) -> Result<Option<String>> {
        self.db.query_row("SELECT value FROM facts WHERE name = ?1", [name], |r| r.get(0)).optional()
    }

    pub fn put_fact(&self, name: &str, value: &str) -> Result<()> {
        self.db.execute("INSERT OR REPLACE INTO facts VALUES (?1, ?2)", [name, value]).map(|_| ())
    }

    /// Throw away what is not needed any more.
    pub fn tidy(&self, now: i64, log_days: i64) -> Result<()> {
        const DAY: i64 = 86400;
        self.db.execute("DELETE FROM sanctions WHERE until <= ?1", [now])?;
        self.db.execute("DELETE FROM log WHERE at < ?1", [now - log_days * DAY])?;
        self.db.execute("DELETE FROM logins WHERE used < ?1", [now - 180 * DAY])?;
        self.db.execute("DELETE FROM matches WHERE verdict NOT IN ('rated', 'open') AND started < ?1", [now - log_days * DAY]).map(|_| ())
    }

    /// Copy the database, also while others use it. The copy only gets its name when it is complete.
    pub fn backup(&self, path: &Path) -> std::result::Result<(), String> {
        let half = path.with_extension("part");
        let text = |e: std::io::Error| format!("{}: {e}", path.display());
        if half.exists() {
            std::fs::remove_file(&half).map_err(text)?;
        }
        secret_file(&half).map_err(text)?;
        self.db.backup("main", &half, None::<fn(rusqlite::backup::Progress)>).map_err(|e| format!("{}: {e}", path.display()))?;
        std::fs::rename(&half, path).map_err(text)
    }
}

fn log_line(row: &Row) -> Result<LogLine> {
    Ok(LogLine { at: row.get(0)?, who: row.get(1)?, what: row.get(2)?, whom: row.get(3)?, text: row.get(4)? })
}

fn sanction(row: &Row) -> Result<Sanction> {
    Ok(Sanction { name: row.get(0)?, until: row.get(1)?, reason: row.get(2)?, by: row.get(3)?, since: row.get(4)? })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn two() -> (Store, i64, i64) {
        let store = Store::in_memory();
        let a = store.create("Perikles", "s1", "code-a", "1", 100).unwrap();
        let b = store.create("aspasia", "s2", "code-b", "1", 100).unwrap();
        (store, a, b)
    }

    #[test]
    fn accounts_are_found_without_looking_at_capitals() {
        let (store, a, _) = two();
        assert_eq!(store.find("PERIKLES").unwrap().unwrap().id, a);
        assert!(!store.name_is_free("pERIKLES").unwrap());
        assert!(store.create("perikles", "x", "y", "1", 1).is_err());
        assert_eq!(store.accounts("AS").unwrap().len(), 1);
    }

    #[test]
    fn stored_logins_end_with_the_password() {
        let (store, a, b) = two();
        let token = store.new_login(a, 5).unwrap();
        let other = store.new_login(b, 5).unwrap();
        assert_eq!(store.use_login(&token, 6).unwrap().unwrap().name, "Perikles");
        store.set_secret(a, "new").unwrap();
        assert!(store.use_login(&token, 7).unwrap().is_none());
        assert!(store.use_login(&other, 7).unwrap().is_some());
        for at in 0..20 {
            store.new_login(b, 10 + at).unwrap();
        }
        assert!(store.use_login(&other, 50).unwrap().is_none());
        assert!(store.recovery_fits(a, "code-a").unwrap() && !store.recovery_fits(a, "code-b").unwrap());
    }

    #[test]
    fn deleted_people_leave_nothing_but_a_used_name() {
        let (mut store, a, b) = two();
        store.relate(b, a, false, true).unwrap();
        store.punish(a, false, None, "spam", "x", 1).unwrap();
        store.keep_line(r#"{"from":"Perikles","text":"hello"}"#, 10).unwrap();
        store.keep_line(r#"{"from":"aspasia","text":"hello"}"#, 10).unwrap();
        store.begin_match(1, "random/mainland", "{}", "{}", 1).unwrap();
        store.rate(1, ("perikles", "athen"), ("aspasia", "rome"), 600, 700).unwrap().unwrap();
        assert_eq!((store.rated_since("aspasia", "perikles", 600).unwrap(), store.rated_since("aspasia", "perikles", 700).unwrap()), (1, 0));
        store.delete(&store.find("Perikles").unwrap().unwrap()).unwrap();
        assert!(store.find("Perikles").unwrap().is_none() && !store.name_is_free("Perikles").unwrap());
        assert!(store.related(b, false).unwrap().is_empty() && store.sanctions(false, 2).unwrap().is_empty());
        assert_eq!(store.lines().unwrap().len(), 1);
        let past = store.past_matches(b, 5).unwrap();
        assert_eq!(past[0].facts, r#"{"winner_civ":"athen","loser_civ":"rome"}"#);
        assert_eq!((past.len(), past[0].winner.clone(), past[0].loser.as_deref()), (1, None, Some("aspasia")));
    }

    #[test]
    fn punishments_end_by_themselves() {
        let (store, a, _) = two();
        store.punish(a, true, Some(100), "rude", "mod", 50).unwrap();
        store.ban_house(a, "1.2.3.4", None, "rude", "mod", 50).unwrap();
        assert_eq!(store.sanction(a, true, 99).unwrap().unwrap().reason, "rude");
        assert!(store.sanction(a, true, 100).unwrap().is_none() && store.sanction(a, false, 60).unwrap().is_none());
        assert!(store.address_ban("1.2.3.4", 1000).unwrap().is_some() && store.address_ban("1.2.3.5", 1000).unwrap().is_none());
        assert_eq!(store.sanctions(true, 60).unwrap().len(), 1);
        assert!(store.pardon(a, true).unwrap() && !store.pardon(a, true).unwrap() && store.address_ban("1.2.3.4", 60).unwrap().is_none());
    }

    #[test]
    fn a_rated_match_counts_for_both() {
        let (mut store, a, b) = two();
        for n in 1..=2 {
            store.begin_match(n, "random/mainland", "{}", "{}", 1).unwrap();
        }
        let (up, down) = store.rate(1, ("Perikles", ""), ("Aspasia", ""), 600, 700).unwrap().unwrap();
        assert_eq!((up.before, up.change, down.before, down.change), (1200, 78, 1200, -78));
        let (first, second) = (store.find("perikles").unwrap().unwrap(), store.find("aspasia").unwrap().unwrap());
        assert_eq!((first.rating, first.highest, first.played, first.won), (Some(1278), Some(1278), 1, 1));
        assert_eq!((second.rating, second.highest, second.played, second.won), (Some(1122), Some(1122), 1, 0));
        assert_eq!((store.rank(1278).unwrap(), store.rank(1122).unwrap()), (1, 2));
        assert_eq!(store.board(100).unwrap().iter().map(|p| p.id).collect::<Vec<_>>(), [a, b]);
        assert_eq!(store.undecided().unwrap().len(), 1);
        store.close_match(2, 0, 900, "disagreement").unwrap();
        assert!(store.undecided().unwrap().is_empty());
        assert_eq!(store.past_matches(a, 9).unwrap().len(), 1);
    }

    #[test]
    fn only_the_newest_lines_stay() {
        let (store, ..) = two();
        for n in 0..30 {
            store.keep_line(&n.to_string(), 10).unwrap();
        }
        assert_eq!(store.lines().unwrap(), (20..30).map(|n| n.to_string()).collect::<Vec<_>>());
        assert_eq!((store.next_match().unwrap(), store.next_match().unwrap()), (1, 2));
    }
}
