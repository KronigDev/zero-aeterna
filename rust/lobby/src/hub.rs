//! The lobby itself. Everything that happens comes in as an event, one after the other, so that nothing here has to wait for anything.

use std::collections::{BTreeMap, HashMap, HashSet, VecDeque};
use std::net::{IpAddr, SocketAddr};
use std::sync::{Arc, Weak};

use serde_json::{Value, json};
use tokio::sync::mpsc;
use tokio_tungstenite::tungstenite::Utf8Bytes;

use crate::config::{Config, private_folder};
use crate::protocol::{Ask, Facts, LONGEST_LINE, LONGEST_PASSWORD, LONGEST_REASON, LONGEST_TITLE, PROTOCOL, State, has_bad_word, line, name_is_good, name_is_reserved, password_is_good};
use crate::store::{ADMINISTRATOR, Account, MODERATOR, PLAYER, Sanction, Store, random_text};
use crate::terms::Terms;
use crate::udp::{Key, Relay, is_private, new_key, text_of};
use crate::verdict::{Rated, Rules, Side, Verdict};

pub type LinkId = u64;

const SECOND: i64 = 1000;
const MINUTE: i64 = 60 * SECOND;
const HOUR: i64 = 60 * MINUTE;
const DAY: i64 = 24 * HOUR;
/// So long a match stays on the list when its host has lost the connection to the lobby.
const GRACE: i64 = 90 * SECOND;
/// So long the host may think about somebody who knocks.
const PATIENCE: i64 = 15 * SECOND;
/// So long the server waits for the outside address of a guest.
const OUTSIDE_WAIT: i64 = 1500;
/// Nobody needs longer to log in. Whoever has done so may read new terms without haste.
const STRANGER_TIME: i64 = 5 * MINUTE;
const READING_TIME: i64 = 20 * MINUTE;
/// So many passwords may wait for being checked.
const MOST_WORK: usize = 200;
/// A match goes on through the server although it has left the list, because its host may come back to the lobby.
const ORPHAN_TIME: i64 = 10 * MINUTE;
/// The last words of a match that is over still have to get through.
const LAST_WORDS: i64 = 5 * SECOND;
/// So long after a match was opened at least one datagram should have come from its game.
const DATAGRAM_WAIT: i64 = 8 * SECOND;
/// Matches through the server at the same time: of one guest, and of one host.
const MOST_AS_GUEST: usize = 4;
const MOST_AS_HOST: usize = 40;
/// From a place where somebody has logged in before, others cannot lock them out.
const KNOWN_HOUSES: usize = 5;
/// So many names somebody may try out in an hour before one is free, or more if the operator allows many accounts.
const MOST_NAMES: usize = 30;
const STRIKES: u32 = 3;
const FIRST_MUTE: i64 = 10;

pub enum Out {
    Text(Utf8Bytes),
    /// The person at the other end has logged in.
    Known,
    Close,
}

pub enum Event {
    Connected { link: LinkId, address: IpAddr, out: mpsc::Sender<Out> },
    Said { link: LinkId, text: String },
    Closed { link: LinkId },
    /// Nothing if nobody waited for it any more.
    Checked { link: LinkId, done: Option<Done> },
    Datagram { key: Key, from: SocketAddr },
    /// The outside address of the network where the server stands.
    Home(Option<IpAddr>),
    Tick,
    Stop,
}

/// Work with passwords takes long on purpose and happens elsewhere.
pub struct Job {
    pub link: LinkId,
    /// Ends with the connection.
    pub alive: Weak<()>,
    /// A password and the hash that it has to fit.
    pub check: Option<(String, String)>,
    /// A new password that needs a hash, if the check was fine.
    pub make: Option<String>,
    pub then: Then,
}

pub struct Done {
    pub fits: bool,
    pub made: String,
    pub then: Then,
}

pub enum Then {
    Login { name: String, remember: bool },
    Register { name: String, remember: bool },
    Password,
    Recover { name: String },
    NewCode,
    Delete,
}

