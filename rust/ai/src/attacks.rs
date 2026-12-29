//! All attacks: when a new one is planned, against whom, and which of them are on the way.
use crate::attack::{Attack, AttackKind, Preparation, Stage};
use crate::chat::AttackAnswer;
use crate::classes::Class;
use crate::common::{News, Request};
use crate::computer::Computer;
use crate::config::{Difficulty, STRONG, WEAK};
use crate::facts::can_attack;
use crate::game::{Game, attack as attack_of, footprint_radius};
use crate::notes::{BUSY, Role, Subrole, TRAVELS};
use crate::place::{Place, number};
use crate::targets::enemy_structures;
use serde::{Deserialize, Serialize};
use sim::arms::Form;
use sim::obstacles::Id;
use sim::world::{GAIA, Object};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Debug, Default, Serialize, Deserialize)]
pub struct Attacks {
    /// Ordered by kind, the oldest first.
    pub list: Vec<Attack>,
    /// How many there were, altogether and without raids and rushes.
    total: i32,
    large: i32,
    /// Sizes of the early attacks that are still to come, the last one first.
    rushes: Vec<i32>,
    /// The enemy whom it wants to defeat first.
    pub enemy: Option<u8>,
    /// Buildings that catapults shoot at while they wait for an attack.
    bombings: BTreeMap<Id, BTreeSet<Id>>,
}

/// Whose defenders attack instead of going home.
#[derive(Clone, Copy)]
pub enum Helpers {
    /// All armies this close to the target.
    Around(f64),
    Army(u32),
}

impl Attacks {
    pub fn wants_rushes(&self) -> bool {
        !self.rushes.is_empty()
    }

    pub fn next_rush_size(&self) -> Option<i32> {
        self.rushes.last().copied()
    }

    pub fn get(&self, id: i32) -> Option<&Attack> {
        self.list.iter().find(|a| a.id == id)
    }

    pub fn get_mut(&mut self, id: i32) -> Option<&mut Attack> {
        self.list.iter_mut().find(|a| a.id == id)
    }

    /// Whether an attack still collects units.
    pub fn is_waiting(&self, id: i32) -> bool {
        self.get(id).is_some_and(|a| a.stage == Stage::Preparing)
    }

    pub fn is_started(&self, id: i32) -> bool {
        self.get(id).is_some_and(Attack::is_started)
    }

    pub fn started(&self) -> impl Iterator<Item = &Attack> {
        self.list.iter().filter(|a| a.is_started())
    }

    pub fn raid_in_preparation(&self) -> Option<i32> {
        self.list.iter().find(|a| a.kind == AttackKind::Raid && !a.is_started()).map(|a| a.id)
    }

    fn count(&self, kinds: &[AttackKind], condition: impl Fn(&Attack) -> bool) -> i32 {
        self.list.iter().filter(|a| kinds.contains(&a.kind) && condition(a)).count() as i32
    }

    pub fn explain(&self) -> String {
        self.list.iter().map(|a| format!("    attack {} {:?} {:?} against {:?}, target {:?} over sea {:?}, missing {}\n", a.id, a.kind, a.stage, a.enemy, a.target, a.sea, a.describe_parts())).collect()
    }

    fn take(&mut self, id: i32) -> Option<Attack> {
        self.list.iter().position(|a| a.id == id).map(|at| self.list.remove(at))
    }

    fn insert(&mut self, attack: Attack) {
        let at = self.list.partition_point(|a| (a.kind, a.id) < (attack.kind, attack.id));
        self.list.insert(at, attack);
    }

    /// The unit belongs to an attack now. Returns whether it was shooting at something until now.
    pub fn stop_bombing(&mut self, unit: Id) -> bool {
        self.bombings.values_mut().filter_map(|units| units.take(&unit)).count() > 0
    }
}

impl Computer {
    /// Decide at the start how many early attacks there will be, depending on the character and what the land offers.
    pub fn plan_rushes(&mut self, allowed: i32) {
        let aggressive = self.config.personality.aggressive;
        self.attacks.rushes = match allowed {
            3.. if aggressive > STRONG => vec![24, 20, 16],
            2.. if aggressive > 0.5 => vec![22, 18],
            1.. if aggressive > WEAK => vec![20],
            _ => Vec::new(),
        };
    }

    pub fn update_attacks(&mut self, g: &Game, news: &[&News]) {
        self.answer_requests(g, news);
        let ids = |own: &Self, is_started: bool| own.attacks.list.iter().filter(|a| a.is_started() == is_started).map(|a| a.id).collect::<Vec<_>>();
        for id in ids(self, false) {
            let Some(mut attack) = self.attacks.take(id) else { continue };
            self.attack_news(g, &mut attack, news);
            match self.prepare_attack(g, &mut attack) {
                Preparation::GoesOn => self.attacks.insert(attack),
                Preparation::IsReady if self.start_attack(g, &mut attack) => {
                    if let Some(enemy) = attack.enemy {
                        self.announce_attack(enemy, attack.kind == AttackKind::Huge);
                    }
                    self.attacks.insert(attack);
                }
                _ => self.end_attack(g, &attack),
            }
        }
        for id in ids(self, true) {
            let Some(mut attack) = self.attacks.take(id) else { continue };
            self.attack_news(g, &mut attack, news);
            if self.lead_attack(g, &mut attack, news) {
                self.attacks.insert(attack);
            } else {
                self.end_attack(g, &attack);
            }
        }
        self.plan_attacks(g);
        if self.config.difficulty > Difficulty::VeryEasy && self.played.is_multiple_of(5) {
            self.assign_bombers(g);
        }
    }

