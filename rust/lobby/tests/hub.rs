//! What happens in the lobby, with a clock that the test turns.

use std::collections::HashMap;
use std::net::IpAddr;
use std::sync::Arc;

use lobby::config::Config;
use lobby::hub::{Event, Hub, Out};
use lobby::serve::work;
use lobby::store::{ADMINISTRATOR, MODERATOR, Store};
use lobby::terms::Terms;
use lobby::udp::Relay;
use serde_json::{Value, json};
use tokio::sync::mpsc;

const SECOND: i64 = 1000;
const MINUTE: i64 = 60 * SECOND;

struct World {
    hub: Hub,
    inboxes: HashMap<u64, mpsc::Receiver<Out>>,
    terms: String,
    folder: std::path::PathBuf,
}

impl Drop for World {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.folder);
    }
}

impl World {
    fn new(change: impl FnOnce(&mut Config)) -> Self {
        let folder = std::env::temp_dir().join(format!("lobby-test-{}", lobby::store::random_text(6)));
        std::fs::create_dir_all(&folder).unwrap();
        let mut config = Config { registrations_per_hour: 0, logins_per_minute: 0, data: folder.clone(), ..Config::default() };
        change(&mut config);
        let terms = Terms::load(&config);
        let version = terms.version.clone();
        let store = Store::open(&folder.join("lobby.sqlite")).unwrap();
        Self { hub: Hub::new(Arc::new(config), store, terms, Relay::default(), 1_800_000_000_000).unwrap(), inboxes: HashMap::new(), terms: version, folder }
    }

    /// The same database as an operator's command would open it.
    fn store(&self) -> Store {
        Store::open(&self.folder.join("lobby.sqlite")).unwrap()
    }

    fn run(&mut self, event: Event) {
        self.hub.handle(event);
        while let Some(job) = self.hub.jobs.pop() {
            let link = job.link;
            self.hub.handle(Event::Checked { link, done: Some(work(job)) });
        }
    }

    fn connect(&mut self, link: u64, address: &str) {
        let (out, inbox) = mpsc::channel(10_000);
        self.inboxes.insert(link, inbox);
        self.run(Event::Connected { link, address: address.parse::<IpAddr>().unwrap(), out });
        self.say(link, json!({"do": "hello", "protocol": 1, "version": "1.1.0"}));
    }

    fn say(&mut self, link: u64, message: Value) {
        self.run(Event::Said { link, text: message.to_string() });
    }

    /// Everything that has arrived since the last time.
    fn heard(&mut self, link: u64) -> Vec<Value> {
        let mut all = Vec::new();
        while let Ok(out) = self.inboxes.get_mut(&link).unwrap().try_recv() {
            all.push(match out {
                Out::Text(text) => serde_json::from_str(text.as_str()).unwrap(),
                Out::Known => continue,
                Out::Close => json!({"is": "closed"}),
            });
        }
        all
    }

    fn find(&mut self, link: u64, is: &str) -> Option<Value> {
        self.heard(link).into_iter().rfind(|m| m["is"] == is)
    }

    fn get(&mut self, link: u64, is: &str) -> Value {
        let all = self.heard(link);
        all.iter().rfind(|m| m["is"] == is).unwrap_or_else(|| panic!("no {is} in {all:#?}")).clone()
    }

    fn register(&mut self, link: u64, name: &str) -> Value {
        let address = format!("10.0.{}.{}", link / 250, link % 250 + 1);
        self.connect(link, &address);
        self.say(link, json!({"do": "register", "name": name, "password": "password-1", "terms": self.terms, "remember": true}));
        self.get(link, "in")
    }

    fn quiet(&mut self) {
        let links: Vec<u64> = self.inboxes.keys().copied().collect();
        for link in links {
            self.heard(link);
        }
    }

    fn wait(&mut self, ms: i64) {
        self.hub.now += ms;
        self.run(Event::Tick);
    }

    fn key(text: &Value) -> [u8; 16] {
        let text = text.as_str().unwrap();
        std::array::from_fn(|i| u8::from_str_radix(&text[2 * i..2 * i + 2], 16).unwrap())
    }
}

fn facts(title: &str, players: &[&str]) -> Value {
    json!({"title": title, "version": "1.1.0", "kind": "random", "map": "random/mainland", "size": 256, "rated": true, "places": players.iter().map(|p| json!({"who": "person", "name": p})).collect::<Vec<_>>()})
}

