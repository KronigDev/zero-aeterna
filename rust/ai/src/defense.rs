//! Defence of the own land and of allies: who is dangerous, which armies have come, and who fights them.
use crate::army::Army;
use crate::attacks::Helpers;
use crate::classes::Class;
use crate::common::News;
use crate::computer::Computer;
use crate::config::{ARMY_MERGE, SHELTER_MEDIUM};
use crate::facts::{is_siege, strength};
use crate::game::{Activity, Game, attack, has_arrows, is_untouched, target};
use crate::garrisons::Fill;
use crate::notes::{BUSY, Subrole, TRAVELS};
use crate::place::{Place, number};
use crate::regions::Region;
use serde::{Deserialize, Serialize};
use sim::arms::Form;
use sim::obstacles::Id;
use sim::work::Stage;
use sim::world::{GAIA, Object};
use std::collections::{BTreeMap, BTreeSet};

/// Enemies and the allies they attack, with a number for each.
type Threats = BTreeMap<u8, BTreeMap<u8, u32>>;

/// This many single units count as much as an army.
const LIKE_AN_ARMY: u32 = 8;
/// So many units stay at home when others are helped.
const MOST_KEPT: usize = 12;

#[derive(Debug, Default, Serialize, Deserialize)]
pub struct Defense {
    pub armies: Vec<Army>,
    next_army: u32,
    /// Buildings that enemies put up too close to the own ones.
    pub targets: Vec<Id>,
    /// Armies and single units of enemies on the land of allies.
    armies_at_allies: Threats,
    units_at_allies: Threats,
    /// How many enemies attack every ally at the same time.
    attackers: BTreeMap<u8, u32>,
}

/// An army that needs more defenders.
struct Need {
    army: usize,
    land: Option<Region>,
    place: Place,
    strength: f64,
}

impl Defense {
    pub fn explain(&self) -> String {
        self.armies.iter().map(|a| format!("    army {} at {:?}: enemies {:?}, defenders {:?}\n", a.id, a.foe_place, a.foes, a.defenders)).collect()
    }
}

impl Computer {
    pub fn update_defense(&mut self, g: &Game, news: &[&News]) {
        self.defense_news(g, news);
        self.defense.targets.retain(|id| g.object(*id).is_some_and(|o| g.is_enemy(o.owner) && g.at(o).is_some()));
        self.defense.attackers.clear();
        for enemy in g.world.players.iter().enumerate().map(|(player, _)| player as u8) {
            let armies = self.defense.armies_at_allies.get(&enemy);
            let units = self.defense.units_at_allies.get(&enemy);
            let attacked: BTreeSet<u8> = armies.into_iter().flat_map(|m| m.keys()).chain(units.into_iter().flatten().filter(|(_, count)| **count >= LIKE_AN_ARMY).map(|(ally, _)| ally)).copied().collect();
            for ally in attacked {
                *self.defense.attackers.entry(ally).or_default() += 1;
            }
        }
        self.check_armies(g);
        self.look_for_enemies(g);
        self.send_defenders(g);
    }

    /// Do something with one of the armies.
    fn with_army<T>(&mut self, at: usize, action: impl FnOnce(&mut Self, &mut Army) -> T) -> T {
        let mut army = std::mem::take(&mut self.defense.armies[at]);
        let result = action(self, &mut army);
        self.defense.armies[at] = army;
        result
    }

    fn raise_army(&mut self, g: &Game, foe: Id, captures: bool) {
        if !captures {
            for at in 0..self.defense.armies.len() {
                if self.with_army(at, |own, army| own.join_foe(g, army, foe)) {
                    return;
                }
            }
        }
        self.defense.next_army += 1;
        let mut army = Army::new(self.defense.next_army, captures);
        self.add_foe(g, &mut army, foe);
        self.defense.armies.push(army);
    }

    /// Take somebody out of the army they fight for.
    pub fn leave_army(&mut self, g: &Game, unit: Id) {
        if let Some(at) = self.notes[unit].army.and_then(|army| self.defense.armies.iter().position(|a| a.id == army)) {
            self.with_army(at, |own, army| own.remove_defender(g, army, unit));
        }
    }