    /// Create a new attack, or none if there is no way.
    fn add_attack(&mut self, g: &Game, kind: AttackKind, target: Option<&Object>, only_target: Option<Id>) -> Option<i32> {
        let attack = self.plan_attack(g, self.attacks.total, kind, target, only_target)?;
        self.attacks.total += 1;
        let id = attack.id;
        self.attacks.insert(attack);
        Some(id)
    }

    fn prepare_new_attack(&mut self, g: &Game, kind: AttackKind, target: Option<&Object>) -> Option<i32> {
        let id = self.add_attack(g, kind, target, None)?;
        let attack = self.attacks.take(id)?;
        self.create_attack_queues(&attack);
        self.attacks.insert(attack);
        Some(id)
    }

    fn plan_attacks(&mut self, g: &Game) {
        use AttackKind::{Huge, Normal, Raid, Rush};
        let is_waiting = |a: &Attack| a.stage == Stage::Preparing;
        let has_barracks = g.my_buildings().any(|o| g.is(&o.kind, Class::Barracks));
        let running = self.attacks.count(&[Normal, Huge], Attack::is_started);
        let most = g.player().most_population;
        if self.attacks.wants_rushes() && has_barracks {
            if self.attacks.count(&[Rush], is_waiting) == 0 {
                self.prepare_new_attack(g, Rush, None);
                self.attacks.rushes.pop();
            }
        } else if self.attacks.count(&[Normal, Huge], is_waiting) == 0 && running < 2.min(1 + (f64::from(most) / 100.0).round() as i32) && (running == 0 || most - g.population() > 12) {
            // Without a town there is nothing else left to do.
            let is_time = has_barracks && (self.phase(g) > 1 || self.is_researching_phase(g, 2)) || !self.has_potential_base(g);
            if is_time {
                let is_normal = self.attacks.large < 2 || self.attacks.count(&[Huge], Attack::is_started) > 0;
                self.prepare_new_attack(g, if is_normal { Normal } else { Huge }, None);
                self.attacks.large += 1;
            }
        }
        if self.attacks.count(&[Raid], is_waiting) == 0 {
            let target = self.defense.targets.iter().filter_map(|id| g.object(*id)).find(|o| g.is_enemy(o.owner) && g.at(o).is_some());
            if let Some(target) = target {
                self.raid(g, target);
            }
        }
    }

    /// Attack a single target soon.
    pub fn raid(&mut self, g: &Game, target: &Object) -> Option<i32> {
        self.prepare_new_attack(g, AttackKind::Raid, Some(target))
    }

    /// An ally asks for help against an enemy. Only the first request counts.
    fn answer_requests(&mut self, g: &Game, news: &[&News]) {
        let against = news.iter().find_map(|item| match item {
            News::Asked { from, request: Request::Attack { against } } if g.is_exclusive_ally(*from) && g.is_enemy(*against) => Some(*against),
            _ => None,
        });
        let Some(against) = against else { return };
        let sizes: BTreeMap<i32, usize> = self.attacks.list.iter().filter(|a| !a.is_started()).map(|a| (a.id, self.attackers(g, a.id).len())).collect();
        let (mut available, mut other) = (0, None);
        for attack in self.attacks.list.iter_mut().filter(|a| !a.is_started()) {
            let size = sizes[&attack.id];
            if attack.stage == Stage::Completing {
                if attack.enemy == Some(against) {
                    available += size;
                } else if attack.enemy.is_some() {
                    other = attack.enemy;
                }
                continue;
            }
            attack.enemy = Some(against);
            if size > 2 {
                available += size;
            }
        }
        let answer = if available > 12 {
            for attack in self.attacks.list.iter_mut().filter(|a| a.stage == Stage::Preparing && sizes[&a.id] > 2) {
                attack.force();
                attack.is_requested = true;
            }
            AttackAnswer::Join
        } else {
            other.map_or(AttackAnswer::Decline, AttackAnswer::Other)
        };
        self.answer_attack_request(against, answer);
    }

    /// Somebody is no enemy any more.
    pub fn cancel_attacks_against(&mut self, g: &Game, player: u8) {
        for id in self.attacks.list.iter().filter(|a| a.enemy == Some(player)).map(|a| a.id).collect::<Vec<_>>() {
            if self.attacks.is_started(id) {
                self.cancel_attack(g, id);
            } else if let Some(attack) = self.attacks.get_mut(id) {
                attack.enemy = None;
            }
        }
    }

