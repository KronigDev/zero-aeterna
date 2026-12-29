//! People inside buildings: who goes in, why, and when they come out again.
use crate::classes::Class;
use crate::computer::Computer;
use crate::config::{SHELTER_HIGH, SHELTER_LOW};
use crate::facts::is_siege;
use crate::game::{Game, attack, has_arrows};
use crate::notes::{Aboard, BUSY, FREE, Shelter, Subrole, TRAVELS};
use crate::place::{Place, fixed, number};
use serde::{Deserialize, Serialize};
use sim::arms::Form;
use sim::kind::Kind;
use sim::obstacles::Id;
use sim::world::{GAIA, Object};
use std::collections::btree_map::Entry;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Debug, Serialize, Deserialize)]
struct Holder {
    /// People on their way.
    coming: Vec<Id>,
    /// Whether people without a bow are of any use inside.
    takes_melee: bool,
}

#[derive(Debug, Default, Serialize, Deserialize)]
pub struct Garrisons {
    holders: BTreeMap<Id, Holder>,
    /// Buildings on foreign land that are only kept as long as there are enough people inside.
    pub decaying: BTreeSet<Id>,
}

/// What enemies there are around a building.
#[derive(Clone, Copy, Debug, Default)]
struct Danger {
    towers: bool,
    rams: bool,
    catapults: bool,
    people: bool,
}

/// Why and how full a building is filled.
pub enum Fill<'a> {
    /// Archers against this enemy.
    Against(&'a Object),
    /// Until so much room is taken, to keep the building.
    Keep(f64),
}

/// How much room has to be taken inside to stop the decay of a building.
fn needed_against_decay(kind: &Kind) -> Option<f64> {
    let (decay, capture) = (kind.arms.decay.as_ref()?, kind.capture.as_ref()?);
    let (rate, by_people) = (number(decay.rate), number(capture.garrison_regeneration));
    (rate > 0.0 && by_people > 0.0).then(|| ((rate - number(capture.regeneration)) / by_people).ceil())
}

fn heals(kind: &Kind) -> bool {
    kind.garrison.as_ref().is_some_and(|g| g.heal.0 > 0)
}

fn has_attack(kind: &Kind, form: Form) -> bool {
    attack(kind, form).is_some()
}

impl Computer {
    pub fn update_garrisons(&mut self, g: &Game) {
        let holders: Vec<Id> = self.garrisons.holders.keys().copied().collect();
        for id in holders {
            let holder = g.object(id).filter(|o| g.is_ally(o.owner) && o.kind.garrison.is_some());
            let Some(holder) = holder else {
                for unit in self.garrisons.holders.remove(&id).map(|h| h.coming).unwrap_or_default() {
                    if g.object(unit).is_some() && self.notes[unit].holder == Some(id) {
                        self.leave_shelter(unit);
                        self.stop(unit);
                    }
                }
                continue;
            };
            self.check_coming(g, holder);
            if g.now - self.notes[id].holder_checked.unwrap_or(0.0) > 3.0 && let Some(place) = g.at(holder) {
                self.check_inside(g, holder, place);
            }
        }
        for id in self.garrisons.decaying.clone() {
            let building = g.object(id).filter(|o| g.is_mine(o));
            let Some((building, needed)) = building.and_then(|o| Some((o, needed_against_decay(&o.kind)?))) else {
                self.garrisons.decaying.remove(&id);
                continue;
            };
            if self.count_garrison(g, id) < needed {
                self.fill_building(g, building, Fill::Keep(needed));
            }
        }
    }

    /// Notice who has arrived and who has given up.
    fn check_coming(&mut self, g: &Game, holder: &Object) {
        let Some(entry) = self.garrisons.holders.get(&holder.id) else { return };
        let mut coming = entry.coming.clone();
        coming.retain(|id| {
            let Some(unit) = g.object(*id) else { return false };
            let is_inside = holder.garrison.contains(id);
            if !is_inside && unit.orders.list.iter().any(|order| order.task.target() == Some(holder.id)) {
                return true;
            }
            if is_inside || self.notes[*id].holder == Some(holder.id) {
                self.leave_shelter(*id);
            }
            false
        });
        if let Some(entry) = self.garrisons.holders.get_mut(&holder.id) {
            entry.coming = coming;
        }
    }

