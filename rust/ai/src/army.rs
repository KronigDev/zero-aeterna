//! A group of enemies on the own land and the defenders who fight it.
use crate::classes::Class;
use crate::computer::Computer;
use crate::config::{ARMY_BREAKAWAY, ARMY_COMPACT, SHELTER_LOW};
use crate::facts::{is_siege, strength};
use crate::game::{Game, captures, has_arrows, obstruction_radius, target};
use crate::notes::{BUSY, FREE, Subrole, TRAVELS};
use crate::place::Place;
use serde::{Deserialize, Serialize};
use sim::obstacles::Id;
use sim::world::Object;
use std::collections::BTreeMap;

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
pub struct Army {
    pub id: u32,
    /// The enemy is a single building that has to be taken over or back.
    pub captures: bool,
    pub foe_place: Option<Place>,
    checked: f64,
    pub foes: Vec<Id>,
    pub defenders: Vec<Id>,
    /// Which enemy every defender was sent against.
    targets: BTreeMap<Id, Id>,
}

/// Middle of several places.
pub fn middle_of(places: impl Iterator<Item = Place>) -> Option<Place> {
    let (mut sum, mut count) = (Place::default(), 0.0);
    for place in places {
        (sum.x, sum.z, count) = (sum.x + place.x, sum.z + place.z, count + 1.0);
    }
    (count > 0.0).then(|| Place::new(sum.x / count, sum.z / count))
}

impl Army {
    pub fn new(id: u32, captures: bool) -> Self {
        Self { id, captures, ..Self::default() }
    }

    /// Find out where the enemies are now. Without any the last place remains.
    pub fn locate(&mut self, g: &Game) {
        self.foe_place = middle_of(self.foes.iter().filter_map(|id| g.place_of(*id))).or(self.foe_place);
        self.checked = g.now;
    }

    fn is_close(&self, place: Place, reach: f64) -> bool {
        self.foe_place.is_none_or(|foe| foe.square(place) <= reach)
    }
}

impl Computer {
    pub fn add_foe(&mut self, g: &Game, army: &mut Army, foe: Id) {
        army.foes.push(foe);
        army.locate(g);
        self.notes.edit(foe).army = Some(army.id);
    }

    /// Add an enemy if it is close enough to the others.
    pub fn join_foe(&mut self, g: &Game, army: &mut Army, foe: Id) -> bool {
        let is_near = !army.captures && g.place_of(foe).is_some_and(|place| army.is_close(place, ARMY_COMPACT));
        if is_near {
            self.add_foe(g, army, foe);
        }
        is_near
    }

    pub fn remove_foe(&mut self, army: &mut Army, foe: Id) {
        if let Some(at) = army.foes.iter().position(|id| *id == foe) {
            army.foes.remove(at);
            army.targets.retain(|_, enemy| *enemy != foe);
            self.notes.edit(foe).army = None;
        }
    }

    pub fn add_defender(&mut self, army: &mut Army, unit: Id) {
        army.defenders.push(unit);
        let note = self.notes.edit(unit);
        note.army = Some(army.id);
        note.plan = Some(if note.plan.is_some() { BUSY } else { TRAVELS });
        if note.subrole != Some(Subrole::Defender) {
            note.former_subrole = note.subrole;
        }
        note.subrole = Some(Subrole::Defender);
    }

    pub fn remove_defender(&mut self, g: &Game, army: &mut Army, unit: Id) {
        let Some(at) = army.defenders.iter().position(|id| *id == unit) else { return };
        army.defenders.remove(at);
        army.targets.remove(&unit);
        let note = self.notes.edit(unit);
        note.army = None;
        note.plan = if note.plan == Some(BUSY) { Some(FREE) } else { None };
        note.subrole = note.former_subrole.take();
        if let Some(journey) = note.journey && self.naval.journey(journey).is_some_and(|j| !j.is_sailing) && g.place_of(unit).is_some() {
            self.leave_journey(g, journey, unit);
        }
    }

    /// Let everybody go back to where they are needed.
    pub fn disband(&mut self, g: &Game, mut army: Army) {
        for foe in army.foes.clone() {
            self.remove_foe(&mut army, foe);
        }
        let retreat = self.find_retreat(g, &army);
        for id in army.defenders.clone() {
            self.remove_defender(g, &mut army, id);
            let Some(unit) = g.object(id) else { continue };
            let Some(place) = g.at(unit).filter(|_| self.notes[id].journey.is_none() && self.notes[id].transports.is_none()) else { continue };
            if g.health_share(unit) < SHELTER_LOW && self.shelter_hurt(g, unit, false) {
                continue;
            }
            match retreat {
                Some((goal, radius)) if !g.is_mutual_ally(g.owner_of_land(place)) => self.walk_near(g, id, goal, radius, radius + 5.0),
                _ => self.stop(id),
            }
        }
    }

    /// Place on friendly land where defenders gather afterwards: where the others are, or a building, if possible one that shoots.
    fn find_retreat(&self, g: &Game, army: &Army) -> Option<(Place, f64)> {
        let places: Vec<(Place, u8)> = army.defenders.iter().filter_map(|id| g.place_of(*id)).map(|place| (place, g.owner_of_land(place))).collect();
        let middle = |is_there: &dyn Fn(u8) -> bool| middle_of(places.iter().filter(|(_, owner)| is_there(*owner)).map(|(place, _)| *place));
        if let Some(place) = middle(&|owner| owner == g.me).or_else(|| middle(&|owner| g.is_mutual_ally(owner))) {
            return Some((place, 0.0));
        }
        let from = middle(&|_| true)?;
        let land = g.common.regions.land_at(from);
        let buildings = g.players().filter(|p| g.is_ally(*p)).flat_map(|p| g.structures_of(p)).filter_map(|o| Some((g.at(o)?, o)));
        let safe = buildings.filter(|(place, o)| g.is_mutual_ally(g.owner_of_land(*place)) && g.land_of(o) == land);
        let near = safe.min_by(|a, b| has_arrows(&b.1.kind).cmp(&has_arrows(&a.1.kind)).then(a.0.square(from).total_cmp(&b.0.square(from))));
        near.map(|(place, o)| (place, obstruction_radius(&o.kind).1))
    }