    /// How much an ally can count on help, more if several enemies attack at once.
    fn cooperation(&self, ally: u8) -> f64 {
        let enemies = self.defense.attackers.get(&ally).copied().unwrap_or(0);
        self.config.personality.cooperative + 0.2 * f64::from(enemies.saturating_sub(1))
    }

    /// Whether somebody is a threat only because of where they are and what they do there.
    fn is_threat(&mut self, g: &Game, unit: &Object) -> bool {
        let Some(place) = g.at(unit) else { return false };
        let owner = g.owner_of_land(place);
        if owner != GAIA && !g.is_ally(owner) {
            return false;
        }
        if self.builds_too_close(g, unit, place, owner) {
            return true;
        }
        if unit.kind.arms.attacks.is_empty() || g.is(&unit.kind, Class::Support) {
            return false;
        }
        // The 30 stand for the size of the buildings.
        let reach = attack(&unit.kind, Form::Ranged).map_or(6000.0, |a| (number(a.max) + 30.0) * (number(a.max) + 30.0));
        let is_near = |o: &Object| g.at(o).is_some_and(|at| at.square(place) < reach);
        if self.defense.targets.iter().filter_map(|id| g.object(*id)).any(is_near) {
            return true;
        }
        let protects_center = |o: &Object| {
            let cooperation = self.cooperation(o.owner);
            g.is_exclusive_ally(o.owner) && !is_untouched(o) && cooperation >= if o.foundation.is_some() { 0.6 } else { 0.3 }
        };
        if g.centers().any(|o| protects_center(o) && is_near(o)) {
            return true;
        }
        for building in g.my_structures().filter(|o| !is_untouched(o) && is_near(o)) {
            if g.at(building).is_some_and(|at| !g.world.is_cut_off(at.exact())) || self.is_defendable(g, building.id) {
                return true;
            }
        }
        if g.is_mutual_ally(owner) {
            let is_in_need = owner != g.me && self.defense.attackers.get(&owner).is_some_and(|count| *count > 1) && self.cooperation(owner) > 0.7;
            if is_in_need && g.structures_of(owner).any(|o| !is_untouched(o) && is_near(o) && g.at(o).is_some_and(|at| !g.world.is_cut_off(at.exact()))) {
                return true;
            }
            *self.defense.units_at_allies.entry(unit.owner).or_default().entry(owner).or_default() += 1;
        }
        false
    }

    /// Whether an enemy builds something on the own land or a civic centre close to it, which will then be attacked.
    fn builds_too_close(&mut self, g: &Game, unit: &Object, place: Place, owner: u8) -> bool {
        let Activity::Building(site) = g.activity(unit) else { return false };
        if !matches!(unit.orders.stage, Stage::Working { .. }) {
            return false;
        }
        if self.defense.targets.contains(&site) {
            return true;
        }
        let Some(site) = g.object(site).filter(|o| g.is_enemy(o.owner)) else { return false };
        if owner == g.me {
            if g.is(&site.kind, Class::Structure) {
                self.defense.targets.push(site.id);
            }
            return true;
        }
        let is_close = g.is(&site.kind, Class::CivCentre) && g.my_structures().any(|o| !is_untouched(o) && g.at(o).is_some_and(|at| at.square(place) <= 30_000.0));
        if is_close {
            self.defense.targets.push(site.id);
        }
        is_close
    }

    /// Look at the units of one player each time.
    fn look_for_enemies(&mut self, g: &Game) {
        let player = (self.played as usize % g.world.players.len()) as u8;
        self.defense.units_at_allies.remove(&player);
        if player == g.me {
            if self.defense.armies.is_empty() {
                self.recapture(g);
            }
            return;
        }
        if !g.is_enemy(player) {
            return;
        }
        for unit in g.units_of(player) {
            if self.notes[unit.id].army.is_some() || g.is_any(&unit.kind, &[Class::Ship, Class::Trader]) {
                continue;
            }
            // Animals only matter if they attack somebody.
            let attacks_friend = || g.activity(unit).is_combat() && target(unit).and_then(|id| g.object(id)).is_some_and(|o| g.is_ally(o.owner));
            if g.is(&unit.kind, Class::Animal) && !attacks_friend() {
                continue;
            }
            if self.is_threat(g, unit) {
                self.raise_army(g, unit.id, false);
            }
        }
        if player != GAIA || self.defense.armies.len() > 1 || !self.has_active_base(g) {
            return;
        }
        // Buildings without an owner that were left behind on the own land.
        for building in g.structures_of(GAIA).filter(|o| o.kind.capture.is_some() || has_arrows(&o.kind)) {
            if self.notes[building.id].army.is_none() && g.at(building).is_some_and(|place| g.owner_of_land(place) == g.me) {
                self.raise_army(g, building.id, true);
            }
        }
    }

