//! The fight itself: who reacts to whom, and what every unit of an attack does next.
use crate::attack::{Attack, AttackKind};
use crate::classes::Class::{self, *};
use crate::common::News;
use crate::computer::Computer;
use crate::facts::{can_attack, can_attack_class, is_siege};
use crate::game::{Activity, Game, attack as attack_of, cost, flees, has_arrows, is_untouched, target};
use crate::place::{Place, number};
use crate::plans::sum;
use crate::targets::enemy_structures;
use sim::arms::Form;
use sim::obstacles::Id;
use sim::world::Object;
use std::collections::{BTreeMap, BTreeSet};

/// Units farther away than this from the target keep on walking towards it.
const CLOSE: f64 = 50.0 * 50.0;
/// Buildings that do not help to defend and are easily captured later.
const HARMLESS: &str = "House Storehouse Farmstead Field Forge";

/// What everybody in a fight has to know.
struct Fight<'a> {
    target: &'a Object,
    place: Place,
    enemies: Vec<(&'a Object, Place)>,
    buildings: Vec<(&'a Object, Place)>,
    /// How many more than enough fight an enemy.
    excess: BTreeMap<Id, i32>,
    /// Enemies who have enough opponents.
    veto: Vec<Id>,
    /// What soldiers and siege engines leave alone on their way.
    soldiers_avoid: String,
    engines_avoid: String,
    is_blocked: bool,
}

impl Computer {
    /// Give new orders to everybody in an attack who needs some.
    pub fn fight_on(&mut self, g: &Game, attack: &mut Attack, units: &[&Object], news: &[&News]) {
        let under_fire = self.react_to_attacks(g, attack, units, news);
        let Some(target) = attack.target.and_then(|id| g.object(id)) else { return };
        let mut fight = describe(g, attack, target, units);
        if attack.to_check.is_empty() {
            attack.to_check = units.iter().map(|u| u.id).collect();
        }
        // Only a few units each time except at the beginning.
        let count = if attack.to_check.len() < 15 || attack.is_starting { attack.to_check.len() } else { 10 };
        for id in attack.to_check.drain(..count).collect::<Vec<_>>() {
            let Some(unit) = g.object(id).filter(|o| g.is_mine(o)) else { continue };
            let Some(place) = g.at(unit).filter(|_| self.notes[id].last_order != Some(g.now)) else { continue };
            let (needs, may) = fight.needs_order(g, unit, under_fire.contains(&id));
            if !needs {
                let pause = if matches!(g.activity(unit), Activity::ToFight(_)) { 10.0 } else { 5.0 };
                if !may || self.notes[id].last_order.is_some_and(|last| g.now - last < pause) {
                    continue;
                }
            }
            self.notes.edit(id).last_order = Some(g.now);
            if is_siege(&g.common.classes, &unit.kind) {
                self.direct_engine(g, &fight, unit, place);
            } else {
                self.direct_soldier(g, &fight, unit, place, units, needs, may);
            }
        }
        attack.is_starting = false;
    }

    fn strike(&mut self, g: &Game, unit: &Object, enemy: &Object) {
        self.fight(g, unit, enemy);
        self.notes.edit(unit.id).last_order = Some(g.now);
    }

    /// Fight back and help each other. Returns who is under fire from buildings.
    fn react_to_attacks(&mut self, g: &Game, attack: &Attack, units: &[&Object], news: &[&News]) -> BTreeSet<Id> {
        let mut under_fire = BTreeSet::new();
        for item in news {
            let News::Attacked { target: victim, attacker, .. } = item else { continue };
            let Some(victim) = units.iter().find(|u| u.id == *victim) else { continue };
            let (Some(place), Some(attacker)) = (g.at(victim), g.object(*attacker).filter(|o| g.at(o).is_some())) else { continue };
            if !g.is(&attacker.kind, Unit) {
                under_fire.insert(victim.id);
                continue;
            }
            let nearest = |count: usize, condition: &dyn Fn(&Object) -> bool| {
                let mut near: Vec<(f64, &Object)> = units.iter().filter(|u| condition(u)).filter_map(|u| Some((g.at(u)?.square(place), *u))).collect();
                near.sort_by(|a, b| a.0.total_cmp(&b.0));
                near.into_iter().take(count).map(|(_, u)| u).collect::<Vec<_>>()
            };
            let engine = |o: &Object| is_siege(&g.common.classes, &o.kind);
            if engine(victim) {
                for helper in nearest(5, &|u| !g.is(&u.kind, Siege)) {
                    if !engine(helper) && self.can_fight(g, helper, attacker) {
                        self.strike(g, helper, attacker);
                    }
                }
                if engine(attacker) && g.is(&attacker.kind, Melee) && g.is(&victim.kind, Melee) && self.can_fight(g, victim, attacker) {
                    self.strike(g, victim, attacker);
                }
            } else if attack.is_blocked && !g.is(&victim.kind, Ranged) && g.is(&attacker.kind, Ranged) {
                // The attacker probably stands behind the wall.
            } else if engine(attacker) {
                for helper in nearest(5, &|u| g.is(&u.kind, Melee)) {
                    if self.can_fight(g, helper, attacker) {
                        self.strike(g, helper, attacker);
                    }
                }
            } else {
                for helper in nearest(2, &|_| true) {
                    let is_busy = target(helper).is_some_and(|id| id == attacker.id || g.object(id).is_some_and(|o| !g.is_any(&o.kind, &[Structure, Support])));
                    if !engine(helper) && self.can_fight(g, helper, attacker) && !is_busy {
                        self.strike(g, helper, attacker);
                    }
                }
                // Archers are left alone in favour of somebody who fights man against man.
                let is_better = |current: &Object| g.is_any(&current.kind, &[Structure, Support]) || g.is(&current.kind, Ranged) && g.is(&attacker.kind, Melee);
                let is_busy = target(victim).is_some_and(|id| id == attacker.id || g.object(id).is_some_and(|o| !is_better(o)));
                if !is_busy && self.can_fight(g, victim, attacker) {
                    self.strike(g, victim, attacker);
                }
            }
        }
        under_fire
    }

    fn direct_engine(&mut self, g: &Game, fight: &Fight, unit: &Object, place: Place) {
        let (land, range) = (g.land_of(unit), fight.range(g, unit));
        let breaks_walls = can_attack_class(g, &unit.kind, Wall);
        let mut near: Vec<(f64, &Object)> = Vec::new();
        for (building, at) in &fight.buildings {
            if self.can_fight(g, unit, building) && at.square(place) <= range && !is_untouched(building) && g.land_of(building) == land {
                let is = |class| g.is(&building.kind, class);
                let more = if is(Gate) && breaks_walls { 10_000.0 } else if has_arrows(&building.kind) { 1000.0 } else if is(ConquestCritical) { 200.0 } else { 0.0 };
                near.push((sum(&cost(&building.kind)) + more, building));
            }
        }
        if !self.strike_one_of_the_best(g, unit, near, 0.2) {
            let avoids_ships = if g.is(&unit.kind, Ranged) { "" } else { "Ship" };
            let only = if g.is(&fight.target.kind, Structure) { "Structure" } else { "Unit Structure" };
            self.attack_walk(unit.id, fight.place, only, &format!("{} {avoids_ships}", fight.engines_avoid), &fight.veto);
        }
    }

    /// Attack one of the most valuable targets, a gate in any case. Returns false if there is none.
    fn strike_one_of_the_best(&mut self, g: &Game, unit: &Object, mut targets: Vec<(f64, &Object)>, share: f64) -> bool {
        targets.sort_by(|a, b| b.0.total_cmp(&a.0));
        let Some((_, first)) = targets.first() else { return false };
        let target = if g.is(&first.kind, Gate) { first } else { targets[self.dice.among(targets.len(), share)].1 };
        self.fight(g, unit, target);
        true
    }

    #[allow(clippy::too_many_arguments)]
    fn direct_soldier(&mut self, g: &Game, fight: &Fight, unit: &Object, place: Place, units: &[&Object], needs_order: bool, may_change: bool) {
        let (land, range) = (g.land_of(unit), fight.range(g, unit));
        let is_far = fight.place.square(place) > CLOSE;
        let is_slow = !g.is_any(&unit.kind, &[FastMoving, Ranged]);
        let mut near: Vec<(f64, &Object)> = Vec::new();
        for (enemy, at) in &fight.enemies {
            let distance = at.square(place);
            let is_vetoed = fight.veto.binary_search(&enemy.id).is_ok();
            if distance > range || g.is(&enemy.kind, Animal) || is_slow && g.is(&enemy.kind, Civilian) && flees(enemy) || is_vetoed && is_far {
                continue;
            }
            if self.can_fight(g, unit, enemy) && g.land_of(enemy) == land {
                let value = if g.is(&enemy.kind, Support) { 50.0 } else { 0.0 } - if is_vetoed { 20_000.0 } else { 0.0 };
                near.push((value - distance.sqrt(), enemy));
            }
        }
        if self.strike_one_of_the_best(g, unit, near, 0.1) {
            return;
        }
        if fight.is_blocked && can_attack(&unit.kind, &fight.target.kind, false) {
            self.attack(unit.id, fight.target.id, false);
        } else if is_far {
            // Whoever does not get to a target may be behind walls and then attacks everything.
            let is_stuck = may_change && matches!(g.activity(unit), Activity::ToFight(_));
            let avoids_ships = if g.is_any(&unit.kind, &[Ranged, Ship]) { "" } else { "Ship" };
            let avoids = if is_stuck { "" } else { &fight.soldiers_avoid };
            self.attack_walk(unit.id, fight.place, "Unit Structure", &format!("{avoids} {avoids_ships}"), &fight.veto);
        } else {
            let breaks_walls = can_attack_class(g, &unit.kind, Wall);
            let mut near: Vec<(f64, &Object)> = Vec::new();
            for (building, at) in fight.buildings.iter().filter(|(o, _)| !fight.is_blocked || o.id == fight.target.id) {
                if self.can_fight(g, unit, building) && at.square(place) <= range && g.land_of(building) == land {
                    let is = |class| g.is(&building.kind, class);
                    let more = if is(Gate) && breaks_walls { 10_000.0 } else if is(ConquestCritical) { 100.0 } else { 0.0 };
                    near.push((sum(&cost(&building.kind)) + more, building));
                }
            }
            if !self.strike_one_of_the_best(g, unit, near, 0.2) && needs_order {
                self.help_nearest(g, unit, place, units);
            }
        }
    }

    /// There is nothing to do here, so help the closest comrade who fights.
    fn help_nearest(&mut self, g: &Game, unit: &Object, place: Place, units: &[&Object]) {
        let mut near: Vec<(f64, &Object)> = Vec::new();
        for other in units.iter().filter(|u| g.activity(u).is_combat()) {
            if let (Some(at), Some(enemy)) = (g.at(other), target(other).and_then(|id| g.object(id))) {
                near.push((at.square(place), enemy));
            }
        }
        near.sort_by(|a, b| a.0.total_cmp(&b.0));
        if let Some((_, enemy)) = near.into_iter().find(|(_, enemy)| self.can_fight(g, unit, enemy)) {
            self.fight(g, unit, enemy);
        }
    }
}

fn describe<'a>(g: &Game<'a>, attack: &Attack, target_object: &'a Object, units: &[&Object]) -> Fight<'a> {
    let mut excess: BTreeMap<Id, i32> = BTreeMap::new();
    for unit in units.iter().filter(|u| !g.is(&u.kind, Ship)) {
        let Some(enemy) = target(unit).and_then(|id| g.object(id)).filter(|o| !g.is(&o.kind, Structure)) else { continue };
        let enough = if is_siege(&g.common.classes, &enemy.kind) || g.is(&enemy.kind, Hero) {
            8
        } else if g.is_any(&enemy.kind, &[Champion, Ship]) {
            5
        } else {
            3
        };
        *excess.entry(enemy.id).or_insert(-enough) += 1;
    }
    let is = |class: Class| g.is(&target_object.kind, class);
    let mut soldiers_avoid = match attack.kind {
        AttackKind::Rush => "Palisade Wall Tower Fortress",
        _ if is(Fortress) => "Palisade Wall",
        _ if is(Palisade) || is(Wall) => "Fortress",
        _ => "Palisade Wall Fortress",
    }.to_owned();
    let mut engines_avoid = String::new();
    if has_arrows(&target_object.kind) {
        soldiers_avoid = format!("{soldiers_avoid} {HARMLESS}");
        engines_avoid = HARMLESS.to_owned();
    }
    let with_place = |o: &'a Object| Some((o, g.at(o)?));
    Fight {
        target: target_object,
        place: attack.target_place,
        enemies: attack.enemy.into_iter().flat_map(|enemy| g.units_of(enemy)).filter_map(with_place).collect(),
        buildings: enemy_structures(g, attack.enemy).filter_map(with_place).collect(),
        veto: excess.iter().filter(|(_, excess)| **excess > 0).map(|(id, _)| *id).collect(),
        excess,
        soldiers_avoid,
        engines_avoid,
        is_blocked: attack.is_blocked,
    }
}

impl Fight<'_> {
    /// Whether somebody needs a new order now, and whether another one would be better.
    fn needs_order(&mut self, g: &Game, unit: &Object, is_under_fire: bool) -> (bool, bool) {
        if g.is_idle(unit) {
            return (true, false);
        }
        let Some(id) = target(unit) else { return (false, false) };
        let Some(enemy) = g.object(id).filter(|o| !g.is_ally(o.owner)) else { return (true, false) };
        if let Some(excess) = self.excess.get_mut(&id).filter(|excess| **excess > 0) {
            *excess -= 1;
            return (true, false);
        }
        let is = |class| g.is(&enemy.kind, class);
        if is_siege(&g.common.classes, &unit.kind) {
            return (false, !is(Structure));
        }
        let is_useless = is(Ship) && !g.is(&unit.kind, Ship) || is_under_fire && is(Field);
        (false, is_useless || !g.is_any(&unit.kind, &[FastMoving, Ranged]) && is(Civilian) && flees(enemy))
    }

    /// Square of the distance in which somebody looks for targets.
    fn range(&self, g: &Game, unit: &Object) -> f64 {
        let reach = |form| attack_of(&unit.kind, form).map(|a| number(a.max));
        let range = if self.is_blocked {
            reach(Form::Ranged).or_else(|| reach(Form::Melee)).unwrap_or(10.0)
        } else if let Some(range) = reach(Form::Ranged) {
            30.0 + range
        } else if g.is(&unit.kind, FastMoving) {
            90.0
        } else {
            60.0
        };
        range * range
    }
}