    /// Send a defender against the closest enemy who is not fought by enough others.
    pub fn send_defender(&mut self, g: &Game, army: &mut Army, id: Id) {
        let Some((unit, place)) = g.object(id).and_then(|o| Some((o, g.at(o)?))) else { return };
        let delivers = self.deliver_carried(g, unit);
        let mut free: Option<(f64, &Object)> = None;
        let mut any = free;
        for foe in army.foes.iter().filter_map(|foe| g.object(*foe)) {
            let Some(distance) = g.at(foe).map(|at| at.square(place)) else { continue };
            if !self.can_fight(g, unit, foe) {
                continue;
            }
            if g.is(&foe.kind, Class::Unit) && target(foe) == Some(id) {
                free = Some((0.0, foe));
                break;
            }
            let count = army.targets.values().filter(|enemy| **enemy == foe.id).count();
            let is_strong = g.is(&foe.kind, Class::Hero) || is_siege(&g.common.classes, &foe.kind);
            if count > 8 || count > 5 && !is_strong {
                continue;
            }
            if any.is_none_or(|(least, _)| distance < least) {
                any = Some((distance, foe));
            }
            if count <= 2 && free.is_none_or(|(least, _)| distance < least) {
                free = Some((distance, foe));
            }
        }
        let Some((_, foe)) = free.or(any) else { return };
        let Some(goal) = g.at(foe) else { return };
        let (from, to) = (g.land_of(unit), g.common.regions.land_at(goal));
        if from != to && !g.is(&unit.kind, Class::Ship) {
            self.require_transport(g, unit, from, to, goal);
            return;
        }
        army.targets.insert(id, foe.id);
        let captures = self.should_capture(g, unit, foe);
        if delivers {
            self.attack_next(id, foe.id, captures);
        } else {
            self.attack(id, foe.id, captures);
        }
    }

    pub fn merge_armies(&mut self, g: &Game, army: &mut Army, mut other: Army) {
        for id in other.foes.iter().chain(&other.defenders) {
            self.notes.edit(*id).army = Some(army.id);
        }
        army.foes.append(&mut other.foes);
        army.defenders.append(&mut other.defenders);
        army.targets.append(&mut other.targets);
        army.locate(g);
    }

    /// How much more strength is needed against an army, if any.
    pub fn missing_strength(&self, g: &Game, army: &Army) -> Option<f64> {
        let owner = army.foe_place.map_or(0, |place| g.owner_of_land(place));
        let ratio = if owner == g.me {
            2.0
        } else if g.is_ally(owner) {
            let helpers = g.players().filter(|p| *p != owner && g.world.is_ally(*p, owner)).count() as f64;
            1.4 / (1.0 + 0.5 * (helpers - 1.0).max(0.0))
        } else {
            1.8
        };
        let total = |ids: &[Id]| ids.iter().filter_map(|id| g.object(*id)).map(|o| self.strength_of(g, o)).sum::<f64>();
        let missing = total(&army.foes) * ratio - total(&army.defenders);
        (missing > 0.0).then_some(missing)
    }

    fn strength_of(&self, g: &Game, object: &Object) -> f64 {
        if g.is(&object.kind, Class::Structure) {
            // Own buildings only have to be taken back completely.
            let arrows = object.kind.arms.arrows.as_ref().map_or(0.0, |a| f64::from(a.default));
            return if g.is_mine(object) { 2.0 } else if arrows > 0.0 { 6.0 * arrows } else { 4.0 };
        }
        let factor = if g.is_all(&object.kind, &[Class::Animal, Class::Elephant]) { 3.0 } else { 1.0 };
        factor * strength(g, &object.kind, None)
    }

    /// Keep the defenders busy. Returns enemies who have gone too far away from the others.
    pub fn update_army(&mut self, g: &Game, army: &mut Army) -> Vec<Id> {
        for id in army.defenders.clone() {
            let Some(unit) = g.object(id) else { continue };
            if unit.orders.list.is_empty() && self.notes[id].journey.is_none() {
                self.send_defender(g, army, id);
            } else if let Some(foe) = captures(unit).and_then(|foe| g.object(foe)) && !self.should_capture(g, unit, foe) {
                self.attack(id, foe.id, false);
            }
        }
        if army.captures {
            let is_done = |foe: &Object| !foe.fight.points.iter().enumerate().any(|(player, points)| points.0 > 0 && g.is_enemy(player as u8));
            if let Some(foe) = army.foes.first().copied() && g.object(foe).is_none_or(is_done) {
                self.remove_foe(army, foe);
            }
            return Vec::new();
        }
        if g.now - army.checked <= 5.0 {
            return Vec::new();
        }
        army.locate(g);
        let lost: Vec<Id> = army.foes.iter().copied().filter(|foe| g.place_of(*foe).is_some_and(|place| !army.is_close(place, ARMY_BREAKAWAY))).collect();
        for foe in &lost {
            self.remove_foe(army, *foe);
        }
        army.locate(g);
        lost
    }
}
