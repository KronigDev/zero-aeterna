//! What a computer opponent has noted down about single objects: its own people and buildings, sources and targets.
use crate::place::Place;
use crate::regions::Region;
use serde::{Deserialize, Serialize};
use sim::obstacles::Id;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Role {
    Attack,
    Trader,
    SwitchToTrader,
    Worker,
    /// Protects somebody whose death would lose the match.
    Guard,
    GuardHealer,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Subrole {
    Defender,
    Idle,
    Builder,
    Completing,
    Walking,
    Attacking,
    Gatherer,
    Hunter,
    Fisher,
    Garrisoning,
}

/// Why somebody is inside a building or ship.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Shelter {
    Protection,
    Trade,
    Decay,
    Emergency,
    /// Waiting for an attack.
    Force,
}

/// Number of a town of the computer opponent.
pub type BaseId = i32;
/// For people: belongs to no attack, but could defend.
pub const FREE: i32 = -1;
/// For people: on the way to defend or into a building; nobody else may use them.
pub const BUSY: i32 = -2;
/// For people: on board of a ship.
pub const TRAVELS: i32 = -3;
/// For building sites: a new town has to grow around it.
pub const NEW_BASE: BaseId = -1;
/// For docks: a new town without a centre has to grow around it.
pub const NEW_OUTPOST: BaseId = -2;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
pub enum Aboard {
    /// Is meant to go on board of this ship.
    Boards(Id),
    /// Is inside.
    Inside,
}

#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct Note {
    pub role: Option<Role>,
    pub subrole: Option<Subrole>,
    pub former_subrole: Option<Subrole>,
    pub base: Option<BaseId>,
    /// This building is the centre of its town.
    pub is_anchor: bool,
    /// Number of an attack, or one of the special values above.
    pub plan: Option<i32>,
    /// Part of the attack.
    pub squad: Option<String>,
    /// Number of the army that fights this enemy or this defender belongs to.
    pub army: Option<u32>,

    pub gather: Option<u8>,
    pub supply: Option<Id>,
    /// Nobody could reach this source; try again later.
    pub unreachable_until: f64,
    pub approaching: Option<Id>,
    pub approaching_since: Option<f64>,
    pub approaching_from: Option<Place>,
    pub carried_before: f64,
    pub tried_again: Option<Id>,
    pub last_hunt: Option<f64>,
    pub next_move: f64,
    pub site: Option<Id>,
    pub treasure: Option<Id>,
    pub last_collected: Option<f64>,

    /// Number of the journey the unit is waiting for or takes part in, and of the one a ship is used for.
    pub journey: Option<u32>,
    pub transports: Option<u32>,
    pub aboard: Option<Aboard>,
    pub destination: Option<Place>,
    pub sea: Option<Region>,
    /// Whether a source of fish can be reached from the open sea.
    pub open_sea: Option<bool>,
    pub is_stationary: bool,
    pub previous_place: Option<Place>,
    pub previous_turn: u32,
    pub idle_place: Option<Place>,

    pub shelter: Option<Shelter>,
    pub holder: Option<Id>,
    pub shelter_since: Option<f64>,
    pub shelter_from: Option<Place>,
    pub holder_checked: Option<f64>,

    pub guards: Option<Id>,
    pub last_order: Option<f64>,
    pub route: Option<Route>,
    pub protects_ally: bool,
    /// Needed for the next phase.
    pub is_urgent: bool,
}

/// Two markets between which traders go back and forth.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Route {
    pub source: Id,
    pub target: Id,
    pub gain: f64,
    pub land: Option<Region>,
    pub sea: Option<Region>,
}

/// Notes for every object that has any.
#[derive(Default)]
pub struct Notes {
    list: Vec<Option<Box<Note>>>,
    empty: Note,
}

impl Notes {
    pub fn edit(&mut self, id: Id) -> &mut Note {
        let at = id as usize;
        if self.list.len() <= at {
            self.list.resize_with(at + 1, || None);
        }
        self.list[at].get_or_insert_default()
    }

    pub fn forget(&mut self, id: Id) {
        if let Some(note) = self.list.get_mut(id as usize) {
            *note = None;
        }
    }
}

impl std::ops::Index<Id> for Notes {
    type Output = Note;

    fn index(&self, id: Id) -> &Note {
        self.list.get(id as usize).and_then(Option::as_deref).unwrap_or(&self.empty)
    }
}

impl Serialize for Notes {
    fn serialize<S: serde::Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        let used: Vec<(Id, &Note)> = self.list.iter().enumerate().filter_map(|(id, note)| Some((id as Id, note.as_deref()?))).filter(|(_, note)| **note != self.empty).collect();
        used.serialize(serializer)
    }
}

impl<'de> Deserialize<'de> for Notes {
    fn deserialize<D: serde::Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let mut notes = Self::default();
        for (id, note) in Vec::<(Id, Note)>::deserialize(deserializer)? {
            *notes.edit(id) = note;
        }
        Ok(notes)
    }
}