#[test]
fn accounts_from_the_first_day_to_the_last() {
    let mut w = World::new(|_| {});
    let welcome = w.register(1, "Anna");
    let (token, code) = (welcome["token"].as_str().unwrap().to_string(), welcome["code"].as_str().unwrap().to_string());
    assert_eq!((code.len(), welcome["rating"].is_null(), welcome["people"].as_array().unwrap().len()), (23, true, 1));
    // The name is taken, no matter how it is written, and bad data is refused.
    w.connect(2, "10.9.0.1");
    for (name, password, why) in [("ANNA", "password-1", "taken"), ("a!", "password-1", "name"), ("Bert", "short", "weak"), ("password-1", "Password-1", "weak"), ("server", "password-1", "taken")] {
        w.say(2, json!({"do": "register", "name": name, "password": password, "terms": w.terms}));
        assert_eq!(w.get(2, "no")["why"], why, "{name}");
    }
    w.say(2, json!({"do": "register", "name": "Bert", "password": "password-1", "terms": "old"}));
    assert_eq!(w.get(2, "no")["why"], "terms");
    w.say(2, json!({"do": "say", "text": "hello"}));
    assert_eq!(w.get(2, "no")["why"], "login");
    // Wrong password and unknown name look the same.
    for name in ["anna", "nobody"] {
        w.say(2, json!({"do": "login", "name": name, "password": "wrong-password"}));
        assert_eq!(w.get(2, "no")["why"], "wrong");
    }
    // A second login ends the first one.
    w.say(2, json!({"do": "login", "name": "aNNa", "password": "password-1"}));
    assert_eq!(w.get(2, "in")["name"], "Anna");
    let last = w.heard(1);
    assert!(last.iter().any(|m| m["is"] == "out" && m["why"] == "elsewhere") && last.last().unwrap()["is"] == "closed");
    // The stored login works until the password changes.
    w.connect(3, "10.9.0.1");
    w.say(3, json!({"do": "return", "token": token}));
    assert_eq!(w.get(3, "in")["name"], "Anna");
    w.say(3, json!({"do": "password", "old": "wrong", "new": "password-2"}));
    assert_eq!(w.get(3, "no")["why"], "wrong");
    w.say(3, json!({"do": "password", "old": "password-1", "new": "password-2"}));
    let newer = w.get(3, "account")["token"].as_str().unwrap().to_string();
    w.connect(4, "10.9.0.1");
    w.say(4, json!({"do": "return", "token": token}));
    assert_eq!(w.get(4, "no")["why"], "token");
    w.say(4, json!({"do": "recover", "name": "anna", "code": "AAAAA-AAAAA-AAAAA-AAAAA", "password": "password-3"}));
    assert_eq!(w.get(4, "no")["why"], "code");
    // The code works once, however it is typed, and there is a new one afterwards.
    w.say(4, json!({"do": "recover", "name": "anna", "code": code.to_lowercase().replace('-', " "), "password": "password-3"}));
    let again = w.get(4, "in");
    assert_ne!(again["code"], code.as_str());
    w.connect(5, "10.9.0.1");
    w.say(5, json!({"do": "return", "token": newer}));
    assert_eq!(w.get(5, "no")["why"], "token");
    w.say(5, json!({"do": "recover", "name": "anna", "code": code, "password": "password-4"}));
    assert_eq!(w.get(5, "no")["why"], "code");
    // Everything about the person, and then nothing any more.
    w.say(4, json!({"do": "say", "text": "my line"}));
    w.say(4, json!({"do": "data"}));
    let data = w.get(4, "data")["data"].clone();
    assert!(data["account"]["name"] == "Anna" && data["chat"][0]["text"] == "my line" && !data.to_string().contains("argon2"));
    w.say(4, json!({"do": "delete", "password": "password-3"}));
    assert_eq!(w.get(4, "out")["why"], "deleted");
    w.say(5, json!({"do": "register", "name": "Anna", "password": "password-1", "terms": w.terms}));
    assert_eq!(w.get(5, "no")["why"], "taken");
    assert!(w.store().lines().unwrap().is_empty());
}

#[test]
fn new_terms_have_to_be_accepted() {
    let mut w = World::new(|_| {});
    w.register(1, "Anna");
    w.store().accept_terms(1, "an older version").unwrap();
    w.connect(2, "10.0.0.9");
    w.say(2, json!({"do": "login", "name": "Anna", "password": "password-1"}));
    assert_eq!(w.get(2, "terms_needed")["version"], w.terms.as_str());
    w.say(2, json!({"do": "say", "text": "x"}));
    assert_eq!(w.get(2, "no")["why"], "busy");
    w.say(2, json!({"do": "terms"}));
    assert!(w.get(2, "terms")["texts"]["de"]["privacy"].as_str().unwrap().contains("Datenschutz"));
    w.say(2, json!({"do": "accept", "terms": w.terms}));
    assert_eq!(w.get(2, "in")["name"], "Anna");
}

#[test]
fn too_much_is_too_much() {
    let mut w = World::new(|c| {
        c.registrations_per_hour = 2;
        c.logins_per_minute = 5;
    });
    w.connect(1, "2001:db8:1:2::1");
    w.connect(2, "2001:db8:1:2:ffff::9");
    for (link, name, good) in [(1, "Anna", true), (2, "Bert", true)] {
        w.say(link, json!({"do": "register", "name": name, "password": "password-1", "terms": w.terms}));
        assert_eq!(w.find(link, "in").is_some(), good);
    }
    w.connect(3, "2001:db8:1:2::77");
    w.say(3, json!({"do": "register", "name": "Carl", "password": "password-1", "terms": w.terms}));
    assert_eq!(w.get(3, "no")["why"], "too_many_accounts");
    for _ in 0..5 {
        w.say(3, json!({"do": "login", "name": "Anna", "password": "guess-guess"}));
        assert_eq!(w.get(3, "no")["why"], "wrong");
    }
    w.say(3, json!({"do": "login", "name": "Anna", "password": "password-1"}));
    assert_eq!(w.get(3, "no")["why"], "too_many_logins");
    w.wait(61 * SECOND);
    w.say(3, json!({"do": "login", "name": "Anna", "password": "password-1"}));
    assert!(w.find(3, "in").is_some());
    // Writing without a pause is stopped, sending nonsense without end cuts the connection.
    for _ in 0..7 {
        w.say(2, json!({"do": "say", "text": "spam"}));
    }
    assert_eq!(w.get(2, "no")["why"], "fast");
    for _ in 0..90 {
        w.run(Event::Said { link: 2, text: "{".into() });
    }
    assert_eq!(w.get(2, "out")["why"], "flood");
    // Somebody who never says anything does not stay.
    w.connect(9, "10.1.1.1");
    w.wait(21 * MINUTE);
    assert_eq!(w.get(9, "out")["why"], "idle");
}

