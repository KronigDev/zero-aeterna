//! Whole matches between computer opponents without a display.
#![allow(dead_code)]
use ai::Computers;
use data::map::Map;
use sim::commands::Command;
use sim::fixed::{Fixed, Vec2};
use sim::obstacles::Id;
use sim::players::State;
use sim::setup::{PlayerSettings, Settings, start};
use sim::world::{Event, World};
use std::collections::BTreeSet;
use std::path::Path;
use std::time::{Duration, Instant};

/// Turns in a minute.
pub const MINUTE: usize = 300;

/// What a player has achieved, for comparisons.
#[derive(Clone, Debug, Default)]
pub struct Milestones {
    /// People at the end of every minute.
    pub population: Vec<i32>,
    /// Second in which the town and the city phase were reached.
    pub town: Option<u64>,
    pub city: Option<u64>,
    /// Second in which enough had struck at an enemy outside of the own land to call it an attack.
    pub first_attack: Option<u64>,
    pub ended: Option<(u64, State)>,
    /// How many units of other players were killed, and buildings of others destroyed or captured.
    pub killed: usize,
    pub razed: usize,
    /// How often somebody has gone ashore, or a trader has reached a market.
    pub landings: usize,
    pub trades: usize,
    pub technologies: usize,
    /// Civic centres that were built or captured.
    pub towns: usize,
}

pub struct Contest {
    pub world: World,
    pub computers: Computers,
    pub milestones: Vec<Milestones>,
    /// Who has struck at an enemy outside of the own land, for each player.
    raiders: Vec<BTreeSet<Id>>,
    /// Everything that was ordered in the last turn.
    pub orders: Vec<(u8, Command)>,
    pub said: Vec<(u8, ai::chat::Message)>,
    /// Longest time that thinking has taken for each minute, and the sum of all.
    pub slowest: Vec<Duration>,
    pub thinking: Duration,
    pub stepping: Duration,
}

/// Number of player, people, difficulty (or none for somebody who does nothing) and behaviour.
pub struct Seat {
    pub civ: String,
    pub difficulty: Option<i32>,
    pub behaviour: String,
    pub team: i32,
}

/// Written like `athen:3:aggressive:1`, everything after the people can be left out. Without a difficulty the player does nothing.
pub fn seat(text: &str) -> Seat {
    let mut parts = text.split(':');
    let civ = parts.next().unwrap_or_default().to_owned();
    let difficulty = parts.next().and_then(|d| d.parse().ok());
    let behaviour = parts.next().filter(|b| !b.is_empty()).unwrap_or("random").to_owned();
    Seat { civ, difficulty, behaviour, team: parts.next().and_then(|t| t.parse().ok()).unwrap_or(-1) }
}

fn create(root: &Path, script: &str, seats: &[Seat], seed: u32) -> Map {
    let (script, size) = script.split_once(':').unwrap_or((script, "192"));
    let players: Vec<_> = std::iter::once(serde_json::Value::Null).chain(seats.iter().map(|seat| serde_json::json!({ "Civ": seat.civ, "Team": seat.team }))).collect();
    let request = maps::Request { script: script.to_owned(), size: size.parse().unwrap(), seed, settings: serde_json::json!({ "PlayerData": players, "Seed": seed }) };
    maps::generate(root, &request, &|_, _| {}).expect("the map can be made")
}

impl Contest {
    /// Map like `skirmishes/acropolis_bay_2p` or `random/mainland:192` with the size of a new map.
    pub fn new(map: &str, seats: &[Seat], seed: u32, change: impl FnOnce(&mut Settings)) -> Self {
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../data");
        let map = match map.strip_prefix("random/") {
            Some(script) => create(&root, script, seats, seed),
            None => Map::load(&root.join("maps").join(map)).expect("the map can be read"),
        };
        let mut settings = Settings::read(&map.settings).expect("the map has settings");
        settings.seed = seed;
        settings.victory_conditions = vec!["conquest".to_owned()];
        (settings.wonder_duration, settings.relic_duration, settings.relic_count) = (Some(10.0), Some(10.0), Some(2));
        settings.player_data = vec![None];
        settings.player_data.extend(seats.iter().map(|seat| {
            Some(PlayerSettings {
                civ: Some(seat.civ.clone()),
                team: Some(seat.team),
                computer: seat.difficulty.map(|_| "petra".to_owned()),
                difficulty: seat.difficulty,
                behaviour: Some(seat.behaviour.clone()),
                ..PlayerSettings::default()
            })
        }));
        change(&mut settings);
        let world = start(&root.join("simulation"), &map, &settings).expect("the match can start").world;
        let computers = Computers::new(&world, &ai::computer_players(&settings), u64::from(seed));
        let milestones = vec![Milestones::default(); world.players.len()];
        Self { world, computers, raiders: vec![BTreeSet::new(); milestones.len()], milestones, orders: Vec::new(), said: Vec::new(), slowest: vec![Duration::ZERO], thinking: Duration::ZERO, stepping: Duration::ZERO }
    }

