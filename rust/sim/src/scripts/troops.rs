//! Troops that appear from nowhere for the scripts of maps, and orders for them.
use crate::arms::Stance;
use crate::commands::{Duty, Hunt};
use crate::fixed::{Fixed, Vec2};
use crate::kind::{Classes, Shape};
use crate::obstacles::Id;
use crate::random::Random;
use crate::world::{GAIA, World};
use serde::{Deserialize, Serialize};

/// Kinds that share a troop: a fixed number of them, or a part of all by weight.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub(super) struct Part {
    pub names: Vec<String>,
    pub count: usize,
    pub weight: f64,
}

impl Part {
    pub fn fixed(names: &[String], count: usize) -> Self {
        Self { names: names.to_vec(), count, weight: 0.0 }
    }

    pub fn weighted(names: &[String], weight: f64) -> Self {
        Self { names: names.to_vec(), count: 0, weight }
    }
}

/// Which kinds a script asks for besides their classes.
#[derive(Clone, Copy, Debug, Default)]
pub(super) struct Wanted<'a> {
    /// "packed" or "unpacked" for engines that can be both.
    pub pack: Option<&'a str>,
    /// Those without any rank always belong to it.
    pub rank: Option<&'a str>,
    pub without_barracks: bool,
}

/// Share `total` out among the names by chance.
pub(super) fn mix(random: &mut Random, names: &[String], total: usize) -> Vec<(String, usize)> {
    let shares: Vec<f64> = names.iter().map(|_| random.fraction()).collect();
    let sum: f64 = shares.iter().sum();
    let mut left = total;
    let mut mixed = Vec::new();
    for (at, name) in names.iter().enumerate() {
        let count = if at + 1 == names.len() { left } else { left.min((shares[at] / sum.max(1e-9) * total as f64).round() as usize) };
        if count > 0 {
            mixed.push((name.clone(), count));
            left -= count;
        }
    }
    mixed
}

/// First the fixed numbers, then the rest by weight.
pub(super) fn compose(random: &mut Random, parts: &[Part], total: usize) -> Vec<(String, usize)> {
    let mut left = total;
    let mut troop: Vec<(String, usize)> = Vec::new();
    let mut add = |random: &mut Random, names: &[String], count: usize, left: &mut usize| {
        for (name, count) in mix(random, names, count) {
            match troop.iter_mut().find(|t| t.0 == name) {
                Some(known) => known.1 += count,
                None => troop.push((name, count)),
            }
            *left -= count;
        }
    };
    let parts: Vec<&Part> = parts.iter().filter(|p| !p.names.is_empty()).collect();
    for part in parts.iter().filter(|p| p.count > 0) {
        add(random, &part.names, part.count.min(left), &mut left);
    }
    let weighted: Vec<&&Part> = parts.iter().filter(|p| p.weight > 0.0).collect();
    let sum: f64 = weighted.iter().map(|p| p.weight).sum();
    for (at, part) in weighted.iter().enumerate() {
        let count = if at + 1 == weighted.len() { left } else { left.min((part.weight / sum * total as f64).round() as usize) };
        add(random, &part.names, count, &mut left);
    }
    troop
}

impl World {
    /// All units of a people that belong to these classes.
    pub(super) fn names_of(&mut self, classes: &str, civ: &str, wanted: Wanted) -> Vec<String> {
        let classes = Classes::read(classes, &mut self.kinds.words);
        let folder = if civ == "gaia" { "units".to_owned() } else { format!("units/{civ}") };
        self.kinds.names(&folder).into_iter().filter(|name| {
            if wanted.without_barracks && name.ends_with("_barracks") {
                return false;
            }
            let Some(node) = self.kinds.node(name) else { return false };
            let differs = |path: &str, wish: Option<&str>| wish.is_some_and(|wish| node.text_at(path).is_some_and(|text| text != wish));
            if node.text_at("Identity/Civ") != Some(civ) || differs("Identity/Rank", wanted.rank) || differs("Pack/State", wanted.pack) {
                return false;
            }
            self.kinds.get(name).is_ok_and(|kind| classes.matches(&kind.classes))
        }).collect()
    }

    /// Those that belong to the classes.
    pub(super) fn matching(&mut self, ids: &[Id], classes: &str) -> Vec<Id> {
        let classes = Classes::read(classes, &mut self.kinds.words);
        ids.iter().copied().filter(|id| self.object(*id).is_some_and(|o| classes.matches(&o.kind.classes))).collect()
    }