    /// Take back what enemies have captured of an own building.
    fn recapture(&mut self, g: &Game) {
        let is_lost = |o: &&Object| {
            let points = &o.fight.points;
            let lost: f64 = points.iter().enumerate().filter(|(p, _)| g.is_enemy(*p as u8)).map(|(_, points)| number(*points)).sum();
            !points.is_empty() && !g.is_decaying(o) && lost >= (0.25 * number(points[g.me as usize])).ceil()
        };
        if let Some(building) = g.my_structures().find(is_lost) {
            self.raise_army(g, building.id, true);
        }
    }

    fn check_armies(&mut self, g: &Game) {
        let mut at = 0;
        while at < self.defense.armies.len() {
            let lost = self.with_army(at, |own, army| own.update_army(g, army));
            for foe in lost {
                self.raise_army(g, foe, false);
            }
            if self.defense.armies[at].foes.is_empty() {
                self.end_army(g, at);
            } else {
                at += 1;
            }
        }
        let mut first = 0;
        while first < self.defense.armies.len() {
            let mut second = first + 1;
            while second < self.defense.armies.len() {
                let (a, b) = (&self.defense.armies[first], &self.defense.armies[second]);
                let is_close = a.foe_place.zip(b.foe_place).is_some_and(|(a, b)| a.square(b) <= ARMY_MERGE);
                if a.captures || b.captures || !is_close {
                    second += 1;
                    continue;
                }
                let other = self.defense.armies.remove(second);
                self.with_army(first, |own, army| own.merge_armies(g, army, other));
            }
            first += 1;
        }
        if self.played.is_multiple_of(5) {
            self.drop_harmless_armies(g);
        }
    }

    /// An army is no longer needed. Its defenders may attack what the enemies were building.
    fn end_army(&mut self, g: &Game, at: usize) {
        if !self.defense.armies[at].captures {
            self.counterattack(g, at);
        }
        let army = self.defense.armies.remove(at);
        self.disband(g, army);
    }

    /// Forget armies that have gone, or that have won and are far away from everything else.
    fn drop_harmless_armies(&mut self, g: &Game) {
        self.defense.armies_at_allies.clear();
        let mut at = 0;
        while at < self.defense.armies.len() {
            self.defense.armies[at].locate(g);
            let army = &self.defense.armies[at];
            let Some(place) = army.foe_place else {
                at += 1;
                continue;
            };
            let owner = g.owner_of_land(place);
            if !g.is_enemy(owner) {
                if g.is_mutual_ally(owner) && let Some(foe) = army.foes.iter().find_map(|id| g.object(*id)) {
                    *self.defense.armies_at_allies.entry(foe.owner).or_default().entry(owner).or_default() += 1;
                }
                at += 1;
            } else if owner != GAIA {
                let army = self.defense.armies.remove(at);
                self.disband(g, army);
            } else if self.is_close_to_friends(g, place) {
                at += 1;
            } else {
                self.end_army(g, at);
            }
        }
    }

    fn is_close_to_friends(&self, g: &Game, place: Place) -> bool {
        let is_near = |o: &Object, reach: f64| g.at(o).is_some_and(|at| at.square(place) <= reach);
        let center = g.centers().any(|o| g.is_ally(o.owner) && (g.is_mine(o) || self.cooperation(o.owner) >= 0.3) && is_near(o, 40_000.0));
        // Docks matter because of towns overseas.
        center || g.my(Class::Dock).any(|o| is_near(o, 10_000.0))
    }

