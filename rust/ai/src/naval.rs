//! Ships and docks: how many are needed, and who gets out of whose way.
use crate::classes::Class;
use crate::common::{News, TILE_SIZE};
use crate::computer::Computer;
use crate::game::{Activity, Game};
use crate::journeys::Journey;
use crate::land::tile_of;
use crate::notes::Role;
use crate::place::{Place, number};
use crate::plans::Wishes;
use crate::queues::QueueName;
use crate::regions::{NOWHERE, Region};
use serde::{Deserialize, Serialize};
use sim::kind::Kind;
use sim::obstacles::Id;
use sim::world::{GAIA, Object};
use std::collections::BTreeMap;

/// Eight directions.
const AROUND: [(f64, f64); 8] = [(-0.7, 0.7), (0.0, 1.0), (0.7, 0.7), (1.0, 0.0), (0.7, -0.7), (0.0, -1.0), (-0.7, -0.7), (-1.0, 0.0)];
/// Fish within this distance of land or enemies are dangerous.
const FISH_RADIUS: f64 = 120.0;

#[derive(Default, Serialize, Deserialize)]
pub struct Naval {
    pub journeys: Vec<Journey>,
    pub next_journey: u32,
    /// How many ships there should be on every sea.
    wanted_transports: BTreeMap<Region, usize>,
    pub wanted_fishers: BTreeMap<Region, usize>,
}

impl Naval {
    pub fn journey(&self, id: u32) -> Option<&Journey> {
        self.journeys.iter().find(|j| j.id == id)
    }
}

pub fn is_transport(g: &Game, kind: &Kind) -> bool {
    g.is(kind, Class::Ship) && !g.is(kind, Class::FishingBoat) && kind.garrison.is_some()
}

impl Computer {
    /// Find out where fishing is worth it.
    pub fn start_naval(&mut self, g: &Game) {
        let mut stocks: BTreeMap<Region, f64> = BTreeMap::new();
        for fish in g.objects(&g.common.fish) {
            if let Some(place) = g.at(fish) {
                *stocks.entry(self.sea_of_fish(g, fish.id, place)).or_default() += g.amount_at(fish);
            }
        }
        let fishers = self.config.fishers as usize;
        self.naval.wanted_fishers = stocks.into_iter().filter(|(sea, amount)| *amount > 1000.0 && self.hq.seas.contains(sea)).map(|(sea, _)| (sea, fishers)).collect();
        for ship in g.my_units().filter(|u| g.is(&u.kind, Class::Ship)) {
            self.notes.edit(ship.id).sea = Some(g.sea_of(ship));
        }
    }