#[test]
fn people_talk() {
    let mut w = World::new(|c| c.words = vec!["dummy".into()]);
    w.register(1, "Anna");
    w.register(2, "Bert");
    assert_eq!(w.get(1, "person")["person"], json!({"name": "Bert", "role": 0, "rating": null, "state": "online", "muted": false}));
    w.say(1, json!({"do": "say", "text": "  hello\nall ", "me": true}));
    let said = w.get(2, "said");
    assert_eq!((&said["text"], &said["from"], &said["me"]), (&json!("helloall"), &json!("Anna"), &json!(true)));
    w.say(1, json!({"do": "whisper", "to": "BERT", "text": "psst"}));
    assert_eq!((w.get(2, "whisper")["text"].clone(), w.get(1, "whisper")["to"].clone()), (json!("psst"), json!("Bert")));
    w.say(2, json!({"do": "relate", "name": "anna", "ignored": true, "on": true}));
    assert_eq!(w.get(2, "related")["ignored"], json!(["Anna"]));
    w.say(1, json!({"do": "whisper", "to": "Bert", "text": "psst"}));
    assert!(w.find(2, "whisper").is_none());
    w.say(1, json!({"do": "relate", "name": "bert", "on": true}));
    assert_eq!(w.get(1, "related")["buddies"], json!(["Bert"]));
    w.say(1, json!({"do": "state", "state": "away"}));
    assert_eq!(w.get(2, "person")["person"]["state"], "away");
    // The history is there for whoever comes later, whispers are not in it.
    let welcome = w.register(3, "Carl");
    assert_eq!(welcome["history"].as_array().unwrap().len(), 1);
    // Three bad words are enough.
    for _ in 0..3 {
        w.say(2, json!({"do": "say", "text": "you dummy"}));
    }
    let heard = w.heard(2);
    assert!(heard.iter().any(|m| m["is"] == "muted" && m["reason"] == "words") && heard.iter().filter(|m| m["is"] == "no" && m["why"] == "words").count() == 3);
    w.say(2, json!({"do": "say", "text": "sorry"}));
    assert_eq!(w.get(2, "no")["why"], "muted");
    w.wait(10 * MINUTE + SECOND);
    assert!(w.find(2, "unmuted").is_some());
    w.say(2, json!({"do": "say", "text": "sorry"}));
    assert_eq!(w.get(1, "said")["text"], "sorry");
    w.run(Event::Closed { link: 2 });
    assert_eq!(w.get(1, "gone")["name"], "Bert");
}

#[test]
fn moderators_keep_order() {
    let mut w = World::new(|_| {});
    for (link, name) in [(1, "Boss"), (2, "Mod"), (3, "Bert"), (4, "Carl")] {
        w.register(link, name);
    }
    w.say(3, json!({"do": "kick", "name": "Carl"}));
    assert_eq!(w.get(3, "no")["why"], "role");
    // The operator makes somebody an administrator while the server runs.
    let store = w.store();
    store.set_role(store.find("boss").unwrap().unwrap().id, ADMINISTRATOR).unwrap();
    w.wait(SECOND);
    assert_eq!(w.get(3, "person")["person"]["role"], ADMINISTRATOR);
    w.say(1, json!({"do": "role", "name": "Mod", "role": MODERATOR}));
    assert_eq!(w.get(3, "event")["what"], "promoted");
    w.say(2, json!({"do": "role", "name": "Carl", "role": MODERATOR}));
    assert_eq!(w.get(2, "no")["why"], "role");
    w.say(2, json!({"do": "ban", "name": "Boss"}));
    assert_eq!(w.get(2, "no")["why"], "role");
    // Muting
    w.say(3, json!({"do": "say", "text": "something bad"}));
    let line = w.get(4, "said")["line"].clone();
    w.say(4, json!({"do": "complain", "name": "bert", "text": "is rude"}));
    assert_eq!(w.get(2, "complaint")["name"], "Bert");
    w.say(2, json!({"do": "remove", "line": line}));
    assert_eq!(w.get(4, "unsaid")["lines"], json!([line]));
    w.say(2, json!({"do": "mute", "name": "bert", "minutes": 5, "reason": "be nice"}));
    assert_eq!(w.get(3, "muted")["reason"], "be nice");
    // It lasts through another login.
    w.connect(5, "10.0.0.4");
    w.say(5, json!({"do": "login", "name": "Bert", "password": "password-1"}));
    assert_eq!(w.get(5, "in")["muted"]["reason"], "be nice");
    w.say(2, json!({"do": "sanctions"}));
    assert_eq!(w.get(2, "sanctions")["muted"][0]["name"], "Bert");
    w.say(2, json!({"do": "unmute", "name": "bert"}));
    assert!(w.find(5, "unmuted").is_some());
    // Kicking lets somebody come back, banning does not.
    w.say(2, json!({"do": "kick", "name": "bert", "reason": "calm down"}));
    assert_eq!(w.get(5, "out")["text"], "calm down");
    w.connect(6, "10.0.0.4");
    w.say(6, json!({"do": "login", "name": "Bert", "password": "password-1"}));
    assert!(w.find(6, "in").is_some());
    w.say(2, json!({"do": "ban", "name": "bert", "minutes": 60, "reason": "enough", "address": true}));
    let out = w.get(6, "out");
    assert_eq!((&out["why"], &out["text"]), (&json!("banned"), &json!("enough")));
    w.connect(7, "10.0.0.4");
    w.say(7, json!({"do": "register", "name": "Bert2", "password": "password-1", "terms": w.terms}));
    assert_eq!(w.get(7, "no")["why"], "banned");
    w.say(7, json!({"do": "login", "name": "Bert", "password": "password-1"}));
    assert_eq!(w.get(7, "out")["why"], "banned");
    w.wait(61 * MINUTE);
    w.connect(8, "10.0.0.4");
    w.say(8, json!({"do": "login", "name": "Bert", "password": "password-1"}));
    assert!(w.find(8, "in").is_some());
    // Subject and announcements
    w.say(2, json!({"do": "subject", "text": "Welcome!"}));
    w.say(2, json!({"do": "announce", "text": "Restart at noon"}));
    let heard = w.heard(4);
    assert!(heard.iter().any(|m| m["is"] == "subject" && m["text"] == "Welcome!") && heard.iter().any(|m| m["announce"] == true));
    w.say(2, json!({"do": "log"}));
    let log = w.get(2, "log")["lines"].as_array().unwrap().iter().map(|l| l["what"].as_str().unwrap().to_string()).collect::<Vec<_>>();
    assert_eq!(log, ["announce", "subject", "ban", "kick", "unmute", "mute", "remove", "complaint", "role"]);
}