struct No(&'static str);
type Answer = Result<(), No>;

impl From<rusqlite::Error> for No {
    fn from(error: rusqlite::Error) -> Self {
        eprintln!("database: {error}");
        Self("broken")
    }
}

/// So much may be done at once, and so much again after a while.
struct Bucket {
    most: f64,
    per_second: f64,
    left: f64,
    at: i64,
}

impl Bucket {
    fn new(most: f64, per_second: f64, now: i64) -> Self {
        Self { most, per_second, left: most, at: now }
    }

    fn take(&mut self, now: i64) -> bool {
        self.take_many(1.0, now)
    }

    fn take_many(&mut self, many: f64, now: i64) -> bool {
        self.left = (self.left + (now - self.at) as f64 / 1000.0 * self.per_second).min(self.most);
        self.at = now;
        let enough = self.left >= many;
        if enough {
            self.left -= many;
        }
        enough
    }
}

/// What somebody may do in a while. It belongs to the account, so that coming back does not help.
struct Limits {
    chat: Bucket,
    lookups: Bucket,
    joins: Bucket,
    /// How often others are told that the own match or the own state has changed.
    shows: Bucket,
    states: Bucket,
    complaints: Bucket,
    data: Bucket,
    used: i64,
}

impl Limits {
    fn new(now: i64) -> Self {
        Self {
            chat: Bucket::new(6.0, 0.7, now),
            lookups: Bucket::new(20.0, 1.0, now),
            joins: Bucket::new(10.0, 0.25, now),
            shows: Bucket::new(6.0, 0.5, now),
            states: Bucket::new(6.0, 0.2, now),
            complaints: Bucket::new(5.0, 5.0 / 3600.0, now),
            data: Bucket::new(2.0, 1.0 / 60.0, now),
            used: now,
        }
    }
}

/// Somebody who has logged in, but has not accepted the new terms yet.
struct Waiting {
    name: String,
    /// If the password has changed in the meantime, the login is worth nothing.
    secret: String,
    token: Option<String>,
    code: Option<String>,
}

struct Link {
    address: IpAddr,
    alive: Arc<()>,
    out: mpsc::Sender<Out>,
    since: i64,
    greeted: bool,
    /// A password is being checked.
    busy: bool,
    waiting: Option<Waiting>,
    person: Option<String>,
    messages: Bucket,
}

struct Person {
    id: i64,
    name: String,
    /// The hash of the password, to notice when it is changed elsewhere.
    secret: String,
    role: u8,
    rating: Option<i32>,
    state: State,
    link: LinkId,
    /// Until when somebody may not write.
    muted: Option<i64>,
    strikes: u32,
    last_strike: i64,
    /// The others do not know the newest state yet.
    unshown: bool,
}

struct Match {
    host: String,
    facts: Facts,
    key: Key,
    outside: [Option<SocketAddr>; 2],
    locals: Vec<SocketAddr>,
    started: i64,
    away: Option<i64>,
    /// Who says that a rated match has begun, and against whom.
    begun: HashMap<String, String>,
    /// It has been a rated match once and cannot become another one.
    counted: bool,
    /// The others do not know the newest facts yet.
    unshown: bool,
    /// Since when a datagram should have come from its game. None if one has come, or if the host knows that there is none.
    unheard: Option<i64>,
}

/// Two computers whose match goes through this server.
struct Detour {
    number: u64,
    host: String,
    guest: String,
    /// Since when the host has no match on the list.
    alone: Option<i64>,
    /// When it ends in any case.
    ends: Option<i64>,
}

struct Ticket {
    id: u32,
    guest: String,
    key: Key,
    outside: [Option<SocketAddr>; 2],
    locals: Vec<SocketAddr>,
    at: i64,
    admitted: Option<i64>,
}

enum Owner {
    Match(u32),
    Ticket(String),
}

pub struct Hub {
    config: Arc<Config>,
    store: Store,
    terms: Terms,
    relay: Relay,
    /// Milliseconds since 1970.
    pub now: i64,
    /// Passwords that have to be checked.
    pub jobs: Vec<Job>,
    links: HashMap<LinkId, Link>,
    people: BTreeMap<String, Person>,
    matches: BTreeMap<u32, Match>,
    tickets: HashMap<String, Ticket>,
    owners: HashMap<Key, Owner>,
    rated: BTreeMap<u32, Rated>,
    detours: Vec<Detour>,
    limits: HashMap<String, Limits>,
    /// From where people have logged in, and when.
    homes: HashMap<String, Vec<(String, i64)>>,
    /// Passwords that are being checked.
    working: usize,
    /// A datagram has come from somebody, so they can come at all.
    heard_any: bool,
    history: VecDeque<Value>,
    next_line: i64,
    subject: String,
    home: Option<IpAddr>,
    registrations: HashMap<String, Vec<i64>>,
    logins: HashMap<String, Vec<i64>>,
    too_slow: HashSet<LinkId>,
    foreign: i64,
    last_tidy: i64,
}

/// People in the same house share an address; with IPv6 they share the first half of it.
pub fn house(address: IpAddr) -> String {
    match address.to_canonical() {
        IpAddr::V4(a) => a.to_string(),
        IpAddr::V6(a) => a.segments()[..4].iter().map(|s| format!("{s:x}:")).collect(),
    }
}

/// Many houses that may belong to the same person, because some lines get more than one network of IPv6.
pub fn street(address: IpAddr) -> Option<String> {
    match address.to_canonical() {
        IpAddr::V4(_) => None,
        IpAddr::V6(a) => Some(a.segments()[..3].iter().map(|s| format!("{s:x}:")).collect::<String>() + "*"),
    }
}

/// Whether something happens too often. Every try counts.
fn too_often(list: &mut HashMap<String, Vec<i64>>, who: String, most: usize, time: i64, now: i64) -> bool {
    let times = list.entry(who).or_default();
    times.retain(|t| now - t < time);
    if most > 0 && times.len() >= most {
        return true;
    }
    times.push(now);
    false
}

fn addresses(list: &[String], port: u16) -> Vec<SocketAddr> {
    list.iter().take(8).filter_map(|a| a.parse::<IpAddr>().ok()).map(|a| a.to_canonical()).filter(|a| !a.is_unspecified() && !a.is_multicast()).map(|a| SocketAddr::new(a, port)).collect()
}

fn as_seconds(ms: i64) -> i64 {
    ms / SECOND
}

fn sanction_json(s: &Sanction) -> Value {
    json!({"name": s.name, "until": s.until, "reason": s.reason, "by": s.by, "since": s.since})
}

impl Hub {
    pub fn new(config: Arc<Config>, store: Store, terms: Terms, relay: Relay, now: i64) -> Result<Self, String> {
        let text = |e: rusqlite::Error| e.to_string();
        let history: VecDeque<Value> = store.lines().map_err(text)?.iter().filter_map(|l| serde_json::from_str(l).ok()).collect();
        let rated = store.undecided().map_err(text)?.into_iter().filter_map(|(id, data)| Some((id, serde_json::from_str(&data).ok()?))).collect();
        let mut hub = Self {
            subject: store.fact("subject").map_err(text)?.unwrap_or_default(),
            next_line: history.iter().filter_map(|l| l["line"].as_i64()).max().unwrap_or(0) + 1,
            foreign: store.foreign_changes(),
            config,
            store,
            terms,
            relay,
            now,
            history,
            rated,
            jobs: Vec::new(),
            detours: Vec::new(),
            limits: HashMap::new(),
            homes: HashMap::new(),
            working: 0,
            heard_any: false,
            links: HashMap::new(),
            people: BTreeMap::new(),
            matches: BTreeMap::new(),
            tickets: HashMap::new(),
            owners: HashMap::new(),
            home: None,
            registrations: HashMap::new(),
            logins: HashMap::new(),
            too_slow: HashSet::new(),
            last_tidy: 0,
        };
        // Matches of before the restart are not on the list any more, and nobody is here.
        for rated in hub.rated.values_mut() {
            rated.closed.get_or_insert(as_seconds(now));
            for side in &mut rated.sides {
                side.gone = Some(as_seconds(now));
            }
        }
        Ok(hub)
    }

    pub fn handle(&mut self, event: Event) {
        match event {
            Event::Connected { link, address, out } => {
                let now = self.now;
                self.links.insert(link, Link {
                    address,
                    alive: Arc::new(()),
                    out,
                    since: now,
                    greeted: false,
                    busy: false,
                    waiting: None,
                    person: None,
                    messages: Bucket::new(80.0, 15.0, now),
                });
                self.send(link, &json!({
                    "is": "hello", "protocol": PROTOCOL, "name": self.config.name, "operator": self.config.operator, "registration": self.config.registration,
                    "terms": self.terms.version, "udp": {"host": self.config.udp_host, "port": self.config.udp_port()}, "relay": self.config.relay, "people": self.people.len(), "matches": self.matches.len(),
                }));
            }
            Event::Said { link, text } => self.on_text(link, &text),
            Event::Closed { link } => self.leave(link),
            Event::Checked { link, done } => {
                self.working = self.working.saturating_sub(1);
                if let Some(l) = self.links.get_mut(&link) {
                    l.busy = false;
                    if let Err(no) = done.ok_or(No("broken")).and_then(|done| self.on_checked(link, done)) {
                        self.refuse(link, "login", no.0);
                    }
                }
            }
            Event::Datagram { key, from } => self.on_datagram(&key, from),
            Event::Home(address) => self.home = address,
            Event::Tick => self.tick(),
            Event::Stop => {
                let all: Vec<LinkId> = self.links.keys().copied().collect();
                for link in all {
                    self.end(link, "restart", &json!({}));
                }
            }
        }
        // Whoever cannot follow is cut off, or the messages would pile up.
        for link in std::mem::take(&mut self.too_slow) {
            self.leave(link);
        }
    }

    // Sending

    fn send_bytes(&mut self, link: LinkId, bytes: Utf8Bytes) {
        if let Some(l) = self.links.get(&link)
            && l.out.try_send(Out::Text(bytes)).is_err()
        {
            self.too_slow.insert(link);
        }
    }

    fn send(&mut self, link: LinkId, message: &Value) {
        self.send_bytes(link, message.to_string().into());
    }

    fn send_to(&mut self, name: &str, message: &Value) {
        if let Some(link) = self.people.get(name).map(|p| p.link) {
            self.send(link, message);
        }
    }

    fn tell_all(&mut self, message: &Value) {
        let bytes: Utf8Bytes = message.to_string().into();
        let all: Vec<LinkId> = self.people.values().map(|p| p.link).collect();
        for link in all {
            self.send_bytes(link, bytes.clone());
        }
    }

    fn tell_moderators(&mut self, message: &Value) {
        let bytes: Utf8Bytes = message.to_string().into();
        let all: Vec<LinkId> = self.people.values().filter(|p| p.role >= MODERATOR).map(|p| p.link).collect();
        for link in all {
            self.send_bytes(link, bytes.clone());
        }
    }

    fn refuse(&mut self, link: LinkId, to: &str, why: &str) {
        self.send(link, &json!({"is": "no", "to": to, "why": why}));
    }

    /// Say why and close the connection.
    fn end(&mut self, link: LinkId, why: &str, more: &Value) {
        let mut message = json!({"is": "out", "why": why});
        for (name, value) in more.as_object().into_iter().flatten() {
            message[name] = value.clone();
        }
        self.send(link, &message);
        if let Some(l) = self.links.get(&link) {
            let _ = l.out.try_send(Out::Close);
        }
        self.leave(link);
    }

    /// Something that everybody in the lobby should read.
    fn event(&mut self, what: &str, name: &str, by: &str, text: &str) {
        self.tell_all(&json!({"is": "event", "what": what, "name": name, "by": by, "text": text}));
    }

    fn log(&self, who: &str, what: &str, whom: &str, text: &str) {
        if let Err(error) = self.store.log(as_seconds(self.now), who, what, whom, text) {
            eprintln!("database: {error}");
        }
    }

    // Messages

    fn on_text(&mut self, link: LinkId, text: &str) {
        let now = self.now;
        let Some(l) = self.links.get_mut(&link) else { return };
        if !l.messages.take(now) {
            self.end(link, "flood", &json!({}));
            return;
        }
        let Ok(message) = serde_json::from_str::<Value>(text) else {
            self.refuse(link, "", "nonsense");
            return;
        };
        let what = message["do"].as_str().unwrap_or_default().to_string();
        let answer = match serde_json::from_value::<Ask>(message) {
            Ok(ask) => self.on_ask(link, ask),
            Err(_) => Err(No("nonsense")),
        };
        if let Err(no) = answer {
            self.refuse(link, &what, no.0);
        }
    }

    /// The longest thing that the server sends to strangers, so it counts as many messages.
    fn send_terms(&mut self, link: LinkId) -> Answer {
        let now = self.now;
        if !self.links.get_mut(&link).is_some_and(|l| l.messages.take_many(15.0, now)) {
            return Err(No("fast"));
        }
        let terms = self.terms.to_json();
        self.send(link, &terms);
        Ok(())
    }

    fn on_ask(&mut self, link: LinkId, ask: Ask) -> Answer {
        let l = self.links.get_mut(&link).ok_or(No("gone"))?;
        if !l.greeted {
            let Ask::Hello { protocol, version } = ask else { return Err(No("nonsense")) };
            if protocol != PROTOCOL {
                let version = line(&version, 24);
                self.end(link, "protocol", &json!({"version": version}));
                return Ok(());
            }
            l.greeted = true;
            return Ok(());
        }
        if let Some(name) = l.person.clone() {
            return self.on_person(link, &name, ask);
        }
        let address = l.address;
        match ask {
            Ask::Terms => self.send_terms(link),
            Ask::Accept { terms } if l.waiting.is_some() => {
                if terms != self.terms.version {
                    return Err(No("terms"));
                }
                let Some(waiting) = l.waiting.take() else { return Ok(()) };
                // Much may have happened to the account while the terms were being read.
                let mut account = self.store.find(&waiting.name)?.filter(|a| a.secret == waiting.secret).ok_or(No("login"))?;
                self.store.accept_terms(account.id, &terms)?;
                account.terms = terms;
                self.enter(link, account, waiting.token, waiting.code)
            }
            _ if l.busy || l.waiting.is_some() => Err(No("busy")),
            Ask::Register { name, password, terms, remember } => {
                if !self.config.registration {
                    return Err(No("closed"));
                }
                if terms != self.terms.version {
                    return Err(No("terms"));
                }
                if !name_is_good(&name) {
                    return Err(No("name"));
                }
                // Otherwise somebody could try out quickly which names exist.
                if self.config.registrations_per_hour > 0 && too_often(&mut self.registrations, format!("try {}", house(address)), MOST_NAMES.max(self.config.registrations_per_hour * 10), HOUR, self.now) {
                    return Err(No("too_many_accounts"));
                }
                if name_is_reserved(&name) || has_bad_word(&name, &self.config.words) || !self.store.name_is_free(&name)? {
                    return Err(No("taken"));
                }
                if !password_is_good(&password) || password.to_lowercase() == name.to_lowercase() {
                    return Err(No("weak"));
                }
                if self.store.address_ban(&house(address), as_seconds(self.now))?.is_some() {
                    return Err(No("banned"));
                }
                if too_often(&mut self.registrations, house(address), self.config.registrations_per_hour, HOUR, self.now) {
                    return Err(No("too_many_accounts"));
                }
                self.work(link, None, Some(password), Then::Register { name, remember })
            }
            Ask::Login { name, password, remember } => {
                if !name_is_good(&name) || password.len() > LONGEST_PASSWORD {
                    return Err(No("wrong"));
                }
                self.limit_logins(address, &name)?;
                // An unknown name takes as long as a wrong password, so that nobody finds out who has an account.
                let secret = self.store.find(&name)?.map_or_else(|| crate::password::NOBODY.to_string(), |a| a.secret);
                self.work(link, Some((password, secret)), None, Then::Login { name, remember })
            }
            Ask::Return { token } => {
                self.limit_logins(address, "")?;
                match self.store.use_login(&token, as_seconds(self.now))? {
                    Some(account) => self.enter(link, account, None, None),
                    None => Err(No("token")),
                }
            }
            Ask::Recover { name, code, password } => {
                if !name_is_good(&name) {
                    return Err(No("code"));
                }
                self.limit_logins(address, &name)?;
                if !password_is_good(&password) || password.to_lowercase() == name.to_lowercase() {
                    return Err(No("weak"));
                }
                let account = self.store.find(&name)?.ok_or(No("code"))?;
                if !self.store.recovery_fits(account.id, &code_of(&code))? {
                    return Err(No("code"));
                }
                // Whoever is banned keeps the old code.
                if let Some(ban) = self.ban_of(&account, address)? {
                    self.end(link, "banned", &json!({"until": ban.until, "text": ban.reason, "by": ban.by}));
                    return Ok(());
                }
                self.work(link, None, Some(password), Then::Recover { name })
            }
            Ask::Logout { token } => {
                self.store.end_login(&token)?;
                Ok(())
            }
            _ => Err(No("login")),
        }
    }

    fn limit_logins(&mut self, address: IpAddr, name: &str) -> Answer {
        let (most, now, lower, house) = (self.config.logins_per_minute, self.now, name.to_lowercase(), house(address));
        let known = self.homes.get(&lower).is_some_and(|all| all.iter().any(|(h, _)| *h == house));
        let mut often = |who: String, most: usize, time: i64| too_often(&mut self.logins, who, most, time, now);
        if often(house.clone(), most, MINUTE) || street(address).is_some_and(|street| often(street, most * 10, MINUTE)) {
            return Err(No("too_many_logins"));
        }
        // Each house has its own tries for a name, so that nobody can lock somebody else out. Only if very many houses try the same
        // name it is closed for all where this person has not been before. Stored logins still work then.
        if !name.is_empty() && (often(format!("@{lower} {house}"), most * 3, 10 * MINUTE) || !known && often(format!("@{lower}"), most * 30, 10 * MINUTE)) {
            return Err(No("too_many_logins"));
        }
        Ok(())
    }

    fn work(&mut self, link: LinkId, check: Option<(String, String)>, make: Option<String>, then: Then) -> Answer {
        if self.working >= MOST_WORK {
            return Err(No("busy"));
        }
        if let Some(l) = self.links.get_mut(&link) {
            l.busy = true;
            self.working += 1;
            self.jobs.push(Job { link, alive: Arc::downgrade(&l.alive), check, make, then });
        }
        Ok(())
    }

    fn on_checked(&mut self, link: LinkId, done: Done) -> Answer {
        let now = as_seconds(self.now);
        let me = self.links.get(&link).and_then(|l| l.person.clone());
        match done.then {
            Then::Login { name, remember } => {
                let account = self.store.find(&name)?.filter(|_| done.fits).ok_or(No("wrong"))?;
                let token = if remember { Some(self.store.new_login(account.id, now)?) } else { None };
                self.enter(link, account, token, None)
            }
            Then::Register { name, remember } => {
                // Somebody else may have been faster.
                if !self.store.name_is_free(&name)? {
                    return Err(No("taken"));
                }
                let code = new_code();
                let id = self.store.create(&name, &done.made, &code_of(&code), &self.terms.version, now)?;
                let token = if remember { Some(self.store.new_login(id, now)?) } else { None };
                let account = self.store.find(&name)?.ok_or(No("broken"))?;
                self.enter(link, account, token, Some(code))
            }
            Then::Recover { name } => {
                let id = self.store.find(&name)?.ok_or(No("code"))?.id;
                self.store.set_secret(id, &done.made)?;
                let account = self.store.find(&name)?.ok_or(No("broken"))?;
                let code = new_code();
                self.store.set_recovery(account.id, &code_of(&code))?;
                self.enter(link, account, None, Some(code))
            }
            Then::Password | Then::NewCode | Then::Delete if !done.fits => {
                self.refuse(link, "account", "wrong");
                Ok(())
            }
            Then::Password => {
                let id = self.id_of(me.as_deref())?;
                self.store.set_secret(id, &done.made)?;
                if let Some(person) = me.and_then(|m| self.people.get_mut(&m)) {
                    person.secret = done.made;
                }
                let token = self.store.new_login(id, now)?;
                self.send(link, &json!({"is": "account", "what": "password", "token": token}));
                Ok(())
            }
            Then::NewCode => {
                let id = self.id_of(me.as_deref())?;
                let code = new_code();
                self.store.set_recovery(id, &code_of(&code))?;
                self.send(link, &json!({"is": "account", "what": "code", "code": code}));
                Ok(())
            }
            Then::Delete => {
                let name = me.ok_or(No("login"))?;
                let account = self.store.find(&name)?.ok_or(No("broken"))?;
                self.store.delete(&account)?;
                self.look_at_lines()?;
                self.end_detours(|d| d.host == name || d.guest == name);
                self.end(link, "deleted", &json!({}));
                Ok(())
            }
        }
    }

    fn id_of(&self, name: Option<&str>) -> Result<i64, No> {
        name.and_then(|n| self.people.get(n)).map(|p| p.id).ok_or(No("login"))
    }

    // Coming and going

    fn ban_of(&self, account: &Account, address: IpAddr) -> Result<Option<Sanction>, No> {
        let now = as_seconds(self.now);
        let ban = self.store.sanction(account.id, true, now)?;
        Ok(if ban.is_none() && account.role < MODERATOR { self.store.address_ban(&house(address), now)? } else { ban })
    }

    /// Somebody has proved who they are.
    fn enter(&mut self, link: LinkId, account: Account, token: Option<String>, code: Option<String>) -> Answer {
        let now = as_seconds(self.now);
        let address = self.links.get(&link).ok_or(No("gone"))?.address;
        if let Some(ban) = self.ban_of(&account, address)? {
            self.end(link, "banned", &json!({"until": ban.until, "text": ban.reason, "by": ban.by}));
            return Ok(());
        }
        if account.terms != self.terms.version {
            let version = self.terms.version.clone();
            if let Some(l) = self.links.get_mut(&link) {
                l.waiting = Some(Waiting { name: account.lower, secret: account.secret, token, code });
            }
            self.send(link, &json!({"is": "terms_needed", "version": version}));
            return Ok(());
        }
        self.store.seen(account.id, now)?;
        let (time, house) = (self.now, house(address));
        let homes = self.homes.entry(account.lower.clone()).or_default();
        homes.retain(|(h, _)| *h != house);
        homes.insert(0, (house, time));
        homes.truncate(KNOWN_HOUSES);
        let muted = self.store.sanction(account.id, false, now)?;
        // Whoever logs in twice stays only at the new place.
        let before = self.people.remove(&account.lower);
        if let Some(before) = &before {
            let old = before.link;
            if let Some(l) = self.links.get_mut(&old) {
                l.person = None;
            }
            self.end(old, "elsewhere", &json!({}));
        }
        let person = Person {
            id: account.id,
            name: account.name.clone(),
            secret: account.secret,
            role: account.role,
            rating: account.rating,
            state: before.as_ref().map_or(State::Online, |p| p.state),
            link,
            muted: muted.as_ref().map(|m| m.until.map_or(i64::MAX, |u| u * SECOND)),
            strikes: before.as_ref().map_or(0, |p| p.strikes),
            last_strike: before.as_ref().map_or(0, |p| p.last_strike),
            unshown: false,
        };
        let shown = person_json(&person);
        self.people.insert(account.lower.clone(), person);
        if let Some(l) = self.links.get_mut(&link) {
            l.person = Some(account.lower.clone());
            let _ = l.out.try_send(Out::Known);
        }
        for rated in self.rated.values_mut() {
            rated.came(&account.lower, now);
        }
        let welcome = json!({
            "is": "in", "name": account.name, "role": account.role, "rating": account.rating, "token": token, "code": code, "time": now, "subject": self.subject,
            "muted": muted.as_ref().map(sanction_json), "buddies": self.store.related(account.id, false)?, "ignored": self.store.related(account.id, true)?,
            "people": self.people.values().map(person_json).collect::<Vec<_>>(),
            "matches": self.matches.iter().map(|(id, m)| match_json(*id, m, &self.people)).collect::<Vec<_>>(),
            "history": self.history,
            // Rated matches that are still open, so that the game can say what has become of them.
            "open": self.rated.iter().filter(|(_, r)| r.sides.iter().any(|s| s.name == account.lower)).map(|(id, _)| *id).collect::<Vec<_>>(),
        });
        self.send(link, &welcome);
        let known = before.is_some();
        self.tell_all(&json!({"is": "person", "person": shown, "new": !known}));
        Ok(())
    }

    /// The connection is gone.
    fn leave(&mut self, link: LinkId) {
        let Some(l) = self.links.remove(&link) else { return };
        let Some(lower) = l.person else { return };
        if self.people.get(&lower).is_none_or(|p| p.link != link) {
            return;
        }
        let Some(person) = self.people.remove(&lower) else { return };
        for m in self.matches.values_mut().filter(|m| m.host == lower) {
            m.away = Some(self.now);
        }
        for side in self.rated.values_mut().filter_map(|r| r.side(&lower)) {
            side.gone = Some(as_seconds(self.now));
        }
        self.tell_all(&json!({"is": "gone", "name": person.name}));
    }

    fn show_person(&mut self, lower: &str) {
        if let Some(shown) = self.people.get(lower).map(person_json) {
            self.tell_all(&json!({"is": "person", "person": shown}));
        }
    }

    // What people do in the lobby

    fn on_person(&mut self, link: LinkId, me: &str, ask: Ask) -> Answer {
        let now = self.now;
        let Some(person) = self.people.get_mut(me) else { return Err(No("login")) };
        let (id, role, own_name) = (person.id, person.role, person.name.clone());
        match ask {
            Ask::State { state } => {
                if person.state != state {
                    person.state = state;
                    person.unshown = true;
                    self.show_news(me);
                }
                Ok(())
            }
            Ask::Say { text, me: act } => {
                let text = self.may_write(me, &text)?;
                let said = json!({"line": self.next_line, "at": as_seconds(now), "from": own_name, "text": text, "me": act});
                self.next_line += 1;
                self.keep_line(&said)?;
                self.tell_all(&with(said, "is", "said"));
                Ok(())
            }
            Ask::Whisper { to, text } => {
                let (to, _) = self.present(&to)?;
                if to == me {
                    return Err(No("self"));
                }
                let text = self.may_write(me, &text)?;
                let message = json!({"is": "whisper", "at": as_seconds(now), "from": own_name, "to": self.people[&to].name, "text": text});
                self.send(link, &message);
                if !self.ignores(&to, &own_name)? {
                    self.send_to(&to, &message);
                }
                Ok(())
            }
            Ask::Relate { name, ignored, on } => {
                let other = self.store.find(&name)?.ok_or(No("unknown"))?;
                if other.id == id {
                    return Err(No("self"));
                }
                if on && self.store.related(id, ignored)?.len() >= 500 {
                    return Err(No("too_many"));
                }
                self.store.relate(id, other.id, ignored, on)?;
                let lists = json!({"is": "related", "buddies": self.store.related(id, false)?, "ignored": self.store.related(id, true)?});
                self.send(link, &lists);
                Ok(())
            }
            Ask::Profile { name } => {
                self.look_up(me)?;
                let account = self.store.find(&name)?.ok_or(No("unknown"))?;
                let profile = self.profile(&account, 20)?;
                self.send(link, &profile);
                Ok(())
            }
            Ask::Board => {
                self.look_up(me)?;
                let best = self.store.board(100)?;
                let mut list = Vec::with_capacity(best.len());
                for (i, p) in best.iter().enumerate() {
                    // Whoever has the same rating shares the rank.
                    let rank = best[..i].iter().position(|o| o.rating == p.rating).unwrap_or(i) + 1;
                    list.push(json!({"rank": rank, "name": p.name, "rating": p.rating, "highest": p.highest, "played": p.played, "won": p.won}));
                }
                self.send(link, &json!({"is": "board", "list": list}));
                Ok(())
            }
            Ask::Complain { name, text } => {
                let whom = self.store.find(&name)?.ok_or(No("unknown"))?.name;
                let text = line(&text, LONGEST_LINE);
                if text.is_empty() {
                    return Err(No("empty"));
                }
                if !self.may(me, |l| &mut l.complaints) {
                    return Err(No("fast"));
                }
                self.log(&own_name, "complaint", &whom, &text);
                self.tell_moderators(&json!({"is": "complaint", "at": as_seconds(now), "by": own_name, "name": whom, "text": text}));
                self.send(link, &json!({"is": "done", "what": "complain", "name": whom}));
                Ok(())
            }
            Ask::Password { old, new } => {
                if !password_is_good(&new) || new.to_lowercase() == me {
                    return Err(No("weak"));
                }
                self.check_own(link, me, old, Some(new), Then::Password)
            }
            Ask::NewCode { password } => self.check_own(link, me, password, None, Then::NewCode),
            Ask::Delete { password } => self.check_own(link, me, password, None, Then::Delete),
            Ask::Data => {
                if !self.may(me, |l| &mut l.data) {
                    return Err(No("fast"));
                }
                let data = self.everything_about(me)?;
                self.send(link, &json!({"is": "data", "data": data}));
                Ok(())
            }
            Ask::Logout { token } => {
                self.store.end_login(&token)?;
                self.end(link, "logout", &json!({}));
                Ok(())
            }
            Ask::Host { facts, locals, port, again } => self.host(link, me, *facts, &locals, port, again),
            Ask::Update { facts } => self.update(me, *facts),
            Ask::Unhost => {
                if let Some(id) = self.match_of(me) {
                    self.close_match(id);
                }
                self.finish_detours(me);
                Ok(())
            }
            Ask::Join { id, proof, locals, port } => self.join(link, me, id, &proof, &locals, port),
            Ask::Answer { ticket, problem } => self.answer(me, &ticket, &problem),
            Ask::Invite { name } => {
                let (to, _) = self.present(&name)?;
                let sits_in = |m: &Match| m.host == me || m.facts.people().iter().chain(&m.facts.watchers.iter().map(String::as_str).collect::<Vec<_>>()).any(|p| p.to_lowercase() == me);
                let id = self.matches.iter().find(|(_, m)| sits_in(m)).map(|(id, _)| *id).ok_or(No("no_match"))?;
                self.look_up(me)?;
                if !self.ignores(&to, &own_name)? {
                    self.send_to(&to, &json!({"is": "invited", "by": own_name, "id": id}));
                }
                self.send(link, &json!({"is": "done", "what": "invite", "name": self.people[&to].name}));
                Ok(())
            }
            Ask::Begin { id, against } => {
                let m = self.matches.get_mut(&id).ok_or(No("no_match"))?;
                m.begun.insert(me.to_string(), against.to_lowercase());
                self.check_rated(id)
            }
            Ask::Resume { id } => {
                if let Some(rated) = self.rated.get_mut(&id) {
                    rated.returned(me);
                    // While they were away the other one may have won.
                    if rated.unheard() == Some(me) {
                        self.send(link, &json!({"is": "claim", "id": id}));
                    }
                    self.keep_rated(id)?;
                }
                Ok(())
            }
            Ask::Report { id, outcome, seconds } => {
                let at = as_seconds(now);
                let Some(rated) = self.rated.get_mut(&id) else { return Ok(()) };
                if rated.report(me, outcome, seconds.clamp(0, 7 * 86400), at) {
                    // The other one should say something to that.
                    let other = rated.unheard().map(str::to_string);
                    self.keep_rated(id)?;
                    self.decide(id)?;
                    if let Some(other) = other {
                        self.send_to(&other, &json!({"is": "claim", "id": id}));
                    }
                }
                Ok(())
            }
            Ask::Hello { .. } | Ask::Register { .. } | Ask::Login { .. } | Ask::Return { .. } | Ask::Recover { .. } | Ask::Accept { .. } => Err(No("nonsense")),
            Ask::Terms => self.send_terms(link),
            _ if role < MODERATOR => Err(No("role")),
            ask => self.moderate(link, &own_name, role, ask),
        }
    }

    /// Whether somebody may do something once more.
    fn may(&mut self, who: &str, what: impl Fn(&mut Limits) -> &mut Bucket) -> bool {
        let now = self.now;
        if !self.limits.contains_key(who) {
            self.limits.insert(who.to_string(), Limits::new(now));
        }
        self.limits.get_mut(who).is_some_and(|limits| {
            limits.used = now;
            what(limits).take(now)
        })
    }

    fn look_up(&mut self, me: &str) -> Answer {
        if self.may(me, |l| &mut l.lookups) { Ok(()) } else { Err(No("fast")) }
    }

    fn keep_rated(&self, id: u32) -> Answer {
        Ok(self.store.keep_undecided(id, &json!(self.rated[&id]).to_string())?)
    }

    fn present(&self, name: &str) -> Result<(String, i64), No> {
        let lower = name.to_lowercase();
        self.people.get(&lower).map(|p| (lower, p.id)).ok_or(No("offline"))
    }

    fn ignores(&self, who: &str, whom: &str) -> Result<bool, No> {
        let Some(person) = self.people.get(who) else { return Ok(false) };
        Ok(self.store.related(person.id, true)?.iter().any(|n| n == whom))
    }

    /// Check a password again before something important happens.
    fn check_own(&mut self, link: LinkId, me: &str, password: String, new: Option<String>, then: Then) -> Answer {
        if self.links.get(&link).ok_or(No("gone"))?.busy {
            return Err(No("busy"));
        }
        // Not the same tries as for logins, which others can use up.
        if too_often(&mut self.logins, format!("own {me}"), self.config.logins_per_minute, 10 * MINUTE, self.now) {
            return Err(No("too_many_logins"));
        }
        let secret = self.store.find(me)?.ok_or(No("broken"))?.secret;
        self.work(link, Some((password, secret)), new, then)
    }

    fn profile(&self, account: &Account, most: usize) -> Result<Value, No> {
        let rank = account.rating.map(|r| self.store.rank(r)).transpose()?;
        let matches = self.store.past_matches(account.id, most)?;
        Ok(json!({
            "is": "profile", "name": account.name, "role": account.role, "rating": account.rating, "highest": account.highest, "rank": rank, "played": account.played, "won": account.won, "since": account.created,
            "seen": account.seen, "muted": self.store.sanction(account.id, false, as_seconds(self.now))?.is_some(),
            "matches": matches.iter().map(|m| json!({"id": m.id, "at": m.ended, "seconds": m.seconds, "map": m.map, "facts": serde_json::from_str::<Value>(&m.facts).unwrap_or_default(),
                "winner": m.winner, "loser": m.loser, "winner_change": m.winner_change, "loser_change": m.loser_change})).collect::<Vec<_>>(),
        }))
    }

    /// All that is stored about somebody, for that person.
    fn everything_about(&self, me: &str) -> Result<Value, No> {
        let account = self.store.find(me)?.ok_or(No("broken"))?;
        let now = as_seconds(self.now);
        let mut profile = self.profile(&account, 5000)?;
        if let Some(all) = profile.as_object_mut() {
            all.remove("is");
        }
        // Whoever has been reported must not learn by whom.
        let log = self.store.log_about(&account.name, 5000)?.into_iter().map(|mut l| {
            if l.what == "complaint" && l.who != account.name {
                l.who.clear();
                l.text.clear();
            }
            log_json(&l)
        });
        Ok(json!({
            "account": profile, "accepted_terms": account.terms, "stored_logins": self.store.login_times(account.id)?, "buddies": self.store.related(account.id, false)?, "ignored": self.store.related(account.id, true)?,
            "muted": self.store.sanction(account.id, false, now)?.as_ref().map(sanction_json), "chat": self.history.iter().filter(|l| l["from"] == account.name.as_str()).collect::<Vec<_>>(),
            "log": log.collect::<Vec<_>>(),
        }))
    }

    // Chat

    /// Check a line of somebody and return how it may appear.
    fn may_write(&mut self, me: &str, text: &str) -> Result<String, No> {
        let now = self.now;
        let text = line(text, LONGEST_LINE);
        if text.is_empty() {
            return Err(No("empty"));
        }
        if self.is_muted(me) {
            return Err(No("muted"));
        }
        if self.people.get(me).is_some_and(|p| p.role < MODERATOR) && !self.may(me, |l| &mut l.chat) {
            return Err(No("fast"));
        }
        let person = self.people.get_mut(me).ok_or(No("login"))?;
        if person.role < MODERATOR && has_bad_word(&text, &self.config.words) {
            if now - person.last_strike > HOUR {
                person.strikes = 0;
            }
            person.strikes += 1;
            person.last_strike = now;
            // Three times is enough, and it takes longer each time.
            if person.strikes % STRIKES == 0 {
                let minutes = FIRST_MUTE << (person.strikes / STRIKES - 1).min(8);
                let name = person.name.clone();
                self.mute("", &name, Some(minutes), "words")?;
            }
            return Err(No("words"));
        }
        Ok(text)
    }

    fn is_muted(&self, who: &str) -> bool {
        self.people.get(who).and_then(|p| p.muted).is_some_and(|until| until > self.now)
    }

    fn keep_line(&mut self, said: &Value) -> Answer {
        self.history.push_back(said.clone());
        while self.history.len() > self.config.history {
            self.history.pop_front();
        }
        Ok(self.store.keep_line(&said.to_string(), self.config.history)?)
    }

    fn forget_lines(&mut self, which: impl Fn(&Value) -> bool) -> Answer {
        let gone: Vec<i64> = self.history.iter().filter(|l| which(l)).filter_map(|l| l["line"].as_i64()).collect();
        if gone.is_empty() {
            return Ok(());
        }
        self.history.retain(|l| !which(l));
        self.store.forget_lines()?;
        for said in &self.history {
            self.store.keep_line(&said.to_string(), self.config.history)?;
        }
        self.tell_all(&json!({"is": "unsaid", "lines": gone}));
        Ok(())
    }

    /// Lines have gone with an account.
    fn look_at_lines(&mut self) -> Answer {
        let kept: HashSet<i64> = self.store.lines()?.iter().filter_map(|l| serde_json::from_str::<Value>(l).ok()?["line"].as_i64()).collect();
        self.forget_lines(|l| l["line"].as_i64().is_none_or(|n| !kept.contains(&n)))
    }

    // Matches

    fn match_of(&self, host: &str) -> Option<u32> {
        self.matches.iter().find(|(_, m)| m.host == host).map(|(id, _)| *id)
    }

    /// A title that is allowed and that no other match has.
    fn free_title(&self, wanted: &str, own: Option<u32>) -> Result<String, No> {
        if has_bad_word(wanted, &self.config.words) {
            return Err(No("words"));
        }
        let taken = |title: &str| self.matches.iter().any(|(id, m)| Some(*id) != own && m.facts.title == title);
        let mut title = wanted.to_string();
        let mut number = 2;
        while taken(&title) {
            let end = format!(" ({number})");
            title = line(wanted, LONGEST_TITLE - end.len()) + &end;
            number += 1;
        }
        Ok(title)
    }

    fn host(&mut self, link: LinkId, me: &str, facts: Facts, locals: &[String], port: u16, again: u32) -> Answer {
        let mut facts = self.decent(me, facts)?;
        if !self.may(me, |l| &mut l.joins) {
            return Err(No("fast"));
        }
        let own = self.match_of(me);
        let id = match own {
            Some(id) if id == again => id,
            // The server was started anew during a rated match, which keeps its number.
            None if self.rated.get(&again).is_some_and(|r| r.host.eq_ignore_ascii_case(me)) && !self.matches.contains_key(&again) => again,
            _ => {
                facts.title = self.free_title(&facts.title, own)?;
                if let Some(id) = own {
                    self.close_match(id);
                    self.finish_detours(me);
                }
                self.store.next_match()?
            }
        };
        if own == Some(id) {
            facts.title.clone_from(&self.matches[&id].facts.title);
        }
        let locals = addresses(locals, port);
        let now = self.now;
        // The match is on the list again, so it is not over.
        let counted = self.rated.contains_key(&id);
        if let Some(rated) = self.rated.get_mut(&id)
            && rated.closed.take().is_some()
        {
            self.keep_rated(id)?;
        }
        let m = self.matches.entry(id).or_insert_with(|| Match { host: me.to_string(), facts: facts.clone(), key: new_key(), outside: [None, None], locals: Vec::new(), started: 0, away: None, begun: HashMap::new(), counted, unshown: false, unheard: None });
        m.away = None;
        m.unshown = true;
        m.unheard = Some(now);
        m.locals = locals;
        if facts.running && m.started == 0 {
            m.started = now;
        }
        m.facts = facts;
        let (key, title) = (m.key, m.facts.title.clone());
        self.owners.insert(key, Owner::Match(id));
        self.relay.expect(key);
        self.send(link, &json!({"is": "hosting", "id": id, "title": title, "token": text_of(&key)}));
        self.show_news(me);
        self.check_rated(id)
    }

    fn update(&mut self, me: &str, facts: Facts) -> Answer {
        let id = self.match_of(me).ok_or(No("no_match"))?;
        let mut facts = self.decent(me, facts)?;
        let now = self.now;
        if facts.title != self.matches[&id].facts.title {
            facts.title = self.free_title(&facts.title, Some(id))?;
        }
        let Some(m) = self.matches.get_mut(&id) else { return Ok(()) };
        if m.facts == facts {
            return Ok(());
        }
        if facts.running && m.started == 0 {
            m.started = now;
        }
        m.facts = facts;
        m.unshown = true;
        self.show_news(me);
        self.check_rated(id)
    }

    /// What a host may show to everybody.
    fn decent(&self, me: &str, facts: Facts) -> Result<Facts, No> {
        let mut facts = facts.tidy().ok_or(No("nonsense"))?;
        if self.is_muted(me) {
            // Otherwise a match would be another way to write.
            facts.title.clone_from(&self.people[me].name);
            facts.hush(|_| true);
        }
        facts.hush(|word| has_bad_word(word, &self.config.words));
        Ok(facts)
    }

    /// Tell everybody how somebody and their match are now, but not without end: otherwise the next second does it.
    fn show_news(&mut self, who: &str) {
        if self.people.get(who).is_some_and(|p| p.unshown) && self.may(who, |l| &mut l.states) {
            if let Some(person) = self.people.get_mut(who) {
                person.unshown = false;
            }
            self.show_person(who);
        }
        if let Some(id) = self.match_of(who)
            && self.matches[&id].unshown
            && self.may(who, |l| &mut l.shows)
        {
            if let Some(m) = self.matches.get_mut(&id) {
                m.unshown = false;
            }
            self.show_match(id);
        }
    }

    fn show_match(&mut self, id: u32) {
        if let Some(m) = self.matches.get(&id) {
            let shown = json!({"is": "match", "match": match_json(id, m, &self.people)});
            self.tell_all(&shown);
        }
    }

    fn close_match(&mut self, id: u32) {
        let Some(m) = self.matches.remove(&id) else { return };
        self.owners.remove(&m.key);
        self.relay.forget(&m.key);
        if let Some(rated) = self.rated.get_mut(&id) {
            rated.closed = Some(as_seconds(self.now));
        }
        let gone: Vec<String> = self.tickets.iter().filter(|(_, t)| t.id == id).map(|(ticket, _)| ticket.clone()).collect();
        for ticket in gone {
            if let Some(t) = self.drop_ticket(&ticket)
                && t.admitted.is_none()
            {
                self.send_to(&t.guest, &json!({"is": "refused", "id": id, "why": "no_match"}));
            }
        }
        self.tell_all(&json!({"is": "match_gone", "id": id}));
    }

    // Joining

    fn join(&mut self, link: LinkId, me: &str, id: u32, proof: &str, locals: &[String], port: u16) -> Answer {
        let now = self.now;
        if !self.may(me, |l| &mut l.joins) {
            return Err(No("fast"));
        }
        let m = self.matches.get(&id).ok_or(No("no_match"))?;
        if m.host == me {
            return Err(No("self"));
        }
        if m.away.is_some() {
            self.keep_out(id, me);
            return Err(No("host_away"));
        }
        let host = m.host.clone();
        // Only the newest try counts.
        let old: Vec<String> = self.tickets.iter().filter(|(_, t)| t.guest == me).map(|(ticket, _)| ticket.clone()).collect();
        for ticket in old {
            self.drop_ticket(&ticket);
        }
        let (ticket, key) = (random_text(16), new_key());
        self.owners.insert(key, Owner::Ticket(ticket.clone()));
        self.relay.expect(key);
        self.tickets.insert(ticket.clone(), Ticket { id, guest: me.to_string(), key, outside: [None, None], locals: addresses(locals, port), at: now, admitted: None });
        self.send(link, &json!({"is": "joining", "id": id, "ticket": ticket, "token": text_of(&key)}));
        let person = &self.people[me];
        let knock = json!({"is": "knock", "ticket": ticket, "name": person.name, "rating": person.rating, "role": person.role, "proof": line(proof, 64)});
        self.send_to(&host, &knock);
        Ok(())
    }

    fn drop_ticket(&mut self, ticket: &str) -> Option<Ticket> {
        let t = self.tickets.remove(ticket)?;
        self.owners.remove(&t.key);
        self.relay.forget(&t.key);
        Some(t)
    }

    /// Nobody loses a rated match because the host does not let them back in, whatever reason there is.
    fn keep_out(&mut self, id: u32, guest: &str) {
        if let Some(side) = self.rated.get_mut(&id).and_then(|r| r.side(guest)) {
            side.kept_out = true;
            let _ = self.keep_rated(id);
        }
    }

    fn answer(&mut self, me: &str, ticket: &str, problem: &str) -> Answer {
        let t = self.tickets.get_mut(ticket).ok_or(No("late"))?;
        if self.matches.get(&t.id).is_none_or(|m| m.host != me) {
            return Err(No("no_match"));
        }
        if problem.is_empty() {
            t.admitted.get_or_insert(self.now);
            self.show_way(ticket);
            return Ok(());
        }
        let Some(t) = self.drop_ticket(ticket) else { return Ok(()) };
        self.send_to(&t.guest, &json!({"is": "refused", "id": t.id, "why": line(problem, 60)}));
        self.keep_out(t.id, &t.guest);
        Ok(())
    }

    fn on_datagram(&mut self, key: &Key, from: SocketAddr) {
        self.heard_any = true;
        let slot = usize::from(from.is_ipv6());
        match self.owners.get(key) {
            Some(Owner::Match(id)) => {
                let id = *id;
                if let Some(m) = self.matches.get_mut(&id) {
                    m.outside[slot] = Some(from);
                    m.unheard = None;
                    let (host, found) = (m.host.clone(), json!({"is": "outside", "id": id, "address": from.ip().to_string(), "port": from.port()}));
                    self.send_to(&host, &found);
                }
            }
            Some(Owner::Ticket(ticket)) => {
                let ticket = ticket.clone();
                if let Some(t) = self.tickets.get_mut(&ticket) {
                    t.outside[slot] = Some(from);
                }
                self.show_way(&ticket);
            }
            None => {}
        }
    }

    /// Tell both computers how they can reach each other, as soon as everything is known.
    fn show_way(&mut self, ticket: &str) {
        let Some(t) = self.tickets.get(ticket) else { return };
        let Some(since) = t.admitted else { return };
        if t.outside == [None, None] && self.now - since < OUTSIDE_WAIT {
            return;
        }
        let Some(m) = self.matches.get(&t.id) else { return };
        let (id, host, guest) = (t.id, m.host.clone(), t.guest.clone());
        let seen = |who: &String| self.people.get(who).and_then(|p| self.links.get(&p.link)).map(|l| house(l.address));
        let together = seen(&host).is_some() && seen(&host) == seen(&guest);
        let for_host = ways((&m.outside, &m.locals), (&t.outside, &t.locals), self.home, together);
        let for_guest = ways((&t.outside, &t.locals), (&m.outside, &m.locals), self.home, together);
        let (first, second) = self.detour(&host, &guest).map_or((String::new(), String::new()), |(a, b)| (text_of(&a), text_of(&b)));
        // Both know this secret, so that neither listens to datagrams of anybody else.
        let pair = text_of(&new_key());
        self.send_to(&host, &json!({"is": "way", "id": id, "ticket": ticket, "addresses": for_host, "relay": first, "pair": pair}));
        self.send_to(&guest, &json!({"is": "way", "id": id, "ticket": ticket, "addresses": for_guest, "relay": second, "pair": pair}));
        self.drop_ticket(ticket);
    }

    /// Secrets of both sides for the way through this server.
    fn detour(&mut self, host: &str, guest: &str) -> Option<(Key, Key)> {
        if !self.config.relay {
            return None;
        }
        // Whoever comes again does not need the old one, and nobody takes all of them.
        self.end_detours(|d| d.host == host && d.guest == guest);
        for (most, of) in [(MOST_AS_GUEST, [None, Some(guest)]), (MOST_AS_HOST, [Some(host), None])] {
            let same: Vec<u64> = self.detours.iter().filter(|d| of[0].is_none_or(|h| d.host == h) && of[1].is_none_or(|g| d.guest == g)).map(|d| d.number).collect();
            if same.len() >= most {
                self.end_detours(|d| d.number == same[0]);
            }
        }
        let (number, first, second) = self.relay.connect()?;
        self.detours.push(Detour { number, host: host.to_string(), guest: guest.to_string(), alone: None, ends: None });
        Some((first, second))
    }

    fn end_detours(&mut self, which: impl Fn(&Detour) -> bool) {
        for d in self.detours.extract_if(.., |d| which(d)) {
            self.relay.close(d.number);
        }
    }

    /// The host has ended the match.
    fn finish_detours(&mut self, host: &str) {
        for d in self.detours.iter_mut().filter(|d| d.host == host) {
            d.ends.get_or_insert(self.now + LAST_WORDS);
        }
    }

    // Rated matches

    /// A match counts when it has begun, both players say so, and nobody else plays in it.
    fn check_rated(&mut self, id: u32) -> Answer {
        let Some(m) = self.matches.get(&id) else { return Ok(()) };
        if m.counted || !m.facts.running || !m.facts.rated || m.facts.stored || m.facts.places.iter().any(|p| p.who == "computer") {
            return Ok(());
        }
        let players: Vec<String> = m.facts.people().iter().map(|p| p.to_lowercase()).collect();
        let [one, other] = players.as_slice() else { return Ok(()) };
        if one == other || m.begun.get(one) != Some(other) || m.begun.get(other) != Some(one) {
            return Ok(());
        }
        let now = as_seconds(self.now);
        let home = |name: &String| self.people.get(name).and_then(|p| self.links.get(&p.link)).map(|l| house(l.address));
        let problem = if !self.config.rate_same_house && home(one).is_some() && home(one) == home(other) {
            "same_house"
        } else if self.config.rated_matches_per_day > 0 && self.store.rated_since(one, other, now - 86400)? >= self.config.rated_matches_per_day {
            "often_rated"
        } else {
            ""
        };
        let side = |name: &String| {
            let civ = m.facts.places.iter().find(|p| p.name.eq_ignore_ascii_case(name)).map_or("", |p| p.civ.as_str());
            Side { gone: if self.people.contains_key(name) { None } else { Some(now) }, ..Side::new(name, civ) }
        };
        let rated = Rated::new(&m.host, side(one), side(other), now);
        let facts = json!({"map_title": m.facts.map_title, "size": m.facts.size, "conditions": m.facts.conditions});
        let map = m.facts.map.clone();
        if let Some(m) = self.matches.get_mut(&id) {
            m.counted = true;
        }
        if !problem.is_empty() {
            for name in [one, other] {
                self.send_to(name, &json!({"is": "no", "to": "begin", "why": problem}));
            }
            return Ok(());
        }
        self.store.begin_match(id, &map, &facts.to_string(), &json!(rated).to_string(), now)?;
        self.rated.insert(id, rated);
        for name in [one, other] {
            self.send_to(name, &json!({"is": "counts", "id": id}));
        }
        Ok(())
    }

    fn decide(&mut self, id: u32) -> Answer {
        let now = as_seconds(self.now);
        let Some(rated) = self.rated.get(&id) else { return Ok(()) };
        let (names, civs, seconds) = (rated.sides.each_ref().map(|s| s.name.clone()), rated.sides.each_ref().map(|s| s.civ.clone()), rated.seconds);
        match rated.verdict(now, Rules { absent: self.config.absent_minutes * 60, shortest: self.config.shortest_rated_minutes * 60 }) {
            Verdict::Open => return Ok(()),
            Verdict::Void(why) => {
                self.store.close_match(id, seconds, now, why)?;
                for name in &names {
                    self.send_to(name, &json!({"is": "void", "id": id, "why": why}));
                }
            }
            Verdict::Rate(winner, loser) => {
                if let Some((up, down)) = self.store.rate(id, (&names[winner], &civs[winner]), (&names[loser], &civs[loser]), seconds, now)? {
                    for side in [&up, &down] {
                        let lower = side.name.to_lowercase();
                        if let Some(person) = self.people.get_mut(&lower) {
                            person.rating = Some(side.before + side.change);
                            self.show_person(&lower);
                        }
                    }
                    self.tell_all(&json!({"is": "rated", "id": id, "winner": {"name": up.name, "before": up.before, "change": up.change}, "loser": {"name": down.name, "before": down.before, "change": down.change}}));
                }
            }
        }
        self.rated.remove(&id);
        Ok(())
    }

    // Moderation

    /// Somebody whom a moderator may punish.
    fn target(&self, name: &str, role: u8) -> Result<Account, No> {
        let account = self.store.find(name)?.ok_or(No("unknown"))?;
        if account.role >= role { Err(No("role")) } else { Ok(account) }
    }

    fn mute(&mut self, by: &str, name: &str, minutes: Option<i64>, reason: &str) -> Answer {
        let account = self.store.find(name)?.ok_or(No("unknown"))?;
        let now = as_seconds(self.now);
        let until = minutes.map(|m| now + m.clamp(1, 60 * 24 * 3650) * 60);
        self.store.punish(account.id, false, until, reason, by, now)?;
        self.log(by, "mute", &account.name, &format!("{} {reason}", minutes.map_or("-".into(), |m| m.to_string())));
        if let Some(person) = self.people.get_mut(&account.lower) {
            person.muted = Some(until.map_or(i64::MAX, |u| u * SECOND));
            let link = person.link;
            self.send(link, &json!({"is": "muted", "until": until, "reason": reason, "by": by}));
            self.show_person(&account.lower);
        }
        self.event("muted", &account.name, by, reason);
        Ok(())
    }

    fn unmute(&mut self, account_id: i64, name: &str, by: &str) -> Answer {
        self.store.pardon(account_id, false)?;
        let lower = name.to_lowercase();
        if let Some(person) = self.people.get_mut(&lower) {
            person.muted = None;
            let link = person.link;
            self.send(link, &json!({"is": "unmuted"}));
            self.show_person(&lower);
        }
        self.event("unmuted", name, by, "");
        Ok(())
    }

    fn moderate(&mut self, link: LinkId, by: &str, role: u8, ask: Ask) -> Answer {
        let now = as_seconds(self.now);
        match ask {
            Ask::Kick { name, reason } => {
                let account = self.target(&name, role)?;
                let reason = line(&reason, LONGEST_REASON);
                let there = self.people.get(&account.lower).ok_or(No("offline"))?.link;
                self.log(by, "kick", &account.name, &reason);
                self.end(there, "kicked", &json!({"text": reason, "by": by}));
                self.event("kicked", &account.name, by, &reason);
            }
            Ask::Ban { name, minutes, reason, address } => {
                let account = self.target(&name, role)?;
                let reason = line(&reason, LONGEST_REASON);
                let until = minutes.map(|m| now + m.clamp(1, 60 * 24 * 3650) * 60);
                self.store.punish(account.id, true, until, &reason, by, now)?;
                self.log(by, "ban", &account.name, &format!("{} {reason}", minutes.map_or("-".into(), |m| m.to_string())));
                if let Some(there) = self.people.get(&account.lower).map(|p| p.link) {
                    if address && let Some(house) = self.links.get(&there).map(|l| house(l.address)) {
                        self.store.ban_house(account.id, &house, until, &reason, by, now)?;
                    }
                    self.end(there, "banned", &json!({"until": until, "text": reason, "by": by}));
                }
                if let Some(id) = self.match_of(&account.lower) {
                    self.close_match(id);
                }
                self.end_detours(|d| d.host == account.lower || d.guest == account.lower);
                self.event("banned", &account.name, by, &reason);
            }
            Ask::Unban { name } => {
                let account = self.target(&name, role)?;
                if !self.store.pardon(account.id, true)? {
                    return Err(No("not_punished"));
                }
                self.log(by, "unban", &account.name, "");
                self.send(link, &json!({"is": "done", "what": "unban", "name": account.name}));
            }
            Ask::Mute { name, minutes, reason } => {
                let account = self.target(&name, role)?;
                self.mute(by, &account.name, minutes, &line(&reason, LONGEST_REASON))?;
            }
            Ask::Unmute { name } => {
                let account = self.target(&name, role)?;
                if self.store.sanction(account.id, false, now)?.is_none() {
                    return Err(No("not_punished"));
                }
                self.log(by, "unmute", &account.name, "");
                self.unmute(account.id, &account.name, by)?;
            }
            Ask::Remove { line } => {
                let text = self.history.iter().find(|l| l["line"] == line).map(|l| (l["from"].as_str().unwrap_or("").to_string(), l["text"].as_str().unwrap_or("").to_string())).ok_or(No("unknown"))?;
                self.log(by, "remove", &text.0, &text.1);
                self.forget_lines(|l| l["line"] == line)?;
            }
            Ask::Unlist { id, reason } => {
                let m = self.matches.get(&id).ok_or(No("no_match"))?;
                let (host, title) = (m.host.clone(), m.facts.title.clone());
                self.target(&host, role)?;
                let reason = line(&reason, LONGEST_REASON);
                self.log(by, "unlist", &host, &format!("{title}: {reason}"));
                self.send_to(&host, &json!({"is": "unlisted", "id": id, "by": by, "text": reason}));
                self.close_match(id);
            }
            Ask::Subject { text } => {
                self.subject = line(&text, 1000);
                self.store.put_fact("subject", &self.subject)?;
                self.log(by, "subject", "", &self.subject);
                self.tell_all(&json!({"is": "subject", "text": self.subject, "by": by}));
            }
            Ask::Announce { text } => {
                let text = line(&text, 1000);
                if text.is_empty() {
                    return Err(No("empty"));
                }
                self.log(by, "announce", "", &text);
                let said = json!({"line": self.next_line, "at": now, "from": by, "text": text, "announce": true});
                self.next_line += 1;
                self.keep_line(&said)?;
                self.tell_all(&with(said, "is", "said"));
            }
            Ask::Sanctions => {
                let lists = [false, true].map(|ban| self.store.sanctions(ban, now).map(|l| l.iter().map(sanction_json).collect::<Vec<_>>()));
                let [muted, banned] = lists;
                let lists = json!({"is": "sanctions", "muted": muted?, "banned": banned?});
                self.send(link, &lists);
            }
            Ask::Log => {
                let lines = self.store.log_lines(200)?.iter().map(log_json).collect::<Vec<_>>();
                self.send(link, &json!({"is": "log", "lines": lines}));
            }
            Ask::Role { name, role: new } => {
                if role < ADMINISTRATOR || new >= ADMINISTRATOR {
                    return Err(No("role"));
                }
                let account = self.target(&name, role)?;
                self.store.set_role(account.id, new)?;
                self.log(by, "role", &account.name, &new.to_string());
                if let Some(person) = self.people.get_mut(&account.lower) {
                    person.role = new;
                    self.show_person(&account.lower);
                }
                self.event(if new == PLAYER { "demoted" } else { "promoted" }, &account.name, by, "");
            }
            _ => return Err(No("nonsense")),
        }
        Ok(())
    }

    // Time

    fn tick(&mut self) {
        let now = self.now;
        let late: Vec<String> = self.tickets.iter().filter(|(_, t)| now - t.at > PATIENCE).map(|(ticket, _)| ticket.clone()).collect();
        for ticket in late {
            if let Some(t) = self.drop_ticket(&ticket) {
                self.send_to(&t.guest, &json!({"is": "refused", "id": t.id, "why": "no_answer"}));
                self.keep_out(t.id, &t.guest);
            }
        }
        let admitted: Vec<String> = self.tickets.iter().filter(|(_, t)| t.admitted.is_some()).map(|(ticket, _)| ticket.clone()).collect();
        for ticket in admitted {
            self.show_way(&ticket);
        }
        let deserted: Vec<u32> = self.matches.iter().filter(|(_, m)| m.away.is_some_and(|at| now - at > GRACE)).map(|(id, _)| *id).collect();
        for id in deserted {
            self.close_match(id);
        }
        let open: Vec<u32> = self.rated.keys().copied().collect();
        for id in open {
            if self.decide(id).is_err() {
                self.rated.remove(&id);
            }
        }
        let unmuted: Vec<(i64, String)> = self.people.values().filter(|p| p.muted.is_some_and(|until| until <= now)).map(|p| (p.id, p.name.clone())).collect();
        for (id, name) in unmuted {
            let _ = self.unmute(id, &name, "");
        }
        let news: HashSet<String> = self.people.iter().filter(|(_, p)| p.unshown).map(|(lower, _)| lower.clone()).chain(self.matches.values().filter(|m| m.unshown).map(|m| m.host.clone())).collect();
        for who in news {
            self.show_news(&who);
        }
        let deaf: Vec<String> = self.matches.values_mut().filter(|m| m.unheard.is_some_and(|at| now - at > DATAGRAM_WAIT)).map(|m| {
            m.unheard = None;
            m.host.clone()
        }).collect();
        for host in deaf {
            if !std::mem::replace(&mut self.heard_any, true) {
                eprintln!("Somebody has opened a match, but no datagram of their game has come here. Do the router and the firewall let UDP port {} through?", self.config.udp_port());
            }
            self.send_to(&host, &json!({"is": "no", "to": "update", "why": "no_udp"}));
        }
        for i in 0..self.detours.len() {
            let alone = self.match_of(&self.detours[i].host).is_none();
            let d = &mut self.detours[i];
            d.alone = if alone { d.alone.or(Some(now)) } else { None };
        }
        self.end_detours(|d| d.ends.is_some_and(|at| at <= now) || d.alone.is_some_and(|at| now - at > ORPHAN_TIME));
        let time = |l: &Link| if l.waiting.is_some() { READING_TIME } else if l.greeted { STRANGER_TIME } else { 15 * SECOND };
        let strangers: Vec<LinkId> = self.links.iter().filter(|(_, l)| l.person.is_none() && now - l.since > time(l)).map(|(id, _)| *id).collect();
        for link in strangers {
            self.end(link, "idle", &json!({}));
        }
        let foreign = self.store.foreign_changes();
        if foreign != self.foreign {
            self.foreign = foreign;
            self.look_again();
        }
        if now - self.last_tidy > HOUR {
            self.last_tidy = now;
            self.registrations.retain(|_, times| times.iter().any(|t| now - t < HOUR));
            self.logins.retain(|_, times| times.iter().any(|t| now - t < 10 * MINUTE));
            self.homes.retain(|_, all| {
                all.retain(|(_, at)| now - at < DAY - 2 * HOUR);
                !all.is_empty()
            });
            self.limits.retain(|who, limits| self.people.contains_key(who) || now - limits.used < HOUR);
            if let Err(error) = self.store.tidy(as_seconds(now), self.config.keep_log_days).map_err(|e| e.to_string()).and_then(|()| self.back_up()) {
                eprintln!("database: {error}");
            }
        }
        self.relay.tidy();
        self.detours.retain(|d| self.relay.is_open(d.number));
    }

    /// The operator has changed something with a command while the server runs.
    fn look_again(&mut self) {
        let now = as_seconds(self.now);
        let _ = self.look_at_lines();
        let all: Vec<(String, LinkId, u8, bool)> = self.people.iter().map(|(lower, p)| (lower.clone(), p.link, p.role, p.muted.is_some())).collect();
        for (lower, link, role, muted) in all {
            let Ok(account) = self.store.find(&lower) else { continue };
            let Some(account) = account else {
                self.end_detours(|d| d.host == lower || d.guest == lower);
                self.end(link, "deleted", &json!({}));
                continue;
            };
            if let Ok(Some(ban)) = self.store.sanction(account.id, true, now) {
                self.end_detours(|d| d.host == lower || d.guest == lower);
                self.end(link, "banned", &json!({"until": ban.until, "text": ban.reason, "by": ban.by}));
                continue;
            }
            // The operator has given out a new password, perhaps because somebody else sits here.
            if self.people.get(&lower).is_some_and(|p| p.secret != account.secret) {
                self.end(link, "elsewhere", &json!({}));
                continue;
            }
            let mute = self.store.sanction(account.id, false, now).ok().flatten();
            let Some(person) = self.people.get_mut(&lower) else { continue };
            person.role = account.role;
            person.muted = mute.as_ref().map(|m| m.until.map_or(i64::MAX, |u| u * SECOND));
            match (&mute, muted) {
                (Some(m), false) => self.send(link, &json!({"is": "muted", "until": m.until, "reason": m.reason, "by": m.by})),
                (None, true) => self.send(link, &json!({"is": "unmuted"})),
                _ => {}
            }
            if account.role != role || mute.is_some() != muted {
                self.show_person(&lower);
            }
        }
    }

    /// One copy of the database for each day, and none that is older than the operator wants.
    fn back_up(&self) -> Result<(), String> {
        let folder = self.config.data.join("backups");
        let (today, days) = (self.now / DAY, self.config.backups as i64);
        if days > 0 {
            private_folder(&folder).map_err(|e| format!("{}: {e}", folder.display()))?;
            let path = folder.join(format!("lobby-{today}.sqlite"));
            if !path.exists() {
                self.store.backup(&path)?;
            }
        }
        for file in [&folder, &self.config.data].into_iter().filter_map(|f| std::fs::read_dir(f).ok()).flatten().flatten() {
            let name = file.file_name().to_string_lossy().into_owned();
            let day = if let Some(number) = name.strip_prefix("lobby-").and_then(|n| n.strip_suffix(".sqlite")) {
                number.parse().ok()
            } else if name.starts_with("before-update-") {
                // Made by the installer.
                file.metadata().and_then(|m| m.modified()).ok().and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok()).map(|t| t.as_secs() as i64 / 86400)
            } else {
                None
            };
            if day.is_some_and(|day| day <= today - days.max(1)) {
                let _ = std::fs::remove_file(file.path());
            }
        }
        Ok(())
    }
}