    fn send_defenders(&mut self, g: &Game) {
        let mut needs: Vec<Need> = Vec::new();
        for at in 0..self.defense.armies.len() {
            let Some(strength) = self.missing_strength(g, &self.defense.armies[at]) else { continue };
            self.defense.armies[at].locate(g);
            let army = &self.defense.armies[at];
            let land = army.foes.iter().filter_map(|id| g.object(*id)).find(|o| g.at(o).is_some()).map(|o| g.land_of(o));
            if let Some(place) = army.foe_place {
                needs.push(Need { army: at, land, place, strength });
            }
        }
        if needs.is_empty() {
            return;
        }
        let mut free: Vec<&Object> = g.my_units().filter(|u| self.can_defend(g, u)).collect();
        // First those who can walk there, then all others.
        for by_land in [true, false] {
            let mut kept = 0;
            for unit in std::mem::take(&mut free) {
                let Some(place) = g.at(unit) else { continue };
                let land = g.land_of(unit);
                let mut near: Option<(f64, usize)> = None;
                for (at, need) in needs.iter().enumerate() {
                    if by_land && need.land != Some(land) || !self.can_fight_any(g, unit, need.army) {
                        continue;
                    }
                    let distance = need.place.square(place);
                    if near.is_none_or(|(least, _)| distance <= least) {
                        near = Some((distance, at));
                    }
                }
                let is_far = near.is_none_or(|(distance, at)| distance > 40_000.0 && g.owner_of_land(needs[at].place) != g.me);
                if is_far && kept < MOST_KEPT {
                    kept += 1;
                    continue;
                }
                let Some((_, at)) = near else {
                    free.push(unit);
                    continue;
                };
                needs[at].strength -= strength(g, &unit.kind, None);
                self.with_army(needs[at].army, |own, army| {
                    own.add_defender(army, unit.id);
                    own.send_defender(g, army, unit.id);
                });
                if needs[at].strength <= 0.0 {
                    needs.remove(at);
                }
                if needs.is_empty() {
                    return;
                }
            }
        }
        let places: Vec<Place> = needs.iter().map(|need| need.place).collect();
        self.train_defender(g, &places);
    }

    fn can_fight_any(&mut self, g: &Game, unit: &Object, army: usize) -> bool {
        let foes = self.defense.armies[army].foes.clone();
        foes.into_iter().filter_map(|id| g.object(id)).any(|foe| self.can_fight(g, unit, foe))
    }

    fn can_defend(&self, g: &Game, unit: &Object) -> bool {
        let note = &self.notes[unit.id];
        let is_away = matches!(note.plan, Some(BUSY | TRAVELS)) || note.journey.is_some() || note.transports.is_some();
        let attacks = note.plan.is_some_and(|p| p >= 0) && matches!(note.subrole, Some(Subrole::Completing | Subrole::Walking | Subrole::Attacking));
        let is_soldier = !unit.kind.arms.attacks.is_empty() && !g.is_any(&unit.kind, &[Class::StoneThrower, Class::Support, Class::FishingBoat]);
        g.at(unit).is_some() && !is_away && !attacks && is_soldier && !self.victory.is_critical(unit.id)
    }

    // What happens to the own people

    fn defense_news(&mut self, g: &Game, news: &[&News]) {
        self.follow_armies(g, news);
        for item in news {
            if let News::Owned { id, from, to } = item && g.is_mutual_ally(*from) && *to != GAIA && let Some(center) = g.object(*id).filter(|o| g.is(&o.kind, Class::CivCentre)) {
                self.turn_into_attack(g, center, Helpers::Around(150.0), false);
            }
            // Raids only prevent buildings. Once it stands, it is too late.
            if let News::Finished(id) = item {
                self.defense.targets.retain(|target| target != id);
            }
        }
        let attacked: BTreeSet<Id> = news.iter().filter_map(|n| if let News::Attacked { target, .. } = n { Some(*target) } else { None }).collect();
        for item in news {
            if let News::Attacked { target, attacker, .. } = item && let Some(victim) = g.object(*target).filter(|o| g.at(o).is_some()) {
                self.react(g, victim, g.object(*attacker), &attacked);
            }
        }
    }