#[test]
fn a_match_brings_two_computers_together() {
    let mut w = World::new(|_| {});
    for (link, name) in [(1, "Anna"), (2, "Bert"), (3, "Carl")] {
        w.register(link, name);
    }
    w.quiet();
    w.say(1, json!({"do": "host", "facts": facts("Anna's match", &["Anna"]), "locals": ["192.168.1.5", "nonsense"], "port": 20595}));
    let hosting = w.get(1, "hosting");
    let id = hosting["id"].clone();
    assert_eq!(w.get(2, "match")["match"]["facts"]["title"], "Anna's match");
    w.run(Event::Datagram { key: World::key(&hosting["token"]), from: "80.1.1.1:5001".parse().unwrap() });
    assert_eq!(w.get(1, "outside")["port"], 5001);
    // The title of another match cannot be the same.
    w.say(3, json!({"do": "host", "facts": facts("Anna's match", &["Carl"]), "port": 20595}));
    assert_eq!(w.get(3, "hosting")["title"], "Anna's match (2)");
    w.say(3, json!({"do": "unhost"}));
    // Nobody learns an address before the host agrees.
    w.say(2, json!({"do": "join", "id": id, "proof": "p", "locals": ["192.168.1.7"], "port": 40000}));
    let (joining, knock) = (w.get(2, "joining"), w.get(1, "knock"));
    assert_eq!((&knock["name"], &knock["proof"]), (&json!("Bert"), &json!("p")));
    w.run(Event::Datagram { key: World::key(&joining["token"]), from: "90.2.2.2:6002".parse().unwrap() });
    assert!(w.find(2, "way").is_none());
    w.say(3, json!({"do": "answer", "ticket": knock["ticket"]}));
    assert_eq!(w.get(3, "no")["why"], "no_match");
    w.say(1, json!({"do": "answer", "ticket": knock["ticket"]}));
    let (one, other) = (w.get(1, "way"), w.get(2, "way"));
    assert_eq!((&one["addresses"], &other["addresses"]), (&json!([["90.2.2.2", 6002]]), &json!([["80.1.1.1", 5001]])));
    assert!(one["relay"].as_str().unwrap().len() == 32 && one["relay"] != other["relay"] && one["pair"] == other["pair"]);
    // From the same house the inner address comes first.
    w.say(2, json!({"do": "join", "id": id, "locals": ["192.168.1.7"], "port": 40000}));
    let (joining, knock) = (w.get(2, "joining"), w.get(1, "knock"));
    w.say(1, json!({"do": "answer", "ticket": knock["ticket"]}));
    w.run(Event::Datagram { key: World::key(&joining["token"]), from: "80.1.1.1:6003".parse().unwrap() });
    assert_eq!(w.get(2, "way")["addresses"], json!([["192.168.1.5", 20595], ["80.1.1.1", 5001]]));
    // Refused, no answer, and a guest whose datagrams do not arrive.
    w.say(2, json!({"do": "join", "id": id, "port": 1}));
    let knock = w.get(1, "knock");
    w.say(1, json!({"do": "answer", "ticket": knock["ticket"], "problem": "net.problem.password"}));
    assert_eq!(w.get(2, "refused")["why"], "net.problem.password");
    w.say(2, json!({"do": "join", "id": id, "port": 1}));
    w.wait(16 * SECOND);
    assert_eq!(w.get(2, "refused")["why"], "no_answer");
    w.say(2, json!({"do": "join", "id": id, "port": 1}));
    let knock = w.get(1, "knock");
    w.say(1, json!({"do": "answer", "ticket": knock["ticket"]}));
    assert!(w.find(2, "way").is_none());
    w.wait(2 * SECOND);
    assert_eq!(w.get(2, "way")["addresses"], json!([["80.1.1.1", 5001]]));
    // An invitation
    w.say(1, json!({"do": "invite", "name": "carl"}));
    assert_eq!(w.get(3, "invited"), json!({"is": "invited", "by": "Anna", "id": id}));
    // The host loses the lobby for a moment: the match stays, and goes on under the same number.
    w.run(Event::Closed { link: 1 });
    w.wait(30 * SECOND);
    w.say(2, json!({"do": "join", "id": id, "port": 1}));
    assert_eq!(w.get(2, "no")["why"], "host_away");
    w.connect(4, "10.0.0.2");
    w.say(4, json!({"do": "login", "name": "Anna", "password": "password-1"}));
    w.say(4, json!({"do": "host", "facts": facts("Anna's match", &["Anna", "Bert"]), "port": 20595, "again": id}));
    assert_eq!((w.get(4, "hosting")["id"].clone(), w.find(2, "match_gone").is_none()), (id.clone(), true));
    w.run(Event::Closed { link: 4 });
    w.wait(91 * SECOND);
    assert_eq!(w.get(2, "match_gone")["id"], id);
}

