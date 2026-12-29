//! What decides the match apart from conquest: wonders, heroes and relics. They get guards, and relics that nobody
//! owns are captured.
use crate::attack::{AttackKind, Stage};
use crate::classes::Class;
use crate::common::News;
use crate::computer::Computer;
use crate::config::{SHELTER_HIGH, SHELTER_LOW};
use crate::facts::{can_capture, capture_strength};
use crate::game::{Game, obstruction_radius};
use crate::notes::{BUSY, FREE, Note, Role, Subrole, TRAVELS};
use crate::place::number;
use crate::plans::Wishes;
use crate::queues::QueueName;
use serde::{Deserialize, Serialize};
use sim::arms::Stance;
use sim::obstacles::Id;
use sim::rules::Victory;
use sim::world::{GAIA, Object};
use std::collections::{BTreeMap, BTreeSet};

/// Below this number of workers there are no guards, and above it every guard costs a few more workers.
const LEAST_WORKERS: i32 = 20;
const WORKERS_WITH_GUARDS: i32 = 25;
const WORKERS_PER_GUARD: i32 = 3;

/// Somebody or something that must not be lost.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
struct Treasure {
    /// How many healers and soldiers are meant for it. Only people need healers.
    healers: Option<i32>,
    soldiers: i32,
    /// Who is with it now.
    guards: BTreeSet<Id>,
    /// Is badly hurt and on the way to the closest building.
    hides: bool,
}

#[derive(Debug, Default, Serialize, Deserialize)]
pub struct VictoryPlans {
    treasures: BTreeMap<Id, Treasure>,
    /// Everybody who is or can be a guard, and whether they guard something now.
    guards: BTreeMap<Id, bool>,
    captures_relics: bool,
    next_relic: f64,
    /// Relics without an owner that are to be captured, with the attacks sent there.
    relics: BTreeMap<Id, Vec<i32>>,
}

impl VictoryPlans {
    pub fn is_critical(&self, id: Id) -> bool {
        self.treasures.contains_key(&id)
    }

    /// Whether it is time for another relic that belongs to nobody.
    pub fn may_capture_relics(&self) -> bool {
        self.captures_relics
    }

    pub fn is_relic_wanted(&self, relic: Id) -> bool {
        self.relics.contains_key(&relic)
    }

    pub fn want_relic(&mut self, relic: Id, attack: i32) {
        self.relics.insert(relic, vec![attack]);
    }
}

fn is_away(note: &Note) -> bool {
    matches!(note.plan, Some(BUSY | TRAVELS))
}

impl Computer {
    pub fn update_victory(&mut self, g: &Game, news: &[&News]) {
        // Heroes may appear only after the start of the match.
        if self.played == 1 {
            self.find_treasures(g);
        }
        self.victory_news(g, news);
        let (wonder, regicide, relics) = (g.has_victory(Victory::Wonder), g.has_victory(Victory::Regicide), g.has_victory(Victory::CaptureTheRelic));
        if !self.played.is_multiple_of(10) || !wonder && !regicide && !relics {
            return;
        }
        self.assign_guards(g);
        if wonder {
            self.build_wonder(g, true);
        }
        if regicide {
            for hero in self.victory.treasures.keys().filter_map(|id| g.object(*id)).collect::<Vec<_>>() {
                if g.health_share(hero) > SHELTER_HIGH && g.is(&hero.kind, Class::Soldier) && hero.fight.stance != Stance::Aggressive {
                    self.set_stance(hero.id, Stance::Aggressive);
                }
            }
            self.train_healers(g);
        }
        if relics {
            self.capture_relics(g);
        }
    }

    fn find_treasures(&mut self, g: &Game) {
        if g.has_victory(Victory::Wonder) {
            for wonder in g.my(Class::Wonder) {
                self.victory.treasures.insert(wonder.id, Treasure::default());
            }
        }
        if g.has_victory(Victory::Regicide) {
            for hero in g.my_units().filter(|u| g.is(&u.kind, Class::Hero)) {
                let stance = if g.is(&hero.kind, Class::Soldier) { Stance::Aggressive } else { Stance::Passive };
                if hero.fight.stance != stance {
                    self.set_stance(hero.id, stance);
                }
                self.victory.treasures.insert(hero.id, Treasure { healers: Some(0), ..Treasure::default() });
            }
        }
        if g.has_victory(Victory::CaptureTheRelic) {
            for relic in g.objects(&g.common.relics).filter(|o| g.is_mine(o)) {
                self.victory.treasures.insert(relic.id, Treasure::default());
            }
        }
    }