    /// Let everybody out who is no longer needed inside.
    fn check_inside(&mut self, g: &Game, holder: &Object, place: Place) {
        let danger = danger_around(g, holder, place);
        for unit in g.objects(&holder.garrison).filter(|o| g.is_mine(o)) {
            if !self.stays_inside(g, unit, holder, danger) {
                self.unload(holder.id, unit.id);
            }
        }
        let Some(mut entry) = self.garrisons.holders.remove(&holder.id) else { return };
        entry.takes_melee = danger.towers || danger.people;
        entry.coming.retain(|id| {
            let stays = g.object(*id).is_some_and(|unit| self.stays_inside(g, unit, holder, danger));
            if !stays && self.notes[*id].holder == Some(holder.id) {
                self.leave_shelter(*id);
                self.stop(*id);
            }
            stays
        });
        if g.occupied(holder) > 0.0 || !entry.coming.is_empty() {
            self.garrisons.holders.insert(holder.id, entry);
            self.notes.edit(holder.id).holder_checked = Some(g.now);
        }
    }

    fn stays_inside(&mut self, g: &Game, unit: &Object, holder: &Object, danger: Danger) -> bool {
        let is_healed = heals(&holder.kind) && unit.kind.health.as_ref().is_some_and(|h| !h.unhealable);
        let health = g.health_share(unit);
        let siege = is_siege(&g.common.classes, &unit.kind);
        let melee = has_attack(&unit.kind, Form::Melee);
        match self.notes[unit.id].shelter {
            Some(Shelter::Force) => false,
            Some(Shelter::Trade) => true,
            Some(Shelter::Decay) => has_attack(&unit.kind, Form::Capture) && self.garrisons.decaying.contains(&holder.id),
            Some(Shelter::Emergency) => {
                let is_hunted = danger.people || danger.towers || danger.rams || danger.catapults && health < SHELTER_HIGH;
                is_healed && health < 1.0 || is_hunted
            }
            Some(Shelter::Protection) => {
                let points: f64 = unit.fight.points.iter().map(|p| number(*p)).sum();
                let is_captured = unit.fight.points.get(self.me as usize).is_some_and(|own| number(*own) < 0.8 * points);
                if is_healed && health < SHELTER_HIGH || is_captured {
                    return true;
                }
                if holder.kind.arms.arrows.as_ref().is_some_and(|a| a.soldiers.matches(&unit.kind.classes)) {
                    return danger.people || danger.towers || (danger.rams || danger.catapults) && (!melee || health < SHELTER_LOW);
                }
                if melee {
                    return false;
                }
                if danger.people {
                    return g.is(&unit.kind, Class::Support) || siege;
                }
                if siege { danger.rams } else { is_healed && health < 1.0 }
            }
            None => {
                if self.notes[unit.id].aboard != Some(Aboard::Inside) {
                    self.notes.edit(unit.id).shelter = Some(Shelter::Protection);
                }
                true
            }
        }
    }

    /// Room that is taken or will be as soon as everybody has arrived.
    pub fn count_garrison(&self, g: &Game, holder: Id) -> f64 {
        let coming = self.garrisons.holders.get(&holder).map_or(0, |h| h.coming.len());
        g.object(holder).map_or(0.0, |o| g.occupied(o)) + coming as f64
    }

    /// Take care of a building with people inside.
    pub fn register_holder(&mut self, g: &Game, holder: Id) {
        if let Entry::Vacant(free) = self.garrisons.holders.entry(holder) {
            free.insert(Holder { coming: Vec::new(), takes_melee: true });
            self.notes.edit(holder).holder_checked = Some(g.now);
        }
    }