#[test]
fn people_beside_the_server_are_reached_by_its_outside_address() {
    let mut w = World::new(|_| {});
    w.register(1, "Anna");
    w.register(2, "Bert");
    w.run(Event::Home(Some("70.7.7.7".parse().unwrap())));
    w.say(1, json!({"do": "host", "facts": facts("m", &["Anna"]), "locals": ["192.168.0.4"], "port": 20595}));
    let hosting = w.get(1, "hosting");
    w.run(Event::Datagram { key: World::key(&hosting["token"]), from: "192.168.0.4:20595".parse().unwrap() });
    w.say(2, json!({"do": "join", "id": hosting["id"], "port": 1}));
    let (joining, knock) = (w.get(2, "joining"), w.get(1, "knock"));
    w.run(Event::Datagram { key: World::key(&joining["token"]), from: "90.2.2.2:6002".parse().unwrap() });
    w.say(1, json!({"do": "answer", "ticket": knock["ticket"]}));
    assert_eq!(w.get(2, "way")["addresses"], json!([["70.7.7.7", 20595]]));
}

#[test]
fn somebody_says_when_datagrams_do_not_arrive() {
    let mut w = World::new(|_| {});
    for (link, name, address) in [(1, "Anna", "80.1.1.1"), (2, "Bert", "80.1.1.1"), (3, "Carl", "90.2.2.2")] {
        w.connect(link, address);
        w.say(link, json!({"do": "register", "name": name, "password": "password-1", "terms": w.terms}));
        w.get(link, "in");
    }
    w.say(1, json!({"do": "host", "facts": facts("m", &["Anna"]), "locals": ["192.168.0.4"], "port": 20595}));
    let id = w.get(1, "hosting")["id"].clone();
    w.wait(9 * SECOND);
    assert_eq!(w.get(1, "no")["why"], "no_udp");
    w.wait(9 * SECOND);
    assert!(w.find(1, "no").is_none());
    // Two people in the same house find each other in spite of that. Others do not learn the inner address.
    for (link, addresses) in [(2, json!([["192.168.0.4", 20595]])), (3, json!([]))] {
        w.say(link, json!({"do": "join", "id": id, "port": 1}));
        let knock = w.get(1, "knock");
        w.say(1, json!({"do": "answer", "ticket": knock["ticket"]}));
        w.wait(2 * SECOND);
        assert_eq!(w.get(link, "way")["addresses"], addresses);
    }
}

/// Two people begin a rated match. Returns its number.
fn rated(w: &mut World) -> Value {
    w.register(1, "Anna");
    w.register(2, "Bert");
    w.say(1, json!({"do": "host", "facts": facts("m", &["Anna", "Bert"]), "port": 20595}));
    let id = w.get(1, "hosting")["id"].clone();
    // The guest may be faster than the host.
    w.say(2, json!({"do": "begin", "id": id, "against": "anna"}));
    let mut running = facts("m", &["Anna", "Bert"]);
    running["running"] = true.into();
    w.say(1, json!({"do": "update", "facts": running}));
    assert!(w.find(2, "counts").is_none());
    w.say(1, json!({"do": "begin", "id": id, "against": "Bert"}));
    assert_eq!((w.get(1, "counts")["id"].clone(), w.get(2, "counts")["id"].clone()), (id.clone(), id.clone()));
    id
}

#[test]
fn a_rated_match_changes_the_ratings() {
    let mut w = World::new(|_| {});
    let id = rated(&mut w);
    w.wait(20 * MINUTE);
    w.say(2, json!({"do": "report", "id": id, "outcome": "won", "seconds": 1200}));
    assert!(w.find(1, "rated").is_none());
    w.say(1, json!({"do": "report", "id": id, "outcome": "lost", "seconds": 1200}));
    let told = w.get(2, "rated");
    assert_eq!((&told["winner"], &told["loser"]), (&json!({"name": "Bert", "before": 1200, "change": 78}), &json!({"name": "Anna", "before": 1200, "change": -78})));
    w.say(1, json!({"do": "profile", "name": "bert"}));
    let profile = w.get(1, "profile");
    assert_eq!((&profile["rating"], &profile["rank"], &profile["won"], &profile["played"], &profile["matches"][0]["map"]), (&json!(1278), &json!(1), &json!(1), &json!(1), &json!("random/mainland")));
    w.say(1, json!({"do": "board"}));
    let board = w.get(1, "board")["list"].clone();
    assert_eq!((&board[0]["name"], &board[1]["name"], &board[1]["rank"]), (&json!("Bert"), &json!("Anna"), &json!(2)));
}

#[test]
fn nobody_wins_a_rated_match_by_lying_or_leaving() {
    let mut w = World::new(|_| {});
    let id = rated(&mut w);
    for link in [1, 2] {
        w.say(link, json!({"do": "report", "id": id, "outcome": "won", "seconds": 100}));
    }
    assert_eq!(w.get(1, "void")["why"], "disagreement");
    // Bert disappears and never comes back.
    let mut w = World::new(|_| {});
    let id = rated(&mut w);
    w.wait(4 * MINUTE);
    w.say(2, json!({"do": "report", "id": id, "outcome": "cut", "seconds": 100}));
    w.run(Event::Closed { link: 2 });
    w.wait(MINUTE);
    w.say(1, json!({"do": "report", "id": id, "outcome": "won", "seconds": 160}));
    assert!(w.find(1, "rated").is_none());
    w.wait(5 * MINUTE);
    assert_eq!(w.get(1, "rated")["winner"]["name"], "Anna");
    // Bert wants to come back, but the host does not let them in.
    let mut w = World::new(|_| {});
    let id = rated(&mut w);
    w.say(2, json!({"do": "report", "id": id, "outcome": "cut", "seconds": 100}));
    w.say(2, json!({"do": "join", "id": id, "port": 1}));
    let knock = w.get(1, "knock");
    w.say(1, json!({"do": "answer", "ticket": knock["ticket"], "problem": "net.problem.banned"}));
    w.say(1, json!({"do": "report", "id": id, "outcome": "won", "seconds": 160}));
    assert_eq!(w.get(2, "void")["why"], "kept_out");
}