    fn victory_news(&mut self, g: &Game, news: &[&News]) {
        let (wonder, regicide, relic) = (g.has_victory(Victory::Wonder), g.has_victory(Victory::Regicide), g.has_victory(Victory::CaptureTheRelic));
        for item in news {
            match item {
                News::Created(id) if wonder => {
                    if let Some(site) = g.object(*id).filter(|o| g.is_mine(o) && o.foundation.is_some() && g.is(&o.kind, Class::Wonder)) {
                        self.send_builders_to_wonder(g, site);
                    }
                }
                News::Finished(id) if wonder => {
                    if g.object(*id).is_some_and(|o| g.is_mine(o) && g.is(&o.kind, Class::Wonder)) {
                        self.victory.treasures.insert(*id, Treasure::default());
                    }
                }
                News::Attacked { target, .. } if regicide => self.protect_hero(g, *target),
                News::Trained { unit, .. } if regicide => {
                    if let Some(healer) = g.object(*unit).filter(|o| g.is_mine(o) && self.notes[o.id].role == Some(Role::GuardHealer)) {
                        self.assign_guard(g, healer, None);
                    }
                }
                News::WentInside { unit, holder } if regicide => self.follow_hero_inside(g, *unit, *holder),
                News::CameOut(unit) => self.guard_again(g, *unit),
                News::Gone(gone) if gone.owner == g.me => self.lose(g, gone.id, &gone.kind),
                News::Owned { id, from, to } => {
                    if *from == g.me && self.victory.is_critical(*id) {
                        self.lose_treasure(g, *id);
                        continue;
                    }
                    if *from == GAIA && self.victory.is_relic_wanted(*id) {
                        self.give_up_relic(g, *id);
                    }
                    let Some(object) = g.object(*id).filter(|_| *to == g.me) else { continue };
                    let is_relic = relic && g.is(&object.kind, Class::Relic);
                    if is_relic || wonder && g.is(&object.kind, Class::Wonder) {
                        self.victory.treasures.insert(*id, Treasure::default());
                    }
                    if is_relic {
                        self.bring_to_safety(g, object, false);
                    }
                }
                _ => {}
            }
        }
    }

    /// People from other towns come to build a wonder.
    fn send_builders_to_wonder(&mut self, g: &Game, site: &Object) {
        let Some(base) = self.notes[site.id].base else { return };
        for worker in self.pick_workers(g, base, 10) {
            let note = self.notes.edit(worker);
            (note.base, note.subrole, note.site) = (Some(base), Some(Subrole::Builder), Some(site.id));
        }
    }

    /// A hero who was hurt goes to a temple, or in an emergency anywhere.
    fn protect_hero(&mut self, g: &Game, id: Id) {
        let Some(hero) = g.object(id).filter(|o| self.victory.is_critical(id) && g.at(o).is_some() && g.health_share(o) <= SHELTER_HIGH) else { return };
        let is_badly_hurt = g.health_share(hero) < SHELTER_LOW;
        let hides = self.victory.treasures[&id].hides;
        if !is_away(&self.notes[id]) {
            self.stop(id);
            self.leave_attack(g, id);
            self.leave_army(g, id);
            self.set_hiding(id, is_badly_hurt);
            self.bring_to_safety(g, hero, is_badly_hurt);
        } else if is_badly_hurt && !hides {
            self.cancel_shelter(id);
            self.bring_to_safety(g, hero, true);
            self.set_hiding(id, true);
        }
    }

    fn set_hiding(&mut self, id: Id, hides: bool) {
        if let Some(treasure) = self.victory.treasures.get_mut(&id) {
            treasure.hides = hides;
        }
    }

    /// Go into a building, or at least to the closest town.
    fn bring_to_safety(&mut self, g: &Game, object: &Object, is_emergency: bool) {
        self.shelter_hurt(g, object, is_emergency);
        if is_away(&self.notes[object.id]) {
            return;
        }
        self.set_hiding(object.id, false);
        if !g.is(&object.kind, Class::Relic) && object.fight.stance != Stance::Passive {
            self.set_stance(object.id, Stance::Passive);
        }
        if let Some((town, place)) = self.nearest_town(g, object).and_then(|town| Some((town, g.at(town)?))) {
            self.walk_near(g, object.id, place, 0.0, obstruction_radius(&town.kind).1);
        }
    }