    pub fn cancel_attack(&mut self, g: &Game, id: i32) {
        if let Some(attack) = self.attacks.take(id) {
            self.end_attack(g, &attack);
        }
    }

    /// Own units close to a place that take part in an attack.
    pub fn count_attackers_around(&self, g: &Game, place: Place, distance: f64) -> usize {
        let near = self.attacks.started().filter(|a| a.place.is_some_and(|at| at.square(place) < distance * distance));
        near.map(|a| self.attackers(g, a.id).len()).sum()
    }

    /// Let defenders attack a target. With `is_unique` they go home afterwards.
    pub fn turn_into_attack(&mut self, g: &Game, target: &Object, helpers: Helpers, is_unique: bool) -> bool {
        let Some(place) = g.at(target) else { return false };
        let Some(id) = self.add_attack(g, AttackKind::Normal, None, is_unique.then_some(target.id)) else { return false };
        let Some(mut attack) = self.attacks.take(id) else { return false };
        let land = g.land_of(target);
        for at in 0..self.defense.armies.len() {
            let mut army = std::mem::take(&mut self.defense.armies[at]);
            let takes_part = match helpers {
                Helpers::Around(range) => {
                    army.locate(g);
                    army.foe_place.is_some_and(|foe| foe.square(place) <= range * range)
                }
                Helpers::Army(id) => army.id == id,
            };
            if takes_part {
                for foe in army.foes.clone() {
                    self.remove_foe(&mut army, foe);
                }
                for unit in army.defenders.clone() {
                    self.remove_defender(g, &mut army, unit);
                    let Some(unit) = g.object(unit).filter(|o| g.land_of(o) == land && self.is_available(g, o, attack.sea.is_some())) else { continue };
                    let note = self.notes.edit(unit.id);
                    (note.plan, note.role) = (Some(id), Some(Role::Attack));
                }
            }
            self.defense.armies[at] = army;
        }
        if self.attackers(g, id).is_empty() {
            return false;
        }
        (attack.enemy, attack.target, attack.target_place, attack.stage) = (Some(target.owner), Some(target.id), place, Stage::Arrived);
        self.attacks.insert(attack);
        true
    }

    /// Let catapults that wait for the next attack shoot at enemy buildings that they can reach from the own land.
    fn assign_bombers(&mut self, g: &Game) {
        let mut bombings = std::mem::take(&mut self.attacks.bombings);
        bombings.retain(|target, units| {
            units.retain(|id| {
                let last = g.object(*id).filter(|o| g.is_mine(o)).and_then(|o| o.orders.list.back()).and_then(|order| order.task.target());
                last == Some(*target) && !matches!(self.notes[*id].plan, Some(BUSY | TRAVELS))
            });
            !units.is_empty() && g.object(*target).is_some_and(|o| g.is_enemy(o.owner))
        });
        for unit in g.my_units().filter(|u| g.is_any(&u.kind, &[Class::BoltShooter, Class::StoneThrower]) && g.is_idle(u)) {
            let (Some(place), Some(range)) = (g.at(unit), attack_of(&unit.kind, Form::Ranged).map(|a| number(a.max))) else { continue };
            let note = &self.notes[unit.id];
            let attacks = note.plan.is_some_and(|p| p >= 0) && matches!(note.subrole, Some(Subrole::Completing | Subrole::Walking | Subrole::Attacking));
            if attacks || matches!(note.plan, Some(BUSY | TRAVELS)) || bombings.values().any(|units| units.contains(&unit.id)) {
                continue;
            }
            let land = g.land_of(unit);
            for target in enemy_structures(g, None) {
                if !can_attack(&unit.kind, &target.kind, false) || bombings.get(&target.id).is_some_and(|units| units.len() > 4) {
                    continue;
                }
                let Some(at) = g.at(target).and_then(|at| place_to_bomb(g, target, at, place, range, land)) else { continue };
                bombings.entry(target.id).or_default().insert(unit.id);
                if at == place {
                    self.attack(unit.id, target.id, false);
                } else {
                    self.walk(unit.id, at);
                    self.attack_next(unit.id, target.id, false);
                }
                break;
            }
        }
        self.attacks.bombings = bombings;
    }
}

/// Where a catapult can shoot at a building without leaving the own land.
fn place_to_bomb(g: &Game, target: &Object, at: Place, from: Place, range: f64, land: crate::regions::Region) -> Option<Place> {
    if g.is(&target.kind, Class::Field) && (g.gatherers_at(target) == 0 || !g.is_enemy(g.owner_of_land(at))) {
        return None;
    }
    let distance = at.distance(from);
    if distance <= range {
        return Some(from);
    }
    let towards = |reach: f64| Place::new(at.x + (from.x - at.x) * reach / distance, at.z + (from.z - at.z) * reach / distance);
    let guard = g.owner_of_land(towards(footprint_radius(&target.kind) + 30.0));
    let place = towards(range);
    let is_safe = (guard == GAIA || !g.is_enemy(guard)) && g.owner_of_land(place) == g.me && g.common.regions.land_at(place) == land;
    is_safe.then_some(place)
}