#[test]
fn open_rated_matches_survive_a_restart() {
    let mut w = World::new(|_| {});
    let id = rated(&mut w);
    w.say(1, json!({"do": "say", "text": "before"}));
    w.run(Event::Stop);
    assert_eq!(w.get(1, "out")["why"], "restart");
    let config = Config { registrations_per_hour: 0, logins_per_minute: 0, data: w.folder.clone(), ..Config::default() };
    let terms = Terms::load(&config);
    let now = w.hub.now;
    w.hub = Hub::new(Arc::new(config), w.store(), terms, Relay::default(), now).unwrap();
    for (link, name) in [(3, "Anna"), (4, "Bert")] {
        w.connect(link, "10.0.0.2");
        w.say(link, json!({"do": "login", "name": name, "password": "password-1"}));
        let welcome = w.get(link, "in");
        assert_eq!((&welcome["open"], &welcome["history"][0]["text"]), (&json!([id]), &json!("before")));
    }
    // The host shows the match again, which is still the same one. Nobody else can take its number.
    let mut again = facts("m", &["Anna", "Bert"]);
    again["running"] = true.into();
    w.say(4, json!({"do": "host", "facts": again, "port": 1, "again": id}));
    assert_ne!(w.get(4, "hosting")["id"], json!(id));
    w.say(3, json!({"do": "host", "facts": again, "port": 1, "again": id}));
    assert_eq!(w.get(3, "hosting")["id"], json!(id));
    w.wait(4 * MINUTE);
    w.say(3, json!({"do": "report", "id": id, "outcome": "won", "seconds": 5}));
    w.say(4, json!({"do": "report", "id": id, "outcome": "left", "seconds": 5}));
    assert_eq!(w.get(4, "rated")["winner"]["name"], "Anna");
}

#[test]
fn computers_and_strangers_do_not_count() {
    let mut w = World::new(|_| {});
    for (link, name) in [(1, "Anna"), (2, "Bert"), (3, "Carl")] {
        w.register(link, name);
    }
    let mut with_computer = facts("m", &["Anna", "Bert"]);
    with_computer["running"] = true.into();
    with_computer["places"].as_array_mut().unwrap().push(json!({"who": "computer"}));
    w.say(1, json!({"do": "host", "facts": with_computer, "port": 1}));
    let id = w.get(1, "hosting")["id"].clone();
    for (link, against) in [(1, "Bert"), (2, "Anna"), (3, "Anna")] {
        w.say(link, json!({"do": "begin", "id": id, "against": against}));
    }
    assert!(w.find(1, "counts").is_none() && w.find(3, "counts").is_none());
    w.say(3, json!({"do": "report", "id": id, "outcome": "won", "seconds": 5}));
    assert!(w.find(3, "rated").is_none());
}

fn report(w: &mut World, link: u64, id: &Value, outcome: &str) {
    w.say(link, json!({"do": "report", "id": id, "outcome": outcome, "seconds": 600}));
}

#[test]
fn the_other_game_is_asked_about_a_victory() {
    // Bert plays and does not know anything about a defeat.
    let mut w = World::new(|_| {});
    let id = rated(&mut w);
    w.wait(10 * MINUTE);
    report(&mut w, 1, &id, "won");
    assert_eq!(w.get(2, "claim")["id"], id);
    report(&mut w, 2, &id, "disputed");
    assert_eq!(w.get(1, "void")["why"], "disputed");
    // The same match cannot count anew.
    for (link, against) in [(1, "Bert"), (2, "Anna")] {
        w.say(link, json!({"do": "begin", "id": id, "against": against}));
    }
    assert!(w.find(1, "counts").is_none());
    // A game that says nothing at all.
    let mut w = World::new(|_| {});
    let id = rated(&mut w);
    w.wait(10 * MINUTE);
    report(&mut w, 1, &id, "won");
    w.wait(5 * MINUTE);
    assert_eq!(w.get(1, "void")["why"], "disagreement");
    // Bert's game crashes. Coming back to the lobby is not enough to be in the match again.
    for back in [false, true] {
        let mut w = World::new(|_| {});
        let id = rated(&mut w);
        w.wait(10 * MINUTE);
        w.run(Event::Closed { link: 2 });
        w.connect(3, "10.0.0.3");
        w.say(3, json!({"do": "login", "name": "Bert", "password": "password-1"}));
        assert_eq!(w.get(3, "in")["open"], json!([id]));
        w.wait(4 * MINUTE);
        report(&mut w, 1, &id, "won");
        assert!(w.find(3, "claim").is_none());
        if back {
            w.say(3, json!({"do": "resume", "id": id}));
            assert_eq!(w.get(3, "claim")["id"], id);
        }
        w.wait(MINUTE + SECOND);
        assert_eq!(w.find(3, "rated").is_some(), !back);
    }
}

#[test]
fn matches_that_mean_nothing_do_not_count() {
    let mut w = World::new(|c| c.rated_matches_per_day = 2);
    let id = rated(&mut w);
    w.wait(MINUTE);
    report(&mut w, 1, &id, "won");
    report(&mut w, 2, &id, "lost");
    assert_eq!(w.get(1, "void")["why"], "short");
    let mut running = facts("m", &["Anna", "Bert"]);
    running["running"] = true.into();
    for number in 0..3 {
        w.wait(MINUTE);
        w.say(1, json!({"do": "host", "facts": running, "port": 1}));
        let id = w.get(1, "hosting")["id"].clone();
        for (link, against) in [(1, "Bert"), (2, "Anna")] {
            w.say(link, json!({"do": "begin", "id": id, "against": against}));
        }
        if number == 2 {
            assert_eq!((w.get(1, "no")["why"].clone(), w.get(2, "no")["to"].clone()), (json!("often_rated"), json!("begin")));
            break;
        }
        assert!(w.find(1, "counts").is_some());
        w.wait(4 * MINUTE);
        report(&mut w, 1, &id, "won");
        report(&mut w, 2, &id, "lost");
        assert!(w.find(2, "rated").is_some());
    }
    // Two people with one address, if the operator does not want that.
    let mut w = World::new(|c| c.rate_same_house = false);
    for (link, name) in [(1, "Anna"), (2, "Bert")] {
        w.connect(link, "10.0.0.5");
        w.say(link, json!({"do": "register", "name": name, "password": "password-1", "terms": w.terms}));
        w.get(link, "in");
    }
    w.say(1, json!({"do": "host", "facts": running, "port": 1}));
    let id = w.get(1, "hosting")["id"].clone();
    for (link, against) in [(1, "Bert"), (2, "Anna")] {
        w.say(link, json!({"do": "begin", "id": id, "against": against}));
    }
    assert_eq!(w.get(2, "no")["why"], "same_house");
}