    /// Guards wait in front of the building where their hero is, or are free if the hero has gone on board of a ship.
    fn follow_hero_inside(&mut self, g: &Game, hero: Id, holder: Id) {
        let Some(treasure) = self.victory.treasures.get_mut(&hero) else { return };
        treasure.hides = false;
        let guards = treasure.guards.clone();
        let Some(holder) = g.object(holder) else { return };
        if g.is(&holder.kind, Class::Ship) {
            treasure.guards.clear();
            for guard in guards {
                self.stop_guarding(guard);
                self.victory.guards.insert(guard, false);
            }
            return;
        }
        let (Some(place), radius) = (g.at(holder), obstruction_radius(&holder.kind).1) else { return };
        for guard in guards.iter().filter_map(|id| g.object(*id)) {
            // Healers may be on the way into a building themselves.
            if g.is(&guard.kind, Class::Soldier) || !is_away(&self.notes[guard.id]) {
                self.walk_near(g, guard.id, place, radius, radius + 5.0);
            }
        }
    }

    /// Somebody has come out of a building or ship and can guard or be guarded again.
    fn guard_again(&mut self, g: &Game, id: Id) {
        let Some(object) = g.object(id) else { return };
        let is_guard = matches!(self.notes[id].role, Some(Role::Guard | Role::GuardHealer));
        if is_guard && self.victory.guards.get(&id) != Some(&true) {
            self.assign_guard(g, object, self.notes[id].guards);
            return;
        }
        if !self.victory.is_critical(id) {
            return;
        }
        let waiting: Vec<Id> = self.victory.guards.iter().filter(|(_, guards)| !**guards).map(|(guard, _)| *guard).collect();
        for guard in waiting.into_iter().filter_map(|guard| g.object(guard)) {
            if self.victory.treasures[&id].guards.len() as i32 >= self.wanted_healers() {
                break;
            }
            self.assign_guard(g, guard, Some(id));
        }
    }

    fn lose(&mut self, g: &Game, id: Id, kind: &str) {
        if self.victory.is_critical(id) {
            self.lose_treasure(g, id);
        } else if self.victory.guards.remove(&id).is_some() && let Some(treasure) = self.victory.treasures.values_mut().find(|t| t.guards.contains(&id)) {
            treasure.guards.remove(&id);
            if g.kind(kind).is_some_and(|kind| g.is(&kind, Class::Healer)) {
                treasure.healers = treasure.healers.map(|count| count - 1);
            } else {
                treasure.soldiers -= 1;
            }
        }
    }

    fn lose_treasure(&mut self, g: &Game, id: Id) {
        let Some(treasure) = self.victory.treasures.remove(&id) else { return };
        for guard in treasure.guards.into_iter().filter(|guard| g.object(*guard).is_some()) {
            let note = self.notes.edit(guard);
            note.guards = None;
            if note.role == Some(Role::GuardHealer) {
                self.victory.guards.insert(guard, false);
            } else {
                (note.plan, note.role) = (Some(FREE), None);
                self.victory.guards.remove(&guard);
            }
        }
    }

    // Guards

    fn wanted_healers(&self) -> i32 {
        2 + (self.config.personality.defensive * 2.0).round() as i32
    }

    fn train_healers(&mut self, g: &Game) {
        let most = (f64::from(g.player().most_population) / 10.0).min(f64::from(g.population()) / 4.0);
        if self.hq.saves_resources || !self.queues[QueueName::Healer].is_empty() || !g.have(Class::Temple) || self.victory.guards.len() as f64 > most {
            return;
        }
        if self.victory.treasures.values().any(|t| t.healers.is_some_and(|count| count < self.wanted_healers())) {
            let plan = self.unit_plan(g, "units/{civ}/support_healer_b", Wishes { role: Some(Role::GuardHealer), base: Some(0), ..Wishes::default() }, 1, 1);
            self.queues[QueueName::Healer].add(plan);
        }
    }

