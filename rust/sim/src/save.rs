//! Saved matches: the complete state of a world as bytes, so that a restored match goes on exactly like the original one.
use crate::bits::Bits;
use crate::fixed::Fixed;
use crate::kind::{Kind, Words};
use crate::kinds::Modifier;
use crate::motion::Body;
use crate::obstacles::{Id, Obstacles};
use crate::players::Player;
use crate::random::Random;
use crate::rules::{Race, Rules};
use crate::scripts::Scripts;
use crate::sight::Eyes;
use crate::combat::Shot;
use crate::territory::{Center, Patch};
use crate::commands::Wish;
use crate::world::{Lookup, Object, World};
use serde::{Deserialize, Deserializer, Serialize};
use std::cell::RefCell;
use std::collections::{BTreeMap, HashMap};
use std::sync::Arc;

/// Rises when old files cannot be read any more.
const VERSION: u32 = 3;

thread_local! {
    /// Kinds that were met while saving, with their numbers, or the ones that were read before everything else.
    static TABLE: RefCell<(HashMap<*const Kind, u32>, Vec<Arc<Kind>>)> = RefCell::default();
}

/// Many objects share a kind, so only its number is written with each of them.
pub mod kind {
    use super::*;
    use serde::Serializer;

    pub fn serialize<S: Serializer>(kind: &Arc<Kind>, serializer: S) -> Result<S::Ok, S::Error> {
        let number = TABLE.with_borrow_mut(|(numbers, list)| {
            *numbers.entry(Arc::as_ptr(kind)).or_insert_with(|| {
                list.push(kind.clone());
                list.len() as u32 - 1
            })
        });
        serializer.serialize_u32(number)
    }

    pub fn deserialize<'de, D: Deserializer<'de>>(deserializer: D) -> Result<Arc<Kind>, D::Error> {
        let number = u32::deserialize(deserializer)?;
        TABLE.with_borrow(|(_, list)| list.get(number as usize).cloned()).ok_or_else(|| serde::de::Error::custom("unknown kind"))
    }
}

/// A text of the program itself. There are only a few of them, so those that were read may stay in memory.
#[derive(Clone, Copy, Debug, Serialize)]
pub struct Lasting(pub &'static str);

impl<'de> Deserialize<'de> for Lasting {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        String::deserialize(deserializer).map(|text| Self(text.leak()))
    }
}

#[derive(Serialize)]
struct Written<'a> {
    objects: &'a [Option<Object>],
    bodies: &'a [Option<Body>],
    players: &'a [Player],
    time: u64,
    resting: &'a Lookup,
    moving: &'a Lookup,
    obstacles: &'a Obstacles,
    blocked: Vec<&'a Bits>,
    shots: &'a [Shot],
    random: &'a Random,
    owners: &'a [u8],
    connected: &'a [bool],
    centers: &'a BTreeMap<Id, (Center, Patch)>,
    counts: &'a [u32],
    territory_version: u32,
    eyes: &'a [Eyes],
    barter: [Fixed; 4],
    rules: &'a Rules,
    race: &'a Race,
    wishes: &'a [Wish],
    modifiers: &'a [Vec<Modifier>],
    versions: &'a [u32],
    water: Fixed,
    scripts: &'a Scripts,
}

#[derive(Deserialize)]
struct Read {
    objects: Vec<Option<Object>>,
    bodies: Vec<Option<Body>>,
    players: Vec<Player>,
    time: u64,
    resting: Lookup,
    moving: Lookup,
    obstacles: Obstacles,
    blocked: Vec<Bits>,
    shots: Vec<Shot>,
    random: Random,
    owners: Vec<u8>,
    connected: Vec<bool>,
    centers: BTreeMap<Id, (Center, Patch)>,
    counts: Vec<u32>,
    territory_version: u32,
    eyes: Vec<Eyes>,
    barter: [Fixed; 4],
    rules: Rules,
    race: Race,
    wishes: Vec<Wish>,
    modifiers: Vec<Vec<Modifier>>,
    versions: Vec<u32>,
    water: Fixed,
    scripts: Scripts,
}

impl World {
    /// The state between two turns.
    pub fn save(&self) -> Result<Vec<u8>, String> {
        TABLE.with_borrow_mut(|table| *table = Default::default());
        let state = postcard::to_stdvec(&Written {
            objects: &self.objects,
            bodies: &self.bodies,
            players: &self.players,
            time: self.time,
            resting: &self.resting,
            moving: &self.moving,
            obstacles: &self.obstacles,
            blocked: self.ground.blocked(),
            shots: &self.shots,
            random: &self.random,
            owners: &self.territories.owners,
            connected: &self.territories.connected,
            centers: &self.territories.centers,
            counts: &self.territories.counts,
            territory_version: self.territories.version,
            eyes: &self.sight.eyes,
            barter: self.barter,
            rules: &self.rules,
            race: &self.race,
            wishes: &self.wishes,
            modifiers: &self.kinds.modifiers,
            versions: &self.kinds.versions,
            water: self.ground.water(),
            scripts: &self.scripts,
        }).map_err(|e| e.to_string())?;
        let (_, kinds) = TABLE.take();
        let kinds: Vec<&Kind> = kinds.iter().map(|k| &**k).collect();
        postcard::to_stdvec(&(VERSION, &self.kinds.words, kinds, state)).map_err(|e| e.to_string())
    }

    /// Continue a saved match. The world must have been set up with the same map and the same settings.
    pub fn restore(&mut self, bytes: &[u8]) -> Result<(), String> {
        let (version, rest) = postcard::take_from_bytes::<u32>(bytes).map_err(|e| e.to_string())?;
        if version != VERSION {
            return Err("this match was saved by another version of the game".to_owned());
        }
        let (words, kinds, state): (Words, Vec<Kind>, Vec<u8>) = postcard::from_bytes(rest).map_err(|e| e.to_string())?;
        TABLE.set((HashMap::new(), kinds.into_iter().map(Arc::new).collect()));
        let read = postcard::from_bytes::<Read>(&state).map_err(|e| e.to_string());
        TABLE.take();
        let read = read?;
        if read.players.len() != self.players.len() || read.owners.len() != self.territories.owners.len() {
            return Err("this match was saved on another map".to_owned());
        }
        if read.water != self.ground.water() {
            self.ground.set_water(read.water);
        }
        self.ground.restore_blocked(read.blocked)?;
        self.kinds.words = words;
        self.kinds.modifiers = read.modifiers;
        self.kinds.versions = read.versions;
        self.kinds.changed.clear();
        self.objects = read.objects;
        self.bodies = read.bodies;
        self.players = read.players;
        self.time = read.time;
        self.resting = read.resting;
        self.moving = read.moving;
        self.obstacles = read.obstacles;
        self.shots = read.shots;
        self.random = read.random;
        self.territories.owners = read.owners;
        self.territories.connected = read.connected;
        self.territories.centers = read.centers;
        self.territories.counts = read.counts;
        self.territories.version = read.territory_version;
        self.sight.eyes = read.eyes;
        self.barter = read.barter;
        self.rules = read.rules;
        self.race = read.race;
        self.wishes = read.wishes;
        self.scripts = read.scripts;
        self.events.clear();
        Ok(())
    }
}