#[test]
fn nobody_can_be_locked_out_by_others() {
    let mut w = World::new(|c| c.logins_per_minute = 5);
    w.register(1, "Anna");
    w.run(Event::Closed { link: 1 });
    // Many computers try many passwords.
    for house in 0..40 {
        let link = 100 + house;
        w.connect(link, &format!("20.0.0.{house}"));
        for _ in 0..5 {
            w.say(link, json!({"do": "login", "name": "Anna", "password": "guess-guess"}));
        }
    }
    assert_eq!(w.get(139, "no")["why"], "too_many_logins");
    w.connect(2, "20.0.1.1");
    w.say(2, json!({"do": "login", "name": "Anna", "password": "password-1"}));
    assert_eq!(w.get(2, "no")["why"], "too_many_logins");
    // From where Anna has been before, it still works.
    w.connect(3, "10.0.0.2");
    w.say(3, json!({"do": "login", "name": "Anna", "password": "password-1"}));
    assert!(w.find(3, "in").is_some());
    // So do the things that need the password once more.
    w.say(3, json!({"do": "new_code", "password": "password-1"}));
    assert!(w.find(3, "account").is_some());
    // A name that cannot exist does not make any work.
    w.connect(4, "20.0.2.1");
    w.say(4, json!({"do": "login", "name": "no name", "password": "x"}));
    assert_eq!(w.get(4, "no")["why"], "wrong");
}

#[test]
fn nobody_can_flood_the_others() {
    let mut w = World::new(|_| {});
    for (link, name) in [(1, "Anna"), (2, "Bert"), (3, "Mod")] {
        w.register(link, name);
    }
    let store = w.store();
    store.set_role(store.find("mod").unwrap().unwrap().id, MODERATOR).unwrap();
    w.wait(SECOND);
    w.say(1, json!({"do": "host", "facts": facts("m", &["Anna"]), "port": 1}));
    w.quiet();
    // The others only hear of the first changes at once, and then of the newest one.
    for size in 0..60 {
        let mut changed = facts("m", &["Anna"]);
        changed["size"] = (100 + size).into();
        w.say(1, json!({"do": "update", "facts": changed}));
    }
    assert!(w.heard(2).len() < 10);
    w.wait(3 * SECOND);
    assert_eq!(w.get(2, "match")["match"]["facts"]["size"], 159);
    w.wait(SECOND);
    assert!(w.heard(2).is_empty());
    for turn in 0..15 {
        w.say(1, json!({"do": "state", "state": if turn % 2 == 0 { "away" } else { "online" }}));
    }
    assert!(w.heard(2).len() < 10);
    w.wait(6 * SECOND);
    assert_eq!(w.get(2, "person")["person"]["state"], "away");
    // Coming back does not help to complain more often.
    for link in [1, 11] {
        if link == 11 {
            w.connect(11, "10.0.0.2");
            w.say(11, json!({"do": "login", "name": "Anna", "password": "password-1"}));
        }
        for _ in 0..4 {
            w.say(link, json!({"do": "complain", "name": "Bert", "text": "is rude"}));
        }
    }
    assert_eq!(w.get(11, "no")["why"], "fast");
    assert_eq!(w.heard(3).iter().filter(|m| m["is"] == "complaint").count(), 5);
    // Whoever has been reported does not learn by whom.
    w.say(2, json!({"do": "data"}));
    let data = w.get(2, "data")["data"].to_string();
    assert!(data.contains("complaint") && !data.contains("Anna") && !data.contains("rude"), "{data}");
    for _ in 0..3 {
        w.say(2, json!({"do": "data"}));
    }
    assert_eq!(w.get(2, "no")["why"], "fast");
}

#[test]
fn muted_people_cannot_write_in_titles() {
    let mut w = World::new(|_| {});
    for (link, name) in [(1, "Anna"), (2, "Bert")] {
        w.register(link, name);
    }
    let store = w.store();
    store.punish(store.find("anna").unwrap().unwrap().id, false, None, "spam", "", 1).unwrap();
    w.wait(SECOND);
    let mut said = facts("Bert is stupid", &["Anna"]);
    said["map_title"] = "really stupid".into();
    said["places"].as_array_mut().unwrap().push(json!({"who": "computer", "name": "very stupid"}));
    w.say(1, json!({"do": "host", "facts": said, "port": 1}));
    let shown = w.get(2, "match")["match"]["facts"].clone();
    assert!(shown["title"] == "Anna" && !shown.to_string().contains("stupid"), "{shown}");
    // Names that nobody can have, and more than is needed, are not passed on at all.
    for (key, value) in [("places", json!([{"who": "person", "name": "not a name"}])), ("settings", json!((0..40).map(|n| (format!("key{n}"), "x".repeat(80).repeat(3))).collect::<std::collections::BTreeMap<_, _>>()))] {
        let mut bad = facts("m", &["Bert"]);
        bad[key] = value;
        w.say(2, json!({"do": "host", "facts": bad, "port": 1}));
        assert_eq!(w.get(2, "no")["why"], "nonsense", "{key}");
    }
}