    /// Give everything important some soldiers as long as there are enough workers, and take them back if not.
    fn assign_guards(&mut self, g: &Game) {
        let mut workers = self.count_workers(g, false);
        let guards: Vec<(Id, Id)> = self.victory.treasures.iter().flat_map(|(id, t)| t.guards.iter().map(|guard| (*id, *guard))).collect();
        for (treasure, guard) in guards {
            if workers >= LEAST_WORKERS {
                break;
            }
            if g.object(guard).is_some_and(|o| g.is(&o.kind, Class::CitizenSoldier)) && self.notes[guard].role == Some(Role::Guard) {
                self.dismiss_guard(treasure, guard);
                workers += 1;
            }
        }
        for id in self.victory.treasures.keys().copied().collect::<Vec<_>>() {
            let Some(treasure) = g.object(id) else { continue };
            let wanted = if g.is(&treasure.kind, Class::Wonder) { 10 } else { 4 } + (self.config.personality.defensive * 5.0).round() as i32;
            // First those who are on the same land and need no ship.
            for is_near in [true, false] {
                let champions = |own: &Self, unit: &Object| g.is(&unit.kind, Class::Champion) && own.notes[unit.id].plan.is_none();
                let soldiers = |own: &Self, unit: &Object| g.is(&unit.kind, Class::Soldier) && own.notes[unit.id].plan.is_none();
                self.assign_guards_from(g, treasure, wanted, is_near, None, champions);
                self.assign_guards_from(g, treasure, wanted, is_near, Some(&mut workers), soldiers);
            }
        }
    }

    /// Assign guards from among those who fulfil a condition. With `workers` only as many as can be spared.
    fn assign_guards_from(&mut self, g: &Game, treasure: &Object, wanted: i32, is_near: bool, mut workers: Option<&mut i32>, condition: impl Fn(&Self, &Object) -> bool) {
        for unit in g.my_units() {
            let assigned = self.victory.treasures[&treasure.id].soldiers;
            if assigned >= wanted || workers.as_ref().is_some_and(|workers| **workers <= WORKERS_WITH_GUARDS + WORKERS_PER_GUARD * assigned) {
                return;
            }
            if !condition(self, unit) || self.notes[unit.id].journey.is_some() || self.victory.is_critical(unit.id) {
                continue;
            }
            let is_here = || g.at(unit).is_some() && g.at(treasure).is_some() && g.land_of(unit) == g.land_of(treasure);
            if is_near && !is_here() || !self.assign_guard(g, unit, Some(treasure.id)) {
                continue;
            }
            let note = self.notes.edit(unit.id);
            (note.plan, note.role) = (Some(BUSY), Some(Role::Guard));
            if let Some(treasure) = self.victory.treasures.get_mut(&treasure.id) {
                treasure.soldiers += 1;
            }
            if let Some(workers) = &mut workers {
                **workers -= 1;
            }
        }
    }

    fn dismiss_guard(&mut self, treasure: Id, guard: Id) {
        self.stop_guarding(guard);
        let note = self.notes.edit(guard);
        (note.plan, note.role, note.guards) = (Some(FREE), None, None);
        self.victory.guards.remove(&guard);
        if let Some(treasure) = self.victory.treasures.get_mut(&treasure) {
            treasure.guards.remove(&guard);
            treasure.soldiers -= 1;
        }
    }

    /// Let somebody guard a treasure, or the one with the fewest guards. If it is on another land they have to travel
    /// first. Returns whether they are guards now.
    fn assign_guard(&mut self, g: &Game, guard: &Object, treasure: Option<Id>) -> bool {
        if self.notes[guard.id].journey.is_some() || !guard.kind.arms.behaviour.as_ref().is_some_and(|b| b.can_guard) {
            return false;
        }
        let treasure = treasure.filter(|id| self.victory.is_critical(*id)).or_else(|| self.choose_treasure(g.is(&guard.kind, Class::Healer)));
        let Some(id) = treasure else {
            self.notes.edit(guard.id).guards = None;
            return false;
        };
        let (Some(object), Some(_)) = (g.object(id), g.at(guard)) else {
            self.victory.guards.insert(guard.id, false);
            return false;
        };
        let Some(place) = g.at(object) else {
            self.victory.guards.insert(guard.id, false);
            return false;
        };
        self.notes.edit(guard.id).guards = Some(id);
        let (from, to) = (g.land_of(guard), g.land_of(object));
        if from == to {
            let delivers = self.deliver_carried(g, guard);
            self.guard(guard.id, id, delivers);
            if let Some(treasure) = self.victory.treasures.get_mut(&id) {
                treasure.guards.insert(guard.id);
            }
            if g.is(&object.kind, Class::Structure) && let Some(base) = self.notes[id].base {
                self.notes.edit(guard.id).base = Some(base);
            }
        } else {
            self.require_transport(g, guard, from, to, place);
        }
        self.victory.guards.insert(guard.id, from == to);
        true
    }

