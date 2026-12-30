//! Fills a lobby without encryption with invented people, to look at it and to measure how much it can bear:
//! cargo run --release -p lobby --example crowd -- <address> <people> <matches> <seconds>

use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{Duration, Instant};

use futures_util::{SinkExt, StreamExt};
use serde_json::{Value, json};
use tokio::net::TcpStream;
use tokio_tungstenite::client_async;
use tokio_tungstenite::tungstenite::Message;

const NAMES: [&str; 24] = [
    "Leonidas", "Kleopatra", "Hannibal", "Ashoka", "Boudicca", "Themistokles", "Livia", "Vercingetorix", "Amanirenas", "Dareios", "Xanthippe", "Scipio", "Arminius", "Artemisia", "Perikles", "Hypatia", "Brennus", "Seleukos",
    "Cornelia", "Viriatus", "Shanakdakhete", "Modu", "Lysander", "Sappho",
];
const LINES: [&str; 10] = [
    "Hello everybody!", "Who wants to play 2v2 on Mainland?", "gg, that was close", "Anybody up for a rated match?", "The new elephants look great", "I am still learning, please be kind", "One more place in my match", "How do you beat an early rush?",
    "Build towers and walls, then phase up", "Back in ten minutes",
];
const MAPS: [(&str, &str); 6] = [("random/mainland", "Mainland"), ("random/alpine_lakes", "Alpine Lakes"), ("random/corsica", "Corsica"), ("random/oasis", "Oasis"), ("random/river_archipelago", "River Archipelago"), ("random/volcanic_lands", "Volcanic Lands")];
const CIVS: [&str; 15] = ["athen", "brit", "cart", "gaul", "germ", "han", "iber", "kush", "mace", "maur", "pers", "ptol", "rome", "sele", "spart"];

fn name(i: usize) -> String {
    NAMES.get(i).map_or_else(|| format!("{}{}", NAMES[i % NAMES.len()], i / NAMES.len() + 1), ToString::to_string)
}

fn facts(i: usize, running: bool) -> Value {
    let (map, title) = MAPS[i % MAPS.len()];
    let count = [2, 4, 8, 6, 2, 3][i % 6];
    let taken = if running { count } else { (count / 2).max(1) };
    let colours = ["153795", "961414", "56b41f", "e7c805", "32aaaa", "a050a0", "dc7810", "404040"];
    let places: Vec<Value> = (0..count)
        .map(|p| {
            let who = if p < taken { if p == 0 || p % 3 == 1 { "person" } else { "computer" } } else { "open" };
            json!({"who": who, "name": if p == 0 { name(i) } else if who == "person" { name(i + 8 + p) } else { String::new() }, "civ": CIVS[(i * 3 + p) % CIVS.len()], "team": if count > 3 { (p % 2) as i64 } else { -1 }, "colour": colours[p], "level": 3, "behaviour": "balanced", "here": !(running && p == 1 && i % 4 == 1), "state": ""})
        })
        .collect();
    let size = [128, 192, 256, 320][i % 4];
    let watchers = if running { vec![name(i + 16)] } else { vec![] };
    json!({"title": format!("Match of {}", name(i)), "version": env!("CARGO_PKG_VERSION"), "kind": "random", "map": map, "map_title": title, "size": size, "conditions": ["conquest"], "password": i % 3 == 2, "running": running, "rated": count == 2 && i.is_multiple_of(2), "stored": false, "places": places, "watchers": watchers, "settings": {"resources": 300, "population": 200, "population_kind": "player", "ceasefire": 0, "speed": 1.0, "teams_locked": true, "nomad": i == 3}})
}

#[tokio::main]
async fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let number = |i: usize, usual: usize| args.get(i).and_then(|a| a.parse().ok()).unwrap_or(usual);
    let address = args.first().cloned().unwrap_or_else(|| "127.0.0.1:20597".into());
    let (people, matches, seconds) = (number(1, 24), number(2, 6), number(3, 60));
    let (said, heard, slowest) = (Arc::new(AtomicU64::new(0)), Arc::new(AtomicU64::new(0)), Arc::new(AtomicU64::new(0)));
    let begun = Instant::now();
    let mut tasks = Vec::new();
    for i in 0..people {
        let (address, said, heard, slowest) = (address.clone(), said.clone(), heard.clone(), slowest.clone());
        tasks.push(tokio::spawn(async move {
            tokio::time::sleep(Duration::from_millis(i as u64 * 15)).await;
            let stream = TcpStream::connect(&address).await.ok()?;
            let (mut socket, _) = client_async("ws://lobby/", stream).await.ok()?;
            let mut clock = tokio::time::interval(Duration::from_millis(9000 + (i as u64 * 137) % 6000));
            clock.tick().await;
            let mut round = i;
            loop {
                let mut say = Vec::new();
                tokio::select! {
                    message = socket.next() => {
                        let Ok(Message::Text(text)) = message? else { continue };
                        let message: Value = serde_json::from_str(&text).ok()?;
                        match message["is"].as_str()? {
                            "hello" => {
                                say.push(json!({"do": "hello", "protocol": 1, "version": env!("CARGO_PKG_VERSION")}));
                                say.push(json!({"do": "register", "name": name(i), "password": "invented people", "terms": message["terms"], "remember": false}));
                            }
                            "no" if message["to"] == "register" => say.push(json!({"do": "login", "name": name(i), "password": "invented people", "remember": false})),
                            "in" => {
                                let state = if i < matches { "playing" } else { ["online", "online", "away"][i % 3] };
                                say.push(json!({"do": "state", "state": state}));
                                if i < matches {
                                    say.push(json!({"do": "host", "facts": facts(i, i % 2 == 1), "locals": [], "port": 20595}));
                                }
                            }
                            "said" => {
                                heard.fetch_add(1, Ordering::Relaxed);
                                if let Some(at) = message["text"].as_str().and_then(|t| t.rsplit_once('~')).and_then(|(_, at)| at.parse::<u128>().ok()) {
                                    slowest.fetch_max((begun.elapsed().as_millis().saturating_sub(at)) as u64, Ordering::Relaxed);
                                }
                            }
                            _ => {}
                        }
                    }
                    _ = clock.tick() => {
                        round += 1;
                        let line = LINES[round % LINES.len()];
                        said.fetch_add(1, Ordering::Relaxed);
                        let text = if people > 40 { format!("{line} ~{}", begun.elapsed().as_millis()) } else { line.to_string() };
                        say.push(json!({"do": "say", "text": text}));
                    }
                }
                for one in say {
                    socket.send(Message::text(one.to_string())).await.ok()?;
                }
            }
            #[allow(unreachable_code)]
            Some(())
        }));
    }
    tokio::time::sleep(Duration::from_secs(seconds as u64)).await;
    let alive = tasks.iter().filter(|t| !t.is_finished()).count();
    println!("{alive} of {people} people are still there; {} lines said, {} received, the slowest after {} ms", said.load(Ordering::Relaxed), heard.load(Ordering::Relaxed), slowest.load(Ordering::Relaxed));
}