#[test]
fn the_way_through_the_server_ends_with_the_match() {
    let relay = Relay::default();
    let mut w = World::new(|_| {});
    w.hub = Hub::new(Arc::new(Config { registrations_per_hour: 0, logins_per_minute: 0, data: w.folder.clone(), ..Config::default() }), w.store(), Terms::load(&Config::default()), relay.clone(), w.hub.now).unwrap();
    for (link, name) in [(1, "Anna"), (2, "Bert"), (3, "Carl")] {
        w.register(link, name);
    }
    let meet = |w: &mut World| {
        w.say(1, json!({"do": "host", "facts": facts("m", &["Anna"]), "port": 1}));
        let id = w.get(1, "hosting")["id"].clone();
        for link in [2, 3, 2] {
            w.say(link, json!({"do": "join", "id": id, "port": 1}));
            let knock = w.get(1, "knock");
            w.say(1, json!({"do": "answer", "ticket": knock["ticket"]}));
            w.wait(2 * SECOND);
            assert!(w.find(link, "way").is_some());
        }
    };
    // Whoever joins again does not need two ways.
    meet(&mut w);
    assert_eq!(relay.pairs(), 2);
    w.say(1, json!({"do": "unhost"}));
    w.wait(6 * SECOND);
    assert_eq!(relay.pairs(), 0);
    // A host who loses the lobby keeps the match for a while.
    w.wait(MINUTE);
    meet(&mut w);
    w.run(Event::Closed { link: 1 });
    w.wait(100 * SECOND);
    assert_eq!(relay.pairs(), 2);
    w.wait(11 * MINUTE);
    assert_eq!(relay.pairs(), 0);
    // An account that is deleted takes its ways with it.
    w.connect(1, "10.0.0.2");
    w.say(1, json!({"do": "login", "name": "Anna", "password": "password-1"}));
    meet(&mut w);
    w.say(2, json!({"do": "delete", "password": "password-1"}));
    assert_eq!(relay.pairs(), 1);
}

#[test]
fn codes_and_bans_are_not_lost() {
    let mut w = World::new(|_| {});
    let code = w.register(1, "Anna")["code"].clone();
    w.run(Event::Closed { link: 1 });
    // The new code is shown after the new terms have been accepted.
    w.store().accept_terms(1, "an older version").unwrap();
    w.connect(2, "10.0.0.9");
    w.say(2, json!({"do": "recover", "name": "Anna", "code": code, "password": "password-2"}));
    assert!(w.find(2, "terms_needed").is_some());
    // Meanwhile the operator gives out another password: then this login is not worth anything any more.
    let secret = w.store().find("anna").unwrap().unwrap().secret;
    w.store().set_secret(1, "something else").unwrap();
    w.say(2, json!({"do": "accept", "terms": w.terms}));
    assert_eq!(w.get(2, "no")["why"], "login");
    w.store().set_secret(1, &secret).unwrap();
    w.say(2, json!({"do": "login", "name": "Anna", "password": "password-2"}));
    w.say(2, json!({"do": "accept", "terms": w.terms}));
    assert_eq!(w.get(2, "in")["name"], "Anna");
    // A new password from the operator ends the session of whoever sits there.
    w.store().set_secret(1, "something else").unwrap();
    w.wait(SECOND);
    assert_eq!(w.get(2, "out")["why"], "elsewhere");
    w.store().set_secret(1, &secret).unwrap();
    // Forgiving somebody opens their house again as well.
    w.register(3, "Boss");
    let store = w.store();
    store.set_role(store.find("boss").unwrap().unwrap().id, ADMINISTRATOR).unwrap();
    w.connect(4, "10.0.0.9");
    w.say(4, json!({"do": "login", "name": "Anna", "password": "password-2"}));
    w.wait(SECOND);
    w.say(3, json!({"do": "ban", "name": "Anna", "address": true}));
    assert_eq!(w.get(4, "out")["why"], "banned");
    let try_it = |w: &mut World, link: u64| {
        w.connect(link, "10.0.0.9");
        w.say(link, json!({"do": "register", "name": format!("Other{link}"), "password": "password-1", "terms": w.terms}));
        w.find(link, "in").is_some()
    };
    assert!(!try_it(&mut w, 5));
    w.say(3, json!({"do": "unban", "name": "Anna"}));
    assert!(try_it(&mut w, 6));
}

#[test]
fn deleted_people_leave_nothing_behind() {
    let mut w = World::new(|c| c.backups = 1);
    w.register(1, "Anna");
    w.register(2, "Bert");
    w.say(1, json!({"do": "say", "text": "a secret word"}));
    w.quiet();
    // The operator deletes the account while the server runs.
    let store = w.store();
    store.delete(&store.find("anna").unwrap().unwrap()).unwrap();
    w.wait(SECOND);
    assert_eq!(w.get(1, "out")["why"], "deleted");
    assert!(w.find(2, "unsaid").is_some());
    let welcome = w.register(3, "Carl");
    assert_eq!(welcome["history"], json!([]));
    // Old copies go, also the ones of the installer.
    let old = w.folder.join("before-update-20200101-000000.sqlite");
    std::fs::write(&old, "old").unwrap();
    std::fs::File::options().write(true).open(&old).unwrap().set_modified(std::time::UNIX_EPOCH).unwrap();
    for _ in 0..3 {
        w.wait(24 * 60 * MINUTE);
    }
    let names: Vec<String> = std::fs::read_dir(w.folder.join("backups")).unwrap().map(|f| f.unwrap().file_name().into_string().unwrap()).collect();
    assert!(names.len() == 1 && names[0].ends_with(".sqlite") && !old.exists(), "{names:?}");
}
