//! Journeys over water: people go on board, the ships sail and everybody gets out at the other side.
use crate::computer::Computer;
use crate::facts::is_siege;
use crate::game::{Activity, Game};
use crate::naval::is_transport;
use crate::notes::{Aboard, Role};
use crate::place::{Place, number};
use crate::regions::{NOWHERE, Region};
use serde::{Deserialize, Serialize};
use sim::arms::Stance;
use sim::obstacles::Id;
use sim::work::{Stage, Task};
use sim::world::Object;
use std::collections::BTreeMap;

/// Square of the distance to the shore from which people can get in and out.
pub const BOARDING_RANGE: f64 = 18.0 * 18.0;
/// More siege engines than this in one ship would only cause trouble at the landing.
const MOST_SIEGE: usize = 3;

/// Somebody who was let out at a wrong place and shall come back.
#[derive(Clone, Debug, Serialize, Deserialize)]
struct Stray {
    unit: Id,
    place: Place,
    ship: Id,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Journey {
    pub id: u32,
    pub from: Region,
    pub to: Region,
    pub sea: Region,
    goal: Place,
    /// Everybody is on board.
    pub is_sailing: bool,
    pub needs_ship: bool,
    /// Where every ship meets the shore.
    pub landings: BTreeMap<Id, Place>,
    /// How often ships and people were stuck.
    attempts: BTreeMap<Id, u32>,
    unloaded: Vec<Id>,
    strays: Vec<Stray>,
}

impl Computer {
    /// Everybody who takes part in a journey.
    pub fn travellers<'a>(&self, g: &Game<'a>, journey: u32) -> impl Iterator<Item = &'a Object> + Clone + use<'a, '_> {
        g.my_units().filter(move |u| self.notes[u.id].journey == Some(journey))
    }

    /// Ships that are used for a journey and carry people.
    pub fn ships_of<'a>(&self, g: &Game<'a>, journey: u32) -> Vec<&'a Object> {
        self.my_ships(g).filter(|s| self.notes[s.id].transports == Some(journey) && is_transport(g, &s.kind)).collect()
    }

    fn add_journey(&mut self, from: Region, to: Region, sea: Region, goal: Place) -> u32 {
        self.naval.next_journey += 1;
        let id = self.naval.next_journey;
        self.naval.journeys.push(Journey { id, from, to, sea, goal, is_sailing: false, needs_ship: true, landings: BTreeMap::new(), attempts: BTreeMap::new(), unloaded: Vec::new(), strays: Vec::new() });
        id
    }

    fn join_journey(&mut self, id: u32, unit: Id, goal: Place) {
        let note = self.notes.edit(unit);
        (note.journey, note.destination) = (Some(id), Some(goal));
    }

    /// Let somebody travel to other land. Those who have the same way travel together.
    pub fn require_transport(&mut self, g: &Game, unit: &Object, from: Region, to: Region, goal: Place) -> bool {
        if unit.kind.garrison_size.is_none() || self.notes[unit.id].journey.is_some() {
            return false;
        }
        let siege = is_siege(&g.common.classes, &unit.kind);
        let is_full = |id: u32| siege && self.travellers(g, id).filter(|u| is_siege(&g.common.classes, &u.kind)).count() > MOST_SIEGE;
        let known = self.naval.journeys.iter().rev().find(|j| j.from == from && j.to == to && !j.is_sailing && !is_full(j.id)).map(|j| j.id);
        let id = match known {
            Some(id) => id,
            None => {
                let Some(sea) = g.common.regions.sea_between(from, to) else { return false };
                self.add_journey(from, to, sea, goal)
            }
        };
        self.join_journey(id, unit.id, goal);
        true
    }

    /// At the start of some matches everybody is in a ship: bring them to the first building site.
    pub fn create_journey_if_needed(&mut self, g: &Game, from: Place, to: Place, land: Region) {
        if g.common.regions.land_at(from) != NOWHERE || land <= NOWHERE {
            return;
        }
        let ships: Vec<&Object> = self.my_ships(g).filter(|s| !s.garrison.is_empty() && self.notes[s.id].transports.is_none()).collect();
        for ship in ships {
            let sea = self.notes[ship.id].sea.unwrap_or_else(|| g.sea_of(ship));
            let id = self.add_journey(NOWHERE, land, sea, to);
            if let Some(journey) = self.naval.journeys.last_mut() {
                journey.needs_ship = false;
            }
            self.take_ship(id, ship);
            for unit in &ship.garrison {
                self.join_journey(id, *unit, to);
                self.notes.edit(*unit).aboard = Some(Aboard::Inside);
            }
        }
    }

    fn take_ship(&mut self, journey: u32, ship: &Object) {
        self.notes.edit(ship.id).transports = Some(journey);
        self.set_stance(ship.id, Stance::None);
    }

    fn release_ship(&mut self, ship: &Object) {
        self.set_stance(ship.id, ship.kind.arms.behaviour.as_ref().map_or(Stance::Aggressive, |b| b.stance));
        let note = self.notes.edit(ship.id);
        note.transports = None;
        if note.role == Some(Role::SwitchToTrader) {
            note.role = Some(Role::Trader);
        }
    }

    /// Take somebody out of a journey who is not on board yet.
    pub fn leave_journey(&mut self, g: &Game, journey: u32, unit: Id) {
        let aboard = self.notes[unit].aboard;
        if aboard == Some(Aboard::Inside) {
            return;
        }
        if aboard.is_some() {
            self.stop(unit);
        }
        self.forget_journey(unit);
        if let Some(Aboard::Boards(id)) = aboard && let Some(ship) = g.object(id) && ship.garrison.is_empty() && !self.travellers(g, journey).any(|u| self.notes[u.id].aboard == aboard) {
            self.release_ship(ship);
        }
    }

    fn forget_journey(&mut self, unit: Id) {
        let note = self.notes.edit(unit);
        (note.journey, note.aboard, note.destination) = (None, None, None);
    }

    /// Give somebody up who cannot be helped any more.
    fn give_up(&mut self, g: &Game, unit: Id) {
        self.forget_journey(unit);
        self.leave_attack(g, unit);
        self.leave_army(g, unit);
        self.destroy(unit);
    }

    /// A ship of a journey was destroyed.
    pub fn lose_ship(&mut self, g: &Game, journey: u32, ship: Id) {
        let Some(at) = self.naval.journeys.iter().position(|j| j.id == journey) else { return };
        let units: Vec<&Object> = self.travellers(g, journey).collect();
        if !self.naval.journeys[at].is_sailing {
            for unit in units {
                let aboard = self.notes[unit.id].aboard;
                if aboard == Some(Aboard::Inside) && g.at(unit).is_some() || aboard == Some(Aboard::Boards(ship)) {
                    self.notes.edit(unit.id).aboard = None;
                }
            }
            self.naval.journeys[at].needs_ship = self.ships_of(g, journey).is_empty();
            return;
        }
        let to = self.naval.journeys[at].to;
        for unit in units.into_iter().filter(|u| g.at(u).is_some()) {
            let goal = self.notes[unit.id].destination;
            self.forget_journey(unit.id);
            let land = g.land_of(unit);
            if land != to && let Some(goal) = goal {
                self.require_transport(g, unit, land, to, goal);
            }
        }
    }

    pub fn update_journeys(&mut self, g: &Game) {
        for mut journey in std::mem::take(&mut self.naval.journeys) {
            if journey.is_sailing {
                self.sail(g, &mut journey);
            } else {
                self.board(g, &mut journey);
            }
            if self.travellers(g, journey.id).next().is_some() {
                self.naval.journeys.push(journey);
            } else {
                let ships: Vec<&Object> = self.my_ships(g).filter(|s| self.notes[s.id].transports == Some(journey.id)).collect();
                ships.into_iter().for_each(|ship| self.release_ship(ship));
            }
        }
        for at in 0..self.naval.journeys.len() {
            if self.naval.journeys[at].needs_ship {
                self.find_ship(g, at);
            }
        }
    }

    /// Use the closest free ship for a journey.
    fn find_ship(&mut self, g: &Game, at: usize) {
        let (id, sea) = (self.naval.journeys[at].id, self.naval.journeys[at].sea);
        let first = self.travellers(g, id).filter(|u| self.notes[u.id].aboard.is_none()).find_map(|u| g.at(u));
        let free = self.transports_on(g, sea).into_iter().filter(|s| self.notes[s.id].transports.is_none());
        let distance = |ship: &Object| first.zip(g.at(ship)).map_or(0.0, |(a, b)| a.square(b));
        if let Some(ship) = free.min_by(|a, b| distance(a).total_cmp(&distance(b))) {
            self.take_ship(id, ship);
            self.naval.journeys[at].needs_ship = false;
        }
    }

    fn free_places(&self, g: &Game, journey: u32, ship: &Object) -> usize {
        let Some(room) = ship.kind.garrison.as_ref().filter(|room| g.health_share(ship) >= number(room.eject_health)) else { return 0 };
        let coming = self.travellers(g, journey).filter(|u| self.notes[u.id].aboard == Some(Aboard::Boards(ship.id))).count();
        (number(room.max) as usize).saturating_sub(ship.garrison.len() + coming)
    }

    /// Let everybody go on board, and set sail as soon as they are.
    fn board(&mut self, g: &Game, journey: &mut Journey) {
        let mut is_ready = true;
        let mut tested: Vec<Id> = Vec::new();
        let mut left_over: Vec<Id> = Vec::new();
        let ships = self.ships_of(g, journey.id);
        for unit in self.travellers(g, journey.id).collect::<Vec<_>>() {
            match self.notes[unit.id].aboard {
                Some(Aboard::Inside) => {}
                None => {
                    is_ready = false;
                    if journey.needs_ship {
                        continue;
                    }
                    if let Some(ship) = ships.iter().find(|s| self.free_places(g, journey.id, s) > 0) {
                        self.send_on_board(g, journey, unit, ship);
                    } else {
                        left_over.push(unit.id);
                    }
                }
                Some(Aboard::Boards(_)) if ships.iter().any(|s| s.garrison.contains(&unit.id)) => self.notes.edit(unit.id).aboard = Some(Aboard::Inside),
                Some(Aboard::Boards(ship)) => {
                    is_ready = false;
                    let Some(ship) = g.object(ship) else {
                        self.notes.edit(unit.id).aboard = None;
                        continue;
                    };
                    let (Some(at), Some(landing)) = (g.at(ship), journey.landings.get(&ship.id).copied()) else { continue };
                    let distance = at.square(landing);
                    if distance > BOARDING_RANGE && !tested.contains(&ship.id) {
                        tested.push(ship.id);
                        self.help_ship_to_shore(g, journey, unit, ship);
                    }
                    self.help_unit_on_board(g, journey, unit, ship, distance);
                }
            }
        }
        if !left_over.is_empty() {
            // Those who find no room take the next ship.
            let next = self.add_journey(journey.from, journey.to, journey.sea, journey.goal);
            for unit in left_over {
                self.notes.edit(unit).journey = Some(next);
            }
        }
        if !is_ready {
            return;
        }
        for ship in ships {
            journey.landings.remove(&ship.id);
            self.sail_to_shore(g, journey, ship, journey.to, Some(journey.goal), true);
        }
        journey.is_sailing = true;
        journey.attempts.clear();
    }

    fn send_on_board(&mut self, g: &Game, journey: &mut Journey, unit: &Object, ship: &Object) {
        if !journey.landings.contains_key(&ship.id) {
            self.sail_to_shore(g, journey, ship, journey.from, g.at(unit), false);
            self.notes.edit(ship.id).shelter_since = Some(g.now);
        }
        self.garrison(unit.id, ship.id);
        let note = self.notes.edit(unit.id);
        (note.aboard, note.shelter_since, note.shelter_from) = (Some(Aboard::Boards(ship.id)), Some(g.now), g.at(unit));
    }

    fn attempt(journey: &mut Journey, id: Id) -> u32 {
        let count = journey.attempts.entry(id).or_default();
        *count += 1;
        *count
    }

    /// A ship that does not arrive tries again, the second time somewhere else.
    fn help_ship_to_shore(&mut self, g: &Game, journey: &mut Journey, unit: &Object, ship: &Object) {
        let since = g.now - self.notes[ship.id].shelter_since.unwrap_or(0.0);
        let is_picking_up = matches!(ship.orders.list.front().map(|o| &o.task), Some(Task::Pickup(_)));
        let is_loading = is_picking_up && matches!(ship.orders.stage, Stage::Waiting(_));
        let mut again = false;
        if g.activity(ship) == Activity::Walking || is_picking_up && !is_loading {
            if since > 2.0 {
                let place = g.at(unit);
                let note = self.notes.edit(unit.id);
                again = note.shelter_from == place;
                (note.shelter_from, note.shelter_since) = (place, Some(g.now));
            }
        } else if !is_loading && since > 5.0 || since > 8.0 {
            again = true;
            self.notes.edit(unit.id).shelter_since = Some(g.now);
        }
        if !again {
            return;
        }
        if Self::attempt(journey, ship.id) > 1 {
            journey.attempts.remove(&ship.id);
            self.sail_to_shore(g, journey, ship, journey.from, None, false);
        } else if let Some(landing) = journey.landings.get(&ship.id) {
            self.walk(ship.id, *landing);
        }
        self.notes.edit(ship.id).shelter_since = Some(g.now);
    }

    fn help_unit_on_board(&mut self, g: &Game, journey: &mut Journey, unit: &Object, ship: &Object, distance: f64) {
        let Some(place) = g.at(unit) else { return };
        let note = &self.notes[unit.id];
        if g.now - note.shelter_since.unwrap_or(0.0) <= 2.0 {
            return;
        }
        if note.shelter_from != Some(place) {
            journey.attempts.remove(&unit.id);
        } else if distance < BOARDING_RANGE {
            // Something is in the way.
            let count = Self::attempt(journey, unit.id);
            if count > 5 {
                self.give_up(g, unit.id);
                return;
            }
            if count > 1 {
                self.walk_near(g, unit.id, place, 30.0, 35.0);
            }
            self.garrison_next(unit.id, ship.id);
        } else if let Some(landing) = journey.landings.get(&ship.id).filter(|landing| landing.square(place) > 225.0) {
            self.walk_near(g, unit.id, *landing, 0.0, 15.0);
        }
        let note = self.notes.edit(unit.id);
        (note.shelter_since, note.shelter_from) = (Some(g.now), Some(place));
    }

    fn sail_to_shore(&mut self, g: &Game, journey: &mut Journey, ship: &Object, land: Region, goal: Option<Place>, is_careful: bool) {
        if let Some(landing) = self.best_landing(g, journey, ship, land, goal, is_careful) {
            journey.landings.insert(ship.id, landing);
            self.walk(ship.id, landing);
        }
    }

    /// Place on the shore with a short way. With `is_careful` it is not on the land of an enemy if possible.
    fn best_landing(&self, g: &Game, journey: &Journey, ship: &Object, land: Region, goal: Option<Place>, is_careful: bool) -> Option<Place> {
        let start = g.at(ship)?;
        let size = g.common.regions.size;
        let docks: Vec<(Place, f64)> = self.allied_docks(g).into_iter().filter(|o| g.sea_of(o) == journey.sea).filter_map(|o| Some((g.at(o)?, if o.foundation.is_some() { 900.0 } else { 4900.0 }))).collect();
        let mut best: Option<(f64, Place)> = None;
        for cell in g.common.regions.landings(land, journey.sea) {
            let place = crate::land::cell_middle((*cell as i32 % size, *cell as i32 / size));
            let mut distance = start.distance(place) + goal.map_or(0.0, |goal| goal.distance(place));
            if best.is_some_and(|(least, _)| distance > least) {
                continue;
            }
            if is_careful && !g.is_friendly_land(place) {
                distance += 1e8;
            }
            // Ships keep apart from each other and out of the way of docks.
            distance += 1e6 * journey.landings.values().filter(|other| other.square(place) < BOARDING_RANGE).count() as f64;
            distance += docks.iter().map(|(at, reach)| (at.square(place), reach)).filter(|(d, reach)| d < reach).map(|(d, reach)| 1e5 * (reach - d) / reach).sum::<f64>();
            if best.is_none_or(|(least, _)| distance <= least) {
                best = Some((distance, place));
            }
        }
        best.map(|(_, place)| place).or(goal).or_else(|| journey.landings.get(&ship.id).copied())
    }

    /// Let everybody out as soon as the ships have arrived.
    fn sail(&mut self, g: &Game, journey: &mut Journey) {
        for stray in std::mem::take(&mut journey.strays) {
            let Some(unit) = g.object(stray.unit) else { continue };
            if g.at(unit).is_some() {
                self.give_up(g, unit.id);
            } else if g.object(stray.ship).is_some() {
                self.move_apart(g, stray.ship, stray.place, 15.0);
            }
        }
        self.check_landed(g, journey);
        for ship in self.ships_of(g, journey.id) {
            let (Some(at), Some(landing)) = (g.at(ship).filter(|_| g.activity(ship) != Activity::Walking), journey.landings.get(&ship.id).copied()) else { continue };
            let distance = at.square(landing);
            let people: Vec<Id> = ship.garrison.iter().copied().filter(|id| self.notes[*id].journey.is_some()).collect();
            if distance < 625.0 {
                for unit in &people {
                    self.unload(ship.id, *unit);
                    journey.unloaded.push(*unit);
                    self.notes.edit(*unit).aboard = Some(Aboard::Boards(ship.id));
                }
            }
            if people.is_empty() && !journey.strays.iter().any(|s| s.ship == ship.id) {
                // Make room for others.
                self.move_apart(g, ship.id, landing, 30.0);
                self.release_ship(ship);
            } else if distance > BOARDING_RANGE {
                if Self::attempt(journey, ship.id) > 2 {
                    journey.attempts.remove(&ship.id);
                    self.sail_to_shore(g, journey, ship, journey.to, None, true);
                } else {
                    self.walk(ship.id, landing);
                }
            }
        }
    }

    /// See whether those who were let out are where they should be, and send them on.
    fn check_landed(&mut self, g: &Game, journey: &mut Journey) {
        let mut moving: Vec<&Object> = Vec::new();
        for id in std::mem::take(&mut journey.unloaded) {
            let Some(unit) = g.object(id) else { continue };
            let ship = if let Some(Aboard::Boards(ship)) = self.notes[id].aboard { g.object(ship) } else { None };
            let Some(place) = g.at(unit) else {
                if ship.is_some_and(|s| s.garrison.contains(&id)) {
                    self.notes.edit(id).aboard = Some(Aboard::Inside);
                } else {
                    self.give_up(g, id);
                }
                continue;
            };
            if g.land_of(unit) != journey.to {
                // Take them back on board and try it somewhere else.
                let Some(ship) = ship else {
                    self.give_up(g, id);
                    continue;
                };
                journey.strays.push(Stray { unit: id, place, ship: ship.id });
                self.garrison(id, ship.id);
                self.notes.edit(id).aboard = Some(Aboard::Inside);
                if !moving.iter().any(|other| other.id == ship.id) {
                    moving.push(ship);
                }
                continue;
            }
            // Go on a little, so that there is room for the others.
            let goal = self.notes[id].destination.filter(|goal| goal.distance(place) > 30.0);
            if let Some(goal) = goal {
                let distance = goal.distance(place);
                self.walk_near(g, id, goal, distance - 25.0, distance - 20.0);
            } else {
                self.walk_near(g, id, place, 20.0, 25.0);
            }
            self.forget_journey(id);
        }
        for ship in moving {
            self.sail_to_shore(g, journey, ship, journey.to, Some(journey.goal), true);
        }
    }
}