/// How the first computer reaches the second one: `from` and `to` are what is known about both, `together` that they are in the same house.
fn ways(from: (&[Option<SocketAddr>; 2], &[SocketAddr]), to: (&[Option<SocketAddr>; 2], &[SocketAddr]), home: Option<IpAddr>, together: bool) -> Vec<Value> {
    let seen_as = |a: &SocketAddr| if is_private(a.ip()) { home.unwrap_or(a.ip()) } else { a.ip() };
    let houses = |list: &[Option<SocketAddr>; 2]| list.iter().flatten().map(|a| house(seen_as(a))).collect::<Vec<_>>();
    let near = |list: &[Option<SocketAddr>; 2]| list.iter().flatten().any(|a| is_private(a.ip()));
    let together = together || houses(from.0).iter().any(|h| houses(to.0).contains(h)) || near(from.0) && near(to.0);
    let mut found: Vec<SocketAddr> = Vec::new();
    // In the same house the short way comes first.
    found.extend(to.1.iter().filter(|a| together && is_private(a.ip())));
    for address in to.0.iter().flatten() {
        if !is_private(address.ip()) || together {
            found.push(*address);
        } else if let Some(home) = home {
            found.push(SocketAddr::new(home, address.port()));
        }
    }
    // What the game itself knows about its outside address, for example from the router.
    found.extend(to.1.iter().filter(|a| !is_private(a.ip())).take(3));
    let mut told = HashSet::new();
    found.into_iter().filter(|a| told.insert(*a)).take(10).map(|a| json!([a.ip().to_string(), a.port()])).collect()
}