    fn choose_treasure(&mut self, is_healer: bool) -> Option<Id> {
        let count = |t: &Treasure| if is_healer { t.healers } else { Some(t.soldiers) };
        let id = self.victory.treasures.iter().filter_map(|(id, t)| Some((count(t)?, std::cmp::Reverse(*id)))).min().map(|(_, id)| id.0)?;
        let treasure = self.victory.treasures.get_mut(&id)?;
        if is_healer {
            treasure.healers = treasure.healers.map(|count| count + 1);
        } else {
            treasure.soldiers += 1;
        }
        Some(id)
    }

    // Relics

    /// Do not take relics without an owner too often, because the whole map is known.
    pub fn wait_for_next_relic(&mut self, g: &Game) {
        self.victory.next_relic = g.now + 240.0 - 30.0 * (self.config.difficulty.number() - 3.0);
        self.victory.captures_relics = false;
    }

    fn capture_relics(&mut self, g: &Game) {
        self.victory.captures_relics |= g.now > self.victory.next_relic;
        for id in self.victory.relics.keys().copied().collect::<Vec<_>>() {
            match g.object(id).filter(|o| o.owner == GAIA) {
                Some(relic) => self.capture_relic(g, relic),
                None => self.give_up_relic(g, id),
            }
        }
        for relic in g.objects(&g.common.relics).filter(|o| o.owner == GAIA && !self.victory.is_relic_wanted(o.id)).collect::<Vec<_>>() {
            let Some(place) = g.at(relic) else { continue };
            let owner = g.owner_of_land(place);
            let sees_it = || g.my_units().any(|u| g.at(u).is_some_and(|at| at.square(place) <= number(u.kind.vision) * number(u.kind.vision)));
            if owner == g.me || (owner == GAIA || !g.is_enemy(owner)) && sees_it() {
                self.victory.relics.insert(relic.id, Vec::new());
                self.capture_relic(g, relic);
                if owner == g.me {
                    break;
                }
            }
        }
    }

    /// Send people to a relic if there are not enough of them yet.
    fn capture_relic(&mut self, g: &Game, relic: &Object) {
        let (Some(place), land) = (g.at(relic), g.land_of(relic)) else { return };
        let points: f64 = relic.fight.points.iter().map(|p| number(*p)).sum();
        let attacks = self.victory.relics.get(&relic.id).cloned().unwrap_or_default();
        let sent: f64 = attacks.iter().filter(|id| self.attacks.get(**id).is_some()).flat_map(|id| self.attackers(g, *id)).map(|u| capture_strength(&u.kind, &relic.kind)).sum();
        let mut strength = sent - relic.kind.capture.as_ref().map_or(0.0, |c| number(c.regeneration));
        if strength > points / 50.0 {
            return;
        }
        let is_free = |unit: &Object| {
            let note = &self.notes[unit.id];
            let attack = note.plan.filter(|plan| *plan >= 0).and_then(|plan| self.attacks.get(plan));
            note.journey.is_none() && note.army.is_none() && !is_away(note) && attack.is_none_or(|a| a.stage == Stage::Preparing && a.kind != AttackKind::Raid)
        };
        let candidates = g.my_units().filter(|u| can_capture(&u.kind, &relic.kind) && is_free(u));
        let mut near: Vec<(f64, &Object)> = candidates.filter_map(|u| Some((g.at(u)?.square(place), u))).filter(|(_, u)| g.land_of(u) == land).collect();
        near.sort_by(|a, b| a.0.total_cmp(&b.0));
        let mut party = Vec::new();
        for (_, unit) in near {
            strength += capture_strength(&unit.kind, &relic.kind);
            party.push(unit);
            if strength > points / 25.0 {
                break;
            }
        }
        if party.is_empty() || attacks.is_empty() && strength < points / 100.0 {
            return;
        }
        let Some(id) = self.raid(g, relic) else { return };
        for unit in &party {
            self.notes.edit(unit.id).plan = Some(id);
        }
        if let Some(attack) = self.attacks.get_mut(id) {
            attack.rally = g.at(party[0]).unwrap_or(attack.rally);
            attack.force();
        }
        self.victory.relics.entry(relic.id).or_default().push(id);
    }

    fn give_up_relic(&mut self, g: &Game, relic: Id) {
        for attack in self.victory.relics.remove(&relic).unwrap_or_default() {
            self.cancel_attack(g, attack);
        }
    }
}