    /// Remove everybody from the armies who is dead, has changed sides or is inside something. Of a dead animal the meat
    /// remains.
    fn follow_armies(&mut self, g: &Game, news: &[&News]) {
        for at in 0..self.defense.armies.len() {
            self.with_army(at, |own, army| {
                let harmless: Vec<Id> = army.foes.iter().copied().filter(|id| g.object(*id).is_some_and(|o| o.inside.is_some() || o.kind.health.is_none())).collect();
                harmless.into_iter().for_each(|foe| own.remove_foe(army, foe));
                for item in news {
                    match item {
                        News::Gone(gone) => {
                            own.remove_defender(g, army, gone.id);
                            own.remove_foe(army, gone.id);
                        }
                        News::Owned { id, to, .. } if !g.is_enemy(*to) => own.remove_foe(army, *id),
                        News::Owned { id, from, .. } if *from == g.me => own.remove_defender(g, army, *id),
                        _ => {}
                    }
                }
            });
        }
    }

    /// Something was attacked.
    fn react(&mut self, g: &Game, victim: &Object, attacker: Option<&Object>, attacked: &BTreeSet<Id>) {
        if let Some(own) = attacker.filter(|o| g.is_mine(o) && g.is_enemy(victim.owner) && !g.is(&o.kind, Class::Ship)) {
            let shoots = !g.is(&victim.kind, Class::Structure) || attack(&victim.kind, Form::Ranged).is_some();
            let is_wild = victim.owner == GAIA && g.is(&victim.kind, Class::Unit) && !g.activity(victim).is_combat();
            if shoots && !is_wild && uses_archers(own) && g.at(own).is_some() {
                self.fill_building(g, own, Fill::Against(victim));
            }
        }
        // Allies only take back what others have captured.
        if !g.is_mine(victim) || attacker.is_some_and(|o| g.is_ally(o.owner)) {
            return;
        }
        let place = attacker.and_then(|o| Some((o, g.at(o)?)));
        if g.is(&victim.kind, Class::FishingBoat) && let Some((attacker, from)) = place {
            let activity = g.activity(victim);
            let range = attack(&attacker.kind, Form::Ranged).map_or(25.0, |a| number(a.max) + 15.0);
            if activity == Activity::Idle || activity.is_gathering() {
                self.walk_near(g, victim.id, from, range, range + 5.0);
            }
            return;
        }
        if g.is(&victim.kind, Class::Ship) || g.is(&victim.kind, Class::Structure) && self.gives_up_building(g, victim) {
            return;
        }
        let plan = self.notes[victim.id].plan;
        if plan.is_some_and(|plan| self.attacks.get(plan).is_some() && !self.attacks.is_waiting(plan)) {
            return;
        }
        if let Some((attacker, at)) = place && self.notes[attacker.id].army.is_none() && !g.is_any(&attacker.kind, &[Class::Structure, Class::Ship]) && g.is_friendly_land(at) {
            self.raise_army(g, attacker.id, false);
        }
        if let Some(army) = self.notes[victim.id].army {
            self.interrupt_capture(g, army, victim);
            return;
        }
        let is_free = self.notes[victim.id].journey.is_none() && !matches!(plan, Some(BUSY | TRAVELS));
        if g.is(&victim.kind, Class::Support) && is_free && g.health_share(victim) < SHELTER_MEDIUM {
            self.shelter_hurt(g, victim, false);
            return;
        }
        if g.is(&victim.kind, Class::StoneThrower) && is_free {
            self.shelter_siege(g, victim);
            return;
        }
        let Some((attacker, _)) = place else { return };
        if uses_archers(victim) {
            self.fill_building(g, victim, Fill::Against(attacker));
        }
        if g.is(&victim.kind, Class::Unit) && g.is(&attacker.kind, Class::Unit) {
            self.fight_back(g, victim, attacker, attacked);
        }
    }