    /// Send somebody into a building.
    pub fn shelter(&mut self, g: &Game, unit: &Object, holder: &Object, reason: Shelter) {
        let has_room = holder.kind.garrison.as_ref().is_some_and(|room| self.count_garrison(g, holder.id) < number(room.max));
        if has_room && unit.kind.garrison_size.is_some() {
            self.send_inside(g, unit, holder, reason);
        }
    }

    fn send_inside(&mut self, g: &Game, unit: &Object, holder: &Object, reason: Shelter) {
        self.register_holder(g, holder.id);
        if let Some(entry) = self.garrisons.holders.get_mut(&holder.id) {
            entry.coming.push(unit.id);
        }
        let note = self.notes.edit(unit.id);
        note.plan = Some(if note.plan.is_some() { BUSY } else { TRAVELS });
        (note.subrole, note.holder, note.shelter) = (Some(Subrole::Garrisoning), Some(holder.id), Some(reason));
        self.garrison(unit.id, holder.id);
    }

    /// Somebody has arrived in a building or does not want to go there any more.
    fn leave_shelter(&mut self, unit: Id) {
        let note = self.notes.edit(unit);
        note.plan = if note.plan == Some(BUSY) { Some(FREE) } else { None };
        (note.subrole, note.holder) = (None, None);
    }

    pub fn cancel_shelter(&mut self, unit: Id) {
        self.stop(unit);
        if let Some(entry) = self.notes[unit].holder.and_then(|holder| self.garrisons.holders.get_mut(&holder)) {
            entry.coming.retain(|id| *id != unit);
        }
        self.leave_shelter(unit);
    }

    /// Put people into a building that would otherwise be lost to the owner of the land.
    pub fn protect_decaying(&mut self, g: &Game, building: Id, was_captured: bool) -> bool {
        if self.garrisons.decaying.contains(&building) {
            return true;
        }
        let Some(object) = g.object(building) else { return false };
        let is_useful = has_arrows(&object.kind) || was_captured && g.is(&object.kind, Class::Barracks);
        let is_protected = is_useful && needed_against_decay(&object.kind).is_some();
        if is_protected {
            self.garrisons.decaying.insert(building);
        }
        is_protected
    }

    /// Send the closest people into a building.
    pub fn fill_building(&mut self, g: &Game, building: &Object, fill: Fill) {
        let (Some(room), Some(place)) = (&building.kind.garrison, g.at(building)) else { return };
        let is_kept = matches!(fill, Fill::Keep(_));
        let wanted = if let Fill::Keep(wanted) = fill { wanted } else { number(room.max) };
        if g.health_share(building) < number(room.eject_health) || self.count_garrison(g, building.id) >= wanted {
            return;
        }
        let mut takes_melee = self.garrisons.holders.get(&building.id).map(|h| h.takes_melee);
        if let Fill::Against(attacker) = fill {
            let Some(range) = attack(&building.kind, Form::Ranged).map(|a| number(a.max)) else { return };
            if g.at(attacker).is_none_or(|at| at.square(place) >= range * range) {
                return;
            }
            let is_strong = if g.is(&attacker.kind, Class::Structure) { has_attack(&attacker.kind, Form::Ranged) } else { !is_siege(&g.common.classes, &attacker.kind) };
            takes_melee = takes_melee.or(Some(is_strong));
        }
        let takes_melee = is_kept || takes_melee.unwrap_or(true);
        let Some(soldiers) = building.kind.arms.arrows.as_ref().map(|a| &a.soldiers) else { return };
        let land = g.land_of(building);
        let is_possible = |unit: &&Object| {
            let note = &self.notes[unit.id];
            let is_away = note.army.is_none() && matches!(note.plan, Some(BUSY | TRAVELS));
            // Buildings that were just captured on the way may also keep people of an attack.
            let attacks = !is_kept && note.plan.is_some_and(|p| p >= 0) && matches!(note.subrole, Some(Subrole::Completing | Subrole::Walking | Subrole::Attacking));
            soldiers.matches(&unit.kind.classes) && (takes_melee || !has_attack(&unit.kind, Form::Melee)) && note.journey.is_none() && !is_away && !attacks && g.land_of(unit) == land
        };
        let mut people: Vec<(f64, &Object)> = g.my_units().filter_map(|u| Some((g.at(u)?.square(place), u))).filter(|(_, u)| is_possible(u)).collect();
        people.sort_by(|a, b| a.0.total_cmp(&b.0));
        for (_, unit) in people {
            if self.count_garrison(g, building.id) >= wanted {
                break;
            }
            self.leave_attack(g, unit.id);
            self.leave_army(g, unit.id);
            self.shelter(g, unit, building, if is_kept { Shelter::Decay } else { Shelter::Protection });
        }
    }