    /// Put a building into the world before the match goes on, so that everybody knows about it.
    pub fn put(&mut self, kind: &str, owner: u8, place: Vec2) {
        self.world.events.clear();
        self.world.add(kind, owner, place, Fixed::ZERO).expect("this kind exists");
        self.world.update_ground();
        self.orders.extend(self.computers.think(&self.world));
    }

    pub fn turn(&mut self) {
        let clock = Instant::now();
        self.world.events.clear();
        for (player, command) in std::mem::take(&mut self.orders) {
            self.world.command(player, &command);
        }
        self.world.step();
        self.stepping += clock.elapsed();
        let clock = Instant::now();
        self.orders = self.computers.think(&self.world);
        let time = clock.elapsed();
        self.thinking += time;
        self.said.extend(self.computers.take_messages());
        if let Some(slowest) = self.slowest.last_mut() {
            *slowest = time.max(*slowest);
        }
        self.record();
    }

    fn record(&mut self) {
        let second = self.world.time / 1_000_000;
        let world = &self.world;
        let list = &mut self.milestones;
        for event in &world.events {
            match event {
                Event::Died { owner, by: Some(by), kind, .. } if *owner != 0 && by != owner => {
                    let count = &mut list[*by as usize];
                    *(if kind.motion.is_some() { &mut count.killed } else { &mut count.razed }) += 1;
                }
                Event::Captured { from, to, kind, .. } => {
                    list[*to as usize].razed += usize::from(*from != 0);
                    list[*to as usize].towns += usize::from(kind.name.contains("civil_centre"));
                }
                Event::Finished(id) => {
                    if let Some(building) = world.object(*id) && building.kind.name.contains("civil_centre") {
                        list[building.owner as usize].towns += 1;
                    }
                }
                Event::Ungarrisoned(id, from) => {
                    if let (Some(unit), Some(holder)) = (world.object(*id), world.object(*from)) {
                        list[unit.owner as usize].landings += usize::from(holder.kind.motion.is_some());
                    }
                }
                Event::Traded(id, ..) => {
                    if let Some(trader) = world.object(*id) {
                        list[trader.owner as usize].trades += 1;
                    }
                }
                Event::Researched(player, _) => list[*player as usize].technologies += 1,
                Event::Attacked { target, attacker, by, .. } => {
                    let Some(place) = world.place_in_world(*target) else { continue };
                    let owner = world.object(*target).map_or(0, |o| o.owner);
                    if owner != 0 && *by != 0 && world.is_enemy(*by, owner) && world.territories.owner(place) != *by {
                        let raiders = &mut self.raiders[*by as usize];
                        raiders.insert(*attacker);
                        if raiders.len() >= 5 {
                            list[*by as usize].first_attack.get_or_insert(second);
                        }
                    }
                }
                _ => {}
            }
        }
        let is_minute = world.time.is_multiple_of(60_000_000);
        for (player, milestones) in world.players.iter().zip(&mut self.milestones).skip(1) {
            let has = |phase: &str| player.researched.iter().any(|t| t.starts_with(phase));
            if has("phase_town") {
                milestones.town.get_or_insert(second);
            }
            if has("phase_city") {
                milestones.city.get_or_insert(second);
            }
            if player.state != State::Active {
                milestones.ended.get_or_insert((second, player.state));
            }
            if is_minute {
                milestones.population.push(player.population + player.reserved);
            }
        }
        if is_minute {
            self.slowest.push(Duration::ZERO);
        }
    }

    pub fn minutes(&mut self, count: usize) {
        for _ in 0..count * MINUTE {
            if self.is_over() {
                return;
            }
            self.turn();
        }
    }

    pub fn is_over(&self) -> bool {
        self.world.players.iter().skip(1).all(|p| p.state != State::Active)
    }

    /// Where the first object of a player stands whose kind contains a text.
    pub fn place_of(&self, player: u8, kind: &str) -> Vec2 {
        let found = self.world.objects.iter().flatten().find(|o| o.owner == player && o.kind.name.contains(kind));
        self.world.place_in_world(found.expect("nothing like this").id).unwrap()
    }

    /// Number of finished buildings of a player whose kind contains a text.
    pub fn count(&self, player: u8, kind: &str) -> usize {
        self.world.objects.iter().flatten().filter(|o| o.owner == player && o.foundation.is_none() && o.kind.name.contains(kind)).count()
    }
}