    /// Buildings on land that is cut off cannot be held. Destroy them before somebody else gets them.
    fn gives_up_building(&mut self, g: &Game, building: &Object) -> bool {
        let is_cut_off = g.at(building).is_some_and(|place| g.world.is_cut_off(place.exact()));
        let land = self.notes[building.id].base.and_then(|base| self.bases.get(base)).map(|base| base.land);
        let is_isolated = land.is_none_or(|land| !self.bases.towns().any(|b| b.anchor.is_some() && b.land == land));
        if !is_isolated && !(is_cut_off && !self.is_defendable(g, building.id)) {
            return false;
        }
        let points = &building.fight.points;
        let share = points.get(self.me as usize).map(|own| number(*own) / points.iter().map(|p| number(*p)).sum::<f64>());
        if share.is_some_and(|share| share > 0.5 && share < 0.7) {
            self.destroy(building.id);
        }
        true
    }

    /// Units that take over a building defend themselves when they are attacked, and stop when there is nothing left to take back.
    fn interrupt_capture(&mut self, g: &Game, army: u32, victim: &Object) {
        let Some(at) = self.defense.armies.iter().position(|a| a.id == army && a.captures) else { return };
        let army = &self.defense.armies[at];
        let is_complete = !victim.fight.points.iter().enumerate().any(|(player, points)| points.0 > 0 && g.is_enemy(player as u8));
        if army.defenders.contains(&victim.id) || army.foes.first() == Some(&victim.id) && is_complete {
            let army = self.defense.armies.remove(at);
            self.disband(g, army);
        }
    }

    fn fight_back(&mut self, g: &Game, victim: &Object, attacker: &Object, attacked: &BTreeSet<Id>) {
        if g.is(&victim.kind, Class::Support) || victim.kind.arms.attacks.is_empty() {
            return;
        }
        if let Some(current) = target(victim).and_then(|id| g.object(id)) {
            let activity = g.activity(victim);
            if activity.is_combat() && (current.id == attacker.id || !g.is_any(&current.kind, &[Class::Structure, Class::Support])) {
                return;
            }
            if matches!(activity, Activity::Building(_)) && has_arrows(&current.kind) {
                return;
            }
            if activity.is_combat() && !is_siege(&g.common.classes, &current.kind) && self.is_besieged(current.id) {
                self.send_help_from_siege(g, current.id, victim.id, attacker, attacked);
            }
        }
        if self.can_fight(g, victim, attacker) {
            self.fight(g, victim, attacker);
        }
    }

    /// Use the defenders of an army to attack what the enemies were building close by.
    fn counterattack(&mut self, g: &Game, army: usize) {
        for id in self.defense.targets.clone() {
            let Some((site, place)) = g.object(id).filter(|o| g.is_enemy(o.owner)).and_then(|o| Some((o, g.at(o)?))) else { continue };
            let land = g.land_of(site);
            let defenders = &self.defense.armies[army].defenders;
            let is_near = defenders.iter().filter_map(|id| g.object(*id)).any(|o| g.at(o).is_some_and(|at| at.square(place) <= 14_400.0) && g.land_of(o) == land);
            if is_near {
                self.turn_into_attack(g, site, Helpers::Army(self.defense.armies[army].id), true);
                return;
            }
        }
    }
}

/// Whether people inside a building let it shoot more arrows.
fn uses_archers(building: &Object) -> bool {
    building.kind.garrison.is_some() && building.kind.arms.arrows.as_ref().is_some_and(|a| a.per_soldier.0 > 0)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::attack::{AttackKind, Stage};
    use std::cell::RefCell;

    #[test]
    fn whoever_is_about_to_attack_is_not_distracted() {
        let (world, common, mut computer, ids) = crate::tests::town(&[("units/athen/infantry_spearman_b", 1, 80), ("units/rome/infantry_swordsman_b", 2, 84)]);
        let library = RefCell::default();
        let game = Game::new(&world, &common, &library, 1);
        let attack = computer.plan_attack(&game, 7, AttackKind::Rush, None, None).unwrap();
        computer.attacks.list.push(attack);
        computer.notes.edit(ids[0]).plan = Some(7);
        let hit = News::Attacked { target: ids[0], attacker: ids[1], by: 2 };
        let mut armies_during = |stage: Stage| {
            computer.attacks.list[0].stage = stage;
            computer.defense_news(&game, &[&hit]);
            computer.defense.armies.len()
        };
        assert_eq!((armies_during(Stage::Completing), armies_during(Stage::Preparing)), (0, 1));
    }
}