fn with(mut message: Value, name: &str, value: &str) -> Value {
    message[name] = value.into();
    message
}

fn person_json(p: &Person) -> Value {
    json!({"name": p.name, "role": p.role, "rating": p.rating, "state": p.state, "muted": p.muted.is_some()})
}

fn match_json(id: u32, m: &Match, people: &BTreeMap<String, Person>) -> Value {
    json!({"id": id, "host": people.get(&m.host).map_or(m.host.as_str(), |p| p.name.as_str()), "started": as_seconds(m.started), "facts": m.facts})
}

fn log_json(l: &crate::store::LogLine) -> Value {
    json!({"at": l.at, "who": l.who, "what": l.what, "whom": l.whom, "text": l.text})
}

/// A code to write down: four groups of five letters that cannot be mixed up.
pub fn new_code() -> String {
    const LETTERS: &[u8; 32] = b"ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    let mut raw = [0u8; 20];
    getrandom::fill(&mut raw).expect("the system gives random numbers");
    raw.chunks(5).map(|part| part.iter().map(|b| char::from(LETTERS[usize::from(b % 32)])).collect::<String>()).collect::<Vec<_>>().join("-")
}

/// A code as it is compared, no matter how somebody has typed it.
pub fn code_of(code: &str) -> String {
    code.to_uppercase().chars().filter(char::is_ascii_alphanumeric).collect()
}