    /// Buildings of allies where somebody can go, with the distance.
    fn shelters<'a>(&self, g: &Game<'a>, unit: &Object) -> Vec<(f64, &'a Object)> {
        let (Some(place), land) = (g.at(unit), g.land_of(unit)) else { return Vec::new() };
        let accepts = |o: &&Object| o.foundation.is_none() && o.kind.garrison.as_ref().is_some_and(|room| room.accepts.matches(&unit.kind.classes) && g.health_share(o) >= number(room.eject_health));
        g.players().filter(|p| g.is_ally(*p)).flat_map(|p| g.structures_of(p)).filter(accepts).filter(|o| g.land_of(o) == land).filter_map(|o| Some((g.at(o)?.square(place), o))).collect()
    }

    fn is_full(&self, g: &Game, holder: &Object) -> bool {
        holder.kind.garrison.as_ref().is_none_or(|room| self.count_garrison(g, holder.id) >= number(room.max))
    }

    /// Bring a siege engine into safety.
    pub fn shelter_siege(&mut self, g: &Game, unit: &Object) {
        let near = self.shelters(g, unit).into_iter().filter(|(_, o)| !self.is_full(g, o)).min_by(|a, b| a.0.total_cmp(&b.0));
        if let Some((_, holder)) = near {
            self.shelter(g, unit, holder, Shelter::Protection);
        }
    }

    /// Bring somebody who is hurt into a building that heals, or in an emergency into the closest one.
    pub fn shelter_hurt(&mut self, g: &Game, unit: &Object, is_emergency: bool) -> bool {
        let is_possible = |o: &Object| (is_emergency || heals(&o.kind)) && (!self.is_full(g, o) || is_emergency && !o.garrison.is_empty());
        let near = self.shelters(g, unit).into_iter().filter(|(_, o)| is_possible(o)).min_by(|a, b| a.0.total_cmp(&b.0));
        let Some((_, holder)) = near else { return false };
        if is_emergency && self.is_full(g, holder) && let Some(guest) = holder.garrison.first() {
            // Somebody else has to make room.
            self.unload(holder.id, *guest);
        }
        self.send_inside(g, unit, holder, if !is_emergency || heals(&holder.kind) { Shelter::Protection } else { Shelter::Emergency });
        true
    }
}

/// Look for enemies who can reach a building.
fn danger_around(g: &Game, holder: &Object, place: Place) -> Danger {
    let range = attack(&holder.kind, Form::Ranged).map_or(80.0, |a| number(a.max));
    let mut danger = Danger::default();
    for id in g.world.near(place.exact(), fixed(range), |o| g.is_enemy(o.owner)) {
        let Some(enemy) = g.object(id) else { continue };
        if g.is(&enemy.kind, Class::Structure) {
            danger.towers |= has_attack(&enemy.kind, Form::Ranged);
        } else if g.is(&enemy.kind, Class::Unit) {
            if enemy.owner == GAIA && !g.activity(enemy).is_combat() {
                continue;
            }
            if !is_siege(&g.common.classes, &enemy.kind) {
                danger.people = true;
            } else if has_attack(&enemy.kind, Form::Melee) {
                danger.rams = true;
            } else {
                danger.catapults = true;
            }
        }
    }
    danger
}