    /// Own ships except those that trade.
    pub fn my_ships<'a>(&self, g: &Game<'a>) -> impl Iterator<Item = &'a Object> + Clone + use<'a, '_> {
        let common = g.common;
        g.my_units().filter(move |u| common.classes.is(&u.kind, Class::Ship) && self.notes[u.id].role != Some(Role::Trader))
    }

    /// Ships that can carry people on one sea.
    pub fn transports_on<'a>(&self, g: &Game<'a>, sea: Region) -> Vec<&'a Object> {
        self.my_ships(g).filter(|s| is_transport(g, &s.kind) && self.notes[s.id].sea == Some(sea)).collect()
    }

    pub fn count_transports(&self, g: &Game) -> usize {
        self.my_ships(g).filter(|s| is_transport(g, &s.kind)).count()
    }

    /// At least this many ships are needed for a new town or an attack.
    pub fn set_least_transports(&mut self, sea: Region, count: usize) {
        let wanted = self.naval.wanted_transports.entry(sea).or_default();
        *wanted = count.max(*wanted);
    }

    /// The sea where a fish swims. The first time also find out whether it is far away from any shore.
    pub fn sea_of_fish(&mut self, g: &Game, fish: Id, place: Place) -> Region {
        let regions = &g.common.regions;
        let sea = regions.sea[regions.cell(place)];
        if self.notes[fish].open_sea.is_none() {
            let (x, z) = (place.x as i32, place.z as i32);
            let is_open = AROUND.iter().all(|(dx, dz)| {
                for step in (1..=4).rev().map(|n| f64::from(n) * FISH_RADIUS / 4.0) {
                    let (cx, cz) = (x + (dx * step).round() as i32, z + (dz * step).round() as i32);
                    if cx < 0 || cz < 0 || cx >= regions.size || cz >= regions.size {
                        continue;
                    }
                    let cell = (cz * regions.size + cx) as usize;
                    // Beyond the edge of the map there is nothing.
                    if regions.land[cell] != NOWHERE || regions.sea[cell] != NOWHERE {
                        return regions.land[cell] == NOWHERE && regions.sea[cell] == sea;
                    }
                }
                true
            });
            self.notes.edit(fish).open_sea = Some(is_open);
        }
        sea
    }

    pub fn can_fish_safely(&self, g: &Game, fish: Id, place: Place) -> bool {
        if self.notes[fish].open_sea == Some(true) {
            return true;
        }
        let territories = &g.world.territories;
        let (width, tile) = (territories.per_side, tile_of(g, place) as i32);
        AROUND.iter().flat_map(|(dx, dz)| [2.0, 1.0].map(|n| (dx * n * FISH_RADIUS / TILE_SIZE / 2.0, dz * n * FISH_RADIUS / TILE_SIZE / 2.0))).all(|(dx, dz)| {
            let (x, z) = (tile % width + dx.round() as i32, tile / width + dz.round() as i32);
            if x < 0 || z < 0 || x >= width || z >= width {
                return true;
            }
            let owner = territories.owners[(z * width + x) as usize];
            owner == GAIA || !g.is_enemy(owner)
        })
    }

    pub fn naval_news(&mut self, g: &Game, news: &[&News]) {
        for item in news {
            match item {
                News::Trained { unit, .. } => {
                    if let Some(ship) = g.object(*unit).filter(|o| g.is_mine(o) && g.is(&o.kind, Class::Ship)) {
                        self.notes.edit(*unit).sea = Some(g.sea_of(ship));
                    }
                }
                News::Gone(gone) if gone.owner == self.me => {
                    if let Some(journey) = self.notes[gone.id].transports {
                        self.lose_ship(g, journey, gone.id);
                    }
                }
                _ => {}
            }
        }
    }

    pub fn update_naval(&mut self, g: &Game) {
        self.update_journeys(g);
        if self.played.is_multiple_of(3) {
            self.check_transports(g);
            self.maintain_fleet(g);
            self.build_docks(g);
        }
        self.untangle_ships(g);
    }

    /// Ships for a sea that will be there soon.
    fn count_ordered_ships(&self, sea: Region) -> i32 {
        self.trainings.iter().filter(|t| t.wishes.sea == Some(sea)).map(|t| t.count).sum()
    }

    /// Order more ships if too many journeys have to wait.
    fn check_transports(&mut self, g: &Game) {
        if !self.queues[QueueName::Ships].is_empty() {
            return;
        }
        let mut needed: BTreeMap<Region, usize> = BTreeMap::new();
        let waiting: Vec<(Region, usize)> = self.naval.journeys.iter().filter(|j| j.needs_ship && self.travellers(g, j.id).count() >= 2).map(|j| (j.sea, self.ships_of(g, j.id).len())).collect();
        for (sea, own) in waiting {
            let (there, wanted) = (self.transports_on(g, sea).len(), self.naval.wanted_transports.get(&sea).copied().unwrap_or(0));
            if self.count_ordered_ships(sea) > 0 || there < wanted {
                continue;
            }
            *needed.entry(sea).or_default() += 1;
            if wanted == 0 || there < own + 2 {
                self.set_least_transports(sea, wanted + 1);
                return;
            }
        }
        for (sea, _) in needed.into_iter().filter(|(_, count)| *count > 2) {
            *self.naval.wanted_transports.entry(sea).or_default() += 1;
        }
    }

    fn maintain_fleet(&mut self, g: &Game) {
        if !self.queues[QueueName::Ships].is_empty() || !g.my_buildings().any(|o| g.is_any(&o.kind, &[Class::Dock, Class::Shipyard])) {
            return;
        }
        for sea in self.hq.seas.clone() {
            if self.count_ordered_ships(sea) > 0 {
                continue;
            }
            let fishers = self.my_ships(g).filter(|s| g.is(&s.kind, Class::FishingBoat) && self.notes[s.id].sea == Some(sea)).count();
            let is_missing = |there: usize, wanted: &BTreeMap<Region, usize>| wanted.get(&sea).is_some_and(|w| there < *w);
            let mut order = None;
            if is_missing(self.transports_on(g, sea).len(), &self.naval.wanted_transports) {
                order = self.best_transport(g, sea).map(|name| (name, Wishes { sea: Some(sea), ..Wishes::default() }));
            }
            if order.is_none() && is_missing(fishers, &self.naval.wanted_fishers) {
                let name = self.trainable_ships(g, sea).into_iter().rfind(|name| g.kind(name).is_some_and(|kind| g.is(&kind, Class::FishingBoat)));
                order = name.map(|name| (name, Wishes { base: Some(0), role: Some(Role::Worker), sea: Some(sea), ..Wishes::default() }));
            }
            if let Some((name, wishes)) = order {
                let plan = self.unit_plan(g, &name, wishes, 1, 1);
                self.queues[QueueName::Ships].add(plan);
            }
        }
    }

    fn trainable_ships(&self, g: &Game, sea: Region) -> Vec<String> {
        let mut names: Vec<String> = Vec::new();
        for facility in g.my_facilities().filter(|o| g.is_any(&o.kind, &[Class::Dock, Class::Shipyard]) && g.sea_of(o) == sea) {
            for name in g.trains(facility) {
                let is_possible = |kind: &Kind| g.is(kind, Class::Ship) && g.is_unlocked(kind) && !g.is_limit_reached(kind);
                if !names.contains(&name) && !g.is_disabled(&name) && g.kind(&name).is_some_and(|kind| is_possible(&kind)) {
                    names.push(name);
                }
            }
        }
        names
    }

    /// The ship with the most room, better with arrows and with room for siege engines.
    fn best_transport(&self, g: &Game, sea: Region) -> Option<String> {
        let siege = g.world.kinds.words.find(Class::Siege.name());
        let mut best: Option<(f64, String)> = None;
        for name in self.trainable_ships(g, sea) {
            let Some(kind) = g.kind(&name) else { continue };
            let Some(room) = kind.garrison.as_ref().filter(|room| number(room.max) >= 2.0) else { continue };
            let arrows = kind.arms.arrows.as_ref().map_or(0, |a| a.default);
            let takes_siege = siege.is_some_and(|word| room.accepts.matches(&[word]));
            let value = number(room.max) + 10.0 * f64::from(arrows) + if takes_siege { 50.0 } else { 0.0 };
            if best.as_ref().is_none_or(|(most, _)| value >= *most) {
                best = Some((value, name));
            }
        }
        best.map(|(_, name)| name)
    }

    /// Waters around a piece of land where no own dock stands.
    fn seas_without_dock(&self, g: &Game, land: Region) -> Vec<Region> {
        let docks: Vec<Region> = g.my(Class::Dock).filter(|o| g.land_of(o) == land).map(|o| g.sea_of(o)).collect();
        g.common.regions.links_of(land).iter().copied().filter(|sea| !docks.contains(sea)).collect()
    }

    fn build_docks(&mut self, g: &Game) {
        if !self.hq.is_naval || !self.has_potential_base(g) {
            return;
        }
        let population = self.accounted_population(g);
        let dock = "structures/{civ}/dock";
        if population > self.config.dock && self.queues[QueueName::Dock].is_empty() && !g.have_site(Class::Dock) && self.can_build(g, dock) {
            let lands: Vec<Region> = self.bases.towns().filter(|b| b.anchor.is_some() && !b.is_site).map(|b| b.land).collect();
            let found = lands.into_iter().find_map(|land| Some((land, self.seas_without_dock(g, land).into_iter().find(|sea| self.hq.seas.contains(sea))?)));
            if let Some((land, sea)) = found {
                let plan = self.building_plan(g, dock, Wishes { lands: Some(vec![land]), sea: Some(sea), ..Wishes::default() }, None);
                self.queues[QueueName::Dock].add(plan);
            }
        }
        let is_early = self.hq.phase < 2 || population < self.config.second_phase + 15;
        if is_early || !self.queues[QueueName::MilitaryBuilding].is_empty() || g.have(Class::Shipyard) {
            return;
        }
        let Some(dock) = g.my_structures().find(|o| g.is(&o.kind, Class::Dock)) else { return };
        // A market is more important.
        if !g.have(Class::Market) && self.can_build(g, "structures/{civ}/market") {
            return;
        }
        let Some(name) = ["structures/{civ}/super_dock", "structures/{civ}/shipyard"].into_iter().find(|name| self.can_build(g, name)) else { return };
        let lands = self.bases.towns().filter(|b| b.anchor.is_some()).map(|b| b.land).collect();
        let plan = self.building_plan(g, name, Wishes { lands: Some(lands), sea: Some(g.sea_of(dock)), ..Wishes::default() }, None);
        self.queues[QueueName::MilitaryBuilding].add(plan);
    }

    // Ships that are in the way of others

    /// Whether a ship is about to take people on board or to let them out.
    fn is_boarding(&self, ship: Id, place: Place) -> bool {
        self.notes[ship].transports.and_then(|id| self.naval.journey(id)).and_then(|j| j.landings.get(&ship)).is_some_and(|landing| landing.square(place) < crate::journeys::BOARDING_RANGE)
    }

    /// Whether a ship has somewhere to go.
    fn has_goal(&self, g: &Game, ship: &Object) -> bool {
        let activity = g.activity(ship);
        if self.notes[ship.id].role == Some(Role::Trader) {
            return activity == Activity::Trading;
        }
        self.notes[ship.id].transports.is_some() || matches!(activity, Activity::ToSource(_) | Activity::Returning(_, Some(_)))
    }

    fn untangle_ships(&mut self, g: &Game) {
        let ships: Vec<(&Object, Place)> = g.my_units().filter(|u| g.is(&u.kind, Class::Ship)).filter_map(|u| Some((u, g.at(u)?))).collect();
        let mut blocked: Vec<(Id, Place)> = Vec::new();
        for (ship, place) in &ships {
            if self.is_boarding(ship.id, *place) {
                continue;
            }
            if self.has_goal(g, ship) {
                let played = self.played;
                let note = self.notes.edit(ship.id);
                if note.previous_place != Some(*place) {
                    (note.previous_place, note.previous_turn) = (Some(*place), played);
                } else if played >= note.previous_turn + 2 {
                    let aside = Place::new(place.x + self.dice.between(-1.0, 1.0), place.z + self.dice.between(-1.0, 1.0));
                    self.walk_near(g, ship.id, aside, 30.0, 35.0);
                    blocked.push((ship.id, *place));
                }
            } else if g.is_idle(ship) {
                self.occupy_idle_ship(g, ship, *place);
            }
        }
        for (id, place) in &blocked {
            let sea = self.notes[*id].sea;
            for (other, at) in &ships {
                if self.notes[other.id].sea != sea || blocked.iter().any(|(id, _)| *id == other.id) {
                    continue;
                }
                let (reach, away) = if self.has_goal(g, other) { (900.0, 30.0) } else { (1600.0, 40.0) };
                if at.square(*place) < reach {
                    self.walk_near(g, other.id, *place, away, away + 5.0);
                }
            }
        }
    }

    /// Ships without a task look for treasures and leave the room in front of docks.
    fn occupy_idle_ship(&mut self, g: &Game, ship: &Object, place: Place) {
        let note = self.notes.edit(ship.id);
        if note.idle_place != Some(place) {
            (note.idle_place, note.is_stationary) = (Some(place), false);
            return;
        }
        if note.is_stationary {
            return;
        }
        note.is_stationary = true;
        let sea = note.sea;
        if self.collect_treasure(g, ship) {
            return;
        }
        for dock in self.allied_docks(g).into_iter().filter(|o| Some(g.sea_of(o)) == sea) {
            if let Some(at) = g.at(dock).filter(|at| at.square(place) <= 4900.0) {
                self.walk_near(g, ship.id, at, 70.0, 75.0);
            }
        }
    }

    /// Own docks and those of allies.
    pub fn allied_docks<'a>(&self, g: &Game<'a>) -> Vec<&'a Object> {
        g.players().filter(|p| g.is_ally(*p)).flat_map(|p| g.structures_of(p)).filter(|o| g.is(&o.kind, Class::Dock)).collect()
    }
}