    /// Everything of the players, but nothing of gaia, that belongs to the classes and stands on the map.
    pub(super) fn of_all_players(&mut self, classes: &str) -> Vec<Id> {
        let ids: Vec<Id> = self.objects.iter().flatten().filter(|o| o.owner != GAIA && o.inside.is_none() && o.formation.is_none()).map(|o| o.id).collect();
        self.matching(&ids, classes)
    }

    /// Units appear around a place.
    pub(super) fn spawn_at(&mut self, place: Vec2, name: &str, count: usize, owner: u8) -> Vec<Id> {
        let Ok(kind) = self.kinds.of(name, owner, &[]) else { return Vec::new() };
        (0..count).filter_map(|_| {
            let free = self.free_place_around(place, Fixed::ZERO, Shape::Circle(Fixed::int(2)), &kind, None).unwrap_or(place);
            self.add(name, owner, free, Fixed::ZERO).ok()
        }).collect()
    }

    /// Units appear beside a building of the same owner.
    pub(super) fn spawn_around(&mut self, source: Id, name: &str, count: usize) -> Vec<Id> {
        let Some(owner) = self.object(source).map(|o| o.owner) else { return Vec::new() };
        (0..count).filter_map(|_| self.spawn_beside(source, name, owner).or_else(|| {
            let place = self.place_in_world(source)?;
            self.add(name, owner, place, Fixed::ZERO).ok()
        })).collect()
    }

    /// Units appear inside a building or ship as long as there is room.
    pub(crate) fn spawn_inside(&mut self, holder: Id, name: &str, count: usize) -> Vec<Id> {
        self.spawn_into(holder, name, count, Self::garrison)
    }

    fn spawn_into(&mut self, holder: Id, name: &str, count: usize, enter: fn(&mut Self, Id, Id) -> bool) -> Vec<Id> {
        let mut new = Vec::new();
        let (Some(owner), Some(place)) = (self.object(holder).map(|o| o.owner), self.body(holder).map(|b| b.position)) else { return new };
        for _ in 0..count {
            let Ok(id) = self.add(name, owner, place, Fixed::ZERO) else { break };
            if !enter(self, id, holder) {
                self.remove(id);
                break;
            }
            new.push(id);
        }
        new
    }

    /// Fill all buildings of these classes with a random mixture; `share` of their room is used.
    pub(super) fn fill_buildings(&mut self, player: u8, classes: &str, names: &[String], share: f64) {
        let all: Vec<Id> = self.objects.iter().flatten().filter(|o| o.owner == player && o.kind.garrison.is_some()).map(|o| o.id).collect();
        for holder in self.matching(&all, classes) {
            let room = self.object(holder).unwrap().kind.garrison.as_ref().map_or(0, |g| g.max.floor());
            for (name, count) in mix(&mut self.random, names, (f64::from(room) * share).floor() as usize) {
                self.spawn_inside(holder, &name, count);
            }
        }
    }

    /// The same for places on top of walls and outposts.
    pub(super) fn man_walls(&mut self, player: u8, classes: &str, names: &[String], share: f64) {
        let all: Vec<Id> = self.objects.iter().flatten().filter(|o| o.owner == player && !o.turrets.is_empty()).map(|o| o.id).collect();
        for holder in self.matching(&all, classes) {
            let turrets = &self.object(holder).unwrap().turrets;
            let room = (turrets.len() as f64 * share - turrets.iter().flatten().count() as f64).floor().max(0.0) as usize;
            for (name, count) in mix(&mut self.random, names, room) {
                self.spawn_into(holder, &name, count, Self::occupy);
            }
        }
    }

    /// An order for units of gaia.
    pub(super) fn send(&mut self, ids: &[Id], duty: Duty, queued: bool) {
        if !ids.is_empty() {
            self.command_units(GAIA, ids, &duty, queued, false, None);
        }
    }

    pub(super) fn line_up(&mut self, ids: &[Id], formation: &str) {
        self.addressees(ids, GAIA, false, Some(formation), true);
    }

    pub(super) fn make_defensive(&mut self, ids: &[Id]) {
        ids.iter().for_each(|id| self.set_stance_of(*id, Stance::Defensive));
    }
}

/// Fight only against these classes and do not capture.
pub(super) fn hunt(classes: &str) -> Hunt {
    Hunt { only: Some(classes.to_owned()), ..Hunt::default() }
}
